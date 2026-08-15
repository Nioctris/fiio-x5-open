#!/usr/bin/env python3
"""Structural safety contract for the MCLK-only PLL172 diagnostic."""

import re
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

    require("#define FIIO_X5_PLL172_MCLK_DIAGNOSTIC" in config and
            "#define FIIO_X5_PLL172_DIAGNOSTIC" in config and
            "pll172-diag-fiio-x5.c" in sources,
            "MCLK diagnostic is not target-gated and linked")
    require(all(fragment in diag for fragment in (
                "PLL172_RECORD_MAGIC      0x4d313734u",
                "PLL172_RECORD_VERSION    2u",
                "PLL172_BASELINE_CPPCR1   0x480900c5u",
                "PLL172_BASELINE_I2SCDR   0xc000000eu",
                "PLL172_BASELINE_I2SCR    0x00000010u",
                "PLL172_MCLK_I2SCDR       0xc0000006u",
                "uint32_t mclk_qualification;",
                "_Static_assert(sizeof(struct pll172_record) <= 256")),
            "MCLK record or raw tuple is missing")

    run = body(diag, "pll172_probe_run")
    mclk_matches = body(diag, "pll172_mclk_matches")
    restore_core = body(diag, "pll172_restore_core_stopped")
    restore_bclk = body(diag, "pll172_restore_bclk_baseline")
    restore_gpio = body(diag, "pll172_restore_gpio")
    fail_silent = body(diag, "pll172_fail_silent")
    preconditions = body(diag, "pll172_mclk_baseline_preconditions")

    require(all(fragment in preconditions for fragment in (
                "REG_CPM_CPPCR1 != PLL172_BASELINE_CPPCR1",
                "REG_CPM_I2SCDR != PLL172_BASELINE_I2SCDR",
                "REG_AIC_I2SCR != PLL172_BASELINE_I2SCR")),
            "MCLK diagnostic cannot fail closed on a raw baseline mismatch")
    require(all(fragment in mclk_matches for fragment in (
                "REG_CPM_I2SCDR == PLL172_MCLK_I2SCDR",
                "REG_AIC_I2SCR == expected_i2scr",
                "udelay(100);",
                "PLL172_MCLK_QUALIFIED")),
            "MCLK stage does not require two stable source/BCLK-stop readbacks")
    require("REG_AIC_I2SCR |= AIC_I2SCR_STPBK;" in restore_core and
            restore_core.index("REG_AIC_I2SCR |= AIC_I2SCR_STPBK;") <
            restore_core.index("REG_CPM_I2SCDR = saved_i2scdr;") and
            "__cpm_enable_pll_change();" in restore_core and
            "REG_AIC_I2SCR == saved_i2scr;" in restore_bclk and
            "REG_GPIO_PXDATS(0)" in restore_gpio,
            "MCLK diagnostic does not hold BCLK stopped through CDR restoration/readback")

    target = run.index("REG_CPM_CPPCR1 = PLL172_TARGET_CPPCR1;")
    mclk = run.index("REG_CPM_I2SCDR = PLL172_MCLK_I2SCDR;")
    detach = run.index("PLL172_PHASE_BEFORE_MCLK_DETACH", mclk)
    rollback = run.index("REG_CPM_CPPCR1 = old_programming;")
    require(target < mclk < detach < rollback and
            "pll172_record->target_qualification & PLL172_QUAL_SAW_LOW" in run,
            "MCLK is not isolated after a fresh target lock and before rollback")
    core_restore = run.index("pll172_restore_core_stopped();")
    stopped_check = run.index("pll172_state_matches(false, true)", core_restore)
    bclk_restore = run.index("pll172_restore_bclk_baseline()", stopped_check)
    baseline_check = run.index("pll172_state_matches(false, false)", bclk_restore)
    gpio_restore = run.index("pll172_restore_gpio();", baseline_check)
    ambiguous_marker = "else if (!(pll172_record->target_qualification"
    target_timeout = run[run.index("else if (!target_locked)"):
                         run.index(ambiguous_marker)]
    lock_ambiguous = run[run.index(ambiguous_marker):
                         run.index("else if (!mclk_attempted", run.index(ambiguous_marker))]
    require("REG_AIC_I2SCR |= AIC_I2SCR_STPBK;" in run and
            "REG_AIC_I2SCR &= ~AIC_I2SCR_STPBK" not in run and
            "REG_AIC_I2SCR |= AIC_I2SCR_STPBK;" in fail_silent and
            core_restore < stopped_check < bclk_restore < baseline_check <
            gpio_restore and
            "!mclk_attempted || !mclk_qualified" in run and
            "pll172_fail_silent();" in target_timeout and
            "pll172_fail_silent();" in lock_ambiguous,
            "MCLK non-PASS state can restore BCLK/GPIO or leave AIC active")

    forbidden_text = (
        "__i2s_set_i2sdiv", "__i2s_start_bitclk", "fiiox5_pcm24_set_frequency",
        "__aic_enable_replay", "usb_drv_recv", "AIC_DR", "__aic_flush_tfifo",
    )
    forbidden_assignments = (
        r"REG_AIC_I2SDIV\s*=(?!=)",
        r"REG_DMAC_DCCSR\(DMA_AIC_TX_CHANNEL\)\s*=(?!=)",
        r"REG_DMAC_DTCR\(DMA_AIC_TX_CHANNEL\)\s*=(?!=)",
        r"REG_DMAC_DRSR\(DMA_AIC_TX_CHANNEL\)\s*=(?!=)",
    )
    require(not any(item in diag for item in forbidden_text) and
            not any(re.search(pattern, diag) for pattern in forbidden_assignments),
            "MCLK source includes BCLK-divider/FIFO/DMA/endpoint/data mutation")
    require("fiiox5_pll172_diag_reserved()" in pcm and
            "pll172_mclk_baseline_preconditions" in run,
            "MCLK stage lost existing audio reservation or baseline gate")

    receive = body(debug, "fiiox5_debug_serial_receive")
    command_gate = body(debug, "mclk172_command_allowed")
    require(all(fragment in debug for fragment in (
                '"mclk172-preflight"', '"mclk172-arm"', '"mclk172-go "',
                '"mclk172-status"', '"mclk172-rec "', "MCLK172REC")) and
            all(fragment in command_gate for fragment in (
                '"ping"', '"help"', '"hwstub"', '"mclk172-"')) and
            "ERR mclk172-command-locked" in receive and
            receive.index("mclk172_command_allowed(command)") <
            receive.index("if (sync_receiving") and
            "commands: ping mclk172-preflight mclk172-arm mclk172-go "
            "mclk172-status mclk172-rec hwstub help" in debug and
            all(fragment in host for fragment in (
                "mclk172_parse_preflight", "mclk172_acceptance",
                "read_mclk172_record", '"mclk172-require-pass"')),
            "target and host lack the distinct MCLK evidence protocol")
    subprocess = __import__("subprocess")
    require("MCLK172_PREFLIGHT_TESTS_OK" in subprocess.check_output(
                [sys.executable, str(root / "x5-research/test_mclk172_preflight.py"),
                 str(root)], text=True),
            "MCLK preflight test failed")
    require("MCLK172_RECORD_DECODER_TESTS_OK" in subprocess.check_output(
                [sys.executable,
                 str(root / "x5-research/test_mclk172_record_decoder.py"),
                 str(root)], text=True),
            "MCLK retained-record decoder test failed")

    print("MCLK172_DIAGNOSTIC_TESTS_OK")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
