## Review

### Verdict

**NO-GO for the literal descriptor-only v122 plan.** Changing only HS `bInterval` from 4 to 1 would reduce the packet-indexed audio ring from 128 ms to 16 ms, shorter than one 42.7–46.4 ms mixer frame. A revised v122 remains feasible if the ring timebase, speed-specific packet sizes, telemetry, and tests are treated as necessary support for the single scheduling hypothesis.

### Correct

- v121 has direct live evidence for healthy `usbaudio2`, 16-bit/48-kHz playback, 5,500,992 bytes with zero reported transport errors, and exact recovery (`x5-research/v121-uac2-live/README.md:41-64`).
- The current UAC2 topology already preserves the requested scope: adaptive OUT, no feedback endpoint, fixed gain, four rates, HID/X5 Link (`firmware/export/config/fiiox5.h:95-101,121-134`).
- `usb_audio_get_config_descriptor()` correctly distinguishes current and OTHER_SPEED descriptors through its `max_packet_size` argument (`firmware/usbstack/usb_core.c:815-845`, `firmware/usbstack/usb_audio.c:1061-1067`).
- No endpoint-number expansion is needed. Audio uses one isochronous OUT direction, HID uses interrupt IN, and the JZ driver supports independent directions (`firmware/usbstack/usb_audio.c:528-539`, `firmware/target/mips/ingenic_jz47xx/usb-jz4760.c:297-305,342-350`). `USB_NUM_ENDPOINTS=3` remains sufficient.

### Blockers

1. **Blocker — packet-indexed ring becomes shorter than one mixer service period.**  
   `firmware/usbstack/usb_audio.c:576-583` provides 128 packet slots and starts after 16 packets. At HS `bInterval=1`, those become only 16 ms and 2 ms respectively. JZ4760 mixer frames are 2,048 samples (`firmware/export/pcm_mixer.h:34-37`) and span:
   - 46.44 ms at 44.1/88.2 kHz;
   - 42.67 ms at 48/96 kHz.

   The mixer consumes USB ring entries while producing those frames (`firmware/pcm_mixer.c:144-250,327-335`). At least 342–372 microframe packets can arrive per mixer frame, so a 128-entry ring will overwrite data before the next consumption cycle.

   **Minimal viable correction:** target-gate 1,024 packet slots and a 128-packet HS prebuffer, preserving v121’s approximate 128-ms capacity and 16-ms startup time. This costs roughly 4 MiB because each DSP slot is currently 4,096 bytes. A more efficient eight-microframe coalescer is architecturally better but substantially broader.

2. **Blocker for attested acceptance — current telemetry cannot prove zero microframe loss.**  
   `frames_dropped` compares only the 11-bit millisecond frame number (`firmware/usbstack/usb_audio.c:1961-1968`); the target API explicitly discards microframe identity (`firmware/export/usb_drv.h:120-126`, `usb-jz4760.c:1738-1742`). Missing one of eight packets inside a frame is invisible. Underflow and overflow are current-state booleans rather than cumulative event counters (`usb_audio.c:1087-1098,1883-1887`).

   Acceptance therefore requires either cumulative packet/error/underflow counters or an exact comparison of USBPcap packet count/bytes against retained device endpoint counters and audio bytes. A zero in the existing `audio` response alone is insufficient.

### High findings

- **Speed-specific packet contract is required.** At 96 kHz stereo 16-bit:
  - nominal HS maximum: 48 bytes per 125 µs;
  - nominal FS maximum: 384 bytes per 1 ms;
  - retaining v121’s one-extra-stereo-frame Windows tolerance gives **HS 52 bytes (`0x0034`)** and **FS 388 bytes (`0x0184`)**.

  Lower-rate Windows-safe maxima are HS 28/28/52/52 and FS 184/196/360/388 bytes for 44.1/48/88.2/96 kHz. One common endpoint descriptor therefore needs 52 bytes at HS and 388 bytes at FS. High-bandwidth multiplier bits remain zero.

- **Allocator and hardware programming must be distinguished.** Keep the endpoint allocator’s worst-case reservation at 388 bytes, because allocation occurs independently of descriptor-speed generation (`firmware/usbstack/usb_core.c:632-685`). Program descriptor `wMaxPacketSize` and JZ `OUTMAXP` as 52 at HS or 388 at FS. The physical EP1 FIFO is 512 bytes (`usb-jz4760.c:297-304`), so both fit. The rearm workaround currently rewrites `OUTMAXP` to the fixed allocation value on every receive (`usb-jz4760.c:1688-1693`); it must not restore 388 during HS operation.

- **Eightfold IRQ/callback rate is unqualified.** Isochronous OUT remains PIO; USB DMA is selected only for bulk traffic (`usb-jz4760.c:864-975`). Every packet performs FIFO reads, peak scanning, optional recording copy, DSP processing, ring management, and synchronous rearm before leaving the USB IRQ (`usb_audio.c:1954-2032`). At HS `bInterval=1`, this rises from about 1,000 to 8,000 USB completions/s. The single-buffer rearm deadline must be measured.

- **The focused compiled-descriptor test does not execute descriptor generation.** It reads compiled static descriptor objects, then manually inserts MPS and interval into Python fixtures (`x5-research/test_usb_audio_uac2_compiled.py:97-171`). It would not independently detect incorrect runtime branching. v122 should additionally inspect compiled descriptor-policy data/disassembly or use a harness that executes the generator.

- **Fresh PID updates are cross-file requirements.** `a4b3` must replace `a4b2` in `fiiox5.h`, `x5-link.py`, the Windows checker, verifier expectations, and diagnostic PID discovery (`x5-research/x5-link.py:20-21`, `check-windows-usb-audio.ps1:18-21`, `read-x5-msc-diag.py:12-15`, `verify-port.py:1083-1088,1173-1179`).

### Windows/UAC2 constraints

- HS `bInterval=1` and one ordinary transaction per microframe are valid for this payload.
- FS must remain `bInterval=1`, meaning one transaction per millisecond.
- The current IAD, `EF/02/01` composite identity, Clock Source, adaptive synchronization type, and lack of feedback endpoint should remain byte-for-byte unchanged apart from PID and endpoint schedule.
- Windows 10 1703+ remains required for the inbox UAC2 driver.
- Fresh-PID enumeration must attest service exactly `usbaudio2`, a healthy composite parent, Audio child, and HID child.
- Adaptive OUT without feedback does not prove long-term clock adaptation. The fixed PLL errors and reduced queue margin still require soak testing.

## Minimal revised implementation plan

1. **Configuration**
   - Introduce explicit HS=52, FS=388, allocation=388 constants.
   - Set DAC PID `0525:a4b3`.
   - Preserve all format, gain, HID, AIC/DMA and recovery flags.

2. **Descriptor/runtime endpoint policy**
   - In `usb_audio.c`, emit HS `(wMaxPacketSize=52, bInterval=1)` and FS `(388,1)`, including OTHER_SPEED.
   - In `usb-jz4760.c`, program and restore `OUTMAXP` from actual port speed while retaining the 388-byte allocator reservation.

3. **Queue timebase**
   - Minimal experimental option: 1,024 HS ring slots and 128-packet HS prebuffer; retain 16-packet FS prebuffer.
   - Verify the additional approximately 3.5 MiB dynamic allocation succeeds below the recovery reservation.
   - If strict “only interval/MPS lines may change” is required, v122 must be synthetic-sink only; playback is **NO-GO**.

4. **Observability**
   - Add cumulative received-packet, bad-size/status, ring-drop and playback-underflow counters, or require exact host/device packet accounting.
   - Update the read-only diagnostic helper for PID `a4b3`.

5. **Offline tests**
   - Assert exact HS and FS/OTHER_SPEED descriptor bytes, including `0x0034/1` and `0x0184/1`.
   - Assert allocator 388, runtime HS `OUTMAXP=52`, FS `OUTMAXP=388`, one OUT endpoint, no feedback endpoint.
   - Assert ring time capacity exceeds the 372-packet worst mixer interval.
   - Compare AIC/DMA objects and UAC2 topology against v121; only scheduling support and PID may differ.
   - Run clean build, focused compiled test, full verifier, ABI/entry/undefined/NAND checks and artifact packaging.

6. **RAM-only live contract**
   - Park and hash full recovery; fully upload/read back v122.
   - Verify `0525:a4b3`, `usbaudio2`, composite and HID binding.
   - Start with low-level 48-kHz PCM, recording disabled.
   - Capture USBPcap packet lengths/timestamps and device endpoint counters. Require packet lengths divisible by four, no packet above 52, exact host/device byte agreement, no ring drops or cumulative underflows.
   - Test 44.1, 88.2 and 96 kHz separately, then transitions and HID/X5 Link.
   - Run a bounded worst-rate soak before recorder testing.
   - Stop immediately on dropout, counter divergence, UI/CDC stall, wrong rate or recovery degradation.
   - Finish with exact 12,692-byte recovery comparison. Never issue `fast-on`.

## Residual risks

- The 8-kHz PIO/DSP/rearm deadline has no live evidence.
- Expanding the packet ring preserves time capacity but increases memory and mixer callback overhead.
- Fixed-clock adaptive OUT may drift during longer soaks.
- Full-speed fallback remains offline-only unless tested separately.
- The requested intercom extension was unavailable because of the strict tool allowlist; no supervisor-mediated external review is claimed.