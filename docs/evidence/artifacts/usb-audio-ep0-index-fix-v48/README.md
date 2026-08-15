# USB audio EP0 index fix v48

This is the normal, non-tracing RAM-only build of the endpoint-selection fix
validated by the v47 hardware trace.

`usb_drv_cancel_all_transfers()` restores endpoint 0 after walking the indexed
JZ4760 USB endpoint registers. Every EP0 control path also selects endpoint 0
before accessing `CSR0`. This allows the `SET_CONFIGURATION` status stage to
finish and Windows to proceed to the USB Audio `SET_INTERFACE` request.

The image does not include `FIIO_X5_USB_TRACE_RETURN`, does not return to
hwstub, and contains no NAND program or erase path. LCD DMA remains disabled.

Run from hwstub (RAM only):

```powershell
wsl.exe -d Ubuntu-24.04 -u root -- python3 `
  <LOCAL_PATH> stub-load-run `
  <LOCAL_PATH> `
  --address 0x80004000 --entry 0x80004000
```

```text
b9914f421abe4f775afcfb0649230709b874dd50a775a1d40c17e5f6eb33c958  rockbox.elf
0cea31b92a7dc2b88c3f29f8aa896733b31a3f260aa0dd622b638fd1d069134e  rockbox.x5
3ad206540aa799b6f7e8245a2ca29693208e85c53db5dbcdbde60d01da38bef4  rockbox.zip
```
