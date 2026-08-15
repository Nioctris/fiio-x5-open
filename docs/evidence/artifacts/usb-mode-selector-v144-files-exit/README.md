# USB mode selector v144-files-exit — raw Back/center exit from Files

Date: 2026-07-25

Status: **offline-verified, immutably packaged and never launched**. No hardware,
TF1 or NAND operation was performed while creating this package. Packaging does
not authorize a RAM launch, factory bundle or cold boot.

## Baseline and single change

v144 uses the accepted v142 recorder/exclusive-storage behavior as its baseline.
v143 remains reserved and unbuilt for the separate Dev top-level mkdir/upload
defect.

The X5 Files profile does not expose the USB HID class, but the generic USB
screen previously followed the saved `usb_hid` setting and translated/discarded
local buttons. Its raw selector predicate also recognized only center release.
v144 changes only the Files screen input path:

- consume raw X5 button events regardless of the saved generic HID setting;
- accept only exact `BUTTON_BACK|BUTTON_REL` or
  `BUTTON_SELECT|BUTTON_REL`;
- latch one existing asynchronous switch to Charging;
- show `BACK/CENTER: MODES` on the Files screen.

Presses, repeats, wheel events, combinations and system events do not request an
exit. The UI exact ACK remains before the input loop. Recorder close/finalize,
its exact ACK and disconnect wait remain byte-identical to v142. USB detach,
exclusive-storage release/remount and the real disconnect broadcast remain
owned by the USB manager; v144 adds no direct ACK, disconnect, mount or teardown.

The inherited behavior persists Charging only after the real disconnect returns
from the loop. A future live exit may therefore write Rockbox settings after
remount and cannot inherit v142's read-only claim without qualification.

## Offline verification

Verified origins:

- application: `build/usb-mode-selector-v144-files-exit/`;
- checked bootloader: `build/fiiox5-bootloader-v144-files-exit-b/`.

An earlier directory, `build/fiiox5-bootloader-v144-files-exit/`, used the
unsupported `--type=boot` spelling and selected a normal application build. It
is excluded completely; no file from it is in this package. Because that wrong
normal build is byte-identical to the intended normal origin, procedural
provenance is recorded explicitly in `copy-source-transcript.txt`: the final
stage binaries/logs were recopied from the canonical normal and `--type=b`
paths, followed by source/stage inode, byte and hash checks.

Passed:

- compiled predicate vectors using button/system constants read from repository
  headers;
- four queue-order models: recorder ACK before mode handling, between mode and
  teardown, after teardown, and after Charging reconnect;
- v142 recorder Files-ACK regression;
- full `verify-port.py` (`PORT VERIFICATION PASSED`);
- a same-day reconstructed v142 control: 615/615 app objects common and only
  `apps/gui/usb_screen.o` differs; 126/126 bootloader objects identical;
- ELF entry `0x80004000`, MIPS32/o32 soft-float, no undefined symbols;
- no NAND write/erase/program/flash or PLL/MCLK/BCLK/OSS24/direct24/DMAC
  diagnostic symbol;
- ZIP embeds the exact standalone X5 image and expected 39 codecs;
- final normal and bootloader `make -q` clean;
- independent corrective source review and post-build packaging review.

The normal build has the same six inherited unused-function warnings as v142.
The checked bootloader has those plus inherited `wheel_sample`. No new warning
belongs to the Files exit change.

## Hashes and sizes

```text
305efb19883eeca09b79fdafcc8bf69bd12e990eeb87ee11b50e32d681c0578a  rockbox.elf     1,380,324 bytes
18d76c83cf3ad2a8d89e99542b740440afddf97ee495598aed0ce1b6e71f7b18  rockbox.x5      1,145,396 bytes
87636779758973f1346abc3ea4039565868cd05ed01e528c6e5ebb87b6303029  rockbox.zip     3,061,204 bytes
54310eb8aa7c6349d5a8c6c8c2c63d81f94ea6ffe06938d317215f9076f1259d  bootloader.elf    160,668 bytes
cd74e4cc3c028527b2669d40ac539007c17fb117c6f3796b9f047909b0c360d0  bootloader.bin    130,120 bytes
```

`bootloader.bin` is an audited build dependency only. It is not a USB-ROM stage
and must never be written to NAND or launched as the v144 application.

## RAM-only live contract — not authorized by this package

A later explicit authorization must require full parked-recovery precheck and
full v144 upload/readback. Enter idle Files only after healthy TF1 and exact
`exclusive_requested=1`, `exclusive_enabled=1`, `acks_remaining=0`. Test Back
and center separately. Each must detach Files through the real USB manager,
reach Charging, then allow a deliberate Dev transition with exact TF1
capacity/FAT32 sector0/mount restored. Record the expected settings persistence,
verify filesystem integrity, and end with an exact all-12,692-byte recovery
comparison.

Stop on a missing ACK, zero LUN, unexpected extra write, remount failure,
wrong identity, lost UI/USB or recovery mismatch. Active recording, playback,
TF2, Files writes and soak remain outside the first gate.

## Explicit exclusions

- no v143 Dev mkdir/upload fix;
- no backlight, brightness, idle-power, VBUS-detection or auto-shutdown change;
- no factory bundle or replacement of immutable factory v5;
- no NAND read/write/erase/program/flash, formatting, raw FAT mutation,
  `sdprobe`, `fast-on`, 192-kHz stream or DMAC experiment;
- no live acceptance, standalone robustness or user-visible working claim.
