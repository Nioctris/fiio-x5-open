# X5 SD factory Rockbox v1

Date: 2026-07-20

Status: **factory boot/recovery accepted; autonomous storage rejected**.

## Purpose

This is the first complete candidate for temporary autonomous Rockbox launch
through the stock X5 `factory.x5` RAM execution branch. It embeds the accepted
v116 image and the audited recovery hwstub. It does not install firmware and
contains no NAND program, erase, format or flash code.

The candidate must not be tested from SD until the smaller
`artifacts/sd-factory-hwstub-v1/` proves the stock factory filename/load/jump
path on the same disposable card.

## RAM layout

X-Boot loads and prime-XOR decodes the complete file at `0x80001000`:

| Range | Content |
|---|---|
| `0x80001000..0x80001790` | 1,936-byte factory loader |
| `0x80001790..0x80003fff` | zero padding/reserved prefix |
| `0x80004000..0x80119053` | exact v116 `rockbox.x5` |
| `0x80119054..0x80119fff` | zero alignment gap |
| `0x8011a000..0x8011d193` | exact audited recovery hwstub source |

The loader:

1. disables interrupts;
2. computes SHA-256 over all 1,134,676 v116 bytes and rejects any mismatch;
3. computes SHA-256 over all 12,692 recovery-source bytes and rejects mismatch;
4. copies recovery to `0x82000000`;
5. re-hashes the complete destination and rejects mismatch;
6. performs the JZ4760B 16 KiB D-cache writeback/invalidate, I-cache invalidate,
   and BTB invalidate sequence used by Rockbox;
7. jumps to v116 entry `0x80004000` and never returns to X-Boot.

A hash failure stops in a RAM-only wait loop. It does not fall back to the stock
updater.

## Hashes

Primary files:

```text
506db9ae6c5bf79b4da9342142d39cd526a9b10f978cc7d95127f2415854a9a5  factory.x5
6db88d9623a6591d0041c003d618bcbbb7192fe7bb97979286366537434e4b66  factory-bundle.dec.bin
188b41ab4a25332938b5a41d2488b2066f3d5ec33aa467c17b30a260a639d6ef  factory-loader.elf
e793249bdb12fdf41b17977451f706514e2f1cf318a3f599d4b5f3792fda3c02  factory-loader.bin
```

Embedded immutable inputs:

```text
fb53e7490543d88f2f93b50590281c1c63291bf9c1008b172756c7aa23d1fb3f  v116 rockbox.x5
e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5  recovery hwstub
```

`SHA256SUMS` covers all packaged binaries, map/disassembly and source files.

## Offline verification

- MIPS32 little-endian O32, soft-float, entry `0x80001000`;
- one RX LOAD segment, file/memory size `0x790`;
- loader ends at `0x80001790`, below the asserted `0x80004000` boundary;
- no undefined symbols or relocations;
- no NAND/flash/program/erase symbol or NAND MMIO address;
- host SHA implementation passed empty and `abc` standard vectors;
- bundle builder rejects any v116/recovery size or SHA mismatch;
- encoded `factory.x5` decodes byte-for-byte to `factory-bundle.dec.bin`;
- embedded offsets compare byte-for-byte to v116 and the audited hwstub.

## RAM-only live result

The decoded file was uploaded through validated hwstub at `0x80001000`, every
one of its 1,163,668 bytes was read back and compared, and entry `0x80001000`
was executed. No SD factory path and no NAND command was involved in this test.

Observed result:

- v116 enumerated as Dev `0525:a4aa`;
- `PONG` passed;
- `fs-info` returned `mounted=1`;
- controlled v116 recovery returned `fee1:dead`, hwstub protocol 4.3/JZ4760B;
- all 12,692 recovery bytes copied by the factory loader matched the audited
  hwstub exactly, SHA-256
  `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.

This accepts the loader, hashes, layout, cache handoff and recovery copy under
the existing hwstub execution environment. It does not yet qualify the stock
X-Boot inherited stack/state or SD read.

## Live SD/X-Boot result

The smaller `sd-factory-hwstub-v1` proof first passed from a disposable TF1
card and stock boot remained normal after removing the card. This artifact was
then copied directly by the Windows host. File size/hash and absence of
`x5.fw`, `sys.bin`, `factory.x1`, `x3ii.bin` and temporary files were checked
before and after a safe eject/reinsert cycle.

Cold launch through the upper-left/Shortcuts factory gesture produced v116 Dev
`0525:a4aa` directly, without USB-ROM or a host payload upload. `PONG` passed.
Controlled recovery returned hwstub 4.3/JZ4760B and all 12,692 bytes copied by
the loader matched the audited SHA exactly.

The launch is **not accepted as a standalone player**, because TF1 did not
mount:

```text
SYNC version=1 mounted=0 root=- max=134217728 window=512
STORAGE d0=1 d1=0 root= mounted=
```

A second fully verified v116 launch from recovery reproduced the same state:

```text
SDSTATE d=0 msc=1 det=1 init=0 init_rc=19 cmd=6 cmd_rc=19 blocks=498432 stat=00000040 ireg=00002000 cmdat=00000001 clkrt=0 arg=00000002 msccdr=80000017 ...
SECTOR0 rc=-1 ...
```

PF7 was high, TF1 detect was asserted, MSC1/PD and the 24 MHz parent were
correct. Error 19 is the driver's response-header mismatch; the failure at CMD6
is consistent with card/controller protocol state inherited after X-Boot read
the bundle. `sdtrace` contained only zeroed historical slots and added no wire
evidence. No `sdprobe` was issued.

## Remaining limitations

- v1 boots v116 and preserves recovery, but cannot access the same TF1 card from
  Rockbox after the stock loader handoff.
- This immutable artifact must not be called usable autonomous boot.
- The next candidate must make one bounded card/controller-state reset change
  and require mounted TF1 plus a valid sector0 before acceptance.
- Stock X-Boot performs no external signature/size check before the loader runs;
  exact card hash verification remains mandatory.
- The factory path embeds v116, so updates require a newly reviewed immutable
  artifact rather than replacing a separate card file.
- v116 codec/soak/line-out limitations remain unchanged.
- NAND remains untouched and persistent installation remains prohibited.
