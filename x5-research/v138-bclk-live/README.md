# v138 BCLK-divider-only — live result

Date: 2026-07-22

**Result: accepted only for the narrow software-attested register-level BCLK
 divider experiment; v138 is exhausted and must not be relaunched.**

The run made one RAM-only transition of `AIC_I2SDIV` from baseline `/4` (`3`) to
`/2` (`1`) and back to `/4` while inherited PLL172/MCLK `/7` staging held
`AIC_I2SCR.STPBK`. It does not demonstrate a physical MCLK/BCLK waveform,
analog behavior, DAC/audio, OSS, DMA, FIFO, UAC, storage, 192 kHz, or
bit-perfectness.

## Preconditions and scope

The operator completed the requested physical ROM/power reset and confirmed
readiness after the empty-card/disconnected-analog gate. ROM appeared as
`601a:4760` on USBIPD bus <BUSID>; the validated DDR stage started hwstub 4.3.
Only the DDR/hwstub RAM chain, the BCLK monitor whitelist, one preflight, one
ARM, one token-matched GO, retained-record retrieval and immediate recovery
were used. No SD, storage, Files, audio, UAC, DMA, GPIO, Fast-PIO or NAND
command was issued.

## Immutable inputs

```text
DDR stage:  16,384 B  bf37699aa81b9b40df5610cc2dd1818908213f5970a461595d6793e99bc0e372
v138 image: 1,151,912 B 772c01ca53ee43c4585f164950990443ade56cc175aa644cf2cd2d294973e8ca
hwstub:     12,692 B  e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5
```

The immutable v138 package manifest had 88/88 verified entries before launch.
`rockbox.x5` was uploaded and read-compared in full at `0x80004000`. The
recovery hwstub was parked at `0x82000000`, fully verified, independently read
back before launch, and read back again after recovery.

## One-shot transcript

1. Cold read-only `CPPCR1` was exactly `480900c5`.
2. Dev enumerated as `0525:a4aa`; its allowed ping returned successfully.
3. Exactly one preflight saw two exact raw baseline samples:
   `CPPCR1=480900c5`, `I2SCDR=c000000e`, `I2SCR=00000010`,
   `I2SDIV=00000003`.
4. Exactly one ARM returned token `<TOKEN>`; exactly one matching GO queued
   the 500-ms one-shot worker.
5. Exactly one strict retained-record retrieval returned `PASS`, phase `26`,
   error zero, unchanged USB generation `3 -> 3`, and an accepting checksum.
6. Immediate `hwstub` recovery returned `fee1:dead`; all recovery bytes match
   pre-run and audited hwstub byte-for-byte.

## Retained BCLK172 record

`bclk172-record.bin` is 256 bytes, SHA-256
`4b9c8a1f235d97894f1ee3356bc6b08b19b7010b8de4fa1b7484152734d5f208`.

```text
magic=42313732 version=1 sequence=1
state=4 PASS; phase=26 TERMINAL; error=00000000; token=<TOKEN>
before:   CPPCR1=480900c5 I2SCDR=c000000e I2SCR=00000010 I2SDIV=00000003
target:   CPPCR1=560e0084 divider=00000001 qualification=00003f3f
rollback: CPPCR1=48090084 qualification=00000003
restored divider=00000003
after:    CPPCR1=480900c5 I2SCDR=c000000e I2SCR=00000010 I2SDIV=00000003
USB generation: 3 -> 3
checksum=f169bb51 (verified)
```

`0x3f3f` is the packed two-sample target/restore qualification. Target and
rollback PLL qualifications are both `3`; the strict host parser independently
accepted all raw restoration invariants.

## Recovery and final state

`pre-hwstub.bin`, `post-hwstub.bin` and `x5-research/build/hwstub.bin` are all
12,692 bytes with SHA-256
`e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`; both
byte comparisons pass.

The worker record's `after` values are the relevant pre-hwstub-jump restoration
checkpoint. A later read from recovered hwstub shows `CPPCR1=48090006`, while
`I2SCDR=c000000e`, `I2SCR=00000010` and `I2SDIV=00000003`. That later
`CPPCR1` is recovery-entry state after `audiohw_close()` disables PLL1, not a
failure of the worker rollback recorded immediately before the jump.

Player end state: hwstub 4.3/JZ4760(B), `fee1:dead`, attached to WSL.

## Evidence

- `00-local-package-preflight.log` through `17-final-usb-state.txt`: host
  transcript and full verification evidence.
- `bclk172-record.bin` and `15-record-decode-and-final-hashes.log`: strict
  retained record and decoder output.
- `pre-hwstub.bin`, `post-hwstub.bin`, and `14-post-recovery-compare.log`:
  full protected-recovery proof.
- `final-evidence-review.md`: independent read-only evidence review.

The immutable package `artifacts/usb-mode-selector-v138-bclk/` remains
unchanged; its pre-launch README wording is historical package evidence.
