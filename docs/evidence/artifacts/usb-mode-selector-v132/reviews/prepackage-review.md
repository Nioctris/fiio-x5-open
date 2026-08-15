## Review

- **Correct — v130 hardware equivalence is attested.** The v132 PLL diagnostic object is byte-identical to `build/usb-mode-selector-v130-package/.../pll172-diag-fiio-x5.o`; the same is true for `firmware/usb.o`, `pcm-jz4760.o`, and `usb-jz4760.o`. The normalized compiled comparison independently reports exact `fail_silent`, preconditions, restore, state-match, wait-lock, and the complete 493-line worker section (`build/usb-mode-selector-v132/v130-hardware-disassembly-equivalence.txt:1-7`). Thus tuple `0x560e0080`, 1,000,000-poll/100-ms bounds, 500-ms worker delay, quiescence, lifecycle gates, rollback, record layout, and MMIO ordering have no compiled drift (`pll172-diag-fiio-x5.c:26-41,515-598,690-697`).
- **Correct — only the v131 parser change is active.** `FIIO_X5_PLL172_DIAGNOSTIC` is enabled while `FIIO_X5_PLL172_RECORD_ONLY` is absent (`firmware/export/config/fiiox5.h:106-108`). The v131 parser header, host control, and target `pll172-rec` branch compare exactly with v131 source. The parser accepts only two bounded unsigned decimal fields and rejects overflow/trailing syntax (`pll172-record-parse.h:10-44`); target count remains `1..8` (`debug-fiio_x5.c:1289-1299`). Compiled ELF/string audits find no selftest symbol or selftest response text, while ARM/GO/worker/fail-silent symbols are present. The source-only selftest remains behind `FIIO_X5_PLL172_RECORD_ONLY` (`pll172-diag-fiio-x5.c:715-738`).
- **Correct — strict 63-word retrieval is now supported.** The host requires exactly 63 words, reads offsets `0..56` in at-most-eight-word chunks, verifies status/chunk/status coherence and checksum, and emits exactly 252 bytes (`x5-research/x5-control.py:95-146`). The current parser/host path is exact v131 code, whose live run already returned all 63 words and 252 bytes (`x5-research/v131-record-live/README.md:12-29`). Parser C vectors, structural/model tests, and compiled-symbol checks passed.
- **Correct — Serial-only and image policy pass.** The compiled driver-call audit proves MSC/HID/Audio/Charge disabled and Serial enabled under forced Dev PID `0525:a4aa`; `test_v130_dev_compiled.py` passed. Full verification passed with `PORT VERIFICATION PASSED`. ELF is MIPS32/o32 soft-float with entry `0x80004000`, no undefined symbols, and no NAND write/erase/flash-like symbols (`build/usb-mode-selector-v132/readelf-header.txt`, `readelf-attributes.txt`, `undefined-symbols.txt`, `nand-mutation-symbols.txt`).
- **Correct — ZIP is coherent.** `rockbox.zip` tests clean, has 212 entries and 39 codecs, and embedded `.rockbox/rockbox.x5` is byte-identical to standalone SHA-256 `0c66f6b3471fdc78083085a173af953aa724410821af1b24e4f02a08aeb9edf6`. `make -q` reports the build current.
- **Blocker — packaging metadata has the wrong image size.** `x5-research/BUILD_STATUS.md:91-94` says 1,150,024 bytes, but the actual image and `build/usb-mode-selector-v132/rockbox-info.txt:8-11` are **1,150,120 bytes**. Correct this before creating hashes/README or authorizing upload/readback.
- **Blocker — the selected source delta is incomplete as packaging evidence.** `build/usb-mode-selector-v132/source-v130-to-v132-selected.diff:1-289` references `pll172-record-parse.h` and `test_pll172_record_parser.py` but does not include either new file's contents. Regenerate a complete v130→v132 delta with `/dev/null` additions, or include and hash a complete `source-current/` snapshot plus both added files in the immutable artifact.
- **Blocker — no immutable v132 artifact or one-run README exists yet.** `artifacts/usb-mode-selector-v132/` is absent. Therefore hardware is **NO-GO now**, despite no source/binary safety blocker.
- **Note — prior versions remain prohibited.** `AGENTS.md:175-186`, `SUMAR.md:375-385`, `X5_PROJECT.md:94-103`, and `BUILD_STATUS.md:80-81` consistently mark v130 and v131 exhausted and not to be relaunched.
- **Note — requested inputs were absent.** `<LOCAL_PATH>` and `progress.md` both returned ENOENT; the audit used current source, canonical `BUILD_STATUS.md`, build evidence, and prior immutable artifacts.
- **Note — tooling configuration.** The requested child `intercom` tool was unavailable due to the strict tool allowlist/provider configuration. No tool-dependent supervisor communication is claimed; local review evidence was sufficient.

## Verdict

- **Packaging:** **GO after the two packaging corrections above.** No rebuild or source logic change is indicated: package the exact current bytes only after recording the correct 1,150,120-byte size and complete source delta<HOST_MOUNT>shot.
- **Exactly-one RAM run:** **NO-GO until immutable packaging and contract closure.** After those blockers are closed and artifact bytes match the reviewed hashes, the contract may authorize exactly one v132 run: both SD slots empty; headphones/line-out disconnected; exact 12,692-byte recovery precheck; full 1,150,120-byte upload/readback; require only Dev `0525:a4aa` CDC Serial; no selftest/fast-on/sdprobe/audio/Files/filesystem/GPIO commands; one ARM and one GO; bounded terminal status followed by `pll172-require-pass` retrieving 63 words/252 bytes with `accepting=1`; immediate exact recovery; no retry or relaunch after any result. v130 and v131 remain forbidden.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete source/build findings cite parser, worker, ledger, disassembly-equivalence, ZIP, and live-evidence paths with severities and residual blockers."
    }
  ],
  "changedFiles": [],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "python3 x5-research/test_pll172_record_parser.py --source . --build-dir build/usb-mode-selector-v132 --nm /opt/rockbox-toolchain/bin/mipsel-elf-nm",
      "result": "passed",
      "summary": "Strict decimal vectors and full-diagnostic symbol policy passed."
    },
    {
      "command": "python3 x5-research/test_pll172_diag.py . && python3 x5-research/test_pll172_diag_model.py",
      "result": "passed",
      "summary": "Structural safety contract and fault-injection/host-attestation model passed."
    },
    {
      "command": "python3 x5-research/test_v130_dev_compiled.py --source . --build-dir build/usb-mode-selector-v132 --objdump /opt/rockbox-toolchain/bin/mipsel-elf-objdump",
      "result": "passed",
      "summary": "Compiled forced-Dev Serial-only driver policy passed."
    },
    {
      "command": "python3 x5-research/verify-port.py --source . --app-build build/usb-mode-selector-v132 --boot-build build/boot-v60 --selector-build build/usb-mode-selector-v132 --tool-prefix /opt/rockbox-toolchain/bin/mipsel-elf-",
      "result": "passed",
      "summary": "Full verifier ended PORT VERIFICATION PASSED."
    },
    {
      "command": "cmp v130-package/v132 diagnostic and hardware objects; inspect normalized disassembly equivalence",
      "result": "passed",
      "summary": "PLL diagnostic, USB manager, USB target, and PCM objects are exact; all normalized hardware sections exact."
    },
    {
      "command": "unzip -t; compare embedded .rockbox/rockbox.x5; readelf/nm audits; make -q",
      "result": "passed",
      "summary": "ZIP integrity/coherence, ABI, entry, undefined/NAND policy, and build freshness passed."
    }
  ],
  "validationOutput": [
    "PLL172_RECORD_PARSER_TESTS_OK",
    "PLL172_DIAGNOSTIC_TESTS_OK",
    "PLL172_DIAGNOSTIC_MODEL_TESTS_OK",
    "V130_COMPILED_DEV_SERIAL_ONLY_OK",
    "V130_V132_PLL_HARDWARE_SECTIONS_EXACT",
    "PORT VERIFICATION PASSED",
    "rockbox.x5: 1,150,120 bytes, sha256 0c66f6b3471fdc78083085a173af953aa724410821af1b24e4f02a08aeb9edf6",
    "embedded ZIP image is byte-identical; 212 entries, 39 codecs"
  ],
  "residualRisks": [
    "BUILD_STATUS records the wrong v132 image size and must be corrected before packaging.",
    "The selected v130-to-v132 diff omits the contents of two added parser/test files; immutable source evidence must be made complete.",
    "No immutable v132 artifact or exact one-run README exists, so hardware remains NO-GO until package closure.",
    "A CPPCR1/CE access can still hard-stall despite software bounds; physical ROM remains the recovery path."
  ],
  "noStagedFiles": true,
  "diffSummary": "Compiled hardware path is exactly v130; active behavioral delta is the v131 strict decimal record parser. Source-only record-only/selftest scaffolding compiles out.",
  "reviewFindings": [
    "correct: build/usb-mode-selector-v132/v130-hardware-disassembly-equivalence.txt:1-7 - normalized v130/v132 hardware sections are exact",
    "correct: firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-record-parse.h:10-44 - strict overflow-safe parser",
    "blocker: x5-research/BUILD_STATUS.md:91-94 - documented 1,150,024-byte size disagrees with actual 1,150,120 bytes",
    "blocker: build/usb-mode-selector-v132/source-v130-to-v132-selected.diff:1-289 - added parser/test contents are omitted",
    "blocker: artifacts/usb-mode-selector-v132 - immutable artifact and one-run contract are absent"
  ],
  "manualNotes": "Packaging is conditionally approved after evidence corrections; exactly-one hardware run is not authorized until immutable package/README closure. v130 and v131 must not be relaunched."
}
```
