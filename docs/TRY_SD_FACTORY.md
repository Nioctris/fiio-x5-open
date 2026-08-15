# Trying the SD factory payload

This procedure is for the exact, reviewed `factory.x5` bundle described by
`x5-research/sd-factory-rockbox-v5-live/README.md`. It is not a procedure for
`x5.fw`, `sys.bin`, a NAND image, or an arbitrary renamed Rockbox binary.
Those stock update paths can modify persistent storage and are deliberately not
part of this procedure.

## Before starting

- Confirm that the payload's SHA-256 matches the published checksum.
- Use TF1 only. Remove TF2 and keep it physically absent for the first run.
- Preserve the stock card contents and keep a separate backup.
- Do not run this with an unreviewed `factory.x5`, `rockbox.x5`, `.fw`, or
  other binary.
- The accepted evidence covers one read-only launch. Playback, recording,
  writes, repeated cold launches, TF2, and long soak are not established.

## Launch

1. Copy the exact `factory.x5` to the root of TF1. Do not rename it and do not
   copy it as `x5.fw` or `sys.bin`.
2. Safely unmount/eject TF1 and insert it in the player with TF2 absent.
3. Fully power the player off and disconnect USB.
4. Hold the upper-left **Shortcuts** key while applying power/connecting USB.
   Stock X-Boot should load the root `factory.x5` without a host upload.
5. On the first run, perform only the read-only Files/Dev capacity, FAT32
   sector-zero, and mount checks documented in the live README.
6. Request the documented protected `hwstub` recovery promptly. Verify the
   expected `fee1:dead` identity before doing anything else.

## Returning to stock

After recovery, detach USB, remove TF1, fully power off, and boot normally
without a card or a held key. The accepted run reached the normal stock UI
(`stock pornit`). If the expected identity or recovery path is absent, stop;
do not try a stock updater or write/erase helper.

## Safety boundary

The factory bundle is intended to execute the Rockbox transport in RAM and to
leave NAND untouched. Copying a file to TF1 is a removable-card write, but no
NAND program, erase, format, or permanent firmware installation is part of
this procedure. A missing USB identity is not evidence about the card; recover
through the ROM path and inspect the trace instead.
