# v128 S24_LE/192-kHz live result

Date: 2026-07-21

Status: **REJECTED — do not relaunch.** Final hardware state is safe `fee1:dead` hwstub 4.3/JZ4760B, attached to WSL.

All 12,692 parked recovery bytes matched the audited SHA-256 before launch. All 1,141,640 bytes of immutable `artifacts/usb-mode-selector-v128/rockbox.x5` were uploaded and read-compared before the RAM-only jump.

Fresh PID `0525:a4b9` enumerated and Windows bound healthy Microsoft `usbaudio2`, `usbccgp`, and HID children under profile `RockboxUAC2S24Direct192`. Idle diagnostics were responsive and reported logical `freq=192000`, alt0, OSS16, no active DMA, and zero transport counters. Physical idle clocks were still the 48-kHz baseline, as designed before alt1.

The first and only stream was the required 30-second stereo packed-S24 digital-zero WAV at 192 kHz, low gain. The player immediately became unresponsive: the user reported that nothing happened and the player appeared dead. Both `dma-diag` and `audio-diag` failed with HID read errors, so there is no valid active OSS24/DMA/clock snapshot and no evidence that direct DMA began. The on-device UI/control path was dead. Windows initially continued to list healthy composite/audio/HID children, then `0525:a4b9` disappeared completely. No audible/music stream was attempted.

v128 therefore fails at the first alt1/192 transition and is rejected independently of transport counters. Do not relaunch it.

Physical ROM re-entry produced `601a:4760`. Windows had dropped ROM sharing; after the user explicitly authorized one UAC prompt, only `usbipd bind --busid <BUSID>` was elevated. The validated RAM-only DDR/hwstub stage then restored `fee1:dead`. Hwstub protocol 4.3/JZ4760B responded, and all 12,692 bytes at `0x82000000` again matched the pre-run image and audited SHA-256 exactly:

```text
e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5
RECOVERY_AFTER_ROM_FULL_CMP_OK
```

No NAND/card write, `sdprobe`, music, nonzero test tone, `fast-on`, DoP or DSD action occurred.

Most discriminating next hypothesis: v128's direct setter requests PLL1 516 MHz and waits without timeout for `CPPCR1_PLL1S`; an unsupported/non-locking request can freeze the CPU while USB hardware remains temporarily enumerated. This is consistent with the immediate alt1 hang but is not proven because active telemetry was unavailable. A future candidate must not relaunch v128. It should first audit `pll_calc_m_n_od()` and use one lower validated PLL request that yields the same 24.571-MHz MCLK/12.286-MHz BCLK (for example 172 MHz with MCLK divisor 7 and BCLK divisor 2), with a bounded PLL-lock timeout/fail-safe restore, before any zero stream.
