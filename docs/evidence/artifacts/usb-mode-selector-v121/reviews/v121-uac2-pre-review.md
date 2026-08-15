# v121 UAC2-only preimplementation adversarial review

## Review

- **Correct:** Keeping v121 target-gated, 16-bit stereo, four-rate, adaptive-OUT, fixed-DAP-gain, and on a fresh DAC PID is the right scope. The current source is explicitly UAC1 (`firmware/usbstack/usb_audio.c:20-27`, `firmware/usbstack/usb_audio_def.h:20-25`), so UAC2 must be a descriptor/control-model conversion rather than a value change to `bcdADC`.
- **Correct:** The current X5 path already omits the Feature Unit when `FIIO_X5_USB_FIXED_DAP_VOLUME` is set and directly connects the Output Terminal to the streaming Input Terminal (`firmware/usbstack/usb_audio.c:115-150`). That topology should be preserved in UAC2.
- **Correct:** Windows' inbox `usbaudio2.sys` is available from Windows 10 release 1703. Microsoft's current UAC2 documentation explicitly supports adaptive OUT and requires exactly one AudioControl interface plus at least one AudioStreaming interface. It also requires Clock Source Sampling Frequency `GET_RANGE` and `GET_CUR`, and supports `SET_CUR`.

### Blockers before implementation

1. **Blocker — the existing structures, descriptors, and request codes are UAC1-only.**
   - `firmware/usbstack/usb_audio_def.h:53-267` defines the UAC1 AC header, terminals, AS General, discrete-frequency Format Type I, 9-byte audio endpoint, endpoint sampling-frequency control, and UAC1 request values. These layouts are not wire-compatible with UAC2.
   - `firmware/usbstack/usb_audio.c:67-328` emits `bcdADC=0x0100`, protocol 0, UAC1 terminals, rates inside the format descriptor, and endpoint sampling-frequency controls.
   - `firmware/usbstack/usb_audio.c:1035-1114` implements 3-byte UAC1 sample-rate requests to the endpoint. UAC2 moves rate control to a Clock Source entity, uses 32-bit frequencies, and uses direction to distinguish `CUR` reads/writes.
   - Do not reuse `USB_AC_GET_CUR == 0x81`: UAC2 uses request code `CUR=0x01` for both directions and `RANGE=0x02`.

2. **Blocker — UAC2 needs a real Clock Source entity and valid terminal clock paths.**
   - The current topology has no clock entity (`firmware/usbstack/usb_audio.c:94-150`). Microsoft requires every terminal's clock path to terminate in a Clock Source and supports only one selected clock source reliably.
   - Use one unique clock ID referenced by both UAC2 terminal `bCSourceID` fields. For the four discrete programmable rates, `bmAttributes=0x03` (internal programmable, not SOF-synchronized) and sampling-frequency `bmControls=0x03` (read/write) are coherent. Do not advertise Clock Validity unless its 1-byte `GET_CUR` is also implemented.
   - The fixed-gain branch at `firmware/usbstack/usb_audio.c:1379-1398` currently rejects every entity request. Clock requests must be dispatched before rejecting nonexistent/stale Feature Unit requests.

3. **Blocker — composite Windows binding requires an Audio IAD and device-level IAD signaling.**
   - DAC mode is composite Audio + HID (`firmware/export/config/fiiox5.h:99-100,120-129`), but the Audio descriptor list has no IAD (`firmware/usbstack/usb_audio.c:301-328`). The repository already has a correct dynamic-IAD pattern for CDC at `firmware/usbstack/usb_serial.c:86-97,243-265`.
   - Emit an 8-byte IAD immediately before the AC interface: dynamic `bFirstInterface=usb_interface`, `bInterfaceCount=2`, `bFunctionClass=0x01`, `bFunctionSubClass=0x00`, `bFunctionProtocol=0x20`, `iFunction=0`. AC and AS standard interfaces must each use protocol `0x20`.
   - Microsoft states that devices using IADs must signal them with device class/subclass/protocol `0xEF/0x02/0x01`. The core currently emits `0/0/0`, and its qualifier also emits `0/0/0` (`firmware/usbstack/usb_core.c:92-104,133-143`). v121 therefore needs a target/profile-safe way to emit `EF/02/01` for the composite DAC identity and the matching qualifier. A global static change would affect Files, Dev, and Charging identities, so those profiles need descriptor/binding regression or a per-profile setter analogous to `usb_core_set_product_id()`.
   - Sources: Microsoft Learn, “USB Interface Association Descriptor” and “Overview of Enumeration of Interface Collections on USB Composite Devices.”

4. **Blocker — the current rate-change operation is unsafe while alt 1 is active.**
   - `set_playback_sampling_frequency()` calls `mixer_set_frequency()` directly (`firmware/usbstack/usb_audio.c:658-674`). `mixer_set_frequency()` stops PCM (`firmware/pcm_mixer.c:520-531`), while the USB path does not set `playback_audio_underflow` or reset/restart its queue on this path. A `SET_CUR` during active streaming can therefore leave the class logically playing but PCM stopped.
   - The target clock switch also mutes, stops bit clock, reprograms PLL/dividers, waits 20 ms, and unmutes (`firmware/target/mips/ingenic_jz47xx/fiio_x5/audiohw-fiio_x5.c:157-203`). This must not race the fast isochronous completion handler (`firmware/usbstack/usb_audio.c:1599-1677`).
   - Define and verify the transition contract: normally host selects AS alt 0, the device retires/gates the in-flight OUT transfer, stops recorder capture, stops/mutes PCM, flushes old-rate USB/DSP queue state, applies the new clock, then alt 1 resets indices and rearms OUT. If `SET_CUR` arrives in alt 1, either perform that same serialized quiesce/restart safely or STALL it; do not execute the current live switch. ACK only after the new rate is installed; on failure retain the old rate and STALL.
   - Preserve the recorder mutex and stale-start cancellation already present at `firmware/usbstack/usb_audio.c:506-525,1067-1078` and `apps/fiiox5_usb_ui.c:247-307`. The verifier must follow the new Clock Source handler rather than the removed UAC1 endpoint handler (`x5-research/verify-port.py:1122-1138`).

### Exact minimal UAC2 descriptor contract

A coherent fixed-gain playback topology can use IDs `Input Terminal=1`, `Output Terminal=2`, `Clock Source=3` (the numeric choices are arbitrary but must be unique and consistent).

Descriptor order and fields:

1. **IAD, 8 bytes:** first AC interface, count 2, function `01/00/20`.
2. **Standard AC interface, 9 bytes:** alt 0, zero endpoints, `class=01`, `subclass=01`, `protocol=20`.
3. **UAC2 CS AC Header, 9 bytes:** subtype Header, `bcdADC=0x0200`, a pinned truthful category such as Converter (`0x06`), `wTotalLength=46`, `bmControls=0`.
4. **Clock Source, 8 bytes:** ID 3, internal programmable, sampling frequency R/W, no associated terminal/string.
5. **UAC2 Input Terminal, 17 bytes:** ID 1, USB Streaming `0x0101`, clock ID 3, 2 channels, `bmChannelConfig=0x00000003` (FL/FR), controls/string zero.
6. **UAC2 Output Terminal, 12 bytes:** ID 2, Headphones `0x0302`, source ID 1, clock ID 3, controls/string zero. **No Feature Unit descriptor.**
7. **Standard AS alt 0, 9 bytes:** no endpoints, `01/02/20`.
8. **Standard AS alt 1, 9 bytes:** one endpoint, `01/02/20`.
9. **UAC2 CS AS General, 16 bytes:** terminal link 1, controls 0, Format Type I, `bmFormats=PCM bit 0 only`, 2 channels, channel config FL/FR, no channel string.
10. **UAC2 Type I Format, 6 bytes:** Type I, `bSubslotSize=2`, `bBitResolution=16`. UAC2 does **not** list sample rates here.
11. **Standard isochronous OUT endpoint, 7 bytes:** allocated OUT address, `bmAttributes=0x09` (isochronous + adaptive + data), no feedback endpoint, HS `bInterval=4` (1 ms), FS `bInterval=1`.
12. **UAC2 CS AS endpoint, 8 bytes:** General subtype; `bmAttributes=0`, `bmControls=0`, lock fields zero. There is no endpoint sampling-frequency control.

The AC class-specific total is `9+8+17+12=46`; it excludes the standard AC interface and IAD. The complete Audio function contribution is 118 bytes including IAD and standard interfaces/endpoints. `usb_core` must still calculate the whole configuration total, including HID.

### Exact Clock Source request contract

All multi-byte payload fields are little-endian and should be encoded bytewise to avoid unaligned MIPS accesses.

- **GET_CUR:** `bmRequestType=0xA1`, `bRequest=0x01`, `wValue=0x0100` (Sampling Frequency, channel 0), `wIndex=(clock_id << 8) | ac_interface`, `wLength=4`; return one LE `uint32_t` nominal current rate.
- **SET_CUR:** `bmRequestType=0x21`, `bRequest=0x01`, same `wValue/wIndex`, `wLength=4`, and require `reqdata_size==4`; accept only exactly `44100`, `48000`, `88200`, or `96000`. Reject short, malformed, unadvertised, wrong-interface, wrong-entity, and nonzero-channel requests.
- **GET_RANGE:** `bmRequestType=0xA1`, `bRequest=0x02`, same `wValue/wIndex`; return `wNumSubRanges=4` followed by four 12-byte ranges. Each discrete rate is `dMIN=dMAX=rate`, `dRES=0`, for a full 50-byte response. Ranges must not overlap. Return at most `min(req->wLength, 50)` because `usb_core_control_response()` does not truncate class-driver data (`firmware/usbstack/usb_core.c:1394-1422`).
- If Clock Validity is advertised as readable, also handle `GET_CUR` with `wValue=0x0200`, `wLength=1`, returning `1`; omitting that control is simpler and valid.
- Remove/stall UAC1 endpoint-recipient rate requests. UAC2 clock requests are class/interface/entity requests.

### Endpoint and adaptive-OUT risks

- **High:** Do not mechanically preserve the verifier's “exactly 384 bytes” rule (`x5-research/verify-port.py:371-376`). Current Linux UAC2 gadget code provisions one additional audio frame for Windows 10 on adaptive OUT. At 96 kHz stereo 16-bit and 1 ms, that is `(96+1)*4 = 388` bytes, still below the JZ4760's 512-byte directional FIFO. Descriptor MPS, allocator MPS, `OUTMAXP`, and verifier must agree. If v121 intentionally keeps 384, capture Windows USB traffic and prove no 388-byte packet is attempted; otherwise 388 is the safer contract.
- **High:** `usb_audio_get_config_descriptor()` ignores its requested-speed argument and derives interval from the live port (`firmware/usbstack/usb_audio.c:801-804,837-850`). Consequently an OTHER_SPEED descriptor can contain the wrong interval. Build HS and FS/other-speed descriptors from the requested descriptor speed, not the current link speed.
- **High:** Adaptive OUT is supported by `usbaudio2.sys` and preserves the live-proven one-OUT/no-feedback shape. However, the current firmware is only nominally adaptive: it uses fixed PLL clocks and drops the oldest whole packet when the queue fills (`firmware/usbstack/usb_audio.c:1669-1677`). v121 can preserve this for an enumeration-only experiment, but it cannot claim long-soak clock adaptation or drop-free audio without measured packet/queue evidence at all four rates.

### Fixed gain / no Feature Unit

- Preserve direct IT→OT topology and omit every Feature Unit byte and FU control handler. Windows shared-mode software volume can still attenuate host PCM; exclusive clients should not be promised hardware volume.
- Local X5 volume remains the only DAP hardware gain. Clock Source controls are not gain controls and must remain reachable despite `FIIO_X5_USB_FIXED_DAP_VOLUME`.
- Use a fresh PID (next unused DAC PID, not cached `0xa4b1`; see `firmware/export/config/fiiox5.h:126-145`) and update the Windows checker. The current checker targets PID A4A9 and accepts either `usbaudio` or `usbaudio2` (`x5-research/check-windows-usb-audio.ps1:7-17`), so it cannot attest v121. v121 acceptance must require service exactly `usbaudio2`, Microsoft provider, healthy composite parent, healthy Audio child, and healthy HID child.

### Validation required before any live claim

- Add target-gated descriptor/request tests that byte-parse both current-speed and OTHER_SPEED configurations; assert IAD placement, `EF/02/01`, protocol `20`, all lengths/totals, one Clock Source, no FU, one adaptive OUT endpoint, no feedback endpoint, and four nonoverlapping ranges.
- Test every malformed Clock request: wrong direction/type/recipient/interface/entity/channel/request/length, short OUT data, unsupported rate, and truncated GET_RANGE reads.
- Update `x5-research/verify-port.py:371-401,1077-1097,1122-1138`; its current assertions encode UAC1, exact 384-byte MPS, feedback-source symbols, the old PID, and endpoint-based rate handling.
- On Windows 10 1703+ and Windows 11: use a fresh PID, verify `usbaudio2.sys`, capture enumeration and clock requests, test shared/exclusive WASAPI at 44.1/48/88.2/96, alt0→rate→alt1 transitions in both directions, reset/reconnect, HID coexistence, and zero drop/underflow/overflow. v118/v119 are offline for the four-rate DAC path (`artifacts/usb-mode-selector-v118/README.md:1-5`), so they are not live evidence.
- On hardware, keep the first v121 run enumeration/control-only with output muted or no playback; audio and transition tests follow only after descriptor/request capture. Preserve the normal full-image verification and protected recovery contract.

### Deferred unrelated changes

- **Note — topbar `PRES/s`: defer.** `PRES/s` is completed update requests, not visual FPS. It is currently confined to the DAC dashboard (`apps/fiiox5_usb_ui.c:517-529`), and v119 deliberately left the classic topbar unchanged to avoid RTC overlap and measurement feedback (`artifacts/usb-mode-selector-v119/README.md`, “What is measured”). A global 1 Hz topbar repaint would perturb the LCD workload being measured and add bus/CPU competition during the first UAC2 test. It is orthogonal to enumeration and violates the one-hypothesis rule.
- **Note — wheel reversal: defer.** Direction is currently determined by the quadrature table and the positive/negative mapping to `BUTTON_SCROLL_BACK/FWD` (`firmware/target/mips/ingenic_jz47xx/fiio_x5/button-fiio_x5.c:38-72,121-140`). Reversing it is a separately observable input behavior that needs physical direction/context checks. It has no bearing on UAC2 descriptors or requests and should be its own candidate after v121.

### Input and tooling limitations

- The requested `<LOCAL_PATH>` and `<LOCAL_PATH>` do not exist. This review therefore assesses the stated v121 proposal and current source, not an unavailable implementation plan.
- The runtime reported the requested `intercom` extension as unavailable. No supervisor bridge or tool-dependent external review is claimed.

## Residual risks

- Windows may impose additional empirical quirks beyond its documented descriptor/control subset; only a fresh-PID USBPcap trace can close that risk.
- Device-level `EF/02/01` signaling is cross-profile core behavior unless made dynamic; Files, Dev, Charging, and HID all require regression.
- The 388-byte Windows headroom recommendation is supported by current Linux UAC2 gadget practice; Windows packet capture is still needed to make it X5-specific evidence.
- Adaptive clock behavior, four-rate audio clocks, recorder transitions, and recovery remain unqualified live because v118/v119's DAC changes were never launched.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete severity-ranked findings cite usb_audio.c, usb_audio_def.h, usb_core.c, fiiox5.h, pcm_mixer.c, audiohw-fiio_x5.c, verify-port.py, the Windows checker, UI, wheel, and artifact documentation; exact UAC2 descriptor and Clock Source request contracts plus residual risks are supplied."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "read canonical project docs, current USB Audio/core/target code, verifier, Windows checker, and v118/v119 READMEs",
      "result": "passed",
      "summary": "Verified current UAC1 descriptors and requests, fixed-gain topology, adaptive endpoint, rate transition path, composite allocation, test assumptions, and live-evidence boundary."
    },
    {
      "command": "retrieve Microsoft Learn USB Audio 2.0 and IAD requirements plus Linux UAC2 descriptor/control reference",
      "result": "passed",
      "summary": "Confirmed Windows 10 1703+ inbox driver, supported adaptive OUT, Clock Source minimum requests, UAC2 descriptor restrictions, IAD grouping, and EF/02/01 signaling."
    },
    {
      "command": "read <LOCAL_PATH> and progress.md",
      "result": "failed",
      "summary": "Both requested root files are absent (ENOENT)."
    },
    {
      "command": "build, unit tests, or hardware execution",
      "result": "not-run",
      "summary": "Excluded by the read-only preimplementation review contract."
    }
  ],
  "validationOutput": [
    "Current implementation is UAC1 and cannot be converted by changing bcdADC alone.",
    "Minimal fixed-gain UAC2 audio function: 46-byte AC class-specific total, one Clock Source, no Feature Unit, one adaptive OUT endpoint.",
    "Clock response sizes: GET_CUR/SET_CUR 4 bytes; four-rate GET_RANGE 50 bytes.",
    "No project source or immutable artifact was modified."
  ],
  "residualRisks": [
    "Root plan.md and progress.md were unavailable.",
    "Windows-specific packet sizing and descriptor behavior still require fresh-PID USBPcap evidence.",
    "EF/02/01 IAD signaling can regress non-DAC selector identities unless profile-gated and retested.",
    "Adaptive drift and four-rate audio are not live-qualified.",
    "The intercom extension was unavailable, so no supervisor/tool-mediated external review occurred."
  ],
  "noStagedFiles": true,
  "diffSummary": "Added only the requested review artifact; no source, tests, build, or immutable artifact changed.",
  "reviewFindings": [
    "blocker: firmware/usbstack/usb_audio.c:67-328 and usb_audio_def.h:53-267 - current wire layouts are UAC1-only.",
    "blocker: firmware/usbstack/usb_audio.c:94-150,1379-1398 - no Clock Source exists and fixed-gain dispatch would reject its requests.",
    "blocker: firmware/usbstack/usb_core.c:92-104,133-143 - composite IAD signaling EF/02/01 is absent.",
    "blocker: firmware/usbstack/usb_audio.c:658-674 and firmware/pcm_mixer.c:520-531 - active-stream SET_CUR can stop PCM without restarting the USB channel.",
    "high: x5-research/verify-port.py:371-376 - exact 384-byte invariant omits Windows-oriented one-audio-frame endpoint headroom.",
    "high: firmware/usbstack/usb_audio.c:801-850 - OTHER_SPEED interval is derived from current port speed.",
    "note: topbar PRES/s and wheel reversal are orthogonal and should be separate candidates."
  ],
  "manualNotes": "Read-only review. The parent must account for the missing requested plan/progress inputs and unavailable intercom configuration before calling the broader workflow independently coordinated."
}
```
