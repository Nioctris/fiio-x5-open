## Review

- **Correct:** v133’s target-side behavioral delta is the bounded, read-only preflight requested. `firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.c:1247-1257` loads `REG_CPM_CPPCR1` twice around `udelay(100)` and reports exactness against `0x480900c5` (`:18`). The compiled window has MMIO loads from `0xb0000030` at `build/usb-mode-selector-v133-preflight/preflight-compiled-snippet.txt:1-10`; its only stores are stack-relative `sw` instructions (`:15-16`), not MMIO stores.
- **Correct:** host preflight parsing is fail-closed. It requires the complete response grammar and accepts only two raw `0x480900c5` values plus target `exact=1` at `x5-research/x5-control.py:59-73`; the CLI raises on a non-accepting result at `:588-598`. Positive, non-baseline, contradictory and malformed vectors are covered at `x5-research/test_pll172_preflight.py:29-67`.
- **Correct:** the safety-critical hardware objects are byte-identical across v130, v132 and v133. Independently computed SHA-256 values were identical for `pll172-diag-fiio-x5.o` (`3ccf5cac...`), `usb-jz4760.o` (`f7336347...`) and `firmware/usb.o` (`311ccece...`). The v132/v133 evidence is also recorded at `build/usb-mode-selector-v133-preflight/v133-preflight-audit.txt:15-21`; v132 documents the same v130 hashes in `artifacts/usb-mode-selector-v132/README.md:17-21`.
- **Correct:** the accepted v131 record parser, target `pll172-rec` branch, host checksum/acceptance/retrieval function, and GO/record CLI branches compare exactly with the immutable v132 source snapshot. The unchanged retrieval remains strict about terminal grammar, 63 words, chunk offsets, header coherence, stable status, checksum and restoration at `x5-research/x5-control.py:83-161` and `:603-621`.
- **Correct:** independent focused tests passed: preflight, record parser, PLL structure, PLL model and compiled Serial-only policy. The full verifier ended `PORT VERIFICATION PASSED`, including ZIP/image equality and the expected codec set. The build is MIPS32/o32, entry `0x80004000` (`build/usb-mode-selector-v133-preflight/readelf-header.txt:9-14`), soft-float (`readelf-attributes.txt:1-3`), has empty undefined/NAND-mutation reports, and contains 39 codecs in an integrity-clean ZIP. Its six warnings exactly match v132’s inherited unused-function warnings.
- **Correct:** exact preliminary products are 1,150,312-byte `rockbox.x5`/`rockbox.bin`, SHA-256 `110e16bf141e33ab47c7764b30c1592621f20c5af6568b85f14c68df82dabbcc`, and ZIP SHA-256 `d159c4c366a94ab3015cf58ce67ac94f4670d1eac5aa3d8d8380e0632f0e4e79`. `rockbox-info.txt:8-15` confirms size and toolchain.

- **Blocker (packaging, not source):** no immutable `artifacts/usb-mode-selector-v133/` exists yet; the ledger also marks packaging mandatory at `x5-research/BUILD_STATUS.md:94-99`. Package only `build/usb-mode-selector-v133-preflight/`. The sibling `build/usb-mode-selector-v133/` is stale and contains v132’s 1,150,120-byte image/hash `0c66f6b3...`; copying from it would silently omit the preflight. The immutable package must pin the hashes above and include source snapshot, new preflight test, build/test/verifier logs, compiled snippet, direct three-way object hashes, NAND/ABI/ZIP evidence, reviews and the one-shot README contract.
- **Blocker (acceptance contract):** the packaged README must require the terminal record’s raw `before_cppcr1` word to equal `0x480900c5`, in addition to `pll172-require-pass` reporting `accepting=1`. The unchanged host acceptance at `x5-research/x5-control.py:83-107` verifies enabled/stable transition and rollback invariants but does not require raw word 14 to equal the v130 baseline. Without this manual decoded-record requirement, a change between late preflight and the delayed worker could still be labeled an automated PASS and would not attest an exact-baseline repeat.

- **Note:** requested root `plan.md` and `progress.md` are absent. The canonical ledger supplies the intended v133 contract at `x5-research/BUILD_STATUS.md:83-99`, and v132’s closure mandates physical ROM/power reset, preflight and unchanged one-shot recovery rules at `x5-research/v132-pll172-live/README.md:46-54`.
- **Note (residual risk):** the read-only preflight and ARM/worker are separate operations. Serial-only policy and absence of other commands make drift unlikely, but only the retained raw `before_cppcr1` closes this TOCTOU evidentially; it does not prevent it in target code.

## Packaging and one-shot verdict

- **Packaging:** **GO after the two blockers above are encoded/resolved.** No source, compiled-code, ABI, ZIP, verifier or NAND-audit blocker was found.
- **Hardware now:** **NO-GO** until the immutable v133 artifact exists and its hashes/source/evidence are rechecked. No hardware was accessed during this audit.
- **Conditional one-shot GO contract:**
  1. Both SD slots empty; headphones/line-out disconnected. Perform an actual physical power reset and fresh ROM → validated DDR/hwstub bring-up, not a warm continuation from v132.
  2. Before Rockbox, require hwstub 4.3/JZ4760B, exact 12,692-byte parked recovery SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`, and a read-only raw `CPPCR1@0xb0000030 == 0x480900c5`. Any mismatch is immediate NO-GO; do not launch or ARM.
  3. Upload and read-compare all 1,150,312 immutable image bytes before the RAM-only jump to `0x80004000`.
  4. Require only Dev `0525:a4aa`, healthy ping/LCD and no reset/sound/anomaly. Immediately run `pll172-preflight`; require both raw samples `480900c5` and host `accepting=1`. Otherwise recover without ARM.
  5. Issue exactly one ARM. Only an `ARMED` response permits exactly one token-matched GO; require `QUEUED`. A refusal, timeout, malformed reply or anomaly consumes the attempt: no GO/retry/relaunch.
  6. Wait at least two seconds, perform one bounded status query, then at most one strict `pll172-require-pass` retrieval for terminal status. BUSY/timeout/malformed/non-accepting results are inconclusive and proceed directly to recovery.
  7. Positive acceptance requires all 63 words/252 bytes, checksum/phase complement, unchanged reset generation, exact target and rollback qualification/restoration, host `accepting=1`, **and decoded raw `before_cppcr1 == 0x480900c5`**.
  8. Recover after every outcome and compare all 12,692 recovery bytes exactly. Never relaunch v133. Any loss/hard stall uses physical ROM recovery once.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete source/build findings, two packaging/acceptance blockers, line-cited evidence, commands, and residual risks are reported."
    }
  ],
  "changedFiles": [],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "python3 x5-research/test_pll172_preflight.py .; test_pll172_record_parser.py; test_pll172_diag.py; test_pll172_diag_model.py; test_v130_dev_compiled.py",
      "result": "passed",
      "summary": "All focused preflight/parser/PLL/Serial-only tests passed independently."
    },
    {
      "command": "python3 x5-research/verify-port.py --source . --app-build build/usb-mode-selector-v133-preflight --selector-build build/usb-mode-selector-v133-preflight --boot-build build/boot-v60",
      "result": "passed",
      "summary": "Full verifier ended PORT VERIFICATION PASSED."
    },
    {
      "command": "mipsel-elf-objdump -dr debug-fiio_x5.o; sha256sum v130/v132/v133 critical objects and products",
      "result": "passed",
      "summary": "Preflight has two CPPCR1 MMIO loads and no MMIO store; three critical objects are identical across all three versions."
    },
    {
      "command": "unzip -t rockbox.zip; enumerate codecs; inspect readelf/nm/NAND reports",
      "result": "passed",
      "summary": "ZIP integrity passed with 39 codecs; entry/soft-float/undefined/NAND audits passed."
    },
    {
      "command": "git diff --check -- scoped v133 files; git diff --cached --name-only",
      "result": "passed",
      "summary": "No whitespace errors in scoped files and no staged files."
    }
  ],
  "validationOutput": [
    "PLL172_PREFLIGHT_TESTS_OK",
    "PLL172_RECORD_PARSER_TESTS_OK",
    "PLL172_DIAGNOSTIC_TESTS_OK",
    "PLL172_DIAGNOSTIC_MODEL_TESTS_OK",
    "V130_COMPILED_DEV_SERIAL_ONLY_OK",
    "PORT VERIFICATION PASSED",
    "rockbox.x5: 1,150,312 bytes, sha256 110e16bf141e33ab47c7764b30c1592621f20c5af6568b85f14c68df82dabbcc"
  ],
  "residualRisks": [
    "No immutable v133 artifact exists yet; the stale build/usb-mode-selector-v133 sibling is actually the v132 image and must not be packaged.",
    "Separate late preflight and delayed worker create a small TOCTOU evidence gap unless raw terminal before_cppcr1 is manually required to equal 0x480900c5.",
    "Hardware behavior, physical reset provenance and exact recovery remain untested for v133."
  ],
  "noStagedFiles": true,
  "diffSummary": "Read-only audit; no repository source edits. v133 adds only target/host preflight support plus its test/verifier wiring over the v132 snapshot; PLL/UDC/USB-manager binaries remain unchanged.",
  "reviewFindings": [
    "correct: firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.c:1247-1257 - two read-only CPPCR1 samples 100 us apart with exact raw baseline decision",
    "correct: build/usb-mode-selector-v133-preflight/v133-preflight-audit.txt:15-21 - critical objects equal v132 and independently verified equal v130",
    "blocker: artifacts/usb-mode-selector-v133 - immutable package is absent; stale build/usb-mode-selector-v133 must not be used",
    "blocker: x5-research/x5-control.py:83-107 - automated PASS does not itself require raw before_cppcr1=0x480900c5; package/run contract must add this terminal evidence condition"
  ],
  "manualNotes": "No hardware or source edits were performed. The requested plan.md/progress.md files were absent. Supervisor/intercom coordination tooling was unavailable due the reported configuration error; this did not block the local read-only audit."
}
```
