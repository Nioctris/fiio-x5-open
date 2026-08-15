# USB mode selector v112 — low-level 37 Hz stimulus probe

Date: 2026-07-19

Status: **live-rejected**. Repeated square-wave starts/stops produced audible
crackling rather than a clean pulse, and recovery left the DAC driving a
persistent buzz until physical reboot. Do not relaunch v112.

## Exact single change from v111

v111 exhausted static GPIO0-2 measurements: headphone presence separated, but
Pair 1 and Pair 2 overlapped. v112 adds a separate `hpfpt` command that starts
a fixed Rockbox mixer beep immediately before the unchanged reversible ADC
transaction:

- frequency: 37 Hz square wave;
- duration: 700 ms;
- digital amplitude: 64/32767 (approximately -54 dBFS);
- eight ADC samples use v111's 100 ms settle and 50 ms spacing;
- the beep channel is explicitly stopped immediately after the restored ADC
  transaction;
- the command refuses to run if `audio_status()` reports playback active.

The command runs in the existing background worker. It does not change global
volume, DAC attenuation, gain, sample-rate clocks, mute, analog rails, or audio
settings. The v111 AXP192 save/readback/restore and recovery-deferral contract
is unchanged; GPIO3 remains read-only.

The low-level pulse may be faintly audible as a short bass tick. It is not a
product behavior and must never be used automatically.

## Host commands

Single tone transaction:

```bash
sudo python3 x5-research/x5-control.py hpfpt
```

104 samples:

```bash
sudo python3 x5-research/x5-control.py hpfpt-csv LABEL OUTPUT.csv
```

## Offline verification

- build: `build/usb-mode-selector-v112/`;
- only six known pre-existing warnings;
- `PORT VERIFICATION PASSED`;
- fixed `beep_play(37, 700, 64)` precedes ADC capture;
- fixed `beep_play(0, 0, 0)` follows capture;
- active playback is rejected;
- no volume/frequency-setting call in the stimulus function;
- entry `0x80004000`, MIPS soft-float;
- no undefined or NAND mutation symbols.

## Hashes

```text
6724fd0ea376b398d528407fccce4fd95442dd5f9cb953abaa38791a9c1509b5  rockbox.elf
a6141c3a4e09e5983053c9c040cc4b97d53c74fec71666079f801b256a13a10b  rockbox.x5
6a72a194b36c6d7a29bb38cc004121cb056fcc1e709e1bffca097bd50e5c67ce  rockbox.zip
```

## First live contract

1. Pair 1 may remain connected, but do not wear the headphones.
2. Launch RAM-only from verified hwstub.
3. Confirm baseline `80/07/07/07/00` and TF1 mounted.
4. Run exactly one `hpfpt`; expect at most a faint 700 ms bass tick.
5. Require zero error masks, `held=0`, exact AXP restore, and stopped beep.
6. Confirm read-only baseline immediately afterward.
7. Compare only this one sample block against v111 Pair 1 static values before
   deciding whether a dataset is informative.
8. Stop on audio-busy, USB error, restoration mismatch, unexpected loudness,
   or any unstable state; return promptly to `fee1:dead`.

No classifier or profile is implemented. Ambiguous results remain `UNKNOWN`.

## Live result

v112 launched RAM-only as Dev `0525:a4aa` with Pair 1 connected and not worn.
One pulse and a subsequent 13-cycle/104-sample capture completed with exact
AXP restoration. The user reported audible crackling ('pureci'), not a clean
37 Hz pulse. After returning to hwstub, the output continued buzzing because
recovery stopped Rockbox without explicitly quiescing PCM/I2S/DAC. A physical
reboot returned the player to ROM `601a:4760` and stopped the buzz.

The partial dataset is rejected. GPIO2 ranged `1798..3598`, showing that the
repeated audio starts also disturbed the presence signal. It must not be used
for classification.

Root cause: `beep_play()` is a square-wave source and every host cycle starts
and stops it; additionally `fiiox5_return_to_hwstub()` did not call
`mixer_reset()`/`audiohw_close()`. Next candidate v113 is restricted to
quiescing audio before every hwstub jump and must be tested without any tone.
No further stimulus is allowed until that recovery fix is live-validated.
