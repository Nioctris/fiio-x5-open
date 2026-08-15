# v111 temporary GPIO0-2 ADC dataset

Date: 2026-07-19

Firmware: `artifacts/usb-mode-selector-v111/rockbox.x5`
SHA-256: `571c8539bd79e1f14023734475ca42fd002f64388bdac5c9f13e3057203b33eb`

Six captures contain 624 samples across two independent Rockbox launches:

| File | Samples | SHA-256 |
|---|---:|---|
| `boot1-empty.csv` | 104 | `772dbe1c012d2ebd356566a5ea830e2c4f2236b81e3249431d163204530188d8` |
| `boot1-pair1.csv` | 104 | `03a65e5569c1173adf69814fed171379ff05787510da584ef3cbc75fabf7796e` |
| `boot1-pair2.csv` | 104 | `884e01eb42a807b8f2eb172e7f353bc17db05617c7c330320d4027462e70eb71` |
| `boot2-empty.csv` | 104 | `34d4efe32af616c16e7077847a5c01f3131e649c6af61b60835e1687974f93b4` |
| `boot2-pair1.csv` | 104 | `9e125d096b00a5df3008bda10bd32792da0e478139c452fe99fc785508563a44` |
| `boot2-pair2.csv` | 104 | `05e8e63da0d7ad26039d2ac4d19a249e48d5c462a8a94d0771c08a653adbd5ac` |

Every cycle reported zero error masks, `held=0`, active readback
`8e/04/04/04/00`, and exact restoration to `80/07/07/07/00`. Read-only
`hpfp` checks after each physical state also confirmed the original baseline.

## Aggregate ranges

| State | GPIO0 | GPIO1 | GPIO2 |
|---|---:|---:|---:|
| EMPTY | 2802–2808 | 2797–2804 | 3591–3598 |
| PAIR_1 | 2802–2808 | 2798–2804 | 1798–1804 |
| PAIR_2 | 2802–2809 | 2798–2804 | 1798–1804 |

GPIO2 gives a 1787-count gap between empty and connected states. Pair 1 and
Pair 2 overlap on every channel, including identical GPIO2 ranges. Therefore:

- headphone presence is separable in this dataset;
- Pair 1 versus Pair 2 is **not** separable;
- the only safe pair classification remains `UNKNOWN`;
- no per-pair volume profile may be applied from these static measurements.

Reproduce the analysis with:

```bash
python3 x5-research/analyze-headphone-fingerprints.py \
  x5-research/headphone-fingerprints/v111/boot*.csv
```

`analysis.txt` SHA-256:
`8792bc6a9ac63394b642cb3fe71e9e73c49b00de93c5d4f83ce2a880b4b9423a`.

TF1 remained mounted and prompt recovery succeeded as `fee1:dead` after both
boots. GPIO3 stayed read-only/inactive. No audio, volume, gain, SoC GPIO,
storage-write, or NAND mutation occurred.
