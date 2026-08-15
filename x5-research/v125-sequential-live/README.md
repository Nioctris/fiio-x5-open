# v125 sequential microframe live validation

Date: 2026-07-21

Status: **accepted 88.2/96-kHz transport fix with exact recovery.** The user reported 88.2 sounded OK; 96 had zero live transport/depletion errors through an extended session. Final state is safe `fee1:dead`, attached to WSL.

Image: 1,145,172 bytes, SHA-256 `fd9c4afb8d972602a9b441126b447019503ea900bc823f914ddc5b6944764395`. All bytes were uploaded/read-compared before entry `0x80004000`. Recovery-pre matched all 12,692 bytes, SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.

Windows profile `RockboxUAC2Sequential` passed with healthy Microsoft `usbaudio2`, `usbccgp`, Consumer Control and vendor HID.

## 88.2 kHz

The user said playback appeared OK. Across a 20-second repeated snapshot interval, packets rose 301,247→470,492 while `statuserr=badpkt=badgroup=ringdrop=underevents=dropped=underflow=overflow=alloc_failed=0` throughout. Queue remained 38→18. LRCLK was 88,194.444 Hz (-62.988 ppm).

v124 had produced approximately 42 dropped groups in only ten seconds at this rate. v125 produced none.

## 96 kHz

Across a 60-second repeated snapshot interval, packets rose 237,085→738,738 and bytes 11,380,080→35,459,424. All integrity, drop, depletion and allocation counters remained zero in all three snapshots. Queue was 24, 24, 54. LRCLK was 95,982.143 Hz (-186.012 ppm).

v124 had produced 42 dropped groups and 21 bad packets in ten seconds at this rate. v125 produced none over more than 501,000 additional packets.

This validates the causal diagnosis and the sequential eight-completion repair at both double rates. The final session reached 421,380,096 bytes and 8,778,752 packets with `statuserr=badpkt=badgroup=underevents=underflow=overflow=0`. The post-detach Dev snapshot recorded `ringdrop=dropped=77` only after DAC→Dev teardown while the mixer stopped before packet reception ceased; this is a lifecycle overflow, not a steady-state defect, because all in-DAC snapshots were zero.

Controlled Dev→hwstub recovery returned 4.3/JZ4760B and all 12,692 protected bytes matched pre/post exactly, SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`. Brief 44.1/48 regression and an explicit user 96-kHz subjective verdict were not collected, but those rates/clock path were not changed by v125.
