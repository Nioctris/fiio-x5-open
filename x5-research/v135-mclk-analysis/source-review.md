# v135 static source/disassembly review

Date: 2026-07-22  
Method: independent read-only review of the current source and
`build/usb-mode-selector-v135-mclk/rockbox.elf`; no device command or file
mutation was requested from reviewers.

## Result

**No remaining static blocker found.** The v134 finding was specifically
rechecked:

1. `pll172_restore_core_stopped()` asserts I2SCR.STPBK before restoring saved
   I2SCDR and applying CPCCR.CE.
2. `pll172_state_matches(false, true)` validates that stopped-core state before
   any baseline STPBK change.
3. `pll172_restore_bclk_baseline()` restores and immediately reads the saved
   I2SCR value.
4. A second `pll172_state_matches(false, false)` completes before
   `pll172_restore_gpio()` changes PA25/PB12.
5. Any failure passes through `pll172_fail_silent()`, which reasserts GPIO
   mutes/STPBK, detaches I2S from PLL and strobes CE.

The linked ELF order was also checked: MCLK CDR write at `0x800904c0`, source
detach at `0x8009057c`, rollback write at `0x800905dc`, stopped-core check at
`0x8009079c`, baseline STPBK write/readback at `0x80090858/0x8009085c`, then
GPIO restoration at `0x800908ac` and `0x800908cc`.

No diagnostic store to AIC `I2SDIV` (`0xb0020030`) or DMAC (`0xb342xxxx`) was
found; no FIFO, UAC stream or endpoint/data path was added. The one intentional
experimental CDR value is `0xc0000006` with STPBK read back as set.

## Residual risk

This is static evidence only. It does not establish physical MCLK/BCLK waveform
behavior, PLL/CPM forward progress after the raw write, analog output state, or
recovery under a CPU/MMIO wedge. Those remain gates for any separately approved,
one-shot RAM-only run.
