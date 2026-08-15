# USB EP0 index restore trace v47

This RAM-only diagnostic fixes the endpoint-selection bug exposed by the v46
trace. `usb_drv_cancel_all_transfers()` walked through endpoint 2 while handling
`SET_CONFIGURATION`, then the status stage accessed `CSR0` without selecting
endpoint 0 again. On the indexed JZ4760 USB controller that access hit `TXCSR2`
instead, corrupting it and leaving Windows' configuration URB pending.

Every EP0 control path now selects endpoint 0 explicitly, and transfer
cancellation restores endpoint 0 as its postcondition.

This diagnostic keeps the v41 SET_ADDRESS fix and records 112
EP0 events at uncached SDRAM address `0xa3f00000`. It is intended to capture
the completed `SET_CONFIGURATION` status stage and the first class request. It
returns at event 112 without rebooting and without touching NAND.

LCD DMA remains disabled. No NAND program or erase path is used.

Run from USB ROM mode:

```powershell
wsl.exe -d Ubuntu-24.04 -u root -- python3 `
  <LOCAL_PATH> usb-trace `
  <LOCAL_PATH>
```

```text
00987049cbb11786c5ca25d2557ab92232289838f25155ac172f394420703cf8  rockbox.elf
90213e81f618449914758e013426c3a142316d85467ecf97733065226f882030  rockbox.x5
2c626af3293bdbc3e8c4a305f12552d81d780c0608997cb67b7db736cff02e67  rockbox.zip
```
