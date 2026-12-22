# Changelog

Changes of this fork, newest first. The base is v142 of the original repository;
its later versions v143-v145 are not included, except where noted. All versions
run from RAM. "Tested" means tested on a player.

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
