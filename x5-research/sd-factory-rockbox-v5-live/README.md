# SD factory Rockbox v5 — first cold X-Boot run

Date: 2026-07-25

Status: **accepted for one autonomous cold stock-X-Boot launch of exact v142,
TF1 Files/Dev mount and protected recovery, with normal stock boot after card
removal**. No NAND or deliberate/scripted TF1 write was issued; no whole-card
post-run immutability claim is made. TF2 was physically absent.

The player was left running normal stock firmware without TF1 inserted. The v5
TF1 card is physically out of the player.

## Authorization and contract

After transactional v5 deployment/readback was accepted, the user explicitly
said `autorizez`. The assistant restated the single-run contract and the user
confirmed `TF2 absent` before launch.

Authorized first run only:

- full power-off stock X-Boot gesture with TF1 inserted and TF2 absent;
- read-only Files capacity/sector0 and Dev mount diagnostics;
- immediate protected recovery and full 12,692-byte compare;
- normal stock boot after removing TF1;
- no DAC, playback, recording, `sdprobe`, host card mount, deliberate/scripted
  write, NAND or unrelated experiment.

## Preflight

Before power-off:

- immutable `artifacts/sd-factory-rockbox-v5/` passed all 28 non-self hashes;
- its complete 1,171,860-byte `factory.x5` matched the post-deployment physical-
  reset/readback copy byte-for-byte at SHA-256
  `ff443bdaa621d0bfc00dd7ccecc244eb11ef49ab7250a3c9540ac1cc509f41fc`;
- current hwstub reported protocol 4.3/JZ4760B;
- all 12,692 bytes at `0x82000000` matched audited recovery SHA-256
  `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`;
- TF1 contained v5 and the user physically confirmed TF2 absent.

## Single cold launch

The existing hwstub was detached. The user unplugged USB, fully powered off,
kept TF1 inserted/TF2 absent, held the upper-left Shortcuts key and inserted
USB. The first observed identity was Files `0525:a4af` without any host upload,
proving that stock X-Boot loaded and executed the card payload.

Read-only Files evidence:

```text
exclusive_requested = 1
exclusive_enabled   = 1
acks_remaining      = 0
msc_lun_present     = 1
msc_exclusive_at_cbw= 1
block_size           = 512
block_count          = 122191872
LUN0 host bytes      = 62562238464
LUN1                 = no medium / 0 bytes
```

No filesystem was mounted. A single raw read of LUN0 sector zero returned 512
bytes, FAT32, 512-byte sectors and `55aa`; it matched the pre-cold/deployment
sector byte-for-byte at SHA-256
`2ba42e36bd9e62e0f004a3f470c0a8e2967353f16f67f45e69685c25f1403ca7`.
The first strict LUN script stopped because `blockdev` correctly reports `No
medium found` for empty LUN1; `04b` handled that expected condition and then
performed the successful LUN0 read. This is not a TF1 failure.

## Files to Dev and autonomous mount

After safe Files detach, the user selected Dev `0525:a4aa`. Read-only Dev
telemetry passed:

```text
PONG
card present det=1
init=1 init_rc=0
blocks=122191872
STORAGE d0=1 d1=0
root=/<microSD0>/
mounted=<microSD0>(v0,d0,p0)
SECTOR0 rc=0 sig=55aa bps=512 FAT32
SYNC mounted=1 root=/
```

No card removal/reinsertion or Rockbox host upload occurred between the cold
X-Boot gesture and this result. Therefore the v5 loader's unchanged isolated
TF1 reset/handoff produced autonomous exact-capacity storage and mount.

## Protected recovery

Dev immediately requested `hwstub`. USB returned as `fee1:dead`; no other
Rockbox test was run. The full post-cold 12,692-byte read from `0x82000000`
matched:

- the audited hwstub input;
- the pre-cold parked recovery capture;
- SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.

This accepts the embedded recovery source verification, copy, destination
verification and prompt v142 recovery path for this cold run.

## Stock return

After the exact recovery compare, hwstub was detached. The user removed TF1,
unplugged USB, fully powered off and booted normally without a card or held
button. The user's direct report was `stock pornit`, meaning the normal stock UI
was reached. This is human-observed evidence, not a host-side stock diagnostic.

## Accepted scope

Accepted:

- exact v5 card payload executes once through the stock pre-updater RAM-only
  `factory.x5` branch;
- exact v142 reaches Files and Dev without host upload;
- unchanged v3/v4 loader isolation restores TF1 autonomously at exact capacity;
- read-only Files LUN/FAT32 sector0 and Dev mount pass;
- full protected recovery is byte-exact;
- normal stock firmware still boots after v5 recovery and TF1 removal.

Still excluded:

- NAND install/update/write/erase/format;
- any claim of whole-card immutability, TF1 write behavior under active use,
  active recording finalization or Dev upload;
- playback, DAC/UAC, codec, long soak, line-out, TF2/dual-card;
- bit-perfect claims, 192 kHz, DSD and 176.4 kHz;
- repeated cold-run robustness beyond this accepted single run.

The first cold run is accepted, but future testing must not silently widen this
scope. Evidence files are listed and hashed below.
