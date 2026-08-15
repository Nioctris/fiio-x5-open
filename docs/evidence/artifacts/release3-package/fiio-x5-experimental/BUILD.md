# FiiO X5 Rockbox port build notes

## Toolchain

The verified build uses Rockbox's bare-metal toolchain:

- GCC 9.5.0 (`mipsel-elf-gcc`)
- Binutils 2.38
- soft-float MIPS32 little-endian ABI

The source patch is based on Rockbox commit
`c35271a3f060dc16e63786d5cf34510774910e39`.

The distro `mipsel-linux-gnu` compiler is not suitable for release artifacts:
its `libgcc` ABI differs from the Rockbox soft-float firmware ABI.

## Application

From a clean Rockbox source tree containing the X5 port:

```sh
mkdir build/fiiox5-public-app
cd build/fiiox5-public-app
/path/to/rockbox/tools/configure --target=fiiox5 --type=normal
PATH=/opt/rockbox-toolchain/bin:$PATH make -j$(nproc)
```

Target `302` / `fiiox5` is the first-generation FiiO X5. The expected application files
are `rockbox.elf`, `rockbox.bin`, and `rockbox.x5`.

## Stage-2 bootloader

```sh
mkdir build/fiiox5-public-bootloader
cd build/fiiox5-public-bootloader
/path/to/rockbox/tools/configure --target=fiiox5 --type=b
PATH=/opt/rockbox-toolchain/bin:$PATH make -j$(nproc)
```

The resulting `bootloader.bin` is not a JZ4760 USB-ROM stage. It assumes SDRAM
has already been initialized by an SPL. Do not write it to NAND and do not send
it directly to USB ROM address `0x80004000`.

## Verified artifact properties

Application:

- entry point: `0x80004000`
- ELF size: text 1,084,320; data 8,788; bss 736,968 bytes
- `rockbox.elf` SHA-256:
  `c5431643e4aa83012bf1252598d98ec090aad1713a8b7caada6ab962d96c09ad`
- `rockbox.bin` / `rockbox.x5` SHA-256:
  `511e543c9ac39cef8bfe8ff5cc289f6127a9bd80a7fbdbedf77e6b1018257243`
- resource package `rockbox.zip` SHA-256:
  `755a746e70c22f4e83ba250bb1bde34641d3f45fbc591a022598c8f7146b48f4`

Stage-2 bootloader:

- entry point: `0x80e04034`
- ELF size: text 124,308; data 76; bss 359,124 bytes
- `bootloader.elf` SHA-256:
  `90dde8ca417c62d4257cbd75afc890e01e6bdf0f5a0bd73a6592bf236b047906`
- `bootloader.bin` SHA-256:
  `7b961a461480cef9ab09cb19f7c0f9074bc25ee7b6b2ed11afaf6047c20142f9`

These hashes describe the 2026-07-17 read-only-PMU, 16-bit-I2S pre-device-test
build and will change after any source edit or rebuild.

## Static acceptance checks

1. `git diff --check` reports no errors.
2. `mipsel-elf-nm -u` reports no undefined symbols for either ELF.
3. Neither ELF exposes symbols matching `nand`, `write_page`, `erase_block`,
   or `flash`.
4. The application build contains `firmware/usbstack/usb_audio.o` and no
   `usb_hid.o`.
5. `readelf -A rockbox.elf` reports `Tag_GNU_MIPS_ABI_FP: Soft float`.
6. Applying only `source-port.patch` to the clean base commit reproduces
   successful application and bootloader builds.
7. `verify-port.py` checks packet capacity, endpoint allocation, reentrant
   completion ordering, USB Audio direction handling, the 16-bit PCM1792/AIC/DMA
   path, 256fs/64fs clock ratios and PLL error, read-only PMU access, ELF
   linkage, ABI, and the resource archive.

Run the complete static verifier from WSL after building:

```sh
python3 verify-port.py \
  --source /path/to/patched/rockbox \
  --app-build build/fiiox5-public-app \
  --boot-build build/fiiox5-public-bootloader
```

## Device-test gate

Before calling the port bootable, prove a non-persistent launch path that:

1. initializes or preserves the X5's exact SDRAM setup;
2. loads stage 2 without writing NAND;
3. retains a hardware-reset route back to stock firmware;
4. enumerates as UAC1 on Windows before enabling any unverified LCD/PMU writes.

After enumeration, verify the native Windows binding without changing drivers:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass `
  -File .\check-windows-usb-audio.ps1
```

Success requires an `OK` audio function using Microsoft's `usbaudio` or
`usbaudio2` service. WinUSB/libusb is correct only for the separate JZ4760 ROM
and hwstub research identities, never for the Rockbox audio function.
