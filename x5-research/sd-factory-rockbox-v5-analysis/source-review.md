## Review

### Verdict

**No source/build blocker found to staging `sd-factory-rockbox-v5` as a new immutable offline artifact.** The exact v142 payload is eligible for this separately versioned factory bundle because the user explicitly requested it and v142 run 3 narrowly accepted idle DAC→Files, read-only MSC/remount, and protected recovery. Factory cold X-Boot, autonomous TF1 mount/recovery, and stock boot after card removal remain unqualified and must not be described as accepted by this review.

### Correct

- **Single executable-source delta is constrained to v142 size/hash.** `build/sd-factory-rockbox-v5/source-v4-to-v5.patch:1-33` changes only `ROCKBOX_SIZE` from `0x1170d4` to `0x117b74`, the 32-byte Rockbox digest from v119's `69d173...1703` to exact v142 `23c201...6bb1`, and the matching two constants in `build_bundle.py`. The current constants are visible in `x5-research/sd-factory-loader-v5/factory-loader.c:6-9,58-63` and `x5-research/sd-factory-loader-v5/build_bundle.py:10-19`. Loader control flow, recovery digest, MMIO constants, linker script, and entry contract are unchanged from v4.
- **The selected payload is exact immutable v142.** `artifacts/usb-mode-selector-v142-files-ack/SHA256SUMS:19` records `rockbox.x5` as 1,145,716 bytes / SHA-256 `23c201c5cd89f5fa5586521e5f67b039f8e445f4b8cc3dcfba09a02ad2ea6bb1`; the v5 build log and postbuild audit record the same input. `x5-research/v142-files-ack-live/live-result-review-run3.md` establishes the narrow run-3 acceptance and explicitly permits exact v142 as input to a separately built/reviewed factory v5 while retaining the cold-boot exclusion.
- **Recovery placement is the first 4-KiB-aligned address after v142.** `verify_bundle.py:48-81` and `offline-verification.log:2-4` place v142 at `0x80004000..0x8011bb74`, recovery at `0x8011c000`, and report exactly 1,164 zero bytes (`0x48c`) between them. Recovery occupies `0x8011c000..0x8011f194`, far below its protected destination `0x82000000`. The bundle length remains 1,171,860 bytes because v4 already reserved this recovery source.
- **The accepted v3 card-reset sequence is preserved.** `factory-loader.c:253-260,296-323` disables interrupts, conditionally writes only MSC1 `STRPCL.STOP`, polls `MSC1_STAT.CLK_EN` with a compile-time 1,000,000-iteration bound, then configures all PD20..PD25 as input/no-pull before writing PF7 low. A timeout still performs isolation/PF7-low and fail-stops; it cannot power TF1 or jump. This matches the accepted contract and whitelist in `artifacts/sd-factory-rockbox-v3/README.md`.
- **PF7 remains low throughout all integrity/copy work.** In `factory-loader.c:319-337`, Rockbox is hashed first, recovery source is hashed, all 12,692 recovery bytes are copied to `0x82000000`, and the destination is re-hashed before the sole PF7-high write. Only then does the loader run cache handoff and call entry `0x80004000`. There is no intervening card-controller reset/start, CPM write, timer, filesystem, or storage command.
- **Recovery identity is unchanged and checked three times in the bundle path.** `factory-loader.c:66-71,323-335` embeds audited SHA-256 `e302fe3e...b09d5`, verifies source, copies exactly `0x3194` bytes, and verifies destination. `postbuild-audit.log` records the exact 12,692-byte audited hwstub input and `verify_bundle.py` confirms source/destination bounds.
- **XOR/layout and input refusal are covered.** `build_bundle.py:42-85` refuses any Rockbox or recovery size/hash mismatch before construction, zero-pads both gaps, and uses the audited 172-byte prime-derived repeating XOR key. `verify_bundle.py:55-84` independently decodes and checks every region/padding byte. `offline-verification.log` reports `ROUNDTRIP_OK`; `input-refusal-test.log` shows a same-size altered Rockbox rejected on digest.
- **ELF contract passes.** `elf-audit.txt` records ELF32 little-endian MIPS, O32/MIPS32, soft-float, entry `0x80001000`, one RX LOAD of `0x83c` bytes, no relocations, no undefined symbols, and no NAND-mutation symbols. `linker.ld:1-22` pins the entry and asserts the loader remains below `0x80004000`.
- **Compiled delta is exactly understood.** `disassembly-v4-to-v5.diff:1-12` contains one instruction change, the payload-length immediate at `0x80001054` (`0x1170d4` → `0x117b74`). `elf-audit.txt` records 447 instructions for both. The loader binaries differ in 34 bytes total: 32 digest bytes plus the two changed little-endian immediate bytes. Thus MMIO instruction order and recovery-source/copy/cache/jump instructions are unchanged.
- **No NAND path is present.** Source accesses are limited to CP0/cache operations, CPM gate read, MSC1 stop/status, GPIOD isolation, PF7 low/high, RAM SHA/copy, and the Rockbox entry. The ELF symbol audit reports no NAND/flash/erase/program mutation symbol and no undefined import through which such a path could enter.
- **Build hygiene evidence is clean.** `build.log` uses the verified `/opt/rockbox-toolchain`, `-msoft-float`, freestanding/no-PIC flags, and `-Wall -Wextra -Werror`. `postbuild-audit.log` reports no build warnings and source-whitespace PASS. Current `git status --short` showed only pre-existing unstaged/line-ending-noise entries and untracked files; no index-column entries were present, so no files are staged.

### Blocker

- **None for offline immutable staging.** Do not conflate staging with hardware acceptance.

### Notes / residual risks

- **Cold factory behavior remains unqualified.** A separately authorized disposable-TF1 cold test must still prove exact card hash after eject/reinsert, X-Boot launch, autonomous TF1 capacity/FAT32/mount without reinsertion, exact protected recovery, and normal stock boot after card removal. TF2 must remain physically absent because PF7 is shared.
- The requested repository-root `plan.md` and `progress.md` were absent (`ENOENT`), so no claims are based on them; the canonical project files, v3/v4 artifacts, v5 source/build evidence, v142 package, and run-3 review were available.
- This was read-only source/build review. No source, build, immutable artifact, card, player, USB device, or NAND operation was performed. Only this required review report was written.
- The runner reported the configured child `intercom` tool as unavailable. No intercom-dependent coordination or result is claimed.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete path/line findings verify the two-file v4-to-v5 payload constant delta, v142 provenance, 0x8011c000 layout with 1164-byte gap, unchanged bounded MSC1/GPIO/PF7/recovery/cache flow, XOR/refusal tests, ELF safety, and the exact one-instruction disassembly delta; no blockers were found for offline immutable staging."
    }
  ],
  "changedFiles": [
    "x5-research/sd-factory-loader-v5/factory-loader.c",
    "x5-research/sd-factory-loader-v5/build_bundle.py"
  ],
  "testsAddedOrUpdated": [
    "x5-research/sd-factory-loader-v5/verify_bundle.py",
    "build/sd-factory-rockbox-v5/input-refusal-test.log",
    "build/sd-factory-rockbox-v5/offline-verification.log",
    "build/sd-factory-rockbox-v5/postbuild-audit.log"
  ],
  "commandsRun": [
    {
      "command": "git status --short && find relevant v3/v4/v5/v142 files",
      "result": "passed",
      "summary": "Relevant evidence was inventoried; status showed no staged index entries."
    },
    {
      "command": "python3 verify_bundle.py ... (recorded in offline-verification.log/postbuild-audit.log)",
      "result": "not-run",
      "summary": "Not rerun during this read-only review; recorded output reports exact roundtrip, embedded bytes, zero padding, 1164-byte gap, and bounds PASS."
    },
    {
      "command": "host SHA vectors and altered-input refusal tests (recorded build outputs)",
      "result": "not-run",
      "summary": "Not rerun; existing logs report HOST_SHA_OK and REFUSAL_OK for a same-size digest mismatch."
    },
    {
      "command": "mipsel-elf readelf/nm/objdump audits (recorded in elf-audit.txt)",
      "result": "not-run",
      "summary": "Not rerun; recorded audit shows entry 0x80001000, O32 MIPS32 soft-float, one RX LOAD, no relocations/undefined/NAND mutation symbols, and 447 instructions."
    }
  ],
  "validationOutput": [
    "v142 payload: 1145716 bytes, SHA-256 23c201c5cd89f5fa5586521e5f67b039f8e445f4b8cc3dcfba09a02ad2ea6bb1.",
    "Layout: Rockbox 0x80004000..0x8011bb74; 1164 zero bytes; recovery source 0x8011c000..0x8011f194; destination 0x82000000.",
    "Bundle: 1171860 bytes; decoded SHA-256 51a5b2f9e8d8e95bd098dc8bb33e5b53e48595db72506c3cecae22fa218eb9af; encoded SHA-256 ff443bdaa621d0bfc00dd7ccecc244eb11ef49ab7250a3c9540ac1cc509f41fc.",
    "Compiled v4→v5 delta: one payload-length instruction plus 32 digest data bytes; 34 binary bytes differ total; MMIO order unchanged.",
    "Verdict: no blocker to immutable offline factory-v5 staging; cold factory boot remains unqualified."
  ],
  "residualRisks": [
    "Factory/X-Boot cold launch, autonomous TF1 mount/recovery, and normal stock boot after card removal remain untested for v5.",
    "TF2/dual-card behavior remains excluded; PF7 is shared and TF2 must be absent for the first cold gate.",
    "plan.md and progress.md requested by the task were absent.",
    "Recorded build/test commands were inspected from logs but not rerun during this review."
  ],
  "noStagedFiles": true,
  "diffSummary": "Relative to v4, executable loader integration changes only the embedded Rockbox length and 32-byte digest; build_bundle.py changes the matching expected length/digest. Recovery address/hash, loader flow, MMIO order, linker, and handoff remain unchanged. verify_bundle.py adds exact v5 layout/roundtrip validation.",
  "reviewFindings": [
    "no blockers for offline immutable staging",
    "note: cold factory boot and autonomous TF1/recovery/stock-return behavior remain unqualified",
    "note: requested plan.md and progress.md were absent"
  ],
  "manualNotes": "Read-only review; no hardware/card/NAND access and no source/build/artifact edits. The configured intercom child tool was unavailable."
}
```
