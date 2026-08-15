# usb-mode-selector-v98

RAM-only FiiO X5 candidate built on 2026-07-19. Never write this payload to
NAND. Launch only through USB ROM and a recovery hwstub parked at `0x82000000`.

## Evidence from v97

v97 fixed cold SD initialization: PF7 reached the stock-observed high state,
TF1 initialized and mounted, sector zero read correctly, and DAC recording to
SD succeeded.

A cold boot with TF1 present and DAC saved produced subjective high-frequency
hiss. A cold v95 boot was clean. The important discriminator was then observed
with the unchanged v97 image:

1. cold boot v97 with no cards, PF7 still high, then switch manually to DAC;
2. audio was clean;
3. hot-insert TF1 while DAC remained active;
4. SD initialized/mounted, recording completed and saved successfully;
5. audio remained clean.

This excludes permanent PF7-high, card load, full pinmux, PIO, mounting, and
recording as sufficient causes. The remaining material difference is startup
ordering: with storage available, `settings_apply()` applied the saved DAC
profile while application initialization, boot-health/playername writes, tree,
and UI setup were still in progress. The clean path switched to DAC only after
startup had settled.

## Single v98 change

- On FiiO X5, `settings_apply()` loads but does not immediately apply the saved
  USB mode.
- The application keeps the known-good compile-time Dev profile throughout
  initialization.
- After `init()`, list/tree setup, boot-health, playername and final startup
  work, `main()` applies the saved mode immediately before the DAC dashboard or
  root menu.
- Interactive mode changes remain unchanged.

The exact v97-to-v98 source delta is `source-v98.patch`. SD power, full pinmux,
PIO, filesystem, recorder, analog power, clocks, USB teardown and recovery are
unchanged from v97.

## Offline acceptance

- GCC 9.5.0 / binutils 2.38 Rockbox toolchain;
- ELF entry `0x80004000`, ELF32 MIPS little-endian, GNU soft-float ABI;
- no undefined symbols;
- no linked NAND write/erase/program/flash entry point;
- selector ZIP embeds the exact standalone image;
- `git diff --check` passed;
- `x5-research/verify-port.py` reported `PORT VERIFICATION PASSED`, including
  the new deferred saved-mode invariant.

Compiler warnings are the pre-existing unused PLL/LCD diagnostic helpers.
Exact output is in `build.log` and `verify-port.log`.

## Live test contract

1. Launch v98 RAM-only with recovery hwstub parked.
2. With saved Dev mode, confirm SD remains mounted and manually switch to DAC;
   audio should remain clean (smoke test).
3. Save DAC as the selected mode, return to hwstub or cold ROM, and relaunch
   v98 with TF1 present.
4. Confirm the device eventually enumerates as DAC `0525:a4a9`, SD remains
   usable for recording, and listen specifically for the former hiss.
5. Return to hwstub after telemetry/testing.

The decisive acceptance condition is a clean cold/card-present boot into the
saved DAC profile. Subjective audio confirmation requires the user.

## Live result

Warm smoke test passed on 2026-07-19. v98 was uploaded and verified at
`0x80004000` from the parked hwstub, loaded the saved DAC setting only after
full application startup, and enumerated as `0525:a4a9`. The user reported
that audio sounded clean with TF1 present. This supports the deferred-mode
hypothesis. A cold/card-present boot into saved DAC remains the decisive final
confirmation.

## Hashes

```text
a387a1ef3f252b5444b72977b12bbd711bb97107faedc6e6f319dfdf6ff5ea67  rockbox.elf
a6d8751fd63a4a2bd01ef1fd74cb0aff44fa030a4b9b2c8d3fedda825e6a80bc  rockbox.x5
e8981aca0fb447a1d3eff088d83e51613f3a801cba709adca11d2ff505dd1884  rockbox.zip
```
