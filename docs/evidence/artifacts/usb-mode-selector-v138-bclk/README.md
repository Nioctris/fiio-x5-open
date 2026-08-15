# FiiO X5 v138 BCLK-divider-only diagnostic — offline package

Date: 2026-07-22

## Status

**Offline package candidate only. Not hardware-authorized and never launched.**

This is a RAM-only diagnostic proposal. It must not program, erase, format or
flash NAND. It must not be launched until a separate source/package review and
an explicit hardware authorization have been recorded.

## Single hypothesis and scope

v137 qualified only a register-level MCLK `/7` transition with BCLK stopped.
v138 inherits that staging and tests exactly one new register-level discriminator:
while `AIC_I2SCR.STPBK` stays asserted, it writes `AIC_I2SDIV` from the exact
baseline `/4` value `3` to `/2` value `1`, samples target state twice, restores
saved `/4`, then samples the restored divider twice before MCLK detachment, PLL
rollback, BCLK baseline restoration or GPIO restoration.

There is no waveform, analog, DAC, OSS, DMA, FIFO, UAC, storage, 192-kHz, or
bit-perfect claim. No audio stream is started. Any post-mutation non-PASS path
remains muted, external-clocked and BCLK-stopped for immediate protected
hwstub recovery.

## Exact payloads

```text
299c99050dfd3443fb2aa2a0028a1561d64b700fbe8bfee4b11a2e505a1b06ce  rockbox.elf
772c01ca53ee43c4585f164950990443ade56cc175aa644cf2cd2d294973e8ca  rockbox.bin
772c01ca53ee43c4585f164950990443ade56cc175aa644cf2cd2d294973e8ca  rockbox.x5
95a8f8e2e9737bd2268f116976fa38411308c62f008d7d1f2377db9c068c7dbf  rockbox.zip
1d2110d2d59c601fb11cbb9308199519d4d422e87c1fb2eb3002f5db01a96810  bootloader.elf
c7677acbe0b99b00804ddef00c4cd6ce1a5b95fa2f530008866ff6f139c22053  bootloader.bin
```

`rockbox.x5` is 1,151,912 bytes. ELF entry is `0x80004000`, ABI is MIPS32/o32
soft-float; no undefined or NAND-destructive symbols were found. The ZIP
contains the exact standalone image (`zip-member-audit.txt`).

## Offline verification

- BCLK preflight, record decoder, fault model, structural and compiled tests:
  passed.
- Full `verify-port.py`: `PORT VERIFICATION PASSED`.
- v137→v138 object comparison: only `pll172-diag-fiio-x5.o` and
  `debug-fiio_x5.o` differ. USB, PCM, audiohw and bootloader outputs are
  byte-identical.
- `source-current/` is a focused audited source snapshot of the full v137→v138
  delta and its direct diagnostic/host/verifier/test inputs, not a standalone
  whole-tree rebuild export; `source-v137-to-v138.patch` is the complete delta
  across that snapshot; `snapshot-scope.md` records this boundary.
  `bclk-contract.md` is the protocol contract.

Build logs retain inherited unused-function warnings in system/LCD code; no
v138 diagnostic compiler warning or build failure occurred.

## Live gate (not satisfied by this package)

Before any future one-shot run: independently review this package; obtain
explicit user authorization; physically reset into ROM; confirm both cards are
empty and analog outputs disconnected; park and fully compare the 12,692-byte
recovery hwstub at `0x82000000`; upload/read-compare every byte of `rockbox.x5`
at `0x80004000`; issue exactly one BCLK preflight, one ARM and one matching GO;
retrieve strict PASS or failure record; recover immediately and compare every
recovery byte. No retry or alternate command is allowed.
