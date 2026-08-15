# v137 static source/disassembly review

Date: 2026-07-22

**Result: pass for offline scope; hardware remains untested.**

- Target-timeout and fresh-lock ambiguity branches now share the compiled
  `pll172_fail_silent()` tail after stopped-core restoration. The ELF shows
  timeout/ambiguity paths at `0x80090998` / `0x800909a8..c0` reach the helper
  call at `0x80090838`; v136 bypassed it.
- The helper mutes PA25/PB12, clears AIC replay/TDMS, sets STPBK, switches I2S
  external and strobes CE. This covers every post-mutation non-PASS result.
- BCLK sequence remains: STPBK (`0x800907c0`), saved I2SCDR (`0x800907d0`),
  CE, stopped-core check (`0x80090800`), baseline STPBK readback
  (`0x800908a4..c4`), full baseline check (`0x800908ec`), then GPIO restore.
- The v136 command whitelist remains compiled before sync/filesystem dispatch.
  v137 changes only the diagnostic object; debug, USB, PCM and audio objects
  remain byte-identical to v136.

Residual risks are physical only: waveform, CPM/MMIO forward progress, analog
mute behavior and wedge recovery have not been tested.
