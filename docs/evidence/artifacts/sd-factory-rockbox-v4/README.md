# X5 SD factory Rockbox v4 — v119 payload

Date: 2026-07-21

Status: **offline accepted and independently reviewed; card deployment/live cold launch pending**.

## Single integration change

Retain the accepted v3 factory loader, bounded MSC1 stop, PD20..PD25 isolation, PF7-low integrity window, PF7-high handoff, recovery destination and exact MMIO order. Replace embedded v116 with immutable v119 and relocate only the recovery bundle source from `0x8011a000` to `0x8011c000`, because v119 ends at `0x8011b0d4`. This leaves 3,884 zero bytes between v119 and recovery. Recovery still copies to protected `0x82000000` and is re-hashed before launch.

No `fast-on` is automatic or authorized. v119 must remain on the GPIO LCD path.

## Layout and hashes

- loader `0x80001000`, 2,108 bytes, SHA-256 `d8568fe847ae71e5359610bd4de7a02cfd4b14c16b0d2b3360becbe353d32a50`;
- v119 `0x80004000..0x8011b0d4`, 1,142,996 bytes, SHA-256 `69d173c81ac49d2946999ad3d73718b83f5e24c902f6bfad877f27fbbb601703`;
- recovery source `0x8011c000`, 12,692 bytes, destination `0x82000000`, SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`;
- decoded bundle 1,171,860 bytes, SHA-256 `0a1dc584230d3d9f6456f0b0e35743f60836f38d7cd7d509ab9f39893cff748d`;
- encoded `factory.x5` 1,171,860 bytes, SHA-256 `b5996e373c3d7df1615a141eb1263520a0fdb2bbf13b68972ddefd1f6c308178`.

## Offline result

Build, host SHA vectors, XOR roundtrip, exact embedded-byte/padding layout, ELF entry/ABI/segment/relocation/symbol checks and independent compiled review passed. Across 447 instructions, only the intended v119 length and recovery-source/copy-loop immediates differ from accepted v3; the 32-byte payload digest is the only other loader binary change. MMIO order and the at-most-1,000,000 MSC1 STAT reads remain exact. No NAND/flash/erase/program path exists.

## First cold test contract

Disposable TF1 only; TF2 physically absent. Root may contain this exact `factory.x5` plus ordinary media, but no `x5.fw`, `sys.bin`, `factory.x1`, `x3ii.bin`, renamed `rockbox.x5`, or temporary factory file. Verify the encoded hash after copy and after safe eject/reinsert.

From full power-off, hold upper-left Shortcuts while inserting USB. The first test is Dev/storage/recovery only: no `fast-on`, DAC, playback, recording, `sdprobe`, card write or NAND operation. Require mounted TF1 with 122,191,872 sectors, valid FAT32 sector0, controlled `fee1:dead` recovery and complete 12,692-byte recovery comparison. DAC/HID/X5 Link testing follows only in a separate run after this factory handoff passes.
