# usb-mode-selector-v103

RAM-only FiiO X5 `Files` diagnostic candidate built on 2026-07-19. Never
write this payload to NAND. Launch only through USB ROM or the parked recovery
hwstub at `0x82000000`.

## Purpose

The host enumerates `0525:a4af` as a USB mass-storage device but does not
mount a volume. v103 leaves the mass-storage behavior unchanged and adds one
read-only EP0 diagnostic request (`0x5c`, snapshot `X5M1`). It reports:

- Rockbox USB state, selected mode, host presence, exclusive-storage request,
  exclusive-storage enable, remaining thread ACKs and reconnect state;
- mass-storage class initialization/configuration counters;
- BOT transfer/CBW counters and current BOT state;
- last SCSI opcode/LUN/CSW status;
- TEST UNIT READY and READ CAPACITY counters;
- observed block size/count, LUN presence and exclusive state at the CBW.

Read it in any selector identity with:

```bash
sudo python3 x5-research/read-x5-msc-diag.py
```

## Offline acceptance

- built with `/opt/rockbox-toolchain`: GCC 9.5.0, binutils 2.38;
- ELF entry `0x80004000`, MIPS32 little-endian, GNU soft-float ABI;
- no undefined symbols or NAND write/erase/program/flash entry point;
- no new compiler warnings (only the existing unused-function warnings);
- selector ZIP embeds the exact standalone image and expected codec set;
- `git diff --check` passed for the touched files;
- `verify-port.py` reported `PORT VERIFICATION PASSED`.

## Live contract

1. Return the running selector to the parked recovery hwstub.
2. Upload and verify v103 at `0x80004000`, RAM-only.
3. Read `X5M1` once in Dev as a baseline.
4. Select `Files`, let the host enumerate, then read `X5M1` again.
5. Do not run `sdprobe`, format storage, or mutate NAND.

## Hashes

```text
5840c607a6b060ce40b086c6fce0cfafd784d888a7cf20a1f6c69efdcb83b965  rockbox.elf
947fe4d73ae6095dfb0b4d5dccb1d0f037100f8e57bfa4ac1d5866240407882e  rockbox.x5
3b858db53fb8c18bd776296e7ca7d962491132f73a283068893ed1ccc116d899  rockbox.zip
```
