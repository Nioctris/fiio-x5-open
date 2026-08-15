## Review

### Verdict

**Run 1 verdict: INCONCLUSIVE for v142's recorder/Files ACK fix; not accepted and not rejected as an implementation.** The RAM-only bring-up, exact payload upload/readback, Dev enumeration, prompt controlled recovery, and protected recovery preservation passed. The mandatory Dev TF1 prerequisite failed, so DAC, Files, ACK state, MSC capacity/sector 0, Files→Dev remount, and the actual fix were not tested.

### Findings

- **Correct / PASS — RAM-only launch and payload identity.** `x5-research/v142-files-ack-live/README.md:28-41` records physical ROM bring-up, hwstub 4.3/JZ4760B, the parked recovery stub, and complete upload/readback of the 1,145,716-byte image. The payload SHA-256 at `README.md:20-23` matches the immutable artifact hash at `artifacts/usb-mode-selector-v142-files-ack/README.md:83-85` and `x5-research/BUILD_STATUS.md:165-168`. `04-v142-upload-launch.log` reports full verification before the RAM-only jump to `0x80004000`, followed by Dev `0525:a4aa` in `05-dev-storage-preflight.log:5-8`.

- **Major / FAIL prerequisite — TF1 was detected but not initialized.** `x5-research/v142-files-ack-live/05-dev-storage-preflight.log:9-13` shows PF7's output latch high and active-low detect asserted, but `init=0`, `init_rc=-2`, `blocks=0`, no mounted root, failed sector 0 (`rc=-1`, signature `0000`), and `mounted=0`. This fails the live contract's requirement for a mounted TF1, 122,191,872 sectors, and valid FAT32 sector 0 (`artifacts/usb-mode-selector-v142-files-ack/README.md:102-103`). It does not establish corruption; it only establishes that this launch lacked a usable TF1 prerequisite.

- **Correct — stopping before DAC/Files was mandatory and safest.** The contract orders healthy Dev storage before DAC initialization (`artifacts/usb-mode-selector-v142-files-ack/README.md:102-107`) and requires stopping on a zero-byte TF1/I/O failure or any need for destructive work (`README.md:114-115`). Continuing would have confounded the ACK discriminator with an absent/uninitialized LUN. The immediate recovery at this point was therefore correct. No conclusion about `exclusive_requested`, `exclusive_enabled`, or `acks_remaining` is available (`x5-research/v142-files-ack-live/README.md:55-60`).

- **Correct / PASS — recovery evidence is sufficient for the protected-stub claim.** The precheck records a complete 12,692-byte readback matching the audited hwstub hash (`03-recovery-precheck.log:1-4`). After the prompt Dev `hwstub` request, the device returned as `fee1:dead` (`06-immediate-recovery-request.log`; `07-post-recovery-compare.log:13-15`). The postcheck read all 12,692 bytes and reports the audited, pre-, and post-run files with the same SHA-256 (`07-post-recovery-compare.log:9-12`). Both binaries are listed with that hash in `x5-research/v142-files-ack-live/SHA256SUMS`. This supports exact preservation of the parked recovery region; it is not a claim that all RAM or machine state was unchanged.

- **Correct / no prohibited operation observed.** Across all seven logs, the recorded device-side sequence is ROM probe, RAM/cache-only DDR stage, hwstub inspection/self-test, recovery parking/readback, full RAM payload upload/readback/jump, read-only Dev commands (`ping`, `sdpower`, `sdstate`, `storage`, `sector0`, `sync`), and controlled `hwstub` recovery. There is no `sdprobe`, mode switch, DAC/Files entry, playback, recording, test-file write, format, factory bundle, `fast-on`, DMAC command, or NAND write/erase/program/flash command. `01-rom-ddr-hwstub.log:5-6` explicitly identifies the stage as RAM/cache only; the source path containing `nand-dumps` is merely the location of the DDR-stage binary, not evidence of a NAND operation. Because TF1 never initialized or mounted, no card write is evidenced. This conclusion is bounded to the captured logs; they cannot prove electrical bus inactivity outside the logged command path.

- **Correct — evidence inventories are structurally coherent.** The live `FILES.txt` lists 12 evidence files and its `SHA256SUMS` covers the other 11 (excluding itself). The immutable artifact `FILES.txt` lists 42 files and its `SHA256SUMS` covers the other 41, matching the package gate stated at `x5-research/BUILD_STATUS.md:176-179`. The launch hash and size agree with the artifact manifest.

- **Major / documentation state is stale.** `x5-research/BUILD_STATUS.md:180-185` still says v142 is “offline-only, immutably packaged and never launched,” while the reviewed live evidence documents run 1. The summary table also still describes no live authorization/result. Per repository policy, the ledger must eventually record this safe but inconclusive launch, failed TF1 prerequisite, exact recovery, and retry blocker. This does not invalidate the captured run, but v142 must not be represented as current/accepted until the canonical ledger is reconciled.

- **Note / smallest safe retry precondition.** Do not change the immutable artifact and do not use `sdprobe` or an in-firmware retry. With new explicit authorization, the smallest discriminating precondition is: while the player is in the known-safe recovered hwstub state, physically remove TF1, leave it out long enough for a genuine card reset (the established project precedent is at least three seconds), reinsert it, then launch the same verified v142 payload once. Repeat the mandatory read-only Dev gate and stop again unless exact capacity, valid FAT32/`55aa` sector 0, and mount are all present. A fresh physical ROM→DDR→hwstub chain is only additionally necessary if the current known-safe hwstub state has been lost.

### Precise outcome matrix

- RAM-only ROM→DDR→hwstub bring-up: **PASS**.
- Recovery-stub load-address self-test: **PASS**.
- Parked recovery precheck against audited 12,692-byte stub: **PASS**.
- v142 artifact identity, full upload/readback, entry, Dev enumeration: **PASS**.
- Dev TF1 health prerequisite: **FAIL for this run**.
- DAC initialization: **NOT RUN**.
- DAC→Files exact ACK (`exclusive_enabled=1`, `acks_remaining=0`): **NOT RUN / INCONCLUSIVE**.
- Read-only MSC capacity/sector 0 and native mount: **NOT RUN**.
- Files→Dev remount: **NOT RUN**.
- Controlled return to hwstub and protected recovery comparison: **PASS**.
- v142 implementation acceptance: **INCONCLUSIVE / NOT ACCEPTED**.
- v142 implementation rejection: **NOT JUSTIFIED by run 1**.

## Tooling note

The configured `intercom` child tool was unavailable, as reported by the runtime configuration. No tool-dependent supervisor contact is claimed.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete severity findings cite x5-research/v142-files-ack-live/README.md, all seven run logs, live and artifact inventories/hashes, immutable artifact README, and x5-research/BUILD_STATUS.md line ranges."
    }
  ],
  "changedFiles": [
    "<LOCAL_PATH>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "Read README.md, all seven live logs, FILES.txt/SHA256SUMS, artifact README/manifest, and relevant BUILD_STATUS sections with read/grep/nl inspection",
      "result": "passed",
      "summary": "Evidence and contract were inspected read-only; no staged Python or hardware access was used."
    },
    {
      "command": "git diff --cached --name-only; git status --short -- relevant paths",
      "result": "passed",
      "summary": "No staged files and no relevant tracked status entries were reported before writing this required review artifact."
    },
    {
      "command": "sha256sum -c x5-research/v142-files-ack-live/SHA256SUMS && artifact checks/cmp",
      "result": "failed",
      "summary": "The check was invoked from the repository root although the live manifest uses paths relative to its own directory, so it failed to open entries and short-circuited before cmp; no evidence file was modified. Hash consistency was instead assessed from the captured full-read logs and inspected manifests."
    }
  ],
  "validationOutput": [
    "Dev preflight: init=0, init_rc=-2, blocks=0, unmounted, sector0 rc=-1.",
    "Recovery log: hwstub 4.3/JZ4760B returned as fee1:dead; audited/pre/post 12,692-byte files report SHA-256 e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5.",
    "Verdict: safe run and exact protected recovery PASS; Files-ACK behavior NOT TESTED and INCONCLUSIVE."
  ],
  "residualRisks": [
    "TF1 initialization failure remains unexplained and may recur without a genuine physical card reset/reseat.",
    "No live evidence exists yet for DAC initialization, exact Files ACK, MSC capacity/sector 0, or Files-to-Dev remount under v142.",
    "BUILD_STATUS.md is stale and still labels v142 never launched.",
    "Absence of card/NAND writes is supported by the complete captured command sequence but is not an electrical bus trace."
  ],
  "noStagedFiles": true,
  "diffSummary": "Review-only: no project source, evidence, manifest, artifact, or ledger file was edited; only this required output report was created.",
  "reviewFindings": [
    "major: x5-research/v142-files-ack-live/05-dev-storage-preflight.log:9-13 - mandatory TF1 prerequisite failed, so the Files fix remains untested.",
    "major: x5-research/BUILD_STATUS.md:180-185 - canonical ledger is stale and still says v142 was never launched.",
    "no blocker to classifying run 1 as safe but inconclusive; stopping and exact recovery were correct."
  ],
  "manualNotes": "The runtime reported that the configured intercom child tool was unavailable; no supervisor contact was claimed."
}
```
