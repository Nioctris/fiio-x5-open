# v144-files-exit immutable-package gate

Date: 2026-07-25

Verdict: **BLOCK final immutable copy only.** The package bytes and all functional/offline gates pass, but the required wrong-build provenance exclusion is not independently established by the staged evidence.

## Review

- **Correct — manifest integrity:** `<TEMP_PATH>` exactly matches the 38 regular files in the stage. `SHA256SUMS` has exactly 37 non-self entries, covers every other listed file, and `sha256sum -c SHA256SUMS` passes. There are no symlinks, special files, `__pycache__` directories, `.pyc` files, factory payloads, or NAND-named package files.
- **Correct — binary identity:** all five binaries equal their declared intended origins and match the hashes/sizes in `README.md:68-76`: `rockbox.elf` 1,380,324 bytes / `305efb19...0578a`, `rockbox.x5` 1,145,396 / `18d76c83...f7b18`, `rockbox.zip` 3,061,204 / `87636779...03029`, `bootloader.elf` 160,668 / `54310eb8...1259d`, and `bootloader.bin` 130,120 / `cd74e4cc...360d0`. The ZIP has 212 entries, 39 codecs, and embeds a byte-identical `.rockbox/rockbox.x5`.
- **Correct — build and safety audit:** independent `readelf`/`nm` checks confirm application entry `0x80004000`, checked bootloader entry `0x80e04034`, ELF32 little-endian MIPS32/o32 soft-float, zero undefined symbols, and no destructive NAND or prohibited experimental diagnostic symbol. Both intended builds pass `make -q`. The warning inventory is the documented six inherited warnings for normal and seven for bootloader.
- **Correct — source and scope:** every staged source/test/verifier snapshot equals the current declared source. Reversing `source-v142-effective-to-v144.patch` exactly reconstructs the same-day effective-v142 `usb_screen.c` and removes the new header. The recorder source is byte-identical to immutable v142. Independent object enumeration confirms 615/615 common application objects with only `apps/gui/usb_screen.o` changed and 126/126 bootloader objects with zero changes; the same-day v142 control `usb_screen.o` also equals final v142 exactly.
- **Correct — tests/verifier/disassembly:** current focused v144 predicate/lifecycle tests and the v142 recorder regression pass. The full verifier, rerun with `--selector-build build/usb-mode-selector-v144-files-exit`, reaches `PORT VERIFICATION PASSED`, including the selector-specific Back/center lifecycle gate. The staged disassembly confirms exact `0x02000008`/`0x02000002` release comparisons, one `usb_set_mode()` call, real-disconnect return, and post-return conditional `settings_save()`.
- **Correct — boundaries:** `README.md:81-103` clearly limits this to offline packaging, denies hardware/factory/live authorization, declares the possible post-remount settings write, and leaves physical Back/center, TF1 remount/integrity, and exact recovery live-unqualified. No hardware operation was performed in this review.

- **Blocker (provenance/evidence):** `origin-build.txt:25-28`, `wrong-build-exclusion.txt:12-18`, and `README.md:43-45` claim that no file came from excluded `build/fiiox5-bootloader-v144-files-exit/`, while `package-audit.log:16-17,33-36` supplies only equality-to-intended-origin and a prose PASS. Independent comparison shows staged `rockbox.elf`, `rockbox.x5`, and `configure.log` are also byte-identical to files in that excluded directory. This does **not** prove they were copied from the wrong directory, and the bytes are functionally identical to the intended app origin, but it means hash/equality checks cannot prove the required source-path exclusion. The 38-file stage contains no copy/provenance transcript that records the actual source paths used. Before immutable copy, regenerate or supplement the staged evidence with a checked packaging transcript/script that records copies from only `build/usb-mode-selector-v144-files-exit/` and `build/fiiox5-bootloader-v144-files-exit-b/` and explicitly rejects the excluded directory.

- **Note — review-history command:** `reviews/postbuild-review.md:100-103` records a verifier command without `--selector-build`; that exact command omits selector-specific checks. This does not create a second blocker because staged `verify-port.log` contains those checks and the corrected independent command with `--selector-build` passed.
- **Note — tooling configuration:** the reviewer runtime advertised unavailable `intercom`; no supervisor-dependent or tool-dependent action was claimed.

## Commands checked

- `(cd <TEMP_PATH> && sha256sum -c SHA256SUMS)`
- manifest/hash set comparisons and file-type/name scans
- `cmp` against intended app and `-b` bootloader origins, current source, immutable v142 recorder, and same-day controls
- independent SHA-256 enumeration of 615 application and 126 bootloader objects
- ZIP extraction, embedded-image comparison, entry/codec counts
- `python3 x5-research/test_v144_files_exit.py`
- `python3 x5-research/test_v142_files_ack.py`
- `verify-port.py` with app, selector, and checked bootloader arguments
- `mipsel-elf-readelf`, `mipsel-elf-nm`, exact NAND/diagnostic symbol scans
- normal and checked-bootloader `make -q`
- `git diff --cached --name-only` (empty)

The stage and production artifact directories were not modified.
