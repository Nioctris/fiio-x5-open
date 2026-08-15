## Review

### Verdict

**Overall v142 Files-ACK verdict after run 2: INCONCLUSIVE — neither accepted nor rejected.** Run 2 is accepted only as a safe RAM-only launch, failed mandatory TF1 preflight, and exact controlled recovery. The TF1 gate failed, and the recorder/Files ACK behavior was not tested.

### Findings

- **Correct — authorization is documented and the retry stayed within it.** `x5-research/v142-files-ack-live/README.md:13-18,69-76` records that the user confirmed a physical TF1 removal of at least three seconds followed by reinsertion, then explicitly authorized one unchanged retry. The run used the same immutable 1,145,716-byte payload and remained within the artifact contract. The physical action and user authorization are necessarily manual evidence rather than machine-log facts, but the run record is explicit and internally consistent.

- **Correct / harmless — the initial 09 attachment failure did not touch the player.** `09-retry-hwstub-recovery-precheck.log:1-41` shows Windows still listing `fee1:dead` as Shared while WSL `lsusb` did not see it; the hwstub tool exited with `Rockbox hwstub not found`. No device command, memory read, upload, jump, or storage operation occurred. `09b-retry-recovery-precheck.log:1-14` then explicitly attaches the device, sees `fee1:dead`, identifies hwstub 4.3/JZ4760B, and reads all 12,692 parked recovery bytes before launch. `README.md:71-75` properly records that the attachment had dropped and was reattached. This is harmless host attachment bookkeeping, not a failed device operation; no documentation blocker follows.

- **Correct / PASS — prelaunch recovery and payload handling.** `09b-retry-recovery-precheck.log:8-14` proves the protected recovery image at `0x82000000` matched the audited hash before launch. `10-v142-retry-upload-launch.log:1-18` records full upload and readback verification of all 1,145,716 bytes at `0x80004000` before the RAM-only jump; lines 19-24 then show Dev `0525:a4aa`.

- **Major prerequisite failure — exact SD facts are narrower than “healthy card.”** `11-retry-dev-storage-preflight.log:9-13` establishes all of the following at the sampled time:
  - PF7's output latch was high (`pf_dat=000002a1`).
  - `det=1` means the active-low TF1 detect input was **inactive**, i.e. hardware reported no card present at that instant.
  - `init=1`, `init_rc=0`, and `blocks=122191872` mean the production path had successfully initialized/identified a card earlier in this boot and retained the expected capacity.
  - `SECTOR0 rc=10`, with zeroed decode fields and `sig=0000`, means the current read-only sector-zero request failed and returned no valid FAT/MBR evidence.
  - `STORAGE d0=1` does not override the failed read; `root=`/`mounted=` and `SYNC mounted=0 root=-` establish that TF1 was not mounted.

  This combination is consistent with loss of detect/contact after initialization or an incompletely latched card, but it does **not** prove that diagnosis. It also does not prove a stable readable card, a valid FAT32 volume, corruption, or that the physical reset itself caused initialization success. The exact capacity is useful identification evidence, not a health or mount result.

- **Correct — stopping before DAC/Files was mandatory.** The artifact contract requires mounted TF1, exact capacity, and valid FAT32 sector zero before DAC (`artifacts/usb-mode-selector-v142-files-ack/README.md:102-107`) and requires stopping on I/O error (`README.md:112-115`). Because run 2 had inactive detect, `rc=10`, and no mount, entering DAC/Files would have confounded the Files-ACK test with an unusable LUN. Immediate controlled recovery in `12-retry-immediate-recovery.log:1-7` was the correct action. DAC initialization, DAC→Files, `exclusive_enabled`, `acks_remaining`, MSC export, and Files→Dev remount remain **NOT RUN / INCONCLUSIVE**.

- **Correct / PASS — protected recovery is exact.** `13-retry-post-recovery-compare.log:5-15` identifies hwstub 4.3/JZ4760B, reads all 12,692 bytes from `0x82000000`, reports the same SHA-256 for audited/pre/post files, and leaves `fee1:dead` visible. Independent local validation passed `sha256sum -c` for every live manifest entry and byte-compared `recovery-pre-run2.bin`, `recovery-post-run2.bin`, and the audited `hwstub.bin`; all are 12,692 bytes and byte-identical with SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`. This proves exact preservation of the protected recovery region, not all RAM or peripheral state.

- **Correct / no prohibited write evidenced.** The captured run-2 sequence contains only host reattachment, protected RAM readback, RAM payload upload/readback/jump, read-only Dev telemetry/storage/sector-zero queries, and controlled recovery. There is no `sdprobe`, DAC/Files mode switch, recording, playback, test-file creation, format, factory bundle, DMAC command, NAND write/erase/program/flash, or card write. Thus no prohibited write is evidenced. As with any command-log review, this is bounded to the captured sequence and is not an electrical bus trace.

- **Blocker — canonical documentation is stale for run 2.** The live README and 22-entry evidence set are coherent and its 21 non-self hashes verify, but canonical summaries still stop at run 1: `x5-research/BUILD_STATUS.md:30-34,95,181-195`, `AGENTS.md:252-269`, and `SUMAR.md:461-486`. They must record run 2's authorized physical reset/reseat, failed gate (`det=1`, successful initialization/exact capacity, sector0 `rc=10`, unmounted), skipped DAC/Files, exact recovery, current safe identity, and revised evidence inventory. This documentation blocker does not invalidate run 2, but it must be resolved before the repository state is called current.

- **Minimum safe condition before any run 3.** Do not merely relaunch. Require: (1) new explicit user authorization; (2) while in a known-safe hwstub state, another genuine physical TF1 removal for at least three seconds and reinsertion with explicit confirmation that it is fully inserted/latched; (3) exact 12,692-byte recovery precheck; and (4) the same immutable payload with full upload/readback. In Dev, stop again unless the read-only gate simultaneously shows active-low detect asserted (`det=0`), `init=1/init_rc=0`, exactly `122191872` blocks, successful sector-zero read with valid FAT32/`55aa`, and a mounted TF1. No `sdprobe`, write, or DAC/Files transition is safe before that complete gate passes. If the known-safe hwstub state is lost, first repeat the validated physical ROM→DDR→hwstub chain.

### Outcome matrix

- Run-2 authorization/reseat record: **ACCEPTED as documented manual evidence**.
- Initial 09 failed attachment: **HARMLESS / properly documented**.
- Immutable RAM upload/readback and Dev enumeration: **PASS**.
- Dev TF1 prerequisite: **FAIL for run 2**.
- Recorder/Files ACK fix: **NOT TESTED / INCONCLUSIVE**.
- DAC/Files/MSC/remount checks: **NOT RUN**.
- Controlled protected recovery: **PASS / exact**.
- Prohibited card or NAND write: **NONE EVIDENCED**.
- v142 implementation: **INCONCLUSIVE; neither accepted nor rejected**.

## Tooling note

The configured child `intercom` tool was unavailable due to runtime configuration. No supervisor contact or intercom-dependent work is claimed.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete severity findings cite the run-2 README, logs 09/09b/10/11/12/13, recovery binaries and hashes, run-1 review, immutable artifact contract, and stale canonical documentation locations."
    }
  ],
  "changedFiles": [
    "<LOCAL_PATH>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "Read README.md, logs 09/09b/10/11/12/13, live-result-review.md, SHA256SUMS/FILES.txt, and artifact README",
      "result": "passed",
      "summary": "Run authorization, sequence, SD gate, exclusions, and recovery evidence were inspected read-only."
    },
    {
      "command": "cd x5-research/v142-files-ack-live && sha256sum -c SHA256SUMS && cmp recovery-pre-run2.bin recovery-post-run2.bin && cmp recovery-pre-run2.bin ../../utils/hwstub/stub/jz4760b/build/hwstub.bin && wc -c ...",
      "result": "passed",
      "summary": "All 21 manifest hashes passed; both run-2 recovery files and audited hwstub were byte-identical and 12,692 bytes."
    },
    {
      "command": "git diff --cached --name-only; git status --short -- relevant paths; grep v142/run2 in BUILD_STATUS.md, SUMAR.md, and AGENTS.md",
      "result": "passed",
      "summary": "No staged files; canonical summaries were confirmed stale at run 1. No hardware was accessed."
    }
  ],
  "validationOutput": [
    "Run 2: det=1, init=1, init_rc=0, blocks=122191872, sector0 rc=10/sig=0000, mounted=0.",
    "Initial 09 attempt found no WSL hwstub and exited before any device operation; 09b reattached and completed exact precheck.",
    "Audited/pre/post recovery images are byte-identical, 12,692 bytes, SHA-256 e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5.",
    "Verdict: safe run/recovery accepted; Files-ACK implementation remains untested and inconclusive."
  ],
  "residualRisks": [
    "The reason detect became inactive after successful initialization is not established.",
    "No v142 live evidence yet covers DAC initialization, exact Files ACK state, MSC readability, or Files-to-Dev remount.",
    "Physical removal/reinsertion and explicit authorization are manual evidence recorded in README, not independently machine-verifiable.",
    "BUILD_STATUS.md, AGENTS.md, and SUMAR.md remain stale for run 2.",
    "No-write conclusion is based on the captured command sequence, not an electrical bus trace."
  ],
  "noStagedFiles": true,
  "diffSummary": "Review-only: no project source, immutable artifact, live evidence, manifest, or canonical documentation was edited; only the required output report was created.",
  "reviewFindings": [
    "blocker: x5-research/BUILD_STATUS.md:30-34,95,181-195; AGENTS.md:252-269; SUMAR.md:461-486 - canonical documentation still reports only run 1.",
    "major: x5-research/v142-files-ack-live/11-retry-dev-storage-preflight.log:9-13 - run-2 TF1 gate failed with inactive detect, sector-zero read error, and no mount despite earlier successful initialization and exact capacity.",
    "no safety blocker in the captured run-2 execution: stopping before DAC/Files and exact recovery were correct."
  ],
  "manualNotes": "The configured intercom child tool was unavailable; no tool-dependent supervisor contact is claimed."
}
```
