# v127 direct S24_LE live validation

Date: 2026-07-21

Status: **accepted first true 24-bit transport/AIC/DMA path at 48 kHz, with exact recovery. Low-eight-bit digital fidelity remains unattested without SDATA capture.** Final hardware state is safe `fee1:dead`, attached to WSL.

Image: 1,141,544 bytes, SHA-256 `8f3d07e498b9e83c2f9d73d6201b67bf9b2ad7bb95a38f17e22e16b22dbad54c`. Every image byte and all 12,692 recovery bytes were verified before launch.

Windows `RockboxUAC2S24Direct` under fresh PID `0525:a4b8` bound healthy Microsoft `usbaudio2`, composite and HID drivers. Idle alt0 reproduced the v126 baseline: OSS16, PACK16=0, DWDH16, no active DMA or errors.

A 30-second stereo packed S24_LE/48-kHz zero file was generated for the silent-first contract. The user then reported that playback sounded exceptionally good. The on-device visualization remained at zero by design because the old meter's `int16_t` parser is excluded from the non-truncating direct path; S24-aware peak extraction is deferred to a separate candidate.

Active direct snapshot:

```text
freq=48000 active=1 playing=1 alt=1 queue=54
AIC_FR=07180057 AIC_CR=01244002 OSS=24 PACK16=0
DCCSR=80000001 DSAR=0037ab88 DTAR=10020034 DTCR=0000003c
DRSR=00000018 DCMD=00800002 SWDH=32 DWDH=32 unit=32-bit
bytes=14976612 packets=416017
statuserr=0 badpkt=0 badgroup=0 ringdrop=0 underevents=0
dropped=0 underflow=0 overflow=0 alloc_failed=0
```

This proves that Windows sent the S24 endpoint and the direct target contract was active without transport errors or depletion. It does not prove the physical low eight SDATA bits; logic-analyser capture with asymmetric L=`0x000123`, R=`0xfffedc` remains required before the word “bit-perfect” may be used.

After stream termination and DAC→Dev, the preserved snapshot reached 19,248,192 bytes / 534,672 packets. It recorded one `underevents=1`, `underflow=1` only after queue reached zero; no packet/group/ring drop occurred. This is end-of-stream lifecycle depletion, not an in-stream failure.

Controlled Dev→hwstub recovery returned 4.3/JZ4760B and all 12,692 protected bytes matched pre/post exactly, SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.

Remaining v127 qualifications: digital SDATA proof, explicit alt0 DMA-register snapshot before Dev, local 16-bit MP3/WAV after restore, FS operation, longer soak, and repeated ownership/beep stress. v128 may restore visualization using 24-bit-aware peak extraction only; it must not change the direct sink.
