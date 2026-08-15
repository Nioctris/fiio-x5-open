# USB audio reset telemetry v35

This RAM-only image kept v34's LCD/backlight sequence and read-only EP0
telemetry while giving the JZ4760 USB reset interrupt priority over stale
endpoint interrupts.

The live test on 2026-07-18 failed when `usbipd attach` reset the configured
`0525:a4a9` device. The player disappeared before re-enumeration, so this is a
retained negative diagnostic artifact, not the current candidate.

```text
426128ac1e1e59b3ba9f509912c2077e2d8513b9eed41615b2dd5c8b471f8b3b  rockbox.elf
6ddaf9c21c0126eb3ea46fbe8afd743e827518a94687a01deaac8ddd938a8891  rockbox.x5
0d90beb40513333c15bfb791dd0a670287ac7c0bf1c32af77e6227ef2649a697  rockbox.zip
```

No NAND program or erase path is used.
