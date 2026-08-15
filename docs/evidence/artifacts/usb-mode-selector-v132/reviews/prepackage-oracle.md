# v132 independent prepackage safety/evidence audit

## Inherited decisions

- All experimental execution is RAM-only; no NAND/card write, flash, or hardware operation is allowed in this audit.
- v128/v129 remain rejected and prohibited. v130 is exhausted/inconclusive despite a retained PASS record; it must not be relaunched. v131 accepted only the strict decimal parser and 63-word CDC evidence transport; it is also exhausted.
- v132 may repeat exactly v130's single unloaded PLL172 hardware experiment, with only v131's live-accepted parser substituted. It must remain Dev `0525:a4aa`, CDC Serial only, with no UAC/192-kHz/divider/DMA/data-path experiment.
- Record-only `pll172-selftest` must not be linked. Final target edge, UDC reset hook, pre-restore lifecycle gate, terminal/live-generation publication, and strict host acceptance must remain unchanged from v130.
- Immutable packaging must precede any separately authorized one-shot RAM run; exact recovery and full image readback remain mandatory.

## Diagnosis

**Binary safety verdict: no blocker. Immutable packaging: GO. Exactly one RAM-only strict-evidence repeat: GO only after packaging and the documentation correction below.**

### Exact v130 hardware behavior is preserved

- Strongest evidence: the complete PLL diagnostic object is byte-identical:
  - `build/usb-mode-selector-v130-package/firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.o`
  - `build/usb-mode-selector-v132/firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.o`
  - both are 12,616 bytes, SHA-256 `3ccf5cac0051e491d976fbf650dcb1160e415637fbb2e9ccaadefa7ac591bc0b`.
- `build/usb-mode-selector-v132/v130-hardware-disassembly-equivalence.txt` independently reports exact normalized equality for `pll172_fail_silent`, `pll172_preconditions`, `pll172_restore_modified_state`, `pll172_state_matches`, `pll172_wait_lock`, and the entire 493-line worker section.
- The USB lifecycle objects are also byte-identical to v130:
  - `firmware/target/mips/ingenic_jz47xx/usb-jz4760.o`: SHA-256 `f7336347e61df40ade0a6fa3cc2d41d7d4266aebcd93231dba92cfe7de906433` in both builds.
  - `firmware/usb.o`: SHA-256 `311ccece81a59f718aed37a9ae60f4502c5696ee5df9ffe0e071113b708c043e` in both builds.
- Consequently the reviewed safeguards are not merely source-similar; their compiled code is unchanged:
  - saved pre-mask IE and first safety writes: `pll172-diag-fiio-x5.c:512-535`;
  - IRQ-atomic generation/readiness → target `CPPCR1` → CE edge: `:552-575`;
  - rollback and pre-restore lifecycle gate: `:586-644`;
  - terminal snapshot/checksum publication under IRQ mask: `:672-687`;
  - post-mutation UDC reset generation and immediate fail-silent hook: `usb-jz4760.c:1178-1183` and compiled `pll172-diag.dis`.

### Only the accepted parser changes the live evidence route

- `firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-record-parse.h` is byte-identical to `artifacts/usb-mode-selector-v131/source-current/.../pll172-record-parse.h`.
- The target uses it only for `pll172-rec` arguments at `debug-fiio_x5.c:1289-1311`; the old unsupported `%u/%c` parse is gone.
- `firmware/export/config/fiiox5.h:106-108` defines `FIIO_X5_PLL172_DIAGNOSTIC` but not `FIIO_X5_PLL172_RECORD_ONLY`.
- ELF `nm`, strings, map, and disassembly contain no `fiiox5_pll172_diag_record_selftest`, `pll172-selftest`, `PLL172 SELFTEST`, or token `<TOKEN>`. Full ARM/GO/worker/wait/restore/fail-silent symbols are present. Thus the v131 synthetic selftest is compile-time absent from linked v132.
- `x5-research/x5-control.py` differs from v130 only by adding `pll172-selftest` to the generic host command set. The strict acceptance and retrieval functions at `x5-control.py:61-146` are otherwise byte-for-byte unchanged: two coherent terminal status reads, exact 63-word/header/checksum agreement, equal arm/after/live generations, PASS/error zero, fresh/stable target and rollback, bounded polls, and all restoration invariants remain required.

### Build, hashes, tests, verifier, ABI and symbols

Exact current outputs in `build/usb-mode-selector-v132/`:

| File | Size | SHA-256 |
|---|---:|---|
| `rockbox.elf` | 1,385,084 | `57824c78098b1cbc68428e771bec63fa2ec1a20ca3b9a0596839a8b6ce2f48ab` |
| `rockbox.x5` | 1,150,120 | `0c66f6b3471fdc78083085a173af953aa724410821af1b24e4f02a08aeb9edf6` |
| `rockbox.zip` | 3,063,950 | `d05405269324a0e60dc86006e7eab50ad81fb13d3041413c7e4a21cc54e5b31c` |

- `rockbox.bin == rockbox.x5`; ZIP member `.rockbox/rockbox.x5` is also byte-identical and has the same 1,150,120-byte size/hash. `unzip -t` passes.
- Fresh independent runs passed: parser C/ELF policy, PLL fault model, PLL structural contract, compiled Serial-only Dev policy, `make -q`, and full `verify-port.py`; the verifier ended `PORT VERIFICATION PASSED` and attested image hash `0c66f6...edf6`.
- `build.log` has no errors or v132-specific warnings; it has only the six inherited unused-function warnings (`pll0_init` and dormant LCD probes).
- `readelf-header.txt`/`readelf-attributes.txt`: ELF32 little-endian MIPS32/o32, entry `0x80004000`, soft-float.
- `undefined-symbols.txt` and `nand-mutation-symbols.txt` are empty. Full verifier also confirms no NAND write/erase entry point.
- Load segments do not approach parked recovery; `rockbox.map` keeps `audiobufend=0x81fff000`, below recovery at `0x82000000`.

## Drift / contradiction check

1. **Medium — stale image size must be corrected before launch.** `x5-research/BUILD_STATUS.md:93` says 1,150,024 bytes, but actual `rockbox.x5`, `rockbox-info.txt`, ZIP member, and hash attest **1,150,120 bytes**. The SHA-256 already recorded at `:94` is correct. This is not a binary safety defect, but using the stale size in upload/readback instructions would violate the full-byte evidence contract.
2. **Low — the selected diff is not self-contained.** `build/usb-mode-selector-v132/source-v130-to-v132-selected.diff` includes the parser header reference but not the new header body. Immutable packaging must include a complete `source-current/` snapshot (as v130/v131 did) or an explicit full-file addition; do not treat that selected diff alone as reproducible source evidence.
3. No hardware-contract drift was found. Exact object equality closes hidden concerns about final target ordering, reset hooks, pre-restore behavior, terminal/livegen handling, or compiler changes.
4. The host still recognizes a `pll172-selftest` CLI word, but linked v132 does not. This is harmless host compatibility, not target selftest exposure; the v132 run contract must nevertheless explicitly prohibit that command.
5. As in v130, generic DAC/HID/full-firmware code exists in the ELF, but compiled startup policy enables only Serial Dev. Claims must remain scoped to the v132 diagnostic route, not “no PLL/audio-capable code anywhere.”

## Recommendation

### Immutable packaging: **GO**

Package the exact existing bytes above without rebuilding. In the same turn:

- correct all v132 size references to **1,150,120 bytes**;
- create pure hashes and verify ZIP/standalone equality after copying;
- carry full source snapshots, test/verifier logs, disassembly equivalence, ABI/symbol reports, and this review;
- update `BUILD_STATUS.md`, `AGENTS.md`, `SUMAR.md`, and the artifact README consistently;
- preserve the statement that packaging is not evidence of live PLL acceptance.

### One RAM-only strict-evidence repeat: **conditional GO**

After immutable package verification, authorize exactly one v132 launch under the v130 classification rules:

1. Both SD slots empty; headphones/line-out disconnected; no NAND/card operation. Verify only safe `fee1:dead`, all 12,692 recovery bytes, and all **1,150,120** packaged image bytes before jump.
2. Require only Dev `0525:a4aa` CDC Serial, healthy ping/UI/buttons/LCD, and no reset/identity anomaly.
3. Never issue `pll172-selftest`, `fast-on`, `sdprobe`, Files, DAC, audio, filesystem, GPIO, or unrelated commands.
4. Issue one `pll172-arm`, then one token-matched `pll172-go`; never retry GO or relaunch v132.
5. Wait at least two seconds; issue one host-bounded `pll172-status`. If terminal, make one `pll172-require-pass` retrieval attempt. A nonzero host result must not suppress recovery.
6. Accept only `accepting=1` with unchanged live generation, exact 252-byte/63-word checksum/header coherence, PASS/error zero, target/rollback fresh+stable, and all restoration invariants. Preserve v130 classifications for target timeout, ambiguous/failure states, invalid evidence, or loss of CDC/UI.
7. Recover after every outcome and compare all 12,692 hwstub bytes. If CDC is lost, use physical ROM recovery once. No second v132 launch.

This run can qualify only the unloaded, detached-consumer PLL172 excursion. It cannot unlock or qualify 192-kHz USB, dividers/BCLK, AIC/DAC, DMA, playback, audio quality, or bit-perfectness.

## Risks

- A CPPCR1/CE access can still hard-stall before software bounds execute; physical ROM remains the ultimate recovery path.
- Live concurrent UDC-reset behavior is statically identical to v130 but has not been deliberately exercised.
- Physical VBUS/cable state is represented by software generation/readiness, not an independent electrical witness.
- Retained evidence may be lost after physical reset, leaving a hard failure inconclusive.
- Packaging/documentation mistakes—especially the stale image size or an incomplete source snapshot—could break evidence attestation even though the current binary is sound.

## Need from main agent

No design decision is needed. Preserve the exact-byte boundary, correct the size during packaging, and do not authorize the RAM run until the immutable artifact passes its post-copy hash/source/evidence review.

## Suggested execution prompt

> Package exactly `build/usb-mode-selector-v132/` as immutable v132 without rebuilding. Record ELF/X5/ZIP sizes and hashes `1,385,084 / 57824c78...`, `1,150,120 / 0c66f6b3...`, and `3,063,950 / d0540526...`; correct the stale 1,150,024-byte ledger value. Include complete source-current snapshots (including `pll172-record-parse.h`), focused/full-verifier logs, ABI/symbol reports, and v130-v132 object/disassembly equivalence. Re-verify ZIP image equality and update canonical documentation. Then authorize only one RAM run using ARM once, GO once, bounded terminal status, one strict require-pass retrieval, no selftest or unrelated command, and exact recovery after every result.

Runtime coordination note: the requested `intercom` child extension was unavailable by configuration. No intercom-dependent coordination success is claimed.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete findings cite v132 source/build paths, exact object and artifact hashes, critical lifecycle lines, parser/selftest evidence, test/verifier/ABI/symbol results, a medium stale-size issue, and residual live risks."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>",
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "python3 test_pll172_record_parser.py; test_pll172_diag_model.py; test_pll172_diag.py; test_v130_dev_compiled.py against build/usb-mode-selector-v132",
      "result": "passed",
      "summary": "Printed PLL172_RECORD_PARSER_TESTS_OK, PLL172_DIAGNOSTIC_MODEL_TESTS_OK, PLL172_DIAGNOSTIC_TESTS_OK, and V130_COMPILED_DEV_SERIAL_ONLY_OK."
    },
    {
      "command": "make -C build/usb-mode-selector-v132 -q",
      "result": "passed",
      "summary": "Exact v132 build is current relative to its build dependencies."
    },
    {
      "command": "python3 x5-research/verify-port.py --source . --app-build build/usb-mode-selector-v132 --selector-build build/usb-mode-selector-v132 --boot-build build/boot-v60 --tool-prefix mipsel-elf-",
      "result": "passed",
      "summary": "Fresh full verifier ended PORT VERIFICATION PASSED and attested image hash 0c66f6b3...edf6."
    },
    {
      "command": "sha256sum/stat/cmp for v132 ELF, BIN, X5 and ZIP member; unzip -t",
      "result": "passed",
      "summary": "Exact hashes/sizes recorded; BIN, standalone X5 and ZIP-embedded X5 are byte-identical; archive integrity passes."
    },
    {
      "command": "cmp/sha256sum v130-v132 PLL diagnostic, usb-jz4760 and firmware/usb objects; inspect normalized disassembly equivalence",
      "result": "passed",
      "summary": "All three safety-critical objects are byte-identical; normalized worker and helper sections are exact."
    },
    {
      "command": "mipsel-elf-readelf/nm/strings/map audits",
      "result": "passed",
      "summary": "Entry 0x80004000, MIPS32/o32 soft-float, protected recovery layout, no undefined/NAND-mutation symbols, full hardware symbols present, and no linked record-only selftest symbol/string."
    },
    {
      "command": "Initial ZIP extraction using guessed nonexistent .rockbox/rockbox.fiio member",
      "result": "failed",
      "summary": "The guessed member name was wrong; archive listing identified .rockbox/rockbox.x5, whose extraction and exact comparison then passed."
    },
    {
      "command": "Hardware/USB/card/NAND operations",
      "result": "not-run",
      "summary": "Explicitly prohibited and outside this read-only audit."
    }
  ],
  "validationOutput": [
    "Immutable packaging GO for exact current bytes.",
    "Conditional GO for exactly one post-package RAM-only strict-evidence repeat.",
    "V130 and v132 PLL diagnostic objects are byte-identical: SHA-256 3ccf5cac...bc0b.",
    "No linked v132 pll172-selftest symbol, string, or synthetic token.",
    "PORT VERIFICATION PASSED.",
    "rockbox.x5 is 1,150,120 bytes, SHA-256 0c66f6b3471fdc78083085a173af953aa724410821af1b24e4f02a08aeb9edf6."
  ],
  "residualRisks": [
    "CPPCR1/CE hardware access can still hard-stall before software bounds act.",
    "Concurrent live UDC-reset behavior remains unexercised despite exact compiled equivalence.",
    "Physical VBUS state is not independently witnessed.",
    "Retained SDRAM evidence may be lost on physical reset.",
    "BUILD_STATUS.md currently has the wrong v132 image size and must be corrected before launch.",
    "The selected source diff omits the new parser header body; immutable packaging must include complete source-current evidence."
  ],
  "noStagedFiles": true,
  "diffSummary": "Read-only project audit; no source/build/artifact edits. Only the mandated progress and oracle output files were written.",
  "reviewFindings": [
    "medium: x5-research/BUILD_STATUS.md:93 - v132 image size is stale (1,150,024); exact current and ZIP-embedded image size is 1,150,120 bytes.",
    "low: build/usb-mode-selector-v132/source-v130-to-v132-selected.diff - references pll172-record-parse.h but does not carry its body; package a complete source-current snapshot.",
    "no blocker: build/usb-mode-selector-v132/.../pll172-diag-fiio-x5.o - byte-identical to v130, preserving final target edge, reset/fail-silent, pre-restore and terminal behavior.",
    "no blocker: build/usb-mode-selector-v132/rockbox.elf - record-only selftest symbols/strings are absent while full ARM/GO/worker/restore paths are present.",
    "no blocker: firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-record-parse.h - byte-identical to live-accepted v131 parser; target parser vectors pass.",
    "no blocker: build/usb-mode-selector-v132/verify-port.log, readelf-*.txt, undefined-symbols.txt and nand-mutation-symbols.txt - verifier, ABI, undefined and NAND-mutation audits pass."
  ],
  "manualNotes": "Packaging GO is limited to the exact hashes above. Hardware remains untouched. Intercom was unavailable under the child-tool configuration."
}
```
