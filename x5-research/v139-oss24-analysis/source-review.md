# v139 OSS24 source/ELF review

Date: 2026-07-23

**Offline verdict: pass for packaging review only; no hardware authorization.**

- Baseline requires exact `CPPCR1=480900c5`, `I2SCDR=c000000e`,
  `I2SCR=00000010`, `I2SDIV=3`, `AIC_CR=010c4000` (OSS16/PACK16 clear) and
  empty TX FIFO.
- After reviewed MCLK `/7`, stopped-BCLK `/2` staging, the only new format
  writes mask `AIC_CR_OSS_MASK` to OSS24 (`01240000`) and then restore only the
  saved OSS bits to quiescent OSS16 (`010c0000`). Raw AIC_CR is deliberately
  not restored early, so TDMS cannot reopen before stopped-core restoration.
- Both target and restore require two samples of MCLK, STPBK, divider, raw
  AIC_CR, PACK16-clear and empty FIFO. The retained 68-word/272-byte `O241`
  record carries target/restored AIC_CR and packed qualification `0x3f3f3f3f`.
- Non-PASS/reset paths retain mute, replay/TDMS clear, STPBK and external I2S;
  they do not reopen BCLK/GPIO. DMA, FIFO data access/flush, replay enable,
  PACK16 mutation, USB audio/UAC, storage and NAND paths are absent.
- Independent review found no critical source/ELF blocker. Normal/bootloader
  build, focused tests, compiled Serial-only Dev test and full verifier pass.

This is software-attested register evidence only. It cannot establish a
waveform, DAC/audio, S24 transport, DMA, UAC, 192-kHz or bit-perfect result.
