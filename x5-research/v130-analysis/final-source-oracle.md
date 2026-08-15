# Independent final v130 source/build advisory

## Inherited decisions

- v128/v129 remain rejected and must not be relaunched. v130 is only the one-shot, RAM-only, Dev-only unloaded PLL1 172-MHz discriminator.
- The CDC command may only queue a delayed worker. No UAC advertisement, alt setting, stream, divider value, FIFO, endpoint, or DMA activity is permitted.
- PA25/PB12 mute, AIC replay/TX-request gating, BCLK stop, and temporary `I2SCDR.I2CS` detachment are the approved safety envelope. Removing source detachment would be a safety regression; it is not scope drift.
- Preconditions/capture refusal and post-quiescence failure must not reach the target. Rollback, restore, lifecycle/reset, evidence-integrity, and ambiguous-lock failures are non-accepting and must end fail-silent.
- Packaging requires final source/model/host/build/verifier/disassembly GO. The immutable artifact itself is explicitly outside this review.

## Diagnosis

**Exact packaging verdict: NO-GO.** The clean build and most corrected source gates are coherent, but the reset-generation terminal edge remains unsound and the model specifically misses that edge. This can allow a stale clean `PASS` record after a later UDC reset, contrary to the acceptance contract.

### Gates that pass

- **Capture edge / zero-write refusal:** `firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c:483-517` repeats all mutable preconditions after capture with IRQs masked and performs the first mute write before restoring IRQs. A reset observed during capture refuses before diagnostic MMIO. Arm/queued precondition refusals are also zero-write.
- **Post-CE quiescence qualification:** `pll172-diag-fiio-x5.c:513-534` applies mute/AIC/BCLK/EXCLK detachment, waits 100 us, and requires readback through `pll172_quiescence_matches()` before `CPPCR1` target programming. The readback covers both mute latches, exact owned AIC bits, stopped BCLK, detached source, unchanged CPCCR apart from CE, and idle/unchanged relevant DMA state (`:378-400`). Failure invokes full fail-silent and never reaches the target.
- **Fail-silent branches:** rollback timeout, non-GPIO restore mismatch, GPIO restore mismatch, quiescence mismatch, and detected generation mismatch all invoke `pll172_fail_silent()` (`:360-370,524-531,566-600,620-629`). Target timeout with qualified rollback is intentionally restored as the accepted clean-negative policy, not PASS.
- **Terminal record layout:** the retained KSEG1 record is 63 words/252 bytes, has sequence, phase complement, complete checksum, before/after AIC/DMA/GPIO/clock fields, and both arm and after-run reset generations (`pll172-diag-fiio-x5.c:77-176`). Ordered `sync` commits are compiled.
- **One-shot/context/scope:** ARM/GO are tokenized and terminal until reboot; GO only releases the semaphore, and the worker sleeps 500 ms (`:633-729`). Source and disassembly contain no `pll1_init`, 192-kHz setter, endpoint arm, FIFO access, `AIC_DR`, divider assignment, or DMAC write/start in the diagnostic. Temporary `I2SCDR` mutation is source-bit-only.
- **Compiled Serial-only:** `firmware/usb.c:120-140,277-307` pins every mode to Dev. Fresh compiled-object decoding returned exactly `(MSC,0),(HID,0),(Audio,0),(Serial,1),(Charge,0)` and Dev PID remains `0525:a4aa`. Audio/HID objects remain linked but are disabled before attach.
- **Build coherence:** `build/usb-mode-selector-v130-final/` is current (`make -q` returned 0), cleanly linked with only inherited unused-function warnings, entry `0x80004000`, o32/MIPS32 soft-float, empty undefined and NAND-mutation symbol lists, protected `audiobufend=0x81fff000`, and no LOAD overlap with recovery. Current hashes are ELF `62a7b9c0...c5e27`, image `43054ddb...9706`, ZIP `2898ee4a...94de`; the ZIP embeds the exact image. The contemporaneous verifier log names that same image hash and ends `PORT VERIFICATION PASSED`. The reviewed source SHA-256 is `f0ba788b...f086a`.

## Drift / contradiction check

### High blocker — terminal reset generation is not actually terminal-qualified

`pll172_capture_after()` reads `after_usb_reset_generation` at `pll172-diag-fiio-x5.c:442-469`. The worker compares it at `:620-629`, but only afterward publishes and checksums terminal phase at `:630`. A UDC reset can therefore occur after the generation read/comparison and before terminal commit. More importantly, `pll172_terminal()` and all subsequent status/chunk reads (`:744-786`) validate only state, phase, and checksum; they never compare the **live** `fiiox5_usb_reset_generation()` against the retained generation.

Consequently, a reset after the last capture can leave a checksum-valid state-4 `PASS` whose retained generations still match. `x5-research/x5-control.py:67-91` then reports `accepting=1`. This conflicts directly with the inherited rule that any reset ambiguity is non-accepting and with the positive acceptance requirement of unchanged terminal reset generation.

**Required closure:** terminal publication and its final generation snapshot/check need an IRQ-atomic edge as far as the UDC ISR permits, and terminal status/record availability must reject a live generation different from the retained arm/after generation. Failure records must remain retrievable, but no stale PASS may be presented as accepting.

### High blocker — reset during target/rollback may restore/unmute before being classified fail-silent

The only running-generation check is after `pll172_restore_modified_state(false)`, possible GPIO-latch restoration, and both restore comparisons (`pll172-diag-fiio-x5.c:573-620`). Thus a reset during the target or rollback interval can restore the I2S/AIC state and saved mute latches before `:621-629` notices the generation change and re-enters fail-silent state. The terminal state eventually becomes `LIFECYCLE_FAILED`, but it does not **remain** fail-silent throughout lifecycle ambiguity as required.

**Required closure:** after rollback qualification and before any AIC/I2S/GPIO restoration, check reset generation/readiness under the same lifecycle discipline. A changed generation must go directly to `LIFECYCLE_FAILED` plus full fail-silent without restoring or unmuting.

### High coverage blocker — the model encodes the faulty lifecycle ordering

`x5-research/test_pll172_diag_model.py:92-117` injects `during_run` only after core and GPIO restoration, then appends fail-silent. Its test at `:282-284` therefore cannot detect the source defect above. It also has no reset injection between after-generation capture and terminal publication/access. Quiescence gate cases, lock programming/second-sample faults, poll/deadline bounds, exact write sequences, restore failures, one-shot tokens, and host checksum corruption are otherwise materially covered.

### Medium — host strict verdict is calculated but not enforced by process exit

`x5-research/x5-control.py:67-140` now performs the right strict comparisons: clean PASS/error zero, unchanged retained generation, exact target/rollback programming, both low-edge/stable qualifications, bounded poll counts, and all before/after invariants. Status sequence/error and full checksum are coherently cross-checked. Failure records remain downloadable, which is correct.

However, `pll172-record` prints `accepting=0` and still exits successfully (`x5-control.py:581-587`). This is safe only if the live contract treats the explicit line as the verdict; automation could confuse successful evidence collection with acceptance. Add an explicit `--require-pass`/accept command or a nonzero acceptance result after saving the failure record. This is evidence hardening, secondary to the source lifecycle blockers.

### Build/process qualification

The final build evidence is internally coherent. A fresh independent full verifier rerun was not possible because no `bootloader.elf` currently exists anywhere in the tree, although the contemporaneous final verifier log includes boot checks, the exact current selector image hash, ZIP equality, and PASS. Retain the original verifier command and boot-build identity in the package so this attestation is reproducible.

## Recommendation

Keep v130's design and temporary source detachment unchanged, but **do not package this snapshot**. Narrowly close the two reset-generation ordering/access defects, expand the model at those exact edges, make strict host acceptance unmistakable, then create another clean coherent build and rerun the same focused tests, full verifier, hashes, ABI/symbol/map checks, and MMIO disassembly review. Only that rebuilt snapshot is eligible for packaging.

No UAC, SET_INTERFACE, divider/BCLK, stream, DMA, second PLL tuple, or hardware work is justified by these findings.

## Risks

- A `CPPCR1` or CE access may still hard-stall before software timeout; physical ROM remains the ultimate recovery path.
- X5 VBUS is not physically observable: `usb-jz4760.c:1370-1375` always reports inserted. Cable stability and continuous host observation remain mandatory operator conditions even after generation fixes.
- A valid v130 PASS would qualify only an unloaded, detached-consumer PLL172 excursion—not 192-kHz USB, dividers/BCLK, AIC/DAC, DMA, playback, audio quality, or bit-perfectness.
- The current full-verifier invocation cannot be independently reproduced from the retained tree because its bootloader input is absent.
- Runtime supervisor/intercom tooling was unavailable by configuration; no coordination-dependent success is claimed.

## Need from main agent

Enforce NO-GO for packaging until the terminal/live generation and pre-restore lifecycle edges are corrected and independently rebuilt/reviewed.

## Suggested execution prompt

> Correct v130 only: (1) detect reset-generation change after rollback and before any I2S/AIC/GPIO restoration, routing directly to `LIFECYCLE_FAILED` + full fail-silent; (2) make terminal generation publication/access race-safe so a live generation change can never expose a stale accepting PASS; (3) add model cases for reset before restore, between after-capture and terminal commit, and after terminal before/chunked host retrieval; (4) preserve downloadable negative records while adding an unmistakable strict-pass host mode. Do not alter PLL tuple, quiescence/source detachment, dividers, USB profile, stream, DMA, or hardware. Rebuild in a new clean mutable directory and rerun all final gates.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete severity-ranked findings cite pll172-diag-fiio-x5.c lifecycle/terminal lines, test_pll172_diag_model.py, x5-control.py, usb.c, usb-jz4760.c, and the exact final build/verifier/hash/disassembly outputs; residual risks and an exact packaging verdict are provided."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "PATH=/opt/rockbox-toolchain/bin:$PATH make -C build/usb-mode-selector-v130-final -q; SHA-256/ZIP equality/timestamp inspection",
      "result": "passed",
      "summary": "Build is current; image is 1,149,544 bytes with SHA-256 43054ddb...9706 and ZIP embeds identical bytes."
    },
    {
      "command": "python3 x5-research/test_pll172_diag_model.py; python3 x5-research/test_pll172_diag.py .; test_v130_dev_compiled.py against v130-final",
      "result": "passed",
      "summary": "Printed PLL172_DIAGNOSTIC_MODEL_TESTS_OK, PLL172_DIAGNOSTIC_TESTS_OK, and V130_COMPILED_DEV_SERIAL_ONLY_OK; audit found the lifecycle model omissions reported above."
    },
    {
      "command": "S24/direct24/microframe/prebuffer/UAC2-compiled/X5-Link focused suites",
      "result": "passed",
      "summary": "All corrected fresh invocations passed."
    },
    {
      "command": "Inspect build/usb-mode-selector-v130-final/verify-port.log, ELF/readelf/nm/map, build warnings, and pll172/USB disassembly",
      "result": "passed",
      "summary": "Contemporaneous verifier ends PORT VERIFICATION PASSED for current image; entry/soft-float/undefined/NAND/recovery/Serial-only/MMIO checks are coherent."
    },
    {
      "command": "Fresh full verify-port.py rerun",
      "result": "not-run",
      "summary": "No bootloader.elf is currently retained anywhere in the tree; the existing final verifier log was audited instead."
    },
    {
      "command": "python3 -m py_compile v130 host/tests; selected git diff --check; git diff --cached --name-only",
      "result": "passed",
      "summary": "Python sources compile, selected diffs have no whitespace errors, and no staged files exist."
    },
    {
      "command": "Hardware/USB/card/NAND operations",
      "result": "not-run",
      "summary": "Explicitly prohibited by the task."
    }
  ],
  "validationOutput": [
    "Packaging verdict: NO-GO.",
    "Build mechanics/profile/verifier/disassembly verdict: coherent PASS, subject to retained boot-input reproducibility note.",
    "Source SHA-256 f0ba788b230dfcd7d070f566e3434099f782ad88440726a9667cce32804f086a.",
    "ELF/image/ZIP SHA-256: 62a7b9c0...c5e27 / 43054ddb...9706 / 2898ee4a...94de.",
    "Post-CE quiescence and no-target refusal branches are present; terminal lifecycle generation remains blocking."
  ],
  "residualRisks": [
    "A reset after retained after-generation capture can leave a stale checksum-valid accepting PASS because terminal access does not compare live generation.",
    "A reset during target/rollback can allow restoration/unmute before late lifecycle detection reasserts fail-silent state.",
    "The executable model injects running reset only after restoration and has no terminal-generation race case.",
    "The host prints but does not process-enforce accepting=0, and the retained tree lacks the bootloader input needed to rerun the full verifier.",
    "A blocking PLL/CE MMIO transaction may still require physical ROM recovery."
  ],
  "noStagedFiles": true,
  "diffSummary": "Read-only advisory; no source, test, build, artifact baseline, or hardware state was changed. Only this mandated report was written.",
  "reviewFindings": [
    "high: firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c:620-630,744-786 - generation is sampled before terminal commit and terminal/status/record access never rejects a later live generation change, permitting stale PASS acceptance.",
    "high: firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c:573-629 - running reset is checked only after core/GPIO restoration, so lifecycle ambiguity can transiently restore/unmute instead of remaining fail-silent.",
    "high: x5-research/test_pll172_diag_model.py:92-117,282-284 - running reset is injected only after restoration and terminal-generation races are not modeled.",
    "medium: x5-research/x5-control.py:67-140,581-587 - strict acceptance logic is correct, but non-accepting evidence collection still exits successfully without a require-pass mode.",
    "correct: pll172-diag-fiio-x5.c:483-534 - capture-edge check and post-CE quiescence readback block target writes on observed precondition/quiescence failure.",
    "correct: firmware/usb.c:120-140,277-307 and build/usb-mode-selector-v130-final/usb-dev-lock.dis - compiled startup enables only Serial under Dev 0525:a4aa.",
    "correct: build/usb-mode-selector-v130-final - clean coherent current image/ZIP, ABI/symbol/map checks, contemporaneous full verifier PASS, and reviewed worker MMIO/call allowlist."
  ],
  "manualNotes": "No hardware was accessed. Runtime intercom tooling was unavailable by configuration."
}
```
