# USB mode selector v128 — direct S24_LE at HS 192 kHz

Date: 2026-07-21

Status: **offline-verified and packaged; never launched**. Hardware remains safely recovered as `fee1:dead` hwstub 4.3/JZ4760B after v127.

## One bounded feature

v128 extends v127's validated exclusive packed-S24 direct sink to exactly 192,000 Hz when the device enumerates at USB High Speed. It retains a truthful 48,000-Hz fallback at Full Speed, where S24/192 would exceed the 1,023-byte isochronous limit. It uses fresh PID `0525:a4b9` and Windows profile `RockboxUAC2S24Direct192`.

No visualization, local-playback rate, DSP/mixer, gain, storage, LCD, wheel, metadata, DoP, DSD, 176.4-kHz or recovery feature was added. `HW_SAMPR_CAPS` intentionally remains 44.1/48/88.2/96 so local Rockbox playback cannot select unqualified 192 kHz.

## USB and buffer contract

- UAC2 stereo Type-I packed S24_LE: subslot 3, resolution 24.
- Actual HS clock `CUR/RANGE`: exactly 192,000 Hz.
- Actual FS clock `CUR/RANGE`: exactly 48,000 Hz.
- Opposite-speed or other SET_CUR rates are rejected, and rate change while alt1 is rejected.
- HS endpoint: MPS150, interval 1 (125 us). Nominal packet is 144 bytes; one stereo-frame tolerance is 150.
- Eight ordered HS completions: 1,152 bytes nominal, 1,200 maximum, expanded to 1,536/1,600 bytes in a 4,096-byte aligned slot.
- FS endpoint/allocation: MPS294, interval 1 ms, nominal 288 bytes at 48 kHz.
- Ring remains 128 one-ms entries; start/restart threshold remains 48 entries = 48 ms.
- Depletion silence is one exact stereo millisecond: 384 32-bit words at HS192, 96 at FS48.

## Direct clock and DMA contract

The direct logical USB rate is separate from `hw_freq_sampr[]`. At HS192 the X5-specific clock setter uses:

```text
PLL1 request 516 MHz
MCLK divisor 21 -> 24.571428 MHz (about 128fs)
BCLK divisor 2  -> 12.285714 MHz (64fs)
LRCLK            -> 191,964.286 Hz (-186.012 ppm)
```

The v127 data path is unchanged: packed USB S24_LE expands bit-preservingly into low-24-bit 32-bit words, bypasses the 16-bit DSP/mixer, and uses OSS24/PACK16=0/SWDH32/DWDH32/DS32 with physical AIC FIFO target `0x10020034`.

Every alt0/disconnect teardown, including a stream that never reached prebuffer, first retires direct DMA under IRQ exclusion and restores the disabled ordinary OSS16/PACK16=0/SWDH32/DWDH16/DS16BYTE command. It then restores the 48-kHz PLL/dividers outside the IRQ-disabled region while exclusive ownership is still held, releases ownership, and clears any suppressed ordinary PCM request.

## Offline evidence

- clean final rebuild with no new warning;
- exact S24 expansion vectors passed;
- sequential microframe tests passed for 144/150/138-byte packets, 1,152/1,200-byte groups and overflow isolation;
- direct lifecycle test passed speed gating, 384/96-word silence, never-started restore, clock ordering, OSS16/DWDH16 restoration and no local `SAMPR_CAP_192`;
- compiled descriptor test passed exact 118-byte UAC2 Audio / 152-byte HID composite topology, HS150/1, FS294/1 and compiled 1,200-byte group;
- prebuffer and eight X5 Link parser tests passed;
- full verifier ended `PORT VERIFICATION PASSED`;
- ELF entry `0x80004000`, MIPS soft-float, no undefined symbols and no linked NAND program/erase/flash entry point;
- independent final review found no technical blocker and returned GO for offline packaging.

Compiled object sizes: `hs_group_buffer=0x4b0` (1,200), `direct24_silence=0x600` (1,536).

## Artifact hashes

```text
22882736724f8a858031031fa992a0b9355e03b63121c714c8f713529ff83582  rockbox.elf
7a194e3ccd265652006f0d3b2607161d7b623f21b69e7fbad007d78a63db41c1  rockbox.x5
808c3a462fcd75b1375ff8161ed98f54a72c65b941f9b3117fed8ab1a8fd04ba  rockbox.zip
```

Sizes: ELF 1,375,524 bytes; X5 1,141,640 bytes; ZIP 3,059,088 bytes.

## Mandatory RAM-only live contract

1. Confirm current `fee1:dead`; compare all 12,692 recovery bytes to audited SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.
2. Upload and read-compare all 1,141,640 payload bytes before jumping to `0x80004000`.
3. Verify fresh Windows profile `RockboxUAC2S24Direct192`, healthy Microsoft `usbaudio2`/composite/HID, actual High Speed, S24/192-only clock range, endpoint MPS150 and interval1.
4. First alt1 test is digital zero at low device gain. Before audible playback require live: frequency192000, OSS24, PACK16=0, SWDH32/DWDH32, DS32, physical DTAR `0x10020034`, PLL/MCLK/BCLK/LRCLK matching the contract, and zero packet/group/ring/depletion/allocation errors.
5. Stop alt1 before any music. At alt0 require frequency remains logically192000 for UAC2, physical clock restored to 48-kHz baseline, OSS16/PACK16=0, disabled DMA, DWDH16/DS16BYTE, and no stale TT/CT/AR/HLT state.
6. Repeat a bounded zero alt1/alt0, including one stop before 48-ms prebuffer if host tooling permits.
7. Only then play low-level S24/192. Stop immediately for full-scale noise, channel swap, distortion, USB/UI loss, queue drift or any counter growth. Capture two in-stream snapshots at least 15 seconds apart.
8. Switch to Dev, preserve final counters, request controlled hwstub recovery, and compare all 12,692 bytes exactly.

Listening does not prove the low eight SDATA bits. No “bit-perfect” claim is allowed without digital capture. Fixed-clock adaptive transport is about -186 ppm; a short clean run does not qualify a long soak. FS48 fallback, local playback after restore and repeated ownership stress remain separate qualifications.

No `fast-on`, `sdprobe`, card/NAND write, 176.4 kHz, visualization, DoP or DSD action belongs in this run.

`source-current/` is authoritative. `source-v127-to-v128.patch` is a directory diff against v127's captured source subset; `audiohw-fiio-x5.c` appears as a full added file because v127 did not need to capture that previously unchanged file.
