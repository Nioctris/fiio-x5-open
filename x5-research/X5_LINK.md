# X5 Link: DAC media controls and metadata

Status: **v118 offline double-rate candidate; hardware/Windows validation pending**.

The immutable v117 package and its pinned companion remain under
`artifacts/usb-mode-selector-v117/` with PID `0525:a4b0`.

X5 Link keeps audio, controls, metadata and player gain as separate paths:

- PCM audio: existing UAC1 adaptive isochronous OUT;
- source controls: HID Consumer Control interrupt IN;
- metadata: vendor-defined HID Feature reports over EP0;
- X5 gain: local Rockbox/PCM1792 path only.

Metadata is not hidden in PCM. Track-edge/silence detection is unnecessary and
cannot provide reliable title, filename or source information.

## USB identity and topology

v118 uses a fresh DAC PID, `0525:a4b1`, so Windows cannot reuse cached v117
44.1/48-kHz descriptors. Dev, Files and Charging retain their previous PIDs
and do not enable HID. It advertises 16-bit stereo PCM at 44.1, 48, 88.2 and
96 kHz; 24-bit, 176.4/192 kHz and DSD are not part of this candidate.

The DAC configuration contains:

1. UAC1 AudioControl;
2. UAC1 AudioStreaming idle/active interfaces with isochronous OUT;
3. non-boot HID, subclass/protocol `0/0`, with interrupt IN.

The audio Output Terminal is connected directly to the USB Streaming Input
Terminal. There is no UAC Feature Unit and therefore no advertised USB mute or
volume selector. A stale class request is rejected and cannot reach
`global_status`, settings or `setvol()`.

This guarantees that desktop volume never changes the DAP's gain. Windows may
still attenuate PCM in its own shared-mode audio engine; that is host-side
software volume, not a PCM1792/Rockbox gain change. X5 volume keys and the wheel
continue to adjust only the local DAP volume.

## Media buttons

The X5 DAC screen emits only these Consumer Page usages:

| X5 action | HID usage |
|---|---|
| Center/Play release | Play/Pause `0xCD` |
| Next release | Scan Next Track `0xB5` |
| Previous release | Scan Previous Track `0xB6` |
| Power release in WPS context | Stop `0xB7` |
| Next hold/repeat | Fast Forward `0xB3` |
| Previous hold/repeat | Rewind `0xB4` |

No HID volume/mute usage is described or sent. Each action atomically reserves
both queue slots and sends a press bitmap followed by an all-zero release.
Failed endpoint completions are retired instead of wedging the HID queue.

Center previously controlled local USB recording. In v117, source Play/Pause
has precedence; long-press Shortcuts (`ACTION_WPS_QUICKSCREEN`) arms/stops the
optional local WAV recorder.

## Metadata report

The HID top-level vendor collection uses Usage Page `0xff31`, report ID `4`,
and an exact 64-byte Feature report. Byte 0 is the report ID; 63 bytes are the
feature payload.

```text
byte  size  meaning
0     1     report ID = 4
1     1     magic = 0x58 ('X')
2     1     protocol version = 1
3     1     opcode
4     1     transaction sequence
5     1     field ID
6     2     little-endian field byte offset
8     1     payload length, 0..54
9     1     state flags/reserved
10    54    payload, zero-padded by host
```

Opcodes:

- `1 RESET`: clear staging state and begin `sequence`; length must be zero;
- `2 TEXT`: append one UTF-8 byte chunk to `field`; offset must equal the
  current staging length;
- `3 STATE`: exactly 12 bytes: `u32 duration_ms`, `u32 position_ms`,
  `u16 track_number`, `u16 disc_number`; byte 9 contains Playing `1`, Paused
  `2`, or Stopped `4`;
- `4 COMMIT`: atomically publish staging state; length must be zero.

Fields and maximum UTF-8 byte lengths:

| ID | Field | Limit |
|---:|---|---:|
| 1 | title | 95 |
| 2 | artist | 63 |
| 3 | album | 63 |
| 4 | filename/path supplied by trusted companion | 127 |
| 5 | source application/browser | 47 |

Firmware accepts no allocation, embedded NUL, C0 control byte, invalid UTF-8,
Unicode surrogate/noncharacter, hole, out-of-order offset, overlength field,
wrong sequence or partial commit. Any semantic error poisons the transaction;
COMMIT remains rejected until a fresh RESET. The DAC UI reads only a
mutex-protected committed snapshot. Disconnect/reconnect clears staging and
published metadata while preserving a monotonic generation counter.

`GET_REPORT(Feature, ID 4, 64 B)` returns protocol status, published and active
sequence, maximum chunk, generation and current play state. The host checks
status after every report and confirms that COMMIT closed the transaction.

## Host tool

`x5-research/x5-link.py` has no dependency for packet tests/dry-runs. Real USB
access uses Python hidapi (`hid` package), selecting the `0xff31` top-level
collection rather than the Consumer Control collection.

Offline:

```bash
python3 x5-research/x5-link.py self-test
python3 x5-research/test_x5_link.py
python3 x5-research/x5-link.py snapshot \
  --title "Track" --artist "Artist" --filename "Music/track.flac" \
  --state playing --duration-ms 180000 --position-ms 5000 \
  --sequence 1 --dry-run
```

One live snapshot, after a future v118 launch:

```bash
python3 x5-research/x5-link.py snapshot \
  --title "Track" --artist "Artist" --album "Album" \
  --filename "Music/track.flac" --source "Browser" --state playing
```

Native Windows autonomous mirroring:

```powershell
py x5-research\x5-link.py watch-windows --interval 2
```

That mode uses Windows
`GlobalSystemMediaTransportControlsSessionManager` through `winsdk` or a
compatible `winrt` projection. It sends title/artist/album/source,
playback-state, duration and position. GSMTC does not promise a filesystem
filename; CLI, a library-sync manifest, or a future browser/native adapter must
supply that field explicitly.

The watcher bounds every autonomous field by UTF-8 bytes without splitting a
code point, normalizes the same invalid scalar set rejected by firmware, and
uses a status heartbeat to detect detach or cleared publication even while
paused/stopped. It then resends a complete transaction. It logs source/state
only, never title/artist/filename.

## Browser path

A generic web page cannot observe every other tab's Media Session metadata.
The preferred extension design is:

1. narrow-permission content adapters normalize the current page's metadata;
2. extension native messaging sends it to the same local companion;
3. the companion emits the unchanged X5 Link transaction.

A Chromium WebHID experiment can later address Usage Page `0xff31` directly,
but it needs an explicit user permission gesture and should remain optional.
Large cover images do not belong in the 64-byte EP0 MVP. A later version should
host-scale and strictly cap covers, then use a separately reviewed bulk/CDC
transport if measurements justify it.

## Offline acceptance and live contract

v117 passed these gates before offline packaging; v118 must repeat them with
its double-rate clock, FIFO and recorder-transition checks:

- complete build with `usb_audio.o` and `usb_hid.o`;
- entry `0x80004000`, MIPS soft-float, no undefined symbols;
- no NAND write/erase/flash symbol;
- compiled `usb_audio.o` has no host Feature Unit set-volume/mute functions;
- verifier proves DAC-only HID, exact fixed reports, bounded staging/commit,
  no HID volume usage and atomic key release;
- host self-test and unit tests pass;
- ZIP embeds the exact `rockbox.x5`.

No launch/deploy is authorized during offline implementation. Later RAM-only
testing must separately verify:

1. cold enumeration of `0525:a4b1` as Audio + Consumer Control + vendor HID;
2. sustained 44.1/48/88.2/96 kHz audio with no drop/underflow and clean rate transitions;
3. Windows slider changes leave X5 displayed/hardware volume unchanged;
4. local volume keys still change X5 gain but never desktop volume;
5. Play/Next/Previous press+release behavior in multiple source apps;
6. Unicode/boundary metadata, reconnect clear/resend and malformed report
   rejection;
7. controlled recovery with the full parked-stub hash unchanged.
