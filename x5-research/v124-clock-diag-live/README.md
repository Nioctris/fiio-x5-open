# v124 live clock/AIC diagnostics

Date: 2026-07-21

Status: **accepted diagnostic, recovered exactly.** Full recovery/image verification, Windows binding and live HID report ID 5 passed. The four-rate comparison localized the audible double-rate microjumps to completion-time USB-frame grouping, not to PLL/AIC rate selection.

Image: 1,145,300 bytes, SHA-256 `7953c3adb55fa8c7711773a7f8411cc5ef92d41c7ba5b2d39e2f04ab393d569c`; every byte uploaded/read-compared before entry `0x80004000`. Recovery-pre is 12,692 bytes, SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.

Windows profile `RockboxUAC2ClockDiag` passed with healthy Microsoft `usbaudio2`, `usbccgp`, Consumer Control and vendor HID. Temporary host dependency was isolated under `%LOCALAPPDATA%\Temp\x5-hid`; repository/player were unaffected.

First in-DAC 48-kHz snapshot:

```text
session=12 freq=48000 active=1 playing=1 alt=1 queue=45
bytes=4129704 packets=172071 statuserr=0 badpkt=0 badgroup=0
ringdrop=0 underevents=0 dropped=0 underflow=0 overflow=0 alloc_failed=0
cppcr1=560f00c1 i2scdr=c0000006 i2sdiv=03
aic_sr=02003520 aic_i2ssr=00000034
pll1=86000000.000 mclk=12285714.286 bclk=3071428.571
lrclk=47991.071429 ppm=-186.012
```

44.1 kHz remained stable over 811,487 packets. Two transition groups did not grow; LRCLK was 44,097.222 Hz (-62.988 ppm).

At 88.2 kHz, over ten seconds `badgroup/dropped` grew 59→101 and `underevents` 2→3, while `badpkt`, `statuserr` and `ringdrop` remained zero. LRCLK was correct at 88,194.444 Hz (-62.988 ppm). The user confirmed the audible microjump.

At 96 kHz, over ten seconds `badgroup/dropped` grew 55→97 and `badpkt` 27→48. LRCLK was correct at 95,982.143 Hz (-186.012 ppm). The near-exact 2:1 bad-group/bad-packet relationship proves alternating 7/9-packet classification: at 96 kHz the ninth 48-byte packet also exceeds the 416-byte group buffer. The user confirmed the audible microjump.

Cause: `usb_drv_get_frame_number()` is sampled at endpoint-completion time close to a 1-ms boundary, so eight ordered 125-us completions can be classified as alternating 7/9 groups. Discarding these groups removes about 1 ms of PCM repeatedly, matching the reported microjump. v125 should group eight consecutive valid endpoint completions, independent of this racy frame-number sample.

Controlled Dev→hwstub recovery returned 4.3/JZ4760B and all 12,692 bytes matched pre/post exactly, SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`. Final state: safe `fee1:dead`, attached to WSL.
