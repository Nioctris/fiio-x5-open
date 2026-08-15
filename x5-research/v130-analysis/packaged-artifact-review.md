## Review

### Verdict

- **Artifact-integrity: GO.** The immutable directory is byte-complete and internally attested for exact image SHA-256 `34f1841e1bd03ccfdf7eb7d01d9ad605cbd65df2771788cbc6b9226e94fd22d0` (1,150,024 bytes).
- **Exactly one RAM-only hardware run: NO-GO as the packaged contract is currently written.** The negative/inconclusive terminal paths do not require controlled recovery and the post-run full 12,692-byte stub comparison; only strict PASS does. This must be corrected in an authoritative run contract before hardware execution.

### Correct

- **Artifact inventory and hashes are coherent.** `artifacts/usb-mode-selector-v130/SHA256SUMS` verifies all 39 payload/evidence files. `FILES.txt` names every artifact file except the two self-referential manifests (`FILES.txt` and `SHA256SUMS`), with no missing, extra, or duplicate entries. The ELF/X5/ZIP sizes and hashes match `README.md:53-61` and `final-hashes.txt`.
- **The executable is the reviewed build.** `rockbox.elf`, `rockbox.x5`, and `rockbox.zip` compare byte-for-byte with `build/usb-mode-selector-v130-package/`. ZIP integrity passes, and embedded `.rockbox/rockbox.x5` is byte-identical to the standalone 1,150,024-byte image.
- **Source and evidence are current.** Every file under `artifacts/usb-mode-selector-v130/source-current/` matches its current working-tree counterpart. Independent model, structural, and compiled-profile tests passed; `make -q` passed; the full verifier ended `PORT VERIFICATION PASSED` for the exact image hash. The ELF is entry `0x80004000`, MIPS32/o32 soft-float, with no undefined or NAND-mutation symbols (`readelf-header.txt`, `readelf-attributes.txt`, `undefined-symbols.txt`, `nand-mutation-symbols.txt`).
- **Serial-only runtime policy is compiled.** `usb-dev-lock.dis` enables drivers as MSC off, HID off, Audio off, Serial on, Charge off and forces Debug mode; the source pins the identity to Dev PID `0525:a4aa` (`source-current/firmware/usb.c:120-140,277-303`). Linked dormant UAC/HID objects are not enabled or advertised by this runtime profile.
- **The discriminator remains one-shot and detached from streaming.** ARM permanently leaves IDLE, GO accepts the token only from ARMED and transitions to QUEUED once (`pll172-diag-fiio-x5.c:708-780`). The worker waits 500 ms (`:684-691`), validates parked recovery/audio/DMA/GPIO/PLL/USB state (`:231-267`), and uses only the documented mute, AIC gate, BCLK stop, source select, CPPCR1 and CE operations. No divider-value, FIFO, endpoint, DMA programming, PCM, storage, or NAND operation appears in the diagnostic call/store audit.
- **Lifecycle and strict-attestation mechanisms are present.** The final generation/readiness decision through target CPPCR1 and CE is IRQ-masked (`pll172-diag-fiio-x5.c:546-569`); restoration is guarded (`:604-664`); terminal evidence publication is IRQ-atomic (`:666-681`). `x5-control.py:67-145` requires two identical terminal statuses, 63 words/252 bytes, header/checksum/error agreement, stable live generation, PASS state, both lock qualifications and restoration invariants. `pll172-require-pass` saves non-accepting evidence and exits nonzero (`x5-control.py:571-594`).
- **Most live stop conditions are explicit.** `README.md:69-75` requires the initial exact 12,692-byte stub hash, full 1,150,024-byte image readback, only `0525:a4aa` CDC Serial, untouched cable/card/NAND, no DAC/Files/playback/GPIO probe/`sdprobe`/`fast-on`, one ARM and one GO, strict `accepting=1`, and no retry after reset, identity loss, sound, refusal, anomaly, timeout, ambiguity, or other failure.

### Blocker

- **Hardware gate blocker — controlled recovery is conditional on PASS only.** `artifacts/usb-mode-selector-v130/README.md:74-76` runs strict `pll172-require-pass`, classifies negative/inconclusive outcomes, but says to request `hwstub` and compare all 12,692 bytes again only “On strict PASS.” Consequently `TARGET_TIMEOUT` with exact rollback, `PASS_AMBIGUOUS`, `REFUSED`, `LIFECYCLE_FAILED`, or another non-accepting terminal record can leave CDC alive yet end the procedure without controlled recovery or post-run stub comparison. Because `pll172-require-pass` deliberately exits nonzero, an operator using fail-fast command sequencing is especially likely to stop before recovery.

  Before hardware GO, the authoritative contract must require: after saving/decoding any coherent terminal record, if CDC survives, request controlled `hwstub` exactly once and compare every one of the 12,692 bytes to the audited stub, regardless of PASS/negative/inconclusive verdict. If CDC is lost, retain the existing one-time physical-ROM recovery rule. This is a contract defect; it does not invalidate the binary hashes.

### Note

- **Canonical ledger metadata is partially stale.** `x5-research/BUILD_STATUS.md:3` says “Last updated: 2026-07-21” although v130 is dated 2026-07-22, and `:25` still labels v129 as “Current artifact.” The explicit v130 chronology and detailed entry are correct (`:78,80-115`), as are `AGENTS.md:175-180`, `SUMAR.md:371-376`, and `X5_PROJECT.md:90-95`. This does not create image ambiguity, but it should be synchronized before changing v130 from hardware NO-GO.
- Requested repository-root `plan.md` and `progress.md` were absent (`ENOENT`); no conclusions rely on them.
- The configured child runtime did not provide the requested `intercom` extension. No coordination-dependent work is claimed.
- No hardware, USB, card, NAND, source, build, or existing artifact mutation was performed.

### Residual risks after the contract blocker is fixed

- A CPPCR1 or CPCCR.CE access may hard-stall before software poll/tick bounds can act; physical ROM remains the ultimate recovery path (`README.md:78`).
- Concurrent live UDC-reset fail-silent behavior and retained-SDRAM survival remain hardware-unvalidated.
- A strict PASS qualifies only the unloaded detached-consumer PLL172 excursion—not UAC, 192 kHz, divider/BCLK, AIC/DAC, DMA, playback, audio quality, or 24-bit bit-perfectness (`README.md:38`).

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete findings cite artifact README/source/disassembly and BUILD_STATUS paths and lines; the report separates verified integrity, a hardware-contract blocker, documentation drift, and residual hardware risks."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "sha256sum -c artifacts/usb-mode-selector-v130/SHA256SUMS; manifest coverage check",
      "result": "passed",
      "summary": "All 39 listed hashes passed; all 41 artifact files are accounted for, with only FILES.txt and SHA256SUMS intentionally self-unlisted."
    },
    {
      "command": "unzip -t rockbox.zip; compare embedded .rockbox/rockbox.x5 with standalone image; compare artifact binaries with build/usb-mode-selector-v130-package",
      "result": "passed",
      "summary": "ZIP is valid; embedded and standalone images match; ELF/X5/ZIP are exact package-build bytes."
    },
    {
      "command": "python3 test_pll172_diag_model.py; test_pll172_diag.py; test_v130_dev_compiled.py; make -q",
      "result": "passed",
      "summary": "Model, structural, Serial-only compiled policy and build-currency checks passed."
    },
    {
      "command": "python3 x5-research/verify-port.py --source . --app-build build/usb-mode-selector-v130-package --selector-build build/usb-mode-selector-v130-package --boot-build build/boot-v60 --tool-prefix mipsel-elf-",
      "result": "passed",
      "summary": "Ended PORT VERIFICATION PASSED for image SHA-256 34f1841e...fd22d0."
    },
    {
      "command": "mipsel-elf-readelf/nm and source/disassembly/documentation review",
      "result": "passed",
      "summary": "Entry/ABI/symbol checks, Serial-only policy, one-shot behavior, lifecycle ordering, strict acceptance, forbidden-scope and current-document comparisons were inspected."
    },
    {
      "command": "Read plan.md and progress.md",
      "result": "failed",
      "summary": "Both requested repository-root files are absent (ENOENT)."
    },
    {
      "command": "Hardware/USB/card/NAND operations",
      "result": "not-run",
      "summary": "Explicitly prohibited by the task."
    }
  ],
  "validationOutput": [
    "Artifact-integrity GO: exact 1,150,024-byte image SHA-256 34f1841e1bd03ccfdf7eb7d01d9ad605cbd65df2771788cbc6b9226e94fd22d0.",
    "Exactly-one-run hardware NO-GO: README controlled recovery and post-run 12,692-byte comparison apply only to strict PASS, not all CDC-surviving terminal outcomes.",
    "Serial-only compiled policy passed: MSC/HID/Audio/Charge off, CDC Serial on, Dev PID 0525:a4aa.",
    "No retry, card/NAND/UAC/audio/probe paths are permitted by the live contract; strict require-pass semantics are implemented."
  ],
  "residualRisks": [
    "CPPCR1/CE MMIO can still hard-stall before software timeout and require physical ROM recovery.",
    "Concurrent UDC-reset fail-silent behavior and retained evidence survival are not live-validated.",
    "A strict PASS proves only unloaded detached-consumer PLL172, not 192-kHz USB/audio or downstream paths.",
    "BUILD_STATUS.md has stale last-updated/current-artifact metadata even though its detailed v130 entry is correct."
  ],
  "noStagedFiles": true,
  "diffSummary": "Read-only packaged-artifact review; no source/build/artifact files changed. Only this required report was written.",
  "reviewFindings": [
    "correct: artifacts/usb-mode-selector-v130/SHA256SUMS and FILES.txt - complete hash/inventory coverage and exact binary/ZIP equality pass",
    "correct: source-current/firmware/usb.c:277-303 and usb-dev-lock.dis - compiled runtime is Dev 0525:a4aa with CDC Serial only",
    "correct: source-current/.../pll172-diag-fiio-x5.c:546-681 and source-current/x5-research/x5-control.py:67-145 - lifecycle gates and strict PASS attestation are present",
    "blocker: artifacts/usb-mode-selector-v130/README.md:74-76 - controlled recovery/full post-run stub comparison is required only after strict PASS, leaving CDC-surviving negative/inconclusive outcomes uncovered",
    "note: x5-research/BUILD_STATUS.md:3,25 - last-updated date and Current artifact remain stale at v129"
  ],
  "manualNotes": "Intercom was unavailable under the child-tool configuration; no coordination success is claimed."
}
```
