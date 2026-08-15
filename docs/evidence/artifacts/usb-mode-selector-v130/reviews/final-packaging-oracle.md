# v130 final packaging oracle

## Inherited decisions

- v128/v129 remain rejected and must not be relaunched.
- v130 remains a RAM-only, one-shot, Serial-only Dev diagnostic: no UAC stream, divider value, FIFO, endpoint, or DMA mutation.
- Packaging requires lifecycle loss before target to fail silent without programming PLL172; saved-IE, pre-restore, terminal/livegen, scope, and clean-build gates must remain intact.
- This decision is read-only and packaging-only. It does not authorize hardware.

## Diagnosis

**Exact decision: immutable v130 packaging GO.**

The prior quiescence-to-target blocker is closed in the exact current source and compiled package build.

### Concrete findings

- **No blocker — final target edge is IRQ-atomic.** `firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c:546-569` disables IRQs after the multi-register quiescence readback, then checks reset generation and `fiiox5_usb_pll172_probe_ready()`. On success, QUIESCED and BEFORE_TARGET are committed, target `CPPCR1` is written/read, AFTER_TARGET is committed, and CPCCR.CE is applied before IRQ restoration. Package disassembly confirms the same order at `build/usb-mode-selector-v130-package/pll172-diag.dis` offsets `0x354..0x400`: disable → generation/readiness → phases → target store at `0x3dc` → CE store at `0x3fc` → CP0 Status restore at `0x400`.
- **No blocker — mismatch is terminal fail-silent/no-target.** Source `:550-561` sets `PLL172_ERR_RESET`, `PLL172_LIFECYCLE_FAILED`, retained state, full `pll172_fail_silent()`, after/terminal evidence, and returns. The target write begins only at `:565`, so the mismatch branch cannot reach it.
- **No blocker — exact model injection exists.** `x5-research/test_pll172_diag_model.py:103-107,276-282` injects `reset_stage="before_target"` after the earlier quiescence-generation sample and requires `LIFECYCLE_FAILED`, fail-silent, and no `CPPCR1_TARGET`. The model passes.
- **No regression — saved IE remains correct.** `pll172-diag-fiio-x5.c:512-529` passes the saved pre-mask CP0 Status returned by `disable_irq_save()` into `pll172_preconditions()` and performs both first mute writes before restoring IRQs. Package disassembly preserves the saved status and later restores it.
- **No regression — later lifecycle boundaries remain closed.** The post-rollback generation/readiness check precedes all core/GPIO restoration under IRQ mask (`:604-638`). Final after-snapshot, lifecycle conversion, fail-silent handling, and terminal commit remain IRQ-atomic (`:666-681`). Status still publishes `livegen` (`:823-842`), while `x5-research/x5-control.py:67-145` requires two identical terminal statuses, exact record/checksum coherence, and equal armed/after/live generations.
- **No regression — scope remains narrow.** `x5-research/test_pll172_diag.py` and the compiled-profile test confirm Serial-only Dev and no divider/BCLK-start/DMA/endpoint/FIFO/data mutation. The diagnostic object call/store audit contains only the inherited mute, AIC/BCLK gate, source select, CPPCR1/CE, rollback, restore, retained-record, and bounded helper paths. Linked dormant DAC/HID code does not change the compiled runtime policy.
- **No blocker — exact package build is current and coherent.** `make -q` passes; source/tests predate the package object/ELF. Focused model/structural/compiled-profile tests and a fresh full verifier pass. ELF is entry `0x80004000`, MIPS32/o32 soft-float, with empty undefined and NAND-mutation symbol reports. Only six inherited non-v130 unused-function warnings appear. SHA-256: ELF `ba6ded10...f86e`, image `34f1841e...22d0`, ZIP `72692339...9bfa`; ZIP member `.rockbox/rockbox.x5` is byte-identical to the standalone image.

## Drift / contradiction check

- The previous assumption that quiescence success alone was sufficient has been explicitly revised: current source adds a second IRQ-masked generation/readiness gate immediately before target.
- No inherited safety mechanism was removed. Saved-IE, pre-restore rejection, terminal/livegen attestation, UDC fail-silent hook, tuple, timeout, rollback, and mutation allowlist remain intact.
- The model now matches the corrected source edge rather than claiming coverage only for an earlier reset point.
- Repository documentation still describes v130 as pending packaging; that is consistent before artifact creation. Creating the immutable artifact must update `BUILD_STATUS.md`, `AGENTS.md`, `SUMAR.md`, and the artifact README in the same packaging turn.

## Recommendation

Proceed with immutable packaging from the exact `build/usb-mode-selector-v130-package` outputs and hashes above. Do not rebuild or alter the candidate while copying it into a new immutable artifact directory. Run the normal post-package hash/ZIP/disassembly/documentation review before any separate hardware decision.

This is **packaging GO, not hardware GO**.

## Risks

- Hardware-only: a CPPCR1 or CE write could hard-stall the CPU before software poll/tick bounds can act; physical ROM recovery remains necessary.
- Hardware-only: concurrent UDC-reset fail-silent behavior has not been exercised live.
- Physical cable/VBUS stability is not independently sensed; generation/readiness are software evidence.
- Retained SDRAM evidence may be lost on physical reset, so missing evidence after a hard failure remains inconclusive.
- A future strict PASS would qualify only the unloaded, detached-consumer PLL172 excursion—not 192-kHz USB/audio, dividers, BCLK, AIC/DAC, DMA, playback, or bit-perfectness.

## Need from main agent

No source decision is required. Preserve this packaging-only boundary and perform the repository-mandated immutable artifact/documentation review before considering hardware.

## Suggested execution prompt

No implementation handoff is warranted; the source blocker is closed. Packaging is a parent-controlled release operation, not a new code task.

Runtime coordination note: the configured child tool allowlist did not provide the requested `intercom` extension. No coordination-dependent work is claimed.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete path/line and package-disassembly findings show the corrected IRQ-masked target edge, lifecycle-failed/no-target mismatch path, exact before_target model injection, preserved regression gates, and no remaining packaging blocker."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>",
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "python3 x5-research/test_pll172_diag_model.py && python3 x5-research/test_pll172_diag.py . && python3 x5-research/test_v130_dev_compiled.py --source . --build-dir build/usb-mode-selector-v130-package",
      "result": "passed",
      "summary": "Printed PLL172_DIAGNOSTIC_MODEL_TESTS_OK, PLL172_DIAGNOSTIC_TESTS_OK, and V130_COMPILED_DEV_SERIAL_ONLY_OK."
    },
    {
      "command": "python3 x5-research/verify-port.py --source . --app-build build/usb-mode-selector-v130-package --selector-build build/usb-mode-selector-v130-package --boot-build build/boot-v60 --tool-prefix mipsel-elf-",
      "result": "passed",
      "summary": "Fresh verifier ended PORT VERIFICATION PASSED."
    },
    {
      "command": "PATH=/opt/rockbox-toolchain/bin:$PATH make -C build/usb-mode-selector-v130-package -q",
      "result": "passed",
      "summary": "Exact package build dependencies are current."
    },
    {
      "command": "sha256sum package ELF/image/ZIP; extract .rockbox/rockbox.x5; cmp against standalone image",
      "result": "passed",
      "summary": "Hashes match final-hashes.txt and the corrected ZIP member is byte-identical to rockbox.x5."
    },
    {
      "command": "unzip -p ... .rockbox/rockbox.fiio_x5 | cmp ...",
      "result": "failed",
      "summary": "Initial validation guessed a nonexistent ZIP member name; no project file changed. Follow-up listed the archive and successfully compared the actual .rockbox/rockbox.x5 member."
    },
    {
      "command": "source and package disassembly audit of pll172 target edge, saved IE, pre-restore, terminal/livegen, MMIO scope, ABI/symbol/warning evidence",
      "result": "passed",
      "summary": "Source and compiled ordering agree; no narrow-scope or lifecycle regression found."
    },
    {
      "command": "git diff --cached --quiet",
      "result": "passed",
      "summary": "No staged files."
    },
    {
      "command": "Hardware/USB/card/NAND operations",
      "result": "not-run",
      "summary": "Explicitly out of scope and prohibited."
    }
  ],
  "validationOutput": [
    "Immutable-packaging verdict: GO.",
    "Target decision through CPPCR1+CE is one IRQ-masked software edge.",
    "Mismatch is LIFECYCLE_FAILED + fail-silent + no target programming.",
    "Exact before_target injection passes and forbids CPPCR1_TARGET.",
    "Saved-IE, pre-restore, terminal/livegen, Serial-only scope, make -q, focused tests, ABI/symbol checks, ZIP equality, and PORT VERIFICATION PASSED remain intact.",
    "rockbox.x5: 1,150,024 bytes, SHA-256 34f1841e1bd03ccfdf7eb7d01d9ad605cbd65df2771788cbc6b9226e94fd22d0."
  ],
  "residualRisks": [
    "Hardware-only CPPCR1/CE hard-stall risk remains untested.",
    "Concurrent live UDC-reset fail-silent behavior and retained-evidence survival remain unvalidated.",
    "Software readiness is not independent physical VBUS sensing.",
    "A strict v130 PASS would not qualify 192-kHz audio or downstream clock/data paths."
  ],
  "noStagedFiles": true,
  "diffSummary": "Read-only final rereview; no source, test, or package build output was changed. Only the mandated progress and oracle report files were written.",
  "reviewFindings": [
    "no blocker: firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c:546-569 and build/usb-mode-selector-v130-package/pll172-diag.dis:0x354-0x400 - generation/readiness through target CPPCR1+CE is IRQ-masked.",
    "no blocker: firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c:550-561 - mismatch becomes LIFECYCLE_FAILED, reasserts fail-silent, publishes terminal evidence, and returns before target.",
    "no blocker: x5-research/test_pll172_diag_model.py:103-107,276-282 - exact before_target injection requires lifecycle failure, fail-silent, and no CPPCR1_TARGET.",
    "no regression: pll172-diag-fiio-x5.c:512-529,604-681 and x5-research/x5-control.py:67-145 - saved IE, pre-restore lifecycle guard, terminal publication, and livegen strict acceptance remain intact.",
    "no regression: build/usb-mode-selector-v130-package - current clean build, Serial-only compiled policy, narrow MMIO scope, ABI/symbol/hash/ZIP checks, focused tests, and full verifier pass."
  ],
  "manualNotes": "Packaging GO only; no hardware authorization. Intercom was unavailable under the runtime child-tool configuration."
}
```
