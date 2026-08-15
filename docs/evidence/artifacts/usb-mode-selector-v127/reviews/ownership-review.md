## Review

### Blockers

- **High — PCM/DMA ownership is not exclusive.**  
  `usb_audio_start_playback()` calls `pcm_play_stop()` only once (`firmware/usbstack/usb_audio.c:1277-1279`), then the 24-bit path programs DMA directly without registering ownership with PCM core (`firmware/target/mips/ingenic_jz47xx/pcm-jz4760.c:189-202`). PCM therefore still considers playback stopped and may restart the ordinary mixer through `pcm_play_data()` (`firmware/pcm_mixer.c:265-285`, `firmware/pcm.c:355-372`).  
  This is reachable through software keyclick/beep (`apps/beep.c:67-101`) or after leaving the DAC dashboard while DAC mode remains active (`apps/fiiox5_usb_ui.c:729-799`). The normal sink would then overwrite the same DMA channel using the 16-bit path (`pcm-jz4760.c:175-185`) while `pcm24_direct_active` remains true. Consequences include mixed ownership, wrong OSS/DMA-width pairing, noise, and stale PCM state after alt0.  
  **Required:** serialize direct ownership with PCM/mixer state for the entire alt1 lifetime, reject or suppress ordinary sink starts while owned, and atomically restore PCM state on alt0/disconnect. Add a regression exercising mixer/beep start during direct prebuffer and active DMA.

- **Process blocker — v127 is absent from the mandatory build ledger.**  
  `x5-research/BUILD_STATUS.md:34-70` ends at v126 despite a completed `build/usb-mode-selector-v127/`. The repository instructions require every created build, including rejected/offline candidates, to be recorded before packaging.

### Correct

- The S24 expansion preserves each packed sample in the low 24 bits and maintains interleaved sample order (`firmware/usbstack/usb_audio_s24.h:9-20`).
- DMA uses physical `AIC_DR`, one 32-bit transfer per expanded sample, `SWDH32/DWDH32`, and 32-bit units (`pcm-jz4760.c:63-76`).
- Start selects `OSS24`, `PACK16=0`; stop halts DMA, boundedly drains, disables replay, flushes, restores `OSS16/PACK16=0`, and disables the channel clock (`pcm-jz4760.c:189-223`).
- Underflow emits exactly 96 zero words, one stereo 48-kHz millisecond, and waits for 48 entries before resuming (`usb_audio.c:1205-1230`, `2027-2041`).
- Ring slots are safely oversized: maximum expanded HS group is 448 bytes versus a 4096-byte slot.
- Compiled descriptors passed exact S24/UAC2 checks: subslot 3/24-bit, HS 42/interval 1, FS 294/interval 1, and 336-byte HS group allocation.
- Build is current, entry is `0x80004000`, ABI is MIPS soft-float, and the ELF has no undefined symbols. Stored full verifier reports `PORT VERIFICATION PASSED`.

### Notes

- **Medium — DAC level meters remain permanently zero for S24.** Peak extraction is excluded under direct24 (`usb_audio.c:2205-2223`), while the dashboard still renders those values (`apps/fiiox5_usb_ui.c:802-815`).
- **Test gap:** the microframe test still models v125’s 16-bit `48/52-byte`, capacity-416 cases (`x5-research/test_usb_audio_microframe_state.py:42-85`). It does not exercise v127’s legal 30/36/42-byte packets, 336-byte capacity, FS 294 path, direct DMA lifecycle, underflow recovery, competing mixer ownership, or stale TT/HLT/AR teardown.
- Hardware cannot yet attest that low eight bits reach I²S, physical L/R order, Windows FS behavior, or silent recovery. Those remain legitimate live risks after the ownership fix.
- The supervisor communication extension was unavailable because `intercom` was not present in the strict tool allowlist; no supervisor-dependent work is claimed.

## Verdict

- **Packaging: NO-GO**
- **Live silent-first probe: NO-GO**

Resolve the PCM ownership race, add lifecycle/competition coverage, rebuild and rerun verification, then update `BUILD_STATUS.md` before packaging.