# v142 Files-ACK live runs 1-3

Date: 2026-07-24

Status: **run 3 accepted the v142 idle recorder→Files fix**. Runs 1-2 stopped
safely at failed Dev TF1 preflight. After the user confirmed TF1 was fully
inserted/latched and authorized run 3, Dev storage, idle DAC initialization,
DAC→Files exact ACK, read-only MSC sector0/capacity, Files→Dev remount and exact
controlled recovery all passed. No playback, recording, TF1 write or NAND
operation occurred.

## Purpose and authorization

The user explicitly authorized the immutable v142 RAM-only contract, a retry
after confirming physical TF1 removal for at least three seconds/reinsertion,
and a third unchanged run after confirming TF1 was fully inserted/latched. Each
run was limited to full upload/readback, healthy Dev storage preflight, idle DAC
initialization, DAC→Files ACK/MSC checks, Files→Dev remount and exact recovery.
No recording, playback, test-file write, `sdprobe`, formatting, NAND operation,
factory bundle or DMAC command was authorized.

Payload:

```text
artifacts/usb-mode-selector-v142-files-ack/rockbox.x5
size    1,145,716 bytes
SHA-256 23c201c5cd89f5fa5586521e5f67b039f8e445f4b8cc3dcfba09a02ad2ea6bb1
entry   0x80004000
```

## Safe bring-up

The player began in physical USB ROM `601a:4760`. The validated RAM-only DDR
stage started hwstub 4.3/JZ4760B. Cold `CPPCR1` was `0x480900c5`. A separate
load-address self-test uploaded/read-compared all 12,692 audited hwstub bytes at
`0x80004000`, executed them and returned as `fee1:dead`.

The recovery hwstub was then parked at `0x82000000`, read back completely and
matched the audited hash:

```text
e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5
```

v142 uploaded and read-compared all 1,145,716 bytes before entry. Dev
`0525:a4aa` appeared after the normal delayed stabilization and attached to WSL.

## Mandatory stop at Dev storage preflight

Read-only Dev commands returned:

```text
PONG tick=8828
SDSTATE d=0 msc=1 det=0 init=0 init_rc=-2 blocks=0 ... clkrt=7 ...
STORAGE d0=0 d1=0 root= mounted=
SECTOR0 rc=-1 sig=0000 bps=0 ...
SYNC version=1 mounted=0 root=- max=134217728 window=512
```

PF7's output latch was high (`pf_dat=000002a1` includes bit 7), but
`det=0` is the driver's normalized card-present boolean and meant no card was
reported at that sample; the production SD path had not initialized TF1. This
run therefore cannot distinguish the Files ACK fix from an absent/uninitialized
LUN. Per contract, no `sdprobe`, mode switch, card write or retry was attempted.
DAC and Files were never initialized, so no claim about
`exclusive_enabled/acks_remaining` follows.

The result does not prove card corruption. Earlier read-only checks of the same
TF1 under the unidentified SD payload showed 122,191,872 sectors, readable
FAT32 sector zero/`55aa` and `<microSD0>` mounted.

## Run 2 after physical TF1 reset/reseat

While the player remained in recovered hwstub, the user confirmed removing TF1
for at least three seconds and reinserting it, then explicitly authorized the
unchanged retry. The usbipd attachment had dropped but `fee1:dead` remained; it
was reattached and all 12,692 recovery bytes at `0x82000000` again matched the
audited hash. The same immutable v142 payload uploaded/read-compared all
1,145,716 bytes and enumerated Dev.

Run 2's read-only preflight returned:

```text
PONG tick=7292
SDSTATE d=0 msc=1 det=1 init=1 init_rc=0 blocks=122191872 ... clkrt=0 ...
STORAGE d0=1 d1=0 root= mounted=
SECTOR0 rc=10 sig=0000 bps=0 ...
SYNC version=1 mounted=0 root=- max=134217728 window=512
```

The physical reset changed the discriminator: controller initialization and the
exact card capacity succeeded, and `det=1` is the driver's normalized
card-present boolean. Sector0 nevertheless failed and there was no mount. The
cause was not established. Per contract, DAC/Files, `sdprobe`, mode switching
and card writes were again skipped.

## Run 3 — accepted idle DAC→Files transition

After the user confirmed TF1 was fully inserted/latched and explicitly
authorized run 3, a dropped usbipd attachment again caused no device command.
The reattached hwstub and all 12,692 recovery bytes were exact. The unchanged
v142 image uploaded/read-compared all 1,145,716 bytes before entry.

The saved mode briefly selected Files, so the user returned to Dev before the
test. Dev then passed the complete read-only gate:

```text
det=1 init=1 init_rc=0 blocks=122191872
STORAGE d0=1 root=/<microSD0>/ mounted=<microSD0>(v0,d0,p0)
SECTOR0 rc=0 sig=55aa bps=512 spc=64 fats=2 fat32=14913
SYNC mounted=1 root=/
```

Here `det=1` means card present (`card_detect_target()`), not the raw active-low
pin level. The user selected DAC `0525:a4b6` without playback/recording, thereby
initializing the recorder queue, then selected Files `0525:a4af`. Read-only
X5M2 proved the corrected lifecycle:

```text
exclusive_requested=1
exclusive_enabled=1
acks_remaining=0
broadcast_sequence=0x80000004
msc_lun_present=1
msc_exclusive_at_cbw=1
msc_block_size=512
msc_block_count=122191872
```

Linux exposed LUN0 as `<BLOCK_DEVICE>`, 62,562,238,464 bytes, vfat label `TF1`;
LUN1 was the expected zero-byte empty slot. A single read-only MSC sector0 read
returned 512 bytes, signature `55aa`, 512-byte sectors, FAT32 and label `TF1`. No filesystem was mounted and no write was issued.

After Files→Dev, the same exact capacity, FAT32/`55aa` sector0 and
`<microSD0>` mount were present again. This accepts only the idle recorder-
initialized DAC→Files acknowledgement/exclusive-storage transition, read-only
MSC export and Dev remount. Active recording finalization and native Windows
write/mount behavior remain outside this run.

## Recovery

In all three runs, the Dev `hwstub` command returned promptly to `fee1:dead`.
All 12,692 bytes at `0x82000000` were read again. Every audited, pre-launch and
post-recovery file is byte-identical and shares SHA-256
`e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.
The player was left in hwstub 4.3/JZ4760B attached to WSL after run 3.

## Result

- RAM upload/readback and Dev enumeration: PASS three times.
- Run 1 TF1 gate: FAIL (`det=0`, `init_rc=-2`, zero blocks, unmounted).
- Run 2 TF1 gate: FAIL (card present/exact capacity, sector0 `rc=10`, unmounted).
- Run 3 Dev TF1 gate: PASS before DAC and after Files.
- Idle recorder-initialized DAC→Files exact ACK/exclusive storage: PASS.
- Read-only MSC capacity/FAT32 sector0 and empty LUN1: PASS.
- Recovery: PASS three times, exact 12,692-byte comparisons.
- NAND/card writes: none.

v142 is accepted only for this idle Files lifecycle, read-only MSC and prompt
recovery contract. Active recording close/finalization, long soak, native
Windows write behavior, Dev top-level creation and factory cold boot remain
unqualified.
