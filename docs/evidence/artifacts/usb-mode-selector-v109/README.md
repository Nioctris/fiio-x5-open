# USB mode selector v109 — read-only headphone fingerprint logger

Date: 2026-07-19

Status: **live-validated as a negative read-only diagnostic**. All 300
samples across `PAIR_1`, `EMPTY`, and `PAIR_2` were identical and zero-valued.
v108 remains the accepted GPIO/Dev candidate; v109 does not support headphone
classification.

## Hypothesis and single feature

v109 adds a strictly observational AXP192 snapshot to determine whether the
stock-inherited PMIC state already exposes a useful electrical fingerprint for
headphone classification.

Each `hpfp` sample reads, without writing:

- `0x64..0x6b`: four 12-bit GPIO ADC result pairs;
- `0x82..0x84`: ADC enable 1, ADC enable 2, and ADC sample-rate control;
- `0x90..0x97`: GPIO control/state bytes.

The reply includes raw bytes, return codes, target tick, and decoded GPIO0-3
12-bit values. The JZ4760 I2C driver is non-reentrant, so v109 serializes all
AXP192 reads with a mutex; the three fingerprint blocks are read under one
lock.

No classifier, enrollment, profile, or volume behavior is implemented.

## Host commands

Single sample:

```bash
sudo python3 x5-research/x5-control.py hpfp
```

Fixed observational capture: 100 samples at 10 Hz, written to a new file only:

```bash
sudo python3 x5-research/x5-control.py hpfp-csv LABEL OUTPUT.csv
```

Captured labels are `EMPTY`, `PAIR_1`, and `PAIR_2`. Existing CSV files are
never overwritten.

## Safety contract

v109 must remain strictly read-only:

- no `i2c_write` or `i2c_writemem` in X5 power integration;
- no ADC enable/disable operation;
- no tone or playback stimulus;
- no volume or gain change;
- no GPIO pinmux/pull/output change;
- no analog power or mute switching;
- no NAND write, erase, program, format, or flash operation.

If `ADC_ENABLE2` shows the GPIO ADCs disabled or the result registers are
static/zero, v109 stops at that observation. Any temporary ADC activation must
be a separate candidate with save/readback/restore semantics.

Execution remains RAM-only at `0x80004000`, with recovery hwstub parked first
at `0x82000000`.

## Offline verification

- build: `build/usb-mode-selector-v109/`;
- normal FiiO X5 build completed;
- only the six known pre-existing warnings were emitted;
- no warning came from changed files;
- `PORT VERIFICATION PASSED`;
- verifier checks the three bounded address blocks, mutex serialization,
  bounded `hpfp` command, host CSV capture, and read-only AXP integration;
- ELF entry `0x80004000`;
- MIPS soft-float ABI;
- no undefined symbols;
- no NAND mutation symbols;
- embedded and standalone image hashes match.

## Hashes

```text
ea046d03a7cfbd9e32c9f5304bf2a74ea87a0a95557f7889bd5c28ac63fca0c3  rockbox.elf
49241515fb832207c2608ae37cff76aeaa6dd950d693fa044a3357677e24a568  rockbox.x5
349b2905e1f94251dfcf93b961042a7ad8d088f88f5bb2ecb5001c70dae874aa  rockbox.zip
```

See `SHA256SUMS` for every packaged file.

## Live test contract

1. Start from ROM or verified hwstub and run the normal RAM-only launch chain.
2. Confirm Dev `0525:a4aa` and TF1 mounted.
3. With no headphones connected, run one `hpfp` sample.
4. Inspect return codes and `enable=` before collecting a dataset.
5. If all three blocks read successfully and ADC values are meaningful,
   capture `EMPTY`, then request Pair 1 and Pair 2 in turn.
6. Do not insert/remove headphones during a 10-second capture.
7. Save CSV files under `x5-research/headphone-fingerprints/v109/`.
8. Request prompt hwstub recovery and confirm `fee1:dead`.

Go/no-go criterion: v109 proceeds to a dataset only if its inherited,
unmodified AXP192 state yields nontrivial and plausibly headphone-sensitive
values. Otherwise record the negative result and use a separately reviewed
candidate for temporary ADC activation.

## Live result

v109 launched RAM-only as Dev `0525:a4aa`; TF1 remained mounted. A verified
recovery hwstub was parked at `0x82000000` before the first launch.

Three 100-sample captures at 10 Hz were collected:

```text
PAIR_1  boot1: 100/100 rc=0/0/0 adc=0000000000000000
EMPTY   boot2: 100/100 rc=0/0/0 adc=0000000000000000
PAIR_2  boot2: 100/100 rc=0/0/0 adc=0000000000000000
```

All 300 samples also had the same configuration and decoded values:

```text
enable=cf80b2 control=07a0070700000000 g=0/0/0/0
```

The first capture was initially labeled `EMPTY`, but Pair 1 was physically
connected. The user corrected this immediately; the CSV filename and label
were corrected without changing telemetry. Exact dataset hashes and the
original mislabeled-file hash are recorded in
`x5-research/headphone-fingerprints/v109/README.md`.

Conclusion: the inherited PMIC state exposes no usable static headphone
fingerprint through `0x64..0x6b`. `EMPTY`, `PAIR_1`, and `PAIR_2` are not
separable, so the only safe classification remains `UNKNOWN`. A distinct v110
candidate is required for any temporary ADC activation experiment.

Prompt recovery after the final capture succeeded as hwstub `fee1:dead`. No
PMIC write, ADC activation, stimulus, volume/gain change, analog switching,
GPIO write, or NAND mutation occurred.
