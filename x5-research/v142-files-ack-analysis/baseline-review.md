# v142-files-ack baseline/provenance gate

## Inherited decisions

- v125 is the required playback/USB behavior baseline: 16-bit UAC2, PID `0525:a4b6`, HS MPS 52, sequential eight-completion grouping, and the v123 prebuffer policy.
- The only allowed v142 behavior delta is recorder participation in the Files/exclusive-storage ACK lifecycle.
- v127-v140 direct-S24, PLL/MCLK/BCLK, OSS24 and local-DMA diagnostic behavior must not enter this image.
- This review is read-only: no hardware, no factory bundle, no NAND action, and no modification of immutable artifacts.
- Versioned artifacts are immutable. A new offline artifact may be created only after the mandatory build ledger/provenance documentation is complete.

## Diagnosis

### Effective source and object provenance

**PASS — high confidence that the linked v142 application is v125 behavior plus one recorder Files-ACK delta.**

Concrete evidence:

1. `build/usb-mode-selector-v142-files-ack/v125-object-equivalence.txt` records 615 objects in both builds, all 615 common, and exactly one differing object:
   - differing: `apps/fiiox5_usb_ui.o`
   - v125 reconstruction SHA-256: `a3c40e9abd9d516c980b51e1294c4c617a72db0c142cd310b6cba7bb0b6bcefe`
   - v142 SHA-256: `1cae26d05713e0b97998e43984d4f5d2a6e2265c1df31c1c2c813d3ad8b82cf5`
   Thus the other 614 linked objects, including USB audio, PCM/AIC, clock and DMAC implementation objects, are byte-identical to the v125 reconstruction.

2. Current production sources match the authoritative v125 snapshots byte-for-byte:
   - `firmware/export/config/fiiox5.h`: `b47e2954...f40dfd7`
   - `firmware/usbstack/usb_audio.c`: `c2c96172...7576f4`
   - `firmware/usbstack/usb_audio_microframe.h`: `ff0612bd...c3a07`
   These match the corresponding files under `artifacts/usb-mode-selector-v125/source-current/`.

3. The v125 README states that files absent from its own snapshot remain inherited from immutable earlier snapshots. `apps/fiiox5_usb_ui.c` is inherited from `artifacts/usb-mode-selector-v119/source-current/apps/fiiox5_usb_ui.c`. The effective diff from that immutable source contains only:
   - extraction of `usb_recorder_stop_and_finalize()`;
   - handling `SYS_USB_CONNECTED` in `usb_recorder_thread()`;
   - if recording is active, stop, drain and finalize before ACK;
   - `usb_acknowledge(SYS_USB_CONNECTED_ACK, event.data)` using the exact request token;
   - `usb_wait_for_disconnect(&usb_recorder_queue)` before accepting recorder commands again;
   - refactoring the existing ordinary stop path through the same helper without changing its intended stop/drain/finalize semantics.

4. Current `firmware/export/config/fiiox5.h` retains v125 settings: `FIIO_X5_USB_AUDIO_UAC2`, HS microframes, prebuffer policy, live diagnostics, recording, DAC PID `0xa4b6`, HS MPS 52 and FS MPS 388. It does not enable a direct-S24/192-kHz profile.

5. A dormant untracked file, `firmware/usbstack/usb_audio_s24.h`, still exists in the working source tree. This is provenance noise/risk, not effective v142 behavior: object equivalence limits the linked change to `fiiox5_usb_ui.o`, and final-ELF symbol scanning found no `usb_audio_s24`, direct-audio/DMA, PLL172/516, MCLK/BCLK worker/probe, OSS24, `B241`, or `O241` symbols.

### ACK lifecycle assessment

**PASS offline.** In `apps/fiiox5_usb_ui.c:282-304`, the recorder queue now satisfies the exclusive-storage broadcast contract:

- active recording is synchronously stopped, drained and finalized first, releasing the file descriptor;
- success/error status is published;
- the exact `event.data` token is ACKed;
- the recorder thread blocks in `usb_wait_for_disconnect()` before consuming more recorder commands.

The object disassembly `build/usb-mode-selector-v142-files-ack/fiiox5_usb_ui.dis` independently contains adjacent relocations for `usb_acknowledge` and `usb_wait_for_disconnect` in `usb_recorder_thread` (around disassembly lines 624-634), after the conditional finalize path. This confirms the lifecycle code is compiled into the differing object.

### Build, verifier and ELF evidence

**PASS offline.** Files inspected:

- `build/usb-mode-selector-v142-files-ack/build.log`
- `build/usb-mode-selector-v142-files-ack/build-final.log`
- `build/usb-mode-selector-v142-files-ack/zip-final.log`
- `build/usb-mode-selector-v142-files-ack/verify-port.log`
- `build/usb-mode-selector-v142-files-ack/rockbox.elf`
- `build/usb-mode-selector-v142-files-ack/fiiox5_usb_ui.dis`

Results:

- full build completed; only six inherited unused-function warnings were found;
- final make and ZIP runs completed;
- verifier ended `PORT VERIFICATION PASSED` and explicitly reported `recorder closes before exact Files ACK and blocks until disconnect`;
- ELF is ELF32 little-endian MIPS, entry `0x80004000`, with zero undefined symbols;
- verifier reports soft-float ABI, no NAND write/erase entry point, protected recovery layout, ZIP/image identity and expected resources;
- final symbols include `usb_recorder_thread` and `usb_audio_transfer_complete` but no later direct24/PLL diagnostic signature;
- hashes/sizes:
  - `rockbox.elf`: `933805e51f663bdf94c92bae26508419bbe41182fcfd0184680d72d9d57889a3`, 1,380,292 bytes;
  - `rockbox.x5`: `8a09b8f6e2628f2c20f366acd315ba54e92e7dfc63fbe004a0ff3d70a61c84a6`, 1,145,428 bytes;
  - `rockbox.zip`: `722a55d52565967bdb3ab2e68a65f0fd8a465c9d50590cf3ce43a65ec68de383`, 3,061,216 bytes.

Bootloader build directories also exist at `build/fiiox5-bootloader-v142-files-ack/` and `build/fiiox5-bootloader-v142-files-ack-b/`; the full verifier log reports the checked bootloader ELF has zero undefined or NAND-destructive symbols. No factory bundle was inspected or authorized.

## Drift / contradiction check

### Blockers

1. **BLOCKER — canonical numbering/ledger provenance is absent.** `x5-research/BUILD_STATUS.md` stops at v140 and contains no v141 or v142 entry. Repo-wide targeted search found no documentation that v141 is blocked/reserved and no v142 provenance outside generated build paths. Therefore the requested statement “v141 blocked / v142 Files” is not currently auditable from the canonical ledger.

2. **BLOCKER — packaging now would violate mandatory repository bookkeeping.** `AGENTS.md` requires every built candidate, including failed/blocked numbers, to be recorded in `x5-research/BUILD_STATUS.md` in the same turn and requires the current-state summaries/artifact README to agree. There is presently no `artifacts/usb-mode-selector-v142-files-ack/` README/manifest/source snapshot/test contract and no v142 analysis README. The build can be used as input to packaging, but an immutable offline artifact must not be created until these records are prepared and reviewed.

### Non-blocking observations

- `x5-research/test_usb_audio_microframe_state.py` and `x5-research/verify-port.py` differ from their historical v125 snapshots. They are host validation inputs, not linked target objects. The effective target equivalence result remains 614/615 identical plus the one UI object. The current verifier is appropriately updated with the exact recorder-ACK assertion.
- `<TEMP_PATH>` retains the reconstruction build outputs and object tree, but not a copied source tree. This prevents a post-hoc source diff against that temporary directory. The object-equivalence record plus immutable source hashes still supports the linked-build conclusion, but packaging should preserve the reconstruction method/commands so it is reproducible after `/tmp` disappears.
- The working tree has extensive pre-existing source and line-ending noise. This does not invalidate object-level equivalence, but packaging must copy only declared files and produce a fresh manifest; it must not infer candidate scope from broad `git status`.
- `git diff --cached --name-only` was empty (`staged_count=0`).

## Recommendation

### Package verdict: **NO-PACKAGE NOW (administrative/provenance blockers only)**

The candidate passes the technical baseline gate: the final application is v125-equivalent except for the compiled recorder Files-ACK lifecycle change, and no v127-v140 direct24/PLL/DMAC drift is linked. However, creating an immutable offline package now would cement an undocumented version and violate the canonical ledger rule.

Best next move:

1. Document why v141 is blocked/reserved/abandoned, with status and no artifact if that is the actual decision.
2. Add v142 to `x5-research/BUILD_STATUS.md` as an offline-only Files-ACK candidate, including exact change, build paths, hashes, verification result, no live result, and remaining live blocker.
3. Update `AGENTS.md` current-state section and `SUMAR.md` only to the extent required to describe the new offline candidate without changing live-validated claims.
4. Prepare a new immutable `artifacts/usb-mode-selector-v142-files-ack/` with README, SHA256 manifest, declared source snapshots/diff, build/verifier/object-equivalence/disassembly evidence and a RAM-only live test contract. Do not include or create a factory bundle.
5. Perform a final package-content/manifest review, then copy once. Hardware authorization remains a separate decision.

No executor handoff is warranted for code: no source correction is indicated by this gate. A narrowly scoped documentation/package-preparation handoff is warranted only after the main agent confirms the factual reason v141 is blocked.

## Risks

- Object equivalence proves compiled behavior only for the recorded builds; the reconstruction command sequence is not preserved in the reviewed text and `/tmp` is ephemeral.
- No dedicated standalone concurrency/model test for the recorder queue’s Files transition was found; validation is structural/verifier/disassembly based. Hardware behavior, storage remount after leaving Files, and recording finalization under real I/O remain unqualified.
- The current source tree contains dormant later experimental files. They are not linked here, but future incremental builds must repeat object equivalence and final-ELF forbidden-symbol checks.
- v125 itself retains its known residual limitation: no explicit final 96-kHz subjective verdict was collected. v142 must not broaden v125 claims.
- No hardware was accessed and no factory bundle was created or reviewed.

## Need from main agent

- Confirm and document the actual factual disposition of v141 before packaging v142. This cannot be inferred safely from the repository because no v141 record exists.
- Runtime coordination note: the requested child `intercom`/supervisor bridge was unavailable due tool configuration, so no live clarification could be requested.

## Suggested execution prompt

If the v141 disposition is confirmed:

> Update only the mandatory provenance documentation for v141 and offline-only v142-files-ack, then prepare (do not launch) a new immutable `artifacts/usb-mode-selector-v142-files-ack/`. Use the existing v142 build outputs and hashes; include source snapshots/diff, `v125-object-equivalence.txt`, build/verifier logs, ELF/nm/disassembly evidence, README, SHA256 manifest and a RAM-only live contract. Preserve v125 behavior claims, describe only the recorder exact-ACK/disconnect lifecycle delta, include no factory bundle, touch no hardware, and run a final manifest/package review before the immutable copy.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete severity-tagged findings cite apps/fiiox5_usb_ui.c:282-304, build/usb-mode-selector-v142-files-ack/v125-object-equivalence.txt, verify-port.log, fiiox5_usb_ui.dis, immutable v119/v122/v125 snapshots, ELF hashes, and x5-research/BUILD_STATUS.md."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [
    "No tests were authored by this read-only reviewer; existing x5-research/verify-port.py includes and passed the exact recorder Files-ACK/disconnect assertion."
  ],
  "commandsRun": [
    {
      "command": "Compare immutable v119/v122/v125 source snapshots with current source using sha256sum/cmp/diff",
      "result": "passed",
      "summary": "v125 config, usb_audio.c and microframe header match exactly; UI diff from inherited v119 is confined to stop/finalize reuse and Files ACK/disconnect lifecycle."
    },
    {
      "command": "Inspect build/usb-mode-selector-v142-files-ack/v125-object-equivalence.txt",
      "result": "passed",
      "summary": "615/615 common objects; only apps/fiiox5_usb_ui.o differs."
    },
    {
      "command": "Inspect build, final-build, ZIP and verify-port logs",
      "result": "passed",
      "summary": "Build/ZIP complete with six inherited unused-function warnings; PORT VERIFICATION PASSED."
    },
    {
      "command": "mipsel-elf-readelf/nm and fiiox5_usb_ui.dis inspection",
      "result": "passed",
      "summary": "ELF32 little-endian MIPS, entry 0x80004000, zero undefined symbols, no later direct24/PLL diagnostic signatures; ACK then disconnect calls compiled."
    },
    {
      "command": "Search canonical ledger and versioned directories for v141/v142 provenance",
      "result": "failed",
      "summary": "Only v142 generated build directories exist; no canonical v141 blocked entry or v142 ledger/package record exists."
    },
    {
      "command": "git diff --cached --name-only",
      "result": "passed",
      "summary": "No staged files; staged_count=0."
    }
  ],
  "validationOutput": [
    "PORT VERIFICATION PASSED",
    "v125 reconstruction objects=615 v142 objects=615 common=615 different=1: apps/fiiox5_usb_ui.o",
    "rockbox.x5 SHA-256 8a09b8f6e2628f2c20f366acd315ba54e92e7dfc63fbe004a0ff3d70a61c84a6",
    "Final ELF undefined symbols: 0",
    "No staged files"
  ],
  "residualRisks": [
    "v141 blocked status is undocumented and requires a main-agent factual decision.",
    "The /tmp reconstruction source copy is absent/ephemeral; preserve reconstruction commands in package provenance.",
    "ACK behavior is offline-only and lacks live storage/remount/finalization qualification.",
    "Dormant later experimental source files remain in the dirty tree but are not linked into v142."
  ],
  "noStagedFiles": true,
  "diffSummary": "Relative to the v125 effective baseline, all 614 non-UI linked objects are byte-identical; the sole UI object adds recorder stop/drain/finalize before exact Files ACK and waits for disconnect.",
  "reviewFindings": [
    "blocker: x5-research/BUILD_STATUS.md - no v141 blocked/reserved record and no v142 candidate record",
    "blocker: artifacts/usb-mode-selector-v142-files-ack/ - offline package README/manifest/provenance does not yet exist",
    "no technical baseline blocker: final linked target is v125-equivalent except apps/fiiox5_usb_ui.o Files-ACK lifecycle change",
    "no direct24/PLL/DMAC drift found in object equivalence or final ELF"
  ],
  "manualNotes": "Verdict is NO-PACKAGE NOW only because mandatory numbering/ledger/package provenance is incomplete; no hardware was accessed and no factory bundle was created."
}
```
