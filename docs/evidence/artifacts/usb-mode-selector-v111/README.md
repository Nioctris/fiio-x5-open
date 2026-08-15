# USB mode selector v111 — temporary AXP192 GPIO0-2 ADC probe

Date: 2026-07-19

Status: **live-accepted as a restored GPIO0-2 measurement diagnostic**.
Headphone presence separated cleanly, but Pair 1 and Pair 2 overlapped on every
channel; pair classification remains `UNKNOWN`.

## Exact single change from v110

v110 aborted safely because GPIO3 control `0x95` did not confirm ADC mode.
v111 excludes GPIO3 from all writes:

- temporary ADC enable is `0x83 | 0x0e` (GPIO0-2 only);
- temporary ADC modes are written only to `0x90`, `0x92`, and `0x93`;
- `0x95` remains saved, reported, final-compared, and strictly read-only.

The v110 worker-thread execution, save-before-write behavior, per-write
readback, abort-on-mismatch, 100 ms settling, eight samples, restore order,
three restore retries, recovery deferral, and host baseline enforcement are
otherwise unchanged.

No ADC rate/range, GPIO3, rail, audio, volume/gain, SoC GPIO, storage, or NAND
mutation is permitted. Classification remains `UNKNOWN`.

## Offline result

- build: `build/usb-mode-selector-v111/`;
- six known pre-existing warnings only;
- `PORT VERIFICATION PASSED`;
- ELF entry `0x80004000`, MIPS soft-float;
- zero undefined symbols;
- zero NAND mutation symbols;
- embedded/standalone image match.

## Hashes

```text
2908eaff4497def585866c25763735f572b547557901863eff997931a0b9194e  rockbox.elf
571c8539bd79e1f14023734475ca42fd002f64388bdac5c9f13e3057203b33eb  rockbox.x5
9dce5dc1798bfd6bd8cc7307d0b67026c44c96422ea38f387e658c122abaa589  rockbox.zip
```

## First live contract

1. Confirm empty headphone jack.
2. Launch RAM-only from verified hwstub.
3. Require read-only baseline `80/07/07/07/00`.
4. Run exactly one `hpfpa` transaction.
5. Require `rc=0/0/0`, `held=0`, `orig=final=80/07/07/07/00`, and
   `active=8e/04/04/04/00`.
6. Confirm baseline again with read-only `hpfp`.
7. Only if values are nonzero and restoration exact, collect EMPTY CSV.
8. Stop on any mismatch and recover promptly to `fee1:dead`.

## Live result

v111 launched twice RAM-only as Dev `0525:a4aa`. TF1 remained mounted.
All 78 temporary transactions (one initial check plus 13 cycles for each of six
physical-state captures) reported:

```text
rc=00000000/00000000/00000000 held=0
orig=80/07/07/07/00 active=8e/04/04/04/00
final=80/07/07/07/00 range=00
```

Read-only `hpfp` checks after the active windows confirmed the exact inherited
baseline. Six datasets contain 624 total samples across two boots:

```text
EMPTY  GPIO2 = 3591..3598
PAIR_1 GPIO2 = 1798..1804
PAIR_2 GPIO2 = 1798..1804
```

GPIO0 and GPIO1 also overlap for all states. GPIO2 separates empty versus
connected by 1787 counts, but Pair 1 and Pair 2 have identical ranges on all
three active channels. Exact statistics and hashes are in
`x5-research/headphone-fingerprints/v111/README.md`.

Conclusion: v111 validates a reversible headphone-presence measurement, not
pair identity. False positives are unacceptable, so pair classification stays
`UNKNOWN` and no per-pair volume profile is permitted.

Prompt recovery succeeded to `fee1:dead` after both boots. GPIO3 remained
read-only; no audio, volume/gain, SoC GPIO, storage-write, or NAND mutation
occurred.
