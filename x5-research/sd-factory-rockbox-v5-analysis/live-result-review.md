## Review

**Verdict: PASS** for the requested narrow acceptance: one autonomous cold stock-X-Boot launch of exact factory v5 / v142, TF1 Files and Dev mount, byte-exact protected recovery, and normal stock return. This does not qualify repeated cold runs, TF2, playback/DAC, recording, writes, or soak.

- **Correct:** All three immutable evidence sets verify completely against their manifests and file lists: package **29 files / 28 non-self hashes**, deployment **37/36**, and live **18/17**. Independent extraction from `artifacts/sd-factory-rockbox-v5/factory-bundle.dec.bin` also compares byte-for-byte with the 1,145,716-byte `artifacts/usb-mode-selector-v142-files-ack/rockbox.x5`, while its recovery region compares with the audited 12,692-byte hwstub. The encoded `factory.x5` compares exactly with deployment's physical-reset readback. See `artifacts/sd-factory-rockbox-v5/README.md:16-25,35-45,76-94` and `x5-research/sd-factory-rockbox-v5-live/00-preflight.log:6-43`.
- **Correct:** Authorization and the physical TF2-absent gate are recorded before the run in `x5-research/sd-factory-rockbox-v5-live/00-preflight.log:3-4` and summarized in `x5-research/sd-factory-rockbox-v5-live/README.md:12-22,38`. These are contemporaneous operator-authored records; the evidence directory does not preserve a raw chat export, so they should not be described as independently authenticated transcripts.
- **Correct:** Cold provenance is coherent. The parked hwstub was detached first (`01-detach-before-cold-launch.log`), then the first observed identity was Files `0525:a4af` (`02-first-cold-identity.log`). No host payload upload appears anywhere in the complete live manifest. This supports the documented no-upload X-Boot conclusion in `README.md:40-45`.
- **Correct:** `03-first-cold-files-x5m2.log:30-53` records `exclusive_requested=1`, `exclusive_enabled=1`, `acks_remaining=0`, present/exclusive LUN0, 512-byte blocks and exactly 122,191,872 blocks. `<BLOCK_DEVICE>` is 62,562,238,464 bytes and LUN1 `<BLOCK_DEVICE>` is zero-size/no medium (`03-first-cold-files-x5m2.log:13-14`; `04b-first-cold-files-sector0.log:1-5`). This is the expected TF2-absent state.
- **Correct:** The Files-side sector read was raw and unmounted. `04b-first-cold-files-sector0.log:6-10` records no mount, exact 512-byte sector0, FAT32, `bps=512`, `55aa`, and byte equality with deployment's pre-cold sector. The initial strict helper's LUN1 error in `04-first-cold-files-sector0.log` is correctly treated as an expected empty-LUN condition, not a TF1 failure.
- **Correct:** Files→Dev required neither a card reinsert nor host Rockbox upload (`README.md:82-88`). `06-first-cold-dev-storage.log` records Dev `0525:a4aa`, `PONG`, normalized present `det=1`, `init=1/init_rc=0`, exact `blocks=122191872`, `d0=1 d1=0`, mounted `<microSD0>`, and FAT32/`55aa` sector0.
- **Correct:** Recovery is complete rather than sampled. `08-first-cold-recovery-compare.log:1-12` identifies hwstub 4.3/JZ4760B, reads all 12,692 bytes, and gives the same audited SHA-256 for audited/pre/post files. Independent `cmp` confirmed pre=post=audited.
- **Correct:** The direct user stock-return record is explicit and properly scoped as human observation: `x5-research/sd-factory-rockbox-v5-live/10-stock-boot-user-report.txt:1-10` preserves `stock pornit` after TF1 removal and a normal no-button boot. It does not claim a host-side stock diagnostic.
- **Correct:** The cold evidence contains no DAC/playback/recording, `sdprobe`, mounted filesystem, card-write, NAND, flash, erase, format, or updater command. Deployment had already established the sole trigger and absence of `x5.fw`, `sys.bin`, `factory.x1`, and `x3ii.bin`; the immutable loader contract contains no NAND/filesystem/card-command/update path (`artifacts/sd-factory-rockbox-v5/README.md:47-65,103-111`). This proves absence of deliberate/scripted write or updater actions in the recorded run. It is not a whole-card post-run hash or a SCSI WRITE-opcode trace, so it should not be widened into a claim that every card sector was cryptographically proven unchanged.
- **Correct:** Canonical scope is consistent in `AGENTS.md:76-91`, `SUMAR.md:197-219`, `X5_PROJECT.md:189-205`, and `x5-research/SD_TEMP_BOOT.md:55-68`: exactly one accepted cold run; repeated robustness, TF2, playback, recording, and writes remain excluded.
- **Note (wording correction):** `x5-research/BUILD_STATUS.md:3` still says `Last updated: 2026-07-24` although it contains the 2026-07-25 result, and line 36 still calls `fee1:dead` the “Last USB identity.” The accepted final physical state is normal stock firmware with TF1 removed, as the other canonical documents and live README state. This stale metadata does not block the result but should be corrected in a later writable documentation turn. Lines 31-32 already state the narrow factory result correctly.
- **Note:** The immutable package and deployment READMEs intentionally retain their pre-launch historical status. They should not be edited or treated as contradictory to the later live-evidence README.
- **Blocker:** None for the narrow acceptance.

No repository source or hardware was modified, no staged script was run, and no tests were added. The only created file is this mandated review output. `git diff --cached --quiet` passed before writing it.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "PASS with concrete path/line evidence for manifests, authorization, cold identities, X5M2/LUN state, raw sector0, autonomous Dev mount, full recovery, stock return, exclusions, and one non-blocking canonical wording issue."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "sha256sum -c SHA256SUMS plus FILES.txt/find comparison for package, deployment, and live evidence",
      "result": "passed",
      "summary": "Verified 28/29, 36/37, and 17/18 hash/file contracts respectively."
    },
    {
      "command": "cmp/dd exact package, deployment, v142, recovery, and sector0 comparisons",
      "result": "passed",
      "summary": "Encoded deployment readback, decoded v142 payload, embedded recovery, live pre/post/audited recovery, and pre/live sector0 all compare exactly."
    },
    {
      "command": "grep prohibited-action terms across complete live logs",
      "result": "passed",
      "summary": "Only the preflight prohibition statement matched; no recorded updater, write, NAND, flash, erase, format, sdprobe, or RW-mount action was found."
    },
    {
      "command": "git diff --cached --quiet",
      "result": "passed",
      "summary": "No staged files."
    }
  ],
  "validationOutput": [
    "Package: hashes_ok=28, files_ok=29",
    "Deployment: hashes_ok=36, files_ok=37",
    "Live: hashes_ok=17, files_ok=18",
    "bundle_v142/recovery, deploy readback, recovery pre/post/audited, and sector0 comparisons: OK",
    "Narrow first-cold acceptance: PASS"
  ],
  "residualRisks": [
    "Repeated cold-run robustness is unqualified.",
    "TF2 and dual-card behavior are unqualified.",
    "Playback, DAC, recording/finalization, writes, and soak are unqualified.",
    "Authorization, TF2 absence, and stock boot are preserved as operator-authored/human-observed records rather than raw authenticated chat or host telemetry.",
    "No whole-card post-run hash or SCSI WRITE-opcode audit exists; the evidence supports no deliberate/scripted writes, not cryptographic immutability of every sector."
  ],
  "noStagedFiles": true,
  "diffSummary": "Review-only run; no repository implementation/test changes. Added only the mandated review artifact.",
  "reviewFindings": [
    "no blockers: narrow one-run v5/v142 autonomous launch/mount/recovery/stock-return acceptance is supported",
    "note: x5-research/BUILD_STATUS.md:3 and :36 retain stale date/last-identity metadata"
  ],
  "manualNotes": "The requested intercom child tool was unavailable due to runner allowlist/configuration; no tool-dependent supervisor contact was claimed."
}
```
