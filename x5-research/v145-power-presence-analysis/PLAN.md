# v145 power-presence diagnostic plan

Date: 2026-07-25

## Purpose

Qualify a fail-closed physical external-power signal before any X5 idle-power
off policy is allowed to exist. v145 is diagnostic-only and read-only at the
PMIC.

It inherits the exact offline-only v144 Files input code, but a v145 result must
not accept or exercise Files. v142 remains the live Files baseline. v143 remains
reserved for Dev top-level create/upload.

## Single change

Reuse the one AXP192 register `0x00` read already made by
`power_input_status()` and retain its result in bounded ordinary Rockbox RAM.
Expose only two argument-free Dev CDC GET commands:

- `pwrpresence`: counters, latest sample, current run and the last completed
  ABSENT run;
- `pwrsegments`: the bounded chronological eight-segment ring.

No extra I2C transaction is allowed.

## Frozen classifier

1. Any I2C result other than zero: `UNKNOWN`.
2. Successful raw bit 7 (ACIN present) or bit 5 (VBUS present): `PRESENT`.
3. Successful exact raw `0x00` or `0x01`: `ABSENT`.
4. Every other successful value: `UNKNOWN`.

`PRESENT` and `UNKNOWN` both refuse any future shutdown. The inline
single-sample helper freezes that fail-closed rule for testing only; v145 does
not call it from USB, power management or shutdown policy.

## Retained record

- fixed magic/version and eight segments;
- total/success/error and per-class counts;
- latest tick/result/raw/class/input flags;
- current segment with raw AND/OR and sample count;
- last completed ABSENT interval retained independently of ring wrap;
- transition and overwritten-segment counters;
- failed reads publish invalid UNKNOWN and never reuse a previous raw byte;
- update/copy is protected only by a short IRQ-masked section after I2C has
  completed.

The record is RAM-only and is lost on reset or power-off. GET does not clear or
mutate it.

## Explicit exclusions

v145 does not change:

- `usb_detect()` or USB descriptors/classes;
- charger event behavior or the value returned by `power_input_status()`;
- backlight/PWM behavior;
- playback, recording, storage or Files lifecycle;
- settings, filesystem, TF cards or NAND;
- idle timers, shutdown eligibility or power-off calls.

## Offline gates

- exhaustive classifier result: 62 UNKNOWN, 2 ABSENT, 192 PRESENT;
- all read failures UNKNOWN and only the two successful ABSENT values satisfy
  the test-only single-sample helper;
- record transition/error/wrap tests and 448-byte reply bounds;
- focused v144 and v145 tests plus full verifier;
- normal ELF entry `0x80004000`, MIPS32/o32 soft-float, no undefined or NAND
  mutation symbols;
- exact ZIP embedded image;
- relative to v144, only `power-fiio_x5.o` and `debug-fiio_x5.o` may differ;
- all 126 checked bootloader objects must remain byte-identical to v144.

## Future live contract (not authorized here)

A separate authorization must require a fresh physical-ROM RAM-only launch,
parked/full-verified 12,692-byte recovery, complete v145 upload/readback, Dev
only, and no Files/DAC/playback/recording/storage action. Capture at least five
seconds connected, physically unplug for at least ten seconds, reconnect
without reset, retrieve the retained chronology, then recover and compare all
stub bytes.

Only an unplug interval made solely of successful `0x00`/`0x01` samples can
qualify ABSENT. Any other raw value, I2C error, lost segment, reset or failure to
reenumerate makes the run inconclusive. The 20-minute timer and actual shutdown
remain separate later candidates even after v145 succeeds.
