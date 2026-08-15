# USB mode selector v108 — GPIO detail spacing fix

Date: 2026-07-19

Status: **live-validated and accepted for the GPIO dashboard**. v108 is the
current GPIO/Dev candidate; v106 remains the dedicated Files baseline.

## Exact single change

v108 is byte-for-byte source-equivalent to the live-tested v107 GPIO monitor
except for one detail-view layout correction:

- remove the colon after `BIAS`;
- move the `LATCH/IRQ` field from x=200 to x=240;
- shorten it to `LATCH n IRQ m/p`.

This leaves a 10-pixel gap after the longest 10x20 pull label and keeps the
right-hand field within the 400-pixel framebuffer. No GPIO decoding, register
access, navigation, USB, SD, audio, PMIC, or recovery behavior changed.

## v107 evidence motivating v108

v107 launched RAM-only and enumerated as Dev `0525:a4aa`. Live framebuffer
captures proved:

- the overview is legible at 400x360;
- ports A-F and 16-pin pagination work;
- Port F shows exactly 12 bonded pins;
- package holes such as PB18/PB19 are omitted;
- GPIO, ALT, IRQ and pull states render correctly;
- detail navigation and Back work;
- TF1 remained initialized and mounted.

The only GPIO-UI failure was a one-character overlap between the longest
`BIAS` label and `LATCH`. v108 changes only that spacing.

v107 also failed to return through the parked `0x82000000` hwstub after the
extended UI/capture session: both CDC and EP0 recovery requests left Dev
running. Physical USB boot mode restored the ROM path. This recovery issue is
recorded separately and is not changed or claimed fixed by v108.

## Safety

The monitor remains read-only for JZ4760B GPIO configuration. It reads only
`PXPIN`, `PXDAT`, `PXIM`, `PXPE`, `PXFUN`, `PXSEL`, `PXDIR`, `PXTRG`, and
`PXFLG`. It performs no PMIC ADC activation, audio stimulus, volume change,
analog switching, NAND write, erase, program, or flash operation.

Execution is RAM-only at `0x80004000`. Park recovery hwstub at `0x82000000`
before launch, but treat extended-session recovery as unproven because of the
v107 result. Never mutate NAND.

## Offline verification

- build: `build/usb-mode-selector-v108/`;
- clean compile completed with only the six known pre-existing warnings;
- no warning came from the changed monitor;
- `PORT VERIFICATION PASSED`;
- entry `0x80004000`;
- MIPS soft-float ABI;
- no undefined symbols;
- no NAND mutation symbols;
- embedded and standalone `rockbox.x5` match.

## Live validation

v108 was launched RAM-only on 2026-07-19 through the full validated chain:
ROM `601a:4760`, DDR init, exact-address self-test, recovery hwstub parked and
verified at `0x82000000`, image uploaded and verified at `0x80004000`.

Observed Dev identity: `0525:a4aa`.

The dashboard was opened through `System -> Debug -> View I/O ports` and two
detail captures were checked:

- `x5-research/v108-gpio-live/01-pa00-detail.png`: disabled-bias case;
- `x5-research/v108-gpio-live/02-pb16-pulldown-detail.png`: longest
  `Pull-down enabled` case.

Both show a visible gap before `LATCH`, no overlap, and no right-edge clipping.
The second capture's bounded raw RGB565 digest was
`2e62a8f6e28004b683dbf4c26b306d3c36f100c15894a7e285c02dd7705c41bc`.

Exact post-UI Dev output:

```text
PONG tick=10055
STORAGE d0=1 d1=0 root=/<microSD0>/ mounted=<microSD0>(v0,d0,p0)
SDPOWER pb_pin=bcd0e3fc pf_pin=00000ff7 pf_dat=000002a1 pf_fun=00000000 pf_sel=00000000 pf_dir=000002a1 pf_pe=00000ff1
hwstub jump requested
```

Recovery was requested promptly. The device re-enumerated as `fee1:dead`, was
attached to WSL, and reported:

```text
hwstub protocol: 4.3.0
target: JZ4760(B)
JZ chip: 4760 revision=B
layout: code=0xf4000000+0x3250 stack=0xf4003250+0x300 buffer=0xf4003550+0xab0
```

Acceptance result: the spacing fix works, TF1 remained initialized/mounted,
and prompt RAM recovery succeeded. NAND remained untouched.

## Hashes

```text
d0248c56abe51eadd9d1282534d9970ed30f1bfa779dcf4f686f70aa0a56d3eb  rockbox.elf
9f2cda38ae37d973e5f4e457c684ffc9cda6b1cc2a9155d951f9ad3f92b5d60e  rockbox.x5
659040f2698c44a361c61c4750152848a1910937013a5e63ada1ea6e44f858b9  rockbox.zip
```

See `SHA256SUMS` for every packaged file.

## Live test contract

1. Confirm ROM `601a:4760`.
2. Run the validated self-test and prepare chain.
3. Park verified hwstub at `0x82000000`.
4. Upload/verify v108 at `0x80004000` and jump from RAM.
5. Select Dev and confirm `0525:a4aa`.
6. Open `System -> Debug -> View I/O ports`.
7. Enter any pin detail view and capture the `BIAS`/`LATCH` row.
8. Accept the layout only if there is visible space and no clipping.
9. Confirm TF1 remains mounted.
10. Request hwstub recovery promptly and record whether `fee1:dead` appears.

This contract passed for the targeted layout change. Extended-session recovery
is still not proven because v107 failed recovery after a much longer capture
session; v108 proved only the prompt recovery path.
