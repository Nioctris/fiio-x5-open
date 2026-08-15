# X5 SD factory hwstub v1

Date: 2026-07-20

Status: **accepted live as the bounded stock factory RAM-branch proof**.

## Purpose

This is the first bounded validation of the stock X5 RAM-only factory branch.
It must only prove that X-Boot reads `factory.x5` from a disposable SD card,
decodes it at `0x80001000`, executes it, and enumerates the audited Rockbox
hwstub as `fee1:dead`. It does not launch Rockbox and it does not install
anything.

## Payload

`factory.x5` is byte-identical to the existing Rockbox JZ4760B
`factory.x1` scrambled image. The filename is the exact X5 filename recovered
from the stock X-Boot image. The encoded file is 12,692 bytes:

```text
433668bd2cb2620ac3925b01b7c5d0c0b4c39e8a1483862ec87ec22e1eceb859  factory.x5
```

Applying `x5-research/sysbin.py decode` produces the complete audited hwstub
byte-for-byte:

```text
e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5  decoded hwstub
```

The hwstub is position-independent and is the same binary already validated
through USB ROM. It relocates to TCSM and exposes hwstub protocol 4.3. It does
not initialize, program, erase or format NAND.

## Stock X-Boot evidence

A read-only double extraction of physical NAND data pages `0x400..0x5ff`
produced two identical 1 MiB images, SHA-256:

```text
40b67b4d30926e952d49eb3a61810097721c4ded60bff2ebc709bb37e5003454
```

At X-Boot base `0x82000000`, the factory branch:

- references `factory.x5` at `0x8201ad98`;
- opens it at `0x82012544..0x82012558`;
- obtains its length and reads it to `0x80001000` at
  `0x82012748..0x82012770`;
- applies the same repeating prime-XOR transform in place at
  `0x82012788..0x820127e8`;
- calls the decoded entry at `0x80001000` with `jalr` at `0x82012810`.

This factory path is attempted before opening `x5.fw`. The persistent updater
and its visible NAND erase strings are separate fallback logic.

Evidence is in `x5-research/nand-dumps/xboot-2026-07-20/` and summarized in
`x5-research/SD_TEMP_BOOT.md`.

## Mandatory SD preparation

Use a separate disposable FAT32 card, not the music card and not a card whose
contents matter.

The root directory must contain exactly the payload needed for this test:

```text
/factory.x5
```

It must **not** contain any of:

```text
/x5.fw
/sys.bin
/factory.x1
/x3ii.bin
```

After copying, safely eject the card, reinsert it in the host, and verify the
complete `factory.x5` SHA-256 against `SHA256SUMS`. Do not use an official or
modified `x5.fw` in this experiment.

## Card-preparation attempt

A first attempt to copy through v116 Dev sync was rejected before data transfer:
`fs-put factory.x5`, `<microSD0>/factory.x5`, and
`/<microSD0>/factory.x5` each returned `ERR fs-put errno=22`. Read-only
`fs-stat` confirmed both `/factory.x5` and `/x5.fw` were absent before the
attempt. This is the known dual-volume root-creation limitation; the card was
not modified. Preparation therefore requires removing the disposable TF1 card
and copying/verifying it directly in a host card reader.

## First live contract

1. Start with the player powered off. Power-off removes the current RAM-only
   v116 and parked recovery stub; NAND remains unchanged.
2. Remove both normal/music cards.
3. Insert only the disposable test card in TF1, the stock update slot.
4. Connect USB to a host capable of observing `fee1:dead`.
5. Hold the upper-left Shortcuts key while powering/connecting, using the
   already confirmed `Waiting SDCard` recovery gesture.
6. Require `fee1:dead` and hwstub protocol 4.3/JZ4760B. Do not issue any NAND
   helper or generic MMIO write.
7. If `fee1:dead` does not appear **and no update/erase/progress state is
   visible**, power off. If any real updater/progress state appears, do not
   interrupt it; leave power connected and stop for diagnosis. The prior
   host-side root-directory verification is mandatory precisely to prevent
   this fallback. Do not add `x5.fw`, rename other files, or repeat with the
   music card.
8. Remove the disposable card before restoring the normal USB-ROM -> v116
   RAM-only chain.

## Acceptance and rejection

Accept only if:

- USB becomes `fee1:dead`;
- hwstub reports protocol 4.3, target JZ4760B revision B;
- no update progress or reboot into stock occurs;
- subsequent normal stock boot still succeeds after removing the card.

Reject the candidate if the display enters an update/erase/progress state
rather than transferring to hwstub, but never interrupt an actual updater by
removing power. Keep power connected and stop issuing actions for diagnosis;
this card contract is designed to prevent that path by omitting `x5.fw`.

## Live result

The disposable `TF1` FAT32 card was prepared directly in a Windows reader.
The payload's exact size/hash and absence of every prohibited root name were
verified before and after safe eject/reinsert.

With the player cold/off, TF1 inserted and TF2 empty, holding upper-left/
Shortcuts while inserting USB produced `fee1:dead` directly. Read-only
`stub-info` reported protocol 4.3, target JZ4760B revision B and the expected
TCSM layout. No USB-ROM host loader, generic MMIO command, NAND helper or NAND
access was used. After WSL detach, physical power-off and removal of TF1, the
user confirmed a normal stock boot.

All acceptance criteria passed; NAND remained untouched.

## Remaining step toward autonomous Rockbox

The separate `sd-factory-rockbox-v1` stage subsequently proved full factory
boot and exact protected recovery, but TF1 did not mount after X-Boot handed
off. Therefore the stock RAM branch is accepted while usable standalone
Rockbox still needs a new bounded card/controller-state reset candidate.
