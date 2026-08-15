# Code Context

## Files Retrieved
1. `firmware/usbstack/usb_audio.c` (lines 90-171, 386-392, 1065-1178, 1180-1377, 1403-1410) - UAC1 Feature Unit descriptors and the current host mute/volume path.
2. `firmware/usbstack/usb_hid.c` (lines 51-129, 384-515, 570-757, 760-832) - existing keyboard/Consumer Control HID composition, report sender, EP0 SET_REPORT handling, and interrupt-IN allocation.
3. `firmware/usbstack/usb_hid.h` (lines 20-31) - public `usb_hid_send()` API.
4. `firmware/usb.c` (lines 89-122, 151-192, 263-309) - X5 mode/PID selection and per-mode class-driver enablement.
5. `firmware/export/config/fiiox5.h` (lines 90-145) - X5 feature flags, endpoint budget, adaptive audio, and current explicit HID disable.
6. `firmware/export/config.h` (lines 1374-1428) - generic rules deriving `USB_ENABLE_HID`, audio, serial, and charging classes.
7. `apps/fiiox5_usb_ui.c` (lines 1-220, 399-627, 627-730) - DAC dashboard and its action loop.
8. `apps/keymaps/keymap-xduoox3.c` (lines 50-94) - X5 WPS play/previous/next/volume actions used by the DAC screen.
9. `firmware/target/mips/ingenic_jz47xx/fiio_x5/button-target.h` (lines 6-31) - physical button aliases (`BUTTON_PLAY == BUTTON_SELECT`).
10. `firmware/target/mips/ingenic_jz47xx/usb-jz4760.c` (lines 117-254) - existing device vendor requests (diagnostics/recovery), currently target-driver-owned.
11. `x5-research/verify-port.py` (lines 350-389, 1000-1043) - verifier assumptions that currently require HID disabled and require host volume to mutate device volume after the first request.
12. `firmware/SOURCES` (lines 954-960) and `apps/SOURCES` (lines 50-56) - relevant sources are already compiled when their class/config guards permit.

## Key Code

### Current volume behavior violates the requested invariant

`feature_unit_set_mute()` and `feature_unit_set_volume()` in `firmware/usbstack/usb_audio.c:1065-1178` assign `global_status.volume` and call `setvol()`:

```c
global_status.volume = sound_min(SOUND_VOLUME);
setvol();
...
global_status.volume = usb_audio_volume_to_db(value, ...);
setvol();
```

The X5-only `preserve_device_volume` merely ignores the first host volume SET; later host requests deliberately change the DAP volume. GET_CUR and mute state also read `sound_current(SOUND_VOLUME)` (`usb_audio.c:1180-1231`), so there is no independent USB endpoint state.

Minimal correction: create DAC-session-local host volume/mute state in `usb_audio.c`, initialize it at connection, answer Feature Unit GETs from it, and make SETs update only that state. Do not assign `global_status.volume`, `global_settings.volume`, or call `setvol()` through a path that persists/mutates the DAP setting. If host attenuation must remain audible, apply it in the USB playback DSP/PCM path or through a clearly session-local hardware attenuation layer, then restore the unchanged DAP hardware volume on disconnect. Muting must also be independent; `tmp_saved_vol` is currently global-hardware state, not a safe host mute model.

### HID Consumer Control already exists

`usb_hid.c:430-450` emits a Consumer Control report descriptor. `usb_hid_send(HID_USAGE_PAGE_CONSUMER, id)` queues both press and release reports (`usb_hid.c:786-825`). Required usages already exist in `usb_hid_usage_tables.h` and are used by `apps/usb_keymaps.c:55-61`:

- `HID_CONSUMER_USAGE_PLAY_PAUSE`
- `HID_CONSUMER_USAGE_SCAN_NEXT_TRACK`
- `HID_CONSUMER_USAGE_SCAN_PREVIOUS_TRACK`

In `fiiox5_usb_dac_screen()` (`apps/fiiox5_usb_ui.c:627-730`), map `ACTION_WPS_PLAY`, `ACTION_WPS_SKIPNEXT`, and `ACTION_WPS_SKIPPREV` directly to those calls. The WPS keymap already generates release actions for the physical keys (`keymap-xduoox3.c:71-78`). Do not route them through the general USB HID action screen.

Conflict: under `FIIO_X5_USB_RECORDING`, `ACTION_WPS_PLAY` currently starts/stops recording (`fiiox5_usb_ui.c:671-694`). The approved scope must decide precedence; the requested contract implies play must become HID in DAC mode, so recording needs another explicit action or removal from this screen, not an overloaded play key.

### Class composition must change only for DAC

Current selector composition in `usb_configure_drivers()` (`firmware/usb.c:263-281`) enables audio alone for DAC. Add HID only when `dac` is true. Leave Files, Dev, and Charging compositions unchanged.

Current blockers in `fiiox5.h:115-125`:

```c
#define USB_HAS_ISOCHRONOUS
#define USB_DISABLE_HID
#define USB_AUDIO_ADAPTIVE_MODE
#define USB_NUM_ENDPOINTS 3
```

Generic config enables HID only with `USB_HAS_INTERRUPT` and absent `USB_DISABLE_HID` (`config.h:1398-1408`). Thus the candidate must enable target interrupt support and remove/replace `USB_DISABLE_HID`. Adaptive audio describes one isochronous OUT endpoint (`usb_audio.c:139-171`); HID adds one interrupt IN endpoint. The hardware allocation is by endpoint number plus direction, but this must be proven offline because the verifier currently documents HID as disabled “to reserve the feedback IN endpoint,” an assumption inconsistent with the active adaptive (no feedback endpoint) configuration.

### Bounded X5 Link metadata channel

Lowest-scope architecture: add one dedicated vendor-defined HID **Output report** with a fixed compile-time maximum (recommend <=64 bytes including report ID/version/type/length/sequence). Receive it through HID class `SET_REPORT` on EP0, not through a new endpoint. `usb_hid_set_report()` (`usb_hid.c:591-650`) already validates report type, report ID, interface, and exact length, but currently accepts only the two-byte keyboard LED report and discards it.

Required safeguards:

- unique report ID and vendor usage page; do not repurpose keyboard LED output;
- exact `wLength`, `reqdata_size >= wLength`, explicit payload length <= fixed capacity;
- protocol version/type and monotonically copied sequence field;
- copy into a fixed-size double-buffer<HOST_MOUNT>shot under a short IRQ-safe or mutex-protected handoff; no allocation and no host-provided string operations;
- sanitize/terminate display fields and have the UI consume only a copied snapshot;
- clear validity on disconnect/mode exit; rate-limit redraws in the existing 20 Hz DAC loop;
- expose a small API in `usb_hid.h` or an X5-specific module rather than coupling the target USB driver to apps/UI.

Alternative device-vendor OUT requests would fit the existing hook in `usb-jz4760.c:117-254`, but that hook is target-controller/diagnostic code and would couple application metadata to EP0 hardware. HID Output is cleaner because HID is required anyway and the report descriptor publishes the bound. Existing diagnostic/recovery request numbers `0x5a`, `0x5b`, and `0x5c` must remain unchanged.

## Architecture

Host UAC Feature Unit requests terminate in `usb_audio.c` and update only session-local USB gain/mute state. Audio streaming remains the existing adaptive isochronous OUT class. A second interface is the existing HID class with one interrupt IN endpoint: the DAC screen translates three local actions into Consumer Control reports. The same HID interface advertises one fixed-size vendor Output report; EP0 `SET_REPORT` validates and atomically publishes an X5 Link metadata snapshot. The DAC screen periodically reads that snapshot and renders bounded text without blocking USB callbacks.

Likely change set:

- `firmware/usbstack/usb_audio.c`, possibly `usb_audio.h` - independent host volume/mute state and API/debug semantics.
- `firmware/export/config/fiiox5.h`, `firmware/usb.c` - enable interrupt/HID and compose Audio+HID only in DAC.
- `firmware/usbstack/usb_hid.c`, `usb_hid.h` (or a small X5-specific metadata module plus `firmware/SOURCES`) - Consumer interface support and bounded Output report<HOST_MOUNT>shot API.
- `apps/fiiox5_usb_ui.c` - action dispatch and metadata rendering.
- `x5-research/verify-port.py` - replace the two obsolete assertions with descriptor/class, no-global-volume, bounded-report, and DAC-only-HID assertions.
- A host-side read-only descriptor/SET_REPORT test tool or verifier fixture should be added; no current test covers this composition.

## Risks and Open Questions

1. **Endpoint/controller validation:** `USB_HAS_INTERRUPT` is commented as “seems to be broken” in generic config, and the current verifier explicitly forbids HID. Confirm JZ4760 allocation, FIFO assignment, descriptor totals, and simultaneous ISO OUT + interrupt IN before hardware.
2. **Volume semantics:** applying host attenuation through `sound_set_volume()` may still alter shared hardware/current-volume observations even without changing settings. DSP-local gain is the strongest interpretation of “never modify DAP volume.” Define GET_CUR behavior and disconnect restoration explicitly.
3. **Recording key collision:** physical Play currently owns USB recording in this exact screen.
4. **HID descriptor quality:** existing interface declares boot-keyboard subclass/protocol while carrying multiple report IDs. For a media/vendor composite HID, subclass/protocol `NONE` is safer; changing it can affect existing generic behavior and should be scoped to X5 if necessary.
5. **Queue drops:** `usb_hid_queue()` silently drops when its two-slot ring is occupied. A rapid next/previous sequence can lose a press or release; Consumer Control needs either atomic press+release capacity, coalescing, or explicit busy handling.
6. **Metadata trust:** never render host lengths directly or parse unbounded UTF-8 in control context. Define encoding, truncation, stale timeout, and update sequencing.
7. **Verifier drift:** current acceptance checks positively require the behavior now being removed (`verify-port.py:1029-1038`).
8. Existing working-tree modifications/untracked port files are source-of-truth and must not be overwritten. No staged files were present at audit time.
9. Supervisor/intercom coordination was unavailable due the runtime tool allowlist configuration; no tool-dependent supervisor contact is claimed.

## Start Here

Open `firmware/usbstack/usb_audio.c:1065-1231` first. It contains the direct invariant violation and determines the clean boundary between persistent DAP volume and session-local USB gain/mute.

## Acceptance Review

This was a read-only architecture audit; no implementation was requested or performed. Criterion 1 is therefore not applicable to this scout, while criterion 2 is satisfied by exact paths/ranges, current data flow, minimal change set, and identified blockers.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "not-applicable",
      "evidence": "The assigned task explicitly required a read-only local code audit and prohibited edits."
    },
    {
      "id": "criterion-2",
      "status": "satisfied",
      "evidence": "Exact files/functions/ranges, class and data-flow architecture, likely change set, verifier changes, and residual risks are documented above."
    }
  ],
  "changedFiles": [],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "git diff --cached --name-only; git status --short -- <audited files>",
      "result": "passed",
      "summary": "No staged files; audited paths contain existing modified/untracked working-tree source-of-truth files."
    }
  ],
  "validationOutput": [
    "Static audit found direct global_status.volume mutations in both USB mute and volume SET handlers.",
    "Static audit confirmed existing Consumer Control descriptor/usages and press+release sender.",
    "Static audit confirmed DAC currently enables audio without HID and config explicitly disables HID.",
    "Static audit confirmed verifier assertions conflict with all-new volume isolation and HID composition requirements."
  ],
  "residualRisks": [
    "JZ4760 simultaneous adaptive ISO OUT and interrupt IN support is not yet proven.",
    "Play action conflicts with current DAC recording control.",
    "Host gain needs a session-local DSP or rigorously restored hardware implementation.",
    "Existing HID queue can drop reports when full.",
    "Bounded metadata protocol and host-side test fixture do not yet exist."
  ],
  "noStagedFiles": true,
  "diffSummary": "No audit edits; findings file only was produced outside the implementation tree.",
  "reviewFindings": [
    "blocker: firmware/usbstack/usb_audio.c:1065-1178 - host mute/volume directly mutate global_status.volume.",
    "blocker: firmware/export/config/fiiox5.h:115-125 - HID is disabled and interrupt capability is not enabled.",
    "blocker: x5-research/verify-port.py:1029-1038 - verifier requires the obsolete host-modifies-device-volume behavior.",
    "risk: apps/fiiox5_usb_ui.c:671-694 - Play is already assigned to recording in DAC mode."
  ],
  "manualNotes": "Review gate remains required. Runtime supervisor/intercom tooling was unavailable due configuration."
}
```
