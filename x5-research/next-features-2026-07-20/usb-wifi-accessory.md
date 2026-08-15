# Research: USB-C/Wi-Fi accessory for the FiiO X5 USB device port

## Summary

The accessory must be the **USB host** and the X5 must remain the **USB device**. For a first functional bridge, a Raspberry Pi Zero 2 W behind a powered, current-limited USB 2.0 hub is the lowest-risk option: Linux already handles mass storage and arbitrary vendor interfaces, while the hub supplies and protects downstream VBUS. For a compact final accessory, ESP32-S3 is preferable to ESP32-P4: S3 integrates 2.4 GHz Wi-Fi and USB OTG, whereas P4 has no integrated Wi-Fi and needs a companion radio, more board area, and more software.

**Research limitation:** the child runtime was configured without the required `web_search`/content-fetch tools. The primary-source links below are stable vendor/specification URLs known a priori but were **not fetched or re-verified in this session**. Treat electrical details that depend on the exact X5 schematic/firmware as hypotheses pending bench measurement.

## Findings

1. **High — USB roles are fixed by the intended use: accessory host, X5 device.** The current project exposes the X5 as Dev `0525:a4aa`, Files/MSC `0525:a4af`, DAC `0525:a4a9`, or charging-only `0525:a4ae`; these are device-side identities. A passive USB-C adapter cannot add Wi-Fi or turn two devices into a working link. The bridge must run a USB host stack, assert a valid downstream VBUS, enumerate the X5, then translate USB traffic to a Wi-Fi service. USB-C only changes connector/attach signaling; it does not remove USB host/device requirements. [USB 2.0 specification](https://www.usb.org/document-library/usb-20-specification) [USB Type-C specification](https://www.usb.org/document-library/usb-type-cr-cable-and-connector-specification-release-24)

2. **ESP32-S3 is the best MCU-class candidate.** S3 integrates 2.4 GHz Wi-Fi and a full-speed USB 2.0 OTG peripheral. ESP-IDF supplies a USB Host Library, and Espressif examples/components cover host CDC and MSC; a project-specific vendor-class driver can submit control/bulk transfers when the X5 Dev interface is not standard CDC-ACM. The important hardware caveat is that the USB controller does **not** itself create protected 5 V VBUS: the board needs a 5 V source, current-limited high-side/load switch, discharge/over-current behavior, and VBUS sensing arranged per Espressif guidance. [ESP32-S3 USB Host API](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/usb_host.html) [ESP-IDF USB Host examples](https://github.com/espressif/esp-idf/tree/master/examples/peripherals/usb/host) [ESP-IoT-Solution USB host components](https://github.com/espressif/esp-iot-solution/tree/master/components/usb)

3. **ESP32-P4 is not attractive for this accessory unless high-speed USB is proven necessary.** P4 offers substantially more compute and more capable USB, but it has no integrated Wi-Fi; Espressif positions it with a companion wireless SoC/module. That adds another processor/link, power rails, firmware, RF layout, and case volume. For control, library sync, or moderate file transfer, S3 full-speed USB is simpler. P4 becomes rational only if measured S3 throughput is inadequate and a P4 + C6-class design is acceptable. [ESP32-P4 product page](https://www.espressif.com/en/products/socs/esp32-p4) [ESP32-P4 programming guide](https://docs.espressif.com/projects/esp-idf/en/stable/esp32p4/)

4. **Pi Zero 2 W has the broadest protocol compatibility and fastest prototype path.** Linux can use `usb-storage` for Files mode, `cdc_acm` if the interface is genuine CDC-ACM, and libusb/PyUSB for the X5’s project-specific vendor/control/bulk protocol. Its separate power connector and USB OTG data connector make a bench bridge straightforward, and onboard 2.4 GHz Wi-Fi can export files via SSH/SFTP, SMB, HTTP, or a purpose-built daemon. However, the Zero 2 W board is about 65 × 30 mm before connectors, cable bend radius, protection, and enclosure; boot time, microSD reliability, and idle power are worse than an MCU. [Raspberry Pi Zero 2 W product documentation](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#zero-series) [Zero 2 W reduced schematic](https://datasheets.raspberrypi.com/rpizero2/raspberry-pi-zero-2-w-reduced-schematics.pdf) [libusb API](https://libusb.sourceforge.io/api-1.0/)

5. **High — “simultaneous charging” is not guaranteed merely by adding USB-C.** The X5’s legacy device connector has no USB-PD/Type-C CC negotiation. It sees downstream 5 V VBUS and USB data; charge current and whether charging continues in Dev/Files mode depend on X5 PMIC/firmware policy. A USB 2.0 standard downstream port traditionally exposes only limited current before/after configuration, while BC1.2 charging signatures may conflict with active data depending on implementation. A USB-C input on the accessory can power the accessory and, through a deliberate power path, source X5 VBUS, but common sink-only dev boards cannot automatically pass power upstream/downstream safely. Do not use passive Y-cables or tie two 5 V sources together. [USB 2.0 specification](https://www.usb.org/document-library/usb-20-specification) [USB Type-C specification](https://www.usb.org/document-library/usb-type-cr-cable-and-connector-specification-release-24)

6. **High — mass-storage bridging has filesystem-corruption risk.** In Files mode the accessory becomes the sole SCSI initiator and can mount the X5-exported LUN, but the same FAT volume must not be concurrently writable by Rockbox and Linux. A Wi-Fi bridge should default to read-only, serialize all access, flush/unmount, issue safe-removal/eject semantics where supported, and only then ask the player to leave Files mode. Sharing a writable mount over SMB is unsafe until disconnect and local-remount behavior is tested under cable loss and power failure. The project already confirms Files mode uses BOT/SCSI and that LUN1 may be empty; bridge software must tolerate that topology. [USB Mass Storage Class Bulk-Only Transport](https://www.usb.org/document-library/mass-storage-class-specification-overview)

7. **Medium — CDC/vendor control is safer than writable MSC, but requires a bridge protocol.** The existing X5 host tools demonstrate useful Dev-mode control/vendor transfers. A Pi can port these with minimal change via libusb/PyUSB. ESP32-S3 can implement the same transfers, but if `0525:a4aa` is vendor-specific rather than standards-compliant CDC-ACM, Espressif’s CDC host class alone will not suffice; a custom host client is required. Start with read-only commands (`ping`, state, sector metadata), then add bounded file operations rather than remotely mounting the raw block device.

8. **Mechanical feasibility favors S3 for a fitted case, Pi for an external prototype.** A bare Zero 2 W plus connectors and protected power board is realistically a sidecar/backpack, not a small plug. An ESP32-S3 module and custom PCB can fit a much smaller rear clip, but RF keep-out, antenna clearance from the X5’s metalwork, USB cable strain relief, heat, battery clearance, and button/slot access must be measured from the actual player. A rigid plug directly supporting the accessory is mechanically unsafe; use a short flexible micro-USB cable and strain-relieved enclosure. USB-C can sensibly be the accessory’s external power/configuration receptacle, while the X5-facing lead remains the connector the player actually has.

## Candidate comparison

| Candidate | USB host + Wi-Fi | Protocol flexibility | Power design | Physical fit | Recommendation |
|---|---|---|---|---|---|
| ESP32-S3 module/custom PCB | Integrated FS OTG + 2.4 GHz | MSC/CDC supported; vendor class needs code | Must add protected 5 V VBUS switch and power path | Best final size | **Preferred final design** |
| ESP32-P4 + wireless companion | Capable USB; no integrated Wi-Fi | High, but dual-SoC complexity | Most complex | Largest MCU solution | Reject unless HS throughput is required |
| Raspberry Pi Zero 2 W | Linux USB host + onboard Wi-Fi | Best; MSC, CDC, libusb | Easy on bench; still needs controlled downstream VBUS | 65 × 30 mm board plus enclosure | **Preferred first functional prototype** |
| Small Linux SBC with native host-A port | Usually yes | Similar to Pi | Often easier VBUS than Zero | Usually thicker/larger | Viable bench alternative |

## Safest prototype sequence

1. **No custom power path initially:** externally power a Pi Zero 2 W and connect its host port to a reputable, externally powered USB 2.0 hub; connect the X5 as the hub’s downstream device. The hub supplies current-limited VBUS and avoids relying on an ambiguous Pi Zero 5 V backfeed path.
2. Confirm enumeration in Dev and Files modes. Log VID:PID, descriptors, configured current, X5 charge indication, and current at the hub’s X5 port. Do not infer battery charging from the icon alone; measure battery current/state over time.
3. Port only read-only Dev/vendor commands first. Then test read-only MSC mounting and clean unmount/eject. Keep NAND untouched and use the existing RAM-only Rockbox/recovery discipline.
4. Add Wi-Fi service with authentication; prefer an application protocol or SFTP-like file transfer over exporting the raw block device.
5. Only after protocol and current measurements, build an S3 carrier with: fused/current-limited 5 V VBUS switch, reverse-current blocking, ESD protection, VBUS sensing, short flexible X5 lead, and a separate USB-C sink input/power-path controller. Do not claim PD passthrough unless a real DRP/PD controller and source-capable power architecture are designed and validated.

## Sources

- Kept: [USB 2.0 specification](https://www.usb.org/document-library/usb-20-specification) — normative host/device, VBUS, and current framework.
- Kept: [USB Type-C specification](https://www.usb.org/document-library/usb-type-cr-cable-and-connector-specification-release-24) — normative Type-C role and CC framework.
- Kept: [Espressif ESP32-S3 USB Host API](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/usb_host.html) — primary host-stack documentation.
- Kept: [ESP-IDF USB Host examples](https://github.com/espressif/esp-idf/tree/master/examples/peripherals/usb/host) — primary implementation examples.
- Kept: [ESP32-P4 product page](https://www.espressif.com/en/products/socs/esp32-p4) — primary feature source, including wireless positioning.
- Kept: [Raspberry Pi Zero 2 W reduced schematic](https://datasheets.raspberrypi.com/rpizero2/raspberry-pi-zero-2-w-reduced-schematics.pdf) — primary board electrical reference.
- Kept: [Raspberry Pi Zero documentation](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#zero-series) — primary board documentation.
- Dropped: blogs, retailer pages, and forum wiring recipes — not fetched and not authoritative enough for a power-path safety recommendation.

## Gaps and residual risks

- **High:** exact X5 connector pinning, charger-detection circuitry, accepted current, and charge behavior during `a4aa`/`a4af` are not established here; inspect the exact X5 schematic if available and bench-measure before designing power hardware.
- **High:** this runtime could not fetch primary sources, so URLs and version-sensitive ESP-IDF support claims need a parent with working web tools to verify.
- **High:** writable MSC under unexpected disconnect remains a corruption hazard even with a Linux bridge.
- **Medium:** sustained S3 full-speed USB/Wi-Fi throughput and RAM pressure need a representative benchmark; do not select P4 solely from headline bus speed.
- **Medium:** RF performance against the actual X5 chassis and final battery runtime require physical prototypes.
- **Medium:** exposing control or storage over Wi-Fi adds authentication, update, and data-security obligations.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete role, power, protocol, charging, mechanical, and prototype findings with severity are recorded in <LOCAL_PATH>; review findings and residual risks are explicit."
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
      "result": "not-run",
      "summary": "Required research tools were unavailable in the child runtime configuration."
    }
  ],
  "validationOutput": [
    "Output and progress artifacts were written to the exact required paths.",
    "No project source files were edited."
  ],
  "residualRisks": [
    "Primary-source pages were not fetched or version-verified in-session.",
    "Exact X5 charging and VBUS behavior requires schematic review and bench measurement.",
    "Writable mass-storage bridging can corrupt the filesystem on concurrent access or disconnect."
  ],
  "noStagedFiles": true,
  "diffSummary": "Added only the required research and progress artifacts; no repository source changes.",
  "reviewFindings": [
    "high: X5 power/charging policy is unverified; do not connect improvised Y-cables or tied 5 V supplies.",
    "high: writable MSC sharing is unsafe until exclusive ownership and disconnect recovery are proven.",
    "high: web research tooling was unavailable, so cited primary sources require independent verification.",
    "medium: ESP32-S3 throughput and RF performance require bench validation.",
    "no code blockers because no source code was changed."
  ],
  "manualNotes": "Safest first prototype is Pi Zero 2 W plus an externally powered, protected USB 2.0 hub; safest compact target is ESP32-S3 with a designed VBUS power switch and reverse-current protection."
}
```
