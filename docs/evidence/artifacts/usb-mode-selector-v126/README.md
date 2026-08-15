# USB mode selector v126 — read-only AIC/DMA contract diagnostic

Date: 2026-07-21

Status: **offline-verified, packaged, never launched**. Hardware is safely recovered in `fee1:dead` after v125.

## Why this precedes 24-bit

The current UAC2 path is genuinely 16-bit: two-byte subslots, 16-bit DSP/mixer output, JZ4760B AIC `OSS=16`, and DMA destination width 16. PCM1792 register 18 is already in 24-bit I2S mode, but that does not preserve USB bits which never existed. Merely advertising 24-bit or globally expanding Rockbox samples would be fake 24-bit.

Stock FW2.6 contains a real 24-bit AIC branch using `OSS=24`, `PACK16=0` and DMA destination width 32. A future true path must unpack packed USB S24_LE into one 24-in-32 word per channel and bypass the 16-bit DSP/mixer. Before changing ownership and widths, v126 records the exact live baseline contract.

## Single bounded change

No descriptor format, rate, clock, USB scheduling, packet grouping, ring/prebuffer, mixer, DMA, AIC, DAC, UI, storage or recovery behavior changes. Fresh PID is `0525:a4b7`.

A new separate GET-only 64-byte HID Feature report ID 6 returns:

- active/playing/alternate/rate/queue;
- `AIC_FR`, `AIC_CR`, `AIC_SR`, `I2SSR`, `I2SDIV`;
- `CPPCR1`, `I2SCDR`;
- AIC TX DMA `DCCSR`, `DSAR`, `DTAR`, `DTCR`, `DRSR`, `DCMD`.

`x5-link.py dma-diag` decodes `OSS`, `PACK16`, DMA source/destination widths and transfer unit. It never reads `AIC_DR`, the FIFO data register. SET_REPORT ID 6 remains unsupported. DMA positions/counts advance asynchronously, so the report is a near-snapshot, not an atomic latch.

## Offline verification

- clean build, `make -q=0`; six inherited unused-function warnings only;
- eight X5 Link parser tests and self-test passed;
- sequential microframe, prebuffer and compiled UAC2 descriptor tests passed;
- full verifier: `PORT VERIFICATION PASSED`;
- final independent review found no blocker and confirmed exact 64-byte layout, 76/160-byte HID descriptor use, GET-only behavior, safe MMIO reads and correct bit decoding;
- 24-bit remains unadvertised; v125 audio behavior is unchanged;
- versus v125: text +520 bytes, BSS +32 bytes, data unchanged.

## Hashes

```text
451948745a6075e35027bf796e045f0e443f9ec6c8f976eac2ae83bb3579ddc4  rockbox.elf
e50e8e6dfaf3e78fe7556c8024000d6abf5f7c07cb8668dc9a6b5190559f920a  rockbox.x5
c15496874731f535b7e63e0c78816eb0f61086f7f16c8ed3f4c7f6d6167cc6fe  rockbox.zip
```

Sizes: ELF 1,380,248 B; X5 1,145,684 B; ZIP 3,061,344 B.

## RAM-only test contract

1. Full 12,692-byte recovery precheck and full 1,145,684-byte image readback.
2. Healthy native Windows profile `RockboxUAC2DmaDiag` under `0525:a4b7`.
3. During active 48-kHz playback, collect two `dma-diag` and `audio-diag` snapshots.
4. Expected baseline: `OSS=16`, DMA destination width 16, `DTAR=0xb0020034`, valid AICOUT request and stable control fields. Record actual `PACK16`, source width and transfer unit rather than assuming them.
5. Repeat one 96-kHz snapshot only to confirm widths are independent of rate; audio behavior must remain v125-equivalent.
6. Stop on any transport counter growth, severe sound, UI/USB loss or unexpected control mutation.
7. Controlled Dev→hwstub recovery and complete 12,692-byte comparison.

This candidate does not prove 24-bit and must not be described as such. The next write candidate requires a separate reviewed direct 24-in-32 sink, initially 48 kHz only, plus digital SDATA proof before any bit-perfect claim.

No `fast-on`, `sdprobe`, NAND/card write, AIC/DMA write, 24-bit advertisement, high-rate extension, DoP or DSD action belongs here.

`source-current/` is authoritative. The patch uses immutable v125 snapshots where available and immutable v124 snapshots for files unchanged in v125.
