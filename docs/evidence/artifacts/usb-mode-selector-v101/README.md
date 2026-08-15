# usb-mode-selector-v101

RAM-only FiiO X5 Dev-sync candidate built on 2026-07-19. Never write this
payload to NAND. Launch only through USB ROM with recovery hwstub parked at
`0x82000000`.

## Single change from v100

v100 correctly selected `/` for normal access to the volume mounted as the
Rockbox root contents, but that virtual namespace root cannot parent a newly
created top-level directory. Consequently `fs-mkdir .rockbox` returned
`EINVAL` before the first codec transfer.

v101 retains root-relative paths for normal file access and the existing
temporary-file, CRC, fsync, and rename protocol. Directory creation has one
fallback that opens the mounted FAT volume with Rockbox's internal
`FF_DEVPATH` flag. This permits creation of `.rockbox` without exposing or
remounting the hidden volume and without changing SD initialization.

The exact v100-to-v101 source delta is `source-v101.patch`.

## Offline acceptance

- built with persistent `/opt/rockbox-toolchain`: GCC 9.5.0, binutils 2.38;
- ELF entry `0x80004000`, MIPS32 little-endian, GNU soft-float ABI;
- no undefined symbols or NAND write/erase/program/flash entry point;
- selector ZIP embeds the exact standalone image and expected codec set;
- `git diff --check` passed for touched files;
- `verify-port.py` reported `PORT VERIFICATION PASSED`.

## Live contract

1. Return v100 Dev to the parked recovery hwstub.
2. Upload and verify v101 at `0x80004000`, RAM-only.
3. Confirm `ping` and `fs-info`.
4. Create `.rockbox`, then sync only the v101 `.rockbox/codecs` tree.
5. Verify `wav.codec` and `mpa.codec` by size and CRC.
6. Repeat the same sync and require all files to be reported unchanged.
7. Do not run `sdprobe`, format storage, or test NAND mutation.

## Hashes

```text
354c6c2fef57893db569526c764d0374b16e7e66afff2c2186d763a11a106b4e  rockbox.elf
2a2e1fd507dba1223562ada82a9db57d96c00dcfe6c39638dea872f7119bd25a  rockbox.x5
804341de95dc37c6373d5be3d11a989c74a5efbcfcd8d172a9dedb1fcc7a0b5f  rockbox.zip
```

