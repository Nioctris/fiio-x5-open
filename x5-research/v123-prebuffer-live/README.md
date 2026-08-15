# v123 mixer-aware prebuffer live run

Date: 2026-07-21

Status: **Run 2 completed and recovered. The user reported good audio and tested both 48 and 96 kHz; the final 48-kHz session had exact packet/group/ring integrity, but DAC→Dev teardown produced one depletion, so v123's steady-state zero-depletion hypothesis remains unmeasured rather than rejected. The user reports the same longstanding sampling artifacts at both 88.2 and 96 kHz; both double-rate modes remain unqualified. Exact protected recovery passed.**

## Launch

- pre-launch: hwstub 4.3.0, JZ4760(B), `fee1:dead`;
- all 12,692 protected recovery bytes read and matched audited SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`;
- image: `artifacts/usb-mode-selector-v123/rockbox.x5`, 1,144,756 bytes, SHA-256 `d70b4e97e6b6ab330ed63d1af2fb742542dc7964230ca841d93eee40aca560de`;
- loaded at/entered `0x80004000`; every image byte read and compared before the RAM-only jump;
- fresh DAC identity `0525:a4b4` selected;
- Windows profile `RockboxUAC2Prebuffer` found healthy Microsoft `usbaudio2`, `usbccgp`, USB HID input, Consumer Control and vendor-defined HID children.

## Run 1 — unqualified transition

The user switched to Dev, but later clarified that the requested long PCM test had not actually been performed. The preserved transition snapshot was:

```text
AUDIO session=18 active=1 playing=1 alt=1 freq=48000
bytes=22982496 queued=0 dropped=2 packets=957604 statuserr=0
badpkt=0 badgroup=2 ringdrop=0 underevents=1
underflow=1 overflow=0 volume=-31 alloc_failed=0
```

This snapshot still reported the previous DAC state as `playing=1 alt=1` and cannot be associated with the requested test contract. It is retained as lifecycle evidence, but it neither accepts nor rejects v123. Do not interpret its two dropped groups and one depletion as a completed PCM qualification.

TF1 remained initialized and mounted with 122,191,872 sectors; no `sdprobe` or write was issued.

## Recovery

Controlled `hwstub` returned `fee1:dead`, protocol 4.3.0/JZ4760(B). Every protected byte matched pre/post:

```text
e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5
CMP_OK: all 12692 bytes match
```

The player was left in hwstub attached to WSL.

## Run 2 — active

After the user's clarification, the same immutable v123 artifact was relaunched. All 12,692 recovery bytes matched before launch; all 1,144,756 payload bytes were uploaded and read-compared before the RAM-only jump. Native Windows again reports healthy `usbaudio2`, `usbccgp`, Consumer Control and vendor HID under `0525:a4b4`.

The user reported that ordinary-rate audio sounded good and also tested the double-rate modes. They separately noted the same longstanding sampling artifacts at both 88.2 and 96 kHz, not newly introduced by v123. The final preserved session was 48 kHz:

```text
AUDIO session=6 active=1 playing=1 alt=1 freq=48000
bytes=7444752 queued=0 dropped=0 packets=310198 statuserr=0
badpkt=0 badgroup=0 ringdrop=0 underevents=1
underflow=1 overflow=0 volume=-27 alloc_failed=0
```

This accepts 310,198-packet transport integrity for the final 48-kHz session: no USB status, malformed packet/group, ring drop, frame drop, overflow or allocation error. It does **not** prove steady-state depletion: switching directly from active playback to Dev stops packet delivery before the debug snapshot, draining the mixer and producing the one recorded underflow. The current telemetry cannot distinguish that teardown event from an earlier event. Therefore v123 is neither accepted nor rejected as a zero-depletion fix; a live in-DAC snapshot or lifecycle-aware event indexing is required.

The 88.2/96-kHz sessions are not preserved by this single-session snapshot and are not accepted because the user reported the same sampling artifacts at both rates.

Controlled recovery returned hwstub 4.3.0/JZ4760(B). All 12,692 bytes matched run-2 pre/post with SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`. The player was left `fee1:dead` attached to WSL.

No `fast-on`, card write, NAND operation, 24-bit, 176.4/192-kHz, DoP or DSD action occurred.
