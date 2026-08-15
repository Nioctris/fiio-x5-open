# USB mode selector v107 — read-only GPIO monitor

Date: 2026-07-19

Status: **live-tested, functionally successful, but superseded by v108**.
v107 proved the GPIO dashboard; a one-character detail-view overlap prevented
acceptance as the polished candidate.

## Purpose and single change

v107 keeps the validated v106 selector, SD, Files, DAC, Dev, and recovery
behavior unchanged. Its only runtime feature change is the FiiO X5 debug GPIO
screen:

- menu path: `System` -> `Debug` -> `View I/O ports`;
- live overview of all 166 bonded JZ4760B GPIO pins, ports A through F;
- 16 pins per page, arranged as two columns of eight for the X5's 400x360
  display and its actual 10x20 system font;
- per-pin live level, GPIO/IRQ/ALT mode, and internal pull state;
- detail view with output latch, IRQ mask/pending bits, and raw port registers.

No AXP192 GPIO/ADC access is included in v107. This candidate answers only the
JZ4760B dashboard request and does not start headphone fingerprinting.

## Display semantics

Overview columns are `PIN`, `L`, `MODE`, and `PULL`:

- `L`: live `PXPIN` level, `0` or `1`;
- `IN` / `OUT`: GPIO direction;
- `ALT0`..`ALT3`: peripheral function decoded from `PXTRG:PXSEL`;
- `IRQ+` / `IRQ-`: rising/falling-edge interrupt;
- `IRQ-H` / `IRQ-L`: high/low-level interrupt;
- `UP` / `DN`: the pin's fixed pull-up/pull-down is enabled;
- `--`: that fixed pull resistor is disabled by `PXPE`.

The JZ4760B does not encode pull direction in `PXPE`; each pin's direction is
fixed in silicon. v107 uses the JZ4760/JZ4760B masks from Linux
`drivers/pinctrl/pinctrl-ingenic.c` and separate package masks so unbonded pin
numbers are never presented as physical GPIOs.

## Controls

Overview:

- wheel or Previous/Next: previous/next 16-pin page;
- Option: next port;
- Select: detail view, starting at the first pin on the current page;
- Back: exit.

Detail:

- wheel or Previous/Next: previous/next bonded pin;
- Option: next port;
- Select: return to overview;
- Back: exit.

## Read-only safety contract

The monitor reads only `PXPIN`, `PXDAT`, `PXIM`, `PXPE`, `PXFUN`, `PXSEL`,
`PXDIR`, `PXTRG`, and `PXFLG`. It never writes GPIO configuration, pull,
interrupt-clear, NAND, or flash registers.

Normal screen drawing still drives the LCD interface, as every on-device UI
must. Consequently the Port C/LCD data-latch snapshot can reflect the previous
LCD transfer and is not an electrically non-perturbing observation of that
bus. The monitor does not alter pinmux or analog/audio state.

All execution remains RAM-only. Never program, erase, format, or flash NAND.
Park the verified recovery hwstub at `0x82000000` before launching the image at
`0x80004000`.

## Offline verification

Clean build directory:

- `build/usb-mode-selector-v107/`

Packaged files:

- `rockbox.elf`
- `rockbox.x5`
- `rockbox.zip`
- `build.log`
- `verify-port.log`
- `source-v107.patch`
- `SHA256SUMS`

Results:

- clean normal FiiO X5 build completed;
- no warning originated in the changed GPIO monitor or verifier;
- six known pre-existing unused-function warnings remain in JZ4760/LCD code;
- `verify-port.py`: `PORT VERIFICATION PASSED`;
- verifier confirms all physical-pin masks and read-only GPIO access;
- ELF entry: `0x80004000`;
- MIPS ABI: soft-float;
- undefined symbols: none;
- NAND write/erase/program symbols: none;
- ZIP contains 212 entries and the expected codec set;
- embedded `rockbox.x5` matches the standalone image.

A cross-target compile also compiled `debug-jz4760.c` for xDuoo X3 using the
preserved legacy screen. That current-tree test later failed at final link on
an unrelated pre-existing `sd_enable_4bit_gpio` symbol.

## Hashes

```text
b5457dba24b36f8b8d3d6d5244eb6573a248fa56b1be80fcce53b3a924b8d429  rockbox.elf
eced1d9c03209dc001ed62372cb2d71aa5b423a0d835dec37c3d8f0c5ed84dcd  rockbox.x5
80effc975cbb9e7093c774141038c211f0d9387d66567bf41a70b73f0963a6a1  rockbox.zip
```

Use `SHA256SUMS` for every packaged file.

## Live result

v107 was launched RAM-only on 2026-07-19 after the exact-address self-test and
with recovery hwstub parked/verified at `0x82000000`. It first restored saved
Charging-only `0525:a4ae`; after the user selected Dev it enumerated as
`0525:a4aa` and attached to WSL.

Initial exact read-only output:

```text
PONG tick=45383
SDPOWER pb_pin=bcd0e3fc pf_pin=00000ff7 pf_dat=000002a1 pf_fun=00000000 pf_sel=00000000 pf_dir=000002a1 pf_pe=00000ff1
SDSTATE d=0 msc=1 det=1 init=1 init_rc=0 cmd=18 cmd_rc=0 blocks=122191872 stat=00000500 ireg=00000020 cmdat=00000409 clkrt=0 arg=00021225 msccdr=80000017 pd_fun=17f03000 pd_sel=00001000 pd_dir=00000000 lpm=00000001 pre=00000940/00002004 post=00002000 resp=1000000900 parse=0 r1=00000120 bb=0/0 c55=000000000000 c41=000000000000 ocr=00000000 res=1200/0009/0900
STORAGE d0=1 d1=0 root=/<microSD0>/ mounted=<microSD0>(v0,d0,p0)
SECTOR0 rc=0 sig=55aa bps=512 spc=64 reserved=34 fats=2 fat16=0 fat32=14913 p0=00:0:0 p1=00:0:0 p2=00:0:0 p3=00:0:0
SYNC version=1 mounted=1 root=/ max=134217728 window=512
```

Live framebuffer validation proved:

- Port A pages 1/2 were legible;
- Port F showed exactly 12 pins;
- Port B page 2 omitted PB18/PB19 and displayed IRQ/pull states correctly;
- detail navigation and Back worked;
- capture files are under `x5-research/v107-gpio-live/`.

Failure: detail strings overlapped in the longest case, rendering
`Pull-up enablLATCH`. v108 changes only this spacing.

Post-UI output remained healthy:

```text
PONG tick=65676
SDPOWER pb_pin=bcd0e3fc pf_pin=00000ff7 pf_dat=000002a1 pf_fun=00000000 pf_sel=00000000 pf_dir=000002a1 pf_pe=00000ff1
STORAGE d0=1 d1=0 root=/<microSD0>/ mounted=<microSD0>(v0,d0,p0)
```

Both the CDC `hwstub` command and the EP0 vendor recovery request failed to
leave Dev after this extended session. The user restored ROM `601a:4760`
physically. The most likely cause is overwrite of the parked RAM stub, but
that was not directly measured. NAND remained untouched.

## Live test contract (executed)

1. Confirm USB identity with `usbipd list` and `lsusb`.
2. Run the validated ROM -> DDR -> hwstub preparation chain.
3. Park and verify recovery hwstub at `0x82000000`.
4. Upload and verify `rockbox.x5` at `0x80004000`; then jump from RAM.
5. Confirm expected Dev identity `0525:a4aa`.
6. Navigate to `System` -> `Debug` -> `View I/O ports`.
7. Check both pages of ports A-E and the single page of port F.
8. Enter detail view and verify wheel, Option, Select, and Back behavior.
9. Capture framebuffer screenshots through the existing bounded Dev monitor.
10. Return to the parked hwstub with the Dev `hwstub` command.

The functional dashboard checks passed, but the text overlap and failed
extended-session recovery rejected v107 as the final candidate. It is retained
as immutable evidence and superseded by v108 for UI spacing.
