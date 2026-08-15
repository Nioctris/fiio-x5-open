# USB EP0 trace v38

This RAM-only diagnostic fixes two v36 initial-enumeration regressions:

- pre-arming status-OUT no longer consumes the pending control-IN SETUP before
  the descriptor is queued;
- SET_ADDRESS/SET_CONFIGURATION cancellation preserves the current SETUP
  acknowledgement and SET_ADDRESS identity through the status stage.

CSR0 commands now use the read-modify-write sequence proven by the local
JZ4760B hwstub. The image records 24 bounded EP0 events at uncached SDRAM
address `0xa3f00000`, including state immediately before and after SET_ADDRESS,
and returns to the parked RAM hwstub so the runner can retrieve and decode the
trace without a physical reboot.

LCD DMA remains disabled. No NAND program or erase path is used.

Run from USB ROM mode:

```powershell
wsl.exe -d Ubuntu-24.04 -u root -- python3 `
  <LOCAL_PATH> usb-trace `
  <LOCAL_PATH>
```

```text
695959244ecec70b5d9e4d461b5390bd20cdefdc31fc3c538730ba73fbb276b3  rockbox.elf
013d0eec5aa1aaf39ec1e2bf3e45c5c5e7ddf39b3ef13af18f37d6c79eb752b3  rockbox.x5
5e7229939e0921a2d08be2d7ad5047af2ded921d956bff4de15f6626c191c10e  rockbox.zip
```
