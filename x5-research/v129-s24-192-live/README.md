# v129 bounded lower-PLL S24_LE/192-kHz live result

Date: 2026-07-22

Status: **REJECTED — do not relaunch.** Final hardware state is safe `fee1:dead` hwstub 4.3/JZ4760B, attached to WSL.

v129 tested the single hypothesis that v128 froze only because PLL1 516 MHz did not lock. It replaced the direct HS192 tuple with exact PLL1 172 MHz/MCLK div7/BCLK div2, bounded both new-lock and rollback polling, and rejected alt1 before arming OUT on software-visible lock failure.

## Launches

First launch:

- all 12,692 recovery bytes and all 1,142,184 packaged image bytes passed exact comparison;
- fresh `0525:a4ba` bound healthy Microsoft `usbaudio2`, composite and HID children;
- idle HID diagnostics were responsive;
- no stream was started before the player was later physically returned to ROM.

Second launch after the user requested a fresh load:

- ROM `601a:4760` was converted through the validated RAM-only DDR/hwstub stage;
- all recovery bytes, artifact checksums, and all uploaded image bytes again passed exact comparison;
- `0525:a4ba` again bound healthy and idle HID diagnostics responded;
- cold idle inherited PLL1 432 MHz/MCLK 28.8 MHz, with alt0/OSS16 and inactive DMA.

The first and only second-launch stream was the required packed-S24/192-kHz digital-zero WAV. The player became unresponsive immediately. The user reported it “died instantly.” Windows initially continued listing healthy composite/audio/HID children, but a bounded HID diagnostic produced no output and timed out. There is no active PLL/AIC/DMA snapshot and no evidence that isochronous OUT or direct DMA progressed. No retry, music, nonzero test signal, `fast-on`, `sdprobe`, card write or NAND write occurred.

This falsifies the narrow v129 hypothesis: changing only 516 MHz to 172 MHz plus software-bounded lock polling did not preserve control. The failure may occur during PLL change hardware sequencing itself, or because the direct clock transition is executed synchronously inside SET_INTERFACE/USB control context; neither is proven. Do not attempt another rate/divisor substitution without first isolating clock transition context from UAC alt1.

Physical ROM re-entry produced `601a:4760`. The validated RAM-only DDR/hwstub stage SHA-256 remained:

```text
bf37699aa81b9b40df5610cc2dd1818908213f5970a461595d6793e99bc0e372
```

It restored `fee1:dead`; all 12,692 bytes at `0x82000000` matched pre/post exactly with audited SHA-256:

```text
e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5
RECOVERY_POST_ROM_FULL_CMP_OK
```

Next safe discriminator must not advertise or stream 192 kHz. It should remain Dev/diagnostic-only and determine whether a 172-MHz PLL transition completes outside USB SET_INTERFACE, with a parked recovery stub and no audio/DMA, or redesign the clock change as a deferred thread operation before accepting alt1. v127 remains the accepted direct S24/48-kHz live baseline.
