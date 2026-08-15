# X5 SD factory Rockbox v5 — exact v142 payload

Date: 2026-07-24

Status: **offline-verified, immutably packaged, not yet deployed and never cold-launched**.
This is a RAM-only stock X-Boot `factory.x5`; it is not a NAND installation.

## User request and accepted input

After v142 run 3 accepted the idle recorder-initialized DAC→Files lifecycle,
read-only MSC/remount and exact protected recovery, the user explicitly asked
to place this exact firmware on TF1. v5 therefore embeds byte-exact immutable
v142:

```text
rockbox.x5  1,145,716 bytes
SHA-256     23c201c5cd89f5fa5586521e5f67b039f8e445f4b8cc3dcfba09a02ad2ea6bb1
load/entry  0x80004000
```

Active recording, card writes by v142, native Windows behavior, soak, Dev
root creation and factory cold boot were not accepted by the v142 run.

## Single integration change

Retain the accepted v3/v4 loader algorithm and v4 recovery source. Relative to
v4, change only:

- Rockbox size `0x1170d4 -> 0x117b74`;
- the 32-byte embedded Rockbox SHA-256;
- two stale source comments, with no compiled effect.

The 447-instruction v4→v5 disassembly changes exactly one instruction: the
payload-length immediate at `0x80001054`. The 2,108-byte loader binaries differ
in 34 bytes total: two immediate bytes plus the 32-byte digest. Every MMIO,
bounded-loop, recovery, cache and jump instruction remains unchanged.

## Layout

```text
loader          0x80001000..0x8000183c  2,108 B
zero prefix     0x8000183c..0x80004000
v142            0x80004000..0x8011bb74  1,145,716 B
zero gap        0x8011bb74..0x8011c000  1,164 B
recovery source 0x8011c000..0x8011f194  12,692 B
recovery dest   0x82000000
```

Recovery SHA-256 remains
`e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.
The decoded and encoded bundles are both 1,171,860 bytes.

## Loader safety contract

Unchanged from accepted v3/v4:

1. disable interrupts;
2. if MSC1 is ungated, request only external card-clock stop and poll at most
   1,000,000 `MSC1_STAT` samples;
3. isolate PD20..PD25 as input/no-pull and drive shared PF7 low;
4. fail-stop with TF1 isolated/unpowered if the clock did not stop;
5. while PF7 remains low: hash v142, hash recovery source, copy exactly 12,692
   bytes to `0x82000000`, hash recovery destination;
6. restore only PF7 high;
7. perform the accepted cache handoff and enter v142 at `0x80004000`.

No NAND, filesystem, card command, CPM gate write, flash, erase, program or
format path exists in the loader.

## Offline verification

Passed:

- exact immutable v142 and audited recovery size/hash input pins;
- host SHA vectors and altered-input refusal before output creation;
- independent prime-XOR roundtrip and every decoded region/padding byte;
- non-overlap and 1,164-byte gap assertions;
- MIPS32 little-endian O32 soft-float, entry `0x80001000`;
- one 2,108-byte RX LOAD, no relocations or undefined symbols;
- no NAND mutation symbol and no compiler warning;
- exact one-instruction disassembly delta versus v4;
- source and consistency/oracle reviews.

## Hashes

```text
84ea0765acce58a3eff75a7d697c4c1d613d8e0deb7e4ed6a67b8521138525ae  factory-loader.elf
1870fa20cff3c397d1fc8835c6cefaa9c485bde13c388e409a27db56b68883a7  factory-loader.bin
51a5b2f9e8d8e95bd098dc8bb33e5b53e48595db72506c3cecae22fa218eb9af  factory-bundle.dec.bin
ff443bdaa621d0bfc00dd7ccecc244eb11ef49ab7250a3c9540ac1cc509f41fc  factory.x5
```

## Transactional TF1 deployment contract

The user's request authorizes deployment only after the final package review:

1. use the now-qualified v142 Files path or an external reader; never NAND;
2. inventory the TF1 root and preserve/hash any existing `factory.x5` off-card;
3. refuse deployment if `x5.fw`, `sys.bin`, `factory.x1`, `x3ii.bin`, a renamed
   firmware trigger or another temporary factory trigger exists;
4. copy this exact file first under a non-triggering temporary name, sync and
   hash it;
5. atomically replace only root `factory.x5`, sync and safely unmount;
6. physically reattach and read-only verify size/hash and root trigger set;
7. retain the host backup/provenance of any replaced file.

Deployment is not permission to cold-launch the factory payload.

## First cold-launch contract — separate explicit authorization required

Use disposable TF1; TF2 must be physically absent. From full power-off, hold
upper-left/Shortcuts while inserting USB. First run is Dev/storage/recovery
only: no DAC, playback, recording, `sdprobe`, write, NAND or unrelated command.
Require autonomous exact capacity, FAT32/`55aa` sector0 and mount without card
reinsertion; then immediate `fee1:dead` recovery and full 12,692-byte compare.
After card removal, stock firmware must boot normally. Until that passes, v5 is
only offline-packaged/deployed and factory cold launch remains unqualified.
