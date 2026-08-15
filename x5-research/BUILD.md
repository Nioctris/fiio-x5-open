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

From the repository root on Linux:

```sh
mkdir -p build/fiiox5-public-app
cd build/fiiox5-public-app
../../tools/configure --target=fiiox5 --type=normal
PATH=/opt/rockbox-toolchain/bin:$PATH make -j"$(nproc)"
cd ../..
```

Target `302` / `fiiox5` is the first-generation FiiO X5. The expected application files
are `rockbox.elf`, `rockbox.bin`, and `rockbox.x5`.

## Stage-2 bootloader

```sh
mkdir -p build/fiiox5-public-bootloader
cd build/fiiox5-public-bootloader
../../tools/configure --target=fiiox5 --type=b
PATH=/opt/rockbox-toolchain/bin:$PATH make -j"$(nproc)"
cd ../..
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
   path, 256fs/64fs clock ratios and PLL error, read-only PMU access, the audited
   LCD clock/table/delay/pattern invariants, ELF linkage, ABI, and the resource
   archive.

Run the complete static verifier from the Linux repository root after
building:

```sh
python3 x5-research/verify-port.py \
  --source . \
  --app-build build/fiiox5-public-app \
  --boot-build build/fiiox5-public-bootloader
```

## Device-test status

The 2026-07-17 RAM session proved a non-persistent launch path that:

1. initializes or preserves the X5's exact SDRAM setup;
2. loads stage 2 without writing NAND;
3. retains a hardware-reset route back to stock firmware;
4. reaches LCD initialization, `usb_init()`, and `usb_start_monitoring()`
   without writing NAND.

The later v6 session additionally proved Rockbox UAC1 enumeration as
`0525:a4a5`, Microsoft `usbaudio` binding, streaming alternate-setting
activation, and a completed 48 kHz host stream without rebooting. The earlier
`2972:0005` observation remains a stock-firmware control, not Rockbox evidence.
The device-tested v27 soak and current images use the fresh identity
`0525:a4a9`.

After enumeration, verify the directly visible Linux identity and the
Rockbox monitor without changing drivers:

```sh
lsusb -d 0525:a4a9
sudo python3 x5-research/x5-control.py ping
```

The historical PowerShell checker remains a Windows-only control tool for
previous evidence; it is not required for Linux reproduction. Native Linux
uses libusb directly for the JZ4760 ROM, hwstub, and Rockbox identities.

## Latest LCD diagnostic candidate

`artifacts/usb-audio-lcd-clock-table-v33` is the 2026-07-17 RAM-only first-light
candidate. It preserves the device-tested USB Audio implementation, writes
stock `LPCDR=0x0d`, replays the active 84-write panel routine with microsecond
delays, emits a 16x400 black/white PIO strip, and enables PWM1 afterward.

- `rockbox.elf`: `761bdc21d62a1c79f1b8ee09f691a06a7ded72d635557b8beda5cf93396700f7`
- `rockbox.x5`: `574e05b2847fef8b789e9a9f7de3ea88dd35e977d15f6235eb6ad5aa8980f3ba`
- `rockbox.zip`: `f84ecb8dbdea1ebc4a67c71928589f8fe8986cadc04a84f9faecb8633543c1d3`

The candidate passed offline verification and a RAM-only device run. USB Audio
remained healthy for 70 seconds, but the display stayed completely dark; v33 is
therefore a validated negative LCD result, not a first-light image.

`artifacts/usb-audio-lcd-telemetry-backlight-v34` is the next RAM-only
diagnostic. It fixes TCU start/stop semantics, uses the audited stock PWM duty,
adds a one-second static PE1 pulse, and returns a fixed 160-byte read-only
register snapshot through vendor EP0 request `0xc0/0x5a`.

- `rockbox.elf`: `cff4a5c3e9c32e31d22230b302465fe946618b27b1e4e0cc035da1503318e6be`
- `rockbox.x5`: `27ab30cbe96eab8f6768dab849dcf8eabe73e838ac42fbd4247a188afb6da67b`
- `rockbox.zip`: `04f68b5ee8dcdae9fff4f47837515512481ab8c669a787fc406b4daa63efdd4b`

The v34 visual test completed with healthy USB but no panel or backlight output.
Its telemetry attach exposed a configured-bus reset failure, and v35's
reset-priority-only patch was insufficient.

`artifacts/usb-audio-ep0-reset-v36` was the first RAM-only reset candidate. It
quietly retires stale reset state, buffers the first post-reset SETUP, follows
the local hwstub's `SVDOUTPKTRDY` sequencing, and completes status only after
hardware clears `DATAEND`.

- `rockbox.elf`: `2b4b2c15c530cfd567571ca81ab0cd4e007c2fdcf0cabedcc1f7e5ed9908b9cf`
- `rockbox.x5`: `37262de598af4516e21eb91e4210ec41848270356435b2c4d8d09e4f908561b0`
- `rockbox.zip`: `3f61f030528b24cdb908747580a4c012a81841d2c3d1e588b5085f0f8458d174`

The expanded verifier covers reset callback suppression, endpoint interrupt
masks, `DATAEND` status latching, nested EP0 re-arm ordering, repeated-reset
invalidation, and post-reset SETUP buffering.

`artifacts/usb-audio-lcd-bus-probe-v37` is the offline-ready follow-up. It adds
only a deselected-panel `0x55/0xaa` SLCD transition probe and explicit PE1
trigger clearing to the v36 base.

- `rockbox.elf`: `2e1586c203103fe0a8617b62d8ae314d7009be83d2f6d8023283c61a87dd394f`
- `rockbox.x5`: `ee50f0c4d8099167c0bb25805928d9e88e4d9682e134c684e15ee70d133c7ca0`
- `rockbox.zip`: `2afa5c91ab4b4865a6a42318662bdaf236bac818c8626d0300c48f7b64514cd4`

Run v37 directly for the shortest live path: it also validates v36's reset
recovery while measuring whether the SLCD engine and physical pads move. If it
fails during USB reattach, use v36 as the isolation fallback. Both are RAM-only.

## Current USB Audio artifact

`artifacts/usb-audio-ep0-index-fix-v48` is the current normal RAM-only image.
The v47 hardware trace proved that cancellation left `USB_INDEX=2`, causing the
`SET_CONFIGURATION` status response to access `TXCSR2` instead of `CSR0`. The
driver now restores endpoint 0 after cancellation and explicitly selects it in
every EP0 control path.

On 2026-07-18, Windows 11 ARM64 bound v48 as `0525:a4a9`, reported the USB
composite parent and USB Audio child at `ProblemCode 0`, and exposed
`Headphones (6- Rockbox media player)` as an `OK` render endpoint. The clean
build contains no `x5_usb_trace` symbol and passed the complete static verifier.

- `rockbox.elf`: `b9914f421abe4f775afcfb0649230709b874dd50a775a1d40c17e5f6eb33c958`
- `rockbox.x5`: `0cea31b92a7dc2b88c3f29f8aa896733b31a3f260aa0dd622b638fd1d069134e`
- `rockbox.zip`: `3ad206540aa799b6f7e8245a2ca29693208e85c53db5dbcdbde60d01da38bef4`

## Current LCD and menu artifact

`artifacts/lcd-rotated-font20-v60` is the RAM-only follow-up to the first
complete Rockbox menu boot. The v57 exception display localized the earlier
reset to a divide by zero in `jz_sd_set_clock`: an encoded `MSCCDR` divider of
zero means divisor one. v58 corrected that decode, and v59 allowed Rockbox to
continue without mounted storage while exposing a separate `0525:a4aa` CDC
serial diagnostic identity. On hardware, v59 reached the main menu and accepted
button input, proving the panel initialization, GPIO bit-banged pixel path, and
full application loop.

The v59 test also exposed two presentation errors: Rockbox described the panel
as 360x400 even though stock uses a logical 400x360 framebuffer, and its
12-pixel built-in font was the only font available without a mounted
`.rockbox`. v60 changes the logical geometry to 400x360, maps update rectangles
as `(x,y) -> (419-y,x)`, and embeds `20-Terminus` as the system font. It builds
successfully with the verified GCC 9.5.0 soft-float toolchain and awaits the
RAM-only visual orientation test.

- `rockbox.elf`: `b44b85b0ac86354be59cb42da7133fe42f2ca4e51fa5c22ca8c35f7189ead7ba`
- `rockbox.x5`: `6d207c3704d6cd4ec8c2d4b0c2c2794d370fb59c74d89d45a0f22ed13a4bdca3`
- `rockbox.zip`: `93590d1c8a9fc5bfb7e2ffe4bf509a78ddb1a2c97584d0f81d52ba2d54037c02`
