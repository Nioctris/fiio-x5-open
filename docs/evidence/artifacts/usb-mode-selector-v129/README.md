# USB mode selector v129 — bounded lower-PLL S24_LE/192-kHz retry

Date: 2026-07-22

Status: **offline-verified and packaged; never launched**. Hardware remains safely recovered as `fee1:dead` hwstub 4.3/JZ4760B after v128's rejected first stream and physical ROM recovery.

## One bounded hypothesis

v128's first S24_LE/192-kHz digital-zero alt1 immediately froze UI/HID, then USB disappeared. No active clock/DMA telemetry was obtained. The leading hypothesis is its unbounded wait for PLL1 lock after requesting 516 MHz.

v129 changes only that transition and its failure containment:

- fresh PID `0525:a4ba`, Windows profile `RockboxUAC2S24Direct192Safe`;
- direct HS192 requests PLL1 172 MHz, MCLK divisor 7, BCLK divisor 2;
- this uses the same exact M/N programming as the repeatedly validated 86-MHz 48/96-kHz clock, changing only OD from 8 to 4;
- both new-lock and enabled-previous-PLL rollback waits are bounded to 1,000,000 polls;
- failed lock restores the prior CPPCR1 programming, never changes I2S dividers, and resumes/unmutes only if the prior enabled PLL is observed locked again;
- if the previous PLL was disabled or fails to relock, failure remains silent;
- failed clock setup releases direct ownership, leaves alt0, stalls SET_INTERFACE alt1, and never arms isochronous OUT.

The HS192/FS48 descriptors, 150/294-byte endpoint limits, eight-packet 1,200-byte grouping, 128-entry ring, 48-ms prebuffer, S24 expansion, direct DMA, visualization policy, local rates, storage, LCD, wheel, metadata and recovery behavior are unchanged from v128. Local `HW_SAMPR_CAPS` remains 44.1/48/88.2/96.

## Clock contract

```text
PLL1 request 172 MHz
MCLK divisor 7 -> 24.571428 MHz (about 128fs)
BCLK divisor 2 -> 12.285714 MHz (64fs)
LRCLK           -> 191,964.286 Hz (-186.012 ppm)
```

The 172-MHz PLL calculation is exact at 12-MHz XTAL: M=172, N=3, OD=4. The validated 86-MHz request uses the same M/N with OD=8.

On success, the unchanged direct sink expands packed USB S24_LE into low-24-bit aligned 32-bit words and uses OSS24/PACK16=0/SWDH32/DWDH32/DS32 with physical FIFO destination `0x10020034`. Normal stop still restores the validated 48-kHz clock and disabled OSS16/PACK16=0/SWDH32/DWDH16/DS16BYTE baseline outside IRQ-disabled DMA teardown.

## Offline evidence

- clean final rebuild; only established unused-function warnings (`pll0_init` and dormant LCD probes);
- S24 vectors, direct lifecycle/failure rollback, microframe, prebuffer, compiled descriptors and X5 Link tests passed;
- full verifier ended `PORT VERIFICATION PASSED`;
- exact compiled UAC2 topology remains 118-byte Audio / 152-byte HID composite, HS MPS150/interval1 and FS MPS294/interval1;
- ELF entry `0x80004000`, MIPS32 o32 soft-float;
- no undefined symbols and no linked NAND write/erase/program symbol;
- disassembly confirms 172,000,000 (`0x0a408300`), 1,000,000-poll bound (`0x000f4240`), rollback branch and conditional resume/unmute;
- first independent review returned GO for build; a later review found disabled-old-PLL could unmute without lock; that blocker was fixed; final rereview returned GO for clean packaging and a controlled RAM-only zero launch.

## Artifact hashes

```text
585fb7a4947d9c2a87fc912acce6a0a64b792005b9d7b5564a6c5081cd4a480c  rockbox.elf
8977feaeebde5858fb6d90f3627cf174023dd3f4c83f54ba22f81bee717f145b  rockbox.x5
8ea5fc000766f0c4cacd2250274f805410b111daf4fc87d24ee5eb428d6320ea  rockbox.zip
```

Sizes: ELF 1,375,604 bytes; X5 1,142,184 bytes; ZIP 3,059,084 bytes.

## Mandatory RAM-only live contract

1. Confirm `fee1:dead` and compare all 12,692 recovery bytes to SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.
2. Upload and read-compare all 1,142,184 packaged image bytes before jumping to `0x80004000`.
3. Verify fresh healthy Windows `0525:a4ba` UAC2/composite/HID binding and responsive idle HID diagnostics.
4. First and only initial alt1 is the existing 30-second packed-S24/192-kHz digital-zero file at low gain. No music/nonzero signal.
5. Immediately require responsive UI/HID and live PLL1=172 MHz, MCLK/BCLK/LRCLK contract, OSS24/PACK16=0, DWDH32/DS32, physical `DTAR=0x10020034`, and zero packet/group/ring/depletion/allocation errors. If alt1 is rejected, confirm UI/HID remains alive and stop; do not retry.
6. Stop before any audible stream. Require alt0 physical 48-kHz clock, OSS16/PACK16=0, disabled DMA, DWDH16/DS16BYTE and responsive UI/HID.
7. Return to Dev, preserve counters, request controlled hwstub recovery and compare all 12,692 bytes exactly.

Stop immediately for UI/HID delay, failed diagnostic, missing USB identity, noise or nonzero counters. v128 must never be relaunched. No `fast-on`, `sdprobe`, card/NAND write, music, visualization, 176.4 kHz, DoP or DSD action belongs in this first run. Listening still cannot prove the low eight SDATA bits.

`source-current/` is authoritative. `source-v128-to-v129.patch` is a directory diff against v128's captured subset; `system-jz4760.c` appears as a full added file because v128 did not capture it.
