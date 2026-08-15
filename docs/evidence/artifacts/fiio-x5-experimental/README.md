# FiiO X5 first-generation firmware research

This directory contains clean-room tooling and notes for researching the original
FiiO X5 firmware. Nothing here writes to a player.

## Current status

- `x5.fw` is an `SFHI` resource container, not an encrypted monolithic image.
- The file table begins at `0x800` and contains 64-byte records.
- File payloads are addressed in 512-byte sectors and padded to sector boundaries.
- The last four bytes use Ingenic's 32-bit package check derived from CRC-CCITT's
  lookup table. The implementation verifies all three stock images.
- `sys.bin` is raw little-endian MIPS32 code behind reversible XOR obfuscation.
- The upper-left Shortcuts key plus USB enters the X5 recovery updater and shows
  `Waiting SDCard`; this is an SD updater, not the Ingenic USB boot ROM.
- USB ROM access is now confirmed: the X5 answers `JZ4760V1`, and the volatile
  Rockbox hwstub runs as `fee1:dead` and identifies a revision-B JZ4760.
- The PMU is confirmed as an AXP192 on JZ4760 I2C1 at 7-bit address `0x34`.
- Rockbox now monitors AXP192 battery voltage, charging state, and external
  power through read-only I2C transactions; PMU rail and charger writes remain
  intentionally disabled.
- PCM1792A control is a 16-bit GPIO serial link on `PB21/PB28/PB29`; its stock
  initialization is mapped, with the data format intentionally changed from
  stock 24-bit I2S to Rockbox's 16-bit I2S path.
- The stock I2S path is mapped (`PD12` BCLK, `PD13` LRCLK, `PE5` MCLK, and
  `PE7` SDATA), and the complete Rockbox application and SD stage-2
  bootloader build with the official soft-float `mipsel-elf` toolchain.
- USB Audio Class 1 is enabled for native Windows 16-bit stereo playback at
  44.1/48 kHz; HID is disabled because the JZ4760 endpoint budget needs the
  second IN endpoint for asynchronous audio feedback.
- LCD register initialization is extracted exactly, but panel power/backlight
  remains intentionally disabled until its board-level sequence is proven.

## Tool

The tool uses only the Python standard library:

```powershell
python .\sfhi.py info ..\x5fw\fw26\x5.fw
python .\sfhi.py list ..\x5fw\fw26\x5.fw
python .\sfhi.py unpack ..\x5fw\fw26\x5.fw extracted
python .\sfhi.py roundtrip ..\x5fw\fw26\x5.fw rebuilt.fw
python .\sfhi.py replace ..\x5fw\fw26\x5.fw sys.bin sys.reencoded.bin rebuilt.fw
python .\sysbin.py decode extracted\sys.bin sys.dec.bin
python .\sysbin.py encode sys.dec.bin sys.reencoded.bin
python .\panel_trace.py sys26.dec.bin
python .\jzboot.py probe-rom
python .\jzboot.py run-stage1 .\build\hwstub.bin
python .\jzboot.py dump-ddr
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\check-windows-usb-audio.ps1
```

`roundtrip` parses and reconstructs the package without modifying any content. It
must produce a byte-identical file. `replace` preserves the original package
layout, refuses a payload that does not fit its padded slot, updates the catalog
size, and recalculates the package check. Neither command accesses a player.

`sys.bin` uses a reversible XOR obfuscation. The 172-byte key is the first 172
prime numbers reduced modulo 256. It is not encryption. Decoding exposes raw
little-endian MIPS instructions.

See `HARDWARE.md` for the non-persistent USB recovery and hwstub strategy. The
RAM loader deliberately has no NAND write command.

See `BUILD.md` for reproducible Rockbox build commands, artifact hashes, and
the distinction between a successful build and a device-tested boot image.
`verify-port.py` performs the offline source/build/archive acceptance checks.
`check-windows-usb-audio.ps1` is a read-only post-enumeration check that
requires Microsoft's native USB Audio service on the Rockbox audio function.
