# v109 read-only headphone fingerprint dataset

Date: 2026-07-19

Firmware: `artifacts/usb-mode-selector-v109/rockbox.x5`
SHA-256: `49241515fb832207c2608ae37cff76aeaa6dd950d693fa044a3357677e24a568`

## Captures

| File | Physical state | Samples | SHA-256 |
|---|---|---:|---|
| `boot1-pair1.csv` | Pair 1 connected | 100 | `4cd201ad511caf06f26156ebd209395369f749b9f78a41408cb08c9740f38181` |
| `boot2-empty.csv` | headphone jack empty | 100 | `ce84b5288a7d3e4134209694fbf5069213e6db5f74af81f24db1ebf131b76689` |
| `boot2-pair2.csv` | Pair 2 connected | 100 | `d936a2d568b437761559620c526f3b58b1242bf0e546872113a6c48acd393e88` |

Pair 1 was physically connected during the first capture while the host-side
label was initially assumed to be `EMPTY`. The user corrected the physical
state immediately. Only the CSV label and filename were corrected; all
telemetry rows remain unchanged. The originally mislabeled file hash was
`0e1ee8fc7b84a6d6cc901e4951ecb14bbdeafeacd3924db6d96367c87ed5d120`.

## Result

Every capture had exactly one signature, shared by all 300 samples:

```text
rc=0/0/0
adc=0000000000000000
enable=cf80b2
control=07a0070700000000
g=0/0/0/0
```

Thus all I2C reads succeeded, but AXP192 registers `0x64..0x6b` exposed no
static signal in the inherited PMIC configuration. `EMPTY`, `PAIR_1`, and
`PAIR_2` are not separable in v109. No classifier or profile may be derived
from this dataset; the only safe classification is `UNKNOWN`.

TF1 remained mounted. Prompt recovery succeeded to hwstub `fee1:dead` after
the Pair 2 capture. No ADC enable, PMIC write, audio stimulus, volume change,
analog switching, GPIO write, or NAND mutation occurred.

## Next discriminating test

A separate candidate may temporarily activate only the documented AXP192 GPIO
ADC enable bits. It must read and save the original register, make one masked
write, verify readback, collect bounded samples, and restore plus verify the
exact original value on every exit path. It must not add tone, volume, gain,
or analog-switch changes.
