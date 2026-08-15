# USB audio EP0/reset hardening v36

This RAM-only candidate preserves the audible v27 USB Audio path and v34's
LCD/backlight telemetry, then repairs the complete JZ4760 MUSB reset and EP0
handoff exposed by `usbipd attach`.

- RESET is handled before endpoint IRQs and discards their sampled stale bits.
- Reset quietly retires old transfers, leaves only EP0 enabled, and does not
  restore endpoints from the old USB configuration.
- The first post-reset SETUP is buffered while Rockbox deinitializes class
  drivers, then processed after the core returns to USB DEFAULT state.
- EP0 follows the proven local hwstub rule: SETUP and the final control-OUT
  packet remain unacknowledged until `SVDOUTPKTRDY` can be combined with data,
  status, or stall.
- Status completion requires hardware to clear `DATAEND`; SET_ADDRESS is
  applied only after status-IN, and a coalesced next SETUP remains readable.
- The fixed telemetry request remains read-only (`0xc0/0x5a`, version 1,
  160-byte response). No NAND program or erase path is used.

Launch from JZ4760 ROM mode:

```powershell
wsl.exe -d Ubuntu-24.04 -u root -- python3 \
  <LOCAL_PATH> diagnose \
  <LOCAL_PATH>
```

`diagnose` performs the DDR/self-test launch, attaches `0525:a4a9` to WSL,
waits 65 seconds for the LCD timeline, prints the snapshot, and detaches the
device back to Windows. It stops with a clear error at the first failed stage.

```text
2b4b2c15c530cfd567571ca81ab0cd4e007c2fdcf0cabedcc1f7e5ed9908b9cf  rockbox.elf
37262de598af4516e21eb91e4210ec41848270356435b2c4d8d09e4f908561b0  rockbox.x5
3f61f030528b24cdb908747580a4c012a81841d2c3d1e588b5085f0f8458d174  rockbox.zip
```
