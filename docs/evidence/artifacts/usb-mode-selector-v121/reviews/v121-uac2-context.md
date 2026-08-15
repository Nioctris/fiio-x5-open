# v121 UAC2 implementation context — FiiO X5, target-gated, no source edits

## Outcome and frozen scope

Build v121 from the **current v119 source**, not rejected v120. The DAC identity is to expose **UAC2 only** (no parallel UAC1 configuration/fallback), while retaining the v119/v118 data path and composite HID/X5 Link behavior:

- PCM only: signed little-endian, stereo, 16-bit;
- exactly 44.1/48/88.2/96 kHz;
- adaptive isochronous OUT, one data endpoint, no feedback endpoint;
- fixed DAP gain: no UAC Feature Unit, no USB mute/volume control;
- retain non-boot HID Consumer Control and 64-byte X5 Link Feature reports;
- fresh DAC PID; `0525:a4b2` is the next evident unused value (repository search found no product-identity use of `a4b2`);
- no fast PIO, LCD/UI, wheel, 24-bit, 176.4/192-kHz, DSD, AIC/DMA-width, or storage behavior changes.

The child runtime was misconfigured without the requested `web_search` and `intercom` tools. No live web-source attestation is claimed. The official Microsoft constraints used here are the ones already recorded locally in `x5-research/next-features-2026-07-20/high-rate-dsd.md:15,27,35,44`: Windows inbox UAC2 begins with Windows 10 1703, UAC2 requires a clock-entity/range-control model, changing class descriptors needs a fresh PID, and generic native DSD support must not be inferred. The local brief links the official Microsoft page: <https://learn.microsoft.com/en-us/windows-hardware/drivers/audio/usb-2-0-audio-drivers>.

## Source state and relevant evidence

### Current UAC1 implementation

- `firmware/usbstack/usb_audio.c:67-330` emits UAC1 descriptors. Material UAC1-only fields are:
  - AC protocol `0`, `bcdADC=0x0100`, AC collection list (`:67-92`);
  - terminal IDs input `1`, feature `2`, output `3` (`:94-129`);
  - fixed-gain X5 connects output directly to input and compiles the Feature Unit out (`:123-150`);
  - AS protocol `0`, UAC1 AS General with `bDelay/wFormatTag`, discrete 3-byte frequencies, and 9-byte UAC1 endpoint (`:152-231`);
  - UAC1 endpoint sampling-frequency control descriptor (`:276-285`).
- `firmware/usbstack/usb_audio_def.h:33-267` defines only UAC1 constants and packed structures. It cannot safely be reused by changing only `bcdADC`; UAC2 terminal, AS General, format, endpoint, and request layouts differ.
- `firmware/usbstack/usb_audio.c:1035-1110` handles UAC1 sample-rate `SET_CUR/GET_CUR` as **endpoint-recipient**, 3-byte values. UAC2 must replace this target path with **AudioControl-interface/entity-recipient** 4-byte clock controls and `GET_RANGE`.
- Shared transport/playback logic should remain untouched:
  - exact 16-bit DSP initialization at `usb_audio.c:1455-1463`;
  - adaptive alt-setting start/stop at `:954-1013`;
  - 16-bit stereo peak/capture/DSP processing at `:1626-1662`;
  - adaptive overflow behavior and immediate rearm at `:1669-1677`;
  - class-driver plumbing at `:1795-1811`.
- The rate-changing critical section in `usb_audio.c:1067-1078` is important: recording stops under `usb_record_rate_mutex` before the rate changes. Move/reuse this logic in the UAC2 Clock Source `SET_CUR`; do not duplicate a less-safe setter.
- Initialization currently selects the first `hw_freq_sampr[]` entry because Windows did not always send UAC1 `SET_CUR` (`usb_audio.c:1468-1475`). Preserve behavior unless UAC2 enumeration proves a reason to change it; changing the default is not in scope.

### X5 target and hardware envelope already proven offline

- `firmware/export/config/fiiox5.h:34-37` exposes exactly the four required rates.
- `fiiox5.h:94-100` enables fixed gain, HID/X5 Link and recording.
- `fiiox5.h:120-135` fixes adaptive mode, 384-byte descriptor/allocation MPS, and current DAC PID `a4b1`. At 96 kHz, `96,000 * 2 * 2 / 1000 = 384` bytes/ms.
- `firmware/target/mips/ingenic_jz47xx/usb-jz4760.c:297-305` provides 512-byte directional FIFOs. Isochronous receive is FIFO PIO (`:895-907,948-975`); do not introduce USB DMA or shorter intervals. Existing HS `bInterval=4` is one service opportunity/ms and remains sufficient.
- `x5-research/verify-port.py:371-461` already checks exact 384-byte MPS, <=512 FIFO, endpoint budget, 16-bit AIC/DMA and all four clock errors (<250 ppm). No AIC, PCM DMA, or clock change is needed for this task.

### Composite and mode handling

- With DAC selected, `firmware/usb.c:265-286` enables only Audio + HID among the selector functions. Other selector modes retain their existing PIDs and classes.
- Class order is HID before Audio (`firmware/usbstack/usb_core.c:272-292`; enum order follows `firmware/export/usb.h`). Therefore the expected DAC runtime allocation is:
  - interface 0: HID;
  - interface 1: UAC2 AudioControl;
  - interface 2: UAC2 AudioStreaming (alt 0/1);
  - EP1 IN (`0x81`): HID interrupt;
  - EP1 OUT (`0x01`): adaptive audio isochronous.
  Directional sharing is supported; endpoint allocation is per direction (`usb_core.c:710-738`) and JZ has independent IN/OUT state.
- `usb_core.c:830-841` concatenates enabled class descriptors in class order and computes configuration `bNumInterfaces/wTotalLength`. An Audio IAD inserted at the start of Audio's descriptor list will therefore occur after HID and immediately before AC interface 1, which is valid.
- Standard `SET_INTERFACE/GET_INTERFACE` is dispatched by interface range (`usb_core.c:742-787,1060-1094`); existing Audio `set_interface/get_interface` can remain.
- Class interface requests route by low byte of `wIndex` (`usb_core.c:742-750`). A UAC2 clock request with `wIndex=(CLOCK_ID << 8) | usb_interface` therefore routes correctly to Audio and can inspect the high-byte entity ID.
- EP0 shared data buffer is 256 bytes (`usb_core.c:499`), enough for the proposed 50-byte four-rate range response.

## Proposed target-gated UAC2 descriptor model

Use a target macro such as `FIIO_X5_USB_AUDIO_UAC2` in `fiiox5.h`. Keep the generic UAC1 code path unchanged under the inverse branch. Do **not** make all Rockbox USB Audio targets UAC2.

To make stale Feature Unit requests unambiguously invalid while minimizing entity churn, preserve current IDs and leave ID 2 unused:

```text
Input Terminal       ID 1  (USB Streaming, stereo)
Feature Unit         ID 2  (reserved/absent; never describe or handle)
Output Terminal      ID 3  (Headphones, source ID 1)
Clock Source         ID 4  (single internal programmable source)
```

### Exact packed structures to add in `usb_audio_def.h`

Names may follow project style, but wire fields/sizes should be exact:

```c
struct usb_uac2_ac_header {             /* 9 bytes */
    uint8_t  bLength;
    uint8_t  bDescriptorType;           /* CS_INTERFACE */
    uint8_t  bDescriptorSubType;        /* HEADER = 0x01 */
    uint16_t bcdADC;                    /* 0x0200 */
    uint8_t  bCategory;
    uint16_t wTotalLength;              /* all AC class-specific descriptors */
    uint8_t  bmControls;
} __attribute__((packed));

struct usb_uac2_clock_source {          /* 8 bytes */
    uint8_t bLength;
    uint8_t bDescriptorType;            /* CS_INTERFACE */
    uint8_t bDescriptorSubType;         /* CLOCK_SOURCE = 0x0a */
    uint8_t bClockID;                   /* 4 */
    uint8_t bmAttributes;               /* type=internal programmable (0x03) */
    uint8_t bmControls;                 /* frequency control RW = 0x03 */
    uint8_t bAssocTerminal;             /* 0 */
    uint8_t iClockSource;               /* 0 */
} __attribute__((packed));

struct usb_uac2_input_terminal {        /* 17 bytes */
    uint8_t  bLength;
    uint8_t  bDescriptorType;
    uint8_t  bDescriptorSubType;        /* INPUT_TERMINAL = 0x02 */
    uint8_t  bTerminalID;               /* 1 */
    uint16_t wTerminalType;             /* USB streaming = 0x0101 */
    uint8_t  bAssocTerminal;             /* 0 */
    uint8_t  bCSourceID;                /* 4 */
    uint8_t  bNrChannels;               /* 2 */
    uint32_t bmChannelConfig;            /* FL|FR = 0x00000003 */
    uint8_t  iChannelNames;              /* 0 */
    uint16_t bmControls;                 /* 0 */
    uint8_t  iTerminal;                  /* 0 */
} __attribute__((packed));

struct usb_uac2_output_terminal {       /* 12 bytes */
    uint8_t  bLength;
    uint8_t  bDescriptorType;
    uint8_t  bDescriptorSubType;        /* OUTPUT_TERMINAL = 0x03 */
    uint8_t  bTerminalID;               /* 3 */
    uint16_t wTerminalType;             /* headphones = 0x0302 */
    uint8_t  bAssocTerminal;             /* 0 */
    uint8_t  bSourceID;                 /* 1, direct: no Feature Unit */
    uint8_t  bCSourceID;                /* 4 */
    uint16_t bmControls;                 /* 0 */
    uint8_t  iTerminal;                  /* 0 */
} __attribute__((packed));

struct usb_uac2_as_general {            /* 16 bytes */
    uint8_t  bLength;
    uint8_t  bDescriptorType;
    uint8_t  bDescriptorSubType;        /* AS_GENERAL = 0x01 */
    uint8_t  bTerminalLink;             /* input terminal ID 1 */
    uint8_t  bmControls;                /* 0 */
    uint8_t  bFormatType;               /* FORMAT_TYPE_I = 1 */
    uint32_t bmFormats;                 /* PCM bit = 0x00000001 */
    uint8_t  bNrChannels;               /* 2 */
    uint32_t bmChannelConfig;            /* FL|FR = 3 */
    uint8_t  iChannelNames;              /* 0 */
} __attribute__((packed));

struct usb_uac2_format_type_i {         /* 6 bytes */
    uint8_t bLength;
    uint8_t bDescriptorType;
    uint8_t bDescriptorSubType;         /* FORMAT_TYPE = 0x02 */
    uint8_t bFormatType;                /* FORMAT_TYPE_I = 1 */
    uint8_t bSubslotSize;               /* 2 */
    uint8_t bBitResolution;             /* 16 */
} __attribute__((packed));

struct usb_uac2_as_iso_endpoint {       /* 8 bytes */
    uint8_t  bLength;
    uint8_t  bDescriptorType;           /* CS_ENDPOINT */
    uint8_t  bDescriptorSubType;        /* EP_GENERAL = 0x01 */
    uint8_t  bmAttributes;              /* 0: no endpoint freq/pitch control */
    uint8_t  bmControls;                /* 0 */
    uint8_t  bLockDelayUnits;            /* 0 */
    uint16_t wLockDelay;                /* 0 */
} __attribute__((packed));
```

Also add scoped UAC2 constants: protocol `0x20`, `CLOCK_SOURCE=0x0a`, request `CUR=0x01`, `RANGE=0x02`, Clock Frequency selector `0x01`, PCM format bitmap bit 0, and two-bit control encoding. Avoid reusing UAC1 `USB_AC_GET_REQ` composition: UAC2 request direction is in `bmRequestType`, while `bRequest` itself is `CUR` or `RANGE`.

### Exact descriptor sequence and values

For the expected HID-first runtime numbering, Audio's `get_config_descriptor()` should emit:

1. **IAD, 8 B:** `bFirstInterface=1`, `bInterfaceCount=2`, function class Audio `0x01`, function subclass undefined `0x00`, function protocol UAC2 `0x20`, string 0.
2. **AC standard interface, 9 B:** interface 1, alt 0, zero endpoints, class/subclass/protocol `01/01/20`.
3. **UAC2 AC header, 9 B:** `bcdADC=0x0200`; choose and document a defensible function category (the implementation planner should verify the exact USB-IF category value; do not silently copy a UAC1 field); `wTotalLength=46`; controls 0.
4. **Clock Source, 8 B:** ID 4, internal programmable, frequency RW, no validity control advertised.
5. **Input Terminal, 17 B:** ID 1, type `0x0101`, clock 4, 2 channels, FL/FR mask 3, no controls.
6. **Output Terminal, 12 B:** ID 3, Headphones `0x0302`, source 1, clock 4, no controls.
7. **AS alt 0, 9 B:** interface 2, zero endpoints, `01/02/20`.
8. **AS alt 1, 9 B:** interface 2, one endpoint, `01/02/20`.
9. **UAC2 AS General, 16 B:** terminal link 1, Type I, PCM bitmap 1, stereo FL/FR.
10. **Type I Format, 6 B:** 2-byte subslot, 16 valid bits. No rates belong here in UAC2.
11. **Standard endpoint, 7 B:** allocated OUT address (expected `0x01`), isochronous/adaptive/data (`bmAttributes=0x09`), `wMaxPacketSize=384`, HS `bInterval=4` (FS 1 if the existing dual-speed behavior is retained). Unlike UAC1, do not emit `bRefresh/bSynchAddress` in this descriptor.
12. **UAC2 class-specific endpoint, 8 B:** attributes/controls/lock fields zero.

Audio descriptor total is **118 B**. AC class-specific total is **46 B**. With current HID descriptors (25 B) and configuration descriptor (9 B), configuration total should be **152 B**, `bNumInterfaces=3`. These totals should be asserted by tests rather than trusted as comments.

No Feature Unit descriptor/entity or control is present. This preserves fixed hardware gain. Windows shared mode may still attenuate PCM in software (`x5-research/X5_LINK.md:31-39`); the product claim remains “host controls cannot alter DAP gain,” not “Windows volume cannot alter samples.”

## UAC2 request flows

All requests below are **class, interface recipient**, addressed to AC interface 1 with Clock Source ID 4 in the high byte of `wIndex`:

### `SET_CUR` clock frequency

```text
bmRequestType = 0x21 (Host-to-device | Class | Interface)
bRequest      = 0x01 (CUR)
wValue        = 0x0100 (Clock Frequency selector 1, channel 0)
wIndex        = (4 << 8) | usb_interface
wLength       = 4
data           = uint32 little-endian Hz
```

Require exact direction/type/recipient, AC interface low byte, entity 4, selector/channel, `wLength==4`, and `reqdata_size==4`. Accept only 44100, 48000, 88200, or 96000; do not nearest-match malformed/unadvertised input. Under `usb_record_rate_mutex`, stop capture before changing rate exactly as current `usb_audio.c:1067-1078`, then call the existing playback-frequency setter and ACK zero length. Unsupported or malformed requests must STALL and must never reach `global_status`, `setvol()`, UI, or hardware-gain code.

### `GET_CUR` clock frequency

```text
bmRequestType = 0xA1 (Device-to-host | Class | Interface)
bRequest      = 0x01 (CUR)
wValue/index  = same as above
wLength       = 4
response       = current Hz as uint32 little-endian
```

Validate every setup field and response capacity; return exactly four bytes (subject only to standard control-transfer truncation).

### `GET_RANGE` clock frequency

```text
bmRequestType = 0xA1
bRequest      = 0x02 (RANGE)
wValue/index  = same clock-frequency target
response:
  uint16 wNumSubRanges = 4
  four { uint32 dMIN, uint32 dMAX, uint32 dRES }
```

Represent each supported rate as one discrete singleton, in a documented stable order:

```text
{44100,44100,0}, {48000,48000,0},
{88200,88200,0}, {96000,96000,0}
```

Full response size is `2 + 4*12 = 50` bytes, within EP0's 256-byte buffer. Correctly handle a host `wLength` shorter than 50 by returning at most the requested length; do not write beyond `reqdata_size`. Reject `SET_RANGE`, endpoint-recipient sampling-frequency requests, wrong entities/selectors/channels, and all Feature Unit IDs.

### Fixed-gain and alt-setting flow

- No UAC2 mute/volume request is valid because there is no Feature Unit. Entity ID 2 and unknown IDs STALL.
- `SET_INTERFACE AS,0` stops playback; `SET_INTERFACE AS,1` starts/rearms; other alts STALL. Existing implementation at `usb_audio.c:954-1013` already does this.
- Bus/configuration lifecycle remains `init_connection -> alt0 -> set clock/default`, then normal class disconnect. HID lifecycle and reports are independent.

## Device/IAD handling decision and pitfall

`usb_ch9.h:180,404-417` already defines `USB_DT_INTERFACE_ASSOCIATION` and its packed structure, so no new Chapter 9 structure is needed.

However, `usb_core.c:92-118` currently hardcodes device class/subclass/protocol `00/00/00`, and the qualifier independently hardcodes zeros at `:133-143`. Microsoft's documented IAD composite convention uses `EF/02/01`. Because only selector DAC mode has an IAD audio function, setting this triplet globally in `fiiox5.h` would also misdescribe Dev/Files/Charging.

Likely robust solution:

- add a narrowly scoped core setter that updates **both** device descriptor and qualifier class/subclass/protocol;
- in FiiO X5 mode selection (`firmware/usb.c:109-120,265-286`), set `EF/02/01` for DAC and restore `00/00/00` for all other modes before attach;
- retain per-mode fresh PID setting in the same transition;
- verify the descriptors after repeated DAC↔Dev/Files/Charging switches so the composite triplet never leaks to a non-DAC identity.

This is a compatibility-sensitive point. If the implementer elects to retain device-level `00/00/00`, that must be an explicit, tested decision based on Windows 10/11 binding evidence, not an accidental omission. In either case the UAC2 Audio IAD itself is required in the candidate descriptor plan.

## Likely files

### Expected implementation edits

1. `firmware/export/config/fiiox5.h`
   - add target UAC2 gate;
   - change only DAC PID to fresh `0xa4b2`;
   - retain exact four rates, 384 MPS, adaptive mode, fixed gain, HID/X5 Link.
2. `firmware/usbstack/usb_audio_def.h`
   - add packed UAC2 constants/structures without changing generic UAC1 definitions.
3. `firmware/usbstack/usb_audio.c`
   - target-gated UAC2 IAD/AC/AS descriptor branch;
   - target-gated Clock Source CUR/RANGE request path;
   - reuse unchanged transport, adaptive receive, DSP, recording serialization, debug snapshot and alt lifecycle.
4. `firmware/usbstack/usb_core.c` and `firmware/export/usb_core.h`
   - only if implementing dynamic `EF/02/01` composite device/qualifier class setter.
5. `firmware/usb.c`
   - only for DAC-mode class-triplet switch/reset; existing driver/PID selection remains the pattern.
6. `x5-research/verify-port.py`
   - replace UAC1 textual assumptions with UAC2 descriptor/entity/request invariants while retaining all existing X5 safety, clock, FIFO, HID, recovery and no-fast-autostart checks.
7. `x5-research/check-windows-usb-audio.ps1`
   - add/update a v121 profile for PID `A4B2` and require Microsoft `usbaudio2` specifically rather than permissive `usbaudio2?`.
8. `x5-research/x5-link.py`
   - update the DAC Link PID constant from `A4B1` to `A4B2`, or support an explicit candidate PID without weakening collection/report matching.
9. A focused host-side descriptor/control test (new file is preferable, e.g. `x5-research/test_uac2_descriptors.py`) and existing `x5-research/test_x5_link.py` retained unchanged unless PID coupling requires adjustment.

### Documentation/build records required if a candidate is created

Per `AGENTS.md`, use new immutable `build/usb-mode-selector-v121/` and `artifacts/usb-mode-selector-v121/`; update `x5-research/BUILD_STATUS.md`, `SUMAR.md`, `AGENTS.md` current-state text, and artifact README in the same implementation turn. Do not overwrite v119/v120 artifacts. No hardware launch is implied by implementation.

## Focused verifier/test additions

The current verifier is source-fragment heavy (`verify-port.py:113-178,365-461,1078-1175`). Add checks that discriminate a real UAC2 implementation:

1. Target gate exists and non-X5 UAC1 branch still has `bcdADC=0x0100`/old request path.
2. X5 branch has one Audio IAD, `bcdADC=0x0200`, protocol `0x20` on IAD/AC/AS, and exact 46/118-byte totals.
3. Exact packed `sizeof` assertions: 9/8/17/12/16/6/8 listed above.
4. Parsed descriptor graph is `Clock4 -> Input1 -> Output3`, no Feature Unit, exactly stereo FL/FR, Type I PCM, 2-byte subslot/16 bits.
5. Standard endpoint is 7 bytes, adaptive OUT, MPS 384, HS interval 4; no feedback endpoint and no UAC1 endpoint sampling-frequency control descriptor.
6. Runtime-composed topology expectation: HID interface 0 + IAD Audio interfaces 1/2, configuration `bNumInterfaces=3`, endpoint addresses `81/01`, expected total 152.
7. UAC2 request tests for exact setup packets:
   - all four `SET_CUR` values accepted;
   - unadvertised 32000/192000, wrong length/direction/interface/entity/selector/channel rejected;
   - `GET_CUR` returns 4-byte LE exact current rate;
   - `GET_RANGE` parses to exactly four singleton ranges and safely truncates for short `wLength`;
   - legacy endpoint-recipient UAC1 frequency request and stale FU entity 2 rejected.
8. Compiled `usb_audio.o` still lacks `feature_unit_set_volume` and `feature_unit_set_mute`; no `global_status`/`setvol` reachability in the UAC2 branch.
9. Preserve existing checks: exact 384-byte/FIFO margin, 16-bit DSP/AIC/DMA, four clock solutions, recorder mutex transition, HID reports/no volume usages/atomic release, X5 Link malformed report tests, EP0 short-OUT rejection, reset behavior, protected recovery, entry/ABI/no undefined/no NAND symbols, exact ZIP image.
10. Assert `FIIO_X5_LCD_FAST_PIO_AUTOSTART` absent and no v120 fast-probe change. No LCD/UI/button file should differ from v119 for v121.

Useful offline commands after implementation:

```bash
export PATH=/opt/rockbox-toolchain/bin:$PATH
python3 x5-research/x5-link.py self-test
python3 x5-research/test_x5_link.py
python3 x5-research/test_uac2_descriptors.py   # if added
python3 x5-research/verify-port.py --help
# then full verifier against fresh v121 app/selector and boot build
mipsel-elf-readelf -h -A build/usb-mode-selector-v121/rockbox.elf
mipsel-elf-nm -u build/usb-mode-selector-v121/rockbox.elf
mipsel-elf-nm build/usb-mode-selector-v121/firmware/usbstack/usb_audio.o
```

Use `git diff --ignore-space-at-eol` because repository status contains extensive line-ending noise.

## Future RAM-only validation contract (not authorized by this context task)

1. Fresh ROM/self-test, park/hash recovery, full-byte payload verification; never flash/write/erase NAND.
2. Select DAC and cold-enumerate fresh `0525:a4b2` as a healthy composite with:
   - Microsoft `usbaudio2` audio child, ProblemCode 0;
   - HID Consumer and vendor collection present;
   - no UAC1 audio child/fallback and no Feature Unit.
3. Capture descriptors using a host parser (`lsusb -v` while attached for read-only inspection, plus Windows PnP output). Confirm 3 interfaces, Audio IAD, Clock Source and exact four ranges.
4. Test shared and exclusive WASAPI separately at 44.1/48/88.2/96; for each require correct UI-reported rate, sustained clean playback, `frames_dropped=0`, no underflow/overflow, and bounded queue depth. Rate-switch repeatedly, including recorder armed/running cancellation semantics.
5. Move Windows volume slider and verify X5 displayed/hardware gain remains unchanged; separately verify X5 volume keys remain local and do not emit HID volume.
6. Re-run Play/Pause/Next/Previous/Stop/FF/Rewind press+release behavior and X5 Link Unicode/boundary/malformed/reconnect tests.
7. Exercise bus reset/re-enumeration and DAC↔Dev↔DAC switching; verify device class triplet and PID reset correctly for every mode.
8. No `fast-on`, no animation, no wheel experiment, no 24-bit/high-rate/DSD test. Stop on enumeration fault, audio defect, drop/underflow/overflow, stuck HID control, gain mutation, or recovery degradation.
9. Controlled recovery to `fee1:dead` and compare all 12,692 parked bytes to the audited hash.

## Pitfalls / review findings

- **blocker — `firmware/usbstack/usb_audio.c:67-328`:** changing only `bcdADC` is invalid; essentially every class-specific UAC2 descriptor shape differs from current UAC1.
- **high — `firmware/usbstack/usb_audio.c:1035-1110`:** UAC1 rates are endpoint-recipient 24-bit values. UAC2 rates must be Clock Source interface/entity controls with 32-bit CUR and a RANGE response.
- **high — `firmware/usbstack/usb_audio_def.h:53-267`:** existing structs encode UAC1 widths (`uint16` channel map, collection header, 9-byte endpoint, discrete frequency list). Reusing them would silently produce malformed wire descriptors.
- **high — `firmware/usbstack/usb_core.c:92-143`:** device and qualifier class triplets are hardcoded separately. IAD composite handling must update both and must not leak DAC values into selector Dev/Files/Charging.
- **high — `firmware/usbstack/usb_audio.c:1379-1423`:** current fixed-gain branch rejects every AC entity request. UAC2 must permit Clock Source ID 4 controls while continuing to reject absent Feature Unit ID 2 and every gain selector.
- **high — `firmware/usbstack/usb_audio.c:1067-1078`:** rate transition and recorder cancellation are serialized today; the UAC2 setter must preserve that exact ordering.
- **medium — `firmware/usbstack/usb_core.c:272-292,830-841`:** HID precedes Audio, so hardcoded IAD/interface numbers would be wrong. Always fill them from `usb_interface`.
- **medium — `x5-research/check-windows-usb-audio.ps1:13-16`:** current checker targets old PID `A4A9` and accepts either `usbaudio` or `usbaudio2`; it cannot attest v121 UAC2.
- **medium — `x5-research/verify-port.py:395-401`:** current source-text checks reference feedback symbols even though adaptive mode compiles them out. New UAC2 checks should inspect compiled descriptors/symbols where feasible, not merely dead source branches.
- **medium — Microsoft support floor:** inbox UAC2 means Windows 10 1703+; older Windows is outside this UAC2-only PID's supported driverless contract.

## Residual risks / decisions requiring evidence

- Exact UAC2 `bCategory` value and the final device-level IAD triplet policy should be confirmed against the USB-IF UAC2 specification and current Microsoft page by a parent/worker with functioning web tools before freezing descriptors.
- UAC2 compliance does not prove that Windows will bind the composite on this controller; fresh-PID Windows enumeration is mandatory.
- v118's four-rate transport is offline-only; neither 88.2 nor 96 kHz has live Windows/hardware qualification.
- Adaptive OUT remains empirical. UAC2 does not automatically correct drift or improve the existing PIO transport.
- v119 is live-validated primarily as Dev/LCD instrumentation; v116 remains the live audio baseline. A v121 success cannot be inferred from v119's live result.

## Compact meta-prompt for the implementation worker

**Goal:** Implement and package a fresh-PID FiiO X5 v121 whose DAC mode is UAC2-only and composite with unchanged HID/X5 Link, while all non-X5 USB Audio remains UAC1 and all v119 non-audio behavior remains unchanged.

**Evidence/constraints:** Use the exact descriptor graph, sizes, order and Clock Source CUR/RANGE flow above. Preserve 16-bit stereo 44.1/48/88.2/96, adaptive OUT/MPS384/HS interval4, fixed gain/no Feature Unit, recorder transition mutex, HID/X5 Link and protected recovery. Base on current source/v119, never v120. No fast PIO/UI/wheel/24-bit/176.4/192/DSD/storage/NAND changes. Use new versioned build/artifact paths and record the candidate in mandatory ledgers.

**Success:** Parsed descriptors are internally exact UAC2 with Audio IAD and Clock Source; all malformed/stale gain controls STALL; four rates and GET_RANGE are exact; generic UAC1 is unchanged; verifier/host tests/build/ABI/symbol/no-NAND/package checks pass; checker targets `0525:a4b2`/Microsoft `usbaudio2`; no hardware launch is claimed unless separately authorized.

**Validation:** Run focused descriptor/control tests, X5 Link tests, full `verify-port.py`, ELF/ABI/undefined/NAND checks, exact ZIP embedding and diff review. If live testing is later authorized, use only the RAM/recovery contract above.

**Stop/escalate:** Stop for uncertainty about UAC2 `bCategory`, device-level IAD class policy, any required endpoint/transport change, any scope expansion, or any failed recovery/safety invariant. The configured `intercom` tool is unavailable in this child runtime; parent coordination is required for those decisions.

**Resolved assumptions:** Fresh PID candidate is `a4b2`; HID is interface 0 and Audio interfaces 1/2 under current class order; single Clock Source ID 4; absent Feature Unit ID 2 remains invalid; four singleton rate ranges; no UAC1 fallback in v121 DAC identity.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "The handoff contains severity-ranked concrete findings with file paths/line numbers, exact proposed UAC2 descriptor structures/entities/request flows, likely files, focused validation, reviewFindings, and residualRisks."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "read/search current USB Audio, descriptor, core/composite, X5 config/HID/JZ USB, verifier/tests, artifact and research files",
      "result": "passed",
      "summary": "Reviewed current v119/v118 implementation paths and captured line-numbered evidence."
    },
    {
      "command": "git status --short and git diff --ignore-space-at-eol for scoped source files",
      "result": "passed",
      "summary": "Observed the documented noisy working tree and inspected scoped semantic context; no project source edit was made by this task."
    },
    {
      "command": "repository search for product PID a4b2",
      "result": "passed",
      "summary": "No existing FiiO X5 product-identity use of a4b2 was found."
    },
    {
      "command": "web_search/intercom",
      "result": "not-run",
      "summary": "Unavailable due to the child tool configuration error; no live external-source verification is claimed."
    }
  ],
  "validationOutput": [
    "Current descriptor/control path is conclusively UAC1 and cannot be converted by bcdADC alone.",
    "Proposed Audio descriptors total 118 bytes; AC class-specific total 46 bytes; current HID plus configuration implies 152-byte composite total and 3 interfaces.",
    "Four-rate UAC2 RANGE payload is 50 bytes and fits the existing 256-byte EP0 control buffer.",
    "No source, build, artifact, device, card, or NAND operation was performed."
  ],
  "residualRisks": [
    "Exact UAC2 bCategory and final Microsoft IAD device-class policy need primary-source confirmation by a runtime with web access.",
    "v118 88.2/96-kHz transport remains offline-only and UAC2 composite binding is untested.",
    "Adaptive OUT drift and isochronous PIO margin remain empirical.",
    "The repository working tree contains extensive pre-existing modified/untracked files and line-ending noise."
  ],
  "noStagedFiles": true,
  "diffSummary": "Context artifact only; no project source or test files edited.",
  "reviewFindings": [
    "blocker: firmware/usbstack/usb_audio.c:67-328 - bcdADC-only conversion would emit malformed UAC2 descriptors.",
    "high: firmware/usbstack/usb_audio.c:1035-1110 - sample-rate control must move from UAC1 endpoint 24-bit CUR to UAC2 Clock Source 32-bit CUR/RANGE.",
    "high: firmware/usbstack/usb_core.c:92-143 - device and qualifier IAD composite class policy must be coherent and mode-scoped.",
    "high: firmware/usbstack/usb_audio.c:1379-1423 - permit only Clock Source controls while keeping the absent Feature Unit/gain path unreachable.",
    "medium: x5-research/check-windows-usb-audio.ps1:13-16 - current checker cannot attest fresh-PID UAC2 binding."
  ],
  "manualNotes": "The requested web and intercom tools were unavailable. Local official-source summaries were used and unresolved primary-source details are explicitly escalated."
}
```
