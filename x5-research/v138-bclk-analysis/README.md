# v138 BCLK-divider-only design

Date: 2026-07-22

Status: **one authorized RAM-only live run completed and narrowly accepted.**
v138 is exhausted and must not be relaunched; v137 remains separately exhausted.

## Single discriminator

Repeat v137's already accepted RAM-only PLL172/MCLK `/7` staging with BCLK held
stopped, then write only AIC `I2SDIV` from the exact inherited value `3` (`/4`)
to `1` (`/2`), read it twice while STPBK stays set, restore `3` and read it
twice before detaching MCLK. It must never start BCLK, write FIFO/AIC_DR, alter
OSS, DMA, UAC, endpoint, storage, GPIO route or NAND.

| State | CPPCR1 | I2SCDR | I2SCR | AIC_I2SDIV |
|---|---:|---:|---:|---:|
| baseline | `480900c5` | `c000000e` | `00000010` | `00000003` |
| MCLK `/7`, stopped | target locked | `c0000006` | `00001010` | `00000003` |
| only new mutation | unchanged | `c0000006` | `00001010` | `00000001` |
| divider restored, stopped | unchanged | `c0000006` | `00001010` | `00000003` |
| detach/rollback/final | baseline | `c000000e` | `00000010` | `00000003` |

`I2SDIV=1` encodes `/2`. The calculated clock tuple is
`172 MHz / 7 / 2 / 64 = 191,964.286 Hz`; it is arithmetic only, not waveform
or audio evidence.

## Mandatory safety ordering

1. Require two exact raw samples of all four baseline registers.
2. Retain v137 mute, replay/TDMS clear, STPBK, external-source, CE and
   target/rollback lock containment.
3. Prove MCLK `/7` while stopped before any divider write.
4. Under a fresh IRQ-masked USB-generation/readiness check, write only
   `REG_AIC_I2SDIV = 1`; no CPM CE is needed for the AIC divider.
5. Require two 100-us-separated samples of CDR `/7`, stopped I2SCR and
   I2SDIV `1`.
6. Restore saved divider `3` while still stopped; require the same two samples
   with I2SDIV `3` before detaching MCLK or allowing any baseline STPBK/GPIO edge.
7. A non-PASS after a divider write remains muted/external/STPBK with no BCLK or
   GPIO restoration. It may retain divider `1` only while BCLK is stopped,
   until immediate protected-hwstub recovery.

## Protocol plan

Use distinct `bclk172-*` commands and `BCLK172` record magic/version, not the
v137 MCLK protocol. The retained record must fit 256 bytes and attest the four
baseline registers, target/restore divider raw values, two six-bit
CDR+STPBK+divider qualifications, target/rollback lock freshness, unchanged USB
generation and complete final restoration.

## Offline build result

Normal build: `build/usb-mode-selector-v138-bclk/`; matching bootloader build:
`build/usb-mode-selector-v138-bclk-bootloader/`.

```text
299c99050dfd3443fb2aa2a0028a1561d64b700fbe8bfee4b11a2e505a1b06ce  rockbox.elf
772c01ca53ee43c4585f164950990443ade56cc175aa644cf2cd2d294973e8ca  rockbox.x5
95a8f8e2e9737bd2268f116976fa38411308c62f008d7d1f2377db9c068c7dbf  rockbox.zip
1d2110d2d59c601fb11cbb9308199519d4d422e87c1fb2eb3002f5db01a96810  bootloader.elf
c7677acbe0b99b00804ddef00c4cd6ce1a5b95fa2f530008866ff6f139c22053  bootloader.bin
```

The image is 1,151,912 bytes. Entry/soft-float/undefined/NAND audits,
preflight/decoder/model/structural/compiled tests and the full verifier pass.
Only `pll172-diag-fiio-x5.o` and `debug-fiio_x5.o` differ from v137. See
`source-review.md`. The immutable package is
`artifacts/usb-mode-selector-v138-bclk/` (88/88 manifest entries); post-copy
provenance is in `artifact-provenance.md`.

## Live outcome

One physical-reset RAM-only run was accepted narrowly. Cold baseline and Dev
preflight were exact; one ARM token `<TOKEN>` plus one matching GO yielded a
BCLK v1 phase-26 PASS/error zero record with target/restored divider `1/3`,
packed qualification `0x3f3f`, target/rollback locks `3/3`, unchanged USB
generation and exact captured restoration. Immediate hwstub recovery preserved
all 12,692 bytes exactly. Evidence is `x5-research/v138-bclk-live/`.

## Exclusions

No physical BCLK waveform, analog mute behavior, AIC/DMA, local playback,
UAC, 192 kHz or bit-perfect claim follows from this candidate. v128/v129 remain
rejected and may never be relaunched.
