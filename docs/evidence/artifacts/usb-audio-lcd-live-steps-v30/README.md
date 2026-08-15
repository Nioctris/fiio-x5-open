# USB audio plus live LCD steps v30

This RAM-only diagnostic starts with a no-op LCD driver so the proven USB Audio
path can enumerate first. Ten seconds after `usb_start_monitoring()`, it applies
seven subsets of the v29 LCD setup at five-second intervals:

1. LCD clock, pixel divider, and stock LCD/SLCD controller configuration.
2. `PF0` panel power and a 5 ms delay.
3. Port C SLCD bus pinmux.
4. `PC9` chip select configured high.
5. The `PE4` high-low-high panel reset sequence.
6. `PC18` command/data high, `PC9` low, and command-width mode.
7. TCU/PWM1 backlight initialization and enable on `PE1`.

It sends no panel register command and no framebuffer pixel. Polling
`0525:a4a9` while this timeline runs identifies the first setup group that
breaks execution or USB. The image passed `x5-research/verify-port.py`, its
early `lcd_init_device()` only initializes a mutex and returns, and the ELF
exposes no NAND program or erase symbol.

Launch only through the RAM session orchestrator:

```powershell
wsl.exe -d Ubuntu-24.04 -u root -- python3 \
  <LOCAL_PATH> rockbox \
  <LOCAL_PATH>
```

```text
f62ae105d0ca4cd9c72818aeaf917adcb1f16266b3934eef7193d8dd0da15774  rockbox.elf
ca3b083a5d03ffc0e548e754b6f22816ba0c2dad59a435b541a0214983310785  rockbox.x5
8bf59cc2153015faf4afd297289a29418fd72e76e97591d1f1a7ea7714459716  rockbox.zip
```
