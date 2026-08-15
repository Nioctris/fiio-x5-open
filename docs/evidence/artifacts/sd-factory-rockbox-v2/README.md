# X5 SD factory Rockbox v2

Date: 2026-07-20

Status: **rejected for autonomous storage; boot/recovery remain exact**.

## Single hypothesis

X-Boot powers TF1 through PF7 while reading `factory.x5`, then explicitly
writes mask `0x80` to GPIOF `PXDATC` (`0xb0010518`) immediately after closing
the file and before XOR/jump. v1 left the card rail low during all three long
SHA/copy passes; embedded v116 raised it only 10 ms before SD initialization.
v1 booted and recovered exactly but failed TF1 init at ACMD6 with response
header mismatch.

v2 makes exactly one hardware change relative to immutable v1:

```c
*(volatile uint32_t *)0xb0010514u = 0x00000080u;
```

This atomic GPIOF `PXDATS` write occurs immediately after interrupts are
disabled and before the first hash. It reverses X-Boot's exact PF7 clear and
uses the complete verification interval as card power-stabilization time.
There is no low pulse, controller/clock/pinmux change, Rockbox change or NAND
operation.

## Static evidence

Stock X-Boot:

```text
0x82012778  close factory file
0x82012780  call X5 power-off helper
0x82000074  sw 0x80 -> 0xb0010518 (GPIOF PXDATC, PF7 low)
0x82012788  begin XOR decode
0x82012810  jalr 0x80001000
```

v2 loader disassembly:

```text
8000102c: 3c02b001  lui v0,0xb001
80001030: 24030080  li  v1,128
80001040: ac430514  sw  v1,1300(v0)  # 0xb0010514
8000104c: ...        first verify_sha256 call
```

`source-v1-to-v2.patch` is the complete source difference from v1: two
constants, one explanatory comment and this one volatile store.

## Layout and hashes

The bundle size and embedded payload addresses are unchanged:

| Range | Content |
|---|---|
| `0x80001000..0x8000179b` | 1,948-byte v2 factory loader |
| `0x8000179c..0x80003fff` | zero padding |
| `0x80004000..0x80119053` | exact v116 |
| `0x80119054..0x80119fff` | zero padding |
| `0x8011a000..0x8011d193` | exact audited recovery hwstub |

Primary hashes:

```text
f23ba572dc3f2a8890a3980722dd0b03141b025caa035da83917a852a5c72fcd  factory.x5
08a0e4f03438dca9401c3a5dcf5b117274b9740de9a26e772f367210203b930e  factory-bundle.dec.bin
a3556730514142ad18187368ae7634b06eb20fb705fe51c02555bdb73855f606  factory-loader.elf
3572e9d8da0b73def97c02e4683f88d90bcff95fed1353e933ea6c23af1a0081  factory-loader.bin
```

Embedded immutable inputs remain:

```text
fb53e7490543d88f2f93b50590281c1c63291bf9c1008b172756c7aa23d1fb3f  v116 rockbox.x5
e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5  recovery hwstub
```

`SHA256SUMS` covers all packaged binaries, disassembly/map, patch and source.

## Offline verification

- MIPS32 little-endian O32, soft-float, entry `0x80001000`;
- one RX LOAD segment, file/memory size `0x79c`;
- no undefined symbols or relocations;
- host SHA-256 empty/`abc` vectors passed;
- encode/decode roundtrip is byte-exact;
- bundle offsets and every embedded v116/recovery byte compare exactly;
- both padding regions contain only zeroes;
- disassembly contains the one expected PF7-high MMIO target/value before SHA;
- no PF7 clear, MSC, clock, pinmux, NAND, flash, erase or program addition.

Independent audit and oracle arbitration rejected a redundant PF7-low proposal
because X-Boot already performs that operation. Both support this isolated
early-high test; if it repeats the v1 failure, stop rather than adding a second
change.

## RAM-only regression result

The decoded bundle was uploaded through accepted hwstub at `0x80001000`; every
one of 1,163,668 bytes was read back before execution. v116 enumerated Dev
`0525:a4aa` and returned `PONG`. Controlled recovery returned `fee1:dead`; all
12,692 recovery bytes copied by v2 matched the audited hwstub exactly, SHA-256
`e302fe3e...0b09d5`.

This checks SHA/copy/cache/boot/recovery regression only. PF7 was already high,
so it does not accept the cold hypothesis.

## Cold SD result

The same disposable FAT32 TF1 card was changed from v1 to v2 by verified
host-side temporary-copy/rename. Exact final size/hash and absence of updater,
alternate and temporary names passed again after safe eject/reinsert. TF2 was
empty.

Cold upper-left/Shortcuts launch produced Dev `0525:a4aa` and `PONG`, but v2
reproduced v1's failure exactly:

```text
SDSTATE d=0 msc=1 det=1 init=0 init_rc=19 cmd=6 cmd_rc=19
         blocks=498432 stat=00000040 ireg=00002000 cmdat=00000001
         clkrt=0 arg=00000002 msccdr=80000017 ... resp=a5a5a5a5a5
STORAGE d0=1 d1=0 root= mounted=
SECTOR0 rc=-1 sig=0000 ...
SYNC version=1 mounted=0 root=- ...
```

Thus early PF7 high alone is falsified. It did not reset the card state left by
X-Boot.

With v116 still running and no filesystem mounted, the user physically removed
TF1, waited three seconds and reinserted it. The normal hotplug path then passed
without any firmware or host payload change:

```text
SDSTATE d=0 msc=1 det=1 init=1 init_rc=0 cmd=17 cmd_rc=0
         blocks=122191872 msccdr=80000017 ...
STORAGE d0=1 d1=0 root=/<microSD0>/ mounted=<microSD0>(v0,d0,p0)
SECTOR0 rc=0 sig=55aa bps=512 spc=64 reserved=34 fats=2 fat32=14913
SYNC version=1 mounted=1 root=/ ...
```

This isolates the remaining requirement: a genuine card reset/contact-isolation
equivalent is needed before Rockbox init. Merely extending PF7-high settle time
is insufficient.

Controlled recovery after hotplug returned `fee1:dead`; all 12,692 bytes still
matched the audited recovery SHA exactly.

## Residual risks and next boundary

- v2 must not be used as autonomous storage despite exact boot/recovery.
- PF7 powers both slots; TF2 remained empty.
- A future candidate needs independent review of a bounded TF1 isolation/power
  reset sequence. Do not silently add it to this immutable artifact.
- Controller-gate, pinmux and power changes must not be combined without a
  single explicit reset contract and offline MMIO audit.
- NAND installation remains prohibited.
