# FiiO X5 Rockbox port — public source release

This repository contains the source, reproducible research method, and a
small reviewed set of compiled examples for a Rockbox port targeting the FiiO
X5 (JZ4760B). It is not a stock-firmware replacement or a permanent
installation bundle.

## Included

- Rockbox source, build system, target configuration, and the X5 port;
- host-side diagnostic, transport, verification, and focused-test scripts;
- build instructions and hardware methodology;
- selected research summaries, build records, reviews, hashes, live logs, and
  the reviewed SD-factory trial and bounded NAND read-only procedures
  (`docs/TRY_SD_FACTORY.md`, `docs/DUMP_NAND_READONLY.md`) after removal of
  workstation, network, USB-host, storage, and one-time-token
  identifiers.

`<LOCAL_PATH>`, `<WINDOWS_PATH>`, `<WSL_PATH>`, `<USBIPD_PATH>`, `<TEMP_PATH>`,
`<BLOCK_DEVICE>`, `<BUSID>`, `<GUID>`, `<IP>`, `<HOST_NAME>`, `<USB_INSTANCE>`,
`<HOST_MOUNT>`, `<DISK_SERIAL>`, `<USB_BUS>`, `<USB_DEVICE>`, `<SERIAL>`,
`<MACHINE_ID>`, and `<TOKEN>` are deliberate redaction markers in retained
evidence.

## Deliberately excluded

The public tree does not contain:

- `.pi/`, `.pi-subagents/`, transcripts, agent sessions, or runtime metadata;
- generated build trees, source snapshots, and unreviewed hardware-launchable
  `.x5`, ELF, ZIP, and raw binary payloads from the private research archive;
  the selected, reviewed examples under `release/` are the explicit exception;
- stock FiiO firmware, extracted stock UI/assets, NAND/X-Boot captures, card
  images, or device-specific dumps;
- downloaded datasheets/PDFs, package archives, bundled toolchains, or vendor
  archives whose redistribution rights were not established; the pinned
  read-only helper and volatile recovery stage under `release/` are the narrow
  reviewed exceptions;
- one-time experimental ARM/GO tokens and their token files;
- destructive card-format/NAND-probe helpers that are unsafe to publish
  without a separately reviewed safety wrapper.

The omitted material remains in the private research archive and is not needed
for a clean-room source build. Hashes and conclusions are retained where they
are useful and non-identifying. The selected compiled examples under `release/`
have reviewed provenance, hashes, embedded-path checks, and hardware contracts;
future binaries require the same review. An arbitrary binary must not be
substituted for the reviewed SD-factory bundle.

## Safety

Do not flash NAND, erase storage, format a card, or launch an experimental
payload on hardware solely from this repository. Preserve the stock recovery
path, use RAM-only experiments, and review every hardware command first.
Never run a destructive storage helper against an unspecified device node.

The historical live evidence is observational research, not a guarantee of
support, stability, safety, or bit-perfect audio. Reproduce only with a
verified recovery path and an explicitly reviewed candidate.

## Build outline

Use the verified Rockbox MIPS toolchain externally and keep generated output
outside the source tree:

```sh
export PATH=/opt/rockbox-toolchain/bin:$PATH
./tools/configure --target=fiiox5 --type=normal
make -j"$(nproc)"
```

See `x5-research/BUILD.md`, `x5-research/LIVE_BRINGUP.md`, and
`x5-research/verify-port.py` for the offline gates. The public evidence and selected release metadata are sanitized. The source
includes host tools that can attach USB, upload RAM payloads, switch modes, and
write removable storage;
these commands are not invoked automatically by a build, but they are not
safe to run blindly. No NAND program/erase operation is intended by this
release. Review every hardware command and preserve the stock recovery path.

## Provenance and licensing

Rockbox source files retain their upstream notices. Review the applicable
Rockbox, codec, documentation, and third-party asset licenses before creating
binary releases or redistributing vendor material. This repository publishes source, methodology, and selected compiled
research examples; it does not grant rights to omitted stock or vendor content.
