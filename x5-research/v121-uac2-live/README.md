# v121 UAC2 live bring-up

Date: 2026-07-21

Status: **Live run complete. UAC2 enumeration, clean 16-bit/48-kHz playback, zero transport-error counters, and full protected recovery are accepted. 44.1/88.2/96-kHz transitions and HID/X5 Link behavior remain pending. The player is in audited hwstub `fee1:dead`, attached to WSL.**

## Pre-launch baseline

The player initially ran immutable v118 in DAC mode as `0525:a4b1`. Native Windows reported a healthy Microsoft `usbaudio` MEDIA child, `usbccgp` composite parent, and HID children. The user selected Dev; v118 re-enumerated as `0525:a4aa`.

Read-only Dev preflight passed:

- `PONG tick=590929`;
- TF1 initialized and mounted as `<microSD0>`;
- drive 0 capacity `122191872` sectors;
- no `sdprobe`, card write, or NAND operation.

The controlled v118 `hwstub` command returned `fee1:dead`. Hwstub reported protocol 4.3.0 / JZ4760(B). All 12,692 recovery bytes at `0x82000000` were read and matched SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.

## v121 launch

Image: `artifacts/usb-mode-selector-v121/rockbox.x5`

```text
size:   1,143,284 bytes
sha256: 1141dd5ba1e67ce2f929ba34d5f8f8a8ea357113a25e74d42fb041ac4cb34b83
load:   0x80004000
entry:  0x80004000
```

`jzboot.py stub-load-run` uploaded and read/compared every byte before jumping. It reported:

```text
uploaded and fully verified 1143284 bytes at 0x80004000; jumped to 0x80004000 (RAM only)
```

No flash, NAND, card, or persistent firmware operation occurred.

## UAC2 enumeration

v121 directly selected the saved DAC profile and appeared on Windows as `0525:a4b2`. The target Windows checker passed:

- MEDIA: `usbaudio2`, Microsoft `10.0.26100.8875`, status OK;
- USB composite parent: `usbccgp`, Microsoft `10.0.26100.8737`, status OK;
- HID USB input: `HidUsb`, status OK;
- Consumer Control and vendor-defined HID collections: status OK.

Exact checker result: `PASS: healthy X5 USB audio profile: RockboxUAC2.`

## First PCM result

The user played audio at reduced level and reported: `all cool and clear`. No distortion or loss of audio was reported. A post-playback Windows check again found healthy `usbaudio2`, composite, Consumer Control, and vendor-defined HID children.

The subsequent Dev diagnostic provides the authoritative rate and transport result:

```text
AUDIO session=10 active=1 playing=0 alt=0 freq=48000 bytes=5500992 queued=6 dropped=0 underflow=0 overflow=0 volume=-31 alloc_failed=0
```

The accepted test is therefore 16-bit/48 kHz, not 44.1 kHz: 5,500,992 bytes, zero dropped frames, zero underflow, zero overflow, and no allocation failure. The other three rates and transitions were not tested.

## Recovery result

Dev remained responsive (`PONG tick=59820`). Controlled `hwstub` recovery returned protocol 4.3.0 / JZ4760(B). All 12,692 bytes at `0x82000000` were read after the run; SHA-256 remained `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`, and full `cmp` against the pre-launch image passed (`RECOVERY_FULL_CMP_OK`).

## Safety and remaining contract

- Do not issue `fast-on`; v120 remains rejected.
- The next PCM qualification should test 16-bit/44.1 kHz, then 88.2/96 kHz separately.
- Stop on noise, wrong rate, dropout, UI/control loss, or scheduler stall.
- Return to Dev while responsive and finish with a complete 12,692-byte recovery comparison.
- 24-bit, 176.4/192 kHz, DoP/native DSD, `sdprobe`, storage writes, and NAND operations are outside this run.

Files `00` through `10` in this directory preserve exact host output. `recovery-pre.bin` and `recovery-post.bin` are the complete matching recovery images.
