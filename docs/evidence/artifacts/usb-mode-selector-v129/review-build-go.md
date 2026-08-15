## Review

- **Decision: GO for v129 build.** No blocking race, unsafe register write, rollback defect, USB-control semantic issue, or scope creep was found.
- **Correct:** `audiohw-fiio_x5.c:245-258` replaces v128’s 516 MHz/div21 clock with 172 MHz/div7/BCLK2 while retaining the exact calculated 191,964.286 Hz result.
- **Correct:** `system-jz4760.c:508-540` bounds both the new PLL lock poll and prior-PLL relock poll. It snapshots the previous CPPCR1 programming and restores all programmed fields; only dynamic `PLL1S` and lock-handshake `LOCK` bits are excluded.
- **Correct:** `usb_audio.c:1313-1324` claims ownership before changing the clock, but on failure releases ownership, clears playback state, returns before `usb_drv_recv_nonblocking()`, and therefore never arms OUT.
- **Correct:** `usb_audio.c:1391-1397` stalls failed SET_INTERFACE alt1 and leaves GET_INTERFACE state at alt0. This matches USB core behavior in `firmware/usbstack/usb_core.c:769-772`.
- **Correct:** Immutable-v128 source comparison showed no changes to descriptors, transport, microframe grouping, buffers, visualization, local rate capabilities, or DMA format. PID and host discovery consistently use `0525:a4ba`.
- **Blocker:** None for build.
- **Note (test robustness):** `x5-research/test_usb_audio_direct24_lifecycle.py:148-153` and `x5-research/verify-port.py:1371-1376` search for the prefix `REG_CPM_CPPCR1 = old_cppcr1`, which also matches a masked or otherwise extended expression. Before final offline attestation, tighten this to assert the complete intended rollback expression and permitted status-bit mask.
- **Residual risk:** The failure path resumes/unmutes after a bounded rollback attempt even if the prior PLL does not reassert `PLL1S`. This remains bounded and should not strand USB/UI, but only a forced-failure test or live telemetry can attest rollback behavior.
- **Required fixes before build:** None. A clean v129 build, full verifier, object/disassembly audit, and immutable packaging remain required before any hardware launch.