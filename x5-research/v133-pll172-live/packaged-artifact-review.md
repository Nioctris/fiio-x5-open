## Review

- **Correct — package integrity / identity (attested):** `artifacts/usb-mode-selector-v133/SHA256SUMS` verified every one of its 66 declared entries. The standalone X5 is exactly **1,150,312 bytes** and SHA-256 **`110e16bf141e33ab47c7764b30c1592621f20c5af6568b85f14c68df82dabbcc`**. `rockbox.elf` and `rockbox.zip` also match the README’s declared hashes at `artifacts/usb-mode-selector-v133/README.md:18-24`. The embedded `.rockbox/rockbox.x5` hashes identically and `cmp` passed; ZIP integrity passed.
- **Correct — stale-build guard:** artifact X5/ELF byte-compare exactly to `build/usb-mode-selector-v133-preflight/`; they differ from `build/usb-mode-selector-v133/`. The sibling has the v132 X5 hash `0c66f6...edf6` and byte-compares to `build/usb-mode-selector-v132/rockbox.x5`. This independently confirms the guard documented in `README.md:15-29` and `origin-build.txt:1-10`.
- **Correct — source / delta evidence:** all 22 `source-current/` files listed in `SHA256SUMS` match the current corresponding focused source files, including `x5-research/test_pll172_preflight.py`. The delta includes the preflight test and the only semantic target change: `debug-fiio_x5.c` adds two CPPCR1 reads separated by `udelay(100)` (`source-current/firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.c:1247-1257`).
- **Correct — compiled and host fail-closed checks:** independent object disassembly has exactly two `lw ...,48(s3)` CPPCR1 reads and zero `sw ...,48(s3)` writes in the preflight window; the constant is `0x480900c5` (`preflight-compiled-snippet.txt`). The host requires full response grammar, both raw samples, and target `exact=1` at `source-current/x5-research/x5-control.py:62-73,590-600`. Terminal acceptance rejects record word 14 unless it is `0x480900c5` at `x5-control.py:83-109`; an independently decoded package reference record is 252 bytes, has word 14 `480900c5`, accepts, and fails after a one-bit drift.
- **Correct — unchanged critical scope:** independently computed hashes and byte comparisons agree across v130/v132/v133 for `pll172-diag-fiio-x5.o` (`3ccf5cac...1bc0b`), `usb-jz4760.o` (`f7336347...6433`), and `firmware/usb.o` (`311ccece...43e`), consistent with `v130-v132-v133-critical-object-equivalence.txt` and `README.md:51-63`.
- **Correct — offline evidence:** focused preflight, record-parser, diagnostic, model, and compiled Serial-only tests passed. The full verifier was re-run against `build/usb-mode-selector-v133-preflight/` and `build/boot-v60` and ended `PORT VERIFICATION PASSED`. Direct ELF inspection confirms entry `0x80004000`, MIPS32/o32 soft-float, and zero undefined symbols; `nand-mutation-symbols.txt` is empty. The verifier confirms ZIP equality and 39 codecs (`README.md:65-80`).

- **Blocker (release ledger/documentation):** `x5-research/BUILD_STATUS.md:83,94-99` still calls v133 a mutable preliminary candidate, says immutable packaging/final review are mandatory, and identifies no `artifacts/usb-mode-selector-v133/`; this conflicts with the immutable package and its `README.md:5`. `SUMAR.md`, `X5_PROJECT.md`, and `AGENTS.md` contain no v133 entry. This violates the repository’s required same-turn canonical-ledger/summary updates. **Do not represent v133 as release-packaging complete or proceed to hardware under the current conflicting canonical state.**
- **Note (manifest convention):** `FILES.txt` and `SHA256SUMS` deliberately omit their own content from the respective lists, so the SHA manifest covers 66 of 67 non-SHA files. The same non-self-hashing convention exists in v130/v132. This is not an image-integrity blocker: all declared payload/evidence entries verified, but the two manifest documents are not recursively authenticated.
- **Note (delta clarity):** the v132→v133 patch labels five already-existing port/host files as full additions because v132’s focused source snapshot omitted them. v133’s own 22-file snapshot is complete for its declared focused set and matches current source, and critical object equality limits impact; however, the patch alone is not a clean semantic diff of the whole build tree.
- **Note:** requested root `plan.md` and `progress.md` do not exist. No source/artifact edit or hardware action was performed.

### Verdict

- **Packaging integrity:** **GO** for this exact immutable artifact only: hash `110e16bf...dabbcc`, 1,150,312 bytes, and only from `build/usb-mode-selector-v133-preflight/`.
- **Repository packaging/release state:** **NO-GO** until the canonical ledger and required summaries are reconciled with the already-packaged artifact (without changing immutable artifact contents).
- **Prospective hardware:** **NO-GO now.** Besides the documentation blocker, the required physical reset and live gates are unperformed. Conditional one-shot GO only after reconciliation and every README gate passes: physical ROM/power reset; raw hwstub CPPCR1 `0x480900c5`; exact parked 12,692-byte recovery; full X5 upload/readback; immediate healthy Dev preflight; conditional one ARM/token-matched GO and bounded retrieval; terminal raw word 14 `0x480900c5`; recovery byte comparison. The complete contract is present at `README.md:82-116`.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete path- and line-cited integrity, build-identity, compiled-code, host-parser, test/verifier, documentation, and contract findings are reported above."
    }
  ],
  "changedFiles": [],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "cd artifacts/usb-mode-selector-v133 && sha256sum -c SHA256SUMS; cmp rockbox.x5 <(unzip -p rockbox.zip .rockbox/rockbox.x5)",
      "result": "passed",
      "summary": "All 66 declared hashes passed; package X5 and ZIP member are byte-identical."
    },
    {
      "command": "cmp artifact products against build/usb-mode-selector-v133-preflight; compare stale v133 with v132",
      "result": "passed",
      "summary": "Artifact matches authoritative preflight build; stale sibling is the v132 image."
    },
    {
      "command": "sha256sum/cmp v130-package, v132, and v133-preflight PLL/UDC/USB objects; mipsel-elf-objdump -dr debug-fiio_x5.o",
      "result": "passed",
      "summary": "All three critical objects are byte-identical; preflight window has two CPPCR1 loads and no CPPCR1 store."
    },
    {
      "command": "python3 x5-research/test_pll172_preflight.py; test_pll172_record_parser.py; test_pll172_diag.py; test_pll172_diag_model.py; test_v130_dev_compiled.py --build-dir build/usb-mode-selector-v133-preflight",
      "result": "passed",
      "summary": "Preflight, strict record acceptance, diagnostic/model, and compiled Serial-only checks passed."
    },
    {
      "command": "python3 x5-research/verify-port.py --source . --app-build build/usb-mode-selector-v133-preflight --selector-build build/usb-mode-selector-v133-preflight --boot-build build/boot-v60 --tool-prefix mipsel-elf-",
      "result": "passed",
      "summary": "Full verifier ended PORT VERIFICATION PASSED."
    }
  ],
  "validationOutput": [
    "rockbox.x5: 1,150,312 bytes; sha256 110e16bf141e33ab47c7764b30c1592621f20c5af6568b85f14c68df82dabbcc",
    "ZIP_EMBEDDED_X5_EXACT",
    "PLL172_PREFLIGHT_TESTS_OK",
    "PLL172_RECORD_PARSER_TESTS_OK",
    "V130_COMPILED_DEV_SERIAL_ONLY_OK",
    "PORT VERIFICATION PASSED"
  ],
  "residualRisks": [
    "Canonical BUILD_STATUS/SUMAR/X5_PROJECT/AGENTS state is stale or absent for the immutable v133 artifact.",
    "README gates have not been exercised on hardware; CPPCR1/MMIO excursion can still require physical ROM recovery.",
    "Late preflight is non-atomic with ARM; the contract mitigates this by requiring no intervening command and terminal raw word 14 evidence.",
    "Manifest files are intentionally not self-hashed."
  ],
  "noStagedFiles": true,
  "diffSummary": "Read-only audit; no project source, build, artifact, canonical-document, or hardware change was made.",
  "reviewFindings": [
    "correct: artifacts/usb-mode-selector-v133/README.md:18-29 - exact package hash/size, ZIP equality, and stale-build exclusion independently verified.",
    "correct: source-current/x5-research/x5-control.py:62-109 - strict preflight and terminal word-14 0x480900c5 acceptance verified.",
    "correct: artifacts/usb-mode-selector-v133/preflight-compiled-snippet.txt - two CPPCR1 loads/no CPPCR1 store independently reproduced from object disassembly.",
    "blocker: x5-research/BUILD_STATUS.md:83,94-99 - stale candidate/packaging state conflicts with the immutable artifact and blocks release-state/hardware GO.",
    "note: source-v132-to-v133.patch represents several omitted v132 snapshot files as full additions; v133 focused snapshot itself is hash-verified."
  ],
  "manualNotes": "No hardware was accessed. plan.md and progress.md were absent."
}
```