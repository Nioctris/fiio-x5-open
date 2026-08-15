# v144-files-exit corrected immutable-package rereview

Date: 2026-07-25

Verdict: **GO for immutable copy only.** The prior provenance blocker is closed. This verdict does not authorize hardware execution, TF1/card writes, a factory bundle, or any live/working claim.

## Review

- **Correct — provenance blocker closed:** the initial review blocked only because the old 38-file stage had no procedural record of the actual copy sources (`<TEMP_PATH>`). The corrected `copy-source-transcript.txt` records eight application artifact/log copies exclusively from `build/usb-mode-selector-v144-files-exit/` and four checked-bootloader artifact/log copies exclusively from `build/fiiox5-bootloader-v144-files-exit-b/` (`copy-source-transcript.txt:1-12`). It records distinct source/stage inodes and sizes, then successful byte comparisons and matching hashes (`copy-source-transcript.txt:13-40`). No copy command names the excluded unsuffixed `build/fiiox5-bootloader-v144-files-exit/`; that directory is independently confirmed to be a normal build with no bootloader outputs. Independent `cmp` checks also matched all eight staged application files to the canonical application build and all four boot files/logs to the `-b` build.
- **Correct — manifest and hashes:** the corrected stage contains exactly 41 regular files. `FILES.txt:1-41` is a unique, exact enumeration; `SHA256SUMS:1-40` has exactly 40 unique non-self entries and exact coverage of every file except itself. Independent digest calculation and `sha256sum -c SHA256SUMS` passed all 40 entries. There are no symlinks, special files, `__pycache__`, `.pyc`, factory payloads, or NAND-named payload files.
- **Correct — verifier invocation:** `verifier-invocation.txt:3-9` gives the complete command with `--app-build`, the required `--selector-build build/usb-mode-selector-v144-files-exit`, checked `--boot-build build/fiiox5-bootloader-v144-files-exit-b`, and `--tool-prefix mipsel-elf-`. I reran that exact invocation; it reached `PORT VERIFICATION PASSED`, including `Files raw Back/center predicate and lifecycle model pass`. The staged log has the same terminal marker (`verify-port.log:108,137`).
- **Correct — binary/build checks:** all five staged binaries match the canonical origins and the README hashes/sizes (`README.md:72-80`). Independent checks confirmed application/bootloader entries `0x80004000`/`0x80e04034`, ELF32 little-endian MIPS32/o32 soft-float, zero undefined symbols, and no destructive NAND or prohibited PLL/MCLK/BCLK/OSS24/direct24/DMAC diagnostic symbols. `rockbox.bin`, standalone `rockbox.x5`, staged `rockbox.x5`, and the ZIP-embedded image are byte-identical; the ZIP has 212 entries and 39 codecs. Both canonical builds pass `make -q`. The six application and seven bootloader warnings exactly match the inherited v142 warning sets.
- **Correct — source/object scope:** all seven staged source/test/verifier snapshots equal the current declared source, and `apps/fiiox5_usb_ui.c` remains byte-identical to immutable v142. Reversing `source-v142-effective-to-v144.patch` exactly reconstructed the same-day effective-v142 `usb_screen.c` and removed the new header. Independent enumeration found 615/615 application objects with only `apps/gui/usb_screen.o` changed (`v142-control-v144-object-equivalence.txt:1-7`) and 126/126 bootloader objects with no changes (`v142-control-v144-boot-object-equivalence.txt:1-6`); the control `usb_screen.o` is byte-identical to final v142.
- **Correct — focused and live-boundary checks:** current `test_v144_files_exit.py` and the v142 recorder regression both pass. Source/disassembly retain raw exact Back/Select release equality, one asynchronous `usb_set_mode()`, UI ACK before the event loop, return only on the real disconnect, and conditional settings save after that return (`source-current/apps/gui/usb_screen.c:91-130,315-344`; `usb_screen-v142-to-v144.dis.diff:230-244,348-372`). Recorder finalization remains before its exact ACK and disconnect wait. The README accurately denies live authorization and declares the possible post-remount settings write and required future recovery/filesystem gates (`README.md:32-34,82-107`).
- **Note — historical evidence retained:** `reviews/initial-package-review.md` intentionally remains the prior BLOCK record; it is now part of the corrected 41-file/40-hash manifest. Its sole blocker is resolved by the new transcript and corrected audit rather than erased.
- **Note — residual risk:** physical Back/center behavior, the settings write, TF1 remount/integrity, and exact 12,692-byte recovery remain live-unqualified. Immutable copy must preserve these exact staged bytes; any content change requires a fresh manifest/review.

## Validation commands

- Exact manifest/set/digest validation plus `(cd <TEMP_PATH> && sha256sum -c SHA256SUMS)` — passed, 41 files/40 non-self hashes.
- `cmp` of eight staged application artifacts/logs to `build/usb-mode-selector-v144-files-exit/` and four boot artifacts/logs to `build/fiiox5-bootloader-v144-files-exit-b/` — passed.
- Transcript source-path policy check — passed: 12 copy commands, app 8, boot `-b` 4, excluded unsuffixed source 0.
- Source snapshot, immutable-v142 recorder, reverse-patch, and independent 615/126 object comparisons — passed.
- `python3 x5-research/test_v144_files_exit.py` and `python3 x5-research/test_v142_files_ack.py` — passed.
- Exact full `verify-port.py` invocation recorded in `verifier-invocation.txt`, including `--selector-build` — passed.
- Independent `readelf`/`nm`, symbol scans, ZIP/image/codec checks, warning-set comparison, and both `make -q` checks — passed.
- `git diff --cached --name-only` — empty.

Only this rereview report was written. The corrected stage and production artifact directories were not modified.
