# AXP192 register-00 presence evidence

Date: 2026-07-25

## Primary reference

X-Powers AXP192 datasheet, register `00H`, input-power status:

- revision 1.13 mirror: `https://dl.linux-sunxi.org/AXP/AXP192%20Datasheet%20v1.13.pdf`;
- an independently pinned revision-1.1 draft used by source review:
  `https://raw.githubusercontent.com/m5stack/M5-Schematic/686d1ec36a89046f79b57d8e9611b3868efc4868/Core/AXP192%20Datasheet_v1.1_en_draft_2211.pdf`;
- pinned PDF SHA-256 reported by review:
  `b15b800222b91480ab3ab9a73dacdea1ef2643598d11358913532cf02e0183f0`.

Documented bits:

| Bit | Mask | Meaning |
|---:|---:|---|
| 7 | `0x80` | ACIN present |
| 6 | `0x40` | ACIN usable |
| 5 | `0x20` | VBUS present |
| 4 | `0x10` | VBUS usable |
| 3 | `0x08` | VBUS above VHOLD before use |
| 2 | `0x04` | battery-current direction |
| 1 | `0x02` | ACIN/VBUS shorted on PCB |
| 0 | `0x01` | boot source was ACIN/VBUS |

Bit 0 is historical and does not establish current presence. Bits 6/4/3/2/1
without bit 7 or 5 are not accepted as absence until measured on this X5.

## Existing X5 evidence

`x5-research/v119-lcd-live/menu-navigation-corrected.txt` records:

```text
POWER status=0:fb ...
```

The leading `0` is successful I2C status and `fb` is register `0x00`.
`0xfb` has both physical presence bits set and is therefore PRESENT. It also has
the PCB-short bit set, explaining why the inherited Rockbox charger logic can
report this physical USB connection as main/external power rather than a
separate USB-charger flag.

No accepted no-cable register value exists yet. Therefore v145 intentionally
recognizes only successful `0x00` and `0x01` as ABSENT and leaves every other
no-presence pattern UNKNOWN. This may produce an inconclusive diagnostic, which
is safer than authorizing shutdown from an assumed pattern.

## Driver constraint

The current X5 I2C implementation returns success only after the register read
completes, but an internal receive wait is not globally bounded. v145 can
classify returned errors as UNKNOWN; it cannot recover a driver that never
returns. This remains a blocker for claiming unconditional shutdown safety and
must be considered in the later policy candidate.
