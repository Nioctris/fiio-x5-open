# v139 OSS24-with-BCLK-stopped design

Design date: 2026-07-22; offline package and one authorized live run: 2026-07-23

Status: **narrowly accepted stopped-BCLK OSS register diagnostic; exhausted and
must not relaunch.**

## Single discriminator

After accepted v137 MCLK `/7` and v138 BCLK `/2` register stages, v139 may
change only the AIC output-sample-size field from OSS16 to OSS24 while MCLK is
`/7`, I2SDIV is `/2`, `STPBK` remains asserted, analog mute remains asserted,
and no BCLK/DMA/FIFO/UAC/audio path is active.

The candidate must:

1. Require two raw baseline samples: `CPPCR1=480900c5`,
   `I2SCDR=c000000e`, `I2SCR=00000010`, `I2SDIV=00000003`,
   `AIC_CR=010c4000` (OSS16, PACK16 clear, TDMS set), and empty TX FIFO.
2. Retain v138's bounded target PLL, MCLK `/7` and BCLK `/2` staging.
3. Change only `AIC_CR_OSS_MASK` to `AIC_CR_OSS(24)`; do not call a PACK16
   helper, start BCLK, enable replay/DMA, flush/write FIFO, change endpoint/UAC,
   or access storage/NAND.
4. Attest twice the quiescent target `AIC_CR=01240000` (OSS24, PACK16 clear,
   TDMS/replay clear), MCLK `/7`, STPBK, BCLK `/2`, and empty FIFO.
5. Restore only the OSS field to quiescent `AIC_CR=010c0000`, attest twice, then
   perform v138's BCLK restore, MCLK detach, PLL rollback and delayed TDMS/
   GPIO baseline restoration.
6. Leave every non-PASS path muted, externally clocked and BCLK-stopped until
   immediate protected-hwstub recovery.

A new record magic/schema must preserve target/restored raw AIC_CR and both
qualifications. AIC_CR must **not** be restored raw before stopped-core
restoration because that would reassert TDMS too early.

## Offline build result

Normal build: `build/usb-mode-selector-v139-oss24/`; matching bootloader build:
`build/usb-mode-selector-v139-oss24-bootloader/`.

```text
cc4e730ca529692ee73ef5031523efe03f836593cfcee0a9d6c213e5b29e992c  rockbox.elf
07b45809436505ec7cc6f3a77b15ac686b11f4bd48f0fa62c59a5dadd7063d8d  rockbox.x5
1e13da8767ae9e6ca64d5c78680399af19b0dada050184f167531a9550f2a581  rockbox.zip
6f3f5cdf01176194d67e8d734dd29c947c11c8e670c283264e0baf4d0c52f64b  bootloader.elf
406411cee3f859729917ec2b89675349dbced472a7b8e928286477a82bf5a131  bootloader.bin
```

The 1,153,128-byte image passed OSS24 preflight/decoder/model/structural/
compiled/parser tests and `PORT VERIFICATION PASSED`; entry/ABI/undefined/NAND
audits pass. Immutable package `artifacts/usb-mode-selector-v139-oss24/`
verifies 99/99 entries. Its one physical-reset RAM-only run then passed exact
preflight, one ARM/GO, strict O241 phase-34 PASS/error zero and full recovery;
see `x5-research/v139-oss24-live/README.md` (24/24 evidence manifest). Do not relaunch it.

## Exclusions

This cannot qualify a waveform, DAC, S24 transport, DMA, FIFO behavior, UAC,
audio playback, 192 kHz, or bit-perfectness. v128/v129 remain rejected, and
v137/v138/v139 are exhausted.
