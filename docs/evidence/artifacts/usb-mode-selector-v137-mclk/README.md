# USB mode selector v137 — fail-silent PLL172 MCLK-only diagnostic

Date: 2026-07-22

Status: **offline-verified and immutably packaged; never launched.** Package
review passed, but it has no hardware authorization. Explicit later approval is
required before any player operation.

## Identity

Authoritative application build: `build/usb-mode-selector-v137-mclk/`.
Matching stage-2 verifier build:
`build/usb-mode-selector-v137-mclk-bootloader/`.

```text
69eb831b73bd2efa0d28b7a4a7ec889f55745e0ae75360df2588158a67b7a2da  rockbox.elf
b4a9b462fdcccfcbc415e5b7a0bc18f9fe0b48dc8a90997faf2483cf8ab1bd8d  rockbox.bin
b4a9b462fdcccfcbc415e5b7a0bc18f9fe0b48dc8a90997faf2483cf8ab1bd8d  rockbox.x5
cc3fff9dd92ad577261b317c2f4fb7b1e53238afcd8976b71d7d0d04be838988  rockbox.zip
1d2110d2d59c601fb11cbb9308199519d4d422e87c1fb2eb3002f5db01a96810  bootloader.elf
c7677acbe0b99b00804ddef00c4cd6ce1a5b95fa2f530008866ff6f139c22053  bootloader.bin
```

Sizes: application ELF 1,385,088 bytes; RAM image 1,151,176 bytes; ZIP
3,064,648 bytes. ZIP member `.rockbox/rockbox.x5` equals standalone
`rockbox.x5` byte-for-byte.

v134-v136 are immutable, never-launched, offline predecessors and are not this
candidate: v134 reopened BCLK before restored-CDR validation; v135 lacked an
in-code command gate; v136 did not explicitly fail-silent on timeout/ambiguity.

## Narrow v137 experiment

The two raw preflight samples must be exact:

```text
CPPCR1=480900c5  I2SCDR=c000000e  I2SCR=00000010
```

With AIC/DMA quiesced and BCLK stopped, only I2SCDR changes to `c0000006`
(same PLL/PLL1 selection, divider `/7`); CDR/I2SCR are read twice at 100-us
spacing. Source then detaches to `40000006` before raw CPPCR1 rollback from
`560e0080`. It does not write AIC I2SDIV, OSS, FIFO, DMA, endpoint or UAC
stream state, and it never accesses card/NAND/filesystem/audio paths.

v2 retained evidence is magic `4d313734`, version 2, 64 words/256 bytes,
terminal phase 18. Word 37 must be `0xf` for MCLK/BCLK-stop qualification;
host acceptance also requires raw baseline, unchanged USB generation and exact
final state restoration.

## Complete fail-silent policy

The v135 BCLK repair remains: STPBK before saved CDR/CE restore; stopped-core
validation; only a fully qualified candidate may restore/read baseline STPBK;
then full non-GPIO validation; only then PA25/PB12 restoration.

**v137 completes non-PASS containment.** TARGET_TIMEOUT and
PASS_AMBIGUOUS now explicitly call `pll172_fail_silent()` after stopped-core
restoration. Every post-mutation non-PASS path therefore asserts PA25/PB12
mutes, clears AIC replay/TDMS, sets STPBK, selects external I2S source and
strobes CE. The source and linked ELF reviews verify timeout/ambiguity reach the
same helper tail; they cannot reopen BCLK or GPIO first.

## Monitor whitelist

Before sync/filesystem dispatch, only these monitor commands are accepted:

```text
ping
help
hwstub
mclk172-*
```

Everything else returns `ERR mclk172-command-locked`, including Fast-PIO, SD,
Files, DAC/audio, GPIO/headphone, key/framebuffer and filesystem commands.
Compiled help exposes only this whitelist. `hwstub` still obeys active-worker
safety checks.

## Offline evidence

- Normal and stage-2 builds passed with only inherited unused-function warnings.
- Entry is `0x80004000`, MIPS32/o32 soft-float; application/bootloader have no
  undefined symbols or NAND destructive-symbol matches.
- Preflight, parser, v2 decoder, model, structural and compiled
  Serial-only/whitelist tests passed; full verifier ends `PORT VERIFICATION PASSED`.
- v136→v137 comparison finds zero changed non-diagnostic object files. Only
  `pll172-diag-fiio-x5.o` changes; v136 debug whitelist object is byte-identical.
- The source snapshot includes the 252-byte historical v130 decoder fixture,
  SHA-256 `4038f3ab4d29f7e9e59806f802a3a55ea410781eaf940828031a5572d8fced94`.

`mclk-contract.md`, `reviews/source-review.md`, disassembly, audit/test logs,
focused source snapshot and source patch retain the evidence.

## Still unqualified / future gate

No offline result proves physical MCLK/BCLK waveform behavior, CPM forward
progress under a wedge, analog mute behavior, AIC/DAC/DMA, 192 kHz, UAC,
playback, audio quality or bit-perfectness. NAND write/erase/format/flash is
always prohibited.

Any separately authorized single run must use physical ROM/power reset, empty
cards and disconnected analog outputs; full 12,692-byte parked-hwstub comparison
(SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`),
full 1,151,176-byte image upload/readback at `0x80004000`, exactly one
preflight/ARM/token-matched GO/terminal retrieval sequence, and immediate
recovery comparison. Never retry or issue any other command.
