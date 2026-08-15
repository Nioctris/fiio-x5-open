## Review

### Verdict and ranking

1. **Option A — conditional GO; this is the next single discriminating candidate.** Build v130 as a Dev-only, one-shot `PLL1 172 MHz -> exact prior PLL1` probe. It must not advertise UAC/192 kHz, configure 192-kHz dividers, arm USB isochronous OUT, or start AIC/DMA.
2. **Option B — NO-GO for v130.** The premise that the present transition is not in thread context is false: transfer completions are consumed by `usb_thread` (`firmware/usb.c:532-555`), EP0 is dispatched there (`firmware/usbstack/usb_core.c:512-535`), and `SET_INTERFACE` synchronously invokes the class callback before ACK (`firmware/usbstack/usb_core.c:753-773`). The current callback then synchronously claims PCM and changes the clock before arming OUT (`firmware/usbstack/usb_audio.c:1310-1332,1365-1400`). Moving work to another thread would change **which** thread runs it, but would not yet isolate clock hardware from alt1 lifecycle; it also introduces control-transfer completion, cancellation, bus-reset, disconnect, and alt0 races.

**GO/NO-GO plan:** GO to implement/package/review A offline. GO to one RAM-only hardware probe only after every gate below is statically and test-verified. NO-GO for B, any UAC 192-kHz advertisement, any alt1, or any stream in v130.

### Correct

- The live evidence is decisive that both v128 and v129 failed before useful active telemetry: v128 immediately lost UI/HID and later USB (`x5-research/v128-s24-192-live/README.md:7-15`); v129 did the same with 172 MHz and bounded polling (`x5-research/v129-s24-192-live/README.md:18-27`). Both recovered through physical ROM with the exact 12,692-byte stub (`x5-research/v128-s24-192-live/README.md:15-20`; `x5-research/v129-s24-192-live/README.md:29-39`).
- v129 did not prove that isochronous OUT or direct DMA began (`x5-research/v129-s24-192-live/README.md:23-27`). The idle snapshot had `DCCSR=0`, zero DMA addresses/count, alt0, and inherited locked PLL1 432 MHz (`x5-research/v129-s24-192-live/12-relaunch-idle.txt:1-5`). Therefore a no-stream PLL-only experiment remains genuinely discriminating.
- Dev mode is structurally suitable: it enables serial only and disables Audio/HID (`firmware/usb.c:272-294`), retaining PID `0525:a4aa` (`firmware/usb.c:94-106`). This prevents the host from autonomously selecting alt1.
- Current v129 source and the immutable artifact's `source-current` copies match for `system-jz4760.c`, `usb_audio.c`, and `audiohw-fiio-x5.c` (read-only comparison performed during this review).

### Blocker

- **Critical — a naive Dev command is still executed on `usb_thread`.** CDC OUT completion invokes `fiiox5_debug_serial_receive()` (`firmware/usbstack/usb_serial.c:433-450`), whose ordinary commands run inline (`firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.c:893-925,1167-1217`). If `pll172-probe` directly changes PLL1 there, A fails to isolate the USB thread/control path sufficiently. **Mandatory resolution:** the CDC command may only arm/queue the probe and return; a dedicated one-shot worker must perform all MMIO after the host has received the armed/queued reply.
- **Critical — do not reuse `fiiox5_pcm24_set_frequency(192000)` as the probe.** That path mutes/unmutes, changes MCLK/BCLK dividers, restarts bitclock, and waits 20 ms (`firmware/target/mips/ingenic_jz47xx/fiio_x5/audiohw-fiio_x5.c:220-260`). It would combine several hypotheses. v130 must write only PLL1 programming plus the required change-enable strobe, then restore the old PLL1; `I2SCDR` and `AIC_I2SDIV` must remain untouched.
- **Critical — B cannot ACK alt1 early.** `usb_core` ACKs only after `driver->set_interface()` returns success (`firmware/usbstack/usb_core.c:767-773`). Returning before worker completion would falsely expose alt1 while hardware is not ready. Waiting synchronously on a worker keeps EP0 and the USB thread blocked and adds deadlock/reset cancellation hazards. This is not an acceptable next discriminator.

## Option A: exact v130 contract

### 1. Scope and identity

- Derive a new immutable v130 candidate from the current source, booting in **Dev `0525:a4aa` only**.
- No DAC switch, Audio/HID driver, UAC descriptor, 192-kHz rate, direct-24 ownership, endpoint allocation, DMA start, sample data, local playback, SD probe/write, or NAND operation.
- Add only a one-shot Dev probe/status transport, its dedicated worker, bounded PLL primitive, state log, host parser/tests, and artifact documentation. Do not alter ordinary audio or v127/v129 DAC behavior in this candidate.

### 2. Arm/preconditions

Use a two-phase one-shot protocol so the host receives confirmation before MMIO, for example `pll172-arm` followed by tokenized `pll172-go <token>`; reject repeats until reboot. `go` must queue work and reply `QUEUED` before the worker's fixed delay (at least 250 ms) expires.

The target must reject without any write unless all are true:

- current USB mode is Dev;
- parked recovery stub header is valid and the host has already full-compared all 12,692 bytes against SHA-256 `e302fe3e...b09d5`;
- `audio_status()==0`, direct PCM is neither owned nor active, and no recorder/probe is active;
- AIC replay is off and AIC TX DMA channel has no `EN/TT/CT/AR/HLT`; require `DCCSR==0` and `DTCR==0` rather than silently retiring an unknown transfer;
- prior `CPPCR1` reports `PLL1EN|PLL1S`, giving a known-live rollback target; record, but do not normalize, the inherited frequency (v129 inherited 432 MHz live);
- headphone/line mute pins are GPIO outputs so only their data latches need restoration.

### 3. Captured state and breadcrumbs

Before the first mutation, write an uncached, checksummed phase record with sequence and complement into the existing recoverable SDRAM diagnostic area. Capture at minimum:

- `current_tick`, CPU/IRQ context indicator;
- `CPPCR1`, `CPCCR`, `I2SCDR`;
- `AIC_I2SCR`, `AIC_FR`, `AIC_CR`, `AIC_I2SDIV`, `AIC_SR`, `AIC_I2SSR`;
- TX DMA `DCCSR/DSAR/DTAR/DTCR/DRSR/DCMD`, relevant DMA clock/IRQ enable state;
- PA25/PB12 GPIO function/direction/data bits;
- stage, poll count, deadline result, and each post-write readback.

Required phase markers: `CAPTURED`, `QUIESCED`, `BEFORE_172_WRITE`, `AFTER_172_WRITE`, `TARGET_LOCKED` or `TARGET_TIMEOUT`, `BEFORE_ROLLBACK`, `AFTER_ROLLBACK_WRITE`, `ROLLBACK_LOCKED` or `ROLLBACK_TIMEOUT`, `RESTORED`, and terminal `PASS`/`FAIL_SILENT`. The host-visible status must expose the same record read-only.

TCSM may be a secondary breadcrumb only. Its reset retention is explicitly unvalidated, so absence after ROM recovery is not evidence (`x5-research/LIVE_BRINGUP.md:84-90`).

### 4. Mutation, timeout, and rollback

The dedicated worker, with normal interrupts enabled, must:

1. Assert PA25/PB12 mute latches, disable only saved `AIC_CR` replay/TX-DMA-request bits, stop BCLK, and verify TX DMA remains idle. Do not flush FIFO and do not alter DMA descriptors.
2. Program exactly `pll_calc_m_n_od(172000000, CFG_EXTAL) | PLL1EN`, then issue the CPM change-enable strobe. Do not touch `I2SCDR`, `AIC_I2SDIV`, OSS, PACK16, DMA, or endpoint state.
3. Poll `PLL1S` with **both** a 1,000,000-read cap and a `current_tick` deadline of `MAX(1, HZ/10)` (nominal 100 ms), whichever expires first. Record the first successful value and elapsed ticks/polls. Do not dwell at 172 MHz.
4. On success or timeout, immediately write the saved prior `CPPCR1` programming with volatile `PLL1S/LOCK` bits sanitized, issue change-enable, and poll prior `PLL1S` under the same dual bound.
5. Only after prior lock is observed, restore the saved BCLK-stop bit, saved AIC replay/TX-DMA-request bits, and saved PA25/PB12 latches. Compare all captured state: prior PLL programming equal under the documented volatile mask; old PLL enabled and stable; `I2SCDR`/`AIC_I2SDIV` unchanged; DMA registers unchanged and idle; AIC/GPIO modified bits restored; `CPCCR` unchanged except documented transient/self-clearing CE semantics.
6. If rollback does not lock, keep PA25/PB12 muted, BCLK stopped, replay/TX DMA disabled, set `FAIL_SILENT`, and never unmute/restart audio. If control remains alive, the only next action is protected hwstub recovery.

The existing bounded helper only rolls back on target-lock failure (`firmware/target/mips/ingenic_jz47xx/system-jz4760.c:508-550`); v130 needs an explicit success-path rollback wrapper. Never call ordinary `pll1_init()`, whose wait is unbounded (`firmware/target/mips/ingenic_jz47xx/system-jz4760.c:487-503`).

### 5. Offline acceptance gates

- Unit/model tests for: precondition refusal with zero writes; exact 172 tuple; target success/timeout; success-path rollback; rollback timeout stays silent; dual deadline/poll bound; one-shot/token state machine; disconnect/reset while armed versus running; no divider/DMA/endpoint writes.
- Compiled/disassembly audit proving the worker call graph has no `pll1_init`, `fiiox5_pcm24_set_frequency`, UAC alt-setting, DMA start, NAND write/erase/program, or 192-kHz descriptor path.
- Verify Dev descriptor/identity only, ELF entry `0x80004000`, MIPS soft-float, no undefined symbols, full verifier, clean build, immutable new artifact, full image hash/readback contract.
- Static review of every MMIO write and rollback branch before hardware. Any direct execution from CDC/USB thread is NO-GO.

### 6. One permitted live run and interpretation

After exact stub/image prechecks: collect baseline `ping`, clock/probe state and UI responsiveness; arm once; queue once; do not retry. On terminal response, capture status, `ping`, UI/buttons and state-restore comparison, then immediately request controlled hwstub and full-compare all 12,692 bytes.

- `TARGET_LOCKED + ROLLBACK_LOCKED + RESTORED`: pure PLL172 reprogramming outside EP0, with no stream/DMA/divider change, is survivable. The next investigation may then consider a separately reviewed B-like lifecycle design; it does **not** qualify 192 kHz.
- `TARGET_TIMEOUT + ROLLBACK_LOCKED`: PLL172 is rejected cleanly; do not pursue 192 kHz.
- Hang with a retained `BEFORE_172_WRITE`/`AFTER_172_WRITE` boundary: implicates PLL change hardware/MMIO sequencing, subject to diagnostic-retention limits; reject PLL172/192 work.
- `ROLLBACK_TIMEOUT`, any state mismatch, UI/USB loss, or required physical ROM: reject v130; no repeat.

## Fatal risks and residual risks

- **Fatal/uncontainable in software:** the `CPPCR1` write or CPM change-enable itself may stall CPU/interconnect before the polling loop. A software timeout cannot protect against a blocking MMIO transaction. Parked hwstub cannot execute while the CPU is wedged; physical ROM remains the real recovery path.
- **Fatal if implemented incorrectly:** restoring whole shared GPIO/CPCCR/AIC/DMA registers can clobber concurrent state. Restore only owned bits; use full-register values for comparison, not blind replay, except sanitized `CPPCR1` programming.
- **Fatal diagnostic ambiguity:** running the probe inline in CDC/USB thread, changing I2S dividers, starting BCLK/DMA, or advertising DAC combines hypotheses and invalidates the result.
- **Residual:** SDRAM/TCSM breadcrumbs may not survive the physical reset path; a missing marker is inconclusive. Host response plus successful state comparison is primary evidence.
- **Residual:** a successful zero-load PLL transition does not prove 192-kHz clock output, AIC/DAC behavior, USB scheduling, low-eight-bit integrity, audio quality, or soak stability.
- **Residual:** `plan.md` and `progress.md`, requested as inputs, are absent from the repository root. The review therefore used current source, canonical ledger, immutable artifact sources, and v128/v129 live evidence.
- **Tooling note:** the runtime reported the `intercom` extension unavailable. No tool-dependent coordination was claimed; local read-only inspection was sufficient.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Ranked A conditional GO and B NO-GO with severity-tagged findings and citations to firmware/usb.c:532-555, firmware/usbstack/usb_core.c:512-535 and 753-773, firmware/usbstack/usb_audio.c:1310-1400, clock implementation, and v128/v129 live evidence; specified exact capture, timeout, rollback, acceptance, and fatal-risk contracts."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "Read plan.md and progress.md",
      "result": "failed",
      "summary": "Both requested root files are absent (ENOENT); review continued from canonical docs, current source, artifact source snapshots, and live evidence."
    },
    {
      "command": "Read mandatory project docs, v128/v129 artifact READMEs, live evidence, and relevant USB/audio/PLL/Dev source",
      "result": "passed",
      "summary": "Verified actual dispatch context, clock sequence, DMA lifecycle, Dev profile isolation, failures, and recovery evidence."
    },
    {
      "command": "Compare current relevant source with artifacts/usb-mode-selector-v129/source-current",
      "result": "passed",
      "summary": "system-jz4760.c, usb_audio.c, and audiohw-fiio-x5.c match the immutable v129 source snapshot."
    },
    {
      "command": "git diff --cached --name-only",
      "result": "passed",
      "summary": "No staged files."
    }
  ],
  "validationOutput": [
    "Option A: conditional GO as the single v130 discriminator, only as a queued dedicated-worker Dev probe with no UAC/192/divider/DMA activity.",
    "Option B: NO-GO for v130 because SET_INTERFACE already executes on usb_thread and deferred acceptance adds lifecycle/control races without first isolating PLL hardware.",
    "Current v129 idle evidence: alt0, DCCSR=0, inherited PLL1 432 MHz; first zero stream immediately lost control with no proof DMA began.",
    "No hardware was accessed and no source was edited."
  ],
  "residualRisks": [
    "A PLL1 MMIO write/change-enable may hard-stall before any software timeout can run, requiring physical ROM recovery.",
    "Reset retention of SDRAM/TCSM breadcrumbs is not guaranteed; absent post-reset markers are inconclusive.",
    "A successful unloaded PLL transition does not qualify 192-kHz USB, AIC/DAC, audio, bit-perfectness, or soak behavior.",
    "Requested plan.md and progress.md were absent."
  ],
  "noStagedFiles": true,
  "diffSummary": "Review artifact only; no repository source, tests, plan, progress, build, artifact baseline, or hardware state changed.",
  "reviewFindings": [
    "blocker: firmware/usbstack/usb_serial.c:433-450 and firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.c:893-925 - a naive Dev probe runs inline on usb_thread; v130 must queue a dedicated one-shot worker.",
    "blocker: firmware/target/mips/ingenic_jz47xx/fiio_x5/audiohw-fiio_x5.c:220-260 - reusing the 192-kHz setter changes dividers, BCLK and mute state, invalidating a PLL-only discriminator.",
    "blocker: firmware/usbstack/usb_core.c:767-773 - B cannot acknowledge alt1 before completion; waiting adds USB-thread blocking and reset/disconnect races.",
    "correct: firmware/usb.c:272-294 - Dev enables serial and disables USB Audio/HID, providing a no-advertisement probe profile.",
    "correct: x5-research/v129-s24-192-live/README.md:23-27 - live failure left no evidence that OUT or DMA began, so A remains discriminating."
  ],
  "manualNotes": "Runtime intercom tooling was unavailable by configuration; no coordination action was needed."
}
```
