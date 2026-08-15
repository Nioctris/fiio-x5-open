# Final oracle audit — corrected v130

## Inherited decisions

- v128/v129 are rejected and must not be relaunched. v130 remains Option A only: one RAM-only, Dev-only, unloaded PLL1 172-MHz excursion in a delayed worker, with no UAC advertisement, stream, divider value, FIFO, endpoint, or DMA activity.
- Muting PA25/PB12, clearing AIC replay/TX request, stopping BCLK, and temporarily selecting EXCLK with `I2SCDR.I2CS` plus CE are the safety envelope. They are not a second experimental hypothesis. The valid scope claim is **one discriminator with safety quiescence**, not “CPPCR1 is the only MMIO written.”
- Target and rollback must be bounded. Rollback failure, quiescence failure, restoration mismatch, reset ambiguity, or evidence-integrity failure must remain fail-silent and cannot be accepted.
- A v130 pass would qualify only an unloaded, detached-consumer PLL172 excursion. It would not qualify 192-kHz USB, div2/BCLK, AIC/DAC, DMA, playback, or bit-perfectness.
- No hardware launch is allowed before a clean final build, current full verifier, compiled/MMIO review, immutable artifact, synchronized evidence, and final independent GO.

## Diagnosis

The corrected implementation is substantially aligned with the intended discriminator:

- `firmware/usb.c:122-125,283-307` pins every selector request to Dev and enables Serial while disabling MSC, HID, Audio, and Charging before attach. `x5-research/test_v130_dev_compiled.py` passed and the current `usb.o` disassembly contains enable calls `(MSC,0),(HID,0),(Audio,0),(Serial,1),(Charge,0)`. PID remains Dev `0525:a4aa` in `firmware/export/config/fiiox5.h:151-158`.
- `debug-fiio_x5.c:1244-1277` only arms/queues/reports. `pll172-diag-fiio-x5.c:575-585` sleeps 500 ms in a distinct worker before calling the probe. The compiled worker call graph has no `pll1_init`, `fiiox5_pcm24_set_frequency`, endpoint receive, DMA-start, or data-path helper.
- The mutation sequence in `pll172-diag-fiio-x5.c:444-493` is scoped correctly: mute latches, `AIC_CR.ERPL|TDMS` gate, `AIC_I2SCR.STPBK`, source-only `I2SCDR.I2CS` detachment plus CE, target/rollback `CPPCR1` plus CE, then source/AIC/GPIO restoration. There is no `AIC_I2SDIV` assignment, I2S divisor change, `AIC_DR`, FIFO operation, DMA register assignment, endpoint arm, stream, or buffer access in this diagnostic.
- `pll172-diag-fiio-x5.c:319-350` provides poll and tick bounds, exact programming-field checks, two high samples separated by 100 us, and low-edge evidence. `PASS_AMBIGUOUS` remains distinct from PASS.
- Fail-silent handling is materially corrected. Both rollback timeout and either restoration mismatch call `pll172_fail_silent()` (`pll172-diag-fiio-x5.c:495-540`), which asserts both mutes, gates replay/TX request, stops BCLK, and selects EXCLK.
- The 64-word/256-byte record now covers before/after AIC, DMA, GPIO, clock, context, phases, complements and checksum; ordered KSEG1 commits use `sync` (`pll172-diag-fiio-x5.c:80-176`). Terminal chunk reads are checksum-gated and immutable (`:654-707`). The host recomputes the complete checksum (`x5-research/x5-control.py:60-112`).
- Reservation is published before mutable-state checking, remains until reboot, blocks ordinary PCM frequency/DMA starts and direct claim/start (`pcm-jz4760.c:62-72,193-230`), rejects active headphone/sine probes, and makes `hwstub` explicitly busy only while queued/running.

## Drift / contradiction check

### Reconciled disagreement

The earlier implementation review’s demand to remove all `I2SCDR` writes followed the older literal “PLL-only MMIO” wording. That demand should **not** govern the final design. `x5-research/v130-analysis/stock-clock-forensics.md` and the later consistency contract established consumer detachment as the safer envelope. Current source changes only `I2SCDR.I2CS`, preserves divider bits, applies detachment before the target phase, and restores/compares the full register. Removing it now would be a safety regression and would contradict the accepted detached-consumer experiment.

### Remaining findings

1. **High — lifecycle/reset evidence is not yet complete enough for an accepting PASS.** `pll172_preconditions()` checks the arm-time USB reset generation, but it runs before the approximately 30-register capture and retained-record commits (`pll172-diag-fiio-x5.c:436-451`). There is no final generation/host-ready check immediately before the first quiescence write and no `after_usb_reset_generation` in the terminal record. A reset after the check can therefore be absent from acceptance evidence. Also, X5 `usb_detect()` intentionally reports inserted without a mapped VBUS GPIO (`firmware/target/mips/ingenic_jz47xx/usb-jz4760.c`, the FIIO_X5 `usb_detect` branch), so `usb_inserted()`/`usb_host_present` cannot prove that a physically unplugged cable remains present. The model’s single `queued_preconditions=False` case does not cover reset/disconnect while armed, during capture, or after mutation begins. **Condition:** add a final pre-mutation generation/readiness check, retain the terminal generation, make any generation change non-accepting, and exercise armed/queued/capture/running reset cases. Physical cable stability must still be an explicit operator condition because VBUS is not observable.

2. **High — the safety envelope is written but not qualified before the PLL target.** After mute/AIC/BCLK/source writes and detach CE, code immediately records `QUIESCED` and proceeds (`pll172-diag-fiio-x5.c:452-466`). It does not read back both mute latches, cleared `ERPL|TDMS`, set `STPBK`, cleared `I2CS`, and still-idle DMA before `CPPCR1=0x560e0080`. A failed or unexpected gate write could therefore expose a live consumer while still being labelled quiesced. **Condition:** require a post-CE quiescence readback; on mismatch, record refusal, call full fail-silent, and perform no target write. Add fault-injection coverage for every gate/readback failure.

3. **High process blocker — current build/package evidence is not self-consistent.** The current `build/usb-mode-selector-v130/rockbox.x5` SHA-256 is `9840948f...57163`, but `.rockbox/rockbox.x5` inside `rockbox.zip` is the older `d5591a4e...45ba4`. A fresh verifier run against the current image failed exactly at “selector ZIP embeds the current image.” `verify-port.log` predates the final diagnostic source/image, and `build.log` is cumulative and retains an intermediate undefined-`BIT` link failure even though the later image links and `make -q` is clean. No immutable `artifacts/usb-mode-selector-v130/` exists. This alone keeps hardware NO-GO under repository policy.

4. **Medium — host attestation is coherent but not yet a complete acceptance evaluator.** `read_pll172_record()` validates terminal state class, phase complement, header and checksum, but does not compare record sequence/error (`words[2]`, `words[7]`) with the values parsed from status, decode the invariant fields, or distinguish an acceptable `PASS` from `PASS_AMBIGUOUS`/timeouts/refusal. Retrieving failure records must remain allowed, but a separate acceptance path should require state `PASS`, error zero, exact target/rollback qualification and all before/after invariants.

5. **Medium — the executable model is useful but remains a parallel toy model rather than execution of production C.** `x5-research/test_pll172_diag_model.py` covers zero-write queued refusal, fresh/stale locks, target/rollback timeouts, restoration failure, tokens, poll cap and host checksum parsing. It does not model second-sample failure, programming mismatch, split non-GPIO/GPIO restoration failures, quiescence readback, actual reset-generation transitions, or the production record layout beyond a hand-built 64-word sample. Keep the structural and disassembly audits; expand the model before attestation.

6. **Correct with qualification — compiled Serial-only policy is proven, not an exact emitted-descriptor dump.** The compiled test establishes the final startup driver enable policy and source/PID anchor. Because Audio/HID objects remain linked, the strongest artifact evidence should additionally retain an exact compiled configuration-descriptor parse showing only CDC Serial and no isochronous endpoint/UAC/HID/MSC interface. The inspected core emits descriptors only for enabled drivers, so this is an evidence hardening item, not evidence that UAC is presently exposed.

## Recommendation

**Current hardware verdict: NO-GO.** Preserve the present design and source-detachment decision; do not pivot to SET_INTERFACE, stream 192 kHz, div2/BCLK, or another PLL tuple. The implementation is close, but the reset/quiescence acceptance gaps and the objectively stale ZIP/verifier chain prevent an attested hardware authorization.

The narrow next move is:

1. add the final pre-mutation reset/readiness and quiescence-readback gates, retained terminal reset generation, and corresponding model cases;
2. strengthen host acceptance comparison without preventing collection of failure records;
3. produce a genuinely clean final build/package where ZIP and standalone image match;
4. rerun the full verifier after the last source/image, repeat ELF/ABI/undefined/NAND and compiled Serial/MMIO audits, then package immutable v130 and synchronize its README/hashes/status;
5. obtain one final independent source/disassembly GO before hardware.

No broader implementation handoff is warranted.

## Hardware GO conditions

Hardware may change from NO-GO to **one-run conditional GO** only when all of the following are true:

### Offline/source/package

- Both findings 1 and 2 are closed and executable tests cover their failure branches with zero target writes and full fail-silent state.
- Structural test, expanded executable model, compiled Serial-only/descriptor test, and a reviewed disassembly MMIO allowlist all pass.
- A fresh clean build has no v130-specific warnings/errors; `make -q` is zero; `rockbox.x5`, embedded ZIP image, hashes and verifier all refer to the same bytes.
- ELF entry is `0x80004000`, ABI is MIPS soft-float, undefined-symbol list is empty, no NAND mutation symbol is linked, and the image remains below `0x81fff000` with the parked stub at `0x82000000` untouched.
- Immutable `artifacts/usb-mode-selector-v130/` contains source diff<HOST_MOUNT>shot, complete clean logs, disassembly, hashes, exact test contract and stop conditions; `BUILD_STATUS.md`, `AGENTS.md`, `SUMAR.md` and artifact README agree.

### Pre-run/live contract

- One RAM-only launch only; no NAND/card write/probe, `fast-on`, playback, UAC/DAC mode, endpoint stream, or second clock tuple.
- Full 12,692-byte recovery stub and full v130 image are compared byte-for-byte before jump. Dev must enumerate only as `0525:a4aa`; exact Serial-only descriptors and baseline ping/UI/buttons/LCD must be healthy.
- Keep USB physically untouched and continuously observed. Any bus reset, identity loss, cable disturbance, noise, unexpected audio state, or precondition refusal aborts without retry.
- Arm once, queue the matching token once, and never issue another GO. Wrong/malformed commands must not be treated as a permitted second experiment.

### Positive acceptance

Only terminal `PASS` is accepting: state 4, terminal phase/complement valid, error zero, checksum valid, exact `0x560e0080`, target and rollback low-edge plus two-sample stability, unchanged reset generation, and exact before/after clock/AIC/DMA/GPIO invariants. Dev, UI/buttons/LCD and ping must remain continuously responsive. Then immediately request controlled hwstub and compare all 12,692 bytes exactly.

`TARGET_TIMEOUT` with exact rollback is a clean negative: reject PLL172/192 pursuit, no retry. `PASS_AMBIGUOUS` is inconclusive and cannot unlock a div2/BCLK candidate. Rollback timeout, quiescence/restore mismatch, invalid record, reset/USB/UI loss, noise, or physical-ROM requirement rejects v130 and ends this line. If physical ROM is required, recover once through the validated chain and verify the complete stub before any further payload.

## Risks

- A `CPPCR1` or CE MMIO transaction can still stall the CPU/interconnect before software polling executes; physical ROM remains the only ultimate recovery.
- PA25’s historical latch-high/pad-low observation means the line-mute electrical effect remains unqualified; digital AIC/BCLK/source gates are therefore important and must be read back.
- SDRAM breadcrumbs may not survive physical reset; absent post-reset evidence is inconclusive.
- Even a perfect v130 PASS says nothing about a live PLL consumer, 24.571-MHz MCLK, 12.286-MHz BCLK, 192-kHz transport, DMA IRQ context, DAC output or audio quality.
- Runtime coordination extension `intercom` was unavailable by configuration; no tool-dependent supervisor coordination is claimed.

## Need from main agent

Enforce the source/evidence/package gates above before authorizing hardware. No design pivot is needed.

## Suggested execution prompt

No executor handoff is warranted from this read-only audit.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete severity-ranked findings cite pll172-diag-fiio-x5.c, pcm-jz4760.c, usb.c, usb-jz4760.c, x5-control.py, both v130 tests, build logs/verifier, and exact current hashes; residual risks and explicit hardware GO/NO-GO conditions are provided."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "python3 x5-research/test_pll172_diag_model.py && python3 x5-research/test_pll172_diag.py .",
      "result": "passed",
      "summary": "Executable model printed PLL172_DIAGNOSTIC_MODEL_TESTS_OK and structural suite printed PLL172_DIAGNOSTIC_TESTS_OK."
    },
    {
      "command": "PATH=/opt/rockbox-toolchain/bin:$PATH python3 x5-research/test_v130_dev_compiled.py --source . --build-dir build/usb-mode-selector-v130",
      "result": "passed",
      "summary": "Compiled startup policy enables only Serial and anchors Dev PID 0525:a4aa."
    },
    {
      "command": "python3 x5-research/verify-port.py --source . --app-build build/usb-mode-selector-v130 --selector-build build/usb-mode-selector-v130 --boot-build build/boot-v60 --tool-prefix mipsel-elf-",
      "result": "failed",
      "summary": "Current verifier stopped because selector ZIP embeds stale image d5591a4e... while standalone current image is 9840948f...."
    },
    {
      "command": "make -C build/usb-mode-selector-v130 -q; ELF/readelf/nm/hash/map/disassembly inspection",
      "result": "passed",
      "summary": "Build dependencies are current; entry 0x80004000, soft-float, no undefined/NAND mutation symbols, protected audiobuf end 0x81fff000, and current diagnostic object/call graph were verified."
    },
    {
      "command": "python3 -m py_compile x5-research/x5-control.py x5-research/test_pll172_diag.py x5-research/test_pll172_diag_model.py x5-research/test_v130_dev_compiled.py; git diff --check on v130 files; git diff --cached --name-only",
      "result": "passed",
      "summary": "Host/tests compile, selected diffs have no whitespace errors, and no staged files exist."
    },
    {
      "command": "Hardware/USB/card/NAND operations",
      "result": "not-run",
      "summary": "Explicitly prohibited by the task."
    }
  ],
  "validationOutput": [
    "Current source SHA-256: b07ee2e84fa60814c1d2c25f28b235aefe24597ea0cbd0b615c901d58ed6fde7.",
    "Current rockbox.x5 SHA-256: 9840948fb07a6b98038a885ac38fd9a53ce19716a214a4c03d53947635457163.",
    "Embedded ZIP rockbox.x5 SHA-256: d5591a4ea74256d203979bfd1fc6b85e4cf3e18262b6712cfd3781f1afc45ba4 (stale mismatch).",
    "Design verdict: retain temporary I2S source detachment as safety envelope; current hardware verdict remains NO-GO."
  ],
  "residualRisks": [
    "A blocking PLL/CE MMIO transaction may require physical ROM recovery before any timeout or breadcrumb completion.",
    "Logical USB readiness cannot detect physical cable removal on the current X5 VBUS implementation.",
    "Quiescence is not currently read back before target programming, and reset generation is not retained after the run.",
    "A successful unloaded excursion would not qualify any 192-kHz streaming or downstream audio behavior."
  ],
  "noStagedFiles": true,
  "diffSummary": "Read-only final advisory; no implementation, test, build, artifact baseline, or hardware state was modified. Only this mandated report was written.",
  "reviewFindings": [
    "high: firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c:436-466 and usb-jz4760.c USB-detect path - reset/physical-disconnect evidence is incomplete between worker precheck and mutation and at terminal.",
    "high: firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c:452-466 - mute/AIC/BCLK/EXCLK safety envelope is not read back before PLL target programming.",
    "high: build/usb-mode-selector-v130/rockbox.zip, rockbox.x5, verify-port.log and build.log - final package/verifier evidence is stale and inconsistent; current full verifier fails.",
    "medium: x5-research/x5-control.py:67-112 - checksum transport is coherent but sequence/error/invariant and PASS acceptance semantics are not fully compared.",
    "medium: x5-research/test_pll172_diag_model.py - model omits quiescence failure and detailed reset-generation lifecycle branches.",
    "correct: firmware/usb.c:122-125,283-307 and compiled usb.o - runtime is hard-locked to Serial-only Dev.",
    "correct: pll172-diag-fiio-x5.c:452-493 - temporary I2S source detachment changes no divider value and is approved safety scaffolding, not discriminator drift."
  ],
  "manualNotes": "No hardware was accessed. Runtime intercom tooling was unavailable by configuration."
}
```
