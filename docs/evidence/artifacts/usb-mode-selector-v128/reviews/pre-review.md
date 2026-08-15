## Review

- **Correct:** The proposed transport sizing is internally consistent. Stereo packed S24_LE at 192 kHz needs 144 B per 125-us HS transaction; one stereo-frame tolerance gives MPS 150, eight packets give a 1,200-B group, and S24-to-24-in-32 expansion gives 1,600 B. That fits the existing 4,096-B ring slot derived from `DSP_BUF_SIZE`/`REAL_DSP_BUF_SIZE` (`firmware/usbstack/usb_audio.c:635-637`). The existing endpoint receive buffer is also large enough for each 150-B transaction, and EP1 has a physical 512-B FIFO (`firmware/target/mips/ingenic_jz47xx/usb-jz4760.c:297-304`).
- **Correct:** Keeping `HW_SAMPR_CAPS` unchanged is the right isolation boundary. It currently exposes only 44.1/48/88.2/96 kHz (`firmware/export/config/fiiox5.h:34-37`), while `HW_FREQ_192` does not exist unless `SAMPR_CAP_192` is enabled (`firmware/export/pcm_sampr.h:119-126`). A target-gated direct clock path is therefore required and avoids extending local playback.
- **Correct:** The proposed clock tuple is coherent: requested PLL1 516 MHz, MCLK divisor 21, and BCLK divisor 2 produce MCLK 24.571428 MHz, BCLK 12.285714 MHz, and LRCLK 191,964.286 Hz (-186.012 ppm at 64fs). This is the same measured ppm family as the accepted 48/96-kHz clock. Existing target sequencing already mutes, stops BCLK, changes PLL/dividers, waits 20 ms, and unmutes (`firmware/target/mips/ingenic_jz47xx/fiio_x5/audiohw-fiio_x5.c:192-202`).
- **Correct:** Dynamic one-rate UAC2 `CUR`/`RANGE` is feasible. The current configuration and other-speed descriptors already distinguish speed through `max_packet_size` (`firmware/usbstack/usb_audio.c:1079-1113`; `firmware/usbstack/usb_core.c:815-845`), and live speed comes from the controller HSMODE bit (`firmware/target/mips/ingenic_jz47xx/usb-jz4760.c:1744-1747`). HS MPS150/interval1 and FS MPS294/interval1 are valid and stay below the 512-B physical FIFO.

- **Blocker (high — logical rate state):** Do not route 192 kHz through `as_playback_freq_idx`, `hw_freq_sampr[]`, or `audiohw_set_frequency(as_playback_freq_idx)`. Those paths are limited by unchanged `HW_SAMPR_CAPS`; the current setter searches only the hardware-rate array (`firmware/usbstack/usb_audio.c:934-955`), and start/log<HOST_MOUNT>shot paths dereference that index (`firmware/usbstack/usb_audio.c:810`, `1276-1280`). Introduce a separate direct USB logical rate selected from actual bus speed: HS=192000, FS=48000. It must drive UAC2 `GET_CUR`, `RANGE`, `SET_CUR` validation, diagnostics, stream logging, silence length, and the target direct clock setter. At HS alt0, UAC2 `CUR` must remain 192000 even though the physical clock is restored to the ordinary 48-kHz baseline; conflating logical and physical state would make `CUR` contradict the one-rate HS `RANGE`.

- **Blocker (high — FS silence regression):** A 384-word silence array is sufficient capacity, but a fixed 384-word DMA length is only 1 ms at 192 kHz and is **4 ms at the required 48-kHz FS fallback**. The current callback hardcodes 96 words/1 ms (`firmware/usbstack/usb_audio.c:1205-1222`). Return 384 words only for HS192 and 96 words for FS48. Test both branches explicitly. Otherwise FS no longer preserves the v127 one-ms ring/DMA cadence.

- **Blocker (high — teardown before DMA ever starts):** Restoring 48 kHz cannot be conditional on `pcm24_direct_active`. Alt1 changes the clock before prebuffer completes (`firmware/usbstack/usb_audio.c:1234-1286`), but the current low-level stop body runs only when DMA became active (`firmware/target/mips/ingenic_jz47xx/pcm-jz4760.c:231-257`). An alt1→alt0/disconnect with fewer than 48 queued groups would therefore leave the HS 192-kHz clock behind. Restore the physical 48-kHz clock on every owned direct-stream teardown, including never-started/prebuffer-only, malformed-only, cancellation, disconnect, and repeated alt transitions.

- **Blocker (high — teardown critical section):** Do not call the target clock setter while inside `fiiox5_pcm24_stop()`'s IRQ-disabled region. The clock setter performs PCM1792 control writes and a 20-ms delay (`audiohw-fiio_x5.c:192-202`), while current direct stop disables interrupts at entry (`pcm-jz4760.c:231-257`). Keep only DMA IRQ masking/halt/drain/FIFO/state clearing atomic; restore the clock outside that critical section while direct ownership is still held, then release ownership and clear suppressed ordinary PCM. This preserves ordinary-sink exclusion without a 20-ms global interrupt blackout/USB risk.

- **Blocker (medium — exact ordinary DMA baseline):** The proposed contract explicitly says DWDH16 is restored, but current direct stop clears DCCSR without rewriting DCMD; direct setup leaves `DMAC_DCMD_DWDH_32` in DCMD (`firmware/target/mips/ingenic_jz47xx/pcm-jz4760.c:70-83`, `231-257`). If v128 acceptance requires idle telemetry to show DWDH16, teardown must program the disabled channel's ordinary DWDH16 baseline deliberately, in addition to OSS16/PACK16=0 and the 48-kHz clock. Verify the channel remains disabled and TT/CT/AR/HLT remain clear after that write.

- **Note (tests required):** Existing tests pass for v127 but hardcode the old contract: direct MPS42/group336 (`x5-research/test_usb_audio_uac2_compiled.py:133-137,157-191`), 30/36/42-B S24 packets (`x5-research/test_usb_audio_microframe_state.py:88-108`), and the old clock/start/stop ordering (`x5-research/test_usb_audio_direct24_lifecycle.py:54-81`). Update/add tests for HS 138/144/150-B packets, exact 1,152-B nominal and 1,200-B maximum groups, 1,600-B expansion versus the 4,096-B slot, FS 288/294 behavior, HS384-word versus FS96-word silence, 48-entry=48-ms prebuffer at both speeds, dynamic one-rate `CUR`/`RANGE` and opposite-rate rejection, never-active teardown, active teardown, disconnect, repeated alt, 48-kHz clock restore, OSS16/PACK16=0/DWDH16 restore, and no `SAMPR_CAP_192`.
- **Note (clock/FIFO live risks):** Static sizing finds no FIFO-capacity blocker, but 192-kHz HS raises FIFO PIO traffic to about 1.152 MB/s packed input and AIC DMA traffic to about 1.536 MB/s expanded output. Offline checks cannot qualify service latency, AIC underruns, USB overruns, or sustained adaptive-clock drift. The proposed clock is -186 ppm; without explicit feedback, a long soak is required even after short clean playback. First live acceptance should require actual HSMODE, descriptor MPS150/interval1, LRCLK/PLL telemetry, all transport and DMA error counters zero, silent-first data, alt0 baseline telemetry, repeated alt1/alt0, and exact protected recovery.
- **Note:** `<LOCAL_PATH>` and `progress.md` are absent, so this review used the task's embedded proposal, current source, v127 artifact README, ledger, and tests. No v128 build/artifact paths currently exist.
- **Note:** The requested supervisor/intercom bridge is unavailable because the child tool allowlist does not provide `intercom`; no tool-dependent supervisor coordination was claimed.

### Pre-implementation verdict

The feature is feasible and its packet/buffer/clock arithmetic is sound, but implementation should not proceed to packaging/live use until the four high-severity lifecycle/rate issues above are encoded in code and tests. No source files were edited in this read-only review.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete severity-tagged findings cite fiiox5.h, pcm_sampr.h, usb_audio.c, audiohw-fiio_x5.c, pcm-jz4760.c, usb-jz4760.c, usb_core.c, and relevant tests with line numbers."
    }
  ],
  "changedFiles": [],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "python3 artifacts/usb-mode-selector-v127/source-current/x5-research/test_usb_audio_s24.py --source .",
      "result": "passed",
      "summary": "Baseline packed S24 expansion test printed USB_AUDIO_S24_TESTS_OK."
    },
    {
      "command": "python3 artifacts/usb-mode-selector-v127/source-current/x5-research/test_usb_audio_microframe_state.py --source .",
      "result": "passed",
      "summary": "Baseline sequential eight-completion state test printed USB_AUDIO_MICROFRAME_STATE_TESTS_OK."
    },
    {
      "command": "python3 artifacts/usb-mode-selector-v127/source-current/x5-research/test_usb_audio_direct24_lifecycle.py --source .",
      "result": "passed",
      "summary": "Baseline v127 direct ownership/lifecycle structural test printed USB_AUDIO_DIRECT24_LIFECYCLE_TESTS_OK."
    },
    {
      "command": "PATH=/opt/rockbox-toolchain/bin:$PATH python3 artifacts/usb-mode-selector-v127/source-current/x5-research/test_usb_audio_uac2_compiled.py --source . --build-dir build/usb-mode-selector-v127",
      "result": "passed",
      "summary": "Baseline compiled v127 UAC2 descriptor test printed UAC2_COMPILED_DESCRIPTOR_TESTS_OK."
    },
    {
      "command": "python3 clock/packet arithmetic assertions for 192-kHz S24",
      "result": "passed",
      "summary": "Confirmed 144/150-B HS packet, 1,200-B group, 1,600-B expansion, 384 silence words, and LRCLK 191,964.286 Hz (-186.012 ppm)."
    },
    {
      "command": "git diff --cached --quiet",
      "result": "passed",
      "summary": "No staged files."
    },
    {
      "command": "presence checks for plan.md, progress.md, and v128 build/artifact paths",
      "result": "passed",
      "summary": "plan.md and progress.md are missing; no v128 build/artifact path exists."
    }
  ],
  "validationOutput": [
    "Current v127 S24, microframe, lifecycle, and compiled-descriptor tests all pass.",
    "Static arithmetic confirms proposed HS MPS/group/slot sizing and clock ppm.",
    "No staged files and no existing v128 implementation paths were found."
  ],
  "residualRisks": [
    "192-kHz USB FIFO/AIC DMA service latency and sustained error-free operation require hardware testing.",
    "The -186 ppm fixed sink clock can cause long-term queue drift and requires a soak test.",
    "FS48 fallback, never-active teardown, repeated alt transitions, local-playback restore, and protected recovery remain unqualified for v128."
  ],
  "noStagedFiles": true,
  "diffSummary": "Read-only pre-implementation review; no v128 source or test diff exists and no files were staged.",
  "reviewFindings": [
    "blocker: firmware/usbstack/usb_audio.c:934-955,1276-1280,1400-1503 - 192 kHz requires separate speed-derived logical USB rate state because HW_SAMPR_CAPS intentionally excludes 192 kHz.",
    "blocker: firmware/usbstack/usb_audio.c:1205-1222 - 384 silence words must be used only at HS192; FS48 must retain a 96-word one-ms DMA.",
    "blocker: firmware/target/mips/ingenic_jz47xx/pcm-jz4760.c:231-257 - 48-kHz restoration must occur even if prebuffer never started direct DMA.",
    "blocker: firmware/target/mips/ingenic_jz47xx/fiio_x5/audiohw-fiio_x5.c:192-202 and pcm-jz4760.c:231-257 - do not perform the 20-ms clock transition with global IRQs disabled.",
    "blocker: firmware/target/mips/ingenic_jz47xx/pcm-jz4760.c:70-83,231-257 - explicitly restore disabled-channel DWDH16 if that is part of the v128 baseline contract."
  ],
  "manualNotes": "plan.md/progress.md were unavailable. Intercom/supervisor tooling was unavailable due child-tool configuration; review completed with local read-only tools."
}
```
