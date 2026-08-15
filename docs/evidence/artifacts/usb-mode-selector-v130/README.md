# USB mode selector v130 — Dev-only unloaded PLL172 diagnostic

Date: 2026-07-22

Status: **offline-verified and immutably packaged; never launched**. This packaging decision is not hardware authorization. The player remains safely recovered as `fee1:dead` hwstub 4.3/JZ4760B; v128 and v129 remain rejected and must never be relaunched.

## One bounded discriminator

v128 and v129 both froze on their first S24_LE/192-kHz alt1 transition before useful active telemetry. v130 does not advertise or execute UAC, 192 kHz, an audio stream, a divider change, a FIFO/endpoint operation, or DMA. It asks only whether PLL1 can make one unloaded excursion from the inherited locked state to exact raw tuple `0x560e0080` (172 MHz) and back while the consumer is safely detached.

The compiled USB profile is hard-locked before attach to Dev PID `0525:a4aa` with only CDC Serial enabled. MSC, HID, Audio and Charging drivers are disabled. `pll172-go` only queues a semaphore; a dedicated worker waits 500 ms before any diagnostic MMIO.

## Safety envelope and one-shot protocol

1. `pll172-arm` permanently reserves the experiment until reboot, validates Dev/host/recovery-stub/audio/DMA/GPIO/PLL state, and returns one token.
2. `pll172-go TOKEN` accepts that token once and replies `QUEUED` before worker MMIO.
3. The worker repeats prerequisites, captures retained evidence, and atomically closes reset-generation races before its first mute write.
4. It asserts PA25/PB12 mute, clears AIC replay/TX request, stops BCLK, and selects EXCLK with `I2SCDR.I2CS`; no divider value changes.
5. Every safety gate and DMA-idle condition is read back. A final IRQ-masked generation/readiness gate spans the target `CPPCR1` write and CPCCR.CE.
6. Target and rollback use at most 1,000,000 polls and 100 ms, require programming-field agreement, a low observation, then two high samples separated by 100 us.
7. Reset during target/rollback cannot cross restoration. Any rollback, restoration, quiescence or lifecycle failure reasserts the complete fail-silent envelope.
8. A post-mutation UDC-reset hook immediately reapplies fail-silent. Pre-mutation reset remains a zero-diagnostic-write refusal.

A 63-word/252-byte checksummed record at uncached `0xa1fff000` retains phase/complement, arm and terminal USB generations, thread/CP0 context, PLL/clock, full requested AIC/DMA/IRQ/GPIO before/after state, and lock qualification. `pll172-record` saves any coherent terminal evidence. `pll172-require-pass` also requires two identical live-generation status snapshots, exact checksum/header/error agreement, state `PASS`, both fresh/stable locks and all restoration invariants; it exits nonzero after saving any non-accepting record.

`PASS_AMBIGUOUS`, `TARGET_TIMEOUT`, `ROLLBACK_TIMEOUT`, `REFUSED`, `LIFECYCLE_FAILED`, invalid evidence, USB reset, or identity loss are not accepting.

## Explicitly absent

- no UAC/Audio/HID/MSC/Charge interface;
- no SET_INTERFACE/alt1 path and no isochronous endpoint;
- no 192-kHz advertisement or PCM data;
- no `AIC_I2SDIV` or I2S divider-value write;
- no replay/BCLK start, FIFO access, `AIC_DR`, DMA programming or buffer access;
- no storage/card/NAND operation;
- no second tuple or retry.

A future strict PASS would qualify only this unloaded detached-consumer PLL172 excursion. It would not qualify 192-kHz USB, div2/BCLK, AIC/DAC, DMA, playback, audio quality, or bit-perfect 24-bit output.

## Offline evidence

Exact build: `build/usb-mode-selector-v130-package/`.

- clean configure/build/ZIP; only six inherited unused-function warnings (`pll0_init` and dormant LCD probes), no v130 warning/error;
- model, structural, compiled Serial-only, S24, direct-lifecycle, microframe, prebuffer, compiled-UAC2 regression and X5 Link tests passed;
- full verifier ended `PORT VERIFICATION PASSED` and ZIP embeds the exact standalone image;
- ELF entry `0x80004000`, ELF32 little-endian MIPS32/o32 soft-float;
- `audiobufend=0x81fff000`, below parked recovery at `0x82000000`;
- undefined-symbol and NAND-mutation-symbol reports are empty;
- package disassembly confirms IRQ-mask → generation/readiness → no-target failure or target → CE → IRQ restore ordering;
- two independent final audits returned packaging GO for these exact bytes.

## Artifact hashes

```text
ba6ded1040e22ea033e6cd8633715600c7e859b3ec049d9ddf2efffa0221f86e  rockbox.elf
34f1841e1bd03ccfdf7eb7d01d9ad605cbd65df2771788cbc6b9226e94fd22d0  rockbox.x5
72692339009ef0f04e07eb13c56c0d467a7b73560a5d2d09389df378191e9bfa  rockbox.zip
```

Sizes: ELF 1,385,084 bytes; X5 1,150,024 bytes; ZIP 3,063,572 bytes.

`source-current/` is authoritative. `source-working-tree.patch` records tracked working-tree deltas; new/untracked diagnostic files are carried in full under `source-current/`. Build, verifier, disassembly, ABI/symbol and review evidence is included beside the binaries.

## Conditional one-run RAM-only contract

**Do not execute this contract until a separate review of this packaged artifact returns hardware GO.** If that GO is obtained:

1. Confirm WSL sees only `fee1:dead`. Keep TF/card and NAND untouched. Do not use `fast-on`, DAC, Files, playback, GPIO probes or `sdprobe`.
2. Compare all 12,692 recovery bytes to SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.
3. Upload `rockbox.x5` to RAM and read-compare all 1,150,024 bytes before the jump to `0x80004000`.
4. Require Dev `0525:a4aa`, only CDC Serial descriptors, healthy ping/UI/buttons/LCD, and physically leave the USB cable untouched throughout. Any reset, identity loss, cable disturbance, sound, state refusal or diagnostic anomaly ends the test without retry.
5. Run `pll172-arm` exactly once and save its token/status. Run `pll172-go TOKEN` exactly once. Never issue a second GO or another clock tuple.
6. If CDC survives, immediately run `pll172-require-pass x5-research/v130-pll172-live/pll172-record.bin`. Only `accepting=1` is positive. Save status, binary record, decoder output and hashes.
7. `TARGET_TIMEOUT` with exact rollback is a clean negative and ends PLL172/192 work. `PASS_AMBIGUOUS` is inconclusive. Any other failure rejects v130 and leaves this line ended.
8. On strict PASS, immediately request controlled `hwstub` and compare every one of the 12,692 bytes again. If CDC is lost, use physical ROM recovery once, then inspect retained RAM only if still available; missing retained data is inconclusive.

A CPPCR1 or CE MMIO access can still hard-stall before software timeout. Physical ROM remains the ultimate recovery path.
