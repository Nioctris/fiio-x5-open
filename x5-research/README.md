# FiiO X5 first-generation firmware research

This directory contains clean-room tooling and notes for researching the original
FiiO X5 firmware. The tools are not uniformly read-only: host orchestration can
attach USB, upload RAM payloads, switch modes, and the Dev file-sync commands
can write removable storage. No NAND program/erase operation is intended here;
review every hardware command and keep experiments RAM-only.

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
- Dev mode (`0525:a4aa`) now carries a bounded file-sync protocol over the
  existing CDC bulk endpoints. The host can compare size plus CRC32, create
  relative directories, and replace files through a flushed temporary file;
  disconnects abort and remove incomplete uploads. Four lightweight X5 color
  themes are staged under `themes/` for the first mounted-card sync.
- PCM1792A control is a 16-bit GPIO serial link on `PB21/PB28/PB29`. The
  device-tested path keeps the DAC's stock 24-bit I2S setting while the JZ4760
  AIC accepts Rockbox's 16-bit source samples.
- The stock I2S path is mapped (`PD12` BCLK, `PD13` LRCLK, `PE5` MCLK, and
  `PE7` SDATA), and the complete Rockbox application and SD stage-2
  bootloader build with the official soft-float `mipsel-elf` toolchain.
- The v27 RAM soak image enumerates as `0525:a4a9 Rockbox media player`, binds
  to Microsoft's USB Audio driver, and produces audible 48 kHz stereo output
  through both exclusive and shared WASAPI. See `USB_AUDIO_WINDOWS.md` for the
  complete implementation and test record. The earlier `2972:0005` observation
  was the standard firmware after a reboot, not a Rockbox identity.
- The stock LCD sequence is mapped: `PF0` panel power, `PE4` reset, `PC18`
  command/data, `PC9` chip select, and TCU/PWM1 on `PE1` for the backlight. A
  bounded-PIO Rockbox driver was tested in RAM as v28, but stalled before USB
  enumeration and showed no visible output; that did not prove a CPU stall
  because the RAM handoff inherits live MUSB state. The USB-first v30-v32
  images stayed enumerated through every LCD stage but remained black. A fresh
  stock audit found an active 84-write table, microsecond callback delays, and
  runtime `LPCDR=0x0d` rather than the previously claimed divider 31. The v33
  candidate applies those corrections and emits a bounded black/white PIO strip
  before enabling the backlight; its device test remained completely dark. v34
  fixes direct writes to the TCU's write-only start/stop registers, performs a
  bounded static PE1 pulse, and exposes a fixed read-only EP0 register snapshot.
  Its live visual test remained completely dark. The telemetry attach exposed
  a separate configured-bus reset failure; v36 now buffers the first post-reset
  SETUP and uses the hwstub-proven JZ4760 EP0 acknowledgement sequence.

## Tool

The tool uses only the Python standard library:

```sh
python3 x5-research/sfhi.py info path/to/x5.fw
python3 x5-research/sfhi.py list path/to/x5.fw
python3 x5-research/sfhi.py unpack path/to/x5.fw extracted
python3 x5-research/sfhi.py roundtrip path/to/x5.fw rebuilt.fw
python3 x5-research/sfhi.py replace path/to/x5.fw sys.bin sys.reencoded.bin rebuilt.fw
python3 x5-research/sysbin.py decode extracted/sys.bin sys.dec.bin
python3 x5-research/sysbin.py encode sys.dec.bin sys.reencoded.bin
python3 x5-research/panel_trace.py sys26.dec.bin
sudo python3 x5-research/jzboot.py probe-rom
sudo python3 x5-research/jzboot.py dump-ddr
```

The USB loader and diagnostics are written for native Linux/libusb. Use
`x5-research/LIVE_BRINGUP.md` for the complete ROM→hwstub→RAM procedure. The
historical Windows audio checker remains available as a Windows-specific
control tool, but it is not required for Linux reproduction.

`roundtrip` parses and reconstructs the package without modifying any content. It
must produce a byte-identical file. `replace` preserves the original package
layout, refuses a payload that does not fit its padded slot, updates the catalog
size, and recalculates the package check. Neither command accesses a player.

`sys.bin` uses a reversible XOR obfuscation. The 172-byte key is the first 172
prime numbers reduced modulo 256. It is not encryption. Decoding exposes raw
little-endian MIPS instructions.

See `HARDWARE.md` for the non-persistent USB recovery and hwstub strategy. The
RAM loader deliberately has no NAND write command.

See `LCD_CONTROLLER_AUDIT.md` for the cross-version controller order,
descriptor geometry, corrected cold-init DMA observation, and the staged
first-light test matrix.

See `BUILD.md` for reproducible Rockbox build commands, artifact hashes, and
the distinction between a successful build and a device-tested boot image.
`verify-port.py` performs the offline source/build/archive acceptance checks.
`check-windows-usb-audio.ps1` defaults to the experimental Rockbox UAC1 profile.
Use `-Profile Stock` only to inspect the standard firmware as a control.
