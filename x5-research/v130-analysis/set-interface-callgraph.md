# Code Context

## Files Retrieved
1. `firmware/target/mips/ingenic_jz47xx/usb-jz4760.c` (lines 450-472, 1500-1575, 1650-1745) - IRQ-side completion notification and endpoint arming.
2. `firmware/usbstack/usb_core.c` (lines 512-541, 753-787, 1248-1267, 1292-1313) - EP0 requests are queued, then dispatched to class drivers.
3. `firmware/usb.c` (lines 526-558) - USB thread consumes transfer-completion events.
4. `firmware/usbstack/usb_audio.c` (lines 950-981, 1240-1402, 1460-1530, 2173-2210, 2280-2360) - rate state, SET_INTERFACE, clock call, OUT arming, and IRQ fast path.
5. `firmware/target/mips/ingenic_jz47xx/fiio_x5/audiohw-fiio_x5.c` (lines 161-272) - ordinary and bounded direct clock sequences.
6. `firmware/target/mips/ingenic_jz47xx/system-jz4760.c` (lines 487-555) - PLL1 programming/poll/rollback.
7. `firmware/target/mips/ingenic_jz47xx/pcm-jz4760.c` (lines 38-283) - ordinary/direct DMA, IRQ masking, AIC format, and DMA ISR.
8. `x5-research/BUILD_STATUS.md` (lines 75-76, 78-144) - attested v127/v128/v129 outcomes.

## Key Code

### Exact call/context chain

1. JZ USB ISR completes EP0 and calls `usb_core_transfer_complete()` (`usb-jz4760.c:450-472`). The core does **not** run SET_INTERFACE there: `signal_xfer_complete()` queues `USB_TRANSFER_COMPLETION` (`usb_core.c:1248-1267,1292-1313`).
2. `usb_thread()` wakes through `queue_wait()` and calls `usb_core_handle_transfer_completion()` (`usb.c:526-558`). Thus SET_INTERFACE clock work is in the schedulable USB thread, not IRQ context.
3. EP0 handler reaches `control_request_handler_drivers()`, which synchronously calls `driver->set_interface()` and ACKs only after it returns (`usb_core.c:512-541,753-787`).
4. `usb_audio_set_interface(...,1)` calls `usb_audio_start_playback()` (`usb_audio.c:1365-1402`). Direct mode does `pcm_play_stop()`, claim, then `fiiox5_pcm24_set_frequency()`; only after success does it arm OUT with `usb_drv_recv_nonblocking()` (`usb_audio.c:1240-1331`). Alt state is committed after return.
5. At 192 kHz v129, the clock path mutes, stops BCLK, writes CPPCR1, polls PLL1S, selects PLL1 for I2S, writes CPM I2S divider and AIC I2SDIV, starts BCLK, busy-delays 20 ms, and unmutes (`audiohw-fiio_x5.c:218-272`; `system-jz4760.c:508-551`). No PCM DMA is active yet.
6. OUT arming masks IRQs, sets endpoint buffer/busy state and HS MAXP/ISO bits, then invokes `EPOUT_handler()` (`usb-jz4760.c:1650-1745`).
7. Subsequent isochronous completions take the driver's fast callback directly from USB IRQ, bypassing the USB queue (`usb_core.c:1292-1303`; `usb_audio.c:2322-2360`). Every eight HS packets, `usb_audio_commit_hs_group()` expands S24 and, after prebuffer, calls `fiiox5_pcm24_start()` while IRQs are disabled (`usb_audio.c:2173-2210`). That function configures OSS24, FIFO, cache/DMA and replay under IRQ masking (`pcm-jz4760.c:211-229`). Thereafter DMA completion runs `fiiox5_usb_pcm24_get_more()` and reprograms DMA in the DMA ISR (`pcm-jz4760.c:119-168`).

### Version comparison

- **v124/v125 ordinary 16-bit rates:** UAC2 SET_CUR while alt0 calls `set_playback_sampling_frequency()`, which immediately calls `mixer_set_frequency()` (`usb_audio.c:950-981,1460-1530`). Ordinary target clock changes use the same mute/stop-BCLK/PLL/divider/20-ms/unmute sequence and unbounded `pll1_init()` (`audiohw-fiio_x5.c:161-213`). Live 44.1/48/88.2/96 operation therefore proves this sequence is valid in the USB thread; v125 further proves HS eight-completion grouping.
- **v127 48-kHz direct:** SET_CUR only updates `direct24_rate`; SET_INTERFACE applies the already-used 86-MHz PLL1/div7/BCLKdiv4 ordinary baseline before endpoint arming. It succeeded live.
- **v128:** changed direct HS rate to 192 and clock to PLL516/div21/BCLKdiv2; its unbounded PLL1S wait was a plausible freeze.
- **v129:** changed to PLL172/div7/BCLKdiv2 and bounded new/rollback polls, yet reproduced the immediate hang (`BUILD_STATUS.md:75-76,78-144`). This falsifies “only an infinite C polling loop” and “only high PLL frequency.” The common new discriminator is 192-kHz clocking/BCLKdiv2 plus the 192 transport/DMA workload.

## Findings

- **High:** No operation in the SET_INTERFACE clock path is intrinsically illegal in IRQ context because it actually runs in `usb_thread`. However, it monopolizes EP0/USB thread synchronously for the PLL polls plus 20-ms `mdelay`; the ACK and OUT arm happen afterward. Instrumentation must distinguish entry/clock-return/arm-return, not infer these from host timeout.
- **High:** The bounded loop cannot contain an MMIO transaction that itself never completes, and PLL1S only reports a CPM status bit; it does not prove stable I2S MCLK/BCLK/LRCLK or a responsive AIC/USB fabric. Therefore software polling is ineffective against a bus stall at CPPCR1/CPCCR/I2S register access, or a clock-domain fault occurring after PLL1S. v129's hang remains compatible with such a hardware-side stall after a successful poll.
- **High:** The first direct DMA start is **not** SET_INTERFACE/thread context. It occurs later inside the USB fast-completion IRQ with IRQs already disabled, and performs S24 expansion, cache maintenance, FIFO/format writes, DMA setup, and endpoint rearm (`usb_audio.c:2173-2210,2280-2317`; `pcm-jz4760.c:211-229`). This is the strongest hidden context difference from ordinary mixer startup and a credible 192-only starvation/fault boundary. It is not proven architecturally illegal, but scheduler waits, mutexes, I2C, or `mdelay` must never be added there.
- **Medium:** `fiiox5_pcm24_stop()` polls AIC FIFO while IRQs are disabled (`pcm-jz4760.c:231-268`), but this is alt1 teardown, not the observed initial-stream boundary.
- **Medium:** Endpoint rearming from the fast callback is intentional and nonblocking, but at HS it repeatedly enters register code with IRQ masking. A lost/busy endpoint or a fault before rearm can halt transport without any USB-thread telemetry.

## Minimal instrumentation / Dev commands

Use retained RAM counters/markers, no logging dependency in the suspect path:

1. SET_INTERFACE stage byte plus snapshots before/after: `pcm_play_stop`, claim, clock entry, CPPCR1 write, PLL1S observed/timeout, divider writes, BCLK start, 20-ms return, OUT-arm entry/return, alt commit. Snapshot `CPPCR1, CPCCR, I2SCDR, AIC_I2SDIV, AIC_FR/CR/I2SSR, USB_POWER/INTRUSB/OUTCSR/MAXP`.
2. IRQ-side monotonic markers: first OUT IRQ, packet 1/8, first group commit, prebuffer threshold, `pcm24_start` entry, after OSS24, after FIFO flush, after `set_dma24`, after replay enable, after endpoint rearm, first DMA IRQ.
3. Dev read-only commands executed **before advertising 192**: `pll172-probe` with mute/BCLK stopped and immediate stage/register report; separate `div2-probe` after proven PLL; then restore 48. This separates PLL write from divider/BCLK effects outside SET_INTERFACE.
4. A watchdog-visible LCD/retained-memory stage marker is preferable to HID because HID and USB share the failing subsystem. Avoid `logf` in USB/DMA IRQ and never read `AIC_DR`.

## Architecture

EP0 hardware IRQ -> queued completion -> USB thread -> synchronous class SET_INTERFACE -> clock programming -> OUT endpoint arm. Streaming then switches to a fast USB-IRQ path; prebuffer completion starts direct AIC/DMA there, and subsequent buffers are supplied by the DMA ISR. Thus host-visible “stream start hang” spans two materially different contexts and cannot be localized to PLL polling without retained stage evidence.

## Start Here

Open `firmware/usbstack/usb_audio.c:1240-1402` first: it establishes the thread-side ordering and shows that endpoint arming follows the clock transition. Then inspect `usb_audio.c:2173-2210` for the separate IRQ-side DMA-start boundary.

## Residual risks

- Live evidence did not capture a retained stage, so the exact last completed MMIO operation is unknown.
- The PLL1S bit's electrical/clock-domain semantics are not established from source alone.
- The configuration error removed the requested `intercom` child tool; no supervisor bridge was available. Findings are based solely on direct read-only repository inspection.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Callgraph, severity-ranked findings, version comparison, and residual risks cite exact repository files and line ranges."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "read/grep/find and read-only diff inspection",
      "result": "passed",
      "summary": "Mapped EP0 queue/thread dispatch, clock writes, endpoint arm, USB fast IRQ, and DMA IRQ across current and v127-v129 sources."
    }
  ],
  "validationOutput": [
    "Confirmed SET_INTERFACE runs in usb_thread, while first direct DMA start runs later in USB fast-completion IRQ context.",
    "Confirmed v129 bounded PLL polling still reproduced v128 hang, leaving divider/BCLK, MMIO stall, or IRQ-side 192 workload unresolved."
  ],
  "residualRisks": [
    "No retained live stage identifies the exact final completed operation.",
    "PLL1S does not establish downstream clock or bus health."
  ],
  "noStagedFiles": true,
  "diffSummary": "Added only the requested read-only analysis artifact.",
  "reviewFindings": [
    "high: firmware/usbstack/usb_audio.c:2173-2210 - first direct DMA start occurs in USB IRQ context with IRQs disabled, not in SET_INTERFACE thread context.",
    "high: firmware/target/mips/ingenic_jz47xx/system-jz4760.c:508-551 - bounded polling cannot recover from a blocking MMIO access and PLL1S does not prove downstream clock health.",
    "high: firmware/usbstack/usb_audio.c:1240-1402 - SET_INTERFACE synchronously delays EP0 ACK and endpoint arm through clock programming and 20-ms delay."
  ],
  "manualNotes": "Requested intercom tool was unavailable due to configuration; no tool-dependent supervisor coordination is claimed."
}
```
