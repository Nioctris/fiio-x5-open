# v136 static source/disassembly review

Date: 2026-07-22

**Result: pass for the requested offline scope; no hardware claim.**

- BCLK ordering remains correct: STPBK set, saved I2SCDR/CE restore,
  stopped-core readback, baseline STPBK write/readback, full baseline check,
  then GPIO restoration. Linked ELF sequence: `0x800907c0`, `0x800907d0`,
  `0x80090800`, `0x800908a4..0x800908c4`, `0x800908ec`, `0x8009090c`.
- `mclk172_command_allowed()` in `debug-fiio_x5.c` admits only `ping`, `help`,
  `hwstub`, and the `mclk172-` prefix. It executes before sync/filesystem
  routing. In the ELF the rejection response occurs before sync dispatch;
  compiled help lists only the whitelist.
- The v136 diagnostic object equals v135 exactly. Of 616 compared common
  objects, only `debug-fiio_x5.o` differs. No AIC I2SDIV, DMAC, FIFO or UAC
  mutation was added; Serial-only Dev remains the compiled policy.

Residual risks are physical only: MCLK/BCLK waveform, CPM forward progress,
analog mute behavior and a hardware wedge cannot be established offline.
