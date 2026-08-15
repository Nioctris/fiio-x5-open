# v140 BCLK-on/BCLK-stop OSS24 — live result

Date: 2026-07-23

**Result: narrowly accepted and exhausted. Do not relaunch v140.**

This sole RAM-only run accepts only the software-attested `AIC_I2SCR.STPBK`
clear→set transition under muted OSS24 containment. It does not prove a
physical BCLK/MCLK/LRCLK waveform, analog mute, DAC/audio, SDATA, DMA/FIFO
transfer, UAC, storage, 192-kHz playback, or bit-perfect behavior.

## Preconditions and immutable inputs

The operator confirmed a physical ROM reset, TF1/TF2 removed, and headphones/
line-out disconnected. USBIPD showed cold ROM `601a:4760` on BUSID `<BUSID>`.
No NAND, storage, SD, audio, UAC, DMA/FIFO, Fast-PIO, GPIO diagnostic/probe, or
waveform command was issued.

```text
v140 package:  artifacts/usb-mode-selector-v140-bclk-on/ (108/108 verified)
v140 image:    1,154,344 B  b13b35e60c2755206985fa1bb4bd9740c9b12800004be7e6fb665281c8407964
DDR stage:     16,384 B     bf37699aa81b9b40df5610cc2dd1818908213f5970a461595d6793e99bc0e372
recovery stub: 12,692 B     e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5
```

The exact image was uploaded/read-compared at `0x80004000`. The recovery
hwstub was parked at `0x82000000`, then independently read in full before
launch.

## One-shot result

1. ROM→DDR→hwstub self-test passed. Cold `CPPCR1` was exactly `480900c5`.
2. Dev enumerated as `0525:a4aa`; the permitted `ping` passed.
3. The one read-only BCLKON241 preflight was accepting: double samples were
   `CPPCR1/I2SCDR/I2SCR/I2SDIV/AIC_CR =
   480900c5/c000000e/00000010/00000003/010c4000`; TX FIFO was `0/0`, all
   AIC-TX DMA fields and IPR were zero, and both read-only I2S pinmux snapshots
   were `000002cd`.
4. Exactly one ARM returned token `<TOKEN>`; exactly one matching GO queued
   the 500-ms worker. No retry occurred.
5. Exactly one strict B241 retrieval accepted the terminal record: sequence 1,
   state 4 PASS, phase 42, error zero, checksum `4067a339`, USB generation
   `3 -> 3`.
6. Immediate controlled recovery returned hwstub `fee1:dead`; the entire
   pre-run, post-run and audited recovery images are byte-identical.

## Retained B241 evidence

`bclkon241-record.bin` is 320 B, SHA-256
`a50b656794ad174f94b7c45ef2ec51d1516b9e59b911cb0d1f4e871684b6e28c`.
The strict host retrieval and an offline acceptance replay both accept it.

```text
target PLL:     560e0084, qualified 3/3
BCLK divider:   /2 -> /4, qualification 00003f3f
BCLK open:      I2SCR=00000010 AIC_CR=01240000 qualification=03ff03ff
BCLK stopped:   I2SCR=00001010 AIC_CR=01240000 qualification=03ff03ff
OSS24:          target=01240000 qualification=3f3f3f3f restore=010c0000
worker final:   exact initial baseline, including pinmux 000002cd
rollback:       CPPCR1=48090084, qualified 3/3
```

The BCLK-open and re-stopped samples include raw `AIC_SR=02000008` and
`AIC_I2SSR=00000024`; both two-sample stage qualifications are `03ff03ff`.
This is software register evidence only, not an electrical waveform claim.

## Recovery and final state

`pre-hwstub.bin`, `post-hwstub.bin`, and the audited stub are all 12,692 B with
SHA-256
`e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.
Both comparisons pass. The later recovered-hwstub `CPPCR1=48090006` is the
normal recovery-entry audio-close/PLL1-disabled state; it does not replace the
worker's retained `after_cppcr1=480900c5` restoration checkpoint.

The player is safely hwstub 4.3/JZ4760(B), `fee1:dead`, attached to WSL.

## Evidence closure

The numbered logs, retained record, recovery images, `FILES.txt`,
`SHA256SUMS`, and `final-evidence-review.md` form the immutable live-evidence
set. The v140 artifact deliberately keeps its historical pre-launch wording;
this external directory is the canonical live result.

Any next work requires a new separately reviewed local-DMA isolation candidate.
