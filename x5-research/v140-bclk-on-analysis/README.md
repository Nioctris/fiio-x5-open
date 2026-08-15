# v140 BCLK-on / BCLK-stop OSS24 diagnostic

Date: 2026-07-23

Status: **narrowly accepted and exhausted after one physical-reset RAM-only
run from `artifacts/usb-mode-selector-v140-bclk-on/` (108/108 manifest entries).
Do not relaunch v140. Canonical live evidence is
`x5-research/v140-bclk-on-live/`.**

v140 is a fresh successor to exhausted v137/v138/v139. It restages their
accepted PLL172 `/7` MCLK, `/2` BCLK-divider and stopped-BCLK OSS24 register
stages, then isolates one new pair:

```text
AIC_I2SCR.STPBK: asserted -> clear -> asserted
```

The brief BCLK-on interval keeps `AIC_CR=01240000` (OSS24, PACK16 clear),
`ERPL|TDMS=0`, mute latches asserted, TX FIFO empty and AIC-TX DMA inactive.
It takes two samples separated by 100 us while BCLK is open and again after
BCLK is re-stopped. No pinmux write is made.

This can at most establish software-attested register gating. It cannot
establish a physical BCLK/MCLK/LRCLK waveform, analog mute, DAC/audio, SDATA,
DMA/FIFO transfer, UAC, storage, 192-kHz playback or bit-perfectness.

## Exact contract

- Dev-only monitor protocol: `bclkon241-*`; only `ping`, `help`, `hwstub` and
  that family are whitelisted. Its command boundary and host line reader remove
  only CR/LF transport terminators; trailing spaces/tabs remain observable and
  strict BCLKON arguments, preflight and retained-record chunks reject them.
  Each record chunk requires its exact decimal offset and one-space-separated
  8-hex-digit words; signs, prefixes and malformed spacing are rejected.
- Retained breadcrumb: B241 v1 (`0x42323431`), 80 words / 320 bytes at
  uncached `0xa1fff000`, terminal phase 42.
- Baseline is exact
  `CPPCR1/I2SCDR/I2SCR/I2SDIV/AIC_CR =
  480900c5/c000000e/00000010/00000003/010c4000`, FIFO empty, inactive
  AIC-TX DMA and no pending AIC-TX DMA IPR.
- Read-only pinmux requirement is PD12 func1, PD13 func0, PE5 func2 and PE7
  func0. Its packed `FUN|TRG<<1|SEL<<2` snapshot is exactly `000002cd` before
  and after the worker.
- Every non-PASS/reset path reasserts mute, clears replay/TDMS, asserts STPBK
  and selects external I2S. The inherited stopped-core restoration can restore
  normal TDMS only while STPBK and mutes remain asserted; any non-PASS then
  reapplies the fail-silent envelope.

## Build outputs

```text
normal ELF:      8cb11dc0d5e72530b3a54108ebd4f4470802bb0d6f1d7202a2c79b02c900eeaf
rockbox.bin/x5:  b13b35e60c2755206985fa1bb4bd9740c9b12800004be7e6fb665281c8407964
rockbox.zip:     959ec23121df783243e1c1b58f8753d6c9e58ee021ee337be9b98f75652a5d2e
bootloader ELF:  6f3f5cdf01176194d67e8d734dd29c947c11c8e670c283264e0baf4d0c52f64b
bootloader bin:  406411cee3f859729917ec2b89675349dbced472a7b8e928286477a82bf5a131
```

Build paths: `build/usb-mode-selector-v140-bclk-on/` and
`build/usb-mode-selector-v140-bclk-on-bootloader/`.

## Offline checks

Focused BCLKON241 preflight, decoder, fault model, structural contract and
compiled Serial-only profile tests pass. The shared strict decimal record parser
passes. Normal and bootloader builds pass; `verify-port.py` ends with
`PORT VERIFICATION PASSED`. Exact payload targets are current; broad default
`make -q` remains 1 at `tools/scramble` and is explicitly not claimed clean.
The immutable package includes strict target/host CR/LF-only framing evidence:
trailing spaces/tabs and noncanonical retained-record chunks reject.

The immutable package retains its historical pre-launch wording. Its sole
physical-reset RAM-only run then passed strict B241 evidence: cold exact
baseline, one ARM token `<TOKEN>`, one matching GO, sequence-1 PASS at phase
42/error zero, BCLK-open/re-stopped `I2SCR=00000010/00001010` under OSS24, and
full exact protected recovery. This accepts only software-attested register
gating; no waveform, analog/audio, SDATA, DMA/FIFO transfer, UAC, storage,
192-kHz, or bit-perfect claim follows. v140 is exhausted and must not be
relaunched; the next step needs a new separately reviewed local-DMA isolation
candidate.
