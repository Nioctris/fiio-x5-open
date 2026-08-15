# v144 Files local-exit analysis

Date: 2026-07-25

Status: implementation, offline verification and final package gates passed.
The exact 42-file/41-hash package is immutable at
`artifacts/usb-mode-selector-v144-files-exit/`. It has never been launched;
no hardware or storage operation is authorized.

The accepted v142 Files screen can reach exclusive storage correctly, but its
input loop follows the saved generic USB-HID setting even though the X5 Files
profile does not expose HID. Raw center/Back events can therefore be translated
or discarded before the selector-specific exit predicate sees them. The only
existing raw exit predicate also recognizes center release, not physical Back.

v144 is limited to making Files consume raw local input and accepting exact Back
or center releases while preserving the existing asynchronous switch to
Charging and the full v142 counted-ACK/storage-release path. v143 remains
reserved for Dev root mkdir/upload and is not part of this work.

Verified build origins:

- application: `build/usb-mode-selector-v144-files-exit/`;
- checked bootloader: `build/fiiox5-bootloader-v144-files-exit-b/`.

The earlier `build/fiiox5-bootloader-v144-files-exit/` used the unsupported
`--type=boot` spelling, selected a normal application build, and is explicitly
excluded from all bootloader/package evidence.

The focused v144 predicate/interleaving test, v142 recorder regression, full
port verifier, ELF/ABI/undefined/NAND audits and build-cleanliness checks pass.
A same-day reconstructed v142 control has all 615 application objects in common;
only `apps/gui/usb_screen.o` differs. All 126 checked bootloader objects are
identical. Final application ELF/X5/ZIP hashes are
`305efb19883eeca09b79fdafcc8bf69bd12e990eeb87ee11b50e32d681c0578a` /
`18d76c83cf3ad2a8d89e99542b740440afddf97ee495598aed0ce1b6e71f7b18` /
`87636779758973f1346abc3ea4039565868cd05ed01e528c6e5ebb87b6303029`.
Checked bootloader ELF/bin hashes are
`54310eb8aa7c6349d5a8c6c8c2c63d81f94ea6ffe06938d317215f9076f1259d` /
`cd74e4cc3c028527b2669d40ac539007c17fb117c6f3796b9f047909b0c360d0`.

See `PLAN.md`, `source-review.md`, `source-rereview.md`,
`postbuild-review.md`, `package-review.md`, `package-rereview.md`,
`final-package-gate.md` and `artifact-copy-audit.log` for ordering, test,
provenance, manifest and immutable-copy evidence.
