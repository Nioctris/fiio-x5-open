#!/usr/bin/env python3
"""Structural safety contract for the stopped-BCLK OSS24 diagnostic."""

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
    sources = (root / "firmware/SOURCES").read_text()
    diag = (root / "firmware/target/mips/ingenic_jz47xx/fiio_x5/"
            "pll172-diag-fiio-x5.c").read_text()
    debug = (root / "firmware/target/mips/ingenic_jz47xx/fiio_x5/"
             "debug-fiio_x5.c").read_text()
    host = (root / "x5-research/x5-control.py").read_text()
    pcm = (root / "firmware/target/mips/ingenic_jz47xx/pcm-jz4760.c").read_text()

    require("#define FIIO_X5_PLL172_OSS24_DIAGNOSTIC" in config and
            "#define FIIO_X5_PLL172_BCLK_DIAGNOSTIC" not in config and
            "#define FIIO_X5_PLL172_DIAGNOSTIC" in config and
            "pll172-diag-fiio-x5.c" in sources,
            "OSS24 diagnostic is not target-gated and linked")
    require(all(item in diag for item in (
                "PLL172_RECORD_MAGIC      0x4f323431u",
                "PLL172_RECORD_VERSION    1u",
                "PLL172_BASELINE_AIC_CR   0x010c4000u",
                "PLL172_QUIESCED_AIC_CR   0x010c0000u",
                "PLL172_OSS24_AIC_CR      0x01240000u",
                "uint32_t oss24_target_aic_cr;",
                "uint32_t oss24_qualification;",
                "uint32_t oss24_restore_aic_cr;",
                "sizeof(struct pll172_record) == 272")),
            "OSS24 raw tuple/record contract is missing")

    baseline = body(diag, "pll172_oss24_baseline_preconditions")
    oss_matches = body(diag, "pll172_oss24_matches")
    run = body(diag, "pll172_probe_run")
    restore_core = body(diag, "pll172_restore_core_stopped")
    restore_bclk = body(diag, "pll172_restore_bclk_baseline")
    fail_silent = body(diag, "pll172_fail_silent")
    require(all(item in baseline for item in (
                "REG_CPM_CPPCR1 != PLL172_BASELINE_CPPCR1",
                "REG_CPM_I2SCDR != PLL172_BASELINE_I2SCDR",
                "REG_AIC_I2SCR != PLL172_BASELINE_I2SCR",
                "REG_AIC_I2SDIV != PLL172_BASELINE_I2SDIV",
                "REG_AIC_CR != PLL172_BASELINE_AIC_CR",
                "__aic_get_transmit_resident() != 0")),
            "OSS24 baseline does not fail closed")
    require(all(item in oss_matches for item in (
                "REG_CPM_I2SCDR == PLL172_MCLK_I2SCDR",
                "REG_AIC_I2SCR == expected_i2scr",
                "REG_AIC_I2SDIV == PLL172_BCLK_I2SDIV",
                "REG_AIC_CR == expected_aic_cr",
                "AIC_CR_PACK16", "__aic_get_transmit_resident() == 0",
                "udelay(100);", "PLL172_OSS24_FIFO_SECOND")),
            "OSS24 target/restore is not twice-qualified")

    target = run.index("REG_CPM_CPPCR1 = PLL172_TARGET_CPPCR1;")
    mclk = run.index("REG_CPM_I2SCDR = PLL172_MCLK_I2SCDR;")
    bclk_target = run.index("REG_AIC_I2SDIV = PLL172_BCLK_I2SDIV;")
    oss_target = run.index("AIC_CR_OSS(24);")
    oss_restore = run.index("PLL172_PHASE_BEFORE_OSS24_RESTORE", oss_target)
    bclk_restore = run.index("PLL172_PHASE_BEFORE_BCLK_RESTORE", oss_restore)
    detach = run.index("PLL172_PHASE_BEFORE_MCLK_DETACH", bclk_restore)
    rollback = run.index("REG_CPM_CPPCR1 = old_programming;", detach)
    oss_writes = re.findall(r"REG_AIC_CR\s*=\s*\(REG_AIC_CR\s*&\s*~AIC_CR_OSS_MASK\)", run)
    require(target < mclk < bclk_target < oss_target < oss_restore < bclk_restore <
            detach < rollback and len(oss_writes) == 2 and
            "pll172_record->oss24_target_aic_cr = REG_AIC_CR;" in run and
            "pll172_record->oss24_restore_aic_cr =" in run and
            "PLL172_OSS24_QUALIFIED" in run,
            "OSS24 target/restore ordering or two-write contract drifted")
    require("REG_AIC_I2SCR |= AIC_I2SCR_STPBK;" in restore_core and
            restore_core.index("REG_AIC_I2SCR |= AIC_I2SCR_STPBK;") <
            restore_core.index("REG_CPM_I2SCDR = saved_i2scdr;") and
            "REG_AIC_I2SCR == saved_i2scr;" in restore_bclk and
            "REG_AIC_I2SCR |= AIC_I2SCR_STPBK;" in fail_silent and
            "!oss24_target_qualified || !oss24_restore_qualified" in run,
            "OSS24 non-PASS can reopen BCLK/GPIO")
    require(not any(item in diag for item in (
                "__i2s_start_bitclk", "__aic_enable_replay", "AIC_DR",
                "__aic_flush_tfifo", "__aic_enable_unpack16",
                "fiiox5_pcm24_start", "fiiox5_pcm24_set_frequency",
                "usb_drv_recv")) and
            not any(re.search(pattern, diag) for pattern in (
                r"REG_DMAC_DCCSR\(DMA_AIC_TX_CHANNEL\)\s*=(?!=)",
                r"REG_DMAC_DTCR\(DMA_AIC_TX_CHANNEL\)\s*=(?!=)",
                r"REG_DMAC_DRSR\(DMA_AIC_TX_CHANNEL\)\s*=(?!=)")),
            "OSS24 diagnostic includes forbidden BCLK/DMA/FIFO/data mutation")
    require("fiiox5_pll172_diag_reserved()" in pcm,
            "OSS24 candidate lost PCM reservation")

    receive = body(debug, "fiiox5_debug_serial_receive")
    gate = body(debug, "oss24172_command_allowed")
    require(all(item in debug for item in (
                '"oss24172-preflight"', '"oss24172-arm"',
                '"oss24172-go "', '"oss24172-status"', '"oss24172-rec "',
                "OSS24172REC")) and
            all(item in gate for item in ("\"ping\"", "\"help\"", "\"hwstub\"", "\"oss24172-\"")) and
            "ERR oss24172-command-locked" in receive and
            receive.index("oss24172_command_allowed(command)") < receive.index("if (sync_receiving") and
            "commands: ping oss24172-preflight oss24172-arm oss24172-go "
            "oss24172-status oss24172-rec hwstub help" in debug and
            all(item in host for item in (
                "oss24172_parse_preflight", "oss24172_acceptance",
                "read_oss24172_record", '"oss24172-require-pass"')),
            "OSS24 target/host protocol or whitelist is incomplete")
    require("OSS24172_PREFLIGHT_TESTS_OK" in subprocess.check_output(
                [sys.executable, str(root / "x5-research/test_oss24172_preflight.py"), str(root)], text=True),
            "OSS24 preflight test failed")
    require("OSS24172_RECORD_DECODER_TESTS_OK" in subprocess.check_output(
                [sys.executable, str(root / "x5-research/test_oss24172_record_decoder.py"), str(root)], text=True),
            "OSS24 retained-record decoder test failed")
    print("OSS24172_DIAGNOSTIC_TESTS_OK")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
