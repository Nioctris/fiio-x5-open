# v122 UAC2 microframe live bring-up

Date: 2026-07-21

Status: **Completed and recovered. Full upload/readback, Windows UAC2 enumeration, live HS 52-byte/125-us descriptor, subjectively clean 16-bit/48-kHz PCM, exact transport-integrity counters, and full protected recovery passed. Three transient mixer-depletion events were counted despite no audible dropout and a non-underflow final state; this remains the v123 blocker.**

## Launch

Pre-launch state was audited hwstub 4.3/JZ4760B `fee1:dead`, with the complete v121 post-run recovery image already matched byte-for-byte. Image:

```text
artifacts/usb-mode-selector-v122/rockbox.x5
size:   1,144,724 bytes
sha256: 7d7abfbb3b41b5d1cae6f1656ffe6c51cec07544419611669a111ee513eede56
load/entry: 0x80004000
```

`jzboot.py stub-load-run` uploaded and read/compared every byte before the RAM-only jump.

## Enumeration and descriptor

v122 selected saved DAC mode and appeared as fresh PID `0525:a4b3`. Native Windows bound healthy Microsoft `usbaudio2`, `usbccgp`, USB HID input, Consumer Control, and vendor-defined HID children.

The device was temporarily attached to WSL and `lsusb -v` captured the real High-Speed descriptor:

```text
bInterfaceProtocol     32
bEndpointAddress     0x01  EP 1 OUT
bmAttributes            9  Isochronous, Adaptive, Data
wMaxPacketSize     0x0034  1x 52 bytes
bInterval               1
```

This accepts the live HS descriptor contract: one ordinary 52-byte-maximum transaction every 125 us. It was then detached from WSL and returned to native Windows; all composite children remained healthy.

## First PCM result

The user tested low-level 16-bit/48-kHz playback and reported it worked correctly. Post-playback Dev telemetry was:

```text
AUDIO session=20 active=1 playing=0 alt=0 freq=48000
bytes=25398360 queued=43 dropped=0 packets=1058265 statuserr=0
badpkt=0 badgroup=0 ringdrop=0 underevents=3
underflow=0 overflow=0 volume=-25 alloc_failed=0
```

Thus more than one million HS packets and 25,398,360 PCM bytes passed with no USB status error, malformed packet/group, ring drop, final underflow, overflow, allocation failure, or audible defect. However, the explicit `underevents=0` acceptance criterion did **not** pass: the mixer depleted and restarted three times earlier in the session. The final queue was 43 ms and the final underflow flag was clear. v122 is accepted for enumeration, descriptor, subjective 48-kHz PCM, packet/group integrity, and recovery, but not as a zero-depletion transport baseline. v123 must isolate this lifecycle/scheduling behavior before 24-bit work.

TF1 remained initialized and mounted with 122,191,872 sectors. No `sdprobe` or write was issued.

## Recovery

The Dev `hwstub` command returned controlled `fee1:dead`. hwstub reported protocol 4.3.0 and JZ4760(B). All 12,692 bytes at `0x82000000` were read and compared against the pre-v121 audited recovery image:

```text
e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5
CMP_OK: all 12692 bytes match
```

The player was left in hwstub attached to WSL. No `fast-on`, card write, NAND operation, 24-bit, 176.4/192-kHz, or DSD action occurred.
