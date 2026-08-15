# v133 packaged-artifact oracle audit

## Inherited decisions

- v128/v129 are rejected and prohibited from relaunch. v130 is exhausted because its live parser could not meet the strict evidence contract; v131 accepted record transport only; v132 made one safe PLL1-off refusal (`CPPCR1=0x48090006`) and is exhausted.
- A v133 successor must be RAM-only, Serial-only Dev (`0525:a4aa`), begin from a physical power/ROM reset rather than warm v132 state, retain the audited recovery stub, and preserve the v130/v132 PLL/USB safety objects.
- The lone authorized v133 run is conditional: no NAND/card/audio/DAC/Files/GPIO/unrelated monitor actions, no retries, and recovery after every outcome. A PASS can qualify only the unloaded detached-consumer PLL172 excursion—not 192 kHz, divider/BCLK, AIC/DAC, DMA, playback, or audio quality.
- This audit is read-only: no source/artifact edits and no hardware access were authorized.

## Diagnosis

**Package identity — PASS.** `artifacts/usb-mode-selector-v133/` passes its complete `SHA256SUMS` manifest. Its `rockbox.elf`, `rockbox.x5`, `rockbox.zip`, and `rockbox.map` are byte-identical to the authoritative `build/usb-mode-selector-v133-preflight/` products. The image is 1,150,312 bytes, SHA-256 `110e16bf141e33ab47c7764b30c1592621f20c5af6568b85f14c68df82dabbcc`; ELF and ZIP hashes are respectively `2e1993e5a44f5fba161529d8be9acb38969f3e06a1c0323ae4c643c68da087a5` and `d159c4c366a94ab3015cf58ce67ac94f4670d1eac5aa3d8d8380e0632f0e4e79`. `rockbox.zip:.rockbox/rockbox.x5` is exactly the standalone image.

**Stale-directory exclusion — PASS.** `build/usb-mode-selector-v133/rockbox.x5` is 1,150,120 bytes / `0c66f6b3471fdc78083085a173af953aa724410821af1b24e4f02a08aeb9edf6`, exactly v132 and different from the packaged image. It was not used. `artifacts/usb-mode-selector-v133/origin-build.txt` names the correct `v133-preflight` build, and direct `cmp` proves it.

**Critical safety scope — PASS.** Direct SHA-256 comparison across `build/usb-mode-selector-v130-package/`, `build/usb-mode-selector-v132/`, and `build/usb-mode-selector-v133-preflight/` confirms byte identity for:

- `firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.o`: `3ccf5cac...591bc0b`;
- `firmware/target/mips/ingenic_jz47xx/usb-jz4760.o`: `f7336347...e906433`;
- `firmware/usb.o`: `311ccece...708c043e`.

The evidence patch lists additional files only because v132's focused source snapshot omitted pre-existing files. Direct v132→v133-preflight object checks show `audiohw-fiio_x5.o` (`206d6d3b...2f067bc`) and `system-jz4760.o` (`b31c2ad4...f3cf1e6`) also remain byte-identical; the expected changed object is only `debug-fiio_x5.o`. Thus the source-snapshot presentation is imperfect provenance, but it does not hide a compiled audio/system change.

**Preflight and terminal attestation — PASS.** Packaged target source `source-current/firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.c:1247-1258` reads `CPPCR1` exactly twice around `udelay(100)`, requires both raw values to equal `0x480900c5`, and only formats a reply. The packaged disassembly evidence in `preflight-compiled-snippet.txt` shows two loads from `0xb0000030`, the 100-us call, and no MMIO store in this window (the two `sw` instructions are stack/reply handling).

The host answer is **yes**: `pll172-require-pass` now attests the exact raw pre-worker baseline. `source-current/x5-research/x5-control.py:83-107` rejects a record unless `words[14]` (`before_cppcr1`) is exactly `0x480900c5`; `:615-623` makes `pll172-require-pass` fail unless the resulting status contains `accepting=1`. Direct execution against the packaged source accepted the preserved v130 63-word record with word 14 `0x480900c5`, then rejected the same record after a one-bit change to word 14. Therefore a merely enabled/stable but non-exact raw baseline cannot be called an accepting PASS by this host command.

**Tests/static evidence — PASS.** Packaged logs contain `PLL172_PREFLIGHT_TESTS_OK`, record-parser/diagnostic/model/Serial-only successes, `V133_FULL_OFFLINE_AUDIT_OK`, no record-only selftest symbol/string, and `PORT VERIFICATION PASSED`. This audit re-ran the focused tests and full verifier after proving all 22 packaged focused source files equal the worktree. The verifier again reported the exact embedded X5 hash. ELF is 32-bit little-endian MIPS, entry `0x80004000`, soft-float; the undefined-symbol and NAND-mutation reports are empty; ZIP integrity passes.

## Drift / contradiction check

- **Medium — ledger/documentation drift:** `x5-research/BUILD_STATUS.md` still calls `artifacts/usb-mode-selector-v132/` the current artifact and says final v133 packaging remains pending, while the immutable v133 package now exists and passes integrity. This violates the repository's same-turn ledger requirement. It is not a binary or hardware-safety defect, but mutable canonical status documents must be reconciled before anyone labels v133 current/ready.
- **Low — source-evidence clarity:** `artifacts/usb-mode-selector-v133/source-v132-to-v133.patch` represents several v132 snapshot omissions as whole-file additions (`jz4760b.h`, `audiohw-fiio_x5.c`, and `system-jz4760.c`). The direct object equality above resolves the safety question, but the patch alone is not clean proof that those files were newly changed.
- **No package-byte drift found:** the artifact is not stale v133/v132 output, its source snapshot matches the inspected worktree, and the three specified critical hardware objects are exactly equal through v130/v132/v133.

## Recommendation

**Final package verdict: GO (attested technical package).** The immutable artifact is authentic, self-consistent, sourced from `build/usb-mode-selector-v133-preflight/`, excludes stale v132 bytes, preserves the critical hardware objects, and carries passing tests/verifier/evidence. Reconcile `BUILD_STATUS.md` and associated mutable summaries as an administrative prerequisite; do not alter the immutable package.

**Conditional one-shot verdict: GO only if every gate below is met; otherwise abort before ARM and recover.**

1. Both SD slots empty; headphones/line-out disconnected. User performs an actual physical power/ROM reset, then the validated ROM → DDR → hwstub chain. Do not reuse v132's warm `fee1:dead` state.
2. Before Rockbox, require hwstub 4.3/JZ4760(B), park and compare all 12,692 recovery bytes to SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`, and make the read-only hwstub CPPCR1 read at `0xb0000030`. It must be exactly `0x480900c5`; otherwise no launch/no ARM.
3. Verify package identity, upload and read-compare all 1,150,312 image bytes, then RAM-jump to `0x80004000`.
4. Require only healthy Dev `0525:a4aa`, ping/LCD/UI, no reset/sound/anomaly. Immediately issue exactly one `pll172-preflight`; require `first=480900c5`, `second=480900c5`, `exact=1`, and host `accepting=1`. No other Dev command may intervene before ARM.
5. Issue exactly one `pll172-arm`. Only `ARMED` with its token permits exactly one matching `pll172-go`, which must return `QUEUED`. Refusal, malformed reply, timeout, reset, UI/CDC anomaly, or GO rejection means no GO/retry/relaunch.
6. After at least two seconds, make one bounded standalone status query. Only if terminal, make at most one `pll172-require-pass` attempt (its internal initial/final status reads are part of the strict retrieval protocol). Busy, timeout, malformed/non-accepting evidence, or CDC/UI loss proceeds directly to recovery.
7. Positive acceptance additionally requires the exact 63-word/252-byte checksummed, phase-complement record; PASS/error zero; unchanged reset generation; qualified target/rollback and restoration invariants; host `accepting=1`; and decoded raw `before_cppcr1=480900c5`.
8. Recover after every outcome, with one controlled `hwstub` if CDC is healthy or one physical ROM recovery otherwise, and compare all 12,692 recovery bytes. The first launch consumes v133 regardless of result.

This preserves the inherited fail-closed choice: a different fresh reset tuple may cause a safe no-launch/refusal, never a predicate relaxation or retry.

## Risks

- The physical reset, exact hwstub CPPCR1 preflight, v133 launch, retained record, and recovery have not been live-tested. CPPCR1/CPCCR operations can still hard-stall before software limits, requiring physical ROM recovery.
- Preflight and ARM remain separate commands. The immediate/no-intervening-command rule plus terminal raw word-14 attestation bounds the TOCTOU evidence gap; it does not atomically prevent a state change.
- The current canonical ledger/summaries are stale with respect to the existing immutable artifact. This could cause a procedural or wrong-artifact error unless corrected.
- A strict PASS has deliberately narrow scope and must not be extended into a 192-kHz/audio claim.

## Need from main agent

No design decision is needed. Reconcile mutable status documentation, then obtain the user-controlled physical reset only when electing to consume the conditional one-shot authorization.

## Suggested execution prompt

No executor handoff is warranted by this audit. No hardware action is authorized without the conditional contract above.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete severity-ranked findings cite artifact/build paths, direct byte comparisons, SHA-256 values, source locations, test/verifier results, live rules, and residual risks."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "sha256sum -c artifacts/usb-mode-selector-v133/SHA256SUMS; cmp artifact products with build/usb-mode-selector-v133-preflight; unzip -p/cmp embedded image",
      "result": "passed",
      "summary": "Manifest passed; ELF/X5/ZIP/map match authoritative preflight build; ZIP member matches standalone X5."
    },
    {
      "command": "sha256sum/cmp v130-package, v132, and v133-preflight critical objects; stale-v133/v132 comparisons",
      "result": "passed",
      "summary": "All three critical safety objects are byte-identical; packaged v133 differs from stale v133 and stale v133 equals v132."
    },
    {
      "command": "Direct Python evaluation of packaged x5-control.py preflight and pll172_acceptance using v130 baseline record plus one-bit word-14 mutation",
      "result": "passed",
      "summary": "Exact preflight accepted; malformed/mismatched replies rejected; exact raw before_cppcr1 accepted and one-bit drift rejected."
    },
    {
      "command": "Packaged focused tests plus x5-research/verify-port.py against build/usb-mode-selector-v133-preflight",
      "result": "passed",
      "summary": "Preflight, parser, structural/model, compiled Serial-only tests and full verifier passed; verifier attested X5 hash 110e16bf...dabbcc."
    },
    {
      "command": "git diff --cached --quiet",
      "result": "passed",
      "summary": "No staged files."
    }
  ],
  "validationOutput": [
    "SHA256SUMS_OK",
    "ARTIFACT_EQUALS_V133_PREFLIGHT_BUILD",
    "ZIP_MEMBER_EQUALS_STANDALONE_X5",
    "V133_PACKAGE_DIFFERS_FROM_STALE_V132_BUILD; STALE_V133_EQUALS_V132",
    "HOST_PREFLIGHT_AND_REQUIRE_PASS_EXACT_RAW_BASELINE_OK",
    "PLL172_PREFLIGHT_TESTS_OK; PLL172_RECORD_PARSER_TESTS_OK; PLL172_DIAGNOSTIC_TESTS_OK; PLL172_DIAGNOSTIC_MODEL_TESTS_OK; V130_COMPILED_DEV_SERIAL_ONLY_OK",
    "PORT VERIFICATION PASSED"
  ],
  "residualRisks": [
    "No v133 hardware run has occurred; physical reset provenance, exact preflight, terminal evidence and recovery remain live gates.",
    "Preflight-to-ARM is not atomic; require immediate command-clean sequencing and exact terminal word-14 attestation.",
    "Canonical BUILD_STATUS/current summaries remain stale relative to the packaged artifact.",
    "A PASS remains limited to the unloaded PLL172 excursion."
  ],
  "noStagedFiles": true,
  "diffSummary": "Read-only audit; no project source, build, immutable artifact, canonical document, or hardware state was changed. Only this required oracle report was written.",
  "reviewFindings": [
    "medium: x5-research/BUILD_STATUS.md - still names v132 as current artifact and v133 packaging pending although artifacts/usb-mode-selector-v133 now exists and verifies; reconcile mutable ledger/summaries before operational use.",
    "low: artifacts/usb-mode-selector-v133/source-v132-to-v133.patch - source snapshot omissions appear as full-file additions; direct v132/v133 object equality resolves the relevant compiled-scope concern.",
    "no package blocker: artifacts/usb-mode-selector-v133/rockbox.x5 is exactly build/usb-mode-selector-v133-preflight/rockbox.x5 (110e16bf...dabbcc), not stale v133/v132 bytes.",
    "no attestation blocker: source-current/x5-research/x5-control.py:89 and :622 require exact raw before_cppcr1=0x480900c5 through accepting=1 for pll172-require-pass."
  ],
  "manualNotes": "No hardware was accessed. The final technical package verdict is GO; the one-shot verdict remains conditional on the physical/reset/recovery/preflight gates stated above."
}
```
