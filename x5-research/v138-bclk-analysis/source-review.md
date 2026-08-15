# v138 static source/ELF review

Date: 2026-07-22

**Result: pass for offline scope only; no hardware authorization.**

- The only new target MMIO writes are `REG_AIC_I2SDIV=1` at final ELF
  `0x800908c0` and saved-divider restore at `0x800909a4`. Both occur with
  MCLK `/7` and `I2SCR=00001010` (STPBK asserted).
- The restore `/4` write is read twice before MCLK detach, raw PLL rollback,
  baseline STPBK restore or GPIO restoration. A target/restore mismatch stays
  muted, external-clocked and BCLK-stopped; it does not retry a divider write.
- Fail-silent path mutes PA25/PB12, clears replay/TDMS, asserts STPBK, selects
  external I2S and strobes CE. It does not start BCLK or touch AIC_DR, OSS, DMA,
  FIFO, endpoint, UAC, storage or NAND.
- `B172` v1 record is exactly 256 bytes at `0xa1fff000`; host protocol requires
  target `/2`, restored `/4`, packed two-sample qualification `0x3f3f`, exact
  four-register raw baseline/final state, target/rollback fresh locks, matching
  USB generation and checksum.
- Compiled object delta v137→v138 is limited to
  `pll172-diag-fiio-x5.o` and `debug-fiio_x5.o`; USB, PCM, audiohw and
  bootloader objects are byte-identical.
- The fault model explicitly covers divider target/restore mismatch, reset at
  both divider boundaries, MCLK-detach mismatch and rollback timeout, all
  requiring fail-silent without BCLK/GPIO restoration.

Residual risks are unchanged physical unknowns: MCLK/BCLK waveform, analog
mute behavior, CPM/MMIO wedge recovery, AIC/DMA/UAC/audio and 192 kHz. The
candidate is immutably packaged at `artifacts/usb-mode-selector-v138-bclk/`.
Its one separately authorized RAM-only run is documented and narrowly accepted
in `x5-research/v138-bclk-live/`; v138 is now exhausted and must not relaunch.
