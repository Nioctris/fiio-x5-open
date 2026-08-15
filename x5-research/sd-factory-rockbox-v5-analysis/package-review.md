## Review

### Verdict: **GO**

**GO for exactly one immutable copy** of `<TEMP_PATH>` to the currently absent `artifacts/sd-factory-rockbox-v5/`. This is only an offline package/deployment approval. It does not authorize a cold X-Boot launch.

### Correct

- **Manifest/package hygiene:** `<TEMP_PATH>` names exactly all 28 regular files. `SHA256SUMS:1-27` has one valid hash for every file except itself; `sha256sum -c` passed all 27. Independent `find` comparison found no omitted/extra file, symlink, special file, bytecode, `__pycache__`, object file, or duplicate manifest entry. The tree has exactly 28 regular files and three directories.
- **Copy destination and Git state:** `artifacts/sd-factory-rockbox-v5/` is absent, so the requested operation can create rather than overwrite it. `git diff --cached --name-only` returned zero entries. The extensive working-tree noise is pre-existing and unrelated.
- **Exact final origins:** Every packaged build output/audit named in `origin-build.txt:1-21` compares byte-for-byte with `build/sd-factory-rockbox-v5-final/`. Every file under staged `source/` compares exactly with `x5-research/sd-factory-loader-v5/`; the two staged reviews compare exactly with the canonical v5 analysis reviews. This confirms the final, comment-corrected build/source origins rather than the earlier development build.
- **Canonical scope and user request:** `x5-research/sd-factory-rockbox-v5-analysis/PLAN.md:5-18`, current `AGENTS.md` state, and `x5-research/BUILD_STATUS.md` identify exact v142 as eligible only for a separately built/reviewed factory v5 after the user's explicit TF1 request. Staged `README.md:7-24` preserves v142's narrow accepted scope and does not promote active recording, writes, native Windows, soak, Dev root creation, or factory boot.
- **Exact v142 input:** `artifacts/usb-mode-selector-v142-files-ack/SHA256SUMS:22` and an independent rerun give 1,145,716 bytes and SHA-256 `23c201c5cd89f5fa5586521e5f67b039f8e445f4b8cc3dcfba09a02ad2ea6bb1`. The decoded bundle's v142 range compares byte-for-byte with that immutable artifact.
- **Audited recovery:** The selected input is 12,692 bytes with SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`. This is the same full-stub identity accepted pre/post in `x5-research/v142-files-ack-live/README.md:35-42,144-147` and `live-result-review-run3.md:29`. The decoded recovery range compares byte-for-byte with the selected input; loader source embeds that exact digest at staged `source/factory-loader.c:66-71` and checks source and destination.
- **Independent XOR/layout/padding/ranges:** A standalone `PYTHONDONTWRITEBYTECODE=1` Python implementation regenerated the 172-byte prime-derived XOR key without importing staged code and decoded `factory.x5` exactly to `factory-bundle.dec.bin`. It independently proved: loader 2,108 bytes; zero prefix through offset `0x3000`; v142 at `0x80004000..0x8011bb74`; exactly 1,164 zero bytes to recovery; recovery at `0x8011c000..0x8011f194`; no trailing bytes; recovery destination `0x82000000` is disjoint; encoded/decoded size 1,171,860; encoded SHA-256 `ff443bdaa621d0bfc00dd7ccecc244eb11ef49ab7250a3c9540ac1cc509f41fc`.
- **Loader ELF:** Fresh `mipsel-elf-readelf/nm/objdump` checks show ELF32 little-endian MIPS, O32/MIPS32, soft-float, entry `0x80001000`, one RX LOAD at `0x80001000` of `0x83c` (2,108) bytes, 447 instructions, no relocations, no undefined symbols, and no NAND/flash/erase/program/write-page mutation symbol. Staged `source/linker.ld` is byte-identical to v4.
- **v4→v5 delta:** Direct v4/stage comparison found four source hunks: Rockbox size, 32-byte digest, and two comment-only corrections, as documented in `source-v4-to-v5.patch`. The compiled disassembly has exactly one hunk/instruction change at `0x80001054`, `0x1170d4 -> 0x117b74`; loader binaries differ in exactly 34 bytes (two immediate bytes plus 32 digest bytes). Thus no MMIO, recovery, cache, or jump instruction drift is present.
- **Bounded loader ordering:** Staged `source/factory-loader.c:253-269,276-340` preserves accepted v3/v4 behavior: interrupts off; conditional 16-bit MSC1 STOP; at most 1,000,000 STAT polls; PD20..PD25 input/no-pull isolation; PF7 low; timeout fail-stop; v142 hash; recovery-source hash; exact `0x3194` copy; destination hash; sole PF7-high restore; sync; cache handoff; entry at `0x80004000`. No CPM gate write, controller reset/start, filesystem/card command, or NAND path was added. The one-instruction compiled delta independently proves this order is unchanged from v4.
- **README gate separation:** Staged `README.md:72-88` gives a transactional TF1 contract: inventory and preserve/hash an existing payload, reject competing trigger names, stage under a non-trigger name, sync/hash, atomically replace only root `factory.x5`, safely unmount, then physically reattach and verify read-only. `README.md:90-100` explicitly requires separate authorization for cold launch, TF2 absent, and a narrowly bounded no-write first run.

### Blocker

- **None for the one immutable artifact copy.**

### Note / residual risk

- After this GO and successful immutable copy, **the already explicit user request is sufficient for transactional TF1 deployment under the exact staged README contract**. No additional user authorization is needed merely to copy the reviewed file transactionally. The executor must still inventory/preserve the old root payload, refuse competing triggers, verify hashes before and after safe unmount/reattach, and avoid hardware/NAND launch actions.
- **Cold launch remains separately unauthorized.** Copying to TF1 must not be treated as permission to power-cycle into X-Boot or execute `factory.x5`; that needs a new explicit authorization under `README.md:90-100`.
- Factory-v5 autonomous TF1 reset/mount, recovery installation, normal stock return, TF2 behavior, card writes, recording, and soak remain unqualified.
- One attempted extra direct `cmp` used guessed run-3 recovery filenames and exited after all independent XOR/ELF/v4-delta checks had already passed. This does not weaken the recovery conclusion: exact current input/embedded hashes were independently checked, and accepted run-3 evidence records byte-identical audited/pre/post files. No stage file was modified.
- The configured child `intercom` tool is unavailable due runner configuration; no intercom-dependent work is claimed.

### Files changed by this review

- `<REDACTED_RESEARCH_RECORD> only.
- No stage, source, build, artifact target, TF1, hardware, or Git index content was modified.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete path/range findings verify the exact 28-file/27-hash package, origins, immutable v142 and audited recovery identities, independent XOR/layout/padding, ELF safety, v4-to-v5 compiled delta, unchanged bounded MMIO/recovery/cache order, and deployment/cold-launch separation."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "PYTHONDONTWRITEBYTECODE=1: count/compare FILES.txt against find output; sha256sum -c SHA256SUMS; scan special files, links, bytecode and duplicates",
      "result": "passed",
      "summary": "Exactly 28 regular files/27 non-self hashes; all hashes pass; no undeclared, special, linked, bytecode, cache, object, or duplicate entry."
    },
    {
      "command": "cmp staged outputs/source/reviews against build/sd-factory-rockbox-v5-final, x5-research/sd-factory-loader-v5, and canonical analysis reviews",
      "result": "passed",
      "summary": "All declared final build, source, and review origins are byte-exact."
    },
    {
      "command": "PYTHONDONTWRITEBYTECODE=1 standalone prime-XOR decoder and explicit byte/range/padding assertions",
      "result": "passed",
      "summary": "Exact roundtrip; loader/v142/recovery bytes, zero padding, non-overlap, ranges, size and factory hash all pass independently of staged verifier code."
    },
    {
      "command": "mipsel-elf-readelf -h -l -A -r; mipsel-elf-nm -u/-a; mipsel-elf-objdump -d",
      "result": "passed",
      "summary": "ELF32 LE MIPS O32/MIPS32 soft-float, entry 0x80001000, one 2108-byte RX LOAD, 447 instructions, no relocations/undefined/NAND mutation symbols."
    },
    {
      "command": "diff v4 source/disassembly; cmp v4 linker; cmp -l v4/v5 loader",
      "result": "passed",
      "summary": "Four intended source hunks, one compiled instruction hunk, identical linker, and exactly 34 differing loader bytes."
    },
    {
      "command": "cmp guessed x5-research/v142-files-ack-live/recovery-pre-run3.bin and recovery-post-run3.bin paths",
      "result": "failed",
      "summary": "Guessed filenames were not valid; accepted live README/review and exact current input/embedded hash checks provide the cited recovery evidence."
    },
    {
      "command": "test target absence; git diff --cached --name-only",
      "result": "passed",
      "summary": "artifacts/sd-factory-rockbox-v5 is absent and the Git index has zero staged files."
    }
  ],
  "validationOutput": [
    "Manifest: 28 files, 27 valid non-self hashes, no bytecode/special/undeclared files.",
    "v142: 1145716 bytes, SHA-256 23c201c5cd89f5fa5586521e5f67b039f8e445f4b8cc3dcfba09a02ad2ea6bb1.",
    "Recovery: 12692 bytes, SHA-256 e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5.",
    "Layout: v142 0x80004000..0x8011bb74; 1164 zero bytes; recovery 0x8011c000..0x8011f194; destination 0x82000000.",
    "factory.x5: 1171860 bytes, SHA-256 ff443bdaa621d0bfc00dd7ccecc244eb11ef49ab7250a3c9540ac1cc509f41fc.",
    "Verdict: GO for one immutable artifact copy; existing explicit request then suffices for README-contract transactional TF1 deployment; cold launch separately unauthorized."
  ],
  "residualRisks": [
    "Factory/X-Boot cold launch, autonomous TF1 mount/recovery installation, and stock return remain untested and unauthorized.",
    "Deployment must preserve/hash the unidentified existing root payload and refuse competing trigger names.",
    "TF2, writes, active recording, soak, and broader factory behavior remain excluded."
  ],
  "noStagedFiles": true,
  "diffSummary": "Review output only. The reviewed stage is unchanged. Relative to v4, loader source changes v142 size/digest plus two comments; compiled code changes one size-immediate instruction and loader binary differs by 34 bytes total.",
  "reviewFindings": [
    "no blockers: <TEMP_PATH> is approved for one immutable copy to the absent artifact target",
    "note: staged README deployment contract is authorized by the already explicit user request after package GO",
    "blocker for live execution: cold factory launch remains separately unauthorized and unqualified"
  ],
  "manualNotes": "Review was read-only except for this required report. No stage/hardware/TF1/NAND operation occurred. Child intercom was unavailable due configuration."
}
```
