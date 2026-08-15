# USB mode selector v113 — audio-quiesced hwstub recovery

Date: 2026-07-19

Status: **live-accepted**. No-tone Dev-to-hwstub recovery was silent with
Pair 1 connected; the persistent-DAC-output defect is fixed.

## Single feature

v112 exposed a recovery defect: jumping into the parked hwstub could leave the
PCM1792/I2S path driving its last sample indefinitely. v113 is based on the
accepted v111 diagnostic and adds this sequence after validating the parked
stub and after any PMIC probe restoration:

```text
mixer_reset()
audiohw_close()
disable_irq()
LCD recovery screen
jump 0x82000000
```

`mixer_reset()` stops PCM DMA and every mixer channel. `audiohw_close()` runs
the X5 target's existing mute/power-down sequence while IRQ and I2C services
are still available: digital mute, line/headphone mute, headphone power off,
I2S/AIC/PLL stop, and analog-power restore.

The rejected v112 `hpfpt`/`beep_play` stimulus is completely absent from the
firmware and host tool. v113 generates no tone.

## Offline verification

- build: `build/usb-mode-selector-v113/`;
- six known pre-existing warnings only;
- `PORT VERIFICATION PASSED`;
- verifier requires probe-active guard before audio shutdown, then
  `mixer_reset()`, `audiohw_close()`, `disable_irq()`, and jump in order;
- verifier rejects any v112 stimulus command or beep in the probe worker;
- entry `0x80004000`, MIPS soft-float;
- no undefined or NAND mutation symbols.

## Hashes

```text
b8a6338f1c00df438ec238e9a99923f66d98bb5ae303224e51aaa1e6b56cbfe0  rockbox.elf
31409c26e81fe7a4cb0b75140aa14e6fa03c8cf5568f72c55a5f8ece39e87966  rockbox.x5
0ae276e93c6ff96f3b2cd875e4f8d5db6d893fa24da653520c9f12e65138fb84  rockbox.zip
```

## Live test contract

1. Start from ROM `601a:4760`, run the validated prepare chain, and park hwstub
   at `0x82000000`.
2. Launch v113 RAM-only as Dev `0525:a4aa` with Pair 1 connected but not worn.
3. Confirm TF1 mounted and PMIC baseline; do not run `hpfpa` or any audio.
4. Request `hwstub` immediately.
5. Require `fee1:dead` and confirm subjectively that no buzz, click train, or
   sustained output remains.
6. Query hwstub 4.3.
7. Only after this no-tone recovery passes may a separate v114 clean-sine
   candidate be designed.

NAND remains untouched. Classification remains `UNKNOWN`.

## Live result

Starting from ROM `601a:4760`, the complete prepare/self-test chain passed,
recovery hwstub was parked at `0x82000000`, and v113 launched RAM-only as Dev
`0525:a4aa`. TF1 mounted and the PMIC baseline was unchanged. No ADC-active or
audio command was run.

The `hwstub` command executed the new audio-quiesce sequence and enumerated
`fee1:dead`. With Pair 1 still connected, the user confirmed complete silence:
no persistent buzz or click train. Status: accepted recovery fix and required
baseline for any later clean-sine experiment.
