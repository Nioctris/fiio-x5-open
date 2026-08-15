## Review

### Verdict

- **Blocker (HIGH): v119 is not ready for hardware qualification as currently presented.** The counter core and multi-run accounting are sound, and fast PIO remains monitor-only, but the statusbar overlay visibly conflicts with the RTC clock, both overlays mislabel a presented-request rate as FPS, and the Dev `lcd` response is not bounded for its 384-byte buffer.

### Correct

- **Correct — mutex-consistent 64-bit accounting:** all cumulative request/flush/pixel counters are 64-bit (`firmware/target/mips/ingenic_jz47xx/fiio_x5/lcd-fiio-x5.c:114-126`), and the sampler reads and rebases them while holding `lcd_mutex` (`lcd-fiio-x5.c:554-595`). This avoids torn MIPS32 reads and keeps all six returned rates from different intervals from being mixed.
- **Correct — tick/rate calculation for normal Rockbox wrap assumptions:** the sampler waits for at least `HZ`, computes deltas over the actual elapsed ticks, and caches the result for faster callers (`lcd-fiio-x5.c:560-589`). The v119 object compiles the subtraction as modulo `subu` and compares it unsigned. The existing `sample_tick == 0` sentinel only has a residual ambiguity if a sample occurs exactly at tick zero/wrap; it is not a practical v119 launch blocker.
- **Correct — accepted request semantics:** `lcd_perf_requests` increments only after clipping, after the second `lcd_ready` check, and under the mutex (`lcd-fiio-x5.c:1016-1063`). Unchanged accepted requests are counted separately and do not become presented requests (`lcd-fiio-x5.c:1085-1089`).
- **Correct — multi-run failures are not falsely presented:** the multi-run path retains `all_ok`, aborts after a failed flush, and increments `presented` only after every planned run succeeds; otherwise it increments `failed` (`lcd-fiio-x5.c:1103-1143`). Successfully completed early runs still contribute completed flushes and presented pixels, which accurately represents a partially updated failed request (`lcd-fiio-x5.c:947-950,978-981`).
- **Correct — fast retry semantics:** a partial fast-PIO failure disables fast mode, reopens the same panel window, and retries the full rectangle over GPIO; logical flush/pixel completion is published only after the successful final path (`lcd-fiio-x5.c:927-981`). Thus `presented_pixels` is not inflated by abandoned fast writes.
- **Correct — fast PIO remains monitor-only:** `firmware/export/config/fiiox5.h:84-87` enables hybrid support but does not define `FIIO_X5_LCD_FAST_PIO_AUTOSTART`; the only active enable path is the Dev `fast-on` command (`firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.c:1202-1205`). The verifier also requires autostart to remain absent (`x5-research/verify-port.py:721-727`).
- **Correct — current build is coherent offline:** `make -C build/usb-mode-selector-v119 -q` reported current; the full verifier rerun ended `PORT VERIFICATION PASSED`; the ELF is ELF32 little-endian MIPS, entry `0x80004000`, soft-float, with no undefined or matched NAND mutation symbols. The existing build warnings are unrelated unused legacy LCD/system helpers, not new instrumentation warnings (`build/usb-mode-selector-v119/build.log:141-163`).

### Blockers and smallest fixes

- **Blocker (HIGH) — statusbar presentation text overwrites the RTC clock.** The new field starts at x=362 (`apps/gui/statusbar.c:136-142`) and draws `F%u` in the fixed 10-pixel font (`statusbar.c:402-403`; `build/usb-mode-selector-v119/sysfont.h:6-7`). Even `F0` occupies x=362..381. The enabled RTC clock is five characters wide and is right-aligned at x=349..398 on the 400-pixel X5 (`statusbar.c:643-668`; `firmware/export/config/fiiox5.h:23-25`). The two fields therefore overlap immediately, and `F255` also extends beyond the 400-pixel edge. **Smallest fix:** remove the presentation-rate field from the classic statusbar for instrumentation-only v119; keep CPU/RAM there and retain the Dev/DAC telemetry. If it must remain, explicitly redesign/reclaim the right-side layout and verify the widest value, rather than using x=362.
- **Blocker (HIGH) — `presented requests/s` is labeled as FPS.** A presented request is one successful `lcd_update_rect()` transaction and may contain several flush runs; conversely one GUI frame may issue several requests. There is no VSYNC/frame boundary in this command-mode driver. Nevertheless the DAC says `FPS` (`apps/fiiox5_usb_ui.c:517-528`), the statusbar says `F` (`apps/gui/statusbar.c:402-403`), and the verifier requires the false `"FPS %lu"` label (`x5-research/verify-port.py:697-710`). **Smallest fix:** rename both displays to an explicit transaction label such as `P/s` or `PRES/s`, and change the verifier to require that label and reject `FPS` for this metric.
- **Blocker (MEDIUM) — the Dev `lcd` reply can lose its newline and make the host time out.** `X5_DEBUG_REPLY_SIZE` is 384 (`firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.c:98-100`), while the added reply has twelve unbounded 32-bit decimal fields plus register fields (`debug-fiio_x5.c:940-963`). Substituting maximum-width 32-bit values yields 393 response bytes before the terminating NUL; `snprintf` can retain only 383, truncating at `pc_dir=` and dropping `\r\n`. The host waits specifically for newline and otherwise times out (`x5-research/x5-control.py:114-126`). **Smallest fix:** either raise this reply buffer to at least 394 bytes plus deliberate margin (for example 416), or shorten/remove redundant fields; add a verifier/test that computes or exercises the maximum formatted response and requires both no truncation and final CRLF.
- **Blocker (MEDIUM) — the verifier passes by token presence and currently certifies the two presentation defects above.** Its instrumentation assertion checks declarations/subtraction strings and the presence of `lcd_present_rate`/`FPS`, but does not prove the `all_ok` multi-run placement, Dev reply capacity, or non-overlapping X5 layout (`x5-research/verify-port.py:687-710`). **Smallest fix:** after correcting the UI/reply, add targeted assertions for (1) `presented` only after complete single/multi-run success, (2) `failed` on the multi-run failure exit, (3) bounded newline-terminated Dev formatting, (4) explicit `PRES/s` semantics, and (5) the widest statusbar/DAC text rectangle staying within its allocated region.

### Notes

- **Note (MEDIUM) — overlay feedback is real and should be stated in the test contract.** Both consumers sample before drawing (`apps/gui/statusbar.c:264-277`; `apps/fiiox5_usb_ui.c:517-528`). A changed displayed rate then creates a presentation counted in the next interval. With otherwise steady traffic, that extra request can make the display alternate by one presentation/s; the statusbar path can also trigger a whole statusbar redraw through the `status_info` comparison (`apps/gui/statusbar.c:291-376`). The Dev value is therefore not an unbiased workload measurement while an on-device rate overlay is active. The smallest clean baseline is Dev telemetry with the presentation overlay disabled; otherwise document the metric as inclusive and expect at least ±1 request/s observer effect.
- **Note (LOW) — `lcd_perf_flush_attempts` is dead output state.** It is declared/incremented (`lcd-fiio-x5.c:118,884`) but the sampler exposes only completed flushes (`lcd-fiio-x5.c:570-572`). Either expose it explicitly as `attempt_s` or remove it to keep this instrumentation-only candidate minimal.
- **Note:** no source, build, artifact, card, or hardware changes were made. The required review artifact is the only file written.

### Residual risks

- No hardware run established LCD throughput, visible correctness, USB-audio contention, thermal behavior, or protected recovery for v119.
- The displayed metric remains a command-transaction rate, not proof of coherent visual FPS or absence of tearing.
- v118’s inherited 88.2/96-kHz path remains offline-only, so v119 cannot inherit live high-rate margin evidence.
- Fast PIO is correctly monitor-only here, but its enable routine still marks readiness without a self-test; that remains a blocker for a future autostart candidate, not for this instrumentation-only build (`lcd-fiio-x5.c:528-535`).
- Supervisor/intercom coordination was unavailable because the runner did not load the configured extension; no tool-dependent coordination is claimed.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Severity-tagged findings cite exact LCD, statusbar, DAC UI, Dev monitor, host reader, verifier, config, and build paths/lines; residual risks are listed explicitly."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "PATH=/opt/rockbox-toolchain/bin:$PATH python3 x5-research/verify-port.py --source . --app-build build/usb-mode-selector-v119 --selector-build build/usb-mode-selector-v119 --boot-build build/boot-v60",
      "result": "passed",
      "summary": "Full static verifier ended PORT VERIFICATION PASSED; review found that its instrumentation checks are insufficient for reply/layout/label semantics."
    },
    {
      "command": "PATH=/opt/rockbox-toolchain/bin:$PATH make -C build/usb-mode-selector-v119 -q",
      "result": "passed",
      "summary": "Build products are current relative to the source."
    },
    {
      "command": "mipsel-elf readelf/nm inspection of build/usb-mode-selector-v119/rockbox.elf",
      "result": "passed",
      "summary": "ELF32 little-endian MIPS, entry 0x80004000, soft-float, no undefined or matched NAND mutation symbols."
    },
    {
      "command": "Python maximum-width expansion of the Dev LCD snprintf format",
      "result": "passed",
      "summary": "Proved a 393-byte response versus 383-byte payload capacity, with CRLF truncated."
    },
    {
      "command": "git diff --check on touched tracked instrumentation/UI/verifier files and git diff --cached --quiet",
      "result": "passed",
      "summary": "No whitespace errors in the scoped tracked diff and no staged files."
    }
  ],
  "validationOutput": [
    "PORT VERIFICATION PASSED",
    "make_q_rc=0",
    "v119 rockbox.x5 SHA-256 86acdb026042fcac58cd7094c6a7c90241ddb9c8ee862160ccbabd9cdfdc123e",
    "Maximum Dev LCD response is 393 bytes before NUL; X5_DEBUG_REPLY_SIZE permits only 383 response bytes.",
    "Statusbar F0 occupies x=362..381 while the enabled 10-pixel-font RTC clock occupies x=349..398."
  ],
  "residualRisks": [
    "No v119 hardware, visible-layout, USB-audio contention, thermal, or recovery validation was performed.",
    "Presented requests/s is not coherent panel FPS and cannot prove absence of tearing.",
    "On-device overlays perturb the metric they display.",
    "v118 88.2/96-kHz behavior remains offline-only."
  ],
  "noStagedFiles": true,
  "diffSummary": "Read-only adversarial review; no product source/build edits. Only the required review artifact was written.",
  "reviewFindings": [
    "high blocker: apps/gui/statusbar.c:136-142,402-403 and 643-668 - the new F-rate field overlaps the enabled RTC clock and can clip past LCD width.",
    "high blocker: apps/fiiox5_usb_ui.c:517-528 and x5-research/verify-port.py:697-710 - a presented-request transaction rate is falsely labeled and verifier-required as FPS.",
    "medium blocker: firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.c:98-100,940-963 - maximum LCD reply exceeds its buffer and loses CRLF, causing x5-control.py:114-126 to time out.",
    "medium blocker: x5-research/verify-port.py:687-710 - verifier does not validate multi-run placement, response bounds, or layout despite passing.",
    "medium note: apps/gui/statusbar.c:264-277 and apps/fiiox5_usb_ui.c:517-528 - overlays feed their own presentation into the following sample.",
    "correct: firmware/target/mips/ingenic_jz47xx/fiio_x5/lcd-fiio-x5.c:1016-1143 - accepted, unchanged, fully presented, and partial/failed multi-run requests are separated correctly.",
    "correct: firmware/export/config/fiiox5.h:84-87 and debug-fiio_x5.c:1202-1205 - fast PIO remains explicit monitor-command-only."
  ],
  "manualNotes": "Recommended smallest v119 correction: remove the statusbar rate field, rename DAC/monitor presentation terminology to PRES/s, bound the Dev response, then strengthen the verifier. Intercom was unavailable due runner configuration."
}
```
