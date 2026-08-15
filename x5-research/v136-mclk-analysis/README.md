# v136 PLL172 MCLK-only offline contract

Date: 2026-07-22  
Status: **offline-verified candidate only; never launched.** No result here
authorizes a player run.

## Scope and raw tuple

v133 accepted only an unloaded, detached-consumer PLL1-172 excursion. v136 is
the next isolated discriminator: with replay/DMA quiesced and BCLK stopped,
route PLL1-selected I2S MCLK from inherited `/15` to `/7`, read it twice,
detach it, and roll PLL1 back. It does not set `AIC_I2SDIV`, start playback,
arm DMA, write a FIFO, use UAC, touch storage, or test 192 kHz.

The two 100-us-separated preflight samples must all be exact:

```text
CPPCR1=480900c5  I2SCDR=c000000e  I2SCR=00000010
```

`jz4760b.h` defines I2CS bit 31, I2PCS bit 30, divider bits 0..8 and STPBK
bit 12. The sole experimental CDR value is therefore `c0000006`: same PLL/PLL1
selection and divider field 6 (`/7`). With STPBK asserted, the expected I2SCR
readback is `00001010`. Target CPPCR1 programming is `560e0080`; source is
detached to `40000006` before raw rollback.

## Fail-closed sequence

`pll172_probe_run()` performs: exact preconditions; PA25/PB12 mute, replay/TDMS
clear, STPBK set and external source quiescence; bounded fresh target lock;
`c0000006` plus two CDR/STPBK readbacks; source detach; bounded rollback.

v134 was rejected offline because its generic restore cleared baseline STPBK
before restored CDR validation. v135 split core/BCLK/GPIO restoration. v136
retains that exact diagnostic object and adds only the monitor command gate:

1. `pll172_restore_core_stopped()` asserts STPBK before saved I2SCDR/CE restore.
2. `pll172_state_matches(false, true)` validates the stopped core.
3. Only target/rollback/MCLK-qualified state may restore and immediately read
   baseline STPBK through `pll172_restore_bclk_baseline()`.
4. A second complete non-GPIO check must pass before `pll172_restore_gpio()`.
5. Any failure/reset/non-PASS invokes `pll172_fail_silent()` (mutes, replay/TDMS
   clear, STPBK set, external source and CE).

## Command whitelist

Before the sync/filesystem dispatcher, v136 accepts only:

```text
ping
help
hwstub
mclk172-*
```

Every other raw monitor input returns `ERR mclk172-command-locked`. This blocks
`fast-on`, storage/SD/filesystem, GPIO/audio/headphone, key/framebuffer and all
other unrelated commands in the diagnostic image. The compiled help response
lists only the whitelist. `hwstub` remains subject to existing active-worker
safety checks.

## Evidence protocol and residual risk

The retained protocol is v2: magic `4d313734`, version 2, 64 words/256 bytes,
terminal phase 18, MCLK qualification at word 37 (`0xf` required) and exact
post-state pairs at +30 from pre-state fields 13..32. Host
`mclk172-require-pass` requires that qualification, raw baseline, unchanged USB
generation and exact final restoration. The dual decoder supports historical v1
and strict v2.

Static source/ELF reviews, tests, compiled whitelist check and full verifier
passed. The v136 diagnostic object is byte-identical to v135; among 616 common
objects only `debug-fiio_x5.o` changes from v135 to v136. Physical MCLK/BCLK
waveforms, CPM/MMIO forward progress, analog mute state and recovery under a
wedge remain unknown. A future run still requires a separate immutable package
review, explicit approval, physical ROM/power reset, full payload upload/readback,
full 12,692-byte recovery comparisons and exactly one conditional ARM/GO.
