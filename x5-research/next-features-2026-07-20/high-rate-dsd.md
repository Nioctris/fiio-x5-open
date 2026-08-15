# Research: Higher-rate USB audio and DSD on JZ4760B + PCM1792A FiiO X5

## Summary

Higher-rate PCM is technically plausible, but it is not a descriptor-only change. The present port is a live-validated **UAC1, high-speed, adaptive, 16-bit stereo, 44.1/48 kHz** implementation with a 192-byte allocation; 24/192 requires new USB framing, a real 24-bit PCM path, new clock solutions, and measured endpoint/CPU margin. DSD is much less certain: PCM1792A has a native DSD mode, but DoP is not directly understood by that DAC, and native DSD feasibility is blocked until the X5 PCB routing of the DAC's DSD pins is established.

Research-tool limitation: the child runtime did not provide the requested `web_search`/`fetch_content` tools. This brief therefore relies on repository implementation/live evidence plus stable primary-document URLs known in advance; claims requiring an unseen schematic or a fresh datasheet timing-table check are explicitly left open.

## Findings

1. **[High] USB bus bandwidth is ample; the current endpoint schedule and FIFO are the practical limits.** USB 2.0 high-speed is 480 Mbit/s and permits up to 1024 bytes per isochronous transaction, with up to three transactions per 125-µs microframe for a high-bandwidth endpoint. Stereo 24-bit PCM needs only 0.576 MB/s at 96 kHz and 1.152 MB/s at 192 kHz. However, the current X5 descriptor uses high-speed `bInterval=4` (one service opportunity per millisecond), and `fiiox5.h` fixes both advertised and allocated maximum packet size at 192 bytes. A 24/192 stream needs 1152 bytes per millisecond, which cannot fit one ordinary 1024-byte transaction. The JZ driver records a 512-byte EP1 FIFO, so merely raising `wMaxPacketSize` is also unsafe. A promising ordinary-bandwidth schedule is `bInterval=2` (250 µs): 24/192 is exactly 288 bytes/service; 32-bit subslots would be 384 bytes/service, both below 512 bytes. This must be verified against the controller's actual FIFO configuration and interrupt service time. [USB 2.0 Specification](https://www.usb.org/document-library/usb-20-specification) [Current descriptor/config](../../../../../../../../firmware/export/config/fiiox5.h) [JZ USB endpoint implementation](../../../../../../../../firmware/target/mips/ingenic_jz47xx/usb-jz4760.c)

2. **[High] The present class implementation is UAC1, not UAC2, and is structurally 16-bit.** `usb_audio.c` explicitly emits `bcdADC=0x0100`, Type-I PCM, two channels, two-byte subframes, 16-bit resolution. Its X5 receive ring is 128 × 1024 aligned bytes (about 128 KiB), but the DSP buffers and peak/capture paths assume 16-bit samples. The code comments discuss 192 kHz, yet the target deliberately advertises only the 44.1/48 kHz families. Higher-rate 16-bit is the least invasive first target; 24-bit requires descriptor alternatives and conversion/packing changes through USB receive, DSP/mixer, recording, meters, and AIC DMA. [USB Audio source](../../../../../../../../firmware/usbstack/usb_audio.c) [Target capabilities](../../../../../../../../firmware/export/config/fiiox5.h)

3. **[Medium] UAC1 can operate over USB 2.0 high speed, but UAC2 is the better long-term Windows interface only after a separate implementation effort.** UAC1 and UAC2 are not descriptor-compatible. Microsoft's inbox `usbaudio2.sys` is available beginning with Windows 10 version 1703; older Windows support favors UAC1 or a vendor driver. UAC2 adds clock entities and cleaner high-rate format/range description, but changing class version would require a new class driver/descriptors/control model and a fresh PID because Windows caches audio descriptors. The existing live Windows solution is adaptive OUT without feedback because the repository's asynchronous/feedback path did not work on the tested Windows 11 ARM64 host. Do not infer that UAC2 automatically fixes clock drift: endpoint synchronization and host-driver behavior still need testing. [Microsoft USB Audio 2.0 driver](https://learn.microsoft.com/en-us/windows-hardware/drivers/audio/usb-2-0-audio-drivers) [USB Audio Device Class documents](https://www.usb.org/document-library/audio-devices-rev-20-and-adopters-agreement) [Live Windows evidence](../../../../../../../../x5-research/USB_AUDIO_WINDOWS.md)

4. **[High] PCM1792A supports the desired PCM ceiling on paper, but board clocks and format setup remain unvalidated above 48 kHz.** TI specifies PCM input up to 200 kHz and 16/20/24-bit serial formats including 24-bit I2S. The repository's DAC definitions expose those formats and native DSD mode; the X5 currently programs register 18 to 24-bit I2S while the JZ AIC emits a 16-bit source stream. The target has only two validated rate cases: 44.1 kHz and 48 kHz. Each higher family needs a legal, measured MCLK/BCLK/LRCLK solution meeting both JZ PLL/divider constraints and PCM1792A system-clock ratios. Likely targets are 22.5792/24.576 MHz-class MCLK and 11.2896/12.288 MHz-class 64-fs BCLK at 176.4/192 kHz, but these values must not be assumed compatible until the exact divider semantics and PCM1792A timing table are checked. [TI PCM1792A datasheet](https://www.ti.com/lit/ds/symlink/pcm1792a.pdf) [X5 DAC control](../../../../../../../../firmware/target/mips/ingenic_jz47xx/fiio_x5/audiohw-fiio_x5.c) [PCM1792 driver](../../../../../../../../firmware/drivers/audio/pcm1792.c)

5. **[High] JZ AIC and DMA code need an end-to-end 24-bit audit.** The X5 initializes AIC output sample size to 16 bits and its playback DMA writes a 16-bit destination width, although the DMA source width is 32 bits. Cache maintenance is already explicit (`commit_discard_dcache_range`) and DMA uses physical addresses, which is the correct starting pattern. For 24-bit, establish whether AIC expects packed 24-bit words or 24-in-32 slots, then change output sample size, DMA widths/counting, mixer buffer representation, and USB unpacking consistently. Prefer 24-in-32 internally if the AIC supports it: packed 3-byte buffers make alignment, bursts, and cache-line ownership harder. [AIC setup](../../../../../../../../firmware/target/mips/ingenic_jz47xx/fiio_x5/audiohw-fiio_x5.c) [PCM DMA](../../../../../../../../firmware/target/mips/ingenic_jz47xx/pcm-jz4760.c) [Cache definitions](../../../../../../../../firmware/target/mips/ingenic_jz47xx/system-target.h)

6. **[High] USB DMA is not yet evidence for reliable high-rate isochronous operation.** The JZ USB driver only selects its DMA path for bulk endpoints; isochronous OUT therefore currently uses FIFO PIO. This avoided already observed USB-DMA defects in mass-storage testing (short receive trapping and a four-byte bulk-IN shift), but 4,000 or 8,000 PIO callbacks per second at shorter high-speed intervals could expose interrupt latency and cache pressure. The existing 48-kHz test—15,030 consecutive 192-byte packets with no drops—is valuable but does not prove 24/192. Measure IRQ time, queue extrema, dropped/overflow counters, and concurrent LCD/SD load before enabling audio recording or DSP. [JZ USB implementation](../../../../../../../../firmware/target/mips/ingenic_jz47xx/usb-jz4760.c) [Validated baseline](../../../../../../../../x5-research/USB_AUDIO_WINDOWS.md)

7. **[Blocker for native DSD] PCM1792A native DSD capability does not prove that this X5 can drive it.** The chip has a DSD interface mode (repository register 20 bit definitions agree), but native mode uses dedicated DSD data/clock inputs and different DAC behavior. The currently mapped board connection is conventional MCLK/BCLK/LRCLK/SDATA from JZ AIC. No reviewed evidence here establishes that the PCM1792A DSDL/DSDR/DSD clock pins are connected to controllable JZ pins, or connected at all. Obtain the X5 schematic, PCB continuity evidence, or stock-firmware pinmux writes before writing a native-DSD driver. If those pins are not routed, native DSD is a hardware blocker. [TI PCM1792A datasheet](https://www.ti.com/lit/ds/symlink/pcm1792a.pdf) [Repository DSD register definitions](../../../../../../../../firmware/export/pcm1792.h)

8. **[High] DoP is a transport convention, not a PCM1792A input mode.** DoP 1.1 places 16 DSD bits per channel in each 24-bit PCM frame and alternates `0x05/0xFA` marker bytes. DSD64 therefore uses 176.4-kHz/24-bit PCM transport; DSD128 uses 352.8-kHz/24-bit transport. PCM1792A predates DoP and its documented modes are PCM serial input or native DSD input; there is no basis to expect it to detect DoP on I2S. Passing DoP unchanged to the current PCM path would produce loud wideband noise. Firmware could detect DoP and unpack it only if the native DSD pins are controllable; otherwise DoP playback is not feasible as DSD. Detection must require long, channel-consistent marker runs and mute immediately on marker loss. [DoP open standard](https://dsd-guide.com/sites/default/files/white-papers/DoP_openStandard_1v1.pdf) [TI PCM1792A datasheet](https://www.ti.com/lit/ds/symlink/pcm1792a.pdf)

9. **[Medium] “Native DSD over UAC2” is not automatically class-compliant or driverless on Windows.** Microsoft's inbox UAC2 documentation lists supported PCM/IEC-61937-style formats but should not be read as a promise of generic DSD streaming. Commercial native-DSD paths commonly depend on vendor-specific descriptors, ASIO, or driver conventions. DoP64 over a normal 24/176.4 PCM alternate setting is the most host-compatible transport experiment, but it still needs on-device unpacking and native DAC wiring. [Microsoft USB Audio 2.0 driver](https://learn.microsoft.com/en-us/windows-hardware/drivers/audio/usb-2-0-audio-drivers)

## Recommended staged experiments

1. **Offline electrical gate (no audio):** identify PCM1792A DSD pins from the TI package table; map them against schematic/PCB and stock disassembly. Record “routed and controllable,” “strapped,” or “not connected.” Stop DSD work if not controllable.
2. **Local PCM clocks before USB:** add one RAM-only candidate per rate—88.2, 96, 176.4, then 192 kHz—initially 16-bit. Mute during PLL/divider changes; measure MCLK/BCLK/LRCLK with a logic analyzer and calculate ppm. Play a low-level sine, verify channel order and silent recovery. Reject any rate outside the DAC clock table or the project's 250-ppm policy.
3. **Synthetic USB sink:** with DAC muted, advertise one new PCM alternate setting and discard/check a deterministic host pattern. Prefer HS `bInterval=2`; test 288-byte 24/192 framing, then 384-byte 32-subslot framing if needed. Log actual packet-size histogram, missed microframes, IRQ load, ring extrema, and bus-reset recovery.
4. **End-to-end high-rate PCM:** first 16/96, 16/192, then 24/96 and 24/192 after the AIC/DMA format is proven. Run idle and worst-case LCD/SD loads separately; do not combine recording until streaming has margin.
5. **UAC2 as a separate PID/build:** implement clock source/range controls and alternate settings without removing the accepted UAC1 profile. Validate Windows 10 1703+, Windows 11, Linux, bus reset, shared/exclusive WASAPI, and rate switching.
6. **DoP detector only:** capture and validate marker/payload continuity while output remains muted. Deliberately corrupt markers and prove immediate mute/noise containment.
7. **Native DSD only after routing proof:** program PCM1792A DSD mode while muted, generate a documented DSD-silence pattern through the proven pins, scope all lines, then perform a bounded low-volume listening test. DSD128 remains a separate question requiring both DAC timing support and twice the serial rate.

## Sources

- Kept: [TI PCM1792A datasheet](https://www.ti.com/lit/ds/symlink/pcm1792a.pdf) — primary DAC formats, rates, clocks, and DSD interface.
- Kept: [USB 2.0 Specification](https://www.usb.org/document-library/usb-20-specification) — primary high-speed isochronous scheduling and transaction limits.
- Kept: [USB Audio Device Class documents](https://www.usb.org/document-library/audio-devices-rev-20-and-adopters-agreement) — primary UAC2 class model; repository source itself identifies its UAC1 basis.
- Kept: [Microsoft USB Audio 2.0 driver documentation](https://learn.microsoft.com/en-us/windows-hardware/drivers/audio/usb-2-0-audio-drivers) — authoritative Windows inbox-driver version and constraints.
- Kept: [DoP Open Standard 1.1](https://dsd-guide.com/sites/default/files/white-papers/DoP_openStandard_1v1.pdf) — transport framing and marker convention.
- Kept: repository files `firmware/usbstack/usb_audio.c`, `firmware/target/mips/ingenic_jz47xx/usb-jz4760.c`, `firmware/target/mips/ingenic_jz47xx/pcm-jz4760.c`, `firmware/target/mips/ingenic_jz47xx/fiio_x5/audiohw-fiio_x5.c`, and `x5-research/USB_AUDIO_WINDOWS.md` — current implementation and direct live evidence.
- Dropped: product reviews and forum claims — not needed and not primary evidence.
- Dropped: generic “UAC1 is limited to 96 kHz” claims — the class/bus relationship is more nuanced and host implementations vary.
- Dropped: claims that PCM1792A automatically decodes DoP — unsupported by the DAC documentation.

## Gaps / residual risks

- **Blocker:** no reviewed X5 schematic or continuity map for PCM1792A DSD pins.
- **High:** exact PCM1792A native-DSD rate/timing limits (especially DSD128) need confirmation directly from the timing tables before any candidate.
- **High:** JZ4760B AIC 24-bit slot behavior, maximum BCLK, and PLL/divider legal ranges were not verified from a locally accessible primary SoC datasheet.
- **High:** EP1's effective hardware FIFO allocation and behavior above 512-byte millisecond packets are not proven; use sub-millisecond scheduling instead of assuming high-bandwidth transactions.
- **Medium:** Windows behavior for each UAC1 high-rate alternate setting and any native-DSD convention remains empirical.
- **Medium:** current PIO isochronous interrupt cost at 4/8 kHz service frequency is unmeasured.

## Review findings

- `blocker: X5 hardware routing - native DSD cannot be scoped as feasible until PCM1792A DSD data/clock connectivity is proved.`
- `high: firmware/export/config/fiiox5.h - endpoint allocation is fixed at 192 bytes and only 44.1/48-kHz capabilities are exposed.`
- `high: firmware/usbstack/usb_audio.c - UAC1 descriptors and processing are fixed to stereo 16-bit samples.`
- `high: firmware/target/mips/ingenic_jz47xx/fiio_x5/audiohw-fiio_x5.c - only 44.1/48-kHz clocks and 16-bit AIC output are implemented.`
- `high: firmware/target/mips/ingenic_jz47xx/pcm-jz4760.c - DMA destination width/counting is configured for 16-bit AIC output.`
- `medium: firmware/target/mips/ingenic_jz47xx/usb-jz4760.c - isochronous traffic is PIO and high-rate IRQ/cache margin is unknown.`

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete severity-ranked findings identify affected repository paths; review-findings and residual-risks sections are included."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>",
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "web_search/fetch_content",
      "result": "not-run",
      "summary": "Unavailable in the child runtime; no web-dependent success is claimed."
    },
    {
      "command": "read repository implementation and live-evidence files",
      "result": "passed",
      "summary": "Reviewed USB descriptors, JZ USB endpoint path, PCM/AIC DMA, PCM1792 control, target config, and Windows live evidence."
    }
  ],
  "validationOutput": [
    "Output brief written to the authoritative requested path.",
    "No project source files were edited.",
    "Bandwidth calculations cross-checked: 24/192 stereo = 1,152,000 B/s; at 250 us = 288 B/service."
  ],
  "residualRisks": [
    "Native DSD routing on the X5 PCB is unknown and is a blocker.",
    "JZ4760B primary datasheet timing/slot constraints were not locally available.",
    "Fresh web retrieval of primary documents could not be performed because the required tools were unavailable.",
    "High-rate PIO isochronous CPU/cache margin is unmeasured."
  ],
  "noStagedFiles": true,
  "diffSummary": "Research artifacts only; no repository source changes.",
  "reviewFindings": [
    "blocker: X5 PCM1792A DSD-pin routing is unproved.",
    "high: fiiox5.h and usb_audio.c are limited to 192-byte, 16-bit UAC1 44.1/48-kHz operation.",
    "high: audiohw-fiio_x5.c and pcm-jz4760.c require new clock, sample-width, and DMA validation.",
    "medium: usb-jz4760.c uses PIO for isochronous traffic; high-rate service overhead is unknown."
  ],
  "manualNotes": "Primary-source URLs are supplied, but the runtime configuration prevented live web retrieval; all unresolved document and board questions are explicitly identified."
}
```
