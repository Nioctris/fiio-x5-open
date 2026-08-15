## Review

### Verdict

- **Immutable v130 packaging: NO-GO.** The final build/package evidence is internally clean, but the compiled diagnostic cannot reach its first mute or target write.
- **One eventual RAM-only probe: source blocker remains. Hardware remains NO-GO.** Fix the IRQ-state contradiction, rebuild in a fresh final directory, rerun the full gate, then obtain another independent source/disassembly GO.

### Blocker

- **The new IRQ-masked final precondition always fails.** `pll172_probe_run()` disables interrupts and then calls `pll172_preconditions()` before the first PA25 mute (`firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c:497-515`). That helper unconditionally requires the *current* CP0 Status `ST0_IE` bit to be set (`pll172-diag-fiio-x5.c:243-244`). Because `disable_irq_save()` has already cleared IE, this call necessarily sets `PLL172_ERR_STATE`; execution takes the refusal branch at `:503-510` and can never reach quiescence or `CPPCR1=0x560e0080`. The object confirms the same ordering: IRQ disable and the precondition call are at `build/usb-mode-selector-v130-final/pll172-diag.dis:718-725`, while the inlined helper reads CP0 Status and rejects IE=0 at `:434-437`.
- This means prior blocker 1 is **not truly closed as an executable contract**. Its desired reset-during-capture zero-hardware-write ordering exists, but the implementation converts every valid run into that same zero-write refusal. A minimal correction should validate the saved pre-mask status (`irq_flags & ST0_IE`) or use a final-precondition variant that does not demand current IE while deliberately masked. The model/structural suite must then assert this production interaction rather than supplying a free `queued_preconditions=True` Boolean.

### Correct

- **Prior blocker 2 is closed in source and object.** After asserting PA25/PB12 mute, gating `AIC_CR.ERPL|TDMS`, setting `AIC_I2SCR.STPBK`, detaching `I2SCDR.I2CS`, and applying CE, `pll172_quiescence_matches()` checks the complete mute GPIO state, exact AIC gate/BCLK/source state, unchanged CPCCR programming, DMA `DCCSR/DTCR==0`, DMA gate/IRQ state, and the arm-time USB generation through `pll172_preconditions()` (`pll172-diag-fiio-x5.c:379-400,513-537`). Failure calls full fail-silent and occurs before the target store (`:524-532`). The object places all these branches before its target `CPPCR1` store (`pll172-diag.dis:763-842`).
- **Expanded model coverage is present but misses the blocker above.** It enforces exact nonempty mutation sequences and the allowlist (`x5-research/test_pll172_diag_model.py:202-205,219-285`), covers all named PA25/PB12/AIC/BCLK/I2S/DMA gate failures (`:225-234`), programming mismatch and failed second samples (`:236-250`), reset/refusal stages (`:213-217,232-234,282-284`), rollback timeout, restoration mismatches, stale-high ambiguity, tokens, poll cap, and deadline. It passes because the model does not execute the production CP0-status precondition (`:69-89`).
- **Host attestation is coherent and strict.** `read_pll172_record()` requires terminal status, exactly 63 words/252 bytes, exact sequence/state/phase/complement/error agreement, ordered chunk offsets, and full checksum agreement (`x5-research/x5-control.py:94-141`). `pll172_acceptance()` accepts only state 4/PASS, error zero, unchanged generation, exact target/rollback programming, both low-edge+stable qualifications, bounded nonzero poll counts, and every retained before/after clock/AIC/DMA/GPIO invariant (`:67-91`). Failure records remain downloadable without being labelled accepting.
- **Object MMIO mutation scope is narrow.** The diagnostic object writes only PA25/PB12 set/clear latches, `AIC_CR`, `AIC_I2SCR`, source-only `I2SCDR`, CPCCR CE, and target/rollback `CPPCR1` (`build/usb-mode-selector-v130-final/pll172-diag.dis:88-115,532-591,739-759,842-891`). No AIC divider, `AIC_DR`, FIFO, endpoint, stream, or DMAC-channel programming helper/write appears in the source, object relocation call list, or disassembly.
- **Build evidence is current and mutually consistent.** `make -q` passes. Focused model/structural/compiled-Dev tests pass. The fresh full verifier ends `PORT VERIFICATION PASSED` (`build/usb-mode-selector-v130-final/verify-port.log:137`). Standalone and ZIP-embedded images both hash to `43054ddb9b0244716f8c3a8577870ac94b4d48dfb98f6183a234ed57c67b9706`; the ELF is entry `0x80004000`, MIPS soft-float, with empty undefined- and NAND-mutation-symbol logs. `build.log` has no error and only inherited unused-function warnings, not v130 diagnostic warnings (`build.log:141,154-166`).
- **Serial-only Dev policy is compiled.** The compiled test proves driver enables `(MSC,0),(HID,0),(Audio,0),(Serial,1),(Charge,0)` and Dev PID `0525:a4aa` (`x5-research/test_v130_dev_compiled.py:23-75`; passing log in `build/usb-mode-selector-v130-final/test-v130-dev-compiled.log`).

### Note

- `plan.md` and `progress.md` requested by the task are absent from the repository; the canonical v130 ledger entry and current source/build were inspected instead.
- Fixing the blocker would not qualify 192-kHz streaming, dividers/BCLK, AIC/DAC, or DMA. Even an unloaded PASS remains only one discriminator, and a PLL/CE bus stall can still require physical ROM recovery.
- No source, build, artifact baseline, hardware, USB, card, or NAND operation was modified or performed. Only this required review report was written. Runtime intercom tooling was unavailable by configuration; no coordination success is claimed.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Performed the requested read-only final source/disassembly gate without source or hardware changes; returned separate immutable-packaging and eventual-RAM-probe verdicts."
    },
    {
      "id": "criterion-2",
      "status": "satisfied",
      "evidence": "Findings cite current source, final object disassembly, model/host tests, verifier/build/hash/ABI/symbol evidence, and a reproducible failing static check for the remaining blocker."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "PYTHONDONTWRITEBYTECODE=1 python3 x5-research/test_pll172_diag_model.py && python3 x5-research/test_pll172_diag.py . && python3 x5-research/test_v130_dev_compiled.py --source . --build-dir build/usb-mode-selector-v130-final && make -C build/usb-mode-selector-v130-final -q",
      "result": "passed",
      "summary": "Printed PLL172_DIAGNOSTIC_MODEL_TESTS_OK, PLL172_DIAGNOSTIC_TESTS_OK, V130_COMPILED_DEV_SERIAL_ONLY_OK; final build dependencies are current."
    },
    {
      "command": "python3 x5-research/verify-port.py --source . --app-build build/usb-mode-selector-v130-final --selector-build build/usb-mode-selector-v130-final --boot-build build/boot-v60 --tool-prefix mipsel-elf-",
      "result": "passed",
      "summary": "Fresh run ended PORT VERIFICATION PASSED."
    },
    {
      "command": "unzip/hash equality plus mipsel-elf-readelf/nm ABI, entry, undefined-symbol and NAND-mutation checks",
      "result": "passed",
      "summary": "ZIP image equals standalone SHA-256 43054ddb...b9706; entry 0x80004000; soft-float; undefined and NAND-mutation matches empty."
    },
    {
      "command": "diagnostic object disassembly/store and relocation allowlist audit",
      "result": "passed",
      "summary": "Only PA25/PB12 latches, AIC gate/BCLK, I2S source, CPCCR CE, and CPPCR1 are hardware mutation targets; no divider/DMA/FIFO/endpoint/data-path write."
    },
    {
      "command": "static production-order check: disable_irq_save -> pll172_preconditions requiring current ST0_IE -> first mute",
      "result": "failed",
      "summary": "FAIL: the IRQ-masked final precondition necessarily rejects every valid run before mute/target."
    },
    {
      "command": "git diff --cached --quiet and targeted git diff --check",
      "result": "passed",
      "summary": "No staged files; tracked v130-related diffs have no whitespace errors."
    },
    {
      "command": "Hardware/USB/card/NAND operations",
      "result": "not-run",
      "summary": "Explicitly prohibited by the task."
    }
  ],
  "validationOutput": [
    "Immutable packaging verdict: NO-GO.",
    "Eventual RAM-only probe verdict: NO-GO; one source blocker remains.",
    "rockbox.elf SHA-256 62a7b9c080a8b2f1d13d1ddff149fe5765cd1d5535392df33c80d23bd08c5e27.",
    "rockbox.x5 and ZIP-embedded image SHA-256 43054ddb9b0244716f8c3a8577870ac94b4d48dfb98f6183a234ed57c67b9706.",
    "rockbox.zip SHA-256 2898ee4aa127a8154cb7c342c77b66884a80c3a8ccf9fa3442c2b40a9a6c94de.",
    "PORT VERIFICATION PASSED; focused tests and make -q passed."
  ],
  "residualRisks": [
    "Current code always refuses because the final precondition checks current ST0_IE while IRQs are masked.",
    "After correction, a PLL/CE transaction may still stall before software timeout and require physical ROM recovery.",
    "An unloaded PASS would not qualify any 192-kHz streaming or downstream audio behavior.",
    "Physical USB cable presence is not independently observable on this target; the eventual run still requires an untouched cable/operator condition."
  ],
  "noStagedFiles": true,
  "diffSummary": "Read-only final rereview; no implementation or test edits. The mandated report records one newly verified liveness blocker despite otherwise clean build/package evidence.",
  "reviewFindings": [
    "blocker: pll172-diag-fiio-x5.c:243-244,497-515 - current ST0_IE is required after disable_irq_save, so every queued run refuses before first mute/target.",
    "correct: pll172-diag-fiio-x5.c:379-400,513-537 - full quiescence and generation readback precede target programming with fail-silent refusal.",
    "correct: x5-control.py:67-141 - exact-63 transport/status/checksum checks and strict PASS invariants are present.",
    "correct: test_pll172_diag_model.py:202-285 - exact nonempty writes and requested fault classes are modeled, but the production IRQ interaction is not.",
    "correct: build/usb-mode-selector-v130-final - clean/current hashes, ZIP equality, verifier, ABI, symbols, Serial-only policy and MMIO scope all pass."
  ],
  "manualNotes": "plan.md and progress.md were absent. No hardware was accessed. Intercom was unavailable by runtime configuration."
}
```
