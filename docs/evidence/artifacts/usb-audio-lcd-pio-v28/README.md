# USB audio plus LCD PIO v28

This is the first RAM-only FiiO X5 build with the mapped stock LCD power,
reset, chip-select, command/data, panel initialization, and PWM backlight
sequence enabled.

Expected first result: the Rockbox boot logo remains visible while the proven
USB DAC path enumerates as `0525:a4a9`. LCD updates use bounded PIO, so a panel
that does not acknowledge transfers cannot hang USB startup indefinitely.

The image passed `x5-research/verify-port.py`, including undefined-symbol,
soft-float ABI, NAND-write-symbol, USB Audio, PCM1792A, and archive checks. Its
first RAM-only device test produced no visible output and did not enumerate
USB after the jump. This places the stall before `usb_init()`, but does not by
itself distinguish panel initialization from the full-screen PIO update.

Launch only through the RAM session orchestrator:

```powershell
wsl.exe -d Ubuntu-24.04 -u root -- python3 \
  <LOCAL_PATH> rockbox \
  <LOCAL_PATH>
```

The orchestrator uses stage-1 entry `0x800000a0` and does not program NAND.

```text
24584d6b1f022a35a3504d4033e3ad63114b547e29f886e0c73839b23de1b191  rockbox.elf
1477b63df8b9dfbadea79527533849e59ac7acd1b5469f163726b4a9900b6bc1  rockbox.x5
ea5859377153c19db45bf0be535a6a5a55b553b55179e53c5dfc8b57a9e6f027  rockbox.zip
```
