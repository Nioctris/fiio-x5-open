# USB audio plus audited LCD clock/table v33

This RAM-only image keeps the audible v27 USB Audio path and the USB-first LCD
ordering established by v30. It corrects the LCD bring-up against the active
stock 2.6 disassembly:

- complete `LPCDR=0x0d` for approximately 41.14 MHz LPCLK;
- the active 84-write panel table without the separate window-helper preamble;
- all eight 100/200 microsecond callback delays at their audited positions;
- one-microsecond setup/hold delays around every command and data byte;
- a 16x400 black/white PIO strip written before PWM1 enables the backlight.

No LCD hardware is touched before USB Audio is online. Relative to
`usb_start_monitoring()`, the panel table runs at approximately 40 seconds, the
6,400-pixel strip at 45 seconds, and the backlight at 50 seconds. The full
Rockbox UI orientation remains deliberately out of scope until this first-light
test succeeds.

The image passed `x5-research/verify-port.py`. Both application and bootloader
ELFs have no undefined symbols and expose no NAND program or erase entry point.

Device test: the image stayed continuously enumerated as healthy Microsoft USB
Audio for 70 seconds and completed the full diagnostic timeline. The display
remained completely dark with no backlight, flash, or visible strip. This
artifact is retained as a negative LCD result and a stable USB/control baseline.

```powershell
wsl.exe -d Ubuntu-24.04 -u root -- python3 \
  <LOCAL_PATH> rockbox \
  <LOCAL_PATH>
```

```text
761bdc21d62a1c79f1b8ee09f691a06a7ded72d635557b8beda5cf93396700f7  rockbox.elf
574e05b2847fef8b789e9a9f7de3ea88dd35e977d15f6235eb6ad5aa8980f3ba  rockbox.x5
f84ecb8dbdea1ebc4a67c71928589f8fe8986cadc04a84f9faecb8633543c1d3  rockbox.zip
```
