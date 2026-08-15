## Review

- **Correct:** `apps/fiiox5_usb_ui.c:295-332` now closes the prior START race. The recorder takes `usb_recorder_mutex`, sets `usb_recorder_storage_locked`, and converts inactive `STARTING`/`STOPPING` to terminal `USB_REC_ERROR` before releasing the mutex. START and STOP publish their transient state and post the matching private event under the same mutex (`apps/fiiox5_usb_ui.c:433-467`). Thus either the command publication/post wins atomically, or Files locks first and the command is rejected; if CONNECT was already ahead in the queue, the transient is canceled before `usb_wait_for_disconnect()` discards the queued command.
- **Correct:** START/STOP/CONNECT interleavings are terminal. A START ahead of CONNECT is handled by the single recorder thread and any opened file is subsequently finalized by CONNECT; CONNECT ahead of START cancels `STARTING`; CONNECT against active/queued STOP uses the same finalize path and publishes `SAVED` or `ERROR` before waiting (`apps/fiiox5_usb_ui.c:311-327,400-409`). No path leaves `STARTING` or `STOPPING` after CONNECT handling.
- **Correct:** No mutex deadlock was found. The recorder never holds `usb_recorder_mutex` while blocking in `usb_wait_for_disconnect()` or while doing file I/O (`apps/fiiox5_usb_ui.c:300-327`). `queue_post()` is non-blocking and releases its queue core lock before returning (`firmware/kernel/queue.c:409-435`), and `usb_audio_record_dropped_bytes()` is a plain read (`firmware/usbstack/usb_audio.c:776-779`).
- **Correct:** The active WAV is stopped, drained, header-finalized, fsynced and closed before the exact ACK using `event.data` (`apps/fiiox5_usb_ui.c:257-278,311-327`). `close()` failure makes finalization fail and its errno is propagated to terminal `USB_REC_ERROR`; an earlier drain errno is preserved (`apps/fiiox5_usb_ui.c:242-278`).
- **Correct:** After ACK, `usb_wait_for_disconnect()` consumes all events until `SYS_USB_DISCONNECTED` (`firmware/usb.c:899-912`). `usb_recorder_storage_locked` remains true throughout that wait, so UI START/STOP cannot enqueue work, and the recorder executes no directory, mount, open, write, fsync, or close operation until disconnect (`apps/fiiox5_usb_ui.c:323-332,433-467`).
- **Correct:** The focused test directly models the prior queued-CONNECT/START race and verifies terminal ERROR/retry (`x5-research/test_v142_files_ack.py:149-159`), Files-lock-first START rejection (`x5-research/test_v142_files_ack.py:139-147`), close-before-exact-ACK and finalize failure (`x5-research/test_v142_files_ack.py:139-165`). Its source contract also checks atomic START and STOP publication/post and the CONNECT close/ACK/wait order (`x5-research/test_v142_files_ack.py:31-84`). `x5-research/verify-port.py:455-542` duplicates the compiled-port source contract; the supplied `verify-port.log` ends in `PORT VERIFICATION PASSED`.
- **Note (low):** The behavioral model does not enumerate STOP-vs-CONNECT permutations as separate model cases and does not inject failures into compiled C; STOP is covered structurally and shares the tested finalize helper. This is a residual test-depth limitation, not a correctness blocker for this narrowly scoped package.
- **Correct:** `<TEMP_PATH>` applies cleanly to the v119 source baseline and reproduces the current `apps/fiiox5_usb_ui.c` byte-for-byte. `build/usb-mode-selector-v142-files-ack/v125-object-equivalence.txt:1-4` reports all 615 reconstructed objects common and only `apps/fiiox5_usb_ui.o` changed. `fiiox5_usb_ui.dis` confirms the mutex gates, shared stop/finalize calls, close result handling, exact ACK, and disconnect wait are present in the compiled object.
- **Correct:** No staged files are present. The large working-tree status is pre-existing line-ending/untracked port noise; this review made no source or hardware changes.

## Verdict

**SHIP — no blocker found for packaging v142-files-ack.** The prior stale-`STARTING` blocker is closed. This is an offline/source/package verdict only; no hardware run or runtime fault-injection claim is made.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete severity-tagged findings cite apps/fiiox5_usb_ui.c, focused/model tests, verify-port checks, queue/USB implementation, and compiled artifact evidence."
    }
  ],
  "changedFiles": [
    "apps/fiiox5_usb_ui.c",
    "x5-research/test_v142_files_ack.py",
    "x5-research/verify-port.py"
  ],
  "testsAddedOrUpdated": [
    "x5-research/test_v142_files_ack.py",
    "x5-research/verify-port.py"
  ],
  "commandsRun": [
    {
      "command": "python3 x5-research/test_v142_files_ack.py",
      "result": "passed",
      "summary": "Printed: v142 Files ACK source/model checks passed"
    },
    {
      "command": "git diff --check -- apps/fiiox5_usb_ui.c x5-research/test_v142_files_ack.py x5-research/verify-port.py",
      "result": "passed",
      "summary": "No whitespace errors reported"
    },
    {
      "command": "test -z \"$(git diff --cached --name-only)\"",
      "result": "passed",
      "summary": "No staged files"
    },
    {
      "command": "apply <TEMP_PATH> to a temporary copy of artifacts/usb-mode-selector-v119/source-current/apps/fiiox5_usb_ui.c and compare with current source",
      "result": "passed",
      "summary": "Patch return code 0; patched file equals current source byte-for-byte"
    },
    {
      "command": "read build/usb-mode-selector-v142-files-ack/verify-port.log",
      "result": "passed",
      "summary": "Supplied log ends PORT VERIFICATION PASSED, including recorder serialization/ACK contract"
    },
    {
      "command": "inspect v125-object-equivalence.txt and fiiox5_usb_ui.dis",
      "result": "passed",
      "summary": "Only fiiox5_usb_ui.o differs among 615 objects; compiled control flow contains the reviewed fix"
    }
  ],
  "validationOutput": [
    "Focused source/model checks passed",
    "Full supplied port verifier passed",
    "Active close/finalize occurs before exact SYS_USB_CONNECTED_ACK",
    "Recorder command gate remains locked until SYS_USB_DISCONNECTED",
    "Prior discarded START reaches terminal ERROR"
  ],
  "residualRisks": [
    "No hardware/runtime concurrency stress was performed by instruction.",
    "The Python behavioral model does not separately enumerate STOP-vs-CONNECT permutations or inject real C I/O failures; structural checks cover those paths."
  ],
  "noStagedFiles": true,
  "diffSummary": "v142 adds a recorder mutex/storage gate around START/STOP state+queue publication, cancels transients when Files wins, finalizes/closes active recording before exact ACK, waits through disconnect, and propagates finalization/close failures; focused and verifier contracts were added/updated.",
  "reviewFindings": [
    "no blockers",
    "low: focused behavioral model omits explicit STOP-vs-CONNECT permutation cases, though source structure and shared finalize path cover them"
  ],
  "manualNotes": "SHIP for packaging; offline review only. The configured intercom child tool was unavailable, but this did not block local read-only verification or artifact output."
}
```
