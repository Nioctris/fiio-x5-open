## Inherited decisions
- v130 remains inconclusive, exhausted, and prohibited from relaunch.
- v131 is record-transport-only: synthetic terminal record, no ARM/GO, PLL excursion, audio, card, or NAND activity.
- Runtime must be RAM-only Dev `0525:a4aa`, USB Serial only, with exact protected recovery.
## Diagnosis
No source or binary blocker remains in `build/usb-mode-selector-v131-package/`.
- Exact hashes match `final-hashes.txt`:
  - ELF: `9be9c1ba5e0c745de69290a151be44a6f26b7823af4815b2489393a0751115b4`
  - image: `98257e21d78ca631d78846ffe07a7bbd88bc184bd1d0438e88c19f29cafafe48`
  - ZIP: `f004f5913d92164d4be1ae61a915f66815b324577ed371515bb0232c8e1353fa`
- `rockbox.bin`, `rockbox.x5`, and ZIP-embedded `.rockbox/rockbox.x5` are identical.
- Parser, compiled Serial-only, structural, and model tests pass:
  - `test-record-parser.log`
  - `test-dev-compiled.log`
  - `test-pll172-structural.log`
  - `test-pll172-model.log`
- `verify-port.log` attests the exact `98257e...` image and ends `PORT VERIFICATION PASSED`.
- `pll172-symbols.txt` excludes the worker, probe, wait-lock, restore, fail-silent, worker factory, and mutation-state symbols.
- `pll172-record-only.dis` proves:
  - ARM returns false with token zero/error `0x100`;
  - GO returns false with error `0x100`;
  - USB-reset hook performs no operation.
- Compiled USB policy is Serial-only Dev: MSC/HID/Audio/Charge disabled.
- ABI and layout pass: entry `0x80004000`, MIPS32/o32 soft-float, `audiobufend=0x81fff000`.
- Undefined and NAND-mutation reports are empty.
- Source predates the package build, and `make -q` returns zero.
## Drift / contradiction check
- The prior stale-ZIP/verifier blocker is closed.
- `BUILD_STATUS.md:94-99` still describes the older mutable build and pending packaging. This is not a binary blocker, but immutable packaging must update the canonical ledger, artifact README, and current-state documentation in the same turn.
- Generic full-firmware local-audio PLL routines remain linked. The valid claim is “no v131 diagnostic PLL hardware path,” not “no PLL-capable code anywhere in the ELF.”
## Recommendation
### Packaging: **GO**
Package exactly `build/usb-mode-selector-v131-package/` immutably, preserving the hashes above. Include pure-format `SHA256SUMS`, source/evidence snapshots, test logs, disassembly, and the exact run contract.
### One record-only RAM run: **GO after immutable packaging**
Authorize exactly one launch with this contract:
1. Both cards absent; no card/NAND operations.
2. Validate and park all 12,692 recovery bytes.
3. Upload/read back all 1,146,184 image bytes.
4. Require only Dev `0525:a4aa` with CDC Serial.
5. Issue `pll172-selftest` exactly once.
6. Retrieve `pll172-status` and all 63 words using `pll172-record`.
7. Expect terminal REFUSED, error `0x100`, valid 252-byte record/checksum, and `accepting=0`.
8. Do **not** issue ARM, GO, `pll172-require-pass`, `fast-on`, `sdprobe`, audio, storage, filesystem, or unrelated commands.
9. Recover immediately and compare all 12,692 hwstub bytes exactly. On CDC loss, use the validated physical-ROM recovery once. Do not relaunch v131.
## Risks
- Unrelated hazardous Dev commands remain exposed; safety depends on the exact command allowlist.
- The synthetic REFUSED record is intentionally non-accepting; `accepting=0` is the expected transport-test result.
- Documentation and immutable artifact creation remain mandatory before hardware.
## Need from main agent
No further design decision. Proceed with immutable packaging and documentation, then the single bounded record-only run.
## Suggested execution prompt
> Package exactly `build/usb-mode-selector-v131-package/` as immutable v131, preserving ELF/image/ZIP hashes `9be9c1ba...`, `98257e21...`, and `f004f591...`. Add a strict record-only README, pure `SHA256SUMS`, and update `BUILD_STATUS.md`, AGENTS current state, and summaries. Authorize only one RAM run: no cards, no ARM/GO, one `pll172-selftest`, retrieve all 63 words with `pll172-record`, expect REFUSED/error `0x100` and `accepting=0`, then exact 12,692-byte recovery.
```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete findings identify exact package paths, hashes, passing tests, disassembly behavior, ABI/NAND evidence, residual documentation requirements, and GO status."
    }
  ],
  "changedFiles": [],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "python3 x5-research/test_pll172_record_parser.py --source . --build-dir build/usb-mode-selector-v131-package",
      "result": "passed",
      "summary": "PLL172_RECORD_PARSER_TESTS_OK."
    },
    {
      "command": "python3 x5-research/test_v130_dev_compiled.py --source . --build-dir build/usb-mode-selector-v131-package",
      "result": "passed",
      "summary": "V130_COMPILED_DEV_SERIAL_ONLY_OK."
    },
    {
      "command": "python3 x5-research/test_pll172_diag.py . && python3 x5-research/test_pll172_diag_model.py",
      "result": "passed",
      "summary": "Structural and model suites passed."
    },
    {
      "command": "make -C build/usb-mode-selector-v131-package -q",
      "result": "passed",
      "summary": "Exact package build is current."
    },
    {
      "command": "sha256sum, cmp, nm, objdump and readelf audits on build/usb-mode-selector-v131-package",
      "result": "passed",
      "summary": "Hashes match; standalone/ZIP images are equal; diagnostic hardware and NAND-mutation symbols are absent; ABI/layout pass."
    }
  ],
  "validationOutput": [
    "ELF 9be9c1ba5e0c745de69290a151be44a6f26b7823af4815b2489393a0751115b4",
    "image 98257e21d78ca631d78846ffe07a7bbd88bc184bd1d0438e88c19f29cafafe48",
    "ZIP f004f5913d92164d4be1ae61a915f66815b324577ed371515bb0232c8e1353fa",
    "ZIP_IMAGE_EQUALITY_OK",
    "NO_DIAGNOSTIC_HARDWARE_SYMBOLS",
    "NO_NAND_MUTATION_SYMBOLS",
    "PORT VERIFICATION PASSED"
  ],
  "residualRisks": [
    "Canonical documentation still needs the immutable v131 package path and status.",
    "Unrelated hazardous Dev commands remain exposed and must not be issued.",
    "Generic local-audio PLL routines remain linked outside the unreachable v131 diagnostic route."
  ],
  "noStagedFiles": true,
  "diffSummary": "Read-only verification; no files changed.",
  "reviewFindings": [
    "no blockers for immutable packaging from build/usb-mode-selector-v131-package",
    "GO: exactly one record-only RAM run after immutable packaging and documentation",
    "pass: build/usb-mode-selector-v131-package/pll172-record-only.dis - ARM/GO refuse and USB reset is no-op",
    "pass: build/usb-mode-selector-v131-package/pll172-symbols.txt - all diagnostic hardware-path symbols are absent",
    "pass: build/usb-mode-selector-v131-package/verify-port.log - exact current ZIP image equality and full verifier pass",
    "low: x5-research/BUILD_STATUS.md:94-99 - still describes the pre-package mutable build and must be updated during packaging"
  ],
  "manualNotes": "Expected live result is a checksum-valid terminal REFUSED/error-0x100 record with accepting=0; this validates transport, not PLL behavior."
}
```
