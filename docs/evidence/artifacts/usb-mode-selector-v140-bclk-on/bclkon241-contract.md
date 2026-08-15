# v140 design — BCLK-on / BCLK-stop with OSS24, offline only

Date: 2026-07-23

## Decision and boundary

v140 is a **new RAM-only diagnostic candidate**, not a v139 relaunch. It will
isolate one new staged behavior: clear `AIC_I2SCR.STPBK` briefly, then assert it
again, while the previously attested target tuple is active.

It must **not newly enable** `AIC_CR.TDMS`; TDMS is transmit-DMA enable and
would add a second hypothesis. During the experimental BCLK-on interval,
`ERPL|TDMS` remain clear. The inherited stopped-core restoration may restore the
saved baseline TDMS bit only with STPBK already asserted and both mute latches
set; any later non-PASS immediately re-applies `pll172_fail_silent()`. v140
must not add a TDMS/replay/DMA enable edge, write/flush/read `AIC_DR` or a FIFO,
configure/start DMA, change PACK16, touch UAC/endpoints/storage/NAND, or unmute
analog paths.

This is software-register evidence only. A live run, if separately reviewed
and authorized, may show that the target registered BCLK gate opened and closed
for two 100-us-separated samples. It cannot prove physical BCLK/MCLK/LRCLK
waveforms, SDATA state, analog mute, DAC/audio, DMA/FIFO behavior, UAC or
192-kHz playback.

## Exact active tuple and sole new transition

After the accepted v137/v138/v139 staging, and while PA25/PB12 are asserted
mute, external-recovery handling is armed, `ERPL|TDMS=0`, TX FIFO is empty and
DMA is inactive:

```text
CPPCR1  = 560e0084  (qualified target PLL172)
I2SCDR  = c0000006  (PLL1 MCLK /7)
I2SDIV  = 00000001  (BCLK /2)
AIC_CR  = 01240000  (OSS24, PACK16=0, ERPL=0, TDMS=0)
I2SCR   = 00001010  (STPBK asserted before the edge)
```

The sole new experimental pair is:

```text
I2SCR: 00001010 -> 00000010 -> 00001010
         BCLK on       BCLK stopped
```

The BCLK-on and re-stopped target tuples each receive two samples separated by
100 us. The re-stopped OSS24 tuple must pass before the inherited v139
OSS24→quiescent-OSS16 restore, `/2→/4` divider restore, MCLK detach, PLL
rollback and delayed normal baseline restoration.

The normal final restoration's inherited baseline `STPBK` clear is not the
experimental edge and must remain unreachable on every non-PASS path.

## Preconditions and evidence

A read-only double preflight must require exact v139 baseline:
`CPPCR1/I2SCDR/I2SCR/I2SDIV/AIC_CR =
480900c5/c000000e/00000010/00000003/010c4000`, TX FIFO `0/0`, inactive AIC-TX
DMA (`DCCSR=DTCR=0`, AIC-TX `DMAIPR=0`) and the stock-configured I2S pinmux.

The pinmux snapshot is read-only and expected to encode:

```text
PD12 BCLK  func1: FUN=1 TRG=0 SEL=1
PD13 LRCLK func0: FUN=1 TRG=0 SEL=0
PE5  MCLK  func2: FUN=1 TRG=1 SEL=0
PE7  SDATA func0: FUN=1 TRG=0 SEL=0

PD masks: FUN=00003000 TRG=00000000 SEL=00001000
PE masks: FUN=000000a0 TRG=00000020 SEL=00000000
```

`i2s_pin_state()` packs each pin's `FUN | (TRG << 1) | (SEL << 2)` into
three-bit slots at shifts `0` (PD12), `3` (PD13), `6` (PE5), and `9` (PE7),
therefore the exact expected packed value is `000002cd`. Both before and after
snapshots must equal it; no pinmux write belongs in v140.

A fresh retained schema must be used rather than reusing O241 reserved fields:

```text
magic/version: B241 / 1 (`0x42323431`)
protocol family: bclkon241-*
terminal phase: 42
record: 80 words / 320 bytes; explicit first-sample BCLK-on and
        BCLK-stop I2SCR/AIC_CR/AIC_SR/I2SSR raw values, qualifications that
        prove both samples (including clear I2SSR transmit/receive data-busy
        bits), and before/after I2S pinmux snapshots.
```

The record and host acceptance must still retain and strictly validate the full
v139 PLL/MCLK/divider/OSS qualification chain, unchanged USB generation, no
DMA/FIFO/replay/TDMS condition, exact final register/DMA/pinmux/GPIO baseline,
phase complement and checksum. No AIC status-clear write is permitted; a final
`AIC_SR` or `AIC_I2SSR` mismatch rejects PASS and leaves the fail-silent state.

## Failure containment

Every reset, qualification mismatch, status mismatch or timeout after the
first safety write calls the existing `pll172_fail_silent()` envelope:
PA25/PB12 mute, `ERPL|TDMS` clear, `STPBK` asserted and external I2S selected.
No failure may restore GPIO or normal BCLK. The UDC reset hook remains active.

## Offline validation contract

The implementation must add focused BCLK-on tests for:

1. exact two-sample read-only preflight parser, including DMA/FIFO/pinmux
   refusals;
2. source structural order:
   target OSS24 -> BCLK start -> BCLK stop -> OSS16 quiescent restore ->
   divider restore -> detach -> rollback; exactly one reviewed experimental
   `STPBK` clear and no TDMS/DMA/FIFO/PACK16/UAC/storage/NAND path;
3. fault model covering each new stage, USB reset immediately before each edge,
   status/pinmux mismatch, and failure never reopening BCLK/GPIO;
4. new 80-word/320-byte decoder and strict host acceptance mutations;
5. compiled Serial-only Dev/whitelist/object checks;
6. complete port verifier, ELF entry/soft-float/undefined/NAND audits,
   normal+bootloader builds and v139→v140 object comparison.

No hardware operation is authorized by this plan. A later live contract would
require physical ROM reset, empty/removed cards, disconnected headphones and
line-out, explicit one ARM/one matching GO authorization, strict B241 record
retrieval and immediate protected-hwstub recovery.
