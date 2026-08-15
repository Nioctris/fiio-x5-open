# Reviewed compiled examples

These are selected Rockbox outputs from the source and immutable research
artifacts in this repository. They are examples for RAM transport or for the
specific reviewed SD factory bundle; they are not a permanent firmware
installation and they do not contain FiiO stock firmware.

| File family | Use | Status |
|---|---|---|
| `rockbox-v116.*` | normal Dev/audio RAM candidate | live audio baseline; line-out unqualified |
| `rockbox-v121.*` | UAC2/16-bit RAM candidate | 48 kHz path accepted; other rates unqualified |
| `rockbox-v125.*` | sequential double-rate RAM candidate | live zero-error evidence; final listening verdict pending |
| `rockbox-v127.*` | direct S24/48 kHz RAM candidate | S24 transport accepted; bit-perfect unproven |
| `rockbox-v142-files-ack.*` | recorder-initialized Files/Dev candidate | narrowly live-accepted |
| `sd-factory-v5/factory.x5` | autonomous stock-X-Boot SD wrapper | one cold run accepted |
| `nand-read/nand-read.bin` | bounded NAND data-page reader | read-only helper; not a full backup |
| `recovery/ddr-hwstub-stage1-v4.bin` | volatile ROM→hwstub stage | pinned recovery input |

`rockbox-*.zip` contains the `.rockbox` runtime tree. `rockbox-*.x5` is a
RAM-transport payload and must only be used with the matching reviewed host
procedure and recovery stub. It is not interchangeable with `factory.x5`.
The SD procedure uses only the exact `sd-factory-v5/factory.x5` file.

The files are intentionally limited to candidates with documented source,
package, verifier, ABI and no-NAND-mutation checks. Offline-only or rejected
candidates are not presented as launchable examples. The NAND helper is a
separate pinned read-only data-page reader; it omits OOB/ECC/bad-block handling
and must not be treated as a restoration image. Hashes are in `SHA256SUMS` and
the detailed contracts are in `docs/evidence/` and
`x5-research/BUILD_STATUS.md`.

## License and safety

Rockbox source and codecs retain their upstream notices; review the applicable
GPL, codec and third-party asset terms before redistribution or modification.
The compiled files are provided for research, without a stability or safety
warranty. Do not flash NAND, run a stock updater, format a card, or substitute
an arbitrary `.x5`/`.fw` file. Follow `docs/TRY_SD_FACTORY.md` for the
read-only-first SD trial, and `docs/DUMP_NAND_READONLY.md` for the bounded
read-only NAND procedure. Preserve the ROM recovery route.
