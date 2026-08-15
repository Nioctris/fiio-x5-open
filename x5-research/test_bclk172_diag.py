#!/usr/bin/env python3
"""Structural safety contract for the BCLK-divider-only PLL172 diagnostic."""

import re
import subprocess
import sys
from pathlib import Path


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def body(text, name):
    start = text.index(name + "(")
    opening = text.index("{", start)
    depth = 0
    for position in range(opening, len(text)):
        if text[position] == "{":
            depth += 1
        elif text[position] == "}":
            depth -= 1
            if depth == 0:
                return text[opening:position + 1]
    raise RuntimeError(f"unterminated function {name}")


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

    require("#define FIIO_X5_PLL172_BCLK_DIAGNOSTIC" in config and
            "#define FIIO_X5_PLL172_DIAGNOSTIC" in config and
            "#define FIIO_X5_PLL172_MCLK_DIAGNOSTIC" not in config and
            "pll172-diag-fiio-x5.c" in sources,
            "BCLK diagnostic is not target-gated and linked")
    require(all(fragment in diag for fragment in (
                "PLL172_RECORD_MAGIC      0x42313732u",
                "PLL172_RECORD_VERSION    1u",
                "PLL172_BASELINE_CPPCR1   0x480900c5u",
                "PLL172_BASELINE_I2SCDR   0xc000000eu",
                "PLL172_BASELINE_I2SCR    0x00000010u",
                "PLL172_BASELINE_I2SDIV   0x00000003u",
                "PLL172_MCLK_I2SCDR       0xc0000006u",
                "PLL172_BCLK_I2SDIV       0x00000001u",
                "uint32_t bclk_target_i2sdiv;",
                "uint32_t bclk_qualification;",
                "uint32_t bclk_restore_i2sdiv;",
                "_Static_assert(sizeof(struct pll172_record) == 256")),
            "BCLK record or raw tuple is missing")

    run = body(diag, "pll172_probe_run")
    mclk_matches = body(diag, "pll172_mclk_matches")
    bclk_matches = body(diag, "pll172_bclk_matches")
    restore_core = body(diag, "pll172_restore_core_stopped")
    restore_bclk = body(diag, "pll172_restore_bclk_baseline")
    restore_gpio = body(diag, "pll172_restore_gpio")
    fail_silent = body(diag, "pll172_fail_silent")
    preconditions = body(diag, "pll172_bclk_baseline_preconditions")

    require(all(fragment in preconditions for fragment in (
                "REG_CPM_CPPCR1 != PLL172_BASELINE_CPPCR1",
                "REG_CPM_I2SCDR != PLL172_BASELINE_I2SCDR",
                "REG_AIC_I2SCR != PLL172_BASELINE_I2SCR",
                "REG_AIC_I2SDIV != PLL172_BASELINE_I2SDIV")),
            "BCLK diagnostic cannot fail closed on all four raw baseline registers")
    require(all(fragment in mclk_matches for fragment in (
                "REG_CPM_I2SCDR == PLL172_MCLK_I2SCDR",
                "REG_AIC_I2SCR == expected_i2scr",
                "udelay(100);")) and
            all(fragment in bclk_matches for fragment in (
                "REG_CPM_I2SCDR == PLL172_MCLK_I2SCDR",
                "REG_AIC_I2SCR == expected_i2scr",
                "REG_AIC_I2SDIV == expected_i2sdiv",
                "udelay(100);",
                "PLL172_BCLK_DIV_SECOND")),
            "BCLK stage does not require two stable CDR/STPBK/divider readbacks")
    require("REG_AIC_I2SCR |= AIC_I2SCR_STPBK;" in restore_core and
            restore_core.index("REG_AIC_I2SCR |= AIC_I2SCR_STPBK;") <
            restore_core.index("REG_CPM_I2SCDR = saved_i2scdr;") and
            "REG_AIC_I2SCR == saved_i2scr;" in restore_bclk and
            "REG_GPIO_PXDATS(0)" in restore_gpio,
            "BCLK diagnostic does not hold BCLK stopped through restoration")

    target = run.index("REG_CPM_CPPCR1 = PLL172_TARGET_CPPCR1;")
    mclk = run.index("REG_CPM_I2SCDR = PLL172_MCLK_I2SCDR;")
    divider_target = run.index("REG_AIC_I2SDIV = PLL172_BCLK_I2SDIV;")
    divider_restore = run.index(
        "REG_AIC_I2SDIV =\n                                pll172_record->before_aic_i2sdiv;")
    detach = run.index("PLL172_PHASE_BEFORE_MCLK_DETACH", divider_restore)
    rollback = run.index("REG_CPM_CPPCR1 = old_programming;")
    require(target < mclk < divider_target < divider_restore < detach < rollback and
            run.count("REG_AIC_I2SDIV =") == 2 and
            "pll172_record->bclk_target_i2sdiv = REG_AIC_I2SDIV;" in run and
            "pll172_record->bclk_restore_i2sdiv =" in run,
            "BCLK divider order/only-two-write contract drifted")
    core_restore = run.index("pll172_restore_core_stopped();")
    stopped_check = run.index("pll172_state_matches(false, true)", core_restore)
    bclk_restore = run.index("pll172_restore_bclk_baseline()", stopped_check)
    baseline_check = run.index("pll172_state_matches(false, false)", bclk_restore)
    gpio_restore = run.index("pll172_restore_gpio();", baseline_check)
    require("REG_AIC_I2SCR &= ~AIC_I2SCR_STPBK" not in run and
            "REG_AIC_I2SCR |= AIC_I2SCR_STPBK;" in fail_silent and
            core_restore < stopped_check < bclk_restore < baseline_check <
            gpio_restore and
            "!bclk_target_qualified || !bclk_restore_qualified" in run and
            "pll172_fail_silent();" in run,
            "BCLK non-PASS can restore BCLK/GPIO or leave AIC active")

    forbidden_text = (
        "__i2s_start_bitclk", "fiiox5_pcm24_set_frequency", "__aic_enable_replay",
        "usb_drv_recv", "AIC_DR", "__aic_flush_tfifo",
    )
    forbidden_assignments = (
        r"REG_DMAC_DCCSR\(DMA_AIC_TX_CHANNEL\)\s*=(?!=)",
        r"REG_DMAC_DTCR\(DMA_AIC_TX_CHANNEL\)\s*=(?!=)",
        r"REG_DMAC_DRSR\(DMA_AIC_TX_CHANNEL\)\s*=(?!=)",
    )
    require(not any(item in diag for item in forbidden_text) and
            not any(re.search(pattern, diag) for pattern in forbidden_assignments),
            "BCLK source includes BCLK-start/FIFO/DMA/endpoint/data mutation")
    require("fiiox5_pll172_diag_reserved()" in pcm and
            "pll172_bclk_baseline_preconditions" in run,
            "BCLK stage lost audio reservation or four-register baseline gate")

    receive = body(debug, "fiiox5_debug_serial_receive")
    command_gate = body(debug, "bclk172_command_allowed")
    require(all(fragment in debug for fragment in (
                '"bclk172-preflight"', '"bclk172-arm"', '"bclk172-go "',
                '"bclk172-status"', '"bclk172-rec "', "BCLK172REC")) and
            all(fragment in command_gate for fragment in (
                '"ping"', '"help"', '"hwstub"', '"bclk172-"')) and
            "ERR bclk172-command-locked" in receive and
            receive.index("bclk172_command_allowed(command)") <
            receive.index("if (sync_receiving") and
            "commands: ping bclk172-preflight bclk172-arm bclk172-go "
            "bclk172-status bclk172-rec hwstub help" in debug and
            all(fragment in host for fragment in (
                "bclk172_parse_preflight", "bclk172_acceptance",
                "read_bclk172_record", '"bclk172-require-pass"')),
            "target and host lack the distinct BCLK evidence protocol")

    require("BCLK172_PREFLIGHT_TESTS_OK" in subprocess.check_output(
                [sys.executable, str(root / "x5-research/test_bclk172_preflight.py"),
                 str(root)], text=True),
            "BCLK preflight test failed")
    require("BCLK172_RECORD_DECODER_TESTS_OK" in subprocess.check_output(
                [sys.executable,
                 str(root / "x5-research/test_bclk172_record_decoder.py"),
                 str(root)], text=True),
            "BCLK retained-record decoder test failed")

    print("BCLK172_DIAGNOSTIC_TESTS_OK")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
