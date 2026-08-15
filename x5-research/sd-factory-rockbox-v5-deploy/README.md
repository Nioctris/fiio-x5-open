# SD factory Rockbox v5 — TF1 deployment evidence

Date: 2026-07-24

Status: **transactionally copied to TF1 and read-only verified after a physical
card reset; factory payload never executed**. Player was left in exact audited
hwstub `fee1:dead`, attached to WSL. No NAND operation occurred.

## Inputs

```text
immutable package  artifacts/sd-factory-rockbox-v5/  29 files / 28 non-self hashes
factory.x5         1,171,860 B  ff443bdaa621d0bfc00dd7ccecc244eb11ef49ab7250a3c9540ac1cc509f41fc
transport v142     1,145,716 B  23c201c5cd89f5fa5586521e5f67b039f8e445f4b8cc3dcfba09a02ad2ea6bb1
recovery hwstub       12,692 B  e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5
```

The package had independent source, package and final-copy GO reviews. The
user's prior explicit request authorized the transactional TF1 deployment but
not a cold factory launch.

## Preflight and transport

- Existing `fee1:dead` hwstub 4.3/JZ4760B was read in full from `0x82000000`
  and matched all 12,692 audited bytes.
- Exact v142 was uploaded to `0x80004000`, read back in full and launched
  RAM-only.
- Dev proved TF1 present/initialized, 122,191,872 sectors, FAT32/`55aa` sector
  zero and mounted `<microSD0>`.
- Files `0525:a4af` exposed LUN0 as 62,562,238,464 bytes and LUN1 empty. X5M2
  reported `exclusive_requested=1`, `exclusive_enabled=1`,
  `acks_remaining=0`, 512-byte blocks and 122,191,872 blocks.

## Read-only card inventory

TF1 was mounted read-only first. Root contained `.rockbox`, `Music`, `Podcasts`,
`Recordings`, `System Volume Information`, one ordinary MP3 and one exact
`factory.x5`. No `x5.fw`, `sys.bin`, `factory.x1`, `x3ii.bin` or temporary v5
trigger existed.

The existing file was copied off-card before modification:

```text
factory-preexisting.bin  1,171,860 B
SHA-256 b5996e373c3d7df1615a141eb1263520a0fdb2bbf13b68972ddefd1f6c308178
```

It compares byte-for-byte with immutable factory v4.

## Transactional write

1. remounted only `<BLOCK_DEVICE>` as vfat read-write after exact capacity/model/root
   preconditions;
2. copied immutable v5 to root `.v5-upload.tmp`;
3. synchronized and verified temporary size/hash;
4. used same-filesystem `os.replace()` to replace only root `factory.x5`;
5. synchronized file/filesystem, verified final size/hash and absence of the
   temporary file;
6. rechecked that `factory.x5` was the sole trigger and safely unmounted.

The mounted final file was already exact before unmount.

## Physical post-copy verification

The user removed TF1 for at least three seconds and reinserted it without
powering off or invoking X-Boot. The first attempt happened while Files still
owned storage; Files then exposed an empty LUN and the following Dev transition
retained an unmounted/failed command state. Those `rc=19`/`rc=10` observations
are explicitly not evidence about file integrity.

Rockbox was recovered to exact hwstub. A warm v142 relaunch still inherited the
controller state, so Rockbox was recovered again and all recovery bytes were
rechecked. The user then removed/reinserted TF1 while Rockbox was not running
(hwstub state), providing an isolated physical card reset. Exact v142 was again
fully uploaded/read back and launched RAM-only.

After that reset:

- Files again exposed 62,562,238,464 bytes, 512-byte blocks and 122,191,872
  blocks with `exclusive_enabled=1`, `acks_remaining=0`;
- read-only sector0 was exact FAT32/`55aa`, SHA-256
  `2ba42e36bd9e62e0f004a3f470c0a8e2967353f16f67f45e69685c25f1403ca7`;
- root had only `factory.x5` among trigger names;
- the complete card file was 1,171,860 bytes, SHA-256
  `ff443bdaa621d0bfc00dd7ccecc244eb11ef49ab7250a3c9540ac1cc509f41fc`;
- `factory-post-reinsert.bin` compares byte-for-byte with the immutable v5
  artifact;
- the read-only mount was safely unmounted;
- Files→Dev then remounted exact-capacity TF1 and returned sector0 `rc=0`,
  FAT32/`55aa`.

## Final recovery

Dev requested controlled recovery. The final 12,692-byte read from
`0x82000000` matched the audited stub, pre-deployment, intermediate and second
recovery captures byte-for-byte at SHA-256
`e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.
Final USB identity was `fee1:dead`, attached to WSL.

## Accepted and excluded conclusions

Accepted only:

- immutable offline v5 package was copied transactionally to TF1;
- old exact v4 was preserved off-card;
- v5 is the sole root trigger and is exact after safe unmount plus physical
  card reset/read-only remount;
- transport recovery remained exact.

Not tested/accepted:

- cold stock X-Boot execution of v5;
- autonomous v5 TF1 mount/recovery path;
- stock boot after removing the v5 card;
- playback, recording, codec, soak, TF2, card write by v142 or any NAND action.

A cold launch requires separate explicit authorization under the immutable
artifact README. TF2 must be absent and the first run must remain read-only
Dev/storage/recovery only.
