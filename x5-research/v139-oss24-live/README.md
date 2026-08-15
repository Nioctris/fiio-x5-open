# v139 OSS24-with-BCLK-stopped — live result

Date: 2026-07-23

**Result: narrowly accepted and exhausted. Do not relaunch v139.**

The one authorized RAM-only run attests only the software-visible transition
`AIC_CR.OSS` `16 -> 24 -> 16` while inherited PLL172 MCLK `/7`, stopped BCLK
`/2`, STPBK, mute and empty-TX-FIFO containment were active. It does **not**
prove a physical BCLK/MCLK waveform, analog mute behavior, DAC/audio, OSS data
transfer, AIC/DMA/FIFO behavior, UAC, storage, 192 kHz, or bit-perfectness.

## Preconditions and scope

The operator confirmed physical ROM-reset readiness, empty/removed cards and
disconnected analog outputs. Only the ROM→DDR→hwstub RAM chain, the v139 Dev
monitor whitelist, one read-only preflight, one ARM, one token-matched GO,
strict retained-record retrieval and immediate recovery were used. No NAND,
storage, audio, UAC, DMA, FIFO write/flush, Fast-PIO, or GPIO diagnostic/probe
command was issued. The required safety mute-latch writes are part of the
reviewed v139 containment; they are not a GPIO diagnostic.

## Immutable inputs

```text
DDR stage:  16,384 B  bf37699aa81b9b40df5610cc2dd1818908213f5970a461595d6793e99bc0e372
v139 image: 1,153,128 B 07b45809436505ec7cc6f3a77b15ac686b11f4bd48f0fa62c59a5dadd7063d8d
hwstub:     12,692 B  e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5
```

The immutable v139 package is `artifacts/usb-mode-selector-v139-oss24/` and
its 99/99 manifest entries verified before launch. The payload was uploaded and
read-compared in full at `0x80004000`. Recovery hwstub was parked at
`0x82000000`, fully verified, independently read before launch, and read again
after recovery.

## One-shot transcript

1. Physical ROM appeared as `601a:4760` on USBIPD bus <BUSID>; the validated
   DDR stage booted hwstub 4.3/JZ4760(B). Cold `CPPCR1` was exactly
   `480900c5`.
2. Dev enumerated as `0525:a4aa`. Allowed `ping` passed.
3. One read-only preflight observed exact double samples:
   `CPPCR1=480900c5`, `I2SCDR=c000000e`, `I2SCR=00000010`,
   `I2SDIV=00000003`, `AIC_CR=010c4000`, TX FIFO `0/0`.
4. Exactly one ARM returned token `<TOKEN>`; exactly one matching GO queued
   the 500-ms one-shot worker.
5. Exactly one strict record retrieval returned an accepting PASS: O241 v1,
   sequence 1, state 4, phase 34, error zero, live USB generation 3.
6. Immediate `hwstub` recovery returned `fee1:dead`; full pre/post/audited
   recovery images are byte-identical.

## Retained OSS24172 record

`oss24172-record.bin` is 272 bytes, SHA-256
`226cb589305f93693e4370f2d77dbd31d09bcac7e26d2026bf9f4b7870457d1d`.

```text
magic=4f323431 version=1 sequence=1
state=4 PASS; phase=34 TERMINAL; error=00000000; token=<TOKEN>
before:   CPPCR1=480900c5 I2SCDR=c000000e I2SCR=00000010
          AIC_CR=010c4000 I2SDIV=00000003
stage:    CPPCR1=560e0084 BCLK target/restored=1/3 qualification=00003f3f
OSS:      target AIC_CR=01240000 qualification=3f3f3f3f restore=010c0000
rollback: CPPCR1=48090084 qualification=00000003
after:    CPPCR1=480900c5 I2SCDR=c000000e I2SCR=00000010
          AIC_CR=010c4000 I2SDIV=00000003
USB generation: 3 -> 3
checksum=a8eabc12 (verified)
```

The strict host parser and standalone decoder both accept the record. The
packed `0x3f3f3f3f` value is the two-sample OSS24 target plus two-sample
quiescent-OSS16 restoration qualification.

## Recovery and final state

`pre-hwstub.bin`, `post-hwstub.bin` and `x5-research/build/hwstub.bin` are all
12,692 bytes with SHA-256
`e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.
Both byte comparisons pass.

The retained worker `after_cppcr1=480900c5` is the relevant pre-hwstub-jump
restoration checkpoint. Later recovered-hwstub reads show `CPPCR1=48090006`,
`I2SCDR=c000000e`, `AIC_CR=010c4000`, `I2SCR=00000010`, and `I2SDIV=3`;
`48090006` reflects recovery-entry audio close/PLL1 disable rather than a
worker rollback failure.

Player end state: hwstub 4.3/JZ4760(B), `fee1:dead`, attached to WSL.

## Evidence and provenance

- `00-local-package-preflight.log` through
  `15-final-package-and-live-evidence-audit.log`: exact host transcript.
- `oss24172-record.bin`, `pre-hwstub.bin`, `post-hwstub.bin`: retained/equality
  evidence.
- `final-evidence-review.md`: independent closure review.

The immutable artifact README and its source snapshot deliberately preserve
pre-launch offline wording. This external live-evidence directory is the
canonical v139 live result; the artifact must not be edited or re-manifested.
