# USB mode selector v124 — live double-rate clock diagnostics

Date: 2026-07-21

Status: **offline-verified, packaged, never launched**. v123 run 2 established good 48-kHz audio and exact packet/group/ring integrity, while both 88.2 and 96 kHz have matching longstanding sampling artifacts. Its post-detach telemetry cannot separate teardown underflow from steady state.

## Single bounded change

v124 changes no PCM format, rate, clock, divider, USB schedule, buffering policy, AIC/DMA behavior, DAC register, UI, storage or recovery code. It adds only a read-only live diagnostic Feature report under fresh PID `0525:a4b5`.

HID report ID 5 is exactly 64 bytes and GET-only. While DAC remains active, `x5-research/x5-link.py audio-diag` returns:

- active/playing/alternate setting, current rate and ring queue;
- bytes, packets, status errors, malformed packets/groups, ring/frame drops and underflow events;
- raw `CPPCR1`, `I2SCDR`, `AIC_SR`, `AIC_I2SSR`, `AIC_I2SDIV`;
- calculated PLL1, MCLK, BCLK, LRCLK and ppm.

The firmware never reads `AIC_DR`, which is the FIFO data register. SET_REPORT ID 5 is intentionally unsupported. Scalar values are read-only and individually atomic; a snapshot may have slight cross-field skew, so rate/session/flags must remain stable around each sample.

## Purpose

44.1 and 88.2 kHz share one PLL/MCLK family; 48 and 96 kHz share the other. Since normal rates are good while both double-rate modes show similar artifacts, the next discriminator is the common BCLK-divider-2/AIC path rather than blindly changing PLL rounding. Compare live 44.1→88.2 and 48→96 snapshots while playback is still active.

## Offline verification

- clean build, `make -q=0`; only inherited unused-function warnings;
- X5 Link seven-test suite and self-test passed, including exact report parser and clock decode;
- prebuffer and microframe state tests passed;
- compiled UAC2 descriptor test passed (118-byte Audio function, 152-byte HID+UAC2 configuration);
- full verifier: `PORT VERIFICATION PASSED`;
- final independent review found no blocker and confirmed 64-byte wire layout, descriptor capacity, GET-only behavior, register safety and rate formulas;
- entry `0x80004000`, MIPS O32 soft-float, no undefined/NAND mutation symbol or recovery overlap;
- versus v123: text +556 bytes, data/BSS unchanged.

## Hashes

```text
a6f6b52efe17b87d3401ed9747c11dd948f9455d723bef1e1b6423f87e4ef63f  rockbox.elf
7953c3adb55fa8c7711773a7f8411cc5ef92d41c7ba5b2d39e2f04ab393d569c  rockbox.x5
6b49fb3ea408c1c5ee48d0191ca80e69d25fc48b3c82b0a0ab8852dfc4210b93  rockbox.zip
```

Sizes: ELF 1,380,248 B; X5 1,145,300 B; ZIP 3,061,288 B.

## RAM-only test contract

1. Confirm hwstub 4.3/JZ4760B and compare all 12,692 recovery bytes.
2. Upload/read-compare every one of the 1,145,300 image bytes before jumping to `0x80004000`.
3. Verify Windows profile `RockboxUAC2ClockDiag` under `0525:a4b5`.
4. Run `audio-diag` during active 44.1-kHz playback, then active 88.2-kHz playback; save output before stopping either stream.
5. Repeat active 48 and 96 kHz. The user reports artifacts only at 88.2/96.
6. Stop on severe noise, scheduler/UI loss or transport counter growth.
7. Return to Dev only after live snapshots, then controlled recovery and complete 12,692-byte comparison.

Interpretation: unexpected clock/divider raw values select a clock fix; AIC underrun/FIFO evidence with clean USB selects AIC/DMA work; clean clocks/AIC plus audible artifacts selects PCM1792 format/rate investigation. Do not change clocks during this diagnostic run.

No `fast-on`, `sdprobe`, card/NAND write, 24-bit, 176.4/192-kHz, DoP or DSD action belongs here.

`source-current/` is authoritative. The patch uses immutable v123 snapshots where available and older immutable snapshots only for files unchanged between those baselines.
