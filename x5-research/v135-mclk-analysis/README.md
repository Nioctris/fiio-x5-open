# v135 PLL172 MCLK-only offline contract

Date: 2026-07-22  
Status: **offline-verified candidate only; not launched.** No result here
authorizes a player run.

## Scope

v133 accepted only an unloaded, detached-consumer PLL1-172 excursion. v135 is
one deliberately narrower next discriminator: with the AIC replay/DMA path
quiesced and BCLK stopped, route PLL1-selected I2S MCLK from the inherited
`/15` baseline to `/7`, prove two stopped-BCLK readbacks, detach that consumer,
and roll PLL1 back. It does **not** set `AIC_I2SDIV`, start playback, arm DMA,
advertise/use UAC Audio, write a FIFO, or test 192 kHz.

The raw precondition is two 100-us-separated samples of all three words:

```text
CPPCR1  = 480900c5
I2SCDR  = c000000e   (I2CS=1, I2PCS=1, divider field 14 => /15)
I2SCR   = 00000010   (STPBK clear in the normal inherited idle state)
```

`firmware/export/jz4760b.h` defines I2CS as bit 31, I2PCS as bit 30,
the I2S divider field as bits 0..8, and STPBK as I2SCR bit 12. Thus the
single experimental CDR value is exactly:

```text
c0000006             (same PLL/PLL1 selection, divider field 6 => /7)
```

With STPBK asserted, the required stopped-BCLK readback is `I2SCR=00001010`.
The target raw PLL programming is `560e0080`; before rollback the temporary
I2S consumer must be detached to `40000006`.

## Fail-closed sequence

The target code is `pll172_probe_run()` in
`firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c`.

1. Refuse without diagnostic MMIO unless Dev/Serial-only, recovery reservation,
   audio/DMA/AIC/USB-generation, raw-clock and GPIO preconditions are exact.
2. Mute PA25/PB12, clear AIC replay/TDMS, assert STPBK, select external I2S
   clock, and verify that quiescent envelope before the target CPPCR1 write.
3. Write/CE the 172-MHz raw target and require a bounded fresh low-to-high,
   two-sample lock qualification.
4. Only then write `c0000006`, retain STPBK, and require two CDR/I2SCR
   readbacks separated by 100 us. Any mismatch records `ERR_MCLK`.
5. Detach I2S source (`40000006`) and verify it before raw CPPCR1 rollback.
6. After qualified rollback, **v135 first asserts STPBK again**, restores the
   saved I2SCDR and CPCCR.CE, restores AIC replay bits, waits 100 us and checks
   every non-GPIO invariant while BCLK remains stopped.
7. Only a candidate with qualified target, rollback and MCLK evidence may
   restore the saved STPBK state. It immediately reads that baseline state,
   waits 100 us, checks the complete non-GPIO baseline, then restores PA25/PB12
   and performs the final full comparison.
8. Any reset, timeout, mismatch or non-PASS branch runs `pll172_fail_silent()`:
   latches muted, replay/TDMS clear, STPBK set, I2S source external, CE strobed.
   It never restores baseline BCLK or GPIO latches.

## v134 correction

The first offline v134 build restored saved STPBK inside its generic restoration
helper before validating the restored baseline CDR. An independent static
review flagged that as a brief unverified BCLK-restart window. v134 was never
launched or packaged. v135 splits restoration into:

- `pll172_restore_core_stopped()`;
- `pll172_restore_bclk_baseline()` with immediate readback; and
- `pll172_restore_gpio()` only after the exact BCLK/baseline comparison.

The model test injects stopped-core and BCLK-readback failures and requires both
to remain fail-silent. The static verifier checks this source ordering.

## Evidence protocol

The existing generic reservation macro remains so that USB/PCM safeguards stay
active. The v2 retained record is exactly 64 words / 256 bytes:

- magic `4d313734`, version `2`, terminal phase `18`;
- word 37 is four-bit MCLK/BCLK-stop qualification (`0xf` required);
- post-state fields are +30 from pre-state fields 13..32, so final I2SCDR,
  I2SCR, AIC/DMA and GPIO restoration are all checked;
- `mclk172-preflight`, `mclk172-arm`, `mclk172-go`, `mclk172-status` and
  `mclk172-rec` replace the old PLL command names for this protocol.

`x5-research/x5-control.py mclk172-require-pass` accepts only a clean PASS,
unchanged USB generation, raw initial baseline, target/rollback qualifications,
`mclk_qualification=0xf`, and exact final state restoration. The dual decoder
`decode-pll172-record.py` retains v1 support and strictly decodes v2.

## Offline result and residual risk

The v135 normal/bootloader builds, host/model/parser/decoder tests, compiled
Serial-only policy test, ABI/NAND audit and full `verify-port.py` passed.
Independent source/disassembly reviews found no remaining static ordering
blocker. The v135 ELF shows STPBK set before saved CDR restoration, stopped-core
verification before baseline STPBK restoration, and GPIO writes only afterward.

This is still not physical proof of MCLK/BCLK waveform behavior, PLL/MMIO
forward progress, analog mute behavior, or recovery under a wedge. A future
run, if separately approved, must be a new immutable package, use a physical
ROM/power reset gate, full image upload/readback, full 12,692-byte parked-hwstub
pre/post comparison, and exactly one conditional ARM/token-matched GO followed
by immediate recovery. No card, DAC, UAC, Files, audio, GPIO, `fast-on`, or
second command is permitted.
