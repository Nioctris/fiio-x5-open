# X5 SD factory Rockbox v3

Date: 2026-07-20

Status: **accepted live for autonomous TF1 boot, Files mount and protected recovery**.

## Single hypothesis

Both v1 and v2 cold factory launches booted exact v116 and recovery but failed
TF1 init at ACMD6 (`init_rc=19`, `blocks=498432`, no sector0/mount). Raising
PF7 early in v2 did not change that result. Physical removal of TF1 for three
seconds and reinsertion while v116 ran immediately restored correct capacity,
FAT32 sector0 and mounted storage.

v3 approximates physical removal in the factory loader only:

1. disable interrupts;
2. if MSC1 is ungated, issue MSC1 external-clock stop and poll `CLK_EN` for at
   most 1,000,000 reads; timeout isolates TF1, powers PF7 low and fail-stops;
3. isolate all six TF1 contacts PD20..PD25 as GPIO inputs with pulls disabled;
4. assert common PF7 low;
5. run the mandatory v116 SHA, recovery SHA, recovery copy and destination SHA
   while TF1 is isolated/unpowered;
6. only then assert PF7 high and jump to unchanged v116.

v116 remains responsible for remuxing PD20..PD25, resetting MSC1 and its own
10 ms power settle. No MSC command/reset/start, CPM write, timer, CP0 Count,
NAND or filesystem path is added.

## Exact MMIO whitelist

| Access | Address | Purpose |
|---|---:|---|
| read | `0xb0000020` | CPM CLKGR0 bit 11 only |
| 16-bit write | `0xb0022000` | MSC1 STRPCL stop (`0x0001`) |
| read | `0xb0022004` | MSC1 STAT bit 8 poll only |
| 32-bit writes | `0xb0010368`, `0334`, `0358`, `0348` | PD20..PD25 input/no-pull/isolation |
| 32-bit writes | `0xb0010518`, `0514` | PF7 low then high |

The compiled review confirms exact order, widths and no more than 1,000,000
STAT reads. Timeout performs isolation/PF7-low and waits; it never powers the
card high or jumps.

## Layout and hashes

| Range | Content |
|---|---|
| `0x80001000..0x8000183b` | 2,108-byte v3 loader |
| `0x8000183c..0x80003fff` | zero padding |
| `0x80004000..0x80119053` | exact v116 |
| `0x80119054..0x80119fff` | zero padding |
| `0x8011a000..0x8011d193` | exact audited recovery hwstub |

```text
581043adb8c58957951ab27e1b641c8298fe5e5a1fbc03b2286f635f0b6c5c32  factory.x5
1db86c01009680a018316c8789ef225777bd850de263ba3dcc270716a75e238a  factory-bundle.dec.bin
8ddb9ebb651813316900c7310cf449707bac6f46a94b0fe5c46280e5738e0d23  factory-loader.elf
d0487f28eda0cf0443d09f09ecd9e40afc6758b79abdc85399f9485bb8637ffe  factory-loader.bin
fb53e7490543d88f2f93b50590281c1c63291bf9c1008b172756c7aa23d1fb3f  embedded v116
e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5  embedded recovery
```

`SHA256SUMS` covers all binaries, map/disassembly, source and v2→v3 patch.

## Offline acceptance

- MIPS32 little-endian O32 soft-float, entry `0x80001000`, one RX LOAD;
- no undefined symbols or relocations;
- host SHA-256 empty/`abc` vectors pass;
- encoded/decoded bundle roundtrip exact; zero padding and embedded bytes exact;
- independent compiled-code review accepted the corrected poll bound and MMIO
  order;
- no CP0 Count, CPM write, MSC command/FIFO/reset/start, DMA, PMIC, card-detect,
  NAND, flash, erase or program path.

## Cold test contract

Use only disposable TF1; TF2 must be physically absent. Root must contain only
this `factory.x5` plus ordinary unrelated media; it must not contain `x5.fw`,
`sys.bin`, `factory.x1`, `x3ii.bin` or `factory.tmp`. Verify exact host hash
after safe eject/reinsert.

From player cold/off, hold upper-left/Shortcuts while inserting USB. Require
Dev `0525:a4aa`, then only `ping`, `sdpower`, `sdstate`, `storage`, `sector0`
and `fs-info`; do not run `sdprobe`.

Pass requires `init=1 init_rc=0`, `blocks=122191872`, MSC1,
`MSCCDR=80000017`, valid FAT32 sector0 with `55aa`, `mounted=1`, exact
controlled recovery hash and normal subsequent stock boot after card removal.
No manual TF1 removal/reinsert is allowed before the verdict. Any missing
identity, timeout, repeated ACMD6 mismatch, bad capacity/sector0/mount or
recovery mismatch rejects v3.

## Live result

The disposable card's v2→v3 replacement was preflighted, copied through a
host-side temporary file, hashed, safely ejected/reinserted and hashed again.
It contained exact v3 `factory.x5` and no updater/alternate/temporary name;
TF2 was physically absent.

Two independent cold upper-left/Shortcuts X-Boot launches passed. The saved USB
setting selected Files, so both enumerated as `0525:a4af` rather than Dev.
That is expected selector behavior and provides stronger mounted-storage
evidence than a CDC identity.

First cold run:

- Windows saw `Rockbox <STORAGE_LABEL>`, 58.27 GiB, FAT32 label `TF1`,
  healthy MBR volume; its root contained `factory.x5` at 1,163,668 B with exact
  SHA-256 `581043adb8c58957951ab27e1b641c8298fe5e5a1fbc03b2286f635f0b6c5c32`.
- Read-only X5M2 snapshot: Files mode, exclusive storage enabled, LUN present,
  512-byte sectors and `122191872` blocks; BOT had completed CBW, TEST UNIT
  READY and READ CAPACITY(10) traffic without an error CSW.
- Vendor-controlled recovery returned hwstub 4.3/JZ4760B. All 12,692 bytes at
  `0x82000000` exactly matched audited SHA-256
  `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.

After that run, the user powered off, removed TF1 and confirmed normal stock
boot. Stock was then powered off and the same TF1 reinserted.

Second cold run again enumerated Files `0525:a4af`; independent X5M2 snapshot
again reported exclusive LUN present, 512-byte sectors and exactly
`122191872` blocks. Controlled recovery again returned hwstub 4.3/JZ4760B and
all 12,692 recovery bytes had the exact audited SHA.

No manual card removal/reinsertion was used during either v3 launch, no
`sdprobe` ran, and NAND was never accessed or modified.

## Residual risks

- This accepts autonomous launch, TF1 mount/Files and protected recovery only.
  TF2, dual-card behavior, codecs/soak and line-out retain their existing
  qualification status.
- Electrical rail discharge and the role of physical PB24 detect edge are not
  measured; v3 is evidence for this card/board, not a generic electrical proof.
- TF2 must remain absent for this factory experiment because PF7 is common.
- v3 is RAM-only and never installs anything; NAND persistence remains
  prohibited.
