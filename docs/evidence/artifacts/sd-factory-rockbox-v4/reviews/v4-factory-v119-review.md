## Review

- **Correct:** No payload blocker found. The v4 C-source delta is limited to the intended v119 size, recovery-source address, and 32-byte v119 digest (`x5-research/sd-factory-loader-v4/factory-loader.c:6-10,57-68`). The bundle builder has the matching three pin changes (`x5-research/sd-factory-loader-v4/build_bundle.py:10-19`), and the Makefile changes only the Rockbox input from v116 to v119 (`x5-research/sd-factory-loader-v4/Makefile:25-29`). The linker script is byte-identical to v3.
- **Correct:** The compiled delta is equally narrow. Across 447 disassembled instructions, only five differ from v3: the Rockbox length immediate and four recovery-source/copy-loop address immediates (`x5-research/sd-factory-loader-v4/factory-loader.dis:29,62,64,69,74`). The loader binaries differ in 38 bytes total: six bytes across those five instructions and the intended 32-byte Rockbox digest. Fresh objdump instructions exactly match the saved disassembly.
- **Correct:** MMIO behavior and order are unchanged from accepted v3. The compiled path reads `CPM_CLKGR0` `0xb0000020`, conditionally writes 16-bit STOP to `MSC1_STRPCL` `0xb0022000`, and performs at most 1,000,000 reads of `MSC1_STAT` `0xb0022004` (`factory-loader.dis:19-57`). It then writes PD isolation in order to `0xb0010368`, `0xb0010334`, `0xb0010358`, `0xb0010348`, lowers PF7 through `0xb0010518`, performs the integrity/copy work, and raises PF7 once through `0xb0010514` (`factory-loader.c:231-242,274-320`; `factory-loader.dis:58-107,275-284`). Timeout still isolates and powers low before fail-stop; it cannot raise PF7 or jump.
- **Correct:** v119 is pinned exactly: 1,142,996 bytes (`0x1170d4`) with SHA-256 `69d173c81ac49d2946999ad3d73718b83f5e24c902f6bfad877f27fbbb601703`. Its memory range is `0x80004000..0x8011b0d4` (exclusive end), followed by exactly 3,884 zero bytes up to recovery at `0x8011c000`.
- **Correct:** Recovery remains exactly 12,692 bytes (`0x3194`), SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`, embedded at `0x8011c000..0x8011f194`, copied bytewise to `0x82000000`, and re-hashed there before PF7-high/cache handoff (`factory-loader.c:305-313`; `factory-loader.dis:58-79`). Bundle extraction matches the audited `utils/hwstub/stub/jz4760b/build/hwstub.bin` byte-for-byte.
- **Correct:** Independent XOR decode of `factory.x5` reproduces `factory-bundle.dec.bin` exactly using the unchanged 172-byte prime key. Both files are 1,171,860 bytes. Decoded SHA-256 is `0a1dc584230d3d9f6456f0b0e35743f60836f38d7cd7d509ab9f39893cff748d`; encoded `factory.x5` SHA-256 is `b5996e373c3d7df1615a141eb1263520a0fdb2bbf13b68972ddefd1f6c308178`. Loader/prefix padding, v119 bytes, 3,884-byte zero gap, and recovery bytes all match their source files.
- **Correct:** ELF is MIPS32 little-endian O32 soft-float, entry `0x80001000`, with one 2,108-byte RX LOAD segment, no relocations, no undefined symbols, and no suspicious NAND/flash/erase/program symbols. The ELF LOAD bytes equal `factory-loader.bin`. Exact compiled-code equivalence to v3 outside the intended constants/digest preserves v3's NAND prohibition; no NAND-like `0xb301xxxx`/`0xb341xxxx` words were found.
- **Fixed:** None; this was review-only and no project source was edited.
- **Blocker:** None found for the reviewed v4 payload before an SD write.
- **Note:** `x5-research/sd-factory-loader-v4/offline-verification.log:8` has an empty `MMIO references:` section, so that log alone does not attest MMIO safety. Line 5 uses the encoded hash under the generic label `BUNDLE_OK`, while the decoded bundle has the distinct hash above. This is an evidence-quality/documentation issue, not a binary blocker, because MMIO, layout, and both hashes were independently verified here.
- **Note:** This is static/offline clearance only. It does not qualify a v4 cold launch, TF2/dual-card behavior, codecs/soak, or line-out. No hardware was accessed and no SD/NAND write was performed.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete source, disassembly, ELF, binary, hash, roundtrip, layout, MMIO-order, poll-bound, recovery-copy, and NAND-prohibition findings are cited above with file paths and line numbers; no payload blocker was found and residual risks are stated."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "diff/cmp v3 versus v4 source, builder, linker, Makefile, loader binary, and disassembly",
      "result": "passed",
      "summary": "Only intended v119 pins/input and recovery relocation were found; compiled delta is five instructions plus the 32-byte digest."
    },
    {
      "command": "independent Python XOR roundtrip and decoded layout assertions",
      "result": "passed",
      "summary": "Exact roundtrip, source-byte matches, zero padding, 3,884-byte gap, 12,692-byte recovery, and final sizes/hashes passed."
    },
    {
      "command": "host-sha-test",
      "result": "passed",
      "summary": "Exited 0 for SHA-256 empty and abc vectors."
    },
    {
      "command": "mipsel-elf-readelf -h -l -S -r -A and mipsel-elf-nm",
      "result": "passed",
      "summary": "Entry 0x80001000, one RX LOAD, MIPS32 O32 soft-float, no relocations or undefined/suspicious mutation symbols."
    },
    {
      "command": "fresh objdump comparison and ELF LOAD-to-bin comparison",
      "result": "passed",
      "summary": "All 447 saved instructions equal fresh disassembly; ELF LOAD bytes equal factory-loader.bin."
    },
    {
      "command": "build_bundle.py with pinned v119/recovery inputs and /dev/null outputs",
      "result": "passed",
      "summary": "Builder accepted exact inputs and reproduced loader, decoded, encoded, and layout hashes."
    },
    {
      "command": "git diff --cached --name-only",
      "result": "passed",
      "summary": "No staged files."
    }
  ],
  "validationOutput": [
    "v119: 1142996 bytes, SHA-256 69d173c81ac49d2946999ad3d73718b83f5e24c902f6bfad877f27fbbb601703, range 0x80004000..0x8011b0d4",
    "Zero gap: 3884 bytes before recovery source 0x8011c000",
    "Recovery: 12692 bytes, SHA-256 e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5, destination 0x82000000",
    "Decoded bundle: 1171860 bytes, SHA-256 0a1dc584230d3d9f6456f0b0e35743f60836f38d7cd7d509ab9f39893cff748d",
    "Encoded factory.x5: 1171860 bytes, SHA-256 b5996e373c3d7df1615a141eb1263520a0fdb2bbf13b68972ddefd1f6c308178",
    "MMIO order and <=1000000 STAT-read bound are unchanged from v3; no NAND mutation path found"
  ],
  "residualRisks": [
    "Static/offline review cannot qualify the first v4 cold SD launch or runtime storage/recovery behavior.",
    "TF2/dual-card, codecs/soak, and line-out remain outside this review.",
    "offline-verification.log has an empty MMIO evidence section and ambiguously labels only the encoded bundle hash."
  ],
  "noStagedFiles": true,
  "diffSummary": "Review-only: v4 changes the v3 loader/builder only for v119 size/hash, recovery source 0x8011a000->0x8011c000, and the Makefile v119 input; compiled MMIO/control behavior is unchanged.",
  "reviewFindings": [
    "no blocker: x5-research/sd-factory-loader-v4 - intended source, compiled, bundle, recovery, MMIO, poll-bound, and NAND-safety properties verified",
    "note: x5-research/sd-factory-loader-v4/offline-verification.log:8 - MMIO references section is empty; independent disassembly review supplies the missing evidence",
    "note: x5-research/sd-factory-loader-v4/offline-verification.log:5 - BUNDLE_OK shows the encoded factory.x5 hash; decoded bundle hash is 0a1dc584230d3d9f6456f0b0e35743f60836f38d7cd7d509ab9f39893cff748d"
  ],
  "manualNotes": "No hardware, SD, USB, or NAND access occurred. Supervisor/intercom child tools were unavailable due the reported tool configuration error; this did not block the local read-only review."
}
```
