# usb-mode-selector-v100

RAM-only candidate; no NAND write/erase/program/flash path.

Changes from v98:

- retains v99 root-aware Dev sync (`/` for the root-contents volume);
- if `.rockbox` is absent after startup, forces Dev regardless of saved mode,
  guaranteeing a first-install path for codecs/resources;
- retains v98 deferred saved-mode application and all v97 SD fixes.

Offline verifier: `PORT VERIFICATION PASSED`; entry `0x80004000`; MIPS
soft-float; no undefined or NAND mutation symbols.

Live acceptance: create `.rockbox`, sync the v100 resource package through Dev,
verify WAV/MP3 codecs, then test local playback. Files transport remains a
separate open issue until SCSI capacity succeeds.

## Hashes

```text
a47bb7800c92d72823b7fda56cd1a9da66884e0b78b723222f02acba2efdd878  rockbox.elf
87bfd0a0b2502ad2b07b9b3a23d3cc98b28034258b9430661283fb73c1b15439  rockbox.x5
39c43701560f6c888ab35dc3181fd57087fbac880616a00503d16796ca4b74d3  rockbox.zip
```
