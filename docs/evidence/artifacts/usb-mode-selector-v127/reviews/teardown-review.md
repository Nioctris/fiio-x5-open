## Review

- **Correct:** The original overwrite blocker is substantially addressed: alt1 stops PCM before claiming direct ownership (`firmware/usbstack/usb_audio.c:1277-1280`), ordinary frequency/start/stop operations reject work while owned (`firmware/target/mips/ingenic_jz47xx/pcm-jz4760.c:60-64,169-190`), and alt0 orders direct stop → release → PCM cleanup (`firmware/usbstack/usb_audio.c:1295-1300`).
- **Correct:** Packed S24 expansion, HS 30/36/42-byte cases, 288/336-byte groups, and the FS structural path are covered by the updated tests. The fresh build is current, MIPS soft-float, entry `0x80004000`, with no undefined or NAND-mutation symbols. Stored full verification ends in `PORT VERIFICATION PASSED`.

- **Blocker — High: stale DMA completion can escape to ordinary PCM during teardown.**  
  `fiiox5_pcm24_stop()` preserves pending `TT` while disabling `EN`, leaves DMA interrupt enable intact, and sets `pcm24_direct_active=false` before restoring interrupts (`pcm-jz4760.c:230-248`). The IRQ routes direct traffic only when `pcm24_direct_active`; otherwise a pending `TT` falls through to `play_dma_callback()` (`pcm-jz4760.c:152-165`). If an ordinary PCM request was suppressed while owned, its callback remains installed until the later `pcm_play_stop()` (`usb_audio.c:1296-1300`), so this window can reprogram the DMA through the unguarded internal `set_dma()`.  
  Teardown must mask the channel IRQ, halt/drain, clear stale `TT/HLT/AR/CT`, and prevent ordinary dispatch for the entire owned interval before release/PCM cleanup.

- **Blocker — High: ownership-dependent lock/unlock guards can corrupt `play_lock`.**  
  `sink_lock()` and `sink_unlock()` independently return according to the current ownership flag (`pcm-jz4760.c:269-295`). If ownership changes between a paired call—possible when a PCM operation is preempted by alt1/alt0—one side updates `play_lock` and the other does not. This can leave it permanently nonzero or underflow it, defeating subsequent DMA IRQ exclusion. Lock/unlock pairing should remain unconditional/balanced; ownership should suppress only hardware mutation. The structural test currently requires the unsafe pattern (`x5-research/test_usb_audio_direct24_lifecycle.py:36-39`).

- **Blocker — Medium: repeated SET_INTERFACE alt1 is not idempotent.**  
  Every alt1 request invokes `usb_audio_start_playback()` (`usb_audio.c:1327-1339`). When already active, this resets ring indices and arms another receive without first stopping direct DMA (`usb_audio.c:1234-1286`). Either ignore an unchanged alternate setting or perform a complete stop/restart transition.

- **Note — Medium:** `fiiox5_pcm24_start()` rejects misaligned sizes but does not check address alignment (`pcm-jz4760.c:211-215`). The current silence buffer is explicitly aligned and ring slots are suitably spaced, but the API does not fully satisfy the claimed malformed-buffer contract.
- **Process blocker:** `x5-research/BUILD_STATUS.md:34-70` still ends at v126. The stated update immediately before packaging remains mandatory.
- **Residual live risks:** Physical low-eight-bit I²S behavior, channel order, Windows FS operation, audible silence, and exact protected recovery remain unqualified until a safe RAM-only run.

## Verdict

- **Packaging: NO-GO**
- **Silent-first RAM launch: NO-GO**

The `intercom` supervisor extension was unavailable due the strict tool allowlist; no supervisor-dependent work is claimed.