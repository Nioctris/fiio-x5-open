# v144 Files local-exit plan

Date: 2026-07-25

## Baseline and scope

Use the accepted v142 source behavior as the baseline. Keep v143 reserved for
the separate Dev top-level mkdir/upload defect. Change only the local input
path of the exclusive Files screen:

- Files must read raw X5 buttons even when the saved generic USB-HID setting is
  enabled, because the Files profile does not expose the HID class;
- an exact release of either physical Back or center Select requests one switch
  to Charging;
- press, repeat, button combinations, wheel and unrelated controls do not exit;
- the existing USB manager remains solely responsible for detach, counted ACK
  completion, exclusive-storage release/remount and the real disconnect
  broadcast.

The existing destination and persistence behavior is retained: the successful
exit selects Charging in `global_settings.usb_mode`, and `settings_save()` runs
only after `handle_usb_events()` receives the real `SYS_USB_DISCONNECTED`.
This may write the Rockbox settings file after storage has been remounted and
must be declared in any live contract. It is not part of v142's read-only live
claim.

Do not change recorder lifecycle, USB descriptors/PIDs, BOT/SCSI, storage or
filesystem drivers, Dev upload, audio, LCD/backlight, power management, DMAC,
PLL/MCLK/BCLK/OSS, factory loading or NAND code.

## Required ordering

1. `gui_usb_screen_run()` sends its exact sequence ACK before drawing/reading
   buttons, unchanged from v142.
2. Files consumes local raw button events independently of `usb_hid` and HID
   keypad mode.
3. Back-release or Select-release latches at most one Charging transition.
4. The loop does not return until the real USB manager disconnect broadcast.
5. No extra ACK, fabricated disconnect, direct storage mount/unmount or direct
   class teardown is allowed.
6. v142's recorder closes/releases storage, sends its own exact ACK and waits
   for the same real disconnect, unchanged.

## Offline gates

- focused compiled predicate test covering raw press/repeat/release and
  unrelated/system values;
- structural ordering test for raw input, one-shot mode request, ACK-before-loop
  and save-after-real-disconnect;
- lifecycle model for exit before and after the recorder's final ACK;
- rerun the v142 recorder Files-ACK test;
- clean normal and bootloader builds in new versioned directories;
- full `verify-port.py`, ZIP/image equality, entry/ABI/undefined/NAND audits;
- compare all linked objects with final v142 and require only
  `apps/gui/usb_screen.o` to differ;
- independent source and package review before an immutable artifact.

## Live gate (not authorized by this plan)

RAM-only with full parked-recovery and upload/readback checks. Enter idle Files
only after healthy TF1 and exact `exclusive_requested=1`,
`exclusive_enabled=1`, `acks_remaining=0`. Test Back and center in separate
launches or explicitly controlled entries. Each must cause a clean Files detach
through the normal USB manager, reach Charging, permit a deliberate Dev switch,
and restore exact TF1 capacity/FAT32 sector0/mount. Record the expected settings
write and verify filesystem integrity. End with an exact all-12,692-byte
recovery comparison.

No hardware launch, card write, factory bundle, `sdprobe`, NAND operation or
power-management experiment is authorized by this plan.
