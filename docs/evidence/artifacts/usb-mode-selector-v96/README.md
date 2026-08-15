# usb-mode-selector-v96

RAM-only FiiO X5 diagnostic candidate built on 2026-07-19. This image passed
the complete static port verifier and was loaded on the player once from the
parked hwstub.

## Single SD change from v95

- Remove the X5-specific `MSCCDR=0x8000001f` override.
- Keep `__cpm_select_msc_clk(1)`, which computes `0x80000017` from the live
  576 MHz PLL and restores the 24 MHz MSC parent.
- Keep `CLKRT=7`, `LPM=1`, GPIO routing, reset, polling, and response-FIFO
  ordering unchanged.
- Do not restore the removed cold-prime or duplicate CMD0/reset path.

The preserved standalone controller dump returned valid CMD8
(`0800/0001/01aa`) and CMD55 (`3700/0001/0120`) responses at
`MSCCDR=0x80000017`, `CLKRT=7` (187.5 kHz). v95 returned zero response words
with the same `STAT=0x4940` and `IREG=0x2084` at `0x8000001f`, `CLKRT=7`
(140.625 kHz). v96 is the minimal experiment that discriminates those clock
states without changing any other command-path variable.

The intended live test is read-only: confirm `MSCCDR`, capture CMD8/CMD55
`STAT/IREG/RES`, inspect mount state and sector zero, then return to hwstub. No
NAND write/erase entry point is linked and no card-sector write is requested.

## First launch status

The ELF uploaded and verified completely, then execution jumped to
`0x80004000`. The device did not subsequently enumerate as Dev or hwstub on
either Windows or WSL. The webcam was no longer aimed at the player, so this
attempt cannot distinguish a later SD-init stall/panic from an unrelated USB
startup failure. No SD conclusion is recorded from this launch. Recover to USB
ROM/hwstub and read the preserved trace before changing another variable.

## Verification

The application and ZIP built successfully. `x5-research/verify-port.py`
reported `PORT VERIFICATION PASSED`, including exact embedded-image matching,
no undefined symbols, and no NAND write/erase exports.

## Hashes

```text
b5b7e397f1e1341d578632f5db3f70c19266974d91419b65da537e27b5ea27ff  rockbox.elf
8ce992bde3ff561baa5d4033a489c360de0238569e705e4b39d17d5a173c5790  rockbox.x5
1eda582b1113035ab0b828a0152a6280514d5c405a11fef1b70ff9f0613a205a  rockbox.zip
```
