# Changelog

Changes of this fork, newest first. The base is v142 of the original repository;
its later versions v143-v145 are not included, except where noted. All versions
run from RAM. "Tested" means tested on a player.

## v142zoom - 2026-12-22, tested

- New layout of the DAC screen, in the style of the X5 Dark theme and with its
  fonts: the title no longer overlaps the meters and scrolls if it is long,
  figures stand in two columns, and texts follow the chosen language. The LCD
  update counter is gone.
- The level meters move with every scan of the panel, up to 62 times a second
  instead of 20. They have 50 segments of 1 dB with a colour gradient, and a mark
  that holds the peak for 0.7 s. All that changes goes out in one update.
- The meters zoom in on the music: when its level changes little, that part of
  the scale (at least 12 dB) fills the whole width; with more than 32 dB between
  quiet and loud all 50 dB are shown. The ends are labelled in dB and the colours
  keep telling the real level. "Level Meter Scale" in the menu turns it off.
- Holding the center button on that screen opens a menu with everything that
  concerns the DAC: recording, sound settings, Pure DAC, USB speed, charging,
  input current and USB mode. A new USB speed takes effect on leaving the menu:
  the player reconnects by itself.
- The simulator can show that screen with a pretended host: start it with
  `X5_USB_DEMO=play`, or another scene from `apps/fiiox5_usb_sim.h`.

## v142brk - 2026-12-22, tested

- The DAC screen counts pauses of the stream apart from lost audio: `LOST` is
  for packets missing while the buffer still had audio, `BREAKS` for the times
  the host sent nothing until the buffer was empty. One pause at full speed used
  to add two to LOST. Tested on a player: changing tracks in USB Audio Player
  PRO adds one to BREAKS and nothing to LOST.

## v142auto - 2026-12-22, tested

- The setting "usb dac full speed" became "usb dac speed": auto (default), high
  or full. Auto starts at high speed; after four bus resets in a row without a
  request from the host the player disconnects for 250 ms and comes back at
  full speed. Entering USB DAC mode again offers high speed again.
- A control transfer that the host ends early no longer blocks the control
  endpoint. The core waited for a completion that never came and answered
  nothing until the next bus reset. The same happened after a control write
  that is too long.
- Holding Power together with Shortcuts reboots instead of powering off. With
  Shortcuts still held, the boot chain starts Rockbox again.
- Tested on a player: the phone below is recognised without changing a setting,
  and has sound; a PC still works; the reboot with both keys works. The recovery
  after an aborted transfer was tested in an emulator only.
- Known: when USB Audio Player PRO changes tracks, LOST grows by two. Fixed in
  v142brk.

## v142usb3

- Rate feedback at full speed is sent as 16.16 in four bytes, as at high speed,
  instead of 10.14 in three. USB Audio Player PRO rejected every packet of the
  old format. Tested with that player: nothing rejected, and the buffer settles
  at 63 of 127 as intended, where it stood at 54 before.

## v142usb2

- Control requests never get more data than the host asked for. The HID report
  descriptor was always sent whole, 68 bytes, which a host that asks for fewer
  takes for an error. USB Audio Player PRO on Android asked for 16, and after
  the 68 the player left its requests without an answer for 5 s each, so that it
  hung. Tested with that phone: it plays and does not hang any more.

## v142usb

- A phone with Android 16 (Poco F6) does not recognise the DAC: it notices the
  player, tries four times and gives up before it reads any descriptor. PCs with
  Windows and Linux do recognise it. To find the cause:
  - The Dev command `usb-log N` returns the USB events since USB DAC mode was
    last entered. They are kept when the mode changes.
  - Before audio starts, the DAC screen shows the speed and the number of resets
    and requests.
  - Setting *DAC at Full Speed* in the USB menu, off by default: 12 Mbit/s
    instead of 480 in USB DAC mode.
- Result with that phone: at high speed the player saw 20 resets and not one
  request, although the speed was negotiated each time. At full speed the phone
  recognised it at once and made it the audio output.

## v142hz

- The LCD controller sends a frame in 14 ms instead of 25, with the clock of the
  stock firmware. That is less than a scan of the panel, so animations can run
  at the full 62 frames per second. The clock is changed at start, after the
  first frames.
- Tested on a player: starts normally, lists keep up with the wheel. While
  scrolling lists with music playing, 704 of 820 frames that followed another
  within four scans took one scan, 100 two, 13 three and 3 four.

## v142fps

- A new screen slides in from the right, and from the left on the way back:
  menus, settings, folders, playback. Setting *Screen Transitions* in Display, on
  by default. Pressing a button cuts it short. Plugins, the USB screens, the
  quick screen and the pitch screen appear at once.
- Slides cost no copying: only the address that the LCD controller reads from
  moves. Animations are timed by the panel's scans.
- Dev commands `lcd-clock HEX` (speed of the transfer until the next start) and
  `lcd-pace` (how many scans each frame took).
- Tested on a player with `lcd-clock d`: no tearing, no stutter in the music, no
  failed transfers. Of 1819 frames that followed another within four scans, 1478
  took one scan, 260 two, 23 three and 58 four.

## v142te2 - 2026-12-22, tested

- Lists and menus scroll smoothly, and the selection bar glides between lines.
  Setting *Smooth List Scrolling* in Display > Scrolling, on by default. It needs
  a color or gradient selection bar; other lists are drawn as before.
- No tearing: frames start on the panel's frame mark (PB30), as in the stock
  firmware. Without the mark they are sent at once, as before.
- Two frame buffers: the next picture is prepared while the last one is sent.
- GPIO interrupts of masked pins are ignored, spurious ones no longer panic.
- Dev commands `lcd-sync [0|1]`, `lcd-mark LINE [US]` and `lcd-tear`.

## v142lcd - 2026-12-22, tested

- The LCD controller sends frames by DMA: 25 ms for a full frame instead of
  550 ms. The old GPIO output remains as a fallback.
- The Files screen can be left with Back or the center button (from v144).
- A player that was last in Files mode starts in Charging.
- Dev commands `lcd-dma`, `lcd-part`, `lcd-peek`, `lcd-test`, `lcd-bench` and
  `lcd-gpio`. `fast-on` and `fast-off`, which hung the player, are gone.

## v142async - 2026-12-22, tested

- The USB DAC is asynchronous: the player tells the computer its sample rate.
  Its USB ID is now `0525:a4c0`, so the computer sees a new device.
- Setting *Pure DAC*: USB audio bypasses the equalizer and all other effects.
- The DAC screen shows `PURE` or `DSP`, `ASYNC`, the buffer level and lost audio.
- Fixed: the USB driver set up IN and OUT endpoints in each other's registers.

## v142chg - 2026-12-22, tested

- Settings *Charge from USB* and *Current from USB*; Dev command `charge`.

## v142pwr - 2026-12-22, tested

- Shut Down and Reboot to Stock Firmware in the System menu. Holding Power for
  2.5 seconds turns the player off.
- Pressing Power on an error screen restarts the player.

## v142ui - 2026-11-22, checked in the simulator

- Album art. Holding Back in menus and lists returns to Now Playing.
- An X5 simulator.

## v142pb - 2026-11-22, tested

- Fixes from [PodBox](https://github.com/anthonyfletcher/podbox): MP3, Opus and
  AIFF decoding, clicks on pause, memory after loading a theme, faster seeking in
  long files.

## v142clk - 2026-11-22, tested at 44.1 kHz as part of v142pb

- Audio clocks as in the stock firmware: 48 and 96 kHz are exact, 44.1 kHz is
  30 ppm and 88.2 kHz 36 ppm off, instead of about 233 ppm.
- Dev commands `audioclk` and `sdstate1`.
