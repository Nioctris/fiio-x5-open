# v145 snapshot scope

This package snapshots complete v145 application and checked-bootloader
binaries, exact build/test/verifier/audit logs, the effective-v144-to-v145 patch,
compiled object comparisons and disassembly, the relevant production/host
sources, primary-register evidence, and independent review history.

The linked application change is confined to
`power-fiio_x5.o` and `debug-fiio_x5.o`. The new inline classifier/record header
is compiled into the power object. All 126 checked bootloader objects are
byte-identical to v144. Inherited v144 Files sources and the three exact button/
queue headers consumed by its focused test are included only to attest that they
remain unchanged; they are still offline-only and not live-accepted. The exact
modified JZ4760 I2C backend is included as the direct register-read dependency.
Host tests, verifier and documentation are not linked target code.

The snapshot intentionally excludes the unrelated dirty working tree, all prior
immutable artifact payloads, temporary baseline source copies, recovery payload
copies, primary-reference PDFs, factory bundles, card content and every
hardware/live output.

`SHA256SUMS` covers every file except itself, including `FILES.txt`.
`FILES.txt` lists every package file, including itself and `SHA256SUMS`.
