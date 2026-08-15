# USB mode selector v127 — direct true S24_LE at 48 kHz

Date: 2026-07-21

Status: **offline-verified, packaged, never launched**. Hardware is safe recovered `fee1:dead` after v126.

## Scope

v127 is the first true 24-bit candidate. It exposes exactly stereo packed S24_LE at 48,000 Hz under fresh PID `0525:a4b8`. It does not expose 16-bit, 44.1/88.2/96/176.4/192 kHz, DoP or DSD.

UAC2 format is subslot 3 / resolution 24. HS is MPS42 at 125 us; FS/other-speed is MPS294 at 1 ms. Eight ordered HS completions retain the validated one-ms ring timebase.

Each three-byte little-endian sample is expanded without arithmetic, clipping or sign conversion into the low 24 bits of one aligned 32-bit word. Interleaved L/R order is retained. The direct sink bypasses Rockbox's 16-bit DSP and mixer and programs the v126-derived target contract:

```text
OSS=24, PACK16=0, SWDH=32, DWDH=32, transfer unit=32-bit
physical AIC FIFO target=0x10020034
```

The ring remains 128 one-ms entries and starts after 48 entries. A transient depletion emits exactly 96 aligned zero words (one stereo 48-kHz millisecond) until another 48-ms prebuffer is available.

## Exclusive ownership and teardown

Alt1 first stops ordinary PCM, then atomically claims the PCM/AIC DMA sink. Ordinary sink frequency/start/stop operations are suppressed while owned; lock/unlock accounting remains balanced. The DMA IRQ dispatches the direct callback before ordinary PCM. Repeated SET_INTERFACE to the current alternate is idempotent.

Alt0/disconnect masks the DMA channel IRQ, halts DMA, boundedly drains the AIC FIFO, disables replay, flushes, restores `OSS=16/PACK16=0`, clears stale `TT/CT/AR/HLT` channel/controller state, zeros DCCSR, disables the channel clock, releases ownership, then calls `pcm_play_stop()` to clear any suppressed ordinary request. Local playback is allowed only afterward.

The USB recorder is disabled rather than writing falsely labelled 16-bit WAV files. S24 peak meters remain zero in this candidate.

## Offline evidence

- packed vectors preserve `000000`, `000001`, `7fffff`, `800000`, `ffffff`, asymmetric L=`000123` / R=`fffedc`;
- microframe tests cover legal 30/36/42-byte packets, ordinary 288-byte and maximum 336-byte groups, malformed isolation and sequential 8+8;
- lifecycle test covers ownership guards, balanced locks, aligned start, direct-first IRQ, FS modulo-six path, idempotent alternate transitions, masked stale-state teardown and restoration order;
- compiled descriptor test proves S24/48-only topology, HS42/1 and FS294/1;
- build, X5 Link tests and full verifier passed: `PORT VERIFICATION PASSED`;
- three review rounds: first found PCM ownership, second found stale IRQ/lock/repeated-alt races, final rereview found no blocker after fixes;
- MIPS soft-float, entry `0x80004000`, no undefined or NAND mutation symbols.

Versus v126, recorder removal reduces BSS by 1,086,560 bytes. Final sizes: ELF 1,375,444 B; X5 1,141,544 B; ZIP 3,059,225 B.

## Hashes

```text
3430b9cc345b7e2b26959df4fb679eadbacfda4db489bee645be6507508f30de  rockbox.elf
8f3d07e498b9e83c2f9d73d6201b67bf9b2ad7bb95a38f17e22e16b22dbad54c  rockbox.x5
c313ec910ab4431f06c353d44d62e3aea3d9852770e8fd11a21ba793592f0cbd  rockbox.zip
```

## RAM-only silent-first contract

1. Compare all 12,692 recovery bytes and all 1,141,544 payload bytes before entry.
2. Verify native Windows profile `RockboxUAC2S24Direct`, fresh `0525:a4b8`, and a single 24-bit/48-kHz format.
3. **First stream must be digital zero at low device gain.** Before any audible test, capture two `dma-diag` and `audio-diag` snapshots. Require OSS24, PACK16=0, SWDH32/DWDH32, DS32, physical DTAR `0x10020034`, no packet/group/ring/depletion errors, and subjective silence.
4. Stop the stream/alt0. Require OSS16, PACK16=0, no enabled direct DMA, and no stale completion/error flags.
5. Repeat alt1/alt0 once with zero data to test ownership and idempotence.
6. Only then play a low-level 24-bit/48-kHz file. Stop immediately for full-scale noise, channel swap, severe distortion, UI/USB loss or any counter growth.
7. Listening does **not** prove the low eight bits. A logic-analyser SDATA capture using L=`0x000123`, R=`0xfffedc` is required before calling the path bit-perfect.
8. Switch to Dev, capture final counters, recover to hwstub, compare all 12,692 bytes. Before later local playback qualification, verify the restored v126 OSS16/DWDH16 contract.

No `fast-on`, `sdprobe`, storage/NAND write, high-rate extension, 44.1 kHz, DoP or DSD belongs in this run.

`source-current/` is authoritative. The patch uses immutable v126/v125/v122 snapshots where available, HEAD for the previously unchanged PCM driver, and a reconstructed v126 UI baseline containing the already accepted LCD telemetry.
