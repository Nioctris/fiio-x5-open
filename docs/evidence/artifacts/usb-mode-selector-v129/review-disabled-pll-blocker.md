## Review

### Verdicts

- **Offline packaging: NO-GO**
- **Tightly controlled RAM-only digital-zero launch: NO-GO**

### Blocker

- **High — disabled-PLL rollback violates fail-silent contract.**  
  `pll1_init_bounded()` reports success through `previous_restored` when the previous PLL was disabled, without observing a lock:
  - `firmware/target/mips/ingenic_jz47xx/system-jz4760.c:533-548`

  The caller interprets that flag as “previous PLL relocked” and restarts bitclock/unmutes:
  - `firmware/target/mips/ingenic_jz47xx/fiio_x5/audiohw-fiio-x5.c:231-238`

  Thus the old-disabled path can unmute despite no relock, contradicting the stated fail-silent contract. The compiled path confirms this behavior at `pll1_init_bounded+0x80` and `fiiox5_pcm24_set_frequency+0x50..0x70`. Fix the flag semantics or return a richer rollback state, then rebuild and reverify.

### Correct

- Both new-lock and enabled-old-PLL rollback loops are finite. The unsigned `remaining-- != 0` loops perform exactly the requested number of polls; zero performs none despite wrapping afterward because the value is reset or discarded. Confirmed in `build/usb-mode-selector-v129/system-jz4760.dis:552-621`.
- Rollback preserves programmable CPPCR1 fields while masking `CPPCR1_PLL1S` status and `CPPCR1_LOCK`, then polls only `CPPCR1_PLL1S`: `system-jz4760.c:511-549`.
- The sole current caller passes a valid stack `bool` pointer at `audiohw-fiio-x5.c:224-229`; there is no current bad-pointer path.
- Clock failure releases direct ownership, clears `usb_audio_playing`, returns failure, keeps alternate zero, and does not arm isochronous OUT: `firmware/usbstack/usb_audio.c:1313-1332,1391-1397`. Linked disassembly confirms OUT arming occurs only after clock success.
- Successful teardown still stops direct DMA, restores the ordinary 48-kHz clock before release, clears suppressed PCM state, and remains outside IRQ-disabled DMA teardown: `usb_audio.c:1335-1355`.
- PID is fresh `0525:a4ba`: `firmware/export/config/fiiox5.h:149`.
- DMA and UI objects are byte-identical to v128; microframe helper source is identical. Compiled descriptor, lifecycle, S24, prebuffer, microframe, and X5 Link tests passed.
- Full verifier log ends `PORT VERIFICATION PASSED`; ELF entry is `0x80004000`, soft-float, with empty undefined-symbol and NAND-mutation reports.

### Notes / residual risks

- The 48-kHz stop restoration still uses the existing unbounded `pll1_init()` through `pcm1792_target_apply_clock()`: `audiohw-fiio-x5.c:162-176,262-266`. This is the repeatedly validated 86-MHz baseline, but remains an unbounded residual risk.
- `pll1_init_bounded()` unconditionally dereferences `previous_restored` at `system-jz4760.c:515`; safe for the sole caller, but not null-tolerant.
- Hardware has not yet demonstrated that the new 172-MHz tuple locks; v128’s root cause remains a hypothesis.
- Packaging must capture `system-jz4760.c`, which was not present in v128’s `source-current/` subset.
- Supervisor/intercom communication was unavailable because the requested extension tool is absent from the strict allowlist; no tool-dependent coordination is claimed.