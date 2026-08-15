# v144 snapshot scope

This package snapshots the complete v144 application and checked bootloader
binaries, exact build/verifier/audit logs, the effective-v142-to-v144 production
patch, same-day object comparison, compiled object disassembly, focused test
transcripts, relevant source/test/verifier files, and independent review history.

The linked target change is confined to `apps/gui/usb_screen.o`; the new inline
header is compiled into that object. `apps/fiiox5_usb_ui.c` is included only to
attest the byte-identical v142 recorder ACK contract. Host tests, verifier and
documentation are not linked target code.

The snapshot intentionally excludes the entire unrelated dirty working tree,
all prior immutable artifact payloads, the erroneously normal-configured
`build/fiiox5-bootloader-v144-files-exit/`, temporary control-build objects,
factory bundles, recovery payload copies and hardware/live output.

`SHA256SUMS` covers every file except itself, including `FILES.txt`.
`FILES.txt` lists every package file, including itself and `SHA256SUMS`.
