# USB mode selector v145-power-presence — fail-closed AXP192 telemetry

Date: 2026-07-25

Status: **offline-verified, immutably package-gated and never launched**. No
hardware, TF1 or NAND operation was performed while creating this package.
Packaging does not authorize a RAM launch, factory bundle, cold boot or power
off test.

## Baseline and single change

v145 is incremental to the immutable offline-only v144 source. It does not
exercise or accept v144 Files exit; v142 remains the live Files baseline. v143
remains reserved and unbuilt for Dev top-level mkdir/upload.

v145 reuses the one serialized AXP192 register `0x00` read already made by
`power_input_status()` and retains its result in bounded ordinary Rockbox RAM.
It adds no PMIC transaction. Two argument-free Dev CDC commands only copy the
retained record:

- `pwrpresence`: counters, latest sample, current run and last completed ABSENT
  interval;
- `pwrsegments`: chronological fixed eight-segment ring.

The record is lost on reset/power-off. GET does not clear, arm, save or mutate
it.

## Frozen fail-closed classifier

1. Any nonzero I2C result: UNKNOWN.
2. Successful bit 7 (ACIN present) or bit 5 (VBUS present): PRESENT.
3. Successful exact raw `0x00` or `0x01`: ABSENT.
4. Every other successful raw value: UNKNOWN.

The exhaustive partition is 62 UNKNOWN, 2 ABSENT and 192 PRESENT values. Failed
reads publish invalid UNKNOWN and never reuse the previous successful raw byte.
The test-only inline helper permits only a successful ABSENT sample; it is not
linked or called by policy. v145 adds no classifier-driven or power-presence
shutdown policy; inherited generic Rockbox power-off machinery remains present
but still cannot use this diagnostic as authorization.

The retained record tracks success/error and class counts, latest result,
current segment, transitions, ring overwrites, raw AND/OR, and the last completed
ABSENT interval independently of ring wrap. Update/copy uses short IRQ-masked
sections only after I2C completes.

## Offline verification

Canonical origins:

- application: `build/usb-mode-selector-v145-power-presence/`;
- checked bootloader: `build/fiiox5-bootloader-v145-power-presence-b/`.

Passed:

- header-first compiled exhaustive classifier and record transition/error/wrap
  tests;
- static proof that one existing register read is reused and GET has no PMIC
  transaction;
- worst-case 303/386-byte replies under the 448-byte CDC bound;
- inherited v144 Files-exit and v142 recorder-ACK regressions;
- fresh full verifier (`PORT VERIFICATION PASSED`);
- relative to v144, exactly `power-fiio_x5.o` and `debug-fiio_x5.o` differ among
  615 application objects;
- 126/126 checked bootloader objects and both bootloader outputs are
  byte-identical to v144;
- ELF entry `0x80004000`, MIPS32/o32 soft-float, no undefined symbols and no
  NAND write/erase/program/flash symbol;
- ZIP embeds the exact standalone X5 image and passes archive integrity;
- normal and checked bootloader `make -q` clean;
- independent source and post-build packaging reviews.

The normal build has the same six inherited unused-helper warnings as v144; the
checked bootloader adds only inherited `wheel_sample`. No v145 warning exists.

## Hashes and sizes

```text
5821b06f0f605e7444a9c01af2f40eb895bac2f615cff36ebcf85ac436f83a2b  rockbox.elf     1,380,484 bytes
a7589f62d2b855d4f44027fa9420001ab4f88a982bba59d45a8ef410e078dc30  rockbox.x5      1,147,348 bytes
8ec9e3036a4ffcbeeeb3801c05d051dded34534b4fa3b7373e223324d97a42cf  rockbox.zip     3,062,392 bytes
54310eb8aa7c6349d5a8c6c8c2c63d81f94ea6ffe06938d317215f9076f1259d  bootloader.elf    160,668 bytes
cd74e4cc3c028527b2669d40ac539007c17fb117c6f3796b9f047909b0c360d0  bootloader.bin    130,120 bytes
```

`bootloader.bin` is an audited build dependency only. It is not a USB-ROM stage
and must never be written to NAND or launched as the v145 application.

## RAM-only live contract — not authorized by this package

A later explicit authorization must require a fresh physical-ROM RAM chain,
full parked-recovery precheck, complete v145 upload/readback, Dev `0525:a4aa`
only, no Files/DAC/playback/recording/card operation, and:

1. retain at least five seconds/eight successful PRESENT samples while the
   physical cable is connected;
2. physically unplug for at least ten seconds while the player remains on;
3. reconnect without reset, retrieve repeated non-clearing GET snapshots, and
   retain another five seconds/eight PRESENT samples;
4. require zero I2C errors and zero lost segments;
5. recover promptly and compare all 12,692 parked-stub bytes exactly.

Only an unplug interval made solely of successful `0x00`/`0x01` samples can
qualify physical/external absence. Any other raw value, UNKNOWN, I2C failure,
segment loss, reset, failed reenumeration or recovery mismatch is inconclusive.
Even a PASS does not authorize a 20-minute timer or power-off; those remain a
separate later candidate.

## Explicit exclusions

- no change to returned charger flags, `usb_detect()` or USB descriptors;
- no backlight/PWM, idle timer, shutdown eligibility or PMIC power-off call;
- no v143 filesystem fix and no live acceptance of inherited v144 Files exit;
- no storage mount/read/write, TF action, factory bundle or settings save;
- no NAND read/write/erase/program/flash, formatting, `sdprobe`, `fast-on`,
  192-kHz stream or DMAC experiment;
- no hardware/live working claim.
