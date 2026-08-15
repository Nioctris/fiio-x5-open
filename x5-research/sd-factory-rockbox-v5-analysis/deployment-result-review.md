## Review

**Verdict: PASS** — accept only the transactional TF1 deployment and post-reset byte-exact readback. Keep v5 cold X-Boot execution, autonomous TF1 mount/recovery, and subsequent stock boot unqualified and separately unauthorized.

- **Correct:** Both immutable sets are internally complete and hash-clean. `artifacts/sd-factory-rockbox-v5/FILES.txt` lists 29 regular files and `SHA256SUMS` covers 28 non-self entries; `x5-research/sd-factory-rockbox-v5-deploy/FILES.txt` lists 37 regular files and its `SHA256SUMS` covers 36 non-self entries. Independent `sha256sum -c` checks passed for every listed entry.
- **Correct:** The deployed input is pinned exactly. `artifacts/sd-factory-rockbox-v5/factory.x5` is 1,171,860 bytes with SHA-256 `ff443bdaa621d0bfc00dd7ccecc244eb11ef49ab7250a3c9540ac1cc509f41fc`, matching the package README’s **Hashes** section and `BUILD_STATUS.md:1063-1065`.
- **Correct:** The prior TF1 payload was preserved exactly. `x5-research/sd-factory-rockbox-v5-deploy/factory-preexisting.bin` is 1,171,860 bytes, hashes to `b5996e373c3d7df1615a141eb1263520a0fdb2bbf13b68972ddefd1f6c308178`, and compares byte-for-byte with `artifacts/sd-factory-rockbox-v4/factory.x5`. The read-only inventory records only root `factory.x5` and no prohibited competing triggers (`06-tf1-readonly-inventory.log`, **TRIGGER CHECK** / **PREEXISTING FACTORY**).
- **Correct:** The write sequence was transactional and limited to TF1. `07-transactional-copy.log` records the exact v4/v5 preconditions, copy to `.v5-upload.tmp`, exact temporary hash, same-filesystem `os.replace`, exact final hash, sole-trigger postcondition, and safe unmount. This supports deployment/readback only—not execution.
- **Correct:** The chronology preserves the failed hotplug state rather than presenting it as an integrity result. `09-post-reinsert-files-attach.log` shows both exported LUNs at zero capacity after reinsertion while Files owned storage; `11-post-reinsert-dev-remount.log` and `12-post-reinsert-dev-remount-retry.log` show inherited unmounted state with `cmd_rc=19`/`SECTOR0 rc=19`. Recovery then returned to `fee1:dead` (`13-recovery-after-hotplug-state.log`, `14-hwstub-reenumeration.log`) and the intermediate 12,692-byte capture remained exact (`15-mid-recovery-compare.log`). The deployment README’s **Physical post-copy verification** section correctly excludes this state from integrity conclusions and distinguishes the later isolated card reset in hwstub followed by a fresh full v142 transport launch.
- **Correct:** Final post-reset bytes independently match. `factory-post-reinsert.bin` is 1,171,860 bytes, hashes to the exact v5 digest above, and compares byte-for-byte with immutable `artifacts/sd-factory-rockbox-v5/factory.x5`. `sector0-pre.bin` and `sector0-post.bin` are byte-identical 512-byte sectors with SHA-256 `2ba42e36bd9e62e0f004a3f470c0a8e2967353f16f67f45e69685c25f1403ca7`; direct inspection confirms the `FAT32` marker and `55 aa` boot signature. This agrees with `BUILD_STATUS.md:1086-1094`.
- **Correct:** Recovery integrity is complete. `recovery-pre.bin`, `recovery-mid.bin`, `recovery-second.bin`, and `recovery-final.bin` are each 12,692 bytes, all hash to `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`, and all compare byte-for-byte. `BUILD_STATUS.md:1095-1096` records the same final result and safe `fee1:dead` state.
- **Correct:** Canonical scope is consistent. `AGENTS.md` current-state text, `SUMAR.md`’s v5 section, `X5_PROJECT.md`’s current-storage section, and `BUILD_STATUS.md:1079-1103` all accept only package/deployment/readback and explicitly state that cold X-Boot, autonomous mount/recovery, and stock return were not run or accepted. `BUILD_STATUS.md:1098-1103` additionally states no factory execution, playback, recording, `sdprobe`, music copy, or NAND operation occurred.
- **Correct:** There is no evidence of NAND access or factory execution in the deployment evidence. The only launched payload shown is exact v142 uploaded/read back at `0x80004000` and jumped RAM-only (`02-v142-upload-launch.log`). The package README’s **Loader safety contract** excludes NAND/filesystem/card-command mutation paths, while its **First cold-launch contract** requires separate authorization.
- **Note:** `artifacts/sd-factory-rockbox-v5/README.md` still says “not yet deployed.” Because the package is explicitly immutable, this is best read as its package-time status snapshot; the later deployment state is correctly recorded in the separate evidence README and all canonical ledgers. Do not edit the immutable package merely to update that sentence. If desired, future canonical prose can call this out explicitly, but no correction is required for acceptance.
- **Note:** No source, package, evidence, or hardware was modified during this review. No staged package script was run. The only generated file is this mandated review report.
- **Note:** Supervisor/intercom communication was unavailable due runner configuration (`reviewer` requested unavailable child tool `intercom`); no tool-dependent supervisor communication is claimed.

### Residual qualification boundary

A future cold launch still requires separate explicit authorization and must independently prove autonomous exact-capacity TF1 mount and valid sector0 without reinsertion, exact protected recovery, and normal stock boot after card removal, with TF2 absent and no NAND/write/playback activity. The present evidence cannot qualify any of those outcomes.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "PASS findings cite package/evidence manifests, decisive deployment logs, direct binary comparisons, and BUILD_STATUS.md:1079-1103; no blocker was found."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "git status --short; git diff --cached --name-only; git diff --ignore-space-at-eol --stat",
      "result": "passed",
      "summary": "Inspected the existing noisy working tree; cached diff was empty before writing this report."
    },
    {
      "command": "find/count manifests and sha256sum -c in artifacts/sd-factory-rockbox-v5 and x5-research/sd-factory-rockbox-v5-deploy",
      "result": "passed",
      "summary": "Confirmed 29/28 package and 37/36 evidence counts; every non-self manifest hash passed."
    },
    {
      "command": "stat, sha256sum, and cmp for v4 backup, v5 post-reinsert copy, sector0 captures, and four recovery captures",
      "result": "passed",
      "summary": "Exact v4 backup, exact v5 readback, identical sector0, and four identical 12,692-byte recovery images were verified."
    },
    {
      "command": "od/dd inspection of sector0-post.bin",
      "result": "passed",
      "summary": "Confirmed FAT32 marker and terminal 55 aa signature."
    },
    {
      "command": "staged package scripts or hardware commands",
      "result": "not-run",
      "summary": "Explicitly prohibited by the read-only review contract."
    }
  ],
  "validationOutput": [
    "Package: 29 regular files, 28 non-self hashes, all OK.",
    "Deployment evidence: 37 regular files, 36 non-self hashes, all OK.",
    "v4 backup cmp: exact; v5 post-reinsert cmp: exact; sector0 cmp: exact; all recovery cmps: exact.",
    "Conclusion: transactional TF1 deployment/readback accepted; factory cold execution remains unqualified and unauthorized."
  ],
  "residualRisks": [
    "Cold stock X-Boot execution of v5 has never been tested.",
    "Autonomous v5 TF1 mount/sector0/recovery and stock return after card removal remain unqualified.",
    "The immutable package README preserves a pre-deployment status sentence; later canonical/evidence documentation supersedes it operationally."
  ],
  "noStagedFiles": true,
  "diffSummary": "Read-only review; no repository implementation or evidence files changed. Only the required review output was created.",
  "reviewFindings": [
    "no blockers",
    "note: artifacts/sd-factory-rockbox-v5/README.md retains package-time pre-deployment wording and should remain immutable",
    "note: no NAND operation or factory execution claim is supported or made"
  ],
  "manualNotes": "Intercom/supervisor child tooling was unavailable because of runner configuration; this did not affect local evidence verification."
}
```
