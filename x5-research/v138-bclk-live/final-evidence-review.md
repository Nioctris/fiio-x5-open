# v138 final live-evidence review

Date: 2026-07-22

**Verdict: narrow technical acceptance.** The one authorized RAM-only run
attests only the software-visible BCLK divider transition `/4 -> /2 -> /4`
while the inherited MCLK `/7` path held BCLK stopped. v138 is exhausted; do not
relaunch it.

## Review findings

- The package image is exact, 1,151,912 bytes, and the 88/88 package manifest
  verified before launch.
- Full payload upload/readback at `0x80004000` and full pre/post recovery
  comparisons at `0x82000000` passed.
- The saved transcript contains one exact four-register preflight, one ARM
  (`17408f6c`), one matching GO and one strict terminal retrieval. The retained
  sequence is `1`.
- `B172` v1 record is 256 bytes with valid phase inverse and FNV checksum
  `f169bb51`; it has PASS/error zero, terminal phase 26, USB generation `3->3`,
  target divider `1`, restored divider `3`, packed two-sample qualification
  `0x3f3f`, target/rollback lock qualifications `3/3`, and exact raw final
  worker restoration.
- Strict host acceptance and the standalone decoder both accept the record.
- Recovery returned hwstub 4.3/JZ4760(B), and all 12,692 bytes matched the
  audited recovery image exactly.

## CPPCR1 interpretation

The terminal worker record's `after_cppcr1=480900c5` is the relevant
pre-hwstub-jump restoration point. The subsequent recovered-hwstub observation
`48090006` occurs after recovery has entered `audiohw_close()`/PLL1-disable
state and must not be compared as a failed worker rollback. It does not weaken
the retained strict record or full parked-hwstub byte comparison.

## Residual limits

No physical waveform, analog mute, audio, DAC, OSS, AIC/DMA, FIFO, UAC,
storage, 192-kHz, or bit-perfect claim follows. The next experiment, if any,
requires a new separately reviewed and separately authorized candidate.
