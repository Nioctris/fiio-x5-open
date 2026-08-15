## Review

- **Correct:** No remaining source/image blocker found.
  - HS descriptors advertise 52 B / 125 µs while FS retains 388 B / 1 ms (`firmware/usbstack/usb_audio.c:1066-1111`, `firmware/export/config/fiiox5.h:128-137`).
  - The completion handler selects the correct OUT endpoint, alternate setting and bus speed (`firmware/usbstack/usb_audio.c:2122-2145`).
  - Nonzero status, including cancellation, returns without rearming (`firmware/usbstack/usb_audio.c:2045-2053`). The controller marks endpoints idle before cancellation callbacks (`firmware/target/mips/ingenic_jz47xx/usb-jz4760.c:1779-1802`), avoiding teardown resurrection.
  - Only synchronized groups with exactly eight packets and no poison condition commit (`firmware/usbstack/usb_audio_microframe.h:58-79`). Invalid lengths and capacity overflow poison the whole group (`firmware/usbstack/usb_audio_microframe.h:82-94`).
  - The static 416-byte group buffer remains valid through synchronous DSP processing; the next packet is copied only afterward (`firmware/usbstack/usb_audio.c:2002-2043`, `2045-2111`).
  - MUSB PIO completes each isochronous packet independently (`firmware/target/mips/ingenic_jz47xx/usb-jz4760.c:948-976`), and OUTMAXP is programmed as 52/388 at endpoint setup and rearm (`firmware/target/mips/ingenic_jz47xx/usb-jz4760.c:1149-1155`, `1694-1705`).
  - New transport counters are exposed through the Dev `audio` command (`firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.c:1182-1206`).
  - ELF remains MIPS O32 soft-float, entry `0x80004000`, with no undefined/NAND mutation symbols. The extra BSS is 480 bytes; `audiobufend` remains capped at `0x81fff000` (`build/usb-mode-selector-v122/rockbox.map:11102`), preserving the recovery reservation.

- **Correct — v121 scope comparison:** v122 retains v121’s UAC2 topology, fixed gain, 16-bit/four-rate AIC/DMA path, HID/X5 Link, recorder, LCD, storage and recovery behavior. The bounded additions are HS microframe service, speed-specific MPS, grouping/telemetry, host PID `0525:a4b3`, and associated tests/tools.

- **Blocker:** None in the reviewed firmware or built image.

- **Note — low/test coverage:** The test executes the exact production header, but its nine-packet case also overflows capacity (`x5-research/test_usb_audio_microframe_state.py:54-58`). A nine-small-packet case that remains within 416 bytes would independently protect the `packets == 8` condition. Cancellation/no-rearm and full handler integration are source-reviewed but not behaviorally harnessed.

- **Note — packaging process:** `artifacts/usb-mode-selector-v122/` does not yet exist, and the canonical ledger still calls v122 merely “Proposed” (`x5-research/BUILD_STATUS.md:112-114`). Packaging must create a new immutable artifact and update `BUILD_STATUS.md`, project summaries and its README before launch.

- **Note — telemetry semantics:** Deliberate cancellation increments `statuserr`, so post-detach telemetry may legitimately show one status error. Also, the recorder captures accepted raw microframes before group validity is known (`firmware/usbstack/usb_audio.c:2105-2109`); acceptance should require `badgroup=0` before treating WAV capture as equivalent to played data.

### Verdict

- **Offline package:** **GO.** No technical blocker; complete the mandatory ledger/artifact documentation in the packaging turn.
- **RAM-only first launch:** **Conditional GO after immutable packaging and full upload/readback/recovery preparation.**
- **Live-only risks:** 8 kHz interrupt/rearm latency, frame-boundary sampling, Windows packet distribution, all four rates, FS fallback, long-session recovery, and real telemetry behavior remain hardware-qualified only. `fast-on` remains prohibited.