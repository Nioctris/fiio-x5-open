## Review

### Verdict

- **Blocker (HIGH) — do not combine fast-PIO autostart, instrumentation, overlay, and a 60-phase animation in one v119 hardware candidate.** The project’s own performance plan requires measurement first and makes hybrid enable a separate experimental series (`x5-research/overnight-research-2026-07-19/firmware-roadmap.md:1389-1397`). In addition, v118 is still offline-only and its 96-kHz PIO/CPU margin is explicitly unqualified (`artifacts/usb-mode-selector-v118/README.md:5-7,50-59`). A combined v119 would not distinguish fast-path failure, counter/overlay overhead, animation load, or an inherited v118 USB issue.
- **Smallest safe sequence:** (1) instrumentation-only candidate; (2) separate bounded fast-PIO enable candidate with no animation; (3) only after live timing/audio/recovery evidence, a tiny DAC-screen animation candidate. A 60-phase target is not presently an accepted performance claim.

### Correct foundations already present

- **Correct:** LCD transfers are serialized by `lcd_mutex`; changed pixels are copied into the shadow before panel I/O and validated only after completion (`firmware/target/mips/ingenic_jz47xx/fiio_x5/lcd-fiio-x5.c:800-824,849-874`). This is a sound place to account for completed flushes and presented pixels.
- **Correct:** fast PIO is not DMA. It remuxes only data pins and WR to SLCD, retains PC18 command/data as GPIO, and restores the GPIO bus afterward (`lcd-fiio-x5.c:488-510`). A failed active fast transfer disables the path, reopens the same panel window, and retries on proven GPIO (`lcd-fiio-x5.c:862-903`). Emergency recovery independently disables fast PIO and bypasses the mutex on the GPIO path (`lcd-fiio-x5.c:1053-1077`).
- **Correct:** the existing startup hook is placed after `usb_start_monitoring()` and before later application initialization (`apps/main.c:845-857`), avoiding the early inherited-USB ordering that caused historical LCD bring-up failures. `lcd_mutex` is initialized during `lcd_init()` well before this hook (`lcd-fiio-x5.c:705-716`; `apps/main.c:797-805`).
- **Correct:** dirty-region processing can make a *small* animation viable. It clips requests, compares exact pixels, suppresses unchanged updates, coalesces dirty runs, and sends one request rectangle when at least half its tiles changed (`lcd-fiio-x5.c:936-1050`).

### Fast-PIO autostart safety

- **Blocker (HIGH):** merely defining `FIIO_X5_LCD_FAST_PIO_AUTOSTART` is not a safe qualification step. `fiiox5_lcd_enable_fast_pio()` currently reinitializes the controller and sets `lcd_fast_pio_ready = true` unconditionally; it does not check `lcd_ready`, perform a begin/end bus self-test, or report enable failure (`lcd-fiio-x5.c:513-520`). Failure is discovered only on the first real dirty transfer.
- **Required minimum before autostart:** under `lcd_mutex`, require `lcd_ready`, initialize the controller, perform a no-pixel bounded `slcd_pixel_bus_begin()`/`slcd_pixel_bus_end()` probe, restore GPIO on every exit, and set readiness only on success. The existing first-transfer retry remains necessary because this probe cannot prove physical pixel correctness.
- **Blocker (HIGH, verifier):** the current verifier intentionally requires autostart to be absent and describes fast PIO as monitor-command-only (`x5-research/verify-port.py:696-712`). Any autostart plan that does not deliberately replace this assertion will fail verification. Replacement checks should prove: macro enabled only for the intended X5 application profile; call ordered after `usb_start_monitoring()`; bounded begin/end self-test; readiness set only on success; GPIO restoration and same-rectangle fallback retained.
- **Note (MEDIUM):** the canonical ledger only lists historical `lcd-hybrid-pio-v67` and `lcd-deferred-pio-v68` artifacts without a recorded live result (`x5-research/BUILD_STATUS.md:584-594`). Their existence is not acceptance evidence for default enablement.

### Counter semantics

The panel is command-mode and has no tracked VSYNC/frame boundary. Therefore “FPS” is not intrinsically defined by this driver. A single GUI frame can issue several `lcd_update_rect()` calls, while one call can create several panel flush rectangles.

Use explicit cumulative statistics, preferably 64-bit and read as one mutex-protected snapshot:

1. `requests`: increment once for each clipped, non-empty request accepted while `lcd_ready`, **including unchanged requests**.
2. `unchanged`: accepted requests that find zero dirty tiles (`lcd-fiio-x5.c:1003-1007`).
3. `presented_requests`: increment once only when a dirty request completes *all* of its planned flush runs. The multi-run path can partially update before a later failure (`lcd-fiio-x5.c:1017-1047`), so a local `all_ok` result is required; incrementing at function entry is false accounting.
4. `flush_attempts` and `flush_completed`: count logical calls to `lcd_flush_rect_locked()` and successful returns separately. One request may have many flushes. Keep fast attempts/failures separate from logical flush completion.
5. `presented_pixels`: add `width * height` for each successfully completed flush rectangle. This measures pixels intentionally presented, including unchanged pixels inside a coalesced rectangle.
6. If “actual bus pixels” is required, add a separate `pixel_writes` counter that includes partial fast writes before GPIO retry. Do not call that value presented pixels. Accumulate locally in the pixel loop and publish once, rather than performing a volatile/global increment per pixel.
7. Add `partial_or_failed_requests`; otherwise `requests - unchanged - presented` cannot distinguish readiness loss, panel-window failure, or a partial multi-run update.

- **Blocker (MEDIUM):** existing `lcd_update_count` and `lcd_fast_update_count` do not meet these semantics. They increment per flush attempt, and `lcd_fast_update_count` increments before fast begin succeeds (`lcd-fiio-x5.c:811-839`). Renaming them as requested/presented FPS would be incorrect.
- **Note (MEDIUM):** use 64-bit cumulative pixel counters. A 32-bit pixel counter wraps in about 497 seconds at 400x360x60, and even full-screen requests at 5 Hz wrap in about 99 minutes. Snapshot under `lcd_mutex` avoids torn 64-bit reads on MIPS32. The getter must never be called from inside the LCD driver while that mutex is held or from emergency/IRQ recovery.

### Overlay and feedback

- **Blocker (MEDIUM):** label the overlay as rates, not panel FPS: e.g. `REQ/s`, `PRES/s`, `FLUSH/s`, `kpix/s`. Compute interval deltas with modulo-safe ticks and state that overlay work is included. `presented_requests/s` is still transaction-level presentation rate, not complete visual frames.
- **Feedback risk:** drawing the overlay changes the framebuffer and contributes at least its own request/flush to the next sample. That is acceptable only if documented as inclusive. For unbiased baseline measurement, expose the snapshot through the existing Dev monitor first and keep the overlay disabled.
- **Statusbar risk (MEDIUM):** the X5 statusbar already refreshes CPU/RAM at most every `HZ/2` and uses fixed positions at x=252 and x=310 (`apps/gui/statusbar.c:136-140,261-271,357-380`). Piggyback a compact rate display on this existing 2-Hz refresh; do not add a second timer. Adding statistics to `status_info` causes its `memcmp` to redraw the bar (`statusbar.c:292-370`), and the viewport manager ultimately calls full `screens[i].update()` for a dirty skin (`apps/gui/viewport.c:223-229`), which makes the X5 driver scan the full requested area. A 60-Hz statusbar overlay would therefore create a severe measurement-feedback loop.
- **DAC dashboard:** it bypasses the statusbar and already uses exact partial rectangles (`apps/fiiox5_usb_ui.c:472-486,515-545`). Give it an independent previous snapshot/tick and a compact 1-2 Hz diagnostic line; do not force a full dashboard update.

### 60 phases on the 100-Hz scheduler

- **Blocker (CRITICAL): never draw or call `lcd_update*()` from a tick task.** Tick tasks run directly in the timer interrupt (`firmware/kernel/include/tick.h:45-56`; `firmware/target/mips/ingenic_jz47xx/kernel-jz4760.c:144`). LCD update takes `lcd_mutex` and performs long polling/pixel loops (`lcd-fiio-x5.c:974-1050`). If the IRQ interrupts a thread holding `lcd_mutex`, an ISR render deadlocks permanently; even without that lock state, panel work in the IRQ would block USB/audio scheduling.
- **Note (MEDIUM):** `tick_add_task()` has only eight slots and panics when exhausted (`firmware/kernel/include/tick.h:27-29`; `firmware/kernel/tick.c:42-56`). An animation does not justify consuming one.
- **Smallest safe scheduler:** run in the owning foreground screen loop using `current_tick`, not a tick callback or a second render thread. A 60/100 accumulator yields exactly 60 phase advances per nominal second with alternating one/two-tick spacing. When rendering is late, advance to the newest phase once and count skipped phases; never run a catch-up render loop.
- **Blocker (HIGH, DAC cadence):** the DAC loop currently blocks for `HZ/20`, updates VU release once per loop, and derives the one-second diagnostics cadence by counting 20 loops (`apps/fiiox5_usb_ui.c:708-716,781-797,831-839`). Changing the timeout to one tick without independently gating those blocks would raise VU requests toward 100 Hz, alter its release timing, and update “once per second” diagnostics about five times per second. Preserve VU at 20 Hz and slow diagnostics by absolute tick deadlines before adding a 60-phase schedule.
- **Performance gate (HIGH):** fast PIO still busy-polls once per pixel (`lcd-fiio-x5.c:852-865`); GPIO fallback is slower. Limit the first animation to one tiny, fixed DAC-screen rectangle (ideally no more than one or two 20x20 damage tiles), update only that rectangle, and stop/skip animation immediately when fast PIO disables or audio drop/underflow/overflow counters change. No full-screen or statusbar animation at 60 phases/s is justified. Existing research recommends 5 Hz initially, 10 Hz for a small band, and only 15-20 Hz after measurement (`x5-research/next-features-2026-07-20/ui-visualization-local.md:82-101`).
- **Threading note:** a separate animation worker avoids IRQ context but is still unsafe as the smallest design: framebuffer drawing uses shared viewport/font/foreground state, while the driver mutex protects transfer staging, not a multi-call GUI drawing transaction. Keep rendering in the screen owner’s foreground loop.

### Smallest safe implementation plan

1. **Instrumentation-only v119:** add the mutex-protected statistics contract above; Dev snapshot output; optional statusbar/DAC rate text no faster than existing 2-Hz/1-Hz cadences. Keep fast PIO monitor-only and add no animation. Verify counter placement, 64-bit snapshots, unchanged suppression, multi-flush completion, failure/partial accounting, and no overlay-triggered timer/task.
2. **Separate fast-PIO candidate:** add bounded enable self-test and enable through the existing post-USB hook. No new animation. Record GPIO-vs-fast fixed-workload request/presentation/flush/pixel rates, p50/p95/max call duration, USB audio drops at all v118 rates, CPU/temperature, visible framebuffer correctness, forced fast failure fallback, and exact recovery hash.
3. **Separate animation candidate:** DAC screen only; foreground `current_tick` 60/100 accumulator, one render maximum per loop, explicit skipped-phase count, exact tiny rectangle, existing VU/slow telemetry converted to tick deadlines. Start live qualification below 60 Hz and raise only from measured margin.

### Residual risks

- No on-target fast-PIO throughput, pixel correctness, 60-phase latency, USB-audio contention, thermal effect, or long-session recovery evidence was produced in this read-only review.
- Command-mode partial updates can tear; there is no VSYNC/panel-frame evidence, so transaction rates cannot establish visually coherent FPS.
- v118 itself remains unlaunched, so its 88.2/96-kHz and recorder margin must not be treated as a validated base for rendering stress.
- Historical v67/v68 outcomes are not documented in the canonical ledger beyond artifact names.
- The configured `intercom`/supervisor extension was unavailable due runner configuration; no supervisor-tool coordination is claimed.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Review gives severity-tagged findings with exact paths/lines for LCD locking and fallback, startup, statusbar/dashboard cadence, tick ISR behavior, verifier constraints, and residual risks."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "Targeted read-only inspection of LCD driver, statusbar, DAC dashboard, main startup, tick scheduler, viewport update path, v118 README, roadmap, ledger, and verify-port.py",
      "result": "passed",
      "summary": "Verified code paths and cited concrete line-level evidence."
    },
    {
      "command": "Python simulation of a 60/100 phase accumulator over 100 ticks",
      "result": "passed",
      "summary": "Produced exactly 60 events, with deterministic one/two-tick spacing and zero residual accumulator."
    },
    {
      "command": "git diff --cached --quiet",
      "result": "passed",
      "summary": "No staged changes were present."
    }
  ],
  "validationOutput": [
    "Existing fast enable sets readiness unconditionally; current verifier explicitly requires autostart absent.",
    "LCD update holds a mutex during damage scan/staging and panel transfer; tick tasks execute in timer IRQ context.",
    "DAC loop is currently 20 Hz and uses loop-count-based slow telemetry, so a one-tick timeout requires separate cadence gates.",
    "A 32-bit full-screen pixel counter at 60 Hz wraps in approximately 497 seconds."
  ],
  "residualRisks": [
    "No hardware throughput, tearing, USB-audio contention, thermal, or recovery validation was performed.",
    "v118 remains offline-only and unlaunched.",
    "Historical v67/v68 live outcomes are absent from the canonical ledger."
  ],
  "noStagedFiles": true,
  "diffSummary": "No product source edits; only the required read-only design-review artifact was written.",
  "reviewFindings": [
    "critical: firmware/kernel/include/tick.h:45-56 and lcd-fiio-x5.c:974-1050 - rendering from a 100-Hz tick task can deadlock on lcd_mutex and block IRQ/USB audio.",
    "high: lcd-fiio-x5.c:513-520 - fast-PIO enable marks readiness without a bounded begin/end self-test.",
    "high: x5-research/verify-port.py:696-712 - verifier currently requires monitor-only fast PIO and rejects autostart.",
    "high: apps/fiiox5_usb_ui.c:708-716,781-797,831-839 - lowering the DAC loop timeout without tick-gating existing work changes VU and diagnostics cadence.",
    "medium: lcd-fiio-x5.c:811-839 - existing update counters are flush/fast attempts, not requested or presented frames.",
    "medium: apps/gui/viewport.c:223-229 - a high-rate statusbar overlay feeds back into full screen update requests."
  ],
  "manualNotes": "Recommendation is no-go for the combined v119 plan; split instrumentation, fast enable, and animation into separately qualified candidates. Intercom was unavailable by configuration."
}
```
