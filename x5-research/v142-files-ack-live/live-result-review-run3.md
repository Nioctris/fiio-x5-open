## Review

### Verdict

**Run 3 supports narrow acceptance of v142 for the idle, recorder-initialized DAC→Files lifecycle, read-only MSC export, Files→Dev remount, and prompt protected recovery.** No blocker was found in the captured run-3 execution. This does **not** accept active-recording finalization, card writes, native Windows mounting/writing, long soak, Dev top-level creation/upload, audio playback, or factory cold boot.

### Correct

- **Authorization is documented and the run stayed within it.** `x5-research/v142-files-ack-live/README.md:12-20,97-102` records the user's confirmation that TF1 was fully inserted/latched and explicit authorization for a third unchanged RAM-only run. The authorized actions were upload/readback, read-only Dev preflight, idle DAC initialization, DAC→Files checks, read-only MSC, Dev remount, and recovery; recording, playback, test-file writes, `sdprobe`, formatting, NAND, factory, and DMAC actions were excluded. Authorization and the physical latch confirmation are necessarily manual evidence, but the record is explicit and internally consistent.

- **`det=1` is card-present, not the raw active-low pin level.** `firmware/target/mips/ingenic_jz47xx/ata-sd-jz4760.c:1107-1116` defines `jz_sd_chkcard()` as 1 when the active-low detect GPIO reads zero and describes 1 as “insert entirely.” `card_detect_target()` normalizes that result at `:1484-1487`, and `fiiox5_sd_debug_state()` publishes it directly as `state[1]` at `:1548-1556`. Therefore run 3's `det=1` in `17-run3-dev-storage-preflight.log:10` means present. The corrected interpretation in the live README at `:91-93,108-115` is accurate.

- **Previous run-2 review contains a factual detect-polarity error.** `x5-research/v142-files-ack-live/live-result-review-run2.md:15-22,32` calls `det=1` inactive/no-card and asks a future healthy gate to show `det=0`; source proves the opposite. That error does not invalidate run 3 because its gate also independently passed initialization, exact capacity, sector0, and mount, but the old review must not be used as detect-semantics authority.

- **The failed initial run-3 attachment was harmless.** `15-run3-recovery-precheck.log:1-41` shows Windows listing shared `fee1:dead`, WSL not seeing it, and the tool exiting with “Rockbox hwstub not found.” No device command, memory access, upload, jump, or storage operation occurred. After explicit reattachment, `15b-run3-recovery-precheck.log:5-14` identified hwstub 4.3/JZ4760B and read all 12,692 protected bytes with the audited hash.

- **The immutable payload was fully uploaded and read back.** `16-v142-run3-upload-launch.log:1-18` records upload and verification progress through all 1,145,716 bytes at `0x80004000`, followed by a RAM-only jump to that entry. Independent artifact verification matched `artifacts/usb-mode-selector-v142-files-ack/rockbox.x5` to size 1,145,716 and SHA-256 `23c201c5cd89f5fa5586521e5f67b039f8e445f4b8cc3dcfba09a02ad2ea6bb1`, consistent with the immutable contract at `artifacts/usb-mode-selector-v142-files-ack/README.md:78-91`.

- **The Dev preflight was healthy and complete.** `17-run3-dev-storage-preflight.log:6-13` shows Dev `0525:a4aa`, `det=1`, `init=1`, `init_rc=0`, exactly 122,191,872 blocks, `d0=1`, `<microSD0>` mounted, sector0 `rc=0`, `55aa`, 512-byte sectors and FAT32 fields, plus `SYNC mounted=1 root=/`. This satisfies contract step 4 at `artifacts/usb-mode-selector-v142-files-ack/README.md:102-105`.

- **Actual idle DAC initialization is supported, not merely inferred from prose.** `19-run3-dac-initialized.log:1-6` records DAC PID `0525:a4b6`. In source, entering `fiiox5_usb_dac_screen()` calls `usb_recorder_init()` at `apps/fiiox5_usb_ui.c:772-800`; initialization creates the broadcast-enabled recorder queue/thread at `:419-430`. No stream or recording evidence appears. Thus selecting DAC initialized the recorder lifecycle while remaining idle, as required by contract step 5.

- **DAC→Files reached the exact requested/enabled/zero-ACK state.** Files PID `0525:a4af` appears in `20-run3-files-identity.txt:1-6`. Read-only X5M2 at `22-run3-files-x5m2-enumeration.log:8-33` reports `exclusive_requested=1`, `exclusive_enabled=1`, `acks_remaining=0`, sequence `0x80000004`, LUN present, exclusive ownership at CBW, 512-byte blocks, and exactly 122,191,872 blocks. This is the exact discriminator required by contract step 6. It is coherent with the corrected source branch, which locks recorder storage, handles any active finalization, acknowledges `event.data`, then remains inside the disconnect wait (`apps/fiiox5_usb_ui.c:295-332`).

- **Read-only MSC evidence passed for both LUNs.** `22-run3-files-x5m2-enumeration.log:50-60,127-141` exposes LUN0 as `<BLOCK_DEVICE>`, 122,191,872 × 512 bytes (62,562,238,464 bytes), vfat label `TF1`; LUN1 `<BLOCK_DEVICE>` is the expected zero-byte empty slot. `23-run3-files-sector0-readonly.log:1-15` records one 512-byte read with `55aa`, 512-byte sectors, FAT32 size and label. Independent binary inspection confirmed the 512-byte image, FAT fields, label/type, and terminal `55 aa` bytes.

- **Files→Dev remount passed.** `25-run3-dev-remount-pre-recovery.log:44-52` shows Dev `0525:a4aa` again with `det=1`, successful initialization, exact capacity, mounted `<microSD0>`, valid FAT32/`55aa` sector0 and `SYNC mounted=1 root=/`. This satisfies contract step 8.

- **Recovery is exact.** `26-run3-recovery-request.log:1-6` records the prompt controlled jump and `fee1:dead`. `27-run3-post-recovery-compare.log:5-14` identifies hwstub 4.3/JZ4760B, reads all 12,692 bytes, and gives the same audited/pre/post SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`. Independent `cmp` checks proved `recovery-pre-run3.bin`, `recovery-post-run3.bin`, and the audited hwstub byte-identical. `28-final-usb-state-run3.txt:1-5,41-43` leaves safe `fee1:dead` attached.

- **The evidence inventory is complete.** Running `sha256sum -c` from `x5-research/v142-files-ack-live/` passed all 42 listed non-self entries, including logs 15/15b–28, the sector image, previous reviews, and six recovery binaries. The immutable artifact's 41-hash manifest also passed; its 42-entry `FILES.txt`, payload size and payload hash are coherent.

- **No prohibited write is evidenced.** The captured run sequence contains host attachment bookkeeping, protected RAM reads, RAM upload/readback/jump, read-only Dev diagnostics, idle DAC selection, Files enumeration/read-only X5M2, Linux SCSI discovery, one sector0 read, Dev remount diagnostics, and controlled recovery. No filesystem was mounted in Files (`22...log:51-60` has an empty mountpoint), and there is no recording, test-file creation, `sdprobe`, format, raw write, NAND command, DMAC command, or factory launch. `21-run3-files-bind.log:1` is only a host-side access-denied bind attempt; it issued no device/storage command. This no-write conclusion is appropriately bounded to the captured command/evidence set rather than an electrical bus trace.

### Blocker

- **Documentation blocker — canonical state is stale and repeats the old detect-polarity error.** `x5-research/BUILD_STATUS.md:95,180-205`, `SUMAR.md:473-491`, and `AGENTS.md:259-280` still stop after run 2, call `det=1` inactive, say the Files fix is inconclusive, and prohibit factory-v5 use. Repository policy requires the run-3 result and corrected `det` semantics to be reconciled before the repository is represented as current. The immutable artifact README's historical “never launched” packaging status should remain immutable; the correction belongs in canonical/live documentation, not by altering the artifact.

### Note — precise accepted scope

Accepted from run 3:

1. Exact immutable v142 RAM payload upload/readback and Dev enumeration.
2. Healthy TF1 production initialization/mount and read-only FAT32 sector0 before DAC.
3. Idle DAC entry initializing the recorder broadcast queue/thread.
4. DAC→Files exact `exclusive_requested=1`, `exclusive_enabled=1`, `acks_remaining=0` lifecycle.
5. Read-only MSC LUN0 exact capacity/FAT32 sector0 and expected empty LUN1.
6. Files→Dev TF1 remount with capacity/sector0 preserved.
7. Prompt controlled return and exact preservation of all 12,692 protected recovery bytes.

Still excluded/unqualified: active WAV stop/drain/header-finalize/fsync/close behavior, race behavior under real recording, playback/audio quality or broader v125 audio claims, any TF1 write, native Windows mount/write behavior, Dev top-level mkdir/upload (v143), long soak, TF2/dual-card behavior, NAND, permanent install, and factory/X-Boot cold launch.

### Note — eligibility for a separately built/reviewed SD factory v5

The run-3 evidence **does support selecting the exact v142 `rockbox.x5` as the payload input for a new, separately built and independently reviewed SD factory v5 after an explicit user request**. It establishes that this exact image works when entered from RAM with healthy TF1 and that its recovery reservation survives the tested lifecycle. It does not turn the immutable USB artifact into a factory artifact and does not qualify factory cold boot.

A v5 package must remain a new immutable artifact and re-audit the accepted v3 loader's bounded MSC1 stop, PD20..PD25 isolation, PF7-low hash window, PF7-high handoff, hashes, copy bounds, MMIO order and fail-stop behavior. The v4 relocation provides a feasible layout precedent: v142 loaded at `0x80004000` ends exclusively at `0x8011bb74`, leaving `0x48c` (1,164) zero bytes before recovery source `0x8011c000`; recovery still ends well before the payload destination at `0x82000000`. The new loader must change/review at least the payload size and SHA constants and prove the final encoded/decoded layout and disassembly against accepted v3/v4 evidence.

The standing “no factory v5 from v142” statements in `BUILD_STATUS.md`, `SUMAR.md`, `X5_PROJECT.md`, and `x5-research/v142-files-ack-analysis/README.md` were pre-run-3 scope gates. They must be explicitly superseded in canonical documentation before packaging; the immutable v142 artifact itself must not be edited. Even after offline v5 packaging, status must remain **factory cold launch unqualified** until a separately authorized disposable-TF1 cold X-Boot run passes autonomous TF1 mount, read-only sector0/capacity, exact recovery, and normal stock boot after card removal.

### Tooling note

The runner reported that the configured child `intercom` tool was unavailable. No supervisor contact or intercom-dependent work is claimed.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete findings cite README.md, logs 15/15b through 28, sector0/recovery binaries, FILES/SHA manifests, previous reviews, SD detect and recorder source semantics, immutable artifact contract, and canonical documentation locations."
    }
  ],
  "changedFiles": [
    "<LOCAL_PATH>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "Read and line-number x5-research/v142-files-ack-live/README.md, logs 15/15b-28, FILES.txt, SHA256SUMS, prior reviews, immutable artifact README, and relevant source/docs",
      "result": "passed",
      "summary": "Run authorization, host/device sequence, storage lifecycle, source semantics, exclusions, and factory-layout feasibility were inspected read-only."
    },
    {
      "command": "cd x5-research/v142-files-ack-live && sha256sum -c SHA256SUMS; cmp run-3 recovery files with each other and audited hwstub; inspect sector0 binary",
      "result": "passed",
      "summary": "All 42 manifest entries passed; recovery images are byte-identical at 12,692 bytes; sector0 is exactly 512 bytes with FAT32 fields and 55aa signature."
    },
    {
      "command": "cd artifacts/usb-mode-selector-v142-files-ack && sha256sum -c SHA256SUMS; verify FILES/SHA counts and rockbox.x5 size/hash",
      "result": "passed",
      "summary": "All 41 artifact hashes passed; 42 files/41 hashes; payload is 1,145,716 bytes with SHA-256 23c201c5...ea6bb1."
    },
    {
      "command": "sha256sum -c x5-research/v142-files-ack-live/SHA256SUMS from repository root",
      "result": "failed",
      "summary": "Manifest paths are directory-relative, so this first invocation could not open entries; rerunning from the manifest directory passed completely."
    },
    {
      "command": "git diff --cached --name-only",
      "result": "passed",
      "summary": "No staged files were present before writing the required review output. No hardware was accessed."
    }
  ],
  "validationOutput": [
    "Run 3 Dev gate: det=1 (normalized present), init=1, init_rc=0, blocks=122191872, mounted microSD0, sector0 rc=0/FAT32/55aa.",
    "Files X5M2: exclusive_requested=1, exclusive_enabled=1, acks_remaining=0, LUN present/exclusive, 512-byte blocks, 122191872 blocks.",
    "MSC: LUN0 62,562,238,464 bytes with FAT32 TF1 sector0; LUN1 zero-byte empty slot.",
    "Recovery: audited/pre/post run-3 images byte-identical, 12,692 bytes, SHA-256 e302fe3e...b09d5.",
    "Verdict: narrow idle Files lifecycle accepted; factory cold boot remains unqualified."
  ],
  "residualRisks": [
    "Active recording finalization and real START/STOP/CONNECT races were not exercised live.",
    "No native Windows mount/write, card write, long soak, TF2, or Dev top-level creation/upload was tested.",
    "No-write conclusion is based on captured commands/evidence, not an electrical bus trace.",
    "Canonical docs remain stale and must correct det semantics/run-3 status before packaging a factory v5.",
    "A future factory v5 requires separate build/layout/disassembly/safety review and cold X-Boot qualification; run 3 alone proves no factory boot behavior."
  ],
  "noStagedFiles": true,
  "diffSummary": "Review-only: no source, immutable artifact, live evidence, manifest, or canonical project file was edited; only the required output report was created.",
  "reviewFindings": [
    "blocker: x5-research/BUILD_STATUS.md:95,180-205; SUMAR.md:473-491; AGENTS.md:259-280 - canonical state stops at run 2 and repeats the incorrect det=1 interpretation.",
    "major: x5-research/v142-files-ack-live/live-result-review-run2.md:15-22,32 - previous review incorrectly labels normalized det=1 as inactive; source proves it means card present.",
    "no execution blocker: run 3 satisfies the immutable idle DAC-to-Files/read-only MSC/remount/recovery contract.",
    "note: exact v142 is technically eligible as input to a separately built/reviewed factory v5 after explicit supersession of the old scope prohibition, but factory cold boot remains unqualified."
  ],
  "manualNotes": "The configured intercom child tool was unavailable. User authorization and physical TF1 latch confirmation are documented manual evidence; no hardware was accessed during this review."
}
```
