# USB mode selector v118 — 88.2/96 kHz PCM over USB

Date: 2026-07-20

Status: **offline-only; built, reviewed and packaged; never launched; native Windows and X5 hardware validation pending**.

v118 is based on immutable v117. v117 remains the fixed-gain/HID/X5 Link offline baseline, while v116 remains the latest live audio/recovery baseline.

## Single bounded extension

The DAC profile now advertises stereo **16-bit PCM** at 44.1, 48, 88.2 and 96 kHz under fresh PID `0525:a4b1`.

- Endpoint descriptor and allocation increase from 192 to 384 bytes per 1 ms.
- 384 bytes exactly covers 96,000 samples/s × 2 channels × 2 bytes and remains below the JZ4760 direction FIFO size of 512 bytes.
- 88.2/96 kHz reuse the existing 44.1/48-kHz PLL/MCLK families and change only the AIC BCLK divider from 4 to 2, retaining 64fs BCLK.
- Actual calculated rates are 88,194.444 Hz (-63 ppm) and 95,982.143 Hz (-186 ppm), preserving the accepted base-family errors.
- UAC fixed DAP gain, media HID and X5 Link semantics are unchanged.

This is not 24-bit, 176.4/192 kHz, UAC2 or DSD. Those require separate AIC/DMA/USB scheduling work; native DSD also requires proof that the PCM1792A DSD pins are routed and controllable on the X5 PCB.

## Recorder rate-transition fix

Review found that a USB sample-rate change could mix new-rate PCM into the previous WAV, including while a recording was still preparing its header. v118 now:

- serializes accepted `SET_CUR` and expected-rate recorder start through one mutex;
- stops active capture before changing the rate index/clock;
- refuses a stale queued start, removes its empty header-only file and reports `EAGAIN` rather than restarting after a queued user stop.

Final independent functional review reported no remaining offline blocker.

## Offline verification

- ELF32 little-endian MIPS R3000, entry `0x80004000`, soft-float;
- no undefined symbols or NAND write/erase/program/flash symbols;
- protected recovery map and audited hwstub hash pass;
- exact four-rate UAC capability and 384-byte descriptor/allocation checks pass;
- all four clock cases remain below 250 ppm;
- ZIP contains 39 codecs and embeds the exact image;
- six X5 Link tests and self-test pass;
- final verifier ends `PORT VERIFICATION PASSED`.

```text
698a83c6d6ebb9cef98515ee2e89b9e0287508411949d82c1a60193e72829253  rockbox.elf
791af495391609029713c05bb463859b038adfd5f119870b69428773c6afa1f3  rockbox.x5
8af666e56242971504b30db5f3b6ee5e95d12af2806f23c08e7cf797dfaffc6c  rockbox.zip
```

Sizes: ELF 1,375,092 B; X5 1,141,460 B; ZIP 3,059,140 B.

## Future RAM-only live contract

1. Fresh physical ROM, validated self-test, park and hash the complete recovery hwstub.
2. Upload and compare every v118 byte before jumping to `0x80004000`.
3. Require Windows enumeration as `0525:a4b1` Audio + Consumer HID + vendor HID.
4. Test 44.1, 48, 88.2 and 96 kHz individually, then bounded transitions in both directions.
5. Monitor packet histogram, queue extrema, dropped/underflow/overflow counters and PIO/CPU margin.
6. Verify fixed DAP gain, media controls, X5 Link and recorder split/cancellation behavior.
7. At 96 kHz, qualify SD recording separately; the 1 MiB ring covers about 2.73 s of blocked writes.
8. Controlled audio-quiesced recovery and full 12,692-byte stub hash comparison.

No firmware launch, card write or NAND operation occurred during v118 development.
