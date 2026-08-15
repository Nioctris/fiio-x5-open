# v125 effective-baseline reconstruction

Date: 2026-07-24

The working tree initially carried v129/v140-derived configuration and dormant
later diagnostics. Building it after only the Files edit would have produced an
unsafe mixed baseline. Before v142, the effective v125 baseline was restored:

- `firmware/export/config/fiiox5.h` is byte-identical to the immutable v125
  snapshot;
- `firmware/usbstack/usb_audio.c` and
  `firmware/usbstack/usb_audio_microframe.h` are byte-identical to v125;
- `apps/fiiox5_usb_ui.c` inherits the immutable v119 source used by the later
  recorder-enabled builds;
- `debug-fiio_x5.c` is restored to the immutable v122 state inherited by v125;
- `system-jz4760.c` retains the pre-v129 port state and excludes the later
  unguarded bounded-PLL helper;
- v125 host files are restored from immutable v124/v125 snapshots.

A clean temporary normal build was created at
`<TEMP_PATH>`. It had 615 object files. Its
normal image size matched immutable v125 at 1,145,172 bytes. All relevant
behavior objects, including `apps/fiiox5_usb_ui.o`, `debug-fiio_x5.o`,
`usb_audio.o`, `system-jz4760.o`, PCM, USB, storage and LCD objects, matched the
immutable v125 build. The final full comparison against v142 is preserved as
`v125-object-equivalence.txt`: all 615 object paths are common and only
`apps/fiiox5_usb_ui.o` differs.

The v142 final ELF also contains no direct24/PLL172/MCLK/BCLK/OSS24/DMAC
experimental symbol. This establishes effective compiled behavior, not source
cleanliness of unrelated dormant files; future builds must repeat the same
object and final-symbol gates.
