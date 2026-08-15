# USB audio, LCD telemetry, and backlight v34

This RAM-only image preserves the healthy v27 USB Audio path and v33's audited
84-write LCD sequence. It changes the backlight path and adds read-only runtime
telemetry:

- direct `TESR=2` and `TECR=2` writes instead of read-modify-write on write-only
  JZ4760 TCU registers;
- stock PWM1 period 240 and running maximum-brightness half count 22;
- exact PWM-off remux to PE1 GPIO-low;
- a one-second static-high PE1 pulse followed by a mandatory return low;
- fixed vendor-IN EP0 request `0xc0/0x5a`, version 1, with no arbitrary address
  or write capability.

No LCD hardware is touched before USB Audio is online. PWM starts at about 50
seconds after `usb_start_monitoring()` and the static pulse runs at about 55
seconds. The diagnostic completes around 61 seconds.

```powershell
wsl.exe -d Ubuntu-24.04 -u root -- python3 \
  <LOCAL_PATH> rockbox \
  <LOCAL_PATH>
```

After the timeline, attach the running `0525:a4a9` device to WSL and read the
snapshot without setting a configuration or claiming an interface:

```sh
python3 <LOCAL_PATH>
```

```text
cff4a5c3e9c32e31d22230b302465fe946618b27b1e4e0cc035da1503318e6be  rockbox.elf
27ab30cbe96eab8f6768dab849dcf8eabe73e838ac42fbd4247a188afb6da67b  rockbox.x5
04f68b5ee8dcdae9fff4f47837515512481ab8c669a787fc406b4daa63efdd4b  rockbox.zip
```
