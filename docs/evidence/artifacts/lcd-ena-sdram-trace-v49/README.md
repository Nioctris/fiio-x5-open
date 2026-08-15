# LCD ENA-only SDRAM trace v49

This RAM-only diagnostic keeps the v48 EP0 fix and tests the next bounded LCD
hypothesis from the stock-controller audit.

Stock firmware sends all panel PIO commands with `LCD_CTRL.ENA=1`. Earlier X5
Rockbox diagnostics left it clear. v49 sets `LCD_CTRL=0x2000000d`, while keeping
`SLCD_CTRL=0`, installing no descriptor address, and enabling no LCD DMA.

The ten-step LCD/panel/backlight timeline stores a 40-word hardware snapshot
after every step at uncached SDRAM address `0xa3f01000`. It then jumps to a
hwstub parked at `0x82000000`, so the snapshots can be recovered even if the
Rockbox USB device stops enumerating after LCD activity.

The trace includes LCD/SLCD state, Port C bus and control pins, PF0 panel power,
PE1 backlight state, TCU channel 1, and the saved PWM/static-high observations.
No NAND program or erase path is linked.

Run from an already active hwstub:

```powershell
wsl.exe -d Ubuntu-24.04 -u root -- python3 `
  <LOCAL_PATH> lcd-trace-from-stub `
  <LOCAL_PATH>
```

```text
fb2e283db5633063f36a72ac04d69122f28d55691d8ff07396f8c3b888dff42b  rockbox.elf
ea5bffa71e8a11119d41803a780cadee00ef36e33cf80164d600f64931003527  rockbox.x5
58a81baf33e86d1f2bbb217a91b14eb7d2e3324f66fc0a8dc8f17abe40343289  rockbox.zip
```
