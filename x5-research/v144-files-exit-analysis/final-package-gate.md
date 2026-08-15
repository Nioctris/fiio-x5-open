# v144-files-exit final immutable-copy gate

Date: 2026-07-25

Verdict: **GO for copying these exact bytes only** from
`<TEMP_PATH>` into the currently absent
`artifacts/usb-mode-selector-v144-files-exit/`. This is an offline package-copy
verdict only. It does not authorize hardware execution, TF1/card writes, a
factory bundle, or any live/working claim.

## Review

- **Correct — exact final set:** the stage contains exactly 42 regular files.
  `FILES.txt` is a sorted, unique, exact 42-path enumeration. `SHA256SUMS`
  contains 41 unique non-self entries and covers every regular file except
  itself. Independent digest calculation and `sha256sum -c SHA256SUMS` pass all
  41 entries.
- **Correct — exact final evidence:** `FILES.txt` has SHA-256
  `047d433445f2810329db7d794940cb4e2d60a2851233c1b0b7e838cb6f5063ff`;
  `SHA256SUMS` has self SHA-256
  `0974e68624fe218e4d7a17c70345a11d15d5f82a58bf8b458a1a1209443c587b`;
  `package-audit.log` has SHA-256
  `d25f573f0ba7307cbd065f134fa0f37d8b6dec44e39d9aac10de7d49ad8d05ac`;
  and `reviews/package-rereview.md` has SHA-256
  `f445a089240c6ddb53392aa08191bac338c40ac4deadb2a009d10fd106d14c51`.
  A path-portable commitment over every relative path and file digest is
  `2569c5415ccb82e90ccdc80bb2a7c093fdd5f3700ec116a9de53b68a39cb17cb`.
- **Correct — rereview identity:** staged `reviews/package-rereview.md` is
  byte-identical to
  `x5-research/v144-files-exit-analysis/package-rereview.md`; the staged report
  is listed at `FILES.txt:17` and hashed at `SHA256SUMS:16`.
- **Correct — only expected delta:** the prior GO review captured the exact
  41-file list and 40-entry hash map in
  `<REDACTED_RESEARCH_RECORD> (records 46-47)
  and rechecked the unchanged stage tree in record 173. Comparing that evidence
  to the final stage proves that the only added path is
  `reviews/package-rereview.md`; all 38 files outside the three regenerated
  metadata files retain their prior hashes. The only changed pre-existing files
  are `FILES.txt`, `SHA256SUMS`, and `package-audit.log`, as required.
- **Correct — terminal audit:** `package-audit.log:52` is exactly
  `FINAL PACKAGE STAGE AUDIT PASSED`. The audit includes the corrected GO report
  and retains the prior historical BLOCK report rather than erasing it.
- **Correct — exclusions:** recursive `lstat`/name checks found zero symlinks,
  special files, `__pycache__` directories, `.pyc`/`.pyo` files, or
  factory-named files/payloads. The production destination is absent, so this
  gate cannot overwrite a prior immutable artifact.
- **Correct — origin and immutable-copy hashes:** all eight staged application
  artifacts/logs compare byte-for-byte with
  `build/usb-mode-selector-v144-files-exit/`; all four checked-bootloader
  artifacts/logs compare with
  `build/fiiox5-bootloader-v144-files-exit-b/`. The five binary hashes remain
  `305efb19...0578a`, `18d76c83...f7b18`, `87636779...03029`,
  `54310eb8...1259d`, and `cd74e4cc...360d0`, exactly as declared in
  `README.md:74-79`. All seven staged source/test/verifier snapshots still equal
  the current declared source.
- **Note — residual live risk:** physical Back/center behavior, the possible
  settings write, TF1 remount/integrity, and exact 12,692-byte recovery remain
  live-unqualified. Any byte change or a non-exact destination copy requires a
  fresh gate.
- **Note — tooling:** the reviewer runtime advertised unavailable `intercom`.
  No supervisor-dependent or tool-dependent work was claimed.

## Commands run

- Exact Python manifest/set/digest/lstat/name validation — passed: 42 files,
  41 non-self hashes, exact coverage, no forbidden entries.
- `(cd <TEMP_PATH> && sha256sum -c SHA256SUMS)`
  — passed all 41 entries.
- Historical 41-file list/hash-map comparison against the prior review
  transcript — passed: one added report, 38 stable hashes, and only three
  regenerated metadata files.
- `cmp` against eight canonical application origins, four canonical checked
  bootloader origins, the external corrected rereview, and seven current source
  snapshots — all passed.
- `tail -n 1 package-audit.log` — exact final marker passed.
- Destination existence check —
  `artifacts/usb-mode-selector-v144-files-exit/` is absent.
- `git diff --cached --name-only` — empty.

The stage and production destination were not modified during this review.
