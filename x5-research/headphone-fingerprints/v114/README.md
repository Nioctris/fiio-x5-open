# v114 one-shot clean-sine fingerprints

Artifact: `artifacts/usb-mode-selector-v114/rockbox.x5`  
SHA-256: `6ab5195bdbbc9b6f9dad9df702baa1ee032cf2a98c728fe88615d5341a22424f`

Each label receives at most one launch and one `hpfps`: a contiguous 37 Hz,
800 ms, -36 dBFS PCM sine with 100 ms linear fades. There is no repeated-tone
CSV command. Headphones are connected but not worn.

## Pair 1

- PMIC transaction: `rc=0/0/0`, `held=0`, exact restore;
- post-tone inherited baseline exact;
- GPIO0: `0xafa..0xb22`;
- GPIO1: `0xaf5..0xb1f`;
- GPIO2: `0x6ea..0x704`;
- recovery: `fee1:dead`, no persistent output reported;
- subjective: central tone constant, with mild brief low-frequency roughness at
  onset and cutoff. User judged it not severe and acceptable. This is safer
  than v112 and technically valid, but not described as perfectly transient-free.

## Pair 2

Two independent launches reproduced the same narrow response:

- GPIO0: run 1 `0xaf5..0xaf9`, run 2 `0xaf5..0xaf8`;
- GPIO1: run 1 `0xaf2..0xaf4`, run 2 `0xaf1..0xaf4`;
- GPIO2: both runs `0x702..0x715`;
- both had `rc=0/0/0`, `held=0`, exact restore/baseline and `fee1:dead`.

Pair 2 is generally quieter and the user did not perceive this low-amplitude
stimulus. Audibility is explicitly not a criterion and amplitude was not
increased. The sine only excites the measurement path.

Pair 1 has only one capture. Its GPIO0/1 trajectory decayed toward Pair 2's
range, so there is no safe held-out separation yet. Classification remains
`UNKNOWN`. Future work should broaden read-only capture to already-enabled AXP
ADC channels; the JZ I/O panel has no known headphone-jack identity pin.
