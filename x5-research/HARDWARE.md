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

Direct SD selection requires `100`: both `PD17/BOOT_SEL0` and
`PD18/BOOT_SEL1` low while PD19 remains high. The confirmed lower-left X5
button controls only PD17, changing normal `111` to USB `110`; no mapped button
controls PD18. A one-button direct SD boot is therefore unavailable with the
known wiring. The only X5 MSC0 slot is TF2 on the Port E route, while the
Ingenic ROM-oriented MSC0 bootstrap macro selects Port A, and cold-reset card
power through PF7 remains unqualified. See `SD_TEMP_BOOT.md`.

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

Stock firmware 2.6 confirms that the hotplug path logging `MMC0 Card Insert!`
reads GPIO 58 (`PB26`); the corresponding `MMC1` path uses GPIO 56 (`PB24`).
The Rockbox logical drives therefore map PB24 to MSC1/PD and PB26 to MSC0/PE.

## Jack detection

| Jack | GPIO | Active level | Evidence |
|---|---:|---:|---|
| Headphone out | none observed | - | no GPIO transition during an insertion/removal cycle |
| Line/coax out | `PF10` | low | `PFPIN` changed from `0x00000d57` unplugged to `0x00000957` in five stable samples |

The lack of a direct JZ4760 GPIO transition does not mean the headphone jack is
electrically invisible. Stock-firmware disassembly shows an AXP192 ADC helper at
`0x8002f050`. Its caller at `0x8001fd60` samples AXP GPIO2/GPIO3 through voltage
registers `0x68`/`0x6a` and compares the result near 1.5 V; this is the strongest
candidate for headphone insertion/change detection. A second caller at
`0x800200f4` samples GPIO0/GPIO1 through `0x64`/`0x66` for left/right output
fault monitoring. These channel purposes are inferred from the call sites and
must still be confirmed with live, read-only ADC traces.

No headphone-output current sensor has been found. The AXP192 current ADCs
measure USB, AC input, and battery paths, while the PCM1792A, OPA1612, and
LMH6643 provide no downstream load telemetry. The existing hardware can
therefore support jack/fault detection and user-bound headphone profiles, but
cannot determine exact impedance or identify a headphone model. Automatic
profiles must not infer impedance or change EQ; without added current-sense
hardware they should be selected by the user and may only apply explicit gain,
volume-limit, and EQ settings.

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

### Registers used by this fork

The defaults of the settings write nothing. All three were tested on a player.

| Register | Bits | Use |
|---|---|---|
| `0x30` | 1:0 | USB input current limit: `10` = 500 mA, `11` = 100 mA |
| `0x32` | 7 | set to turn all outputs off, as stock does to power off |
| `0x33` | 7 | battery charging enable |

Measured at the USB port: about 500 mA while charging and 300 mA with charging
disabled, which is what the running player itself draws.

Hibernating the SoC, as on the xDuoo X3, leaves the X5 powered. A watchdog reset
always starts the stock firmware, unless Shortcuts is held. To disarm the
watchdog, also stop its clock (`TSSR` bit 16): clearing `WCER` alone still let it
reset the player.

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
reused, but its original default register policy differs from FiiO's. The
device-tested X5 path preserves the stock register order and `0xd0` register 18
value. The PCM1792A therefore remains in 24-bit I2S mode while the JZ4760 AIC
accepts Rockbox's 16-bit source samples; this is the combination that produced
audible Windows USB Audio output. The four board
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
| Line-out mute | `PA25` | high |
| Headphone mute | `PB12` | high |
| Headphone power enable | `PF5` | high |

Stock startup enables headphone power before programming the PCM1792, waits
25 ms, unmutes line-out, waits another 25 ms, and unmutes headphones. Shutdown
mutes headphones, waits 5 ms, and disables headphone power. The Rockbox target
preserves this ordering and additionally asserts line-out mute on close.

### Sample rate clocks

Stock firmware 2.7 derives PLL1 from PLL0 and selects its settings by the PLL0
frequency, 576 MHz here. This fork uses the same values for local playback:

| Rate | `CPPCR1` | `I2SCDR` | AIC `I2SDIV` | Error |
|---:|---:|---:|---:|---:|
| 44.1 kHz | `0x6a0a3200` | `0x33` | 3 | +30 ppm |
| 48 kHz | `0x20110800` | `0x4a` | 3 | 0 |
| 88.2 kHz | `0x5a093600` | `0x28` | 3 | -36 ppm |
| 96 kHz | `0x20160800` | `0x0e` | 3 | 0 |

The control bits for the PLL1 source, enable and lock are not included in
`CPPCR1`. The values for other PLL0 frequencies and for 176.4 and 192 kHz are in
`audiohw-fiio_x5.c`; the two high rates are not enabled.

## USB DAC target

> **In this fork** the DAC is an asynchronous UAC2 device, `0525:a4c0`. A
> feedback endpoint reports the player's sample rate in 16.16 format per
> microframe at high speed, or per frame at full speed. The rate is
> steered so that the audio buffer stays about half full (63 of 127). The
> adaptive UAC1 profile below is the original author's earlier work.
>
> USB 2.0 asks for 10.14 in three bytes at full speed, but USB Audio Player PRO
> on Android rejects that and takes 16.16 in four.
>
> With one phone (Poco F6, Android 16) the link fails at high speed: the speed is
> negotiated, the bus is reset about every 0.2 s and no SETUP ever arrives. The
> cause is not known; the PHY tuning register `USBPCR` is left as the boot chain
> set it. In USB DAC mode the driver therefore reconnects with `HSENAB` cleared
> after four such resets in a row.

There are two distinct USB-audio identities in this investigation. The X5's
stock firmware exposes its dedicated USB Audio 2.0 controller as `2972:0005`,
using FiiO services `fiio_usbaudio` and `fiio_usbaudioks`. Seeing this identity
after an experimental launch means the player returned to stock firmware; it
must not be reported as Rockbox USB success.

The fallback path is Rockbox's driverless Windows-compatible USB Audio Class 1
implementation. The X5 port extends the JZ4760 MUSB driver with isochronous OUT
and frame-number support. The device-tested Windows profile uses adaptive mode
and omits the asynchronous feedback endpoint. For that path:

The first parked UAC1 test stayed in Rockbox but enumerated as Windows error
`0000:0004` (`Set Address Failed`). A RAM event trace showed two independent
EP0 defects: `FADDR` was written before the status-stage interrupt, and the
hardware-managed zero-length status packets were never reported complete to
`usb_core`. Deferring `FADDR` and notifying both status directions allowed the
host to read all descriptors, select configuration 1, and select streaming
alternate setting 1.

The first enumerated image still rebooted when audio data arrived because the
bring-up path parked before normal `pcm_init()` and `dsp_init()`. Moving those
initializers before `usb_init()` produced `usb-audio-ram-v6`: Windows bound it
as `0525:a4a5` through Microsoft `usbaudio`, and a 48 kHz stream completed while
the Rockbox identity remained present and healthy.

- UAC1 advertises stereo 16-bit PCM at 44.1 and 48 kHz.
- Audio OUT uses a 192-byte maximum packet on endpoint 2.
- HID is disabled on this target during USB Audio bring-up.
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
symbols or linked NAND/flash routines. RAM-only v27 produced audible Windows
audio. After EP0 reset and indexed-register hardening, normal v48 enumerated
with both Windows PnP nodes at `ProblemCode 0` and exposed an `OK` render
endpoint. The stage-2 bootloader is not yet device-validated.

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

## LCD output by DMA

This fork sends frames as the stock firmware does. It was tested on a player: a
full frame takes 14 ms (25 ms with the clock that X-Boot leaves), against 550 ms
when the CPU drives the pins.

- X-Boot leaves the LCD controller running with the stock settings, so only the
  descriptors and their addresses have to be replaced. Clear `LCD_CTRL.ENA`, write
  `LCD_DA0` and `LCD_DA1`, set `ENA` again.
- Do not stop the LCD clock. A build that repeated the whole stock setup,
  including `CLKGR0` bit 28, hung the player. The clock is the likely cause, but
  this was not isolated.
- `LPCDR` was `0x18` after X-Boot, not the `0x0d` that stock sets later.
  Changing the divider between frames, with the LCD clock running, works: with
  `0x0d` a full frame takes 14 ms instead of 25, less than a scan of the panel
  (16.15 ms). Measured on a player; no tearing seen, no failed transfers.
- The frame holds 32-bit `0x00RRGGBB` pixels in panel order, 400 lines of 360:
  `frame[x * 360 + y]` is the pixel at logical `(x, y)`.
- To send it, wait until `SLCD_STATE` bit 0 is clear, write the data cache back,
  select `SLCD_CFG` pixel mode `0x0d00` and set `SLCD_CTRL` bit 1. The panel's
  write address wraps after a full frame, so the window is set only once.

Descriptors are eight words, read from uncached memory:

| Word | Command (`DA0`) | 1x1 foreground 0 | Frame (`DA1`) |
|---:|---:|---:|---:|
| 0, next | foreground 0 | command | itself |
| 1, source | 0 | any small buffer | frame |
| 2, ID | any | any | any |
| 3, length | `0x20000000` | 1 | 144000 |
| 4-6 | 0 | 0 | 0 |
| 7, size | 0 | `0x00010001` | `0x01680190` |

### Frame mark

- The panel signals each scan with a rising edge on PB30, every 16.15 ms (62 Hz,
  measured). The stock firmware sets `SLCD_CTRL` bit 1 in that pin's interrupt
  handler.
- The panel scans in the order in which a frame is written, along the 400-pixel
  side. A frame sent at a random time tears vertically: with the clock that
  X-Boot leaves the scan passes it, as the frame takes 25 ms.
- Panel register `0x000d` is `0x8000` in the stock table: mark enabled, line 0.
  With that a frame still tore at a fixed place, at about a quarter of the
  width. With line 160 (`0x80a0`) no tear is visible. The limits have not been
  measured; the estimate for 25 ms frames is 2.3 to 9.6 ms after line 0, line 160
  is about 5.8 ms. Line 160 shows no tear with 14 ms frames either.
- Channel 1 descriptors can be chained: with two that point to each other the
  controller takes the two frame buffers in turns.

The next section is the original author's record and predates this work.

## Stock LCD memory layout

The JZ4760B LCD/SLCD controller is at `0xb3050000`. In the decoded FW2.6 image,
the LCD setup routine at `0x800213c4` installs these fixed addresses:

| Purpose | Address |
|---|---:|
| Framebuffer, physical | `0x03e80000` |
| Framebuffer, cached alias | `0x83e80000` |
| Framebuffer, uncached alias | `0xa3e80000` |
| Active DMA0 command descriptor | `0x03ffff00` |
| Active DMA0 1x1 frame descriptor | `0x03ffff20` |
| Active DMA1 full-frame descriptor | `0x03ffff80` |
| Inactive palette-style descriptor | `0x004b77a0` |

For stock SLCD mode `0x0d`, `LCD_DA0` receives `0x03ffff00` and `LCD_DA1`
receives `0x03ffff80`. The earlier `0x004b77a0` identification followed an
inactive palette branch. In USB-ROM hwstub state the complete LCD register
block reads zero, as expected because the stock LCD initialization has not run.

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
from 0 through 399 on the other. Stock exposes a logical 400x360 framebuffer
rotated into this physical window; the mapping is
`(logical_x, logical_y) -> (419 - logical_y, logical_x)`. First light was
established with a temporary 360x400 Rockbox framebuffer. The v60 driver now
uses the stock 400x360 geometry and transforms partial-update windows into the
physical coordinates while preserving the controller's native stream order.

The active stock power-on routine at `0x80022ab4` contains 84 16-bit register
writes followed by command `0x0202` to begin GRAM transfer. The four leading
window writes in the earlier 88-entry extraction come from a separate helper at
`0x800229dc` and are not called by that active initialization path.

The embedded controller configuration at `0x803ab040` confirms
`LCD_CFG=0x9000008d`, initial `LCD_CTRL=0x20000005`, and
`SLCD_CFG=0x00001100`. The adjacent `0x1f` word is written to `LCD_OSDC`; it is
not a clock divider. Stock computes `400 * 360 * 280 = 40,320,000 Hz`, divides
the 576 MHz PLL source, subtracts one, and writes `LPCDR=0x0d`, producing about
41.14 MHz. Stock command mode remains `0x1100`; 16-bit pixel transfers use
`0x0d00`. Earlier claims of divider 31 and values `0x1000`/`0x0c00` were
incorrect.

The outer stock initialization at `0x800235f8` identifies the board controls:

| Purpose | GPIO / peripheral | Stock behavior |
|---|---|---|
| Panel power | `PF0` | drive high before panel setup |
| Panel reset | `PE4` | high 10 ms, low 10 ms, high 20 ms |
| Command/data select | `PC18` | low around command writes, high otherwise |
| Panel chip select | `PC9` | high during reset, low for initialization and pixels |
| Backlight | TCU/PWM1 on `PE1` | 50 kHz, active-high duty cycle |

A previous RAM-only panel probe replayed the combined 88 writes but produced no visible
output. It mislabeled `PC9` as the backlight, never enabled PWM1 on `PE1`, and
raised panel chip-select after the pixel transfer. The first integrated Rockbox
driver corrected those differences, but its v28 RAM test still produced no
visible output and did not reach USB enumeration. Because a per-pixel bounded
wait can still accumulate across a 360x400 update, v29 disables both the panel
register sequence and all framebuffer writes to isolate the earlier controller,
GPIO, and PWM setup.

The v30 live-step test moved the same controller, GPIO, reset, and PWM writes
until after USB Audio enumeration. `0525:a4a9` stayed continuously present
through every step, although the uninitialized panel remained visually black.
The writes are therefore safe individually in the post-USB state; the failed
v29 boot is an initialization-order problem rather than a single destructive
register value. Stock disassembly also confirms PWM1 uses 50 kHz, mode `2`
(initial low and abrupt shutdown), and a 240-count period. Its running maximum
brightness uses half-count 22, about 90.8 percent high duty; half-count zero is
only the transient initialization value. An earlier claim that zero was stock's
running 100-percent value was incorrect.

The stock byte-write routines at `0x800226f0` and `0x80022788` also reveal a
timing requirement missed by the initial driver: each SLCD byte is bracketed by
one-microsecond delays as well as BUSY waits. Command writes lower `PC18`, delay
one microsecond, write `SLCD_DATA` with bit 31 set, delay again, wait for BUSY,
then raise `PC18`. Data writes use the same delay-write-delay-wait cadence
without changing `PC18`.

Device tests v31 and v32 ran the complete table and a 120x120 RGB PIO transfer
after USB enumeration. USB remained continuously present in both runs, while
the panel stayed completely black with no visible flash. This rules out a CPU
stall in the table or bounded pixel loop, but it does not prove physical SLCD
bus activity.

The v33 candidate corrects the active table to 84 entries, applies the audited
100/200 microsecond delays at their exact positions, writes complete
`LPCDR=0x0d` with the stock clock-source bits, and preserves `LCD_CTRL.ENA=0`
and `SLCD_CTRL.DMA_EN=0` for a CPU-driven PIO test. The architecture and other
Ingenic drivers permit this, but the later cross-version audit found that X5
stock cold init and resume actually issue PIO with `LCD_CTRL.ENA=1` and
`SLCD_CTRL=5`; only panel-off clears the SLCD DMA bit. Descriptors are still
unnecessary for the current DMA-disabled experiment. Its final transfer is
exactly 6,400 black/white RGB565 writes to a 16x400 strip before PWM1 is enabled.

The v33 RAM test completed all timed stages while `0525:a4a9` remained present
and healthy for 70 seconds. Windows reported the Microsoft `usbccgp` and
`usbaudio` services as OK, but the panel remained completely dark with no
backlight, flash, or visible strip. Correcting the SLCD clock and active table
was therefore necessary for fidelity but insufficient for first light. Because
even the PWM-only visual state was absent, backlight electrical state must be
validated independently before drawing further conclusions from panel pixels.

The backlight audit found that the original Rockbox driver used
`__tcu_start_counter()` and `__tcu_stop_counter()`, whose JZ4760 definitions
perform read-modify-write on write-only `TESR/TECR`. Stock always writes the
channel mask `2` directly. It also disables PWM before a duty update and remuxes
PE1 to GPIO-low when off. No LCD or backlight caller in firmware 2.0, 2.6, or
2.7 performs a prerequisite AXP192 write; the PMU is not the missing step.

The v34 candidate reproduces those TCU writes, applies stock half-count 22,
pulses PE1 static-high for one bounded second, and returns it low. It adds a
fixed read-only EP0 vendor request that reports software phase/result plus
clock, LCD/SLCD, GPIO C/E/F, and TCU register snapshots. The request accepts no
host-selected address or write operation and does not change USB descriptors.

The live v34 run produced no visible light even during the static PE1-high
pulse. Before its register snapshot could be read, attaching the configured
device to WSL caused a bus reset that the old JZ4760 driver did not survive.
v35 proved that interrupt priority alone was insufficient. The v36 driver now
quietly clears the old endpoint generation, buffers a SETUP received during
class deconfiguration, and follows the local hwstub's documented rule of
holding `OUTPKTRDY` until data, status, or stall can acknowledge it. This must
be validated before the absence of telemetry is interpreted as LCD evidence.

The full controller audit is in `LCD_CONTROLLER_AUDIT.md`. v37 adds a bounded
two-pattern bus probe while PC9 is high, temporarily slows SLCD to divider
`0x7ff`, records BUSY and PC pad transitions, restores divider `0x0d`, and then
runs the existing panel timeline. It also explicitly clears and records PE1's
trigger-select state. LCD DMA and descriptor addresses remain untouched.

The lower-left mapping explains USB ROM entry electrically: pulling
`PD17/BOOT_SEL0` low changes the normal NAND strap `111` to USB strap `110`.
Both center plus lower-left and lower-left alone were reset-tested successfully;
the latter is the minimal confirmed recovery gesture.

## Boot diagnostics

An RTC-only startup trace initially appeared to show that Rockbox did not reach
its first instruction. That interpretation is withdrawn until `RTC_HSPR`
retention across the exact reset/USB-ROM gesture is tested. A live hwstub write
proved that the register accepts the marker, but did not independently prove
retention across that reset path.

The replacement diagnostic writes an integrity-checked trace at TCSM address
`0xf4003fe0` before attempting the RTC write. The direct hwstub occupies
`0xf4000000..0xf4003550`; ordinary control transfers use the lower part of its
remaining transfer buffer, leaving the trace near the top of TCSM available for
immediate recovery. The first live session must still verify that TCSM contents
survive the physical reset used to re-enter USB ROM mode.

The position-independent hwstub can also be uploaded to `0x80004000`, the exact
Rockbox load/entry address, after DDR initialization. Successful re-enumeration
from there isolates the complete ROM/DDR/cache/EXEC chain from Rockbox startup.

## Non-persistent first target

`utils/hwstub/stub/jz4760b` builds to a 12,692-byte raw image. Its startup code is
explicitly designed to run from boot-ROM cache-as-RAM, relocate itself into the
16 KiB TCSM0, and expose the Rockbox hwstub protocol over USB. This allows register
and memory reads without initializing SDRAM and without writing NAND.

The Linux loader is `x5-research/jzboot.py`:

```sh
sudo python3 x5-research/jzboot.py probe-rom
sudo python3 x5-research/jzboot.py run-stage1 \
  release/recovery/ddr-hwstub-stage1-v4.bin \
  --address 0x80000000 --entry 0x800000a0
sudo python3 x5-research/jzboot.py stub-info
sudo python3 x5-research/jzboot.py dump-gpio
sudo python3 x5-research/jzboot.py dump-ddr
python3 x5-research/panel_trace.py path/to/sys26.dec.bin
```

`dump-ddr` is read-only. It records the controller block and decodes the memory
geometry if `DDRC_CFG` is still initialized; a zero/uninitialized result after
USB-ROM reset is explicitly rejected as a source of stage-1 parameters. Native
Linux uses libusb directly; root or an appropriate udev rule is required.

## Factory boot

The FiiO X1 SPL can load an XOR-scrambled `factory.x1` from SD and execute it at
`0x80001000`. The X3 Gen2 equivalent loads `x3ii.bin`. The X5 equivalent is now
proved statically: stock X-Boot looks for `factory.x5`, reads it to
`0x80001000`, applies the same repeating prime-XOR transform, and executes it.
Only failure/absence of the factory path falls through toward `x5.fw`.

The decoded IPL loads nominal NAND pages `0x400..0x5ff` (1 MiB from offset
`0x200000`) into uncached `0xa2000000` and jumps to X-Boot at `0x82000000`.
Two live read-only extractions of those pages were byte-identical, SHA-256
`40b67b4d30926e952d49eb3a61810097721c4ded60bff2ebc709bb37e5003454`.
The factory filename is at `0x8201ad98`; X-Boot reads it to `0x80001000`, XORs
in place, and calls that address at `0x82012810`.

`artifacts/sd-factory-hwstub-v1/` packages the exact audited position-independent
hwstub in this format and is accepted live: cold X-Boot produced hwstub
4.3/JZ4760B directly, with normal subsequent stock boot after card removal. Its
single-file disposable-card test contained no `x5.fw`; the SFHI updater remains
persistent and prohibited.

The complete `artifacts/sd-factory-rockbox-v1/` stage passed RAM testing and
cold encoded X-Boot launch. Its internal hashes, cache handoff, Dev boot and
exact protected recovery copy passed. TF1 did not mount in that inherited
state: detect/PF7/MSC1/clock were correct but CMD6 ended in response-header
mismatch and sector0 failed, including after a second v116 init. Static audit
then proved X-Boot clears PF7 immediately before factory entry.
`sd-factory-rockbox-v2` restores PF7 high with one atomic `PXDATS` write before
hashing; offline/RAM passed, but cold SD reproduced the same failure. Physical
TF1 removal/reinsert while v116 ran then yielded correct capacity, sector0 and
mount, proving that a real isolated card reset is required.
`sd-factory-rockbox-v3` is offline accepted for that exact one hypothesis:
bounded MSC1 clock stop, all-six-pin PD isolation, PF7-low hash interval and
PF7-high handoff to unchanged v116. Two independent cold boots then mounted
and exported TF1 through Files, with exact recovery hashes and normal stock
fallback between runs. See `SD_TEMP_BOOT.md`.

## Persistence policy

No NAND writes are needed for board discovery. Persistent installation is deferred
until all of the following exist:

1. A verified full NAND dump, including repeated IPL copies and SPL.
2. A tested USB recovery path and a restore procedure.
3. GPIO, clock, LCD, storage, PMU, and audio mappings captured from the live board.
4. A bootloader that can chain-load the original `sys.bin` as a fallback.
