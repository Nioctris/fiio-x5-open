# USB mode selector v110 — temporary AXP192 GPIO-ADC probe

Date: 2026-07-19

Status: **live-rejected safely**. GPIO3 control `0x95` did not accept/confirm
ADC mode, so the transaction aborted before enabling `0x83`; exact restoration
and prompt recovery succeeded. v108 remains the accepted GPIO/Dev candidate,
v106 remains the Files baseline, and v109 remains the negative read-only
fingerprint result.

## Single hypothesis

v109 proved that the inherited PMIC state returns zero for GPIO0-3 ADC data.
The AXP192 datasheet identifies `0x83` bits 3..0 as GPIO0-3 ADC enables and
requires ADC pin modes in the corresponding GPIO control registers. v110 tests
whether a short, fully restored ADC-input window exposes a useful signal.

The only writable PMIC registers are:

- `0x83`: preserve all bits and temporarily set bits 3..0;
- `0x90`, `0x92`, `0x93`: preserve unrelated bits and temporarily select mode
  `100` (ADC input) for GPIO0-2;
- `0x95`: preserve GPIO4/unrelated bits and temporarily select mode `11` for
  GPIO3 ADC input.

`0x85` (GPIO ADC input range) is read and reported but never written. ADC
sample rate `0x84`, rails, IRQs, pull-downs, and all other PMIC registers are
untouched.

## Transaction and restoration contract

Each `hpfpa` request runs in the existing background Dev worker, not the USB
completion callback:

1. lock all AXP192 I2C access;
2. read/save `0x83`, `0x90`, `0x92`, `0x93`, and `0x95`; read `0x85`;
3. if any save read fails, perform no write;
4. select GPIO0-3 ADC pin modes one at a time, verifying every readback;
5. abort immediately on any mismatch;
6. enable only `0x83` bits 3..0 and verify readback;
7. settle 100 ms, then collect eight 12-bit samples at 50 ms spacing;
8. restore `0x83` first, then pin modes in reverse order;
9. retry each exact restore/write/readback up to three times;
10. reply only after final restoration status is known.

If restoration is not exact, the probe remains marked active, all hwstub
recovery paths are deferred, and a subsequent `hpfpa` performs restoration
only. The host performs a read-only `hpfp` preflight and rejects any cycle
whose original or final values differ from that baseline.

Software cannot restore across abrupt physical power loss. Therefore the
active window is under 0.5 seconds and a recovery hwstub must be parked before
launch.

## Host commands

One eight-sample transaction:

```bash
sudo python3 x5-research/x5-control.py hpfpa
```

Thirteen restored transactions, 104 expanded CSV rows:

```bash
sudo python3 x5-research/x5-control.py hpfpa-csv LABEL OUTPUT.csv
```

The host stops on any read/write/readback error, active-value mismatch,
original/final mismatch, range change, or pending restoration.

## Safety exclusions

v110 adds no:

- tone, playback, DAC, codec, volume, gain, mute, or analog-rail change;
- ADC rate or input-range change;
- SoC GPIO/pinmux/pull/output change;
- filesystem/storage write;
- NAND write, erase, program, format, or flash operation;
- classifier, enrollment, or profile application.

Any ambiguous measurement remains `UNKNOWN`.

## Offline verification

- build: `build/usb-mode-selector-v110/`;
- normal build completed with only six known pre-existing warnings;
- no warning came from changed files;
- `PORT VERIFICATION PASSED`;
- ELF entry `0x80004000`;
- MIPS soft-float ABI;
- no undefined symbols;
- no NAND mutation symbols;
- static verifier confines the one `i2c_write()` call to a two-byte
  `{register,value}` helper and checks the bounded register set, ordering,
  delays, restoration, recovery guard, worker routing, and host baseline;
- object disassembly confirms the target helper calls only `i2c_write` and
  `i2c_readmem` for write verification.

An independent oracle review found the design acceptable after adding the
recovery deferral and strict host baseline checks. A general reviewer timed
out without producing findings; this residual review limitation is recorded.

## Hashes

```text
547d28fdc64a3dd26768773bafc7e97f35649e9920738e66d7faf15dc36adab5  rockbox.elf
d088dd72c05a0ab97447f845a85f65ced47b3d6ac8c90e7937420d7fefa11986  rockbox.x5
f8ffa6c17be5d72f2a51749d596ffd6773a8ad0dab5cd42ee46fa5f4b3542ab2  rockbox.zip
```

## First live test contract

1. Physically remove all headphones before launch.
2. Start from verified hwstub, park recovery at `0x82000000`, and launch v110
   RAM-only at `0x80004000`.
3. Confirm Dev `0525:a4aa`, TF1 mounted, and read-only `hpfp` baseline
   `80/07/07/07/00` for enable/GPIO0-3 controls.
4. Run exactly one `hpfpa` transaction with the jack empty.
5. Require `rc=0/0/0`, `held=0`, `orig=final=80/07/07/07/00`, and
   `active=8f/04/04/04/03` before any dataset.
6. Immediately run read-only `hpfp` again and confirm the exact baseline.
7. If and only if all checks pass and values are nontrivial, collect the
   104-sample EMPTY dataset, then request Pair 1 and Pair 2 separately.
8. Stop immediately on any restoration mismatch or unstable PMIC state.
9. Return promptly to hwstub and confirm `fee1:dead`.

## Live result

With the headphone jack physically empty, v110 launched RAM-only as Dev
`0525:a4aa`; TF1 was mounted. The read-only preflight was the expected baseline:

```text
HPFP rc=0/0/0 adc=0000000000000000 enable=cf80b2
     control=07a0070700000000 g=0/0/0/0
```

Exactly one active transaction was attempted:

```text
HPFPA rc=00000000/00000010/00000000 held=0
      orig=80/07/07/07/00 range=00
      active=00/04/04/04/00 final=80/07/07/07/00
```

Active error bit `0x10` identifies GPIO3 control register `0x95`. The firmware
aborted immediately after its write/readback mismatch. It did not write the
ADC-enable value, did not collect a dataset, and restored GPIO0-2 exactly. An
immediate read-only `hpfp` confirmed the complete original baseline.

TF1 remained mounted. Prompt recovery succeeded to `fee1:dead`. No ADC sample
window, audio change, SoC GPIO change, storage write, or NAND mutation
occurred.

Status: rejected as a four-channel activation candidate. The next
single-change candidate may exclude unsupported GPIO3, write only `0x83`
bits 3..1 plus GPIO0-2 ADC modes, and continue to report `0x95` read-only.
Classification remains `UNKNOWN`.
