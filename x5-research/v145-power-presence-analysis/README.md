# v145 AXP192 power-presence analysis

Date: 2026-07-25

Status: source, post-build, corrective package and final manifest gates passed.
The exact immutable 58-file/57-hash package is
`artifacts/usb-mode-selector-v145-power-presence/`. v145 has never been
launched and is not hardware-authorized or live-accepted.

## Build paths

- application: `build/usb-mode-selector-v145-power-presence/`;
- checked bootloader: `build/fiiox5-bootloader-v145-power-presence-b/`.

## Exact outputs

- `rockbox.elf`: `5821b06f0f605e7444a9c01af2f40eb895bac2f615cff36ebcf85ac436f83a2b`;
- `rockbox.x5`: `a7589f62d2b855d4f44027fa9420001ab4f88a982bba59d45a8ef410e078dc30`;
- `rockbox.zip`: `8ec9e3036a4ffcbeeeb3801c05d051dded34534b4fa3b7373e223324d97a42cf`;
- `bootloader.elf`: `54310eb8aa7c6349d5a8c6c8c2c63d81f94ea6ffe06938d317215f9076f1259d`;
- `bootloader.bin`: `cd74e4cc3c028527b2669d40ac539007c17fb117c6f3796b9f047909b0c360d0`.

The standalone and ZIP-embedded `rockbox.x5` are byte-identical.

## Result

v145 reuses the existing serialized AXP192 register `0x00` read. It adds no
PMIC transaction and does not alter the charger flags returned by
`power_input_status()`. Read errors and every unqualified successful pattern
are retained as UNKNOWN; only exact successful `0x00`/`0x01` are ABSENT; bit 7
or bit 5 is PRESENT.

The application comparison has 615 common objects and exactly two differences:
`power-fiio_x5.o` and `debug-fiio_x5.o`. The checked bootloader comparison has
126 common objects and zero differences. Full verifier, focused tests,
ELF/ABI/undefined/NAND checks, warnings review and ZIP audit pass.

v145 inherits v144's offline-only Files-exit source unchanged. It does not
accept that behavior; v142 remains the live Files baseline. No `usb_detect()`,
backlight, idle timer, shutdown, storage or NAND behavior changes in v145.

See `PLAN.md`, `primary-evidence.md`, `source-review.md`,
`postbuild-review.md`, `final-package-gate.md` and `artifact-copy-audit.log`.
Any later live run remains a separate authorization gate.
