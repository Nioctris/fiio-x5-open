# USB audio plus LCD panel pattern v31

This RAM-only image extends the successful v30 live-step test. USB Audio starts
with an inert LCD driver. Ten seconds after USB monitoring begins, setup runs in
five-second steps: controller configuration, panel power, bus pinmux, chip
select, reset, command/data selection, PWM1 backlight, the exact 88-write stock
panel table, and finally a 120x120 red/green/blue PIO test pattern.

The table begins at approximately 45 seconds after USB starts and the pattern
at approximately 50 seconds. No panel command or pixel is sent before USB is
online. Host polling can therefore distinguish table and PIO failures while the
user checks for visible output.

The image passed `x5-research/verify-port.py`, its early `lcd_init_device()` is
inert, and the ELF exposes no NAND program or erase symbol.

```powershell
wsl.exe -d Ubuntu-24.04 -u root -- python3 \
  <LOCAL_PATH> rockbox \
  <LOCAL_PATH>
```

```text
fee7dfb9a805b9ea3d607b04a10de0a7aba0513627b59b8bedb069e7fc3a2cdf  rockbox.elf
8efd54900b10d7581d365769da3bc6095c6040d22dcf9bf5a526638d939434e2  rockbox.x5
8aba9cfaf611ef43f8a3b93f26467e82e3f6840e4a3a136ad21676917cdc7ca5  rockbox.zip
```
