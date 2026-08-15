# Research: X5 Link metadata path from Windows/browser to a USB DAC

## Summary

The most practical MVP is a small Windows companion that observes the selected Windows media session through `GlobalSystemMediaTransportControlsSessionManager` (GSMTC) and sends atomic metadata snapshots to a separate CDC ACM interface on the composite X5 USB DAC. Keep the X5 Link application protocol transport-neutral: a later browser extension can feed the same companion through native messaging, while Chromium browsers can optionally talk directly to the CDC interface with Web Serial.

Do not make browser Media Session the primary capture mechanism: it lets a page publish/control its own session, but provides no standard API for an arbitrary page to observe all other pages' metadata. WebUSB/vendor bulk is attractive for cover-art throughput but adds WinUSB binding, permission, and descriptor complexity that is not justified for the first title/artist/position implementation.

> Research limitation: the runtime did not provide the requested `web_search`/content-fetch tools because of a tool allowlist configuration error. The official documentation links below are known reference locations but were not fetched or revalidated in this run.

## Findings

1. **Windows GSMTC is the best system-wide source, with source-quality caveats.** A packaged or unpackaged Windows desktop companion can call `RequestAsync()`, enumerate sessions, select the current session, and subscribe to session/current-session changes. Per-session APIs expose asynchronous media properties and synchronous playback/timeline properties. Title, artist, album title, thumbnail, playback status, position, start/end time, and playback rate map well to X5 Link. The originating player decides which fields it publishes, so album, duration, thumbnail, or timely position updates may be absent. [Session manager](https://learn.microsoft.com/en-us/uwp/api/windows.media.control.globalsystemmediatransportcontrolssessionmanager) · [Session](https://learn.microsoft.com/en-us/uwp/api/windows.media.control.globalsystemmediatransportcontrolssession) · [Media properties](https://learn.microsoft.com/en-us/uwp/api/windows.media.control.globalsystemmediatransportcontrolssessionmediaproperties) · [Timeline properties](https://learn.microsoft.com/en-us/uwp/api/windows.media.control.globalsystemmediatransportcontrolssessiontimelineproperties)

2. **GSMTC should be event-driven with periodic position correction.** Listen for `CurrentSessionChanged`, `SessionsChanged`, `MediaPropertiesChanged`, `PlaybackInfoChanged`, and `TimelinePropertiesChanged`; debounce related events into one snapshot. Between timeline notifications, advance position locally only while playing, using the reported rate and elapsed monotonic time, then correct from a fresh timeline read every roughly 1–2 seconds. On a session switch, send `CLEAR` followed by a complete new snapshot rather than field-by-field mutations. [GSMTC session events](https://learn.microsoft.com/en-us/uwp/api/windows.media.control.globalsystemmediatransportcontrolssession)

3. **Browser Media Session is a publisher/control API, not a global observer API.** A web page can set `navigator.mediaSession.metadata`, playback state, and action handlers. Standard browser JavaScript cannot read another origin's Media Session metadata or enumerate browser-wide sessions. Consequently, a generic site cannot implement the requested bridge by Media Session alone. [MDN Media Session API](https://developer.mozilla.org/en-US/docs/Web/API/Media_Session_API) · [W3C Media Session](https://w3c.github.io/mediasession/)

4. **A browser extension plus native messaging is the broadest browser-specific bridge.** A content script can observe a site's media elements and page-specific metadata (subject to host permissions and site adapters), then send normalized snapshots to an extension background context. Native messaging forwards them to the same desktop companion that owns the USB connection. The native-host manifest must allow only the intended extension IDs/origins; all messages need length limits and schema validation. Extension service workers can be suspended, so reconnect must begin with a full snapshot, not a delta. Chrome/Edge and Firefox support native messaging, although manifests and lifecycle details differ. [Chrome native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging) · [MDN native messaging](https://developer.mozilla.org/en-US/docs/Mozilla/Add-ons/WebExtensions/Native_messaging)

5. **Web Serial is the most practical direct Chromium browser path.** A CDC ACM interface normally binds to Windows `usbser.sys`, works as a COM port for the desktop companion, and can be opened by a Chromium page using Web Serial after a user-gesture device chooser. Previously granted ports may be returned by `getPorts()`, but access is origin-scoped, an open port is exclusive, and detach/replug must be handled. Firefox and Safari do not provide a generally deployable Web Serial path, so this is an option, not the only architecture. [MDN Web Serial API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Serial_API) · [Chrome Web Serial guide](https://developer.chrome.com/docs/capabilities/serial) · [Microsoft USB serial driver](https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/usb-driver-installation-based-on-compatible-ids)

6. **WebUSB/vendor bulk is powerful but raises the installation and security cost.** WebUSB can claim a permitted vendor interface and perform control/bulk transfers in a secure context after explicit user selection. On Windows, a vendor interface normally needs WinUSB association (INF or Microsoft OS descriptors). A correctly separated vendor interface can coexist with USB Audio, but descriptor/interface mistakes can disturb DAC enumeration. Browser support remains Chromium-centric. Bulk is ideal for large covers or firmware diagnostics, yet metadata itself is far below CDC capacity. [WebUSB specification](https://wicg.github.io/webusb/) · [MDN WebUSB](https://developer.mozilla.org/en-US/docs/Web/API/WebUSB_API) · [Microsoft WinUSB installation](https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/winusb-installation)

7. **HID is driverless and browser-addressable, but awkward for streaming.** A vendor-defined HID usage can use Windows' built-in HID stack and WebHID in supporting Chromium browsers. Feature reports travel over control transfers; output reports may use the interrupt OUT endpoint or control pipe. Report sizing, fragmentation, polling, and protected-usage security rules make HID less pleasant than CDC for UTF-8 strings and thumbnails. It becomes attractive if avoiding a visible COM port is more important than protocol simplicity. [MDN WebHID](https://developer.mozilla.org/en-US/docs/Web/API/WebHID_API) · [WebHID specification](https://wicg.github.io/webhid/) · [Microsoft HID architecture](https://learn.microsoft.com/en-us/windows-hardware/drivers/hid/hid-architecture)

8. **Vendor EP0 should be diagnostic/control only; vendor bulk is a later high-throughput option.** Custom EP0 requests are bounded, serialized with enumeration/control traffic, and generally still require an appropriate Windows user-mode driver path. They are suitable for `GET_CAPS`, status, or a tiny snapshot, not cover transfer. A dedicated vendor bulk pair gives clean framing and throughput but has the highest initial descriptor/driver/testing burden. Keep it as a transport adapter for the same X5 Link records rather than defining a second protocol.

9. **Privacy is material even though this is “only metadata.”** Track/podcast titles, artist names, cover images, application identity, and listening position can reveal behavior. The companion should be opt-in, show which source session and USB device are active, avoid logging content by default, never send media URLs or local paths, and clear X5 metadata on Windows lock, user disable, source disappearance, or bridge timeout. Browser extensions should request the narrowest host permissions and avoid `<all_urls>` unless the user explicitly selects that mode. WebUSB/WebSerial/WebHID chooser and secure-context requirements are useful protections and must not be bypassed. [Chrome permission warnings](https://developer.chrome.com/docs/extensions/develop/concepts/permission-warnings) · [MDN Web Serial security](https://developer.mozilla.org/en-US/docs/Web/API/Web_Serial_API#security)

10. **Reconnect must be snapshot-based and idempotent.** USB disconnect, Windows sleep, browser suspension, player exit, and session handoff are normal. On every transport open, X5 sends `HELLO`; the host responds with a complete `SNAPSHOT` (or `CLEAR`) and only then resumes lighter position updates. Include boot/session epochs and monotonically increasing sequence numbers so late chunks and stale covers are discarded. After 5 seconds without keepalive mark the link stale; after a configurable 10–30 seconds clear private metadata or display an explicit disconnected state.

## Transport comparison

| Path | Captures system metadata? | Browser reach | Windows driver/permission | Payload fit | Reconnect notes | Verdict |
|---|---|---|---|---|---|---|
| GSMTC desktop companion | Yes, for players publishing GSMTC | Indirect | Normal app access; USB transport separate | Excellent | Re-enumerate sessions; send full snapshot | **Primary source** |
| Media Session page API | Only the calling page publishes its own state | Standards-based page API | Origin isolation | Good fields, no observer | Page navigation loses state | Not a capture solution alone |
| Extension + native messaging | Site/adapter dependent; can supplement GSMTC | Chrome/Edge/Firefox with differences | Explicit extension + installed native host | Excellent | Worker/host restart requires full snapshot | **Preferred later browser bridge** |
| Web Serial + CDC | No capture by itself | Chromium-centric | User chooser; persisted origin grant may be reused; exclusive open | Metadata and small covers | `connect`/`disconnect`, reopen and HELLO | **Best optional direct web path** |
| WebUSB + vendor EP0/bulk | No capture by itself | Chromium-centric | User chooser + WinUSB association | Excellent; bulk best for covers | Reclaim configuration/interface | Later high-throughput path |
| WebHID + vendor reports | No capture by itself | Chromium-centric | User chooser; built-in HID driver | Fine metadata, clumsy covers | Reopen device; fragment replay rules | Alternative if no COM port |
| Native CDC ACM | Via companion | N/A | Built-in `usbser.sys`; visible COM port | Excellent for MVP | Port number may change; identify VID/PID/serial | **Recommended MVP transport** |
| Native vendor EP0/bulk | Via companion | N/A | WinUSB install/association | Highest throughput | Device/interface rediscovery | Defer |

## Proposed MVP wire contract

### Design goals

- Small C implementation suitable for bare-metal Rockbox: fixed integer fields, bounded allocations, UTF-8 treated as bytes, CRC, and atomic state replacement.
- Independent of CDC/HID/bulk. The canonical message is identical; each USB transport only supplies framing/fragmentation.
- Host-to-device metadata only in v1. Do not mix playback-control commands into the first privacy/security review.

### CDC byte framing

Use **COBS-encoded records terminated by `0x00`**. COBS provides unambiguous resynchronization after partial/corrupt serial reads and is straightforward in C. Decoded record, little-endian:

```text
u32 magic       = 0x4b4c3558   // bytes "X5LK"
u8  version     = 1
u8  type
u16 flags
u32 sequence
u32 payload_len                 // hard maximum negotiated; MVP <= 2048
u8  payload[payload_len]
u32 crc32                        // header + payload, excluding crc32
```

Reject wrong magic/version, oversized length, malformed UTF-8 if displayed as text, and bad CRC without mutating current screen state. An implementation may replace invalid UTF-8 with U+FFFD rather than reject the whole snapshot.

### Message types

- `HELLO` (X5→host): device boot nonce (`u64`), protocol min/max, max record, display size, capability bits (`TEXT`, `POSITION`, `COVER_JPEG`, `COVER_RGB565`).
- `HELLO_ACK` (host→X5): selected version, host connection nonce, keepalive interval, enabled capabilities.
- `SNAPSHOT` (host→X5): complete atomic now-playing state.
- `POSITION` (host→X5): lightweight correction tied to snapshot revision.
- `CLEAR` (host→X5): reason (`source_gone`, `locked`, `disabled`, `timeout`, `session_switch`).
- `COVER_BEGIN`, `COVER_CHUNK`, `COVER_END`: optional and capability-gated; chunks carry cover ID, total length, offset, and CRC/hash.
- `PING`/`PONG`: liveness and measured link delay.
- `ACK`/`ERROR`: required for snapshot/cover completion, not every position update.

### `SNAPSHOT` payload

Use a fixed prefix followed by bounded TLVs so v1 firmware can skip future fields:

```text
u64 session_epoch       // new source/session => new epoch
u32 revision            // increments for atomic content changes
u8  play_state          // 0 unknown, 1 stopped, 2 paused, 3 playing, 4 buffering
u8  valid_flags
u16 reserved
u64 duration_ms         // UINT64_MAX = unknown
u64 position_ms         // valid at transmit time
s32 rate_q16_16         // 1.0 = 65536; 0 when not advancing
u32 position_age_ms     // age when record was queued
TLV title:   type=1, u16 length, UTF-8 bytes (MVP max 256)
TLV artist:  type=2, u16 length, UTF-8 bytes (MVP max 256)
TLV album:   type=3, u16 length, UTF-8 bytes (MVP max 256)
TLV cover_id:type=4, u16 length=16, truncated content hash
```

Clamp position to duration when duration is known. Empty and unavailable are distinct through `valid_flags`. The device commits a snapshot only after the complete record passes CRC; it must ignore `POSITION` or cover chunks whose epoch/revision does not match current state.

### Cover strategy

Defer cover bytes from the first hardware milestone. First prove text/state/reconnect without affecting USB Audio timing. In phase 2 negotiate one of:

- host-scaled baseline JPEG, e.g. maximum 128×128 and 32 KiB; or
- host-rendered 96×96 RGB565 (18,432 bytes), optionally with a very small, audited RLE codec.

Never pass arbitrary original image dimensions or multi-megabyte images to firmware. Decode off the audio-critical path, cap dimensions/length before allocation, verify transfer CRC/hash, and retain the old cover until the new one is complete.

## Recommended delivery phases

1. **MVP-A:** composite USB Audio + CDC ACM; Windows GSMTC companion; title/artist/album/state/duration/position; no cover and no control commands. Test audio simultaneously with sustained one-second position updates.
2. **MVP-B:** robust source selector, Windows lock/privacy clearing, reconnect epochs, bounded event debounce, optional 128×128 cover.
3. **Browser bridge:** extension emits the same normalized snapshots to the companion over native messaging. Prefer GSMTC when it is complete; use extension data only when explicitly selected or to fill known missing fields.
4. **Direct web experiment:** serve a secure Chromium web app using Web Serial and the same COBS records. Treat this as an optional convenience because browser support and chooser behavior are not universal.
5. **Only if justified by measured need:** add a WinUSB vendor bulk interface for faster covers/diagnostics while retaining the application records unchanged.

## Concrete review findings

1. **High — architecture:** Browser Media Session cannot serve as a global observer. Building the MVP around it would require non-standard per-site injection and fail for native Windows players. Use GSMTC first.
2. **High — privacy:** Metadata must be cleared on lock/disconnect/source loss, and content must not be logged by default. A permanently cached last title/cover can leak listening behavior.
3. **Medium — USB stability:** Adding any composite interface can change descriptors, interface numbers, and Windows binding. Validate USB Audio enumeration, streaming, suspend/resume, and recovery before enabling covers.
4. **Medium — stale state:** Delta-only protocols produce wrong metadata after sleep/replug or extension worker restart. Require HELLO plus full idempotent snapshot.
5. **Medium — resource safety:** Unbounded strings/images are unsafe on bare-metal firmware. Enforce record, field, image-dimension, and decoded-buffer limits before allocation.
6. **Low — portability:** Direct WebSerial/WebUSB/WebHID paths are Chromium-centric. Native messaging plus the desktop companion preserves a practical Firefox path and avoids making browser USB support mandatory.

## Sources

### Kept

- [Microsoft: GlobalSystemMediaTransportControlsSessionManager](https://learn.microsoft.com/en-us/uwp/api/windows.media.control.globalsystemmediatransportcontrolssessionmanager) — authoritative manager/enumeration API.
- [Microsoft: GlobalSystemMediaTransportControlsSession](https://learn.microsoft.com/en-us/uwp/api/windows.media.control.globalsystemmediatransportcontrolssession) — authoritative session events and accessors.
- [Microsoft: GSMTC media properties](https://learn.microsoft.com/en-us/uwp/api/windows.media.control.globalsystemmediatransportcontrolssessionmediaproperties) — authoritative metadata field model.
- [Microsoft: GSMTC timeline properties](https://learn.microsoft.com/en-us/uwp/api/windows.media.control.globalsystemmediatransportcontrolssessiontimelineproperties) — duration/position/rate model.
- [W3C Media Session](https://w3c.github.io/mediasession/) — standards definition showing the page-facing publish/control model.
- [Chrome native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging) and [MDN native messaging](https://developer.mozilla.org/en-US/docs/Mozilla/Add-ons/WebExtensions/Native_messaging) — browser-to-native bridge and trust boundary.
- [Chrome Web Serial guide](https://developer.chrome.com/docs/capabilities/serial) and [MDN Web Serial](https://developer.mozilla.org/en-US/docs/Web/API/Web_Serial_API) — permission and direct serial path.
- [WebUSB specification](https://wicg.github.io/webusb/) and [Microsoft WinUSB installation](https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/winusb-installation) — browser USB model and Windows binding burden.
- [WebHID specification](https://wicg.github.io/webhid/) and [Microsoft HID architecture](https://learn.microsoft.com/en-us/windows-hardware/drivers/hid/hid-architecture) — HID transport/security and Windows stack.

### Dropped

- Third-party “now playing” utilities and site-specific scraping examples — not authoritative and unnecessary for the architecture decision.
- Generic USB throughput comparisons — metadata rates are too small for synthetic throughput to decide the MVP; audio coexistence on the actual X5 is the meaningful benchmark.
- Unverified claims that every Chromium media tab always publishes complete GSMTC data — actual field completeness depends on browser/site/player behavior.

## Gaps and residual risks

- Official pages and current browser compatibility tables could not be fetched in this runtime; revalidate minimum Windows/browser versions before implementation.
- GSMTC permissions/deployment behavior should be tested with the intended unpackaged desktop framework and Windows versions, including lock-screen behavior.
- Measure Chrome, Edge, Firefox, Spotify, foobar2000, MusicBee, and local media players for field completeness and event frequency; do not assume consistent albums/thumbnails.
- The X5 composite descriptor budget, endpoint availability, CDC coexistence with DAC isochronous traffic, and Rockbox scheduling impact require offline descriptor review and RAM-only hardware validation.
- Decide whether a stable USB serial number is available. Without one, COM-port/device selection after replug is less deterministic.
- Browser extensions cannot reliably infer protected/DRM media metadata on every site, and broad host permissions may be unacceptable.

## Supervisor-facing conclusion

Implement one normalized metadata producer/consumer boundary, not separate “Windows” and “browser” device protocols. The first end-to-end slice should be **GSMTC companion → CDC ACM → COBS/X5LK v1 → atomic Rockbox snapshot**. Native messaging and Web Serial then become adapters around the same contract, while HID and WinUSB bulk remain replaceable transport experiments.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete severity-ranked review findings and residual risks are recorded in <REDACTED_RESEARCH_RECORD>"
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>",
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "web research tool invocation",
      "result": "not-run",
      "summary": "web_search/fetch_content were unavailable because the child tool allowlist did not load them."
    }
  ],
  "validationOutput": [
    "Brief contains an option comparison, official reference URLs, privacy/security analysis, reconnect behavior, and a bounded transport-neutral MVP wire contract.",
    "No repository source or hardware was modified."
  ],
  "residualRisks": [
    "Official links and current browser support were not live-fetched or revalidated due to the runtime tool configuration error.",
    "CDC composite descriptor and USB Audio coexistence remain to be validated on the actual X5.",
    "GSMTC field completeness varies by source application and needs a player matrix test."
  ],
  "noStagedFiles": true,
  "diffSummary": "Added only the requested progress artifact and research brief; no repository implementation edits.",
  "reviewFindings": [
    "high: metadata-browser-companion.md - Browser Media Session is not a global metadata observer; use GSMTC as the primary source.",
    "high: metadata-browser-companion.md - Clear private metadata on lock, disconnect, timeout, and source loss.",
    "medium: metadata-browser-companion.md - Composite USB descriptor changes can regress DAC enumeration or streaming and require dedicated validation.",
    "medium: metadata-browser-companion.md - Full snapshots and epochs are required to prevent stale state after reconnect.",
    "medium: metadata-browser-companion.md - All strings and cover images require strict pre-allocation bounds."
  ],
  "manualNotes": "Research-tool configuration error was disclosed; source URLs are official reference locations known to the researcher but were not fetched in this run."
}
```
