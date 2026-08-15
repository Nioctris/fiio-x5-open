# sd-factory-rockbox-v5 consistency/provenance oracle gate

## Inherited decisions

- `artifacts/sd-factory-rockbox-v3/` is the immutable, live-accepted factory-loader baseline. Its bounded MSC1 clock stop, PD20..PD25 isolation, PF7-low integrity/copy window, PF7-high handoff, fail-stop behavior, recovery copy to `0x82000000`, MMIO ordering, and no-NAND scope must remain unchanged.
- `artifacts/sd-factory-rockbox-v4/` is the offline precedent for relocating the recovery source to `0x8011c000`; it did not establish a factory cold-launch result.
- Exact v142 is accepted only for run 3's RAM-entered idle recorder-initialized DAC→Files ACK lifecycle, read-only MSC/remount, and prompt protected recovery. Recording finalization, writes, soak, native Windows, and factory/X-Boot cold boot remain unqualified.
- Experimental payloads remain RAM-only. NAND program/erase/format/flash is prohibited. TF2 must be absent during this factory experiment because PF7 is shared.
- Immutable accepted artifacts must not be changed. A v5 must be a new separately reviewed artifact, not a modification or relabeling of v142, v3, or v4.

## Diagnosis

### Gate verdict: **GO, narrowly, for offline v5 staging/review; no live acceptance**

The prior “do not add/authorize factory v5” language in the pre-run-3 v142 analysis was a planning gate, not a permanent safety invariant. It is now validly superseded by both required facts:

1. the exact immutable v142 payload passed run 3 within its narrow live scope (`x5-research/v142-files-ack-live/README.md` and `live-result-review-run3.md`); and
2. the user's later explicit request is recorded consistently in the canonical current-state documents (`AGENTS.md:280-287`, `SUMAR.md:491-499`, `X5_PROJECT.md:185-190`, and the v142 entry in `x5-research/BUILD_STATUS.md`).

Those current documents all use the correct narrow wording: exact v142 may be input to a **new separately built/reviewed factory v5**, while factory cold boot remains unqualified. Historical prohibitions in immutable/pre-run-3 review records should remain untouched as chronology.

### Exact payload and layout

The proposed source pins the correct immutable v142 payload:

- input: `artifacts/usb-mode-selector-v142-files-ack/rockbox.x5`
- size: `1,145,716` bytes = `0x117b74`
- SHA-256: `23c201c5cd89f5fa5586521e5f67b039f8e445f4b8cc3dcfba09a02ad2ea6bb1`
- load range: `0x80004000..0x8011bb74` (exclusive end)
- recovery source: `0x8011c000`
- gap: `0x48c` = `1,164` zero bytes
- recovery size: `12,692` bytes = `0x3194`
- recovery source range: `0x8011c000..0x8011f194` (exclusive end)
- recovery destination: `0x82000000`
- recovery SHA-256: `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`

The ranges do not overlap. The decoded/encoded bundle ends at `0x8011f194` and is `1,171,860` bytes from X-Boot load address `0x80001000`. The recovery source also remains far below its protected destination.

Current build outputs in `build/sd-factory-rockbox-v5/` are coherent with that layout:

- `factory-loader.bin`: 2,108 bytes, SHA-256 `1870fa20cff3c397d1fc8835c6cefaa9c485bde13c388e409a27db56b68883a7`
- `factory-loader.elf`: SHA-256 `84ea0765acce58a3eff75a7d697c4c1d613d8e0deb7e4ed6a67b8521138525ae`
- `factory-bundle.dec.bin`: 1,171,860 bytes, SHA-256 `51a5b2f9e8d8e95bd098dc8bb33e5b53e48595db72506c3cecae22fa218eb9af`
- `factory.x5`: 1,171,860 bytes, SHA-256 `ff443bdaa621d0bfc00dd7ccecc244eb11ef49ab7250a3c9540ac1cc509f41fc`

`x5-research/sd-factory-loader-v5/factory-loader.c` preserves the accepted control structure: interrupts off; conditional 16-bit MSC1 STOP; at most 1,000,000 STAT polls; PD20..PD25 isolate; PF7 low; payload and recovery-source hashes; recovery copy and destination hash; PF7 high; cache handoff; jump. Timeout isolates/powers low before fail-stop. No new NAND/filesystem/MSC-command path is visible in the source.

The build contains the expected review inputs—`source-v4-to-v5.patch`, `disassembly-v4-to-v5.diff`, `factory-loader.dis`, `elf-audit.txt`, `offline-verification.log`, `postbuild-audit.log`, host SHA test, and input-refusal record—but these are build evidence, not an immutable independently approved package. `artifacts/sd-factory-rockbox-v5/` does not yet exist.

## Drift / contradiction check

- **No current canonical contradiction.** `AGENTS.md`, `SUMAR.md`, `X5_PROJECT.md`, and `BUILD_STATUS.md` now consistently supersede the old planning prohibition and preserve the no-cold-boot claim.
- **High if copied wholesale:** `x5-research/sd-factory-loader-v5/__pycache__/` contains generated `.pyc` files. They must not enter a staged or immutable package. This repeats a known package-provenance hazard.
- **Low, documentation:** `x5-research/sd-factory-loader-v5/factory-loader.c` still says “unchanged v116 owns later reinit” and “v116 remuxes…” although the payload is v142. The executable behavior is unaffected, but a v5 source snapshot should say “Rockbox payload” or “v142” before final provenance is frozen.
- **Important scope boundary:** v142 run 3 proves behavior after full RAM upload/readback with an already parked recovery stub. It does not prove X-Boot decode/load, autonomous factory TF1 reset/mount, or recovery installation by this loader. Those are future v5 cold-run gates.
- **Historical records are not drift:** pre-run-3 v142 package reviews that prohibited factory work remain valid records of their time and should not be edited to look prospective.

## Recommendation

Proceed in this order only:

1. Correct the two stale v116 comments without changing behavior, rebuild in a fresh/versioned or fully audited v5 build context, and confirm executable outputs remain equivalent except for the already intended v142 size/digest immediates relative to v4.
2. Prepare a clean v5 **staging directory**, excluding `__pycache__`, with README, test/deployment contracts, `FILES.txt`, `SHA256SUMS`, exact input hashes, loader source/linker/builder/verifier, binaries, decoded/encoded bundle, v4→v5 source/disassembly deltas, fresh ELF/disassembly/MMIO/poll-bound/NAND-symbol audits, and exact layout assertions.
3. Obtain an independent package review that verifies every staged regular file, hashes the manifest, independently XOR-decodes `factory.x5`, compares embedded v142 and recovery bytes to immutable/audited sources, verifies zero padding and ranges, compares compiled control flow/MMIO order to accepted v3/v4, and confirms no undeclared files or mutation symbols.
4. Only after that review returns GO, publish one new immutable `artifacts/sd-factory-rockbox-v5/` and use its exact reviewed `factory.x5` for a separately authorized transactional TF1 copy.
5. For deployment: use disposable TF1; keep TF2 physically absent; preserve/read-hash the existing unidentified card payload off-card; ensure no competing updater/factory names; copy through a non-triggering host temporary file, hash before atomic replacement, remove the temporary/old on-card name, flush and safely unmount, physically reinsert/read-only hash, and verify only the reviewed `factory.x5` is active. Do not treat the copy as permission to cold-launch.
6. A first cold X-Boot launch requires a separate explicit authorization and contract. Acceptance would require autonomous TF1 capacity/FAT32/mount, exact protected recovery, and normal stock boot after card removal. Until then status is **offline packaged/deployed only; factory cold launch unqualified**.

This is the best move because it honors the user's request while preserving the distinction between payload eligibility, package integrity, SD deployment, and live factory acceptance.

## Risks

- The 1,164-byte payload-to-recovery gap is valid but smaller than v4's 3,884-byte gap; any payload rebuild invalidates the layout and must be re-pinned rather than assumed to fit.
- The current recovery input path under `utils/hwstub/.../build/` is mutable even though its bytes match the audited hash. Independent review must compare the embedded bytes against accepted immutable/live-audited recovery evidence.
- Transactionally replacing the existing unidentified `factory.x5` changes TF1 and can destroy the only copy of that unknown payload unless it is preserved and hashed off-card first.
- X-Boot filename precedence and leftover temporary/updater names can select an unintended image; deployment review must check the complete TF1 root namespace.
- TF2/shared-PF7 behavior, active recording, writes, soak, and factory cold behavior remain outside accepted evidence.
- The requested `intercom`/supervisor extension was unavailable due runner configuration. No tool-dependent coordination is claimed.

## Need from main agent

No policy decision is missing for offline staging: canonical scope already records the user's request. The main agent must not authorize TF1 copy until an independent package review returns GO, and must obtain separate user authorization before any cold launch.

## Suggested execution prompt

No executor handoff is warranted from this read-only oracle gate. The next action is a narrowly scoped package-staging/review step, not hardware execution.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete severity-tagged findings cite canonical AGENTS/SUMAR/X5_PROJECT/BUILD_STATUS scope, v142 run-3 evidence, accepted v3 and v4 artifact READMEs/review, and proposed v5 source/build paths with exact payload, recovery, loader, decoded-bundle and factory hashes/layout."
    }
  ],
  "changedFiles": [
    "<LOCAL_PATH>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "Read canonical project documents, v142 run-3 README/review, accepted v3 README, v4 README/review, and proposed v5 loader/builder/verifier/Makefile",
      "result": "passed",
      "summary": "Confirmed current supersession scope, historical boundary, accepted loader precedent, payload/recovery pins, and no-cold-launch distinction."
    },
    {
      "command": "find/ls proposed v5 source and build plus existing factory artifacts",
      "result": "passed",
      "summary": "Found source/build evidence, no artifacts/sd-factory-rockbox-v5 package, and generated __pycache__ contamination that must be excluded."
    },
    {
      "command": "sha256sum and stat proposed v5 build outputs plus exact v142 and recovery inputs",
      "result": "passed",
      "summary": "v142 is 1,145,716 bytes/23c201c5...ea6bb1; recovery is 12,692 bytes/e302fe3e...b09d5; bundle outputs and sizes are recorded above."
    },
    {
      "command": "git status --short; git diff --cached --name-only; git diff --name-only --ignore-space-at-eol",
      "result": "passed",
      "summary": "Repository has extensive pre-existing port/line-ending/untracked noise; Git index is empty. No source, artifact, SD, or hardware change was made by this review."
    }
  ],
  "validationOutput": [
    "Canonical current state explicitly allows exact v142 only as input to a new separately built/reviewed factory v5.",
    "v142 range 0x80004000..0x8011bb74; 0x48c/1,164-byte gap; recovery source 0x8011c000..0x8011f194; destination 0x82000000.",
    "Decoded and encoded proposed bundles are each 1,171,860 bytes; encoded SHA-256 ff443bdaa621d0bfc00dd7ccecc244eb11ef49ab7250a3c9540ac1cc509f41fc.",
    "Verdict: GO for clean offline staging and independent review; no GO yet for TF1 copy or cold launch."
  ],
  "residualRisks": [
    "Independent package review has not yet accepted an immutable v5 artifact.",
    "Generated __pycache__ files must not be copied into staging/artifact.",
    "Current v5 source has two stale v116 comments that should be corrected before provenance is frozen.",
    "TF1 replacement can lose the unidentified prior payload and leftover trigger filenames can alter X-Boot selection.",
    "Factory cold launch, autonomous mount/recovery, stock boot after card removal, TF2, writes, recording finalization and soak remain unqualified."
  ],
  "noStagedFiles": true,
  "diffSummary": "Review-only output. No project source, build output, immutable artifact, TF1, USB device, or hardware was modified.",
  "reviewFindings": [
    "no blocker: AGENTS.md:280-287, SUMAR.md:491-499, X5_PROJECT.md:185-190, and x5-research/BUILD_STATUS.md - current canonical scope validly supersedes the pre-run-3 no-factory-v5 planning gate only for separate offline v5 construction/review",
    "high if copied wholesale: x5-research/sd-factory-loader-v5/__pycache__ - undeclared generated bytecode must be excluded from package staging",
    "low: x5-research/sd-factory-loader-v5/factory-loader.c - two inherited comments incorrectly name v116 instead of the v142/current Rockbox payload",
    "no layout blocker: build/sd-factory-rockbox-v5 - v142 ends at 0x8011bb74, recovery occupies 0x8011c000..0x8011f194, and current bundle is 1,171,860 bytes",
    "scope blocker for deployment/live claims: artifacts/sd-factory-rockbox-v5 is absent and no independent final package review or factory cold launch exists"
  ],
  "manualNotes": "User request and TF1 physical confirmations are manual evidence recorded in canonical/live documentation. The configured intercom extension was unavailable; no coordination success is claimed."
}
```
