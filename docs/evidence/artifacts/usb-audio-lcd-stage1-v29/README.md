# USB audio plus LCD stage 1 v29

This RAM-only diagnostic isolates the first half of FiiO X5 LCD bring-up. It
configures the stock LCD/SLCD controller values, powers the panel on `PF0`,
performs the `PE4` reset sequence, holds `PC9` chip select low, and enables the
50 kHz PWM1 backlight on `PE1`.

It deliberately sends no R61509 panel commands and makes every framebuffer
update a no-op. USB Audio and the analog output path are otherwise unchanged
from the audible Windows v27 build. Enumeration as `0525:a4a9` proves the v28
stall lies in the panel command sequence or pixel update. Failure to enumerate
narrows it to controller, GPIO/reset, or backlight setup.

The image passed `x5-research/verify-port.py`. Disassembly confirms
`lcd_update_rect()` immediately returns, and the build exposes no NAND program
or erase symbol.

Launch only through the RAM session orchestrator:

```powershell
wsl.exe -d Ubuntu-24.04 -u root -- python3 \
  <LOCAL_PATH> rockbox \
  <LOCAL_PATH>
```

The orchestrator uses stage-1 entry `0x800000a0` and does not program NAND.

```text
fbbe1cd96a6f84251141053e6ac99f3c121c3294e618aa618b6768e43dc389c2  rockbox.elf
a5f78b8f0eb3f6496461ab5d3939a959b0b570b462838904292db79affbc532d  rockbox.x5
8e9141ba761e6c39eff4dda041c8f615f962a464599981b77796573a569eef61  rockbox.zip
```
