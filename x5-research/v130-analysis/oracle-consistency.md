# v130 consistency audit

Reviewed snapshot:

- `firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c` SHA-256 `4e3f1dd52ccd6f13931556de60b13cb3273e0cf1057b003abf6fc13da1fa0586`
- `build/usb-mode-selector-v130/rockbox.x5` SHA-256 `03ec4b69cf3acd7a0dba67651a83c4cb48d1aaa2d290c60bd3b23bc9d2e52ae1`
- Static/read-only audit only. No hardware, USB, card, or NAND action was performed.

## Inherited decisions

- v128 and v129 are rejected and must not be relaunched. Their common immediate failure happened before there was evidence that OUT or direct DMA began.
- v130 is Option A only: a RAM-only, Dev-only, one-shot unloaded PLL1 172-MHz excursion, performed by a dedicated worker after the CDC response. It must not advertise UAC/192 kHz, accept alt1, arm isochronous OUT, start AIC/DMA, change `I2SCDR` divisor bits or `AIC_I2SDIV`, or play data.
- Safety quiescence is allowed and required: analog mute latches, BCLK stop, replay/TX-request disable, and—per `stock-clock-forensics.md`—temporary I2S source detachment. Those are scaffolding, not additional hypotheses, and must be exactly restored only after qualified rollback.
- Both target and rollback waits must be bounded; rollback failure or any restoration mismatch must remain fail-silent. A passing unloaded excursion does not qualify 192-kHz USB/audio.
- Hardware remains prohibited until source/MMIO review, executable/model tests, compiled/disassembly audit, clean build/verifier, immutable artifact, and documentation gates pass.

## Diagnosis

The central architecture is mostly consistent with the reports:

- **Separate worker is real.** `pll172-go` only moves the state to `QUEUED` and releases a semaphore (`pll172-diag-fiio-x5.c:529-548`); the worker sleeps 500 ms before MMIO (`:464-471`). The compiled worker calls only semaphore/sleep, precondition, breadcrumb, wait, restore, and compare helpers. It does not call `pll1_init`, `fiiox5_pcm24_set_frequency`, USB endpoint receive, or a DMA-start helper.
- **Dev-only is credible at runtime, but not yet attested by a compiled descriptor test.** `firmware/usb.c:122-125` pins all mode requests to Dev, and `:283-304` enables serial while disabling mass storage, Audio, HID, and charging-only. The initial product is also Dev `0525:a4aa` (`firmware/export/config/fiiox5.h:152-157`). UAC2/HID/direct-24 code remains compiled (`fiiox5.h:94-105`; `build/usb-mode-selector-v130/rockbox.map` contains `usb_cdrv_audio` and `usb_cdrv_hid`), so runtime descriptor output still needs exact proof.
- **No stream/divider/DMAC start is present.** The worker never touches `AIC_I2SDIV`, DMAC channel programming, endpoint state, FIFO/data, or a stream buffer. It does change `I2SCDR.I2CS`, `AIC_CR.TDMS/ERPL`, `AIC_I2SCR.STPBK`, and mute latches (`pll172-diag-fiio-x5.c:362-370`). Therefore “PLL172 only” is valid only as **one causal discriminator with safety quiescence**, not as “the only MMIO writes are CPPCR1/CE.” `I2SCDR` source selection changes, but its divisor bits do not.
- **One-shot/token behavior is substantially present.** Only `IDLE` can arm, only the matching token in `ARMED` can queue, and terminal states never return to `IDLE` (`:488-548`). Preconditions are repeated in the worker before mutation (`:348-357`).
- **Lock qualification improves v129.** The target tuple is exact `0x560e0080`; programming fields are checked, poll count and tick deadline are bounded, a second high sample follows after 100 us, and no observed low edge becomes `PASS_AMBIGUOUS`, not `PASS` (`:235-276`, `:373-447`).

## Drift / contradiction check

### Blockers

1. **Critical — restoration mismatch is not fully fail-silent.** After rollback locks, the code restores I2S source, BCLK-stop state, and AIC replay/TX-request state before comparing them (`pll172-diag-fiio-x5.c:410-427`). If that comparison fails, `:429-434` only reasserts PA25/PB12. It does **not** stop BCLK again, clear `ERPL|TDMS`, or detach I2S from PLL1. This violates the inherited rule that *any* state mismatch remains muted, BCLK-stopped, replay/TX-request-disabled, and detached. The structural test only looks for the rollback-timeout branch and misses this separate failure branch (`x5-research/test_pll172_diag.py:117-121`).

2. **High — the retained/status evidence is below the exact report contract.** The record omits AIC `SR/I2SSR`, DMA clock/IRQ-enable state, GPIO function/direction snapshots, and the worker context indicator (`pll172-diag-fiio-x5.c:86-132,214-232`). `AIC_FR` is captured but never compared; GPIO direction is only a precondition; several complete before values have no corresponding retained after value (`:305-335,451-460`). `pll172-status` omits magic/version/sequence/start/end and most of those invariants, prints a stored checksum without recomputing it, and does not provide enough fields for the host to verify that checksum (`:556-593`). Thus a terminal string cannot attest that the breadcrumb is intact or that all required state was restored.

3. **High — the only v130 test is structural substring inspection, not the required behavior/model suite.** `x5-research/test_pll172_diag.py` does not execute target-success, target-timeout, success rollback, rollback-timeout, restoration-mismatch, stale-high/low-edge, deadline, disconnect/reset, or zero-write-refusal cases. It also does not validate the compiled Dev descriptor or compiled MMIO allowlist. Its current `PLL172_DIAGNOSTIC_TESTS_OK` result is useful lint, not hardware authorization.

4. **High process blocker — v130 exists as a mutable build but is absent from the canonical ledger and has no immutable artifact.** `build/usb-mode-selector-v130/rockbox.x5` exists, while `x5-research/BUILD_STATUS.md` ends at v129 and no `artifacts/usb-mode-selector-v130/` exists. Under `AGENTS.md`, no build may be launched or described as current/ready until the ledger, artifact README, hashes, and status documents agree. The accumulated `build.log` also contains obsolete warnings from earlier compiles, so it is not clean-build evidence for the reviewed final source even though later incremental rebuilds succeeded.

### Important residual gaps

- **Medium — deferred recovery is lost for this worker.** `fiiox5_return_to_hwstub()` marks a request deferred while PLL172 is queued/running (`debug-fiio_x5.c:47-56`), but only the headphone result path services that flag (`:677-679`). The PLL worker never services or explicitly clears it. A `hwstub` command during the 500-ms window can therefore disappear. Normal post-terminal retry works, but lifecycle behavior is not deterministic.
- **Medium — disconnect/reset and competing-probe behavior are undefined.** The worker rechecks logical mode/audio/DMA, but not configured host presence, serial connection, headphone-probe activity, or the pending sine flag (`pll172-diag-fiio-x5.c:184-211`). A bus disconnect during the delay does not necessarily change `usb_get_mode()`, so the excursion can proceed without a live evidence channel. This is exactly the lifecycle case the analysis report required tests for.
- **Medium — the breadcrumb has no explicit hardware-ordering barrier.** KSEG1 and volatile accesses reduce cache/compiler risk, but `pll172_commit()` writes the checksum without the `sync` used by existing retained markers (`pll172-diag-fiio-x5.c:146-168`). A reset-boundary forensic record should not rely on an unstated ordering assumption.
- **Terminology drift — do not call this literally “only PLL writes.”** The approved isolation requires quiescence and source detachment. Removing those writes merely to satisfy the phrase would conflict with `stock-clock-forensics.md` and reduce hardware safety. The correct claim is “one discriminator: unloaded PLL172 transition; no divider value, stream, endpoint, FIFO, or DMAC-channel mutation.”
- The three reports differ on timeout policy: stock forensics recommends a 5-ms TCU deadline and leaving audio stopped for the run, while the synthesis contract permits a 100-ms tick deadline and exact post-rollback restoration. Current code follows the synthesis contract. This choice must be stated in the artifact contract; structural lint must not silently present it as unanimous.

## Recommendation

**NO-GO for packaging as hardware-ready and NO-GO for any hardware run in the reviewed state.** Preserve Option A; do not pivot to deferred SET_INTERFACE, div2/BCLK, streaming, or a second tuple. The candidate is conceptually the right discriminator, but its failure containment and evidence are not yet sufficient for a one-attempt hardware experiment.

Narrow corrections before re-review:

1. Centralize a fail-silent quiesce routine and invoke it on rollback timeout **and every restore/integrity mismatch**; it must assert PA25/PB12, set `STPBK`, clear `ERPL|TDMS`, and select EXCLK without touching divisor bits.
2. Complete the retained before/after contract and comparisons, add ordered commits, and make the host validate a coherent terminal record (magic/version/sequence, phase complement, recomputed checksum, exact invariant set). `PASS_AMBIGUOUS` must remain explicitly non-accepting.
3. Define and test reset/disconnect/recovery behavior. Prefer abort-with-zero-writes if Dev is no longer configured before worker mutation; return explicit BUSY for `hwstub` while active rather than losing the request.
4. Add executable/model tests and compiled audits, not more source-string assertions. Then do a fresh clean build, full verifier/ABI/undefined/NAND audit, exact compiled serial-only descriptor test, and disassembled worker MMIO allowlist review.
5. Only after review GO, create immutable `artifacts/usb-mode-selector-v130/` and synchronize `BUILD_STATUS.md`, `AGENTS.md` current-state text, `SUMAR.md`, and the artifact README. No hardware action is part of this recommendation.

## Exact acceptance conditions

### Offline authorization conditions — all required

1. **Identity/profile:** compiled configuration descriptor under the actual startup path is exactly Dev `0525:a4aa`, per-interface class, serial interfaces only; no Audio, HID, MSC, charging-only, isochronous endpoint, UAC clock source, or 192-kHz range appears. Attempts to select every saved/UI mode remain Dev.
2. **Context/handshake:** ARM performs no clock/control MMIO; GO returns `QUEUED`; compiled worker is distinct from `usb_thread`; at least 250 ms separates queueing from first mutating MMIO.
3. **Mutation allowlist:** worker disassembly contains only the reviewed mute-latch writes, `AIC_CR` `ERPL|TDMS` gate, `AIC_I2SCR.STPBK`, `I2SCDR.I2CS` source bit, target/rollback `CPPCR1`, and `CPCCR.CE`. No `AIC_I2SDIV`, I2S divisor field, `AIC_DR`, FIFO flush, DMAC channel/global write, endpoint write/arm, sample-buffer access, audio setter, or NAND/card mutation.
4. **Zero-write refusal:** executable tests prove every precondition failure and disconnect-before-run reaches a terminal refusal with no mutating MMIO.
5. **One-shot:** tests cover wrong/malformed/replayed token, repeated arm/go in every state, reset/disconnect while armed and queued, and recovery request while queued/running/terminal. No second excursion is possible before reboot.
6. **Qualification/rollback:** model tests cover fresh low-to-high plus two stable reads, stale-high ambiguity, programming mismatch, poll cap, wall/tick deadline, target timeout, rollback success, rollback timeout, and every restoration mismatch.
7. **Fail-silent:** rollback timeout or any restore/checksum/state mismatch leaves both mutes asserted, BCLK stopped, replay/TX request disabled, I2S detached, no DMA/endpoint active, and a terminal failure breadcrumb. No branch may unmute before all non-GPIO and GPIO invariants pass.
8. **Evidence:** before/after record covers the report's minimum registers and GPIO modes; ordered writes, phase complement, sequence, and checksum are host-verifiable from one coherent terminal snapshot. `PASS_AMBIGUOUS` is not PASS.
9. **Build/package:** fresh clean build, entry `0x80004000`, MIPS soft-float, no undefined or NAND mutation symbols, full applicable verifier, full structural/model/descriptor tests, source/image hashes, immutable v130 artifact, exact parked-stub/image readback contract, ledger/docs synchronized, and independent final MMIO/disassembly GO.

### Future one-run interpretation — conditions, not authorization to act now

A v130 **positive acceptance** requires one and only one queued excursion yielding all of:

- terminal `PASS`, never `PASS_AMBIGUOUS`;
- target programming exactly `0x560e0080`, observed low then two qualified high samples;
- rollback low/lock qualification and exact old programming under the documented status-only mask;
- all retained invariants and checksum valid;
- Dev `0525:a4aa`, ping, UI, buttons, and LCD remain responsive;
- no noise, stream, endpoint, divider-value, FIFO, or DMAC activity;
- immediate controlled recovery succeeds and every one of the audited 12,692 hwstub bytes matches pre/post.

`TARGET_TIMEOUT + exact rollback` is a **clean negative result**, not positive v130 acceptance: reject PLL172/192 pursuit without retry. `PASS_AMBIGUOUS` is inconclusive and must not unlock a div2/BCLK candidate. Rollback timeout, mismatch, UI/USB loss, invalid breadcrumb, noise, or physical-ROM requirement rejects v130 and ends the line with no repeat.

## Risks

- A blocking CPPCR1/CE transaction can still wedge the CPU before software timeout; no code change can eliminate that hardware risk.
- A pass proves only an unloaded, detached-consumer PLL172 excursion. It says nothing about live-consumer ordering, 24.571-MHz MCLK, 12.286-MHz BCLK, 192-kHz USB, AIC/DAC, DMA IRQ context, audio quality, or low-bit integrity.
- Retained SDRAM may not survive the physical reset path; absent post-reset evidence remains inconclusive.
- Runtime bridge tooling reported the `intercom` extension unavailable by configuration, so no tool-dependent supervisor coordination is claimed.

## Need from main agent

No design pivot is needed. The main-agent decision is only whether to enforce the exact offline gates above before any packaging/hardware authorization. Oracle recommendation: **yes; keep hardware NO-GO until a new reviewed snapshot satisfies them.**

## Suggested execution prompt

No new executor handoff is warranted from this audit. Continue the existing v130 implementation/review stream with the narrow fail-silent, evidence, lifecycle, executable-test, and packaging corrections above; do not broaden scope or perform hardware actions.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Severity-ranked findings cite pll172-diag-fiio-x5.c, firmware/usb.c, fiiox5.h, debug-fiio_x5.c, test_pll172_diag.py, BUILD_STATUS.md, build log/map, and the three v130 reports; exact offline and future one-run acceptance conditions and residual risks are provided."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "Read mandatory project docs and the three v130 analysis reports",
      "result": "passed",
      "summary": "Reconstructed the v128/v129 evidence, Option A contract, call context, hardware constraints, and prohibited scope."
    },
    {
      "command": "Read current v130 source/config/host tool/structural test and inspect build map/log",
      "result": "passed",
      "summary": "Audited Dev hardlock, worker/token state machine, MMIO sequence, capture/restore/status, retained area, and build evidence."
    },
    {
      "command": "python3 x5-research/test_pll172_diag.py .",
      "result": "passed",
      "summary": "Printed PLL172_DIAGNOSTIC_TESTS_OK; audit finds this is structural lint and does not satisfy required behavior/model gates."
    },
    {
      "command": "mipsel-elf objdump/readelf/nm inspection of build/usb-mode-selector-v130/rockbox.elf",
      "result": "passed",
      "summary": "Entry is 0x80004000, ABI is soft-float, no undefined symbols were listed, and worker call/MMIO inspection found no stream/DMA/divider helper call."
    },
    {
      "command": "git diff --check on reviewed v130 files; git diff --cached --name-only",
      "result": "passed",
      "summary": "No whitespace errors in the selected diff and no staged files."
    },
    {
      "command": "Hardware/USB/card/NAND operations",
      "result": "not-run",
      "summary": "Explicitly prohibited by the task."
    }
  ],
  "validationOutput": [
    "Reviewed diag source SHA-256 4e3f1dd52ccd6f13931556de60b13cb3273e0cf1057b003abf6fc13da1fa0586.",
    "Reviewed build image SHA-256 03ec4b69cf3acd7a0dba67651a83c4cb48d1aaa2d290c60bd3b23bc9d2e52ae1.",
    "Runtime source pins serial-only Dev, and compiled worker has no direct stream/DMA/divider helper call.",
    "Hardware recommendation: NO-GO pending corrections and complete offline attestation."
  ],
  "residualRisks": [
    "A CPPCR1/CE MMIO transaction may hard-stall before any timeout can execute.",
    "The current restoration-mismatch branch does not fully re-quiesce AIC/I2S and is not fail-silent under the inherited contract.",
    "Current terminal status cannot independently verify the retained checksum or all required restored state.",
    "A successful unloaded excursion would not qualify any 192-kHz stream or downstream clock/audio behavior."
  ],
  "noStagedFiles": true,
  "diffSummary": "v130 adds a target-gated PLL172 diagnostic, delayed worker/token commands, Dev runtime hardlock, host commands, and structural lint over the v129 source; no immutable v130 artifact or canonical ledger entry exists yet. This audit changed only its required report artifact.",
  "reviewFindings": [
    "critical: firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c:410-434 - restoration mismatch reasserts only analog mutes and can leave BCLK/replay/TX request/source restored, violating fail-silent containment.",
    "high: firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c:86-132,214-232,305-335,556-593 - retained/status evidence omits required state and cannot host-verify its checksum coherently.",
    "high: x5-research/test_pll172_diag.py:34-134 - substring checks do not execute the required timeout/rollback/mismatch/lifecycle behaviors or compiled descriptor/MMIO contract.",
    "high: x5-research/BUILD_STATUS.md and build/usb-mode-selector-v130 - a mutable v130 build exists without the mandatory ledger entry or immutable artifact.",
    "medium: firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.c:47-56,677-679 - a hwstub request deferred during PLL172 is never serviced by the PLL worker.",
    "correct-with-qualification: firmware/usb.c:122-125,283-304 - runtime is serial-only Dev, but exact compiled descriptor evidence remains required because Audio/HID code is still linked.",
    "correct-with-qualification: firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c:362-391 - no divider value, endpoint, FIFO, or DMAC channel is changed; safety scaffolding does change I2S source/BCLK/AIC request bits, so the claim must not be phrased as PLL-only MMIO."
  ],
  "manualNotes": "No hardware action was taken. Intercom was unavailable by runtime configuration; no coordination success is claimed."
}
```
