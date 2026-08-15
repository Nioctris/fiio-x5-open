# usb-mode-selector-v99

RAM-only FiiO X5 candidate. No NAND operation is performed or linked.

## Change

Dev file synchronization now resolves the volume supplying Rockbox's root
contents as `/`, rather than addressing the hidden explicit `/<microSD0>` path.
That hidden-volume path was returning `EINVAL` for `fs-mkdir .rockbox`, which
prevented codec/resource installation through Dev. Path joining also avoids a
double slash for root.

All SD, audio, USB mode, recovery, and v98 deferred-DAC changes are unchanged.

## Verification

`verify-port.py` passed. ELF entry is `0x80004000`, MIPS soft-float ABI, no
undefined symbols, and no NAND write/erase/program/flash entry point.

## Live test

Pending: return current Dev session to parked hwstub, launch v99, then run:

```text
fs-info
fs-mkdir .rockbox
fs-stat .rockbox
sync <TEMP_PATH> .rockbox
fs-stat .rockbox/codecs/wav.codec
fs-stat .rockbox/codecs/mpa.codec
```

No formatting or destructive card operation is permitted.

## Hashes

```text
82a850beef18b4deddc291dba3d764071e4877a1e90a977d3152f1032328867b  rockbox.elf
2ac8f259e4fa72c7156fbc4bf146d738f81ce14cf8311d2dcd7ad059dd187fea  rockbox.x5
0f8f5541bde3e388f27125fce7f91ad92ea83ad87db0b5e0eb18b2570ef80caa  rockbox.zip
```
