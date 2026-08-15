# Boot and hardware research

## Confirmed SoC behavior

The JZ4760B samples `PD17..PD19` as `BOOT_SEL0..2` during reset. The documented
boot modes relevant to this project are:

| `SEL2..0` | Source |
|---|---|
| `111` | NAND at CS1 |
| `100` | SD on MSC0 |
| `110` | USB device, 12 MHz crystal |

Failed NAND, SD, or SPI boot falls back to 12 MHz USB boot. In USB boot, the ROM
enumerates as `601a:4760` and accepts vendor requests plus bulk endpoint 1.

Rockbox documents a USB-ROM gesture on the closely related FiiO X1: power off,
hold the center/select button, then insert USB. The black-screen device appears
as the Ingenic boot ROM. The likely electrical explanation is that select pulls
`PD17/BOOT_SEL0` low, changing the default NAND selection from `111` to USB
selection `110`. The same center-button gesture did not enumerate a USB device
on the X5, so the X1 mapping must not be treated as an X5 fact.

## Confirmed X5 recovery gesture

On the first-generation X5, power off, hold the upper-left Shortcuts key, and
insert USB. A device test on 2026-07-17 entered the built-in recovery updater and
displayed `Waiting SDCard`. Windows did not enumerate either the normal FiiO DAC
(`2972:0005`) or the Ingenic ROM (`601a:4760`) in this state.

This confirms a usable SD-card recovery path, but it is distinct from USB ROM
boot. It also does not yet prove that a modified `sys.bin` is accepted: the SFHI
container check is understood, while any additional updater or executable-level
validation remains to be identified.

## Confirmed USB ROM and hwstub

A device test on 2026-07-17 reached the X5's actual USB boot ROM by holding the
lower-left corner button while resetting with USB connected. A separate test
also succeeded with center held at the same time, but center is not required.
The device enumerated as `601a:4760 JZ4760 USB Boot Device`, and request 0
returned `JZ4760V1`.

The 12,692-byte Rockbox JZ4760B hwstub was then uploaded to `0x80000000` and
executed without initializing or writing NAND. It re-enumerated successfully as
`fee1:dead Rockbox hardware stub` and reported:

- hwstub protocol `4.3.0`
- target `JZ4760(B)`
- chip `4760`, revision `B`
- code `0xf4000000+0x3250`, stack `0xf4003250+0x300`
- transfer buffer `0xf4003550+0xab0`

On Windows 11 ARM64, Zadig's self-signed WinUSB catalog was rejected by Code
Integrity (`0x800b0109`). The working transport is `usbipd-win` 5.3.0 into WSL2,
where the system libusb backend can access both USB identities. Each identity
must be bound separately because execution causes a USB re-enumeration.

## Live button mapping

Read-only GPIO snapshots from hwstub produced the first confirmed X5 mappings:

| Control | GPIO | Active level | Evidence |
|---|---:|---:|---|
| Power/on-off | `PB27` | low | short-press pulses of 160-170 ms; zero transitions in an 8-second idle control |
| Center/select | `PF11` | low | `PFPIN` held at `0x00000557`, returned to `0x00000d57` on release |
| Lower-left corner | `PD17/BOOT_SEL0` | low | `PDPIN` changed by `0x00020000` in all five samples |
| Upper-left corner | `PD27` | low | `PDPIN` changed by `0x08000000` in all five samples |
| Upper-right corner | `PE9` | low | `PEPIN` changed by `0x00000200` in all five samples |
| Lower-right corner | `PE8` | low | `PEPIN` changed by `0x00000100` in all five samples |
| Volume up | `PC31` | low | `PCPIN` changed by `0x80000000` in all five samples |
| Volume down | `PC29` | low | `PCPIN` changed by `0x20000000` in all five samples |
| Wheel encoder channel A | `PE17` | quadrature | leads during counterclockwise rotation |
| Wheel encoder channel B | `PE15` | quadrature | leads during clockwise rotation |

## Storage detection

| Slot | GPIO | Active level | Evidence |
|---|---:|---:|---|
| TF1 | `PB24` | low | `PBPIN` changed from `0xbff0e3ff` empty to `0xbef0e3ff` in five stable samples |
| TF2 | `PB26` | low | `PBPIN` changed from `0xbff0e3ff` empty to `0xbbf0e3ff` in five stable samples |

## Jack detection

| Jack | GPIO | Active level | Evidence |
|---|---:|---:|---|
| Headphone out | none observed | - | no GPIO transition during an insertion/removal cycle |
| Line/coax out | `PF10` | low | `PFPIN` changed from `0x00000d57` unplugged to `0x00000957` in five stable samples |

An initial slow-snapshot test made `PD30` look like center/select. A subsequent
idle trace showed `PD30` toggling continuously with no control touched, so that
mapping was rejected. A controlled seven-second hold identified `PF11`: it was
stable low for the entire hold and returned high in four consecutive release
samples.

High-rate GPIO traces showed the debounced quadrature sequence
`00 -> 10 -> 11 -> 01 -> 00` counterclockwise and its reverse
`00 -> 01 -> 11 -> 10 -> 00` clockwise for `(PE17, PE15)`. Both lines show
contact bounce, so the eventual button driver must use a state-table decoder
rather than counting individual edges.

## Power management

The stock firmware identifies the PMU electrically and by register semantics as
an X-Powers AXP192:

| Property | Confirmed value |
|---|---:|
| I2C controller | JZ4760 I2C1 (`0xb0051000`) |
| 7-bit I2C address | `0x34` |
| DCDC2 voltage register | `0x23` |
| DCDC2 voltage formula | `700 mV + code * 25 mV`, clamped at 2275 mV |

The earlier tentative label of `0x80032040` as the PMU initialization entry was
not supported by the later call-graph audit and is withdrawn. Confirmed stock
I2C calls pass bus 1 through the wrapper and write the unshifted target address
`0x34` to the JZ4760 target-address register. The voltage helper at
`0x8002ef6c` reads and writes AXP192 register `0x23`; its exact conversion
formula is the AXP192 DCDC2 encoding. Stock code requests 1425 mV.

The AXP192 rails are already enabled when the USB ROM is running; therefore a
zeroed JZ4760 LCD register block must not be interpreted as an uninitialized
PMU. A live test enabling LDO2 did not light the panel, and register `0x12` was
restored to its original value `0x5b` immediately afterward.

Rockbox already contains a generic AXP192 implementation in
`firmware/drivers/axp-pmu.c`, but that driver uses the newer asynchronous I2C
API. The X5 target therefore uses the older JZ4760 `i2c_readmem()` interface for
a deliberately read-only first step. It reads power-source/charging status from
register `0x00` and battery voltage from registers `0x78-0x79`; it performs no
AXP192 configuration writes. Invalid or disabled-ADC voltage results retain a
3700 mV startup fallback so Rockbox power initialization cannot wait forever.

FiiO's published comparison table specifies a 3700 mAh battery for the original
X5. The voltage-to-percentage tables in the port are provisional Li-polymer
curves and must be calibrated from live discharge/charge logs before they are
treated as accurate.

## PCM1792A control interface

The PCM1792A control port is a 16-bit, MSB-first, three-wire serial interface
implemented by stock firmware as GPIO bit-banging:

| PCM1792A signal | GPIO | Idle/transaction behavior |
|---|---:|---|
| `MD` (data) | `PB21` | changed before each rising clock edge |
| `MC` (clock) | `PB28` | pulsed low then high for each bit |
| `ML` (latch/chip select) | `PB29` | low for 16 bits, then raised to latch |

The GPIO setup routine is at `0x8002e830`, and the word-transfer routine is at
`0x8002e9b8`. The latter lowers `PB29`, shifts 16 bits through `PB21` while
clocking `PB28`, then raises `PB29`. The stock codec initialization sends these
six 16-bit register words from its shadow-register table:

| Register | Value | Meaning used by stock firmware |
|---:|---:|---|
| 16 | `0xff` | left-channel volume |
| 17 | `0xff` | right-channel volume |
| 18 | `0xd0` | synchronized attenuation load, 24-bit I2S |
| 19 | `0x00` | default control value |
| 20 | `0x00` | default control value |
| 21 | `0x00` | default control value |

Rockbox already supplies the generic PCM1792 codec driver in
`firmware/drivers/audio/pcm1792.c`. Its transaction and volume framework can be
reused, but its original default register policy differs from FiiO's. The X5
scaffold preserves the stock register order and values except for register 18's
data-format field: Rockbox outputs 16-bit samples, so it writes `0xc0` (ATLD plus
16-bit I2S) instead of stock's `0xd0` (ATLD plus 24-bit I2S). The four board
hooks (`pcm1792_set_ml_dir`, `pcm1792_set_ml`, `pcm1792_set_mc`, and
`pcm1792_set_md`) implement the control link with these GPIOs.

## Stock I2S path

The decoded stock audio setup configures the standard JZ4760 AIC pins:

| Signal | GPIO | Function |
|---|---:|---:|
| BCLK | `PD12` | 1 |
| LRCLK | `PD13` | 0 |
| MCLK | `PE5` | 2 |
| SDATA out | `PE7` | 0 |

These match the established Rockbox JZ4760/xDuoo wiring. Stock writes
`0x0121c180` to AIC control, whose output-sample-size field selects 24 bits, in
agreement with PCM1792 register 18 value `0xd0`. Rockbox's PCM core and JZ4760
DMA path instead carry 16-bit stereo samples, so both the AIC output sample size
and PCM1792 format field select 16-bit I2S. The frame remains 64 BCLK cycles and
MCLK remains 256fs. Hardware rates are limited to 44.1 and 48 kHz while the
physical audio path is validated.

The stock output sequencing functions are also identified by their embedded
log strings and direct GPIO writes:

| Function | GPIO | Active level |
|---|---:|---:|
| Line-out mute | `PB25` | high |
| Headphone mute | `PB12` | high |
| Headphone power enable | `PF5` | high |

Stock startup enables headphone power before programming the PCM1792, waits
25 ms, unmutes line-out, waits another 25 ms, and unmutes headphones. Shutdown
mutes headphones, waits 5 ms, and disables headphone power. The Rockbox target
preserves this ordering and additionally asserts line-out mute on close.

## USB DAC target

Rockbox already provides a driverless Windows-compatible USB Audio Class 1
implementation. The X5 port extends the JZ4760 MUSB driver with isochronous OUT,
isochronous feedback IN, and frame-number support. For the initial target:

- UAC1 advertises stereo 16-bit PCM at 44.1 and 48 kHz.
- Audio OUT uses a 192-byte maximum packet; feedback IN uses 4 bytes.
- Mass storage occupies endpoint 1 in both directions.
- USB audio occupies endpoint 2 in both directions.
- HID is disabled on this target because its interrupt-IN endpoint would evict
  the mandatory audio feedback endpoint.
- USB DAC mode defaults to `always`, so a fresh settings database exposes audio
  without requiring the still-dark display.

The JZ4760 completion path releases each non-control endpoint before invoking
the class callback. This ordering is required because USB Audio's fast callback
queues the next isochronous OUT receive immediately; releasing it afterward
would erase that new request and stop playback after the first USB frame.
Audio OUT and feedback IN completions are distinguished by both endpoint number
and direction, even when both directions share endpoint 2.

The complete application and SD stage-2 bootloader build successfully with
Rockbox's bare-metal GCC 9.5.0 soft-float `mipsel-elf` toolchain. The app links
all codecs and USB Audio Class 1 support; neither ELF contains unresolved
symbols or linked NAND/flash routines. These are compile-time results, not a
claim that either image has booted on the X5.

The bootloader is linked at `0x80e04000`. Its startup path expects an existing
SPL to have initialized SDRAM and, for non-Xduoo targets, can relocate a copy
loaded at `0x80004000`. It is therefore a stage-2 loader and must not be sent
directly from the JZ4760 USB ROM. A RAM-only or stock-SPL launch path remains to
be proven before device testing.

The decoded stock `sys.bin` confirms this split. Code at `0x80001920` reads
`DDRC_CFG` at `0xb3020004` and derives the available RAM size from its row,
column, data-width, and bank fields; it does not program the complete DDR
timing sequence. The exact X5 DDR setup therefore lives in the earlier IPL/SPL,
outside the main `x5.fw` payload. A safe stage 1 needs either a live register
capture after stock boot or a verified SPL extraction, not generic 64 MB DDR2
parameters.

## Stock LCD memory layout

The JZ4760B LCD/SLCD controller is at `0xb3050000`. In the decoded FW2.6 image,
the LCD setup routine at `0x800213c4` installs these fixed addresses:

| Purpose | Address |
|---|---:|
| Framebuffer, physical | `0x03e80000` |
| Framebuffer, cached alias | `0x83e80000` |
| Framebuffer, uncached alias | `0xa3e80000` |
| DMA0 descriptor, physical | `0x004b77a0` |
| DMA0 descriptor, virtual | `0x804b77a0` |

The routine stores both framebuffer aliases in its global LCD state, writes the
physical framebuffer pointer into the descriptor's `databuf` field, then writes
the physical descriptor address to `LCD_DA0` at `0xb3050040`. In USB-ROM hwstub
state the complete LCD register block reads zero, as expected because the stock
LCD initialization has not run.

The embedded display configuration names the panel `lcd_24252` and selects
`slcd`. Its geometry fields are 400 by 360 pixels with a 32-bit framebuffer,
which agrees with the allocation calculation in `0x800213c4`. Panel register
addresses and values are each transferred as two bytes through the SLCD data
register. `PC18` is toggled around command transfers and acts as the external
command/data-select signal.

The panel uses an R61509-family 16-bit register map, although the exact compatible
controller variant is not yet proven. The strongest identifiers are the GRAM
address registers `0x0200..0x0202` and window registers `0x0210..0x0213`. Stock
initialization programs the active window as:

| Register | Value |
|---:|---:|
| `0x0210` | `0x003c` |
| `0x0211` | `0x01a3` |
| `0x0212` | `0x0000` |
| `0x0213` | `0x018f` |

This represents 360 positions from 60 through 419 on one axis and 400 positions
from 0 through 399 on the other. The complete stock power-on sequence contains
88 16-bit register writes followed by command `0x0202` to begin GRAM transfer.
`panel_trace.py` extracts that sequence directly from the decoded image, so the
future Rockbox LCD driver can be generated and checked without hand transcription.

A RAM-only panel probe replayed all 88 writes but produced no visible output.
`PC9` is manipulated by stock LCD-related code, but it is not yet proven to be
the backlight control. Neither `PC9` nor any guessed PMU rail is touched by the
current Rockbox LCD scaffold.

The lower-left mapping explains USB ROM entry electrically: pulling
`PD17/BOOT_SEL0` low changes the normal NAND strap `111` to USB strap `110`.
Both center plus lower-left and lower-left alone were reset-tested successfully;
the latter is the minimal confirmed recovery gesture.

## Non-persistent first target

`utils/hwstub/stub/jz4760b` builds to a 12,692-byte raw image. Its startup code is
explicitly designed to run from boot-ROM cache-as-RAM, relocate itself into the
16 KiB TCSM0, and expose the Rockbox hwstub protocol over USB. This allows register
and memory reads without initializing SDRAM and without writing NAND.

The Windows loader is `jzboot.py`:

```powershell
python .\jzboot.py probe-rom
python .\jzboot.py run-stage1 .\build\hwstub.bin
python .\jzboot.py stub-info
python .\jzboot.py dump-gpio
python .\jzboot.py dump-ddr
python .\panel_trace.py .\sys26.dec.bin
```

`dump-ddr` is read-only. It records the controller block and decodes the memory
geometry if `DDRC_CFG` is still initialized; a zero/uninitialized result after
USB-ROM reset is explicitly rejected as a source of stage-1 parameters.

Both USB identities need a libusb-compatible Windows driver such as WinUSB. The
loader itself bundles libusb through the Python `libusb-package` dependency.

## Factory boot

The FiiO X1 SPL can load an XOR-scrambled `factory.x1` from SD and execute it at
`0x80001000`. The X3 Gen2 equivalent loads `x3ii.bin`. On the X5, the confirmed
Shortcuts-key path waits for an SD card and the official update filename is
`x5.fw`. Whether the X5 SPL also supports a separate RAM-only factory payload is
not yet known.

## Persistence policy

No NAND writes are needed for board discovery. Persistent installation is deferred
until all of the following exist:

1. A verified full NAND dump, including repeated IPL copies and SPL.
2. A tested USB recovery path and a restore procedure.
3. GPIO, clock, LCD, storage, PMU, and audio mappings captured from the live board.
4. A bootloader that can chain-load the original `sys.bin` as a fallback.
