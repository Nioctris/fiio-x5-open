## Review

**Verdict: blockers are present (3); v117 should not be released or launched as the accepted X5 Link candidate yet.**

- **Blocker (high) — a rejected transaction can still be committed as partial metadata.** `x5_link_apply_report()` returns an error for a bad field, offset, length, or text byte without closing/poisoning the open transaction (`firmware/usbstack/usb_hid.c:265-279`). `SET_REPORT` only records that status (`firmware/usbstack/usb_hid.c:905-907`). A subsequent same-sequence `COMMIT` unconditionally publishes staging and closes the transaction (`firmware/usbstack/usb_hid.c:302-312`). Thus `RESET; valid TEXT; invalid TEXT; COMMIT` publishes the valid prefix, contrary to the documented “no ... partial commit” guarantee (`x5-research/X5_LINK.md:98-101`). Require a new RESET after any semantic error, or retain an explicit poisoned flag that COMMIT rejects.

- **Blocker (high) — malformed/short EP0 OUT completions are parsed as complete 64-byte reports.** The core queues the actual control completion `status` and `length` (`firmware/usbstack/usb_core.c:1308-1310`), but its USB-thread handler ignores both and calls the class request with the full 256-byte control-buffer capacity (`firmware/usbstack/usb_core.c:501-510`). Consequently `usb_hid_set_report()`'s `reqdata_size >= 64` test (`firmware/usbstack/usb_hid.c:900-906`) does not prove that 64 current bytes arrived. A short/error transfer can parse stale bytes and mutate/publish metadata. The completion must be rejected unless status is success and actual length equals `wLength`, with the actual received length propagated to the class driver.

- **Blocker (high) — firmware does not validate UTF-8 before publication/rendering.** TEXT accepts every nonzero byte `>= 0x20`, including isolated continuation bytes, overlong encodings, surrogates, and truncated multibyte tails (`firmware/usbstack/usb_hid.c:265-281`); COMMIT then publishes them (`firmware/usbstack/usb_hid.c:302-312`), and the UI passes them directly to `lcd_putsxy()` (`apps/fiiox5_usb_ui.c:543-569`). Rockbox's decoder consumes the terminating NUL while handling a truncated sequence (`firmware/common/unicode.c:536-571`), and bidi conversion continues from the returned pointer (`firmware/bidi.c:178-181`). The current zero-filled fixed fields limit the immediate damage, but malformed input is accepted despite the stated UTF-8/malformed-report contract. Validate each complete field at COMMIT (allowing code points to span TEXT chunks), rejecting invalid UTF-8 and noncharacters/control policy as intended.

- **Note (medium) — HID queue lifecycle is not atomic with disconnect.** Pair-slot reservation is IRQ-protected, but `active` is tested before interrupts are disabled (`firmware/usbstack/usb_hid.c:1116-1122`), while disconnect clears `active`, indexes, and lengths in the USB thread without the same critical section (`firmware/usbstack/usb_hid.c:854-866`). If preempted after the `active` check, the UI can enqueue after disconnect; `usb_hid_try_send_drv()` does not recheck `active` (`firmware/usbstack/usb_hid.c:1087-1105`). The JZ driver safely returns `-1` for an unallocated endpoint (`firmware/target/mips/ingenic_jz47xx/usb-jz4760.c:1584-1595`), so the likely symptom is a silently dropped command rather than memory corruption, but queue/lifecycle state should share one IRQ critical section or lock.

- **Note (medium) — generation reset can leave stale on-screen metadata across a fast reset/reconnect.** Both disconnect and init-connection reset generation to zero (`firmware/usbstack/usb_hid.c:197-205, 820-829, 854-866`). The UI redraws only when validity changes or generation differs (`apps/fiiox5_usb_ui.c:806-816`). If reset, host recommit, and generation returning to the previous value all occur between 50 ms UI polls, validity remains true and the new metadata is not redrawn. Keep a monotonic session epoch/generation across reconnects or expose a separate connection generation.

- **Note (low) — seek actions are repeated one-shot clicks, not a held HID control.** The target keymap emits repeated `ACTION_WPS_SEEKFWD/BACK` and a final `ACTION_WPS_STOPSEEK` (`apps/keymaps/keymap-xduoox3.c:84-89`), while the DAC screen sends a complete press/release pair for every repeat and ignores STOPSEEK (`apps/fiiox5_usb_ui.c:731-738`; `firmware/usbstack/usb_hid.c:1172-1184`). Host fast-forward/rewind behavior may therefore be app-dependent and the five-slot queue can drop repeat clicks under delay. A held press followed by release on STOPSEEK would match the physical gesture more closely.

- **Correct — mutex/callback context is valid.** Metadata SET/GET and class connect/disconnect run through queued USB-thread request handling (`firmware/usbstack/usb_core.c:501-515`), while the dashboard is the main/UI thread. Every staging/published read, write, and clear is under `x5_link_mutex` (`firmware/usbstack/usb_hid.c:318-328, 825-828, 863-866, 905-907, 971-988`), and Rockbox mutexes explicitly require thread context (`firmware/kernel/mutex.c:39-43`). No mutex use was found in the fast IRQ completion path.

- **Correct — fixed-field bounds and NUL termination are otherwise sound.** RESET zeroes the whole staging object; append offset must equal current byte length; `offset + length` must remain strictly below capacity; payload NUL/C0 bytes are rejected; and every accepted append writes a terminator (`firmware/usbstack/usb_hid.c:251-281`). The published snapshot is copied atomically under the mutex (`firmware/usbstack/usb_hid.c:302-310, 318-328`).

- **Correct — button remapping preserves local volume and recording cleanup.** Center release maps to source Play/Pause, Previous/Next to source navigation, wheel and hardware volume actions remain local, and long Shortcuts maps to `ACTION_WPS_QUICKSCREEN` (`apps/keymaps/keymap-xduoox3.c:77-100`; `apps/fiiox5_usb_ui.c:708-757`). Leaving DAC still performs the existing bounded recorder stop/finalize wait (`apps/fiiox5_usb_ui.c:878-880`). No static recording-path regression beyond the intentional control remap was found.

- **Correct — resource growth is bounded but should be recorded.** The metadata struct is 420 bytes and two static copies consume 840 bytes; the v117 ELF is +5,576 text, +140 data, and +1,468 BSS versus v116 (3,445,876 vs 3,438,692 total bytes by `mipsel-elf-size`). The UI adds one approximately 420-byte automatic snapshot to the 7,424-byte main stack (`build/usb-mode-selector-v117/rockbox.map:10821-10826`). This is modest for the configured 64 MiB target, but no stack-watermark/live soak evidence exists yet.

- **Note — validation gaps.** The host unit suite passes, but it tests host packet construction only (`x5-research/test_x5_link.py:21-72`); it does not execute the firmware parser, error poisoning, short EP0 completion, reconnect-generation, or malformed UTF-8 cases. `plan.md` and `progress.md` requested by the task were absent at repository root, so no claims from those files could be checked. The runtime also reported that `intercom` was not allowlisted; no supervisor coordination was claimed or attempted.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Review contains three release blockers plus medium/low findings with concrete file:line evidence, and documents verified correct behavior and residual risks."
    }
  ],
  "changedFiles": [],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "git diff --ignore-space-at-eol --check -- apps/fiiox5_usb_ui.c firmware/usbstack/usb_hid.c firmware/usbstack/usb_hid.h firmware/export/config/fiiox5.h apps/keymaps/keymap-xduoox3.c",
      "result": "passed",
      "summary": "No whitespace errors in the reviewed semantic changes."
    },
    {
      "command": "python3 x5-research/test_x5_link.py && python3 x5-research/x5-link.py self-test",
      "result": "passed",
      "summary": "Four host packet tests passed and self-test reported X5_LINK_SELF_TEST_OK; firmware malformed/race paths remain untested."
    },
    {
      "command": "/opt/rockbox-toolchain/bin/mipsel-elf-size build/usb-mode-selector-v116/rockbox.elf build/usb-mode-selector-v117/rockbox.elf",
      "result": "passed",
      "summary": "Measured v117 growth of 5,576 text, 140 data, and 1,468 BSS bytes."
    }
  ],
  "validationOutput": [
    "Host tests: Ran 4 tests, OK; X5_LINK_SELF_TEST_OK reports=9 report_size=64.",
    "Existing build/usb-mode-selector-v117/verify-port.log ends PORT VERIFICATION PASSED, but its regex/static checks do not cover the reported parser and lifecycle failures.",
    "No project/source files were modified by this read-only review."
  ],
  "residualRisks": [
    "Firmware parser lacks executable malformed-report tests, including invalid UTF-8 and error-then-COMMIT.",
    "Actual EP0 short/error completion handling and reconnect timing require target-side validation after fixes.",
    "HID queue behavior under physical disconnect, bus reset, and rapid seek repeats is not live-qualified.",
    "Recorder plus metadata UI main-stack watermark and long DAC soak remain unmeasured.",
    "Requested plan.md and progress.md were missing."
  ],
  "noStagedFiles": true,
  "diffSummary": "Review-only; current v117 adds DAC HID media controls, transactional X5 Link metadata, UI rendering, and a new DAC PID. No source edits were made.",
  "reviewFindings": [
    "blocker: firmware/usbstack/usb_hid.c:265-312 - semantic error does not poison the transaction, so COMMIT can publish a partial prefix",
    "blocker: firmware/usbstack/usb_core.c:501-510 and firmware/usbstack/usb_hid.c:900-906 - actual EP0 completion status/length are discarded, allowing short/error reports to parse stale bytes",
    "blocker: firmware/usbstack/usb_hid.c:265-312 and apps/fiiox5_usb_ui.c:543-569 - malformed UTF-8 is accepted, published, and rendered",
    "medium: firmware/usbstack/usb_hid.c:854-866,1087-1138 - disconnect and producer queue lifecycle are not covered by one critical section",
    "medium: firmware/usbstack/usb_hid.c:197-205 and apps/fiiox5_usb_ui.c:806-816 - reconnect generation reuse can suppress redraw and leave stale text"
  ],
  "manualNotes": "Blockers are present. The unavailable intercom tool was a runtime allowlist configuration error; no tool-dependent coordination success is claimed."
}
```
