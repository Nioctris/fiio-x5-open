# FiiO X5 v139 — stopped-BCLK OSS24 diagnostic

## Status

**Offline package candidate only. Do not launch.** No hardware authorization is
included in this package. The player remains parked in recovery hwstub.

v139 is the successor to accepted/exhausted v137 (MCLK) and v138 (BCLK-divider)
and changes only one additional register field while the v138 safety staging is
retained:

```text
baseline: CPPCR1=480900c5 I2SCDR=c000000e I2SCR=00000010 I2SDIV=3
          AIC_CR=010c4000 (OSS16, PACK16 clear, TDMS set), TX FIFO empty
staged:   MCLK /7, external I2S, replay/TDMS off, STPBK asserted, BCLK /2
change:   AIC_CR.OSS 16 -> 24 -> 16 only
```

The target quiescent AIC_CR is `01240000`; restored quiescent AIC_CR is
`010c0000`. The OSS bits are masked on both writes. In particular, v139 does
not raw-restore saved AIC_CR before the existing stopped-core restoration,
which is the only code permitted to restore TDMS/BCLK-facing state later.

## Build outputs

| File | SHA-256 | Notes |
|---|---|---|
| `rockbox.elf` | `cc4e730ca529692ee73ef5031523efe03f836593cfcee0a9d6c213e5b29e992c` | normal ELF |
| `rockbox.bin` / `rockbox.x5` | `07b45809436505ec7cc6f3a77b15ac686b11f4bd48f0fa62c59a5dadd7063d8d` | 1,153,128 bytes |
| `rockbox.zip` | `1e13da8767ae9e6ca64d5c78680399af19b0dada050184f167531a9550f2a581` | ZIP member matches standalone x5 |
| `bootloader.elf` | `6f3f5cdf01176194d67e8d734dd29c947c11c8e670c283264e0baf4d0c52f64b` | matching bootloader |
| `bootloader.bin` | `406411cee3f859729917ec2b89675349dbced472a7b8e928286477a82bf5a131` | matching bootloader |

The normal ELF entry is `0x80004000`, MIPS32/o32 soft-float. Undefined-symbol
and destructive-NAND symbol audits are empty.

## Evidence contract

- Retained record: `O241`, version 1, 68 words / 272 bytes at physical
  `0x81fff000` (uncached `0xa1fff000`).
- A terminal PASS must be phase 34, error zero, checksum-valid, and carry exact
  two-sample target + restore qualification `0x3f3f3f3f`.
- Host retrieval must require exact target AIC_CR `01240000`, restored AIC_CR
  `010c0000`, final baseline `010c4000`, PACK16 clear, FIFO empty, USB
  generation unchanged, and normal worker-final registers.
- Any non-PASS after mutation remains fail-silent: PA25/PB12 muted,
  replay/TDMS clear, STPBK asserted, external I2S selected; it must recover
  immediately rather than reopen BCLK/GPIO.

## Offline verification

Passed:

- OSS24 preflight, record decoder, fault model and structural tests;
- shared PLL record parser test;
- linked compiled serial-only/OSS-mask policy test;
- full `verify-port.py` (`PORT VERIFICATION PASSED`);
- `make -q`, entry/ABI/undefined/NAND audits, ZIP-member equality;
- source/ELF safety review.

The v138→v139 normal object comparison has two intentional diagnostic changes:
`pll172-diag-fiio-x5.o` and `debug-fiio_x5.o`. Four additional objects differ
only because the generated Rockbox revision date changed from `260722` to
`260723`: `version.o`, `panic.o`, `system-mips.o`, and `time_menu.o`. USB,
PCM and audiohw critical objects are byte-identical; see
`v138-v139-object-equivalence.log`.

## Explicit exclusions

This package does **not** qualify electrical BCLK/MCLK waveforms, analog mute,
DAC/audio, OSS data transfer, AIC/DMA/FIFO use, UAC, 192 kHz, storage, or
bit-perfect behavior. It does not write/erase/program/format NAND and must
remain RAM-only if a separately authorized future experiment uses it.

## Provenance

`source-current/` is a focused snapshot reconstructed from the immutable v138
source snapshot and then overlaid with every v139-relevant current source,
tool, test and ledger file. It is intentionally not a whole-tree export.
`source-v138-to-v139.patch` is the complete patch against that v138 snapshot.
No historical artifact is modified by this staging package.
