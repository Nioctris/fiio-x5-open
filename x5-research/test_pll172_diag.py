#!/usr/bin/env python3
"""Structural safety contract for the v130 Dev-only PLL172 probe."""

from pathlib import Path
import re
import sys


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def body(text: str, name: str) -> str:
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
    raise RuntimeError(f"unterminated function {name}")


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    config = (root / "firmware/export/config/fiiox5.h").read_text()
    sources = (root / "firmware/SOURCES").read_text()
    usb = (root / "firmware/usb.c").read_text()
    usb_target = (root / "firmware/target/mips/ingenic_jz47xx/usb-jz4760.c").read_text()
    debug = (root / "firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.c").read_text()
    diag = (root / "firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c").read_text()
    host = (root / "x5-research/x5-control.py").read_text()
    pcm = (root / "firmware/target/mips/ingenic_jz47xx/pcm-jz4760.c").read_text()

    require("#define FIIO_X5_PLL172_DIAGNOSTIC" in config and
            "pll172-diag-fiio-x5.c" in sources,
            "diagnostic is not target-gated and linked")
    if "#define FIIO_X5_PLL172_MCLK_DIAGNOSTIC" in config:
        output = __import__("subprocess").check_output(
            [sys.executable, str(root / "x5-research/test_mclk172_diag.py"),
             str(root)], text=True)
        require("MCLK172_DIAGNOSTIC_TESTS_OK" in output,
                "v134 MCLK structural contract failed")
        print("PLL172_DIAGNOSTIC_TESTS_OK")
        return 0

    set_mode = body(usb, "usb_set_mode")
    configure = body(usb, "usb_configure_drivers")
    require("mode = USB_MODE_DEBUG;" in set_mode and
            all(x in configure for x in (
                "usb_mode = USB_MODE_DEBUG;", "const bool files = false;",
                "const bool dac = false;", "const bool dev = true;",
                "const bool charge = false;")),
            "v130 is not hard-locked to serial-only Dev")

    arm = body(diag, "fiiox5_pll172_diag_arm")
    go = body(diag, "fiiox5_pll172_diag_go")
    worker = body(diag, "pll172_worker")
    run = body(diag, "pll172_probe_run")
    pre = body(diag, "pll172_preconditions")
    wait = body(diag, "pll172_wait_lock")
    restore = body(diag, "pll172_restore_modified_state")

    require("PLL172_RECORD_ADDR       0xa1fff000u" in diag and
            "phase_inv" in diag and "checksum" in diag and
            "_Static_assert(sizeof(struct pll172_record) <= 256" in diag and
            '__asm__ volatile("sync" ::: "memory")' in diag,
            "retained ordered guard breadcrumb is missing or unbounded")
    require(all(x in pre for x in (
                "USB_MODE_DEBUG", "0xa2000000u", "audio_status() != 0",
                "pcm_is_playing()", "fiiox5_pcm24_owned()",
                "fiiox5_pcm24_active()", "AIC_CR_ERPL",
                "REG_DMAC_DCCSR", "REG_DMAC_DTCR",
                "CPPCR1_PLL1EN | CPPCR1_PLL1S", "REG_GPIO_PXFUN",
                "REG_GPIO_PXDIR", "fiiox5_usb_pll172_probe_ready",
                "fiiox5_debug_audio_probe_active", "fiiox5_usb_reset_generation",
                "cp0_status & ST0_IE")),
            "zero-write preconditions are incomplete")
    require(all(fragment in diag for fragment in (
                "usb_reset_generation", "before_thread", "before_cp0_status", "before_aic_sr",
                "before_aic_i2ssr", "before_dma_dmacr", "before_dma_ipr",
                "before_dma_cke", "before_dma_irq_mask", "before_gpio_state",
                "after_aic_fr", "after_aic_sr", "after_aic_i2ssr",
                "after_dma_dsar", "after_dma_dtar", "after_dma_drsr",
                "after_dma_dcmd", "after_dma_dmacr", "after_dma_ipr",
                "after_dma_cke", "after_dma_irq_mask", "after_gpio_state")),
            "retained before/after safety evidence is incomplete")
    require("semaphore_release(&pll172_wakeup)" in go and
            "PLL172_QUEUED" in go and
            "sleep(PLL172_WORKER_DELAY);" in worker and
            worker.index("sleep(PLL172_WORKER_DELAY);") <
            worker.index("pll172_probe_run();") and
            "PLL172_WORKER_DELAY      MAX(1, HZ / 2)" in diag,
            "CDC go does not defer MMIO to a delayed worker")
    require("pll172_preconditions(read_c0_status())" in arm and
            "PLL172_ARMED" in arm and
            "PLL172_ERR_TOKEN" in go and "PLL172_ERR_STATE" in go,
            "one-shot token protocol is incomplete")

    require("PLL172_TARGET_CPPCR1     0x560e0080u" in diag and
            "PLL172_POLL_LIMIT        1000000u" in diag and
            "PLL172_DEADLINE_TICKS    MAX(1, HZ / 10)" in diag and
            "TIME_AFTER(current_tick, deadline)" in wait and
            "udelay(100);" in wait,
            "target tuple or dual lock qualification is missing")
    before_target = run.index("PLL172_PHASE_BEFORE_TARGET")
    target_write = run.index("REG_CPM_CPPCR1 = PLL172_TARGET_CPPCR1;")
    after_target = run.index("PLL172_PHASE_AFTER_TARGET", target_write)
    target_ce = run.index("__cpm_enable_pll_change();", after_target)
    target_wait = run.index("pll172_wait_lock(", target_ce)
    before_rollback = run.index("PLL172_PHASE_BEFORE_ROLLBACK")
    rollback_write = run.index("REG_CPM_CPPCR1 = old_programming;")
    after_rollback = run.index("PLL172_PHASE_AFTER_ROLLBACK", rollback_write)
    require(before_target < target_write < after_target < target_ce <
            target_wait < before_rollback < rollback_write < after_rollback,
            "phase breadcrumbs do not bracket target and rollback writes")
    require("REG_CPM_I2SCDR &= ~I2SCDR_I2CS;" in run and
            "REG_AIC_I2SCR |= AIC_I2SCR_STPBK;" in run and
            "REG_AIC_CR &= ~(AIC_CR_ERPL | AIC_CR_TDMS);" in run and
            "REG_GPIO_PXDATS(0)" in run and "REG_GPIO_PXDATS(1)" in run,
            "probe does not mute and detach the idle I2S consumer")
    require("REG_CPM_I2SCDR =" in restore and
            "REG_AIC_I2SCR =" in restore and "REG_AIC_CR =" in restore,
            "owned-bit restoration is missing")

    forbidden = (
        "fiiox5_pcm24_set_frequency", "pll1_init(", "__cpm_set_i2sdiv",
        "__i2s_start_bitclk", "__aic_enable_replay", "usb_drv_recv", "AIC_DR",
    )
    forbidden_assignments = (
        r"REG_AIC_I2SDIV\s*=(?!=)",
        r"REG_DMAC_DCCSR\(DMA_AIC_TX_CHANNEL\)\s*=(?!=)",
        r"REG_DMAC_DTCR\(DMA_AIC_TX_CHANNEL\)\s*=(?!=)",
    )
    require(not any(x in diag for x in forbidden) and
            not any(re.search(pattern, diag) for pattern in forbidden_assignments),
            "PLL-only probe includes divider/BCLK/DMA/endpoint/data mutation")
    fail_silent = body(diag, "pll172_fail_silent")
    require("if (!rollback_locked)" in run and
            run.count("pll172_fail_silent();") >= 2 and
            all(fragment in fail_silent for fragment in (
                "REG_GPIO_PXDATS(0)", "REG_GPIO_PXDATS(1)",
                "REG_AIC_CR &= ~(AIC_CR_ERPL | AIC_CR_TDMS)",
                "REG_AIC_I2SCR |= AIC_I2SCR_STPBK",
                "REG_CPM_I2SCDR &= ~I2SCDR_I2CS")) and
            "pll172_restore_modified_state(true);" in run,
            "rollback or restoration mismatch is not fully fail-silent")
    require("PLL172_WRITE_SANITIZE    (CPPCR1_PLL1S | CPPCR1_LOCK)" in diag and
            "old_programming = pll172_record->before_cppcr1 & ~PLL172_WRITE_SANITIZE" in run and
            "PLL172_QUAL_SAW_LOW" in run,
            "rollback write sanitization or fresh-lock qualification is incomplete")
    require("fiiox5_pll172_diag_reserved()" in pcm and
            "fiiox5_usb_pll172_probe_ready" in usb and
            "usb_host_present" in body(usb, "fiiox5_usb_pll172_probe_ready"),
            "audio/USB reservation does not close queued worker races")
    require("irq_flags = disable_irq_save();" in run and
            run.index("pll172_record->error = pll172_preconditions((uint32_t)irq_flags);",
                      run.index("pll172_capture();")) <
            run.index("REG_GPIO_PXDATS(0)") and
            "after_usb_reset_generation" in diag and
            "PLL172_ERR_RESET" in run,
            "capture/reset race is not closed or retained")
    restore_call = run.index("pll172_restore_modified_state(false);")
    lifecycle_check = run.index("fiiox5_usb_reset_generation() !=",
                                run.index("PLL172_PHASE_ROLLBACK_LOCKED"))
    require(lifecycle_check < restore_call and
            "Keep the generation check and complete restoration" in run and
            "livegen=%lu" in diag,
            "running/terminal reset can cross restore or stale acceptance")
    require("pll172_mutation_started = true;" in run and
            "fiiox5_pll172_diag_usb_reset();" in usb_target and
            "if (pll172_mutation_started)" in
                body(diag, "fiiox5_pll172_diag_usb_reset"),
            "post-mutation UDC reset does not immediately fail silent")
    quiescence = body(diag, "pll172_quiescence_matches")
    require("if (!pll172_quiescence_matches())" in run and
            "PLL172_ERR_QUIESCE" in run and
            all(x in quiescence for x in (
                "pll172_gpio_state()", "REG_AIC_CR", "REG_AIC_I2SCR",
                "REG_CPM_I2SCDR", "REG_DMAC_DCCSR", "REG_DMAC_DTCR")),
            "safety-envelope readback is incomplete before target write")
    after_quiescence = run.index("if (!pll172_quiescence_matches())")
    target_irq = run.index("irq_flags = disable_irq_save();", after_quiescence)
    final_generation = run.index("fiiox5_usb_reset_generation() !=", target_irq)
    target_irq_restore = run.index("restore_irq(irq_flags);", target_write)
    require(after_quiescence < target_irq < final_generation < target_write <
            target_irq_restore,
            "quiescence-to-target generation/write edge is not IRQ-atomic")

    require(all(x in debug for x in (
                '"pll172-arm"', '"pll172-go "', '"pll172-status"',
                '"pll172-rec "', '"PLL172 QUEUED one-shot worker-delay=500ms')) and
            '"pll172-arm"' in host and '"pll172-status"' in host and
            'args.command == "pll172-go"' in host and
            '"pll172-require-pass"' in host and
            "read_pll172_record" in host and "pll172_checksum" in host and
            "final_status != status" in host and
            "words[41] != live_generation" in host,
            "target/host coherent record protocol is incomplete")
    require("PLL172_DIAGNOSTIC_MODEL_TESTS_OK" in __import__("subprocess").check_output(
                [sys.executable,
                 str(root / "x5-research/test_pll172_diag_model.py")],
                text=True),
            "executable fault-injection/host-attestation model failed")

    # Exact 12-MHz XTAL tuple: 12 MHz * 172 / (3 * 4) = 172 MHz.
    require((12_000_000 * 172) // (3 * 4) == 172_000_000,
            "offline PLL tuple arithmetic failed")

    print("PLL172_DIAGNOSTIC_TESTS_OK")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
