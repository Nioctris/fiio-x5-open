# v126 AIC/DMA contract live validation

Date: 2026-07-21

Status: **accepted diagnostic with exact recovery**. Final hardware state is safe `fee1:dead`, attached to WSL.

Image: 1,145,684 bytes, SHA-256 `e50e8e6dfaf3e78fe7556c8024000d6abf5f7c07cb8668dc9a6b5190559f920a`. Every image byte and all 12,692 recovery bytes were verified before launch.

Windows `RockboxUAC2DmaDiag` under `0525:a4b7` bound healthy Microsoft `usbaudio2`, composite and HID drivers. Report ID6 worked without usbipd binding.

## Active 48 kHz

Two snapshots over 90,336 additional packets showed stable:

```text
AIC_FR=07180057  AIC_CR=010c4002  OSS=16  PACK16=0
DCCSR=80000001   DTAR=10020034    DRSR=00000018
DCMD=00802302    SWDH=32          DWDH=16  unit=16-byte
```

`DSAR` and `DTCR` advanced as expected. All transport, group, ring, depletion and allocation counters remained zero. LRCLK was 47,991.071 Hz.

## Active 96 kHz

The same `OSS=16`, `PACK16=0`, SWDH32/DWDH16, 16-byte unit, physical `DTAR=0x10020034`, and AICOUT `DRSR=0x18` remained stable over 91,132 additional packets. Every audio integrity/depletion counter remained zero. LRCLK was 95,982.143 Hz.

The physical DMA target is `0x10020034`; `0xb0020034` is the uncached CPU alias and must not be programmed into DTAR.

Final Dev snapshot: 108,499,920 bytes / 2,260,415 packets, queue 12, every packet/group/ring/depletion counter zero. Controlled Dev→hwstub recovery returned 4.3/JZ4760B and all 12,692 protected bytes matched exactly, SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.

This establishes the exact 16-bit baseline. A true 24-bit sink must switch only the direct USB path to OSS24/PACK16=0/SWDH32/DWDH32 with one S24_LE sample expanded into one low-24-bit 32-bit word, and must restore this baseline before local playback or recovery.
