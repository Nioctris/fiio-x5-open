# FiiO X5 v140 — BCLK-on/BCLK-stop OSS24 diagnostic

## Status

**Immutable offline package only. It is unlaunched and not hardware-authorized.**
This package does not authorize player, USB, card, storage or NAND access.
Any future use must remain RAM-only and require separate explicit one-shot
physical-reset authorization after the required live gate is reviewed.

## Single scoped transition

v140 inherits v137's bounded PLL172 MCLK `/7`, v138's stopped-BCLK divider
`/2`, and v139's stopped-BCLK OSS24 staging. With PA25/PB12 mute asserted,
external I2S selected, `AIC_CR=01240000` (OSS24/PACK16 clear), TX FIFO empty,
AIC-TX DMA inactive and `ERPL|TDMS=0`, it changes only:

```text
AIC_I2SCR.STPBK: 00001010 -> 00000010 -> 00001010
                  BCLK open    BCLK stopped
```

The worker records two samples separated by 100 us in each state, then uses the
inherited stopped-core OSS16/divider/MCLK/PLL restoration. It performs no
TDMS/replay/DMA/FIFO/PACK16/pinmux write/UAC/storage/NAND mutation. Every
non-PASS path reasserts mute, clears replay/TDMS, asserts STPBK and selects
external I2S for immediate protected-hwstub recovery.

This can establish only software-attested register gating. It makes **no**
claim about physical BCLK/MCLK/LRCLK waveform, analog mute, DAC/audio, SDATA,
DMA/FIFO transfer, UAC, storage, 192-kHz playback or bit-perfectness.

## B241 attestation contract

- Protocol family: Dev-only `bclkon241-*`; whitelist is only `ping`, `help`,
  `hwstub` and that family.
- Record: B241 v1 (`0x42323431`), exactly 80 words / 320 bytes at retained
  uncached address `0xa1fff000`; terminal phase 42.
- Baseline is exactly `480900c5/c000000e/00000010/00000003/010c4000` for
  `CPPCR1/I2SCDR/I2SCR/I2SDIV/AIC_CR`, FIFO empty, inactive AIC-TX DMA and no
  pending AIC-TX DMA IPR.
- Read-only pinmux snapshot for PD12/PD13/PE5/PE7 is `000002cd` before and
  after; v140 writes no pinmux register.
- Command and host-line framing remove CR/LF transport terminators only.
  Trailing spaces/tabs are retained and rejected. Each record chunk must have
  the exact decimal offset and one-space-separated fixed-width 8-hex words;
  signs, prefixes, short words and noncanonical whitespace reject.

## Exact payloads

```text
8cb11dc0d5e72530b3a54108ebd4f4470802bb0d6f1d7202a2c79b02c900eeaf  rockbox.elf
b13b35e60c2755206985fa1bb4bd9740c9b12800004be7e6fb665281c8407964  rockbox.bin
b13b35e60c2755206985fa1bb4bd9740c9b12800004be7e6fb665281c8407964  rockbox.x5
959ec23121df783243e1c1b58f8753d6c9e58ee021ee337be9b98f75652a5d2e  rockbox.zip
6f3f5cdf01176194d67e8d734dd29c947c11c8e670c283264e0baf4d0c52f64b  bootloader.elf
406411cee3f859729917ec2b89675349dbced472a7b8e928286477a82bf5a131  bootloader.bin
```

`rockbox.x5` is 1,154,344 bytes. The normal ELF entry is `0x80004000` and ABI
is MIPS32/o32 soft-float. See the retained audit logs for ZIP equality,
undefined/NAND scans, target-specific freshness, verifier and focused tests.

## Provenance

`source-current/` starts from immutable v139's focused source snapshot and
adds exactly the v140 diagnostic, parser-boundary, host/tool, test, analysis
and ledger/doc paths listed in `snapshot-scope.md`. Its full focused delta is
`source-v139-to-v140.patch`; application and byte-for-byte reconstruction logs
are retained. The snapshot deliberately is not a whole-tree export and retains
the truthful pre-publication state that v140 was un-packaged.
