# v137 PLL172 MCLK-only offline contract

Date: 2026-07-22  
Status: **offline-verified and immutably packaged; never launched.** No result
here authorizes a player run.

## Scope

v133 accepted only an unloaded, detached-consumer PLL1-172 excursion. v137 is
the next isolated discriminator: stop BCLK, route PLL1-selected I2S MCLK from
inherited `/15` to `/7`, read it twice, detach it, and roll PLL1 back. It does
not set AIC I2SDIV, start playback, arm DMA, write FIFO data, use UAC, or touch
storage/NAND.

The two raw preflight samples must be exact:

```text
CPPCR1=480900c5  I2SCDR=c000000e  I2SCR=00000010
```

The only experimental CDR word is `c0000006` (same PLL/PLL1 select bits,
divider field `/7`); with STPBK set I2SCR must read `00001010`. Source detaches
to `40000006` before raw CPPCR1 rollback from target `560e0080`.

## Cumulative offline corrections

- **v134 rejected:** generic restoration reopened STPBK/BCLK before restored
  CDR validation.
- **v135 corrected BCLK ordering:** STPBK is held through saved CDR/CE restore
  and stopped-core validation; baseline STPBK is read back before GPIO restore.
- **v136 added command gating:** before sync/filesystem dispatcher, only
  `ping`, `help`, `hwstub` and `mclk172-*` are allowed.
- **v137 corrects non-PASS containment:** target timeout and fresh-lock
  ambiguity now explicitly call `pll172_fail_silent()` after stopped-core
  restoration instead of merely publishing TARGET_TIMEOUT/PASS_AMBIGUOUS.

Thus every post-mutation non-PASS path asserts PA25/PB12 mute, clears replay
and TDMS, sets STPBK, selects external I2S source and applies CPM CE. It cannot
reopen BCLK/GPIO through an ambiguous or timed-out lock result.

## Evidence and command contract

The retained protocol is v2: magic `4d313734`, version 2, 64 words/256 bytes,
terminal phase 18, MCLK/BCLK-stop qualification word 37 (`0xf` required), and
exact post-state pairs at +30 from pre-state fields 13..32. Host
`mclk172-require-pass` requires raw baseline, qualification, unchanged USB
generation and exact final restoration. The dual decoder supports v1 history
and strict v2.

The monitor rejects every command other than the whitelist above with
`ERR mclk172-command-locked`. This blocks Fast-PIO, SD, Files, DAC/audio,
GPIO/headphone, key/framebuffer and filesystem traffic inside this candidate.

## Static result and residual gate

Builds, model/parser/decoder/structural tests, compiled Serial-only/whitelist
test, ABI/NAND audit and full verifier passed. v137 differs from v136 only in
`pll172-diag-fiio-x5.o`; the debug whitelist object remains byte-identical.
Independent source/ELF review confirms target timeout and ambiguity branch to
the compiled `pll172_fail_silent()` helper before terminal publication.

Physical MCLK/BCLK waveform, CPM/MMIO forward progress, analog mute behavior
and recovery under a wedge remain unknown. A later run requires an immutable
package and independent review, explicit approval, physical ROM/power reset,
full payload upload/readback, full 12,692-byte recovery comparisons and exactly
one conditional ARM/token-matched GO followed by immediate recovery.
