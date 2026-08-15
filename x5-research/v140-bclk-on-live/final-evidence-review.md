# v140 final live-evidence review

Date: 2026-07-23

**Verdict: narrowly accepted; v140 is exhausted and must not be relaunched.**

## Verified evidence

- The immutable v140 package verified 108/108 entries. Its exact 1,154,344-byte
  RAM image is `b13b35e60c2755206985fa1bb4bd9740c9b12800004be7e6fb665281c8407964`.
- The operator-confirmed physical-reset/card-removal/analog-disconnect gate was
  recorded before the run. ROM→DDR→hwstub self-test passed, with cold
  `CPPCR1=480900c5`.
- The parked recovery stub was fully uploaded/read-compared before launch. The
  full v140 image was uploaded/read-compared at `0x80004000`.
- Dev `0525:a4aa` answered the permitted `ping`. The one BCLKON241 preflight
  was accepting for the exact v139 baseline, empty FIFO, inactive DMA/IPR and
  I2S pinmux `000002cd`.
- The transcript contains exactly one ARM token `<TOKEN>`, exactly one matching
  GO, no retry, one strict record retrieval, and immediate recovery.
- The B241 v1 record is 320 bytes, sequence 1/state 4 PASS/phase 42/error zero,
  USB generation `3 -> 3`, and checksum `4067a339`; strict live retrieval and
  independent offline host replay accept it.
- The record attests `I2SCR=00000010` during the BCLK-open sample and
  `I2SCR=00001010` after BCLK re-stops, both with `AIC_CR=01240000` and
  two-sample qualification `03ff03ff`. It also retains the PLL, divider, OSS24,
  DMA/FIFO, pinmux and exact worker-final restoration chain.
- `pre-hwstub.bin`, `post-hwstub.bin`, and the audited 12,692-byte recovery
  image have the identical SHA-256
  `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.

## Accepted scope and limits

Acceptance is limited to software-attested muted OSS24 `STPBK` clear→set with
`ERPL|TDMS=0`, empty FIFO, inactive AIC-TX DMA and unchanged read-only pinmux.
It does not establish a physical BCLK/MCLK/LRCLK waveform, analog mute,
DAC/audio, SDATA, DMA/FIFO transfer, UAC, storage, 192-kHz playback, or
bit-perfect behavior.

The recovered hwstub's later `CPPCR1=48090006` is recovery-entry state, not a
worker rollback failure. The player remains safely `fee1:dead` attached to WSL.
A subsequent experiment must use a new separately reviewed local-DMA isolation
candidate; v140 must not be relaunched.
