# Live X5 RAM bring-up on Linux

This procedure keeps every experimental payload in RAM. It does not call the
NAND reader and contains no NAND program or erase operation.

## Linux host setup

Use a native Linux host with:

- Python 3, PyUSB/libusb, and `usbutils` (`lsusb`);
- root access, or a reviewed udev rule for the X5 USB identities;
- the repository checked out at `$HOME/src/fiio-x5-open` or another local path;
- the verified MIPS toolchain only for builds.

Run every command from the repository root. The loader talks to Linux libusb
directly; no Windows, WSL, `usbipd`, PowerShell, or USB re-attachment wrapper
is required.

The known identities are:

```text
601a:4760  JZ4760 USB ROM
fee1:dead  Rockbox hwstub
0525:a4a9  Rockbox DAC/audio
0525:a4aa  Rockbox Dev
```

Confirm the current identity with:

```sh
lsusb
```

The confirmed USB-ROM gesture is to power off, hold the lower-left corner
button, and connect/reset USB. The upper-left **Shortcuts** gesture is the
separate stock SD recovery path; do not confuse the two.

## Self-test and launch

The Linux-native session wrapper discovers identities with `lsusb` and runs
`jzboot.py` through direct libusb. First prove the ROM→DDR→hwstub path:

```sh
sudo python3 x5-research/x5_session.py self-test
```

The self-test performs this ladder in one physical boot:

1. find the JZ4760 USB ROM;
2. run the captured X5 DDR stage at entry `0x800000a0`;
3. wait for hwstub;
4. capture CP0, clock, RTC, DDR, and TCSM state;
5. upload the position-independent hwstub at Rockbox's address `0x80004000`;
6. jump there and require hwstub to enumerate again.

A passing self-test proves the ROM transfer, captured DDR initialization,
large-RAM writes, cache flush, jump at `0x80004000`, and USB re-enumeration. It
does not prove Rockbox startup or the USB Audio implementation.

Launch one reviewed RAM image only after the self-test passes:

```sh
sudo python3 x5-research/x5_session.py rockbox \
  release/examples/rockbox-v116.x5
```

Use `--uncached-entry` only for the separately documented KSEG1 experiment.
Use `--skip-self-test` only after the self-test has passed during the same
hardware investigation.

Immediately before launching Rockbox, the host primes the TCSM trace with
marker `0x5052454a`. Rockbox replaces it as soon as its entry executes.

## Dev-mode file sync

The Dev profile (`0525:a4aa`) supports filesystem commands without changing
USB profiles or exposing raw sectors. Check that Rockbox mounted a card first:

```sh
sudo python3 x5-research/x5-control.py fs-info
```

`mounted=1` is required. If it reports `mounted=0`, reinsert the card while
Dev mode is running and retry; hotplug performs the mount. Upload one file,
mirror a directory, or install the bundled themes with:

```sh
sudo python3 x5-research/x5-control.py put LOCAL_FILE .rockbox/REMOTE_FILE
sudo python3 x5-research/x5-control.py sync LOCAL_DIRECTORY REMOTE_ROOT
sudo python3 x5-research/x5-control.py themes
```

Running the same sync again should report every file as `unchanged`. Paths are
always relative to the first mounted volume; traversal, absolute paths, files
over 128 MiB, CRC mismatches, and incomplete disconnects are rejected.

## Recover a failed trace

After a failed Rockbox run, enter USB boot mode once and run:

```sh
sudo python3 x5-research/x5_session.py recover
```

Recovery loads hwstub directly from the ROM without initializing DDR. It reads
the trace at `0xf4003fe0`, reads `RTC_HSPR`, restores the stock observed HSPR
value `0x00000108`, and clears the diagnostic TCSM words.

TCSM persistence across the X5 reset gesture must be validated by the first
direct-ROM marker test. Until then, a missing TCSM marker is not proof that the
target instruction did not execute.

## Marker map

| Marker | Last completed point |
|---:|---|
| `0x5052454a` | host primed trace; Rockbox entry not observed |
| `0x58350080` | first Rockbox entry marker |
| `0x58350081` | CP0 status/cause setup |
| `0x58350082` | cache and BTB initialization |
| `0x58350083` | IRAM copy |
| `0x58350084` | init-section copy |
| `0x58350085` | BSS clear |
| `0x58350086` | main stack fill |
| `0x58350087` | IRQ stack fill, before `system_early_init()` |
| `0x58350001`..`0x5835000a` | stages inside `system_early_init()` |
| `0x58350010`..`0x58350022` | native application initialization through early USB monitoring |

The trace contains a magic word, marker, and bitwise complement. A result is
valid only when the magic is `0x58355452` and the complement matches.

For a live startup ladder, park hwstub in SDRAM and select each return point:

```sh
sudo python3 x5-research/x5_session.py ladder \
  release/examples/rockbox-v116.x5
```

All ladder stages through `main-22` passed on 2026-07-17. This proves execution
through early USB monitoring, not USB enumeration. The ladder now continues
through `main-3e` to isolate the later failure. CP0 EBase must be changed from
hwstub's `0xb32b3000` to Rockbox's `0x80000000` before the first tick interrupt;
otherwise startup fails after `kernel_init()`.

## Reproducibility checks

Rebuild the exact 16 KiB DDR/hwstub stage from Linux:

```sh
python3 x5-research/ddr-chain/build_stage.py \
  x5-research/build/ddr-stage.bin
```

The expected SHA-256 is
`bf37699aa81b9b40df5610cc2dd1818908213f5970a461595d6793e99bc0e372`.

Validate a diagnostic Rockbox ELF/raw pair:

```sh
python3 x5-research/verify_rockbox_image.py \
  artifacts/diag-beacon-ladder/rockbox.elf \
  artifacts/diag-beacon-ladder/rockbox.x5 \
  --require-diagnostics
```

The paths above are examples for a private build workspace; the public release
keeps generated build trees out of the repository.

## Historical evidence

Some retained evidence records the original Windows/WSL host used for earlier
experiments. Those records are historical observations, not current launch
instructions. New reproduction commands in this document and the public
README are native Linux commands.
