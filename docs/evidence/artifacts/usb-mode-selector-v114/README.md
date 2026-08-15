# USB mode selector v114 — single clean 37 Hz sine probe

Date: 2026-07-19

Status: **bounded Pair 1/Pair 2 live diagnostic completed; no classifier**.

## Single feature

v114 retains accepted v113 silent recovery and adds one command, `hpfps`:

- generate a PCM sine using `fp_sincos`, not Rockbox's square-wave beep;
- 37 Hz, 800 ms, digital amplitude 512/32767 (~-36 dBFS);
- linear 100 ms fade-in and 100 ms fade-out;
- one contiguous stereo buffer and exactly one mixer start/stop;
- run the unchanged v111 restored eight-sample ADC transaction during the
  full-amplitude portion;
- reject if normal playback is active;
- defer every recovery path for the complete sine plus PMIC transaction;
- retain v113 `mixer_reset()` and `audiohw_close()` before hwstub jump.

No CSV/repeated-tone command exists. No global volume, DAC attenuation, gain,
sample-rate clock, mute, analog rail, GPIO3, ADC range/rate, storage, or NAND
setting is changed.

## Offline verification

- build: `build/usb-mode-selector-v114/`;
- six known pre-existing warnings only;
- `PORT VERIFICATION PASSED`;
- verifier checks fixed frequency/duration/amplitude, both fade ramps,
  single-shot mixer path, playback rejection, PMIC restore, full-window
  recovery guard, and absence of v112 square-wave calls;
- entry `0x80004000`, MIPS soft-float;
- zero undefined and NAND mutation symbols.

## Hashes

```text
369625b985dd29066a5c91b7b4099c02bfb077266779e19730cec11f1f3826cc  rockbox.elf
6ab5195bdbbc9b6f9dad9df702baa1ee032cf2a98c728fe88615d5341a22424f  rockbox.x5
f8fb4984cbe65a5788ff44893a1f4141624238a1e2f4e37ac7c49683066d8358  rockbox.zip
```

## First live contract

1. Pair 1 connected, headphones not worn.
2. Launch RAM-only from currently verified parked hwstub.
3. Confirm Dev baseline and TF1 mount.
4. Run exactly one `hpfps`; no repetition.
5. User confirms a single clean low bass tone with smooth edges, not crackle.
6. Require zero PMIC errors, `held=0`, exact restore, and post-tone baseline.
7. Immediately use v113 audio-quiesced recovery and require silent
   `fee1:dead` afterward.
8. Only if sound, ADC, restore, and recovery all pass may Pair 2 receive one
   comparison pulse in a later launch.

Classification remains `UNKNOWN`.

## Pair 1 live result

v114 launched RAM-only from verified hwstub as Dev `0525:a4aa`; TF1 mounted.
Exactly one `hpfps` was issued. The transaction returned `rc=0/0/0`, `held=0`,
active `8e/04/04/04/00`, and exact final `80/07/07/07/00`. Post-tone inherited
baseline was also exact. Observed ranges were GPIO0 `0xafa..0xb22`, GPIO1
`0xaf5..0xb1f`, GPIO2 `0x6ea..0x704`.

The central low-frequency tone was constant. The user reported mild, brief
low-frequency roughness at onset and cutoff, but no severe crackle. Recovery
returned `fee1:dead` and there was no persistent output report. Therefore the
single-shot path is accepted as a bounded comparison diagnostic, but is not
described as perfectly transient-free. Raw response is in
`x5-research/headphone-fingerprints/v114/`.

Pair 2 was measured in two independent launches. GPIO0 reproduced at
`0xaf5..0xaf9` and `0xaf5..0xaf8`; GPIO1 at `0xaf2..0xaf4` and
`0xaf1..0xaf4`; GPIO2 was `0x702..0x715` in both. Both runs restored exactly
and recovered through `fee1:dead`. The user did not perceive the low-amplitude
stimulus on the generally quieter Pair 2; audibility is not a criterion.

Pair 1's sole GPIO0/1 trajectory decayed toward Pair 2's range. The dataset is
insufficient for false-positive-safe separation, so the verdict remains
`UNKNOWN`. After testing, v114 was relaunched RAM-only in Dev for manual UI
inspection; Pair 2 remained connected and no tone starts automatically.
