#!/usr/bin/env python3
"""Structural safety contract for the v140 BCLKON241 diagnostic."""

import re
import subprocess
import sys
from pathlib import Path


def require(value, message):
    if not value:
        raise RuntimeError(message)


def body(text, name):
    start = text.index(name + "(")
    opening = text.index("{", start)
    depth = 0
    for pos in range(opening, len(text)):
        if text[pos] == "{":
            depth += 1
        elif text[pos] == "}":
            depth -= 1
            if depth == 0:
                return text[opening:pos + 1]
    raise RuntimeError(f"unterminated {name}")


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    config = (root / "firmware/export/config/fiiox5.h").read_text()
    diag = (root / "firmware/target/mips/ingenic_jz47xx/fiio_x5/"
            "pll172-diag-fiio-x5.c").read_text()
    debug = (root / "firmware/target/mips/ingenic_jz47xx/fiio_x5/"
             "debug-fiio_x5.c").read_text()
    host = (root / "x5-research/x5-control.py").read_text()
    pcm = (root / "firmware/target/mips/ingenic_jz47xx/pcm-jz4760.c").read_text()
    require("#define FIIO_X5_PLL172_BCLK_ON_DIAGNOSTIC" in config and
            "#define FIIO_X5_PLL172_OSS24_DIAGNOSTIC" not in config and
            "#define FIIO_X5_PLL172_DIAGNOSTIC" in config,
            "BCLKON241 diagnostic is not target-gated")
    require(all(item in diag for item in (
                "PLL172_RECORD_MAGIC      0x42323431u",
                "PLL172_I2S_PIN_STATE      0x000002cdu",
                "sizeof(struct pll172_record) == 320",
                "uint32_t before_i2s_pin_state;",
                "uint32_t bclk_on_qualification;",
                "uint32_t bclk_stop_qualification;",
                "uint32_t after_i2s_pin_state;")),
            "B241 record/pinmux contract is missing")
    run = body(diag, "pll172_probe_run")
    on_matches = (body(diag, "pll172_bclkon_matches") +
                  body(diag, "pll172_bclkon_sample"))
    pin_state = body(diag, "pll172_i2s_pin_state")
    fail_silent = body(diag, "pll172_fail_silent")
    bclk_on = run.index("REG_AIC_I2SCR &= ~AIC_I2SCR_STPBK;")
    order = [run.index("AIC_CR_OSS(24);"),
             run.index("PLL172_PHASE_BEFORE_BCLK_ON"), bclk_on,
             run.index("PLL172_PHASE_BEFORE_BCLK_STOP", bclk_on),
             run.index("REG_AIC_I2SCR |= AIC_I2SCR_STPBK;", bclk_on),
             run.index("PLL172_PHASE_BEFORE_OSS24_RESTORE", bclk_on),
             run.index("PLL172_PHASE_BEFORE_BCLK_RESTORE", bclk_on),
             run.index("PLL172_PHASE_BEFORE_MCLK_DETACH", bclk_on),
             run.index("REG_CPM_CPPCR1 = old_programming;", bclk_on)]
    require(order == sorted(order) and
            run.count("REG_AIC_I2SCR &= ~AIC_I2SCR_STPBK;") == 1 and
            "bclk_on_qualified && bclk_stop_qualified" in run and
            "PLL172_BCLKON_STAGE_MASK" in run,
            "BCLK-on/BCLK-stop ordering or one-edge contract drifted")
    require(all(item in on_matches for item in (
                "udelay(100);", "AIC_CR_ERPL | AIC_CR_TDMS",
                "AIC_CR_PACK16", "__aic_get_transmit_resident() == 0",
                "pll172_i2s_pin_state() == PLL172_I2S_PIN_STATE",
                "REG_DMAC_DCCSR(DMA_AIC_TX_CHANNEL) == 0",
                "REG_INTC_ICMR(DMA_IRQ(DMA_AIC_TX_CHANNEL) / 32)",
                "AIC_I2SSR_TBSY | AIC_I2SSR_RBSY",
                "bclk_on_aic_sr", "bclk_stop_aic_i2ssr")) and
            all(item in pin_state for item in (
                "pd_fun", "pd_trg", "pd_sel", "pe_fun", "pe_trg", "pe_sel",
                "12, 0", "13, 3", "5, 6", "7, 9")),
            "BCLK-on qualification lacks exact two-sample DMA/FIFO/mute/pin evidence")
    require("(REG_DMAC_DMAIPR(0) & BIT0) != 0" in body(diag, "pll172_preconditions") and
            "(REG_DMAC_DMAIPR(0) & BIT0) != 0" in body(diag, "pll172_oss24_baseline_preconditions") and
            "REG_AIC_I2SCR |= AIC_I2SCR_STPBK;" in fail_silent and
            "REG_AIC_CR &= ~(AIC_CR_ERPL | AIC_CR_TDMS);" in fail_silent and
            "!bclk_on_qualified || !bclk_stop_qualified" in run and
            "PLL172_ERR_BCLK_ON" in run,
            "BCLK-on non-PASS does not reassert fail-silent containment")
    require(not any(item in diag for item in (
                "__i2s_start_bitclk", "__aic_enable_replay", "AIC_DR",
                "__aic_flush_tfifo", "__aic_enable_unpack16",
                "fiiox5_pcm24_start", "fiiox5_pcm24_set_frequency", "usb_drv_recv")) and
            not any(re.search(pattern, diag) for pattern in (
                r"REG_DMAC_DCCSR\(DMA_AIC_TX_CHANNEL\)\s*=(?!=)",
                r"REG_DMAC_DTCR\(DMA_AIC_TX_CHANNEL\)\s*=(?!=)",
                r"REG_DMAC_DRSR\(DMA_AIC_TX_CHANNEL\)\s*=(?!=)")),
            "BCLKON241 includes forbidden data/DMA/FIFO/UAC mutation")
    require("fiiox5_pll172_diag_reserved()" in pcm,
            "BCLKON241 candidate lost PCM reservation")
    gate = body(debug, "bclkon241_command_allowed")
    receive = body(debug, "fiiox5_debug_serial_receive")
    command_boundary = receive[:receive.index("if (!bclkon241_command_allowed(command))")]
    strict_start = command_boundary.index("#ifdef FIIO_X5_PLL172_BCLK_ON_DIAGNOSTIC")
    strict_end = command_boundary.index("#else", strict_start)
    strict_boundary = command_boundary[strict_start:strict_end]
    legacy_boundary = command_boundary[strict_end:]
    bclkon_host = host[host.index("def bclkon241_parse_preflight"):
                        host.index("def bclkon241_acceptance")]
    require(all(item in debug for item in (
                '"bclkon241-preflight"', '"bclkon241-arm"',
                '"bclkon241-go "', '"bclkon241-status"', '"bclkon241-rec "',
                "BCLKON241REC", "fiiox5_pll172_parse_hex_token(command + 13, &token)")) and
            "#ifdef FIIO_X5_PLL172_BCLK_ON_DIAGNOSTIC\n    else if (!strcmp(command, \"bclkon241-preflight\"))" in debug and
            all(item in gate for item in ("\"ping\"", "\"help\"", "\"hwstub\"", "\"bclkon241-\"")) and
            receive.index("bclkon241_command_allowed(command)") < receive.index("if (sync_receiving") and
            "#ifdef FIIO_X5_PLL172_BCLK_ON_DIAGNOSTIC" in strict_boundary and
            "byte-exact argument boundaries" in strict_boundary and
            "command[used - 1] == ' '" not in strict_boundary and
            "command[used - 1] == '\\t'" not in strict_boundary and
            "command[used - 1] == ' '" in legacy_boundary and
            "response.rstrip(\"\\r\\n\")" in bclkon_host and
            "response.strip()" not in bclkon_host and
            'return result.decode("ascii", errors="replace").rstrip("\\r\\n")' in host and
            all(item in host for item in (
                "bclkon241_parse_preflight", "bclkon241_acceptance",
                "read_bclkon241_record", '"bclkon241-require-pass"')),
            "BCLKON241 monitor boundary or host protocol is incomplete")
    require("BCLKON241_PREFLIGHT_TESTS_OK" in subprocess.check_output(
                [sys.executable, str(root / "x5-research/test_bclkon241_preflight.py"), str(root)], text=True) and
            "BCLKON241_RECORD_DECODER_TESTS_OK" in subprocess.check_output(
                [sys.executable, str(root / "x5-research/test_bclkon241_record_decoder.py"), str(root)], text=True),
            "BCLKON241 focused parser/decoder tests failed")
    print("BCLKON241_DIAGNOSTIC_TESTS_OK")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
