# v139 final live-evidence review

Date: 2026-07-23

**Verdict: narrow technical acceptance. v139 is exhausted and must not be
relaunched.**

## Verified evidence

- The exact immutable v139 image (1,153,128 bytes,
  `07b45809436505ec7cc6f3a77b15ac686b11f4bd48f0fa62c59a5dadd7063d8d`) and
  all 99 package-manifest entries verified before the run.
- Cold ROM/DDR/hwstub baseline was exact; full payload upload/readback at
  `0x80004000` and full parked recovery comparisons at `0x82000000` passed.
- The transcript contains one accepted preflight, one ARM with token
  `<TOKEN>`, exactly one matching GO, one strict terminal retrieval and
  immediate recovery.
- The O241 v1 retained record is 272 bytes, sequence 1, PASS/phase 34/error
  zero, phase-inverse and FNV checksum valid (`a8eabc12`). USB generation is
  unchanged (`3 -> 3`).
- It records target `AIC_CR=01240000`, packed OSS qualification `3f3f3f3f`,
  quiescent OSS16 restore `010c0000`, BCLK `/2 -> /4` qualification `3f3f`,
  target/rollback PLL qualifications `3/3`, and exact worker-final baseline
  `AIC_CR=010c4000`, `I2SCDR=c000000e`, `I2SCR=00000010`, `I2SDIV=3`.
- Strict host acceptance and the standalone decoder independently accept the
  retained record.
- Recovery returned hwstub 4.3/JZ4760(B). The pre-run, post-run and audited
  recovery images are exact byte-for-byte at 12,692 bytes.

## Accepted scope

This accepts only a software-attested, stopped-BCLK register transition and
restoration of `AIC_CR.OSS` from 16 to 24 and back to 16 under inherited MCLK
`/7` containment.

## Limits

No physical waveform, analog/mute, DAC/audio, active OSS/AIC/DMA/FIFO,
transport/UAC, storage, 192-kHz or bit-perfect conclusion follows. The later
recovered-hwstub `CPPCR1=48090006` is recovery-entry state; it does not replace
the retained pre-jump worker checkpoint `480900c5`.

The immutable package keeps its historical offline wording; this live-evidence
directory and the canonical ledger record the completed one-shot result.
