# Temporary/autonomous boot research

Date: 2026-07-20

## Goal and safety boundary

The goal is to start the current RAM-only X5 firmware without a laptop while
preserving the stock firmware and ROM recovery path. No NAND program, erase,
format or flash operation is permitted. An official or modified update package
must not be tested merely to discover its behavior.

## Executive verdict

A read-only double extraction of stock X-Boot has now proved an internal
RAM-only factory branch. X-Boot first looks for `factory.x5`, loads it at
`0x80001000`, applies the known repeating prime-XOR transform, and executes it.
Only the absence/failure of that branch falls through toward the persistent
`x5.fw` updater.

`artifacts/sd-factory-hwstub-v1/` packages the exact audited hwstub under this
format and is now accepted live. Cold stock X-Boot launched it directly as
hwstub 4.3/JZ4760B, and stock boot remained normal after power-off/card removal.

`artifacts/sd-factory-rockbox-v1/` passed both its decoded RAM test and encoded
cold X-Boot launch. It verified embedded v116/recovery, produced Dev
`0525:a4aa`, and returned through an exact copied recovery stub. However TF1
was detected but unmounted after the stock loader had read the bundle; a second
v116 initialization reproduced `init_rc=19`/CMD6 response-header mismatch and
sector0 failure. Thus v1 proves autonomous code/recovery handoff but is rejected
as a usable standalone player.

Static follow-up proved that X-Boot clears PF7 through `PXDATC 0xb0010518`
immediately after closing the file and before XOR/jump. v1 therefore performs
all lengthy hashes with TF power low, while v116 restores power only 10 ms
before init. `artifacts/sd-factory-rockbox-v2/` changes only this handoff:
one atomic `PXDATS 0xb0010514 = 0x80` before SHA. Offline and RAM regression
passed, but cold SD reproduced v1's exact CMD6/unmounted result. Physical TF1
removal for three seconds and reinsertion then produced correct capacity,
valid sector0 and mounted storage without a firmware change. A true isolated
card reset, not more PF7-high settle time, is the next hypothesis.

`artifacts/sd-factory-rockbox-v3/` implements exactly that one factory-only
hypothesis: bounded MSC1 external-clock stop, PD20..PD25 input/no-pull
isolation, PF7 low through the mandatory hash/copy/hash workload, then one
PF7-high before unchanged v116 takes over. It has passed independent static
review after a corrected poll-bound bug. Its cold SD test then passed twice:
Files `0525:a4af`, present 512-byte/122191872-block LUN and exact recovery on
both runs, with normal stock fallback between them.

`artifacts/sd-factory-rockbox-v4/` retained that loader and moved recovery
source to `0x8011c000` for immutable v119. It passed offline review and was
copied to TF1 but never cold-launched; its exact card file was preserved
byte-for-byte before replacement.

`artifacts/sd-factory-rockbox-v5/` retains the same loader flow and recovery
source while embedding exact accepted v142. Its immutable package passed source,
layout, ELF and final package reviews. Under the user's explicit request it was
copied transactionally to TF1, safely unmounted, then verified byte-for-byte
read-only after an isolated physical card reset while in hwstub and a fresh v142
transport launch. The sole root trigger is `factory.x5`; final Dev remount and
full recovery passed. On 2026-07-25, after explicit authorization and physical
TF2-absent confirmation, one cold stock-X-Boot gesture launched v5 Files without
host upload. Exact TF1 capacity/FAT32 sector0, empty LUN1, autonomous Dev mount,
full protected recovery and normal stock boot after card removal all passed.
v5 is accepted for this one autonomous cold launch/mount/recovery/stock return;
repeated cold robustness, TF2, playback, recording and writes remain excluded.
Evidence: `x5-research/sd-factory-rockbox-v5-deploy/` and
`x5-research/sd-factory-rockbox-v5-live/`.

Do not place a modified `x5.fw`, renamed `rockbox.x5`, `sys.bin`, `factory.x1`,
or `x3ii.bin` in the player and enter the updater. The `x5.fw` path is a
persistent updater and remains prohibited.

## Direct JZ4760B ROM boot from SD

The SoC samples `PD17..PD19` as `BOOT_SEL0..2` at reset:

| `SEL2..0` | Source |
|---|---|
| `111` | NAND CS1 |
| `100` | SD on MSC0 |
| `110` | USB device |

Normal X5 boot is `111`. The lower-left button pulls only
`PD17/BOOT_SEL0` low and changes the selection to `110`, which explains the
confirmed `601a:4760` USB-ROM gesture. Selecting SD requires both PD17 and PD18
low (`100`). No mapped X5 button drives PD18, so a one-button direct SD boot is
not possible with the known wiring.

There are two additional board blockers:

- X5 TF2 is MSC0 on `PE20..PE23/PE28/PE29`, while the Ingenic ROM-oriented MSC0
  bootstrap macro selects the Port A route (`0x00ec0000`).
- Both cards depend on the board-specific `PF7` supply/load switch; its cold ROM
  reset state has not been electrically qualified.

The old Ingenic JZ4760B SDK describes a raw card image, not a FAT file:

1. an 8 KiB MSC SPL beginning with `JZ_MSCBOOT_CFG = 0x4d53504c` at LBA 0;
2. an identical 8 KiB copy at LBA 16;
3. stage 2 beginning at LBA 32 and loaded to `0x80100000`.

This establishes a plausible generic ROM format, not X5 compatibility. Testing
it on X5 would require a characterized temporary PD18 strap, evidence that the
ROM can reach the board's TF2 route and card power, and a disposable raw card.
It is not the next recommended experiment.

## Stock updater versus factory execution

The following path is confirmed on X5:

1. power off;
2. hold the upper-left Shortcuts key (`PD27`);
3. insert USB;
4. the stock screen displays `Waiting SDCard`;
5. the official filename is `x5.fw`.

`x5.fw` is an SFHI package containing hundreds of resources and an XOR-obfuscated
`sys.bin`. It is an installation/update container and must be treated as
NAND-writing. Understanding its final CRC is not proof that a modified package
is safe or that its `sys.bin` is executed before persistent writes.

The related X1 can load XOR-scrambled `factory.x1` to `0x80001000`; X3 Gen2 uses
`x3ii.bin`. The newly extracted X5 X-Boot contains the exact X5 equivalent,
`factory.x5`, and attempts it before `x5.fw`.

At X-Boot base `0x82000000`, the relevant static path is:

- filename `factory.x5` at `0x8201ad98`;
- open at `0x82012544..0x82012558`;
- length/read to `0x80001000` at `0x82012748..0x82012770`;
- in-place prime-XOR at `0x82012788..0x820127e8`;
- `jalr 0x80001000` at `0x82012810`.

The source `factory.x1` image in the repository uses the same reversible
transform. Renaming its exact encoded bytes to `factory.x5` decodes
byte-for-byte to the audited position-independent hwstub.

## Stock boot-chain evidence and next read-only target

The recovered 8 KiB X5 IPL establishes these values:

- NAND: 2,048-byte data pages, likely 64-byte OOB, 64 pages per erase block,
  16-bit bus and three row cycles;
- IPL entry: `0x800000a0`;
- X-Boot NAND start: page `0x400` (byte offset `0x200000`);
- nominal X-Boot read: `0x200` pages = 1 MiB;
- X-Boot RAM destination/entry: uncached `0xa2000000`, corresponding to
  `0x82000000`;
- nominal following boundary: page `0x600` (byte offset `0x300000`), subject to
  bad-block skipping.

This region was read twice on 2026-07-20. Both 1 MiB passes were identical:

```text
40b67b4d30926e952d49eb3a61810097721c4ded60bff2ebc709bb37e5003454
```

The image directly proved the `factory.x5` execution branch above. It also
contains the separate `x5.fw` updater and NAND erase/write logic, which is why
the disposable factory-test card must never contain `x5.fw`.

The existing helper `x5-research/nand-read/nand-read.bin` is 788 bytes with
SHA-256:

```text
23b71bc4507052763fb1ac9b2cbd70c40a30468c66bdc41d4ee05939890b158b
```

Its only NAND command sequence is `0x00` + address + `0x30` (page read). It does
not contain page-program `0x80/0x10` or erase `0x60/0xd0`. It saves and restores
GPIO, clocks, NEMC and PN state. The current dumper omits OOB and is not adequate
as a full restoration image, but a bounded double-read of the nominal X-Boot
data area is sufficient for preliminary static discovery.

A future attested full NAND backup needs a separately packaged, hash-pinned,
capability-restricted reader with READ-ID, complete OOB, checkpoints, repeated
passes and bad-block/ECC reconstruction. NAND mutation remains prohibited even
after such a dump.

## Practical <HOST_NAME> launcher

The shortest safe route is a battery-powered Linux USB host (for example a
small SBC) with immutable payloads and a restricted state machine:

1. require `601a:4760` and exact ROM identity `JZ4760V1`;
2. upload the audited 16 KiB DDR/hwstub stage;
3. require `fee1:dead`, hwstub protocol 4.3 and JZ4760B;
4. upload and fully read back the recovery stub at `0x82000000`;
5. upload and fully read back v116 at `0x80004000`;
6. execute only after exact byte comparison;
7. require Dev `0525:a4aa` and a successful ping.

Pinned hashes:

```text
bf37699aa81b9b40df5610cc2dd1818908213f5970a461595d6793e99bc0e372  DDR/hwstub stage
 e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5  recovery hwstub
fb53e7490543d88f2f93b50590281c1c63291bf9c1008b172756c7aa23d1fb3f  v116 rockbox.x5
```

The production launcher must expose no arbitrary address, MMIO write, NAND
helper, shell, or configurable execute command. Use a current-limited USB host
port without VBUS backfeed. This removes the laptop but still uses a small
external device; complete internal autonomy remains unproven.

## Decision order

1. Keep the accepted small hwstub proof and failed-storage Rockbox v1 artifacts
   immutable.
2. Keep accepted v3 and its tested payload immutable. Next autonomous work is
   TF2 alone, swapped/dual cards and Files two-LUN qualification, each with a
   separate disposable-card contract and recovery check.
3. In parallel, build a restricted portable Linux launcher around the validated
   USB chain as an independent fallback.
4. Do not test modified SFHI packages and do not write NAND.
5. Consider direct ROM-SD only if PD18, TF2 power and ROM pin routing become
   electrically proven without permanent modification.
