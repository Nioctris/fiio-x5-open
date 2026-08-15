# usb-mode-selector-v106

RAM-only working FiiO X5 Files candidate built and tested on 2026-07-19.
Never write this payload to NAND. Recovery hwstub remains at `0x82000000`.

## Fix

- BOT command receives use the actual 31-byte CBW size.
- X5 selector bulk endpoints use FIFO PIO instead of the broken JZ4760 USB
  DMA path. Isochronous DAC traffic is unchanged.
- The read-only `X5M2` EP0 snapshot remains available for verification.

## Live result

Linux completed BOT/SCSI enumeration without resets:

- 113 CBWs and 313 class transfer completions in the initial probe;
- 20 TEST UNIT READY and 2 READ CAPACITY(10) commands;
- LUN 0 present, 512-byte sectors, 122,191,872 sectors;
- `<BLOCK_DEVICE>`, 62.6 GB decimal / 58.3 GiB;
- FAT volume detected read-only as label `TF1`;
- LUN 1 appeared as the expected empty second card slot (`<BLOCK_DEVICE>`, 0 B).

WSL's kernel lacks the vfat module, so it could not mount locally, but `blkid`
read the filesystem successfully. Windows currently binds PID `0525:a4af` to
`USBIP Shared Device`; native Windows mounting requires an elevated
`usbipd unbind --busid <BUSID>`, followed by a replug.

## Offline acceptance

- `PORT VERIFICATION PASSED`;
- ELF entry `0x80004000`, MIPS32 little-endian, GNU soft-float ABI;
- no undefined symbols or NAND write/erase/program/flash entry point;
- no new compiler warnings;
- ZIP embeds the exact image and expected codec set.

## Hashes

```text
6c80c7f1d74a7e7b20b99678714e3436a125b40de8682857c91276d126780dee  rockbox.elf
d8d435efefd80d00052f551870e1dbaa00ec54a6fec00a0b0310747cb03aa7f1  rockbox.x5
778ccda3c6c4e040efe11b6662accf989b398e065a711cf02f68ffe0c8acae6e  rockbox.zip
```
