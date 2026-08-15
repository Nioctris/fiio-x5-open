# Bounded read-only NAND capture through hwstub

This is a **read-only page capture**, not a full NAND backup or restoration
image. The included helper reads data pages only; it omits OOB, bad-block
reconstruction and complete ECC handling. It is suitable for reproducing the
1 MiB X-Boot research capture, not for restoring a player.

## Safety boundary

- Use a stock-preserving, RAM-only hwstub path. Do not run a stock updater.
- Do not use `write32`, `write16`, `write8`, `stub-load-run`, `x5.fw`, `sys.bin`,
  or any program/erase/format helper for this procedure.
- The helper is pinned by SHA-256 and contains only NAND read commands (`0x00`
  and `0x30`). It saves/restores the temporary GPIO, clock and NAND-controller
  state. The host command writes the helper and parameters only into volatile
  TCSM/RAM before executing it; it does not program NAND.
- Keep TF1/TF2 out of the experiment, and stop if the USB identity or hwstub
  descriptor is unexpected.
- Do not expand this into an entire-chip scan without a separately reviewed
  reader that handles OOB, bad blocks and ECC.

The pinned files are:

```text
release/nand-read/nand-read.bin
  23b71bc4507052763fb1ac9b2cbd70c40a30468c66bdc41d4ee05939890b158b
release/recovery/ddr-hwstub-stage1-v4.bin
  bf37699aa81b9b40df5610cc2dd1818908213f5970a461595d6793e99bc0e372
```

## Start the volatile hwstub

Use a native Linux/libusb host with the USB device directly visible to
`lsusb`. Put the player into the confirmed USB ROM state with the lower-left
button held while
resetting/connecting USB. Confirm `601a:4760`, then run:

```sh
sudo python3 x5-research/jzboot.py probe-rom
sudo python3 x5-research/jzboot.py run-stage1 \
  release/recovery/ddr-hwstub-stage1-v4.bin \
  --address 0x80000000 --entry 0x800000a0 --wait-stub 0
```

Reattach the newly enumerated `fee1:dead` device to the host and verify it:

```sh
sudo python3 x5-research/jzboot.py stub-info
```

The expected descriptor is hwstub protocol 4.3 and JZ4760B. If it is not
exactly that, stop and recover through the ROM path.

## Capture the nominal X-Boot region twice

The known stock IPL reads nominal X-Boot pages `0x400..0x5ff`. The following
bounded commands read 512 pages of 2,048 data bytes each, once per output file:

```sh
sha256sum release/nand-read/nand-read.bin
sudo python3 x5-research/jzboot.py dump-nand-pages \
  release/nand-read/nand-read.bin \
  xboot-pages-0400-05ff-pass1.bin \
  --start-page 0x400 --count 0x200 --page-size 0x800
sudo python3 x5-research/jzboot.py dump-nand-pages \
  release/nand-read/nand-read.bin \
  xboot-pages-0400-05ff-pass2.bin \
  --start-page 0x400 --count 0x200 --page-size 0x800
cmp xboot-pages-0400-05ff-pass1.bin xboot-pages-0400-05ff-pass2.bin
sha256sum xboot-pages-0400-05ff-pass1.bin xboot-pages-0400-05ff-pass2.bin
```

A matching pair is useful evidence that the bounded read was repeatable. Keep
both files and their hashes with the capture. Do not publish a raw capture
until its strings, metadata and redistribution status have been reviewed; a
NAND read can contain vendor code or device-specific data.

## Finish

Disconnect USB, fully power off, and boot normally without experimental media
to clear the volatile hwstub. If the player does not return to the expected
stock path, stop; do not try an updater or a NAND write/erase helper. The
existing `x5-research/nand-dumps/` files are historical captures and are not a
claim that this procedure makes a complete backup.
