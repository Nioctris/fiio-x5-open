# v137 MCLK /7 with BCLK stopped — live result

Date: 2026-07-22

**Result: accepted only for the narrow register-level MCLK experiment; v137 is
exhausted and must not be relaunched.** It does not validate an electrical
waveform, analog behavior, audio, BCLK divider, AIC I2SDIV, OSS24, DMA, UAC or
192 kHz.

## Scope and physical preconditions

The operator confirmed both SD cards were removed and analog outputs were
disconnected, then performed the required physical ROM/power reset. Host
preflight observed shared ROM `601a:4760` at USBIPD bus <BUSID>. The run used
only the DDR/hwstub RAM chain, MCLK monitor whitelist and immediate recovery:
no SD, storage, Files, audio, UAC, DMA, GPIO, Fast-PIO or NAND command was
issued.

## Exact launch/recovery chain

```text
DDR stage SHA-256: bf37699aa81b9b40df5610cc2dd1818908213f5970a461595d6793e99bc0e372
v137 image SHA-256: b4a9b462fdcccfcbc415e5b7a0bc18f9fe0b48dc8a90997faf2483cf8ab1bd8d
v137 image size:   1,151,176 bytes
hwstub SHA-256:    e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5
hwstub size:       12,692 bytes
```

1. ROM reported `JZ4760V1`; validated DDR stage started hwstub 4.3,
   `JZ4760(B)` revision B.
2. Cold read-only `CPPCR1` was exactly `480900c5`.
3. Audited hwstub was parked and fully verified at `0x82000000`; an independent
   12,692-byte pre-run readback SHA/cmp was exact.
4. v137 was uploaded/read-compared in full at `0x80004000`, then jumped RAM-only.
   Dev enumerated as `0525:a4aa`.
5. One MCLK preflight was exact:
   `CPPCR1=480900c5/480900c5`, `I2SCDR=c000000e/c000000e`,
   `I2SCR=00000010/00000010`.
6. Exactly one ARM returned token `<TOKEN>`; exactly one matching GO queued the
   worker. One terminal retrieval returned strict PASS. No retry occurred.
7. Immediate `hwstub` recovery returned `fee1:dead`. Independent full post-run
   readback matches both the pre-run copy and audited image byte-for-byte.

## Retained v2 record

`mclk172-record.bin` is 256 bytes, SHA-256
`5000121c3abc2223037f90a81c9981bc5fd40df93603fa59095dff7d2ffee156`.

```text
magic=4d313734 version=2 sequence=1
state=4 PASS; phase=18 TERMINAL; error=00000000; token=<TOKEN>
before:   CPPCR1=480900c5 I2SCDR=c000000e I2SCR=00000010
MCLK/BCLK-stop qualification=0000000f
target:   CPPCR1=560e0084 qualification=00000003 polls=0000256f
rollback: CPPCR1=48090084 qualification=00000003 polls=00002632
after:    CPPCR1=480900c5 I2SCDR=c000000e I2SCR=00000010
USB generation: 3 -> 3
checksum: 2b1919e3 (verified)
```

The volatile target/rollback low status bits account for `...84`; the strict
host masks those documented bits and accepted the target/rollback lock records.
Qualification `0xf` attests two CDR and two stopped-BCLK readbacks while MCLK
was selected. It is register-level evidence, not oscilloscope proof of MCLK or
BCLK pins.

## Recovery result

Both `pre-hwstub.bin` and `post-hwstub.bin` are 12,692 bytes and have the exact
audited SHA-256 above; both `cmp` checks pass. The player is safe at
`fee1:dead`, attached to WSL.

## Evidence files

- `01-rom-ddr-hwstub.log` through `24-evidence-decode-result.txt`: exact host
  transcript.
- `mclk172-record.bin` and `23-record-decode-and-final-hashes.log`: retained
  strict v2 evidence and decoding.
- `pre-hwstub.bin`, `post-hwstub.bin` and `21-post-recovery-compare.log`:
  protected-recovery proof.
- `final-evidence-review.md`: independent read-only evidence verdict.

The immutable package `artifacts/usb-mode-selector-v137-mclk/` is deliberately
unchanged after launch. Its pre-existing review prose count typo (70 vs final
71 manifest entries) remains documented separately and has no payload/evidence
impact.

## Next discriminator

A new separately reviewed candidate may isolate only BCLK-divider behavior.
It must not reuse/relaunch v137 and must retain physical reset, empty-card,
disconnected-analog, full upload/readback and exact recovery requirements.
