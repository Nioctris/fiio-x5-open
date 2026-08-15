# v133 prepackage oracle audit

## Inherited decisions

- v128 and v129 are rejected and prohibited from relaunch; no 192-kHz stream or advertisement is authorized.
- v130's only run produced strong retained PASS evidence but failed the mandatory live parser contract; it is exhausted. v131 accepted only record transport and is exhausted.
- v132 preserved v130's hardware path and used the accepted parser. Its one ARM safely refused with `err=0x20`, no token/GO/retry, because inherited CPPCR1 was `0x48090006` with PLL1 disabled. v132 is exhausted.
- Any successor must start with a physical ROM/power reset, remain RAM-only/Serial-only Dev, preserve the v130/v132 PLL and USB safety objects exactly, verify the parked recovery and full payload byte-for-byte, perform a read-only CPPCR1 preflight, execute at most one conditional ARM/GO sequence, and recover after every outcome. NAND/card writes and unrelated commands remain forbidden.
- The requested task is read-only: no packaging edits and no hardware action in this audit.

## Diagnosis

v132 behaved correctly. `x5-research/v132-pll172-live/arm.txt` contains only `PLL172 REFUSED err=00000020`. The retained record in `x5-research/v132-pll172-live/record-retained-decoded.txt` is a coherent terminal REFUSED record with error `0x20`, zero token and zero before/target/rollback fields, consistent with refusal before diagnostic mutation. `x5-research/v132-pll172-live/cppcr1-post.txt` records `0x48090006` (`PLL1EN=0`, `PLL1S=0`). The pre/post recovery images are each 12,692 bytes, byte-identical, and hash to the audited `e302fe3e...b09d5`; the retained record is 252 bytes and hashes to `fdc4d3d9...21d3721d`. This supports the documented conclusion in `x5-research/v132-pll172-live/README.md`: startup state, not PLL-transition behavior, was discriminated.

The v133 change is appropriately narrower than changing ARM or the worker. In `firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.c:18,1247-1258`, the new command takes two CPPCR1 samples 100 us apart and reports acceptance only for exact `0x480900c5`. That value is not speculative: the retained v130 record in `x5-research/v130-pll172-live/pll172-record-post-recovery-decoded.txt` records both `before_cppcr1=480900c5` and `after_cppcr1=480900c5`, while v132's refusal state was `0x48090006`.

Compiled audit of `build/usb-mode-selector-v133-preflight/firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.o` shows exactly two `lw` operations from `0xb0000030` (CPPCR1), separated by a call to `udelay(100)`, and no CPPCR1/MMIO store in the branch (`build/usb-mode-selector-v133-preflight/preflight-compiled-snippet.txt`). The branch does ordinary stack/reply-buffer stores, so the precise claim is **no CPPCR1/MMIO write**, not “no store instruction anywhere.” The compiled comparison accepts only two identical `0x480900c5` samples.

`x5-research/x5-control.py:62-73,588-598` independently re-parses the complete response, recomputes both exact comparisons, requires target `exact=1`, and exits nonzero otherwise. Its malformed/mismatch vectors pass in `x5-research/test_pll172_preflight.py`. Exact matching may cause a safe false-negative on a legitimate but different inherited tuple; it cannot broaden execution compared with the existing EN+stable ARM precondition.

Critical hardware objects are byte-identical across v130, v132 and the actual v133 candidate:

- `pll172-diag-fiio-x5.o`: `3ccf5cac...1bc0b`;
- `usb-jz4760.o`: `f7336347...6433`;
- `firmware/usb.o`: `311ccece...43e`.

Thus target/rollback, quiescence, reset-generation gates, fail-silent hook, parser-enabled ARM/GO path, and Serial-only lifecycle behavior have not drifted. ARM/GO/worker symbols are present and the record-only selftest symbol is absent. ELF entry is `0x80004000`, MIPS32/o32 soft-float; undefined-symbol and NAND-mutation reports are empty; `audiobufend=0x81fff000`; full verifier passes.

The exact package candidate is **`build/usb-mode-selector-v133-preflight/`**, with:

- `rockbox.elf`: 1,385,084 bytes, SHA-256 `2e1993e5a44f5fba161529d8be9acb38969f3e06a1c0323ae4c643c68da087a5`;
- `rockbox.x5`: 1,150,312 bytes, SHA-256 `110e16bf141e33ab47c7764b30c1592621f20c5af6568b85f14c68df82dabbcc`;
- `rockbox.zip`: 3,064,101 bytes, SHA-256 `d159c4c366a94ab3015cf58ce67ac94f4670d1eac5aa3d8d8380e0632f0e4e79`.

The ZIP's `.rockbox/rockbox.x5` is byte-identical to the standalone image. No source under `firmware/` or `apps/` is newer than this ELF.

## Drift / contradiction check

### [HIGH — packaging/launch blocker] Misleading build directory

`build/usb-mode-selector-v133/` is **not** the preflight candidate. Its ELF and X5 are byte-identical to v132 (`57824c78...f48ab` and `0c66f6b3...edf6`) and its `debug-fiio_x5.o` is the old v132 object. `build/usb-mode-selector-v133/v132-binary-equivalence.txt` explicitly says `V132_V133_ELF_X5_EXACT`. Packaging or launching from that intuitively named directory would silently omit the late preflight and violate the successor contract. Package only from `build/usb-mode-selector-v133-preflight/`, or first reproduce that exact `110e16bf...bbcc` candidate into an unambiguous final build directory and prove byte identity.

### [MEDIUM — current GO blocker] Immutable artifact and physical reset do not yet exist

`artifacts/usb-mode-selector-v133/` is absent, and `x5-research/BUILD_STATUS.md:99` still says final review/immutable packaging are mandatory. Physical ROM/power reset is also explicitly pending. Therefore the present state is **NO-GO for hardware**, even though the candidate is suitable for packaging.

### [LOW — residual contract gap, accepted]

The exact preflight is host-conditional rather than atomically latched into ARM. ARM itself still checks enabled+stable, not exact `0x480900c5`. There is a command round-trip between late preflight and ARM. Under the inherited Serial-only/no-unrelated-command contract, the audited active paths provide no background CPPCR1 writer, and any loss of enable/stable still makes ARM refuse. This is a bounded residual risk, not a reason to alter the byte-identical worker/ARM object; requiring the preflight as the immediately preceding command is the smallest consistency-preserving choice.

## Recommendation

### Immutable packaging: GO, with one identity guard

Package the exact `build/usb-mode-selector-v133-preflight/` outputs and hashes above as new immutable `artifacts/usb-mode-selector-v133/`. Do **not** package `build/usb-mode-selector-v133/`. Include the complete authoritative source snapshot (including untracked port files), v132→v133 focused diff, preflight test/parser code, compiled MMIO snippet, v130/v132/v133 critical-object equality, full verifier log, ABI/symbol/NAND reports, ZIP-image equality, hashes/sizes, and an exact one-shot README contract. Record the same status in `BUILD_STATUS.md`; do not call v133 current/accepted until that ledger and README agree.

The exact `0x480900c5`, two-sample, 100-us late preflight is the smallest safe discriminator because it adds only a read-only monitor branch and strict host parser, preserves all mutation/lifecycle objects byte-for-byte, reproduces v130's known successful inherited tuple, rejects v132's PLL-off tuple, and fails closed on all other states. Revising ARM/worker would be a broader, less evidence-preserving pivot.

### Prospective single-run decision

- **Now: NO-GO.** Artifact immutability and the required physical ROM/power-reset action are pending.
- **After exact packaging: conditional one-run GO** only if every gate below passes. Otherwise abort before ARM and recover; never retry or relaunch v133.

Required sequence:

1. Both SD slots empty; headphones/line-out disconnected; no NAND/card, audio, Files, DAC, `sdprobe`, `fast-on`, selftest, GPIO or unrelated commands.
2. Perform physical ROM/power reset and the validated DDR/hwstub chain. Do not reuse the current post-v132 `fee1:dead` startup state.
3. Read CPPCR1 through hwstub without writing it and require exact `0x480900c5`; mismatch is NO-GO.
4. Park and full-byte compare all 12,692 recovery bytes to SHA-256 `e302fe3e...b09d5`.
5. Verify immutable v133 hashes, upload and read-compare all 1,150,312 bytes, then RAM-jump to `0x80004000`.
6. Require only Dev `0525:a4aa`, healthy ping/UI/LCD/buttons, and no reset/sound/anomaly.
7. Make `pll172-preflight` the immediately preceding command to ARM. Require both printed samples `480900c5`, target `exact=1`, host `accepting=1`, and successful exit. Any mismatch/malformed response/timeout means no ARM.
8. Issue exactly one `pll172-arm`. Refusal means no GO. If and only if it returns a token, issue exactly one matching `pll172-go` and require `QUEUED`. No retry.
9. Follow v132's bounded status/strict 63-word record acceptance rules. Only coherent PASS/error zero, exact tuple, fresh+stable target and rollback, unchanged generations/restoration invariants, `accepting=1`, and exact recovery qualify the unloaded excursion.
10. Recover after every outcome. Use one controlled `hwstub` if CDC is healthy, otherwise one physical ROM recovery; compare all 12,692 bytes. The first v133 launch consumes its authorization regardless of pass, refusal, timeout or recovery path.

This can qualify only the unloaded detached-consumer PLL172 excursion. It cannot qualify 192 kHz, USB streaming, dividers/BCLK, AIC/DAC, DMA, playback, audio quality or bit-perfectness.

## Risks

- The exact expected baseline is evidenced by one v130 startup lineage; a fresh physical chain may safely produce a different value. Treat that only as a false-negative/abort, never as justification to relax the predicate or retry.
- The preflight-to-ARM window is not atomic; keep it immediate and command-clean.
- A wrong-directory packaging mistake would produce v132 under the v133 name. Hash `110e16bf...bbcc` is the mandatory identity guard.
- Live stall still may require physical ROM recovery. The parked stub protects controlled recovery but does not guarantee CDC survival.
- The runtime coordination extension requested by the oracle (`intercom`) was not loaded, so no bridge message could be sent; this did not affect the read-only repository audit.

## Need from main agent

No technical design decision is needed. The main agent must ensure exact immutable packaging from `build/usb-mode-selector-v133-preflight/`, then separately obtain/coordinate the physical ROM action before considering the conditional one-shot contract. No hardware action is authorized by this audit alone.

## Suggested execution prompt

An implementation handoff is warranted **only for immutable packaging/documentation, not hardware**:

> Package `build/usb-mode-selector-v133-preflight/` exactly as immutable `artifacts/usb-mode-selector-v133/`; reject `build/usb-mode-selector-v133/` as v132-identical. Preserve ELF/X5/ZIP hashes `2e1993e5...87a5`, `110e16bf...bbcc`, `d159c4c3...4e79`; include source snapshot, focused diff/additions, compiled CPPCR1 two-load/no-MMIO-store evidence, v130/v132/v133 critical-object equality, focused/full test logs, ABI/symbol/NAND/ZIP evidence and a README encoding the conditional one-shot contract above. Update `BUILD_STATUS.md` and required summary/current-state docs consistently. Do not launch hardware.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete severity-ranked findings cite v132 live evidence, source lines, compiled objects, build directories, hashes, tests and residual risks."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "python3 x5-research/test_pll172_preflight.py .; test_pll172_record_parser.py; test_v130_dev_compiled.py; test_pll172_diag.py; test_pll172_diag_model.py",
      "result": "passed",
      "summary": "Strict preflight/parser, compiled Serial-only policy, structural safety and fault model all passed."
    },
    {
      "command": "python3 x5-research/verify-port.py --source . --app-build build/usb-mode-selector-v133-preflight --selector-build build/usb-mode-selector-v133-preflight --boot-build build/boot-v60",
      "result": "passed",
      "summary": "Full verifier ended PORT VERIFICATION PASSED and attested embedded image hash 110e16bf...bbcc."
    },
    {
      "command": "verify-port.py with outdated build/lcd-rotated-font20-v60 as app-build",
      "result": "failed",
      "summary": "Audit invocation used an incompatible historical app build and failed on a missing current symbol; corrected invocation with v133-preflight as app/selector passed. This is not a candidate failure."
    },
    {
      "command": "sha256sum/cmp/readelf/nm/objdump/unzip checks on v132 evidence and v133-preflight outputs",
      "result": "passed",
      "summary": "Confirmed v132 exact recovery/refusal evidence, v130-v132-v133 critical-object identity, two CPPCR1 loads/no CPPCR1 store, ABI/entry/symbol safety, exact hashes/sizes and ZIP-image equality."
    },
    {
      "command": "git diff --check (focused files) and git diff --cached --quiet",
      "result": "passed",
      "summary": "No whitespace errors in focused v133 files and no staged changes."
    }
  ],
  "validationOutput": [
    "PLL172_PREFLIGHT_TESTS_OK",
    "PLL172_RECORD_PARSER_TESTS_OK",
    "V130_COMPILED_DEV_SERIAL_ONLY_OK",
    "PLL172_DIAGNOSTIC_TESTS_OK",
    "PLL172_DIAGNOSTIC_MODEL_TESTS_OK",
    "PORT VERIFICATION PASSED",
    "COMPILED_PREFLIGHT_TWO_CPPCR1_LOADS_NO_CPPCR1_STORE_OK",
    "v133-preflight X5 SHA-256 110e16bf141e33ab47c7764b30c1592621f20c5af6568b85f14c68df82dabbcc"
  ],
  "residualRisks": [
    "Current hardware GO is blocked until immutable packaging and physical ROM/power reset.",
    "build/usb-mode-selector-v133 is v132-identical and must not be packaged or launched as v133.",
    "Late preflight is host-conditional, not atomically latched into ARM; require it immediately before ARM with no unrelated commands.",
    "Fresh ROM may produce a different exact tuple; this must remain a safe abort with no relaxation/retry."
  ],
  "noStagedFiles": true,
  "diffSummary": "No project files were edited; only the mandated oracle audit report was created.",
  "reviewFindings": [
    "high: build/usb-mode-selector-v133/v132-binary-equivalence.txt - the intuitively named v133 directory is actually byte-identical to v132 and lacks preflight; package only build/usb-mode-selector-v133-preflight with X5 hash 110e16bf...bbcc.",
    "medium: artifacts/usb-mode-selector-v133/ and physical reset - immutable artifact is absent and reset is pending, so current hardware decision is NO-GO.",
    "low: firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.c:1247 - preflight is not atomically bound to ARM; immediate no-other-command sequencing bounds the residual risk.",
    "no safety blocker in the exact v133-preflight candidate: compiled MMIO, critical-object equality, parser/tests/verifier/hashes and recovery contract support packaging GO and later conditional one-run GO."
  ],
  "manualNotes": "No hardware was accessed and no immutable artifact was created. Runtime intercom/contact bridge was unavailable due configuration, so the parent should consume this file directly."
}
```
