# v130 packaging oracle

## Inherited decisions

- v128/v129 remain rejected and must not be relaunched. v130 is only a RAM-only, Serial-only Dev `0525:a4aa`, one-shot unloaded PLL1 172-MHz discriminator.
- The serial command may only queue a worker and return before MMIO. No UAC advertisement, stream, divider value, FIFO, endpoint, or DMA mutation is allowed.
- PA25/PB12 mute, AIC replay/TX-request gating, BCLK stop, and temporary source-only `I2SCDR.I2CS` detachment are approved safety scaffolding, not scope drift.
- A reset before mutation must refuse without diagnostic MMIO. A reset after mutation must immediately enforce fail-silent, must not cross restore/unmute, and must make host acceptance impossible.
- Packaging requires coherent current source/build, focused/model/compiled-profile tests, full verifier, ABI/symbol/map/ZIP checks, and independent source/disassembly GO. No hardware is permitted at this gate.

## Diagnosis

### Exact verdict

**Immutable v130 packaging: NO-GO.**

The saved-IE liveness bug is fixed, the pre-restore and terminal/live-generation fixes are coherent, and build scope/coherence pass. One lifecycle race remains between the quiescence generation check and the first target `CPPCR1` write. It contradicts the model's claimed post-mutation-reset behavior and is a source-level packaging blocker.

### Blocker: reset can occur after the quiescence generation read yet still reach PLL172

`pll172_quiescence_matches()` starts by calling `pll172_preconditions()`, which checks reset generation and host readiness, then performs the remaining GPIO/AIC/I2S/CPCCR/DMA reads with interrupts enabled (`pll172-diag-fiio-x5.c:390-411`). After it returns true, the worker commits `QUIESCED`/`BEFORE_TARGET` and writes target `CPPCR1` without another IRQ-atomic generation check (`:536-552`).

A concrete interleaving is therefore possible:

1. `pll172_preconditions()` observes the armed generation and returns zero.
2. A UDC reset fires while the remaining quiescence reads are in progress. The ISR increments generation and `fiiox5_pll172_diag_usb_reset()` reapplies the exact fail-silent envelope (`:380-388`; `usb-jz4760.c:1178-1183`).
3. Those remaining readbacks can still all match, precisely because the ISR restored mute/gate/BCLK-stop/source-detach state.
4. `pll172_quiescence_matches()` returns true and the worker writes `0x560e0080` despite lifecycle loss.

Rollback and the later pre-restore generation check will eventually classify the result as `LIFECYCLE_FAILED`, and no unmute occurs, so this is not an analog fail-silent escape. It is nevertheless a forbidden target-excursion-after-reset edge. It conflicts with the stated immediate pre-target lifecycle gate and with the executable model: the model injects `after_first_mute` before its single generation comparison and explicitly requires that `CPPCR1_TARGET` is never reached (`test_pll172_diag_model.py:90-104,261-270`). It has no injection after generation validation but before the target write.

The narrow closure is to make a final generation/readiness decision and the target-write edge one IRQ-masked software generation, or equivalently latch reset cancellation in the ISR and consume it under IRQ exclusion immediately before target programming. Add an executable model case at that exact edge. Do not change tuple, timeout, quiescence MMIO, or rollback.

### Gates that pass

- **Saved-IE liveness is fixed.** The worker saves `irq_flags = disable_irq_save()` and passes that saved pre-mask status to `pll172_preconditions((uint32_t)irq_flags)` (`pll172-diag-fiio-x5.c:508-529`). Compiled `disable_interrupt_save` returns the old CP0 Status before clearing IE; the first PA25/PB12 writes are reachable and occur before IRQ restore. The old “test already-cleared live IE” contradiction is gone.
- **Capture/reset zero-write edge is fixed as far as the IRQ generation can observe it.** Capture is followed by a final masked precondition check; an observed capture-time reset refuses before `pll172_mutation_started` and before the first mute write (`:505-529`).
- **Post-rollback reset cannot cross restore/unmute.** Generation/readiness is checked under IRQ mask before `pll172_restore_modified_state(false)`; core restore, comparison, GPIO restoration, and comparison stay masked (`:587-621`). A mismatch routes directly to lifecycle failure plus full fail-silent.
- **Terminal publication and host attestation are hardened.** The after snapshot, generation comparison, lifecycle conversion, checksum/terminal commit are IRQ-atomic (`:649-664`). Status includes `livegen`. The host requires two byte-identical terminal status snapshots around all 63 record words, validates header/status/checksum coherence, compares retained arm/after/live generations, and accepts only clean state 4 with exact lock and restoration invariants (`x5-control.py:67-145`). `pll172-require-pass` saves negative evidence and then exits nonzero (`:586-594`).
- **UDC ISR hook is compiled and ordered correctly.** `udc_reset()` increments generation before calling `fiiox5_pll172_diag_usb_reset()`, before core reset handling. The hook performs only the centralized bounded MMIO fail-silent envelope after `mutation_started`; it leaves pre-mutation reset zero-write.
- **No functional scope drift.** The diagnostic object has no divider assignment, `AIC_DR`, FIFO, endpoint, stream, or DMAC-channel write/start. Hardware mutations are limited to PA25/PB12 latches, `AIC_CR.ERPL|TDMS`, `AIC_I2SCR.STPBK`, source-only `I2SCDR.I2CS`, CPCCR CE, and target/rollback CPPCR1. UAC/direct-24 code remains linked from v129 but compiled driver policy is exactly `(MSC,0),(HID,0),(Audio,0),(Serial,1),(Charge,0)` under Dev PID `0525:a4aa`.
- **Build is coherent.** `make -q` returns 0; current source predates the release objects/ELF. Focused structural/model/compiled-Dev tests pass. A fresh full verifier run ends `PORT VERIFICATION PASSED`. ELF entry is `0x80004000`, MIPS32/o32 soft-float, with empty undefined and NAND-mutation symbol results. The ZIP is valid and embeds the exact standalone image.

## Drift / contradiction check

- There is no UAC, divider, DMA, endpoint, or streaming drift in v130 runtime behavior.
- Temporary I2S source detachment and AIC/BCLK/mute writes must not be removed merely to call the probe “PLL-only”; they are inherited safety requirements.
- The quiet assumption that the ISR hook alone cancels the worker is false. It restores fail-silent hardware but does not latch cancellation or change worker state. The worker can therefore pass the remaining quiescence reads and reach target programming in the interleaving above.
- Current structural/model tests pass but do not cover this sub-edge, so their PASS cannot override the source contradiction.

## Recommendation

Keep packaging and hardware **NO-GO**. Add exactly one pre-target lifecycle closure under IRQ exclusion and one matching model fault injection, then rebuild in a new clean mutable build directory and rerun the same full gate. No broader redesign is warranted.

After that correction, a separate independent source/disassembly review should decide packaging. Packaging GO would still not be hardware GO; the packaged artifact requires its own final review under repository policy.

## Risks

Residual hardware-only risks after the software blocker is closed:

- A `CPPCR1` or CPCCR CE transaction can hard-stall the CPU before software poll/tick bounds can help; physical ROM recovery remains the ultimate route.
- The UDC ISR's fail-silent CE/source-detach sequence is statically bounded but has never been exercised on hardware during a concurrent PLL transition.
- X5 physical VBUS is not independently observable (`usb_detect()` reports inserted); cable stability remains an operator condition, while bus generation/host-ready state are only software evidence.
- Retained SDRAM evidence may not survive a physical reset, so missing retained data after a hard failure is inconclusive.
- Even a strict v130 PASS proves only an unloaded, detached-consumer PLL172 excursion. It does not qualify dividers/BCLK, 192-kHz USB, UAC, AIC/DAC, DMA, playback, audio quality, or bit-perfectness.

## Need from main agent

Enforce packaging NO-GO and authorize only the narrow pre-target reset-cancellation fix and model case. No hardware decision is appropriate yet.

## Suggested execution prompt

> Correct v130 only: close the reset race after `pll172_preconditions()` inside quiescence and before `REG_CPM_CPPCR1 = PLL172_TARGET_CPPCR1`. Make the final generation/host-ready decision and target-write edge IRQ-atomic (or use an ISR-latched cancellation checked under IRQ exclusion), routing any mismatch to `LIFECYCLE_FAILED` plus full fail-silent without target programming. Add a model injection for reset after generation validation but before target and require no `CPPCR1_TARGET`. Preserve the saved-IE fix, terminal/livegen double-status protocol, tuple, timeout, quiescence/source detachment, rollback, Serial-only profile, and all no-divider/no-DMA/no-UAC constraints. Rebuild in a fresh versioned mutable directory and rerun focused tests, full verifier, ZIP/hash/ABI/symbol/map and disassembly gates. No hardware.

Runtime coordination note: the requested `intercom` extension was unavailable by configuration; no coordination-dependent success is claimed.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "not-satisfied",
      "evidence": "Scope remains narrow and Serial-only, but pll172-diag-fiio-x5.c:390-411,536-552 permits a UDC reset after the quiescence generation read to be followed by target CPPCR1 programming; the requested lifecycle containment is incomplete."
    },
    {
      "id": "criterion-2",
      "status": "satisfied",
      "evidence": "Independent source/object/build/host review, fresh focused tests and full verifier, exact hashes/ZIP/ABI/symbol evidence, a concrete reset interleaving, and residual hardware-only risks are recorded."
    }
  ],
  "changedFiles": [
    "firmware/SOURCES",
    "firmware/export/config/fiiox5.h",
    "firmware/usb.c",
    "firmware/target/mips/ingenic_jz47xx/usb-jz4760.c",
    "firmware/target/mips/ingenic_jz47xx/pcm-jz4760.c",
    "firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.c",
    "firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c",
    "firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.h",
    "x5-research/x5-control.py",
    "x5-research/verify-port.py",
    "x5-research/BUILD_STATUS.md",
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [
    "x5-research/test_pll172_diag.py",
    "x5-research/test_pll172_diag_model.py",
    "x5-research/test_v130_dev_compiled.py"
  ],
  "commandsRun": [
    {
      "command": "PATH=/opt/rockbox-toolchain/bin:$PATH python3 x5-research/test_pll172_diag.py . && python3 x5-research/test_pll172_diag_model.py && python3 x5-research/test_v130_dev_compiled.py --source . --build-dir build/usb-mode-selector-v130-release",
      "result": "passed",
      "summary": "Printed PLL172_DIAGNOSTIC_TESTS_OK, PLL172_DIAGNOSTIC_MODEL_TESTS_OK, and V130_COMPILED_DEV_SERIAL_ONLY_OK; review identified the finer quiescence-to-target reset edge absent from the model."
    },
    {
      "command": "PATH=/opt/rockbox-toolchain/bin:$PATH make -C build/usb-mode-selector-v130-release -q",
      "result": "passed",
      "summary": "Returned 0; release build dependencies are current."
    },
    {
      "command": "PATH=/opt/rockbox-toolchain/bin:$PATH python3 x5-research/verify-port.py --source . --app-build build/usb-mode-selector-v130-release --selector-build build/usb-mode-selector-v130-release --boot-build build/boot-v60 --tool-prefix mipsel-elf-",
      "result": "passed",
      "summary": "Fresh run ended PORT VERIFICATION PASSED and attested the exact current selector image."
    },
    {
      "command": "SHA-256, cmp, unzip -t/embedded-image equality, mipsel-elf-readelf/nm/map, build-warning, and diagnostic/UDC disassembly audits",
      "result": "passed",
      "summary": "ELF/image/ZIP hashes match retained evidence; ZIP embeds the exact image; entry 0x80004000, soft-float, no undefined/NAND mutation symbols, protected recovery map, Serial-only driver policy, and bounded MMIO scope verified."
    },
    {
      "command": "git diff --cached --quiet and targeted git diff --check",
      "result": "passed",
      "summary": "No staged files; reviewed v130-related tracked diffs have no whitespace errors."
    },
    {
      "command": "Hardware/USB/card/NAND operations",
      "result": "not-run",
      "summary": "Explicitly prohibited by the task."
    }
  ],
  "validationOutput": [
    "Packaging verdict: NO-GO.",
    "Saved-IE liveness, pre-restore generation guard, terminal IRQ-atomic publication, livegen double-status attestation, require-pass nonzero behavior, and UDC fail-silent hook are present.",
    "rockbox.elf SHA-256 457d82d65b8fc244073726bb7926f9edb3ba885156a85a754469d970f4a128e6.",
    "rockbox.x5 SHA-256 f22d16e024a0598eba88b4eb7560e142d2c8c69921fc2c785830fde66789f2a9, size 1,149,896 bytes.",
    "rockbox.zip SHA-256 cf11257053c1ff1cd4e04156b802e65e92ad121d9cfcf72f40643d097abc27e5; embedded image is byte-identical.",
    "PORT VERIFICATION PASSED; focused tests and make -q passed."
  ],
  "residualRisks": [
    "Software blocker: reset after the quiescence generation read can still reach target CPPCR1 before later lifecycle rejection.",
    "Hardware-only: CPPCR1/CE may hard-stall before software timeout and require physical ROM recovery.",
    "Hardware-only: concurrent UDC-reset fail-silent behavior and retained SDRAM persistence remain unvalidated.",
    "Hardware-only: physical cable presence is not directly sensed.",
    "A future PASS qualifies only unloaded PLL172, not 192-kHz audio or downstream clock/data paths."
  ],
  "noStagedFiles": true,
  "diffSummary": "v130 narrowly adds a target-gated delayed PLL172 diagnostic, Serial-only runtime lock, PCM reservation, UDC generation/fail-silent lifecycle handling, retained evidence, strict host acceptance, and focused tests. This review made no implementation or hardware changes; only the mandated report was written. One pre-target lifecycle race blocks packaging.",
  "reviewFindings": [
    "blocker: firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c:390-411,536-552 - generation is checked at the start of multi-read quiescence validation, not atomically with the target write; an ISR reset can restore matching fail-silent state and the worker can still program PLL172.",
    "coverage gap: x5-research/test_pll172_diag_model.py:90-104,261-270 - after_first_mute reset is injected before the only modeled generation comparison; no reset-after-generation-before-target edge is exercised.",
    "correct: pll172-diag-fiio-x5.c:508-529 - saved pre-mask CP0 status fixes the prior IE liveness bug and closes observed capture-time reset before first MMIO.",
    "correct: pll172-diag-fiio-x5.c:587-664 - pre-restore lifecycle guard and terminal publication are IRQ-atomic; host livegen makes later reset non-accepting.",
    "correct: x5-research/x5-control.py:67-145,586-594 - two identical statuses, exact 63-word checksum/header/invariant checks, retained/live generations, and explicit nonzero require-pass are enforced.",
    "correct: build/usb-mode-selector-v130-release - current clean build, exact ZIP equality, verifier/ABI/symbol/recovery checks, compiled Serial-only policy, and no divider/DMA/UAC runtime drift."
  ],
  "manualNotes": "No hardware was accessed. The working tree has extensive inherited line-ending/untracked port state, but the index is empty. Intercom was unavailable by runtime configuration."
}
```
