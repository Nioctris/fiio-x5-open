# Research: Windows UAC1 playback plus HID Consumer Control

## Summary

For a composite UAC1 playback + HID device, expose the audio function as AudioControl plus AudioStreaming interfaces and the media keys as a separate, non-boot HID interface. To ensure Windows cannot write the DAP's analog/hardware gain through USB Audio, the cleanest topology is USB Streaming Input Terminal -> physical Output Terminal with **no Feature Unit**; independently, do not expose HID Volume Increment/Decrement/Mute usages. Windows can still apply host-side software/session attenuation, so this guarantees gain ownership, not a permanently fixed desktop audio amplitude.

**Research limitation:** this runtime lacks the requested `web_search`/fetch tools because of a tool-configuration error. The guidance below identifies primary USB-IF specifications and official Microsoft documentation, but their current pages and exact wording could not be live-fetched or revalidated in this run.

## Findings

1. **[High] Omit the UAC Feature Unit to withhold writable device volume.** In UAC1, Mute and Volume are controls in a Feature Unit's per-channel `bmaControls` bitmaps (master channel is channel 0). A playback topology may connect the USB Streaming Input Terminal directly to the physical Output Terminal; Units are topology elements, not a mandatory place to publish volume. Recommended entity chain:
   - Input Terminal: `wTerminalType = 0x0101` (USB streaming), with the playback channel count/configuration.
   - Output Terminal: suitable physical type (for example Headphones/Speaker as appropriate), `bSourceID = InputTerminalID`.
   - No Feature Unit descriptor and therefore no Feature Unit entity ID or Volume selector endpoint.
   - AudioControl Header `bcdADC = 0x0100`; include the AudioStreaming interface number in `baInterfaceNr[]` and make `wTotalLength` exact.

   A zero-control Feature Unit is less useful and adds parser/topology risk; omission expresses the intent directly. Firmware should STALL unsupported class-specific interface requests/entity IDs rather than accepting or aliasing them to the DAP mixer. [USB-IF, Audio Device Class Definition 1.0](https://www.usb.org/document-library/audio-device-document-10)

2. **[High] “No UAC volume” does not mean the Windows volume slider must disappear or become inert.** The Windows audio engine can retain per-endpoint/session software volume and attenuate PCM in shared mode even when the USB device exposes no hardware Feature Unit Volume control. The defensible guarantee is: **desktop volume changes never write or alter the DAP's hardware/analog gain**. It is not a guarantee of bit-perfect or fixed-amplitude samples in Windows shared mode. Bit-perfect/fixed host samples require an application/exclusive-mode policy outside the USB descriptor contract. Windows' in-box USB Audio class driver binds to compliant UAC devices and derives controls from the class topology. [Microsoft, USB Audio Class System Driver](https://learn.microsoft.com/en-us/windows-hardware/drivers/audio/usb-audio-class-system-driver-usbaudio)

3. **[High] Keep gain ownership separated in both USB functions.** Do not place Consumer usages `Volume Increment` (`0xE9`), `Volume Decrement` (`0xEA`), or `Mute` (`0xE2`) in the HID report descriptor if host desktop volume must not be controlled. Physical DAP volume buttons should remain local-only unless a future mode explicitly changes that policy. Likewise, do not make media-key handlers call the DAP gain API. This separation prevents an apparently harmless HID path from defeating the UAC design. [USB-IF, HID Usage Tables](https://www.usb.org/document-library/hid-usage-tables-15)

4. **[High] Use the Consumer Page (`0x0C`) usages and one-shot press/release reports.** Required usages are:

   | Action | Consumer usage ID | Usage name |
   |---|---:|---|
   | Play/Pause | `0xCD` | Play/Pause |
   | Next | `0xB5` | Scan Next Track |
   | Previous | `0xB6` | Scan Previous Track |
   | Stop | `0xB7` | Stop |

   These are Consumer Control one-shot controls, not keyboard scan codes. A compact bitmap report descriptor is:

   ```text
   05 0C        Usage Page (Consumer)
   09 01        Usage (Consumer Control)
   A1 01        Collection (Application)
   15 00        Logical Minimum (0)
   25 01        Logical Maximum (1)
   09 CD        Usage (Play/Pause)
   09 B5        Usage (Scan Next Track)
   09 B6        Usage (Scan Previous Track)
   09 B7        Usage (Stop)
   75 01        Report Size (1)
   95 04        Report Count (4)
   81 02        Input (Data,Var,Abs)
   75 01        Report Size (1)
   95 04        Report Count (4)
   81 03        Input (Const,Var,Abs) padding
   C0           End Collection
   ```

   With no Report ID, send `01`, `02`, `04`, or `08` for the press and then `00` for release. If Report ID 1 is added (`85 01`), every interrupt report is two bytes: `01 <bitmap>`, followed by `01 00`. Never send only the press; a missing release can leave the logical control down, and repeated press reports can be interpreted as repeats. Queue the release so endpoint backpressure cannot silently discard it. [USB-IF, HID Usage Tables](https://www.usb.org/document-library/hid-usage-tables-15) [USB-IF, HID 1.11](https://www.usb.org/document-library/device-class-definition-hid-111)

5. **[Medium] Make HID a normal non-boot interface.** Use interface class `0x03` (HID), subclass `0x00`, protocol `0x00`; include a HID descriptor referencing the report descriptor and one interrupt-IN endpoint. Boot keyboard subclass/protocol is unnecessary and misleading. The HID descriptor/report length and endpoint `wMaxPacketSize` must match the actual report, including a Report ID byte if one is used. A modest full-speed polling interval such as 10 ms is normally sufficient for media controls; validate latency on target Windows versions. HID class framing and report parsing are defined by HID 1.11, while Windows uses its HID class stack for top-level collections. [USB-IF, HID 1.11](https://www.usb.org/document-library/device-class-definition-hid-111) [Microsoft, HID Architecture](https://learn.microsoft.com/en-us/windows-hardware/drivers/hid/hid-architecture)

6. **[High] Remote wakeup is optional, device-wide, and must be implemented exactly if advertised.** Configuration `bmAttributes` bit 5 advertises remote-wakeup capability. The host must separately arm it with standard device request `SET_FEATURE(DEVICE_REMOTE_WAKEUP)`; advertising capability alone is not permission to wake. A device may drive resume only while suspended and armed, after the required suspend idle period, and must keep resume signaling within the USB-specified duration (USB 2.0 specifies 1–15 ms). Clear internal armed state on reset and when the host sends `CLEAR_FEATURE`. For a media key pressed during suspend: retain the event, signal resume only if armed, wait until bus resume/configuration is usable, then send the ordinary HID press and release. Do not attempt an interrupt transfer while suspended.

   If wake is not a product requirement, leave bit 5 clear. If it is required, remember it applies to the composite USB device, not only the HID interface, and test Windows selective suspend and system sleep. Windows/platform power policy decides whether the device is actually armed; descriptor support cannot guarantee wake from every sleep state or host controller. [USB-IF, USB 2.0 Specification](https://www.usb.org/document-library/usb-20-specification) [Microsoft, Remote Wakeup of USB Devices](https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/remote-wakeup-of-usb-devices) [Microsoft, USB Selective Suspend](https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/usb-selective-suspend)

7. **[Medium] Use a conventional composite layout and validate IAD policy on the oldest supported Windows.** One configuration should contain:
   - AudioControl interface;
   - AudioStreaming interface alternate 0 with no endpoint and alternate 1 with the isochronous playback endpoint(s);
   - independent HID Consumer Control interface with interrupt IN.

   Keep all interface numbers, AudioControl collection references, endpoint addresses, total lengths, and alternate settings internally consistent. An Interface Association Descriptor can group the AudioControl and AudioStreaming interfaces while leaving HID separate. For modern Windows, the documented IAD composite convention uses device class/subclass/protocol `0xEF/0x02/0x01`; class-at-interface (`bDeviceClass = 0`) is the older composite convention. This is a compatibility choice that should be frozen only after testing the minimum supported Windows release and any non-Windows hosts—the UAC1 AudioControl header already associates its streaming interface, and changing device-level class values can affect composite-parent binding on older systems. [Microsoft, USB Interface Association Descriptor](https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/usb-interface-association-descriptor)

8. **[Medium] Windows media-key action is policy/app dependent.** A correctly parsed Consumer Control collection supplies media-control usages to Windows, but which application or media session consumes Play/Pause, Scan Next/Previous, or Stop is controlled by Windows and applications. Stop in particular is not uniformly implemented; browser, modern media session, and legacy player behavior can differ. This is not fixable in the USB descriptor. Test at minimum Windows 10 and 11 with the intended players, lock screen, no active player, rapid alternating keys, cable reconnect, and resume from suspend. [Microsoft, HID Usages](https://learn.microsoft.com/en-us/windows-hardware/drivers/hid/hid-usages)

## Implementation checklist

- [ ] UAC1 topology has no Feature Unit and no entity advertising Volume (`FU_CONTROL_VOLUME`) or Mute unless mute is explicitly desired.
- [ ] Unsupported UAC entity/control requests STALL and cannot reach hardware mixer/gain code.
- [ ] HID descriptor contains only the four required Consumer usages; no volume/mute usages.
- [ ] Each action is an interrupt-IN press bitmap followed by an all-zero release bitmap.
- [ ] HID interface is subclass/protocol 0/0, with exact report length and packet size.
- [ ] AudioStreaming alt 0 has zero endpoints; operational alt setting and class-specific endpoint descriptors are consistent.
- [ ] Remote wake bit is clear, or full SET/CLEAR_FEATURE, suspend, resume timing, deferred-report behavior is implemented and tested.
- [ ] Windows tests distinguish “hardware gain unchanged” from “host PCM amplitude unchanged.” Verify hardware gain register/state before and after moving Windows endpoint/session sliders.
- [ ] USB descriptor parser/Chapter 9 tests pass; test cold enumeration, repeated alt-setting changes, selective suspend/resume, and media report bursts.

## Compatibility risks

- **High:** Adding a UAC Feature Unit later can cause Windows to expose and write device volume; descriptor-cache behavior can obscure changes. During development, change PID or clear the Windows device instance when changing topology.
- **High:** Windows shared-mode volume may attenuate the audio stream despite hardware gain remaining unchanged; documentation/UI must not promise bit-perfect output from ordinary shared mode.
- **High:** Advertising remote wake without honoring host arming and USB resume timing is a compliance and power-management defect.
- **Medium:** IAD/device-class choices can alter composite enumeration on old Windows or other hosts; test the actual VID/PID descriptors across the support matrix.
- **Medium:** Media usages are routed by OS/application policy. Next/Previous/Stop may do nothing when no compatible media session is active.
- **Medium:** A dropped HID release, wrong Report ID, or report-length mismatch can create stuck/repeating controls.

## Sources

### Kept

- [USB-IF — Audio Device Class Definition 1.0](https://www.usb.org/document-library/audio-device-document-10) — primary UAC1 topology, terminal, Feature Unit, and control definitions.
- [USB-IF — HID Usage Tables](https://www.usb.org/document-library/hid-usage-tables-15) — primary Consumer Page usage IDs and control types.
- [USB-IF — Device Class Definition for HID 1.11](https://www.usb.org/document-library/device-class-definition-hid-111) — primary HID report and interface rules.
- [USB-IF — USB 2.0 Specification](https://www.usb.org/document-library/usb-20-specification) — primary Chapter 9 and suspend/remote-wakeup requirements.
- [Microsoft — USB Audio Class System Driver](https://learn.microsoft.com/en-us/windows-hardware/drivers/audio/usb-audio-class-system-driver-usbaudio) — official Windows USB Audio driver behavior/scope.
- [Microsoft — USB Interface Association Descriptor](https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/usb-interface-association-descriptor) — official Windows composite/IAD binding guidance.
- [Microsoft — Remote Wakeup of USB Devices](https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/remote-wakeup-of-usb-devices) and [USB Selective Suspend](https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/usb-selective-suspend) — official Windows power-management guidance.
- [Microsoft — HID Architecture](https://learn.microsoft.com/en-us/windows-hardware/drivers/hid/hid-architecture) and [HID Usages](https://learn.microsoft.com/en-us/windows-hardware/drivers/hid/hid-usages) — official Windows HID stack context.

### Dropped

- Third-party media-key examples and forum reports — omitted because they are not authoritative and often conflate keyboard multimedia scan codes, Consumer usages, and application policy.
- UAC2-only guidance — omitted because the requested implementation is UAC1 and UAC2 control/range details differ.

## Gaps

- Live retrieval was unavailable, so URL persistence, latest HID Usage Tables revision, exact section/table numbers, and any post-publication Microsoft changes remain unverified.
- Official documentation does not guarantee that every Windows application consumes all four media usages; this requires matrix testing.
- The exact preferred IAD/device-level class convention depends on the project's oldest supported Windows and other target hosts. Validate both descriptor strategy and driver binding before freezing VID/PID firmware.

## Supervisor-facing review findings

- **blocker:** live source attestation could not be completed because the child runtime did not provide the configured web-search/fetch tools.
- **high:** implementation must omit the UAC Feature Unit (not merely ignore its writes) and must exclude HID volume usages to preserve hardware-gain ownership.
- **high:** product wording must distinguish unchanged DAP hardware gain from Windows host-side software attenuation.
- **high:** remote wake must either be fully implemented and host-armed or not advertised.
- **medium:** Windows application routing and composite/IAD compatibility require empirical matrix tests.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Implementation-grade findings, severities, official-source URLs, review findings, and residual risks are recorded in <LOCAL_PATH>"
    }
  ],
  "changedFiles": [
    "<LOCAL_PATH>",
    "<LOCAL_PATH>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "web_search/fetch_content",
      "result": "failed",
      "summary": "Unavailable in the child runtime due to the reported tool configuration error; no claim of live web verification is made."
    },
    {
      "command": "write requested progress and research artifacts",
      "result": "passed",
      "summary": "Both requested artifact paths were written."
    }
  ],
  "validationOutput": [
    "Brief includes UAC1 no-Feature-Unit topology, exact Consumer usage IDs, sample bitmap descriptor, press/release reports, remote-wakeup rules, Windows behavior, and compatibility risks.",
    "No project source files were edited."
  ],
  "residualRisks": [
    "Primary-source pages and exact section references were not live-fetched because web tools were unavailable.",
    "Windows media-session routing and oldest-supported-Windows IAD behavior require hardware/OS matrix testing.",
    "Windows shared-mode software attenuation remains possible even though DAP hardware gain is not writable."
  ],
  "noStagedFiles": true,
  "diffSummary": "Research-only artifact and progress update; no repository source changes.",
  "reviewFindings": [
    "blocker: research runtime - live web source attestation unavailable due to missing configured tools",
    "high: USB descriptors - omit UAC Feature Unit and HID volume usages to prevent host writes to DAP gain",
    "high: product semantics - no hardware volume control does not disable Windows software attenuation",
    "high: remote wake - implement host arming and USB timing exactly or do not advertise capability",
    "medium: compatibility - validate Consumer routing and IAD/device-class behavior across supported Windows versions"
  ],
  "manualNotes": "Official-source URLs are supplied from known USB-IF/Microsoft documentation, but a parent with web tooling should revalidate links and section-level citations."
}
```
