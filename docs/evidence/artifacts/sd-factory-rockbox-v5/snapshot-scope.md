# Snapshot scope

`source/` contains every authored input for the v5 loader and bundle:
`factory-loader.c`, `build_bundle.py`, `verify_bundle.py`, `linker.ld`, and
`Makefile`.

The executable integration delta relative to v4 is the v142 payload size/hash.
Two source comments were corrected without changing compiled output. The exact
source delta and compiled delta are preserved separately.

The package contains loader ELF/bin/disassembly/map, decoded and encoded bundles,
all final test/audit logs, and independent source/oracle/package reviews. It does
not contain TF1 contents, music, a NAND updater, a factory cold-run result, or a
mutable build tree.

The v142 and recovery input binaries are referenced by exact immutable/audited
size/hash in `DEPENDENCIES.txt` and independently rechecked in package audits;
their exact bytes are embedded in `factory-bundle.dec.bin` and verified by
`verify_bundle.py`.
