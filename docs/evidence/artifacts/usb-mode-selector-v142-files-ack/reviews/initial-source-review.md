## Review

**Verdict: BLOCK offline artifact packaging.** The active and idle ACK paths are correctly ordered, but a real START/Files interleaving can leave the recorder permanently stuck in `USB_REC_STARTING`. This must be resolved and covered by a test before packaging.

### Blocker

- **High — a START racing with Files can be discarded while its published state remains stale.** `usb_recorder_start()` publishes `USB_REC_STARTING` before posting `USB_REC_EVENT_START` (`apps/fiiox5_usb_ui.c`, approximately lines 397-410). Meanwhile, the Files branch acknowledges and calls `usb_wait_for_disconnect()` (`apps/fiiox5_usb_ui.c:282-305`); that wait deliberately consumes and discards every event until `SYS_USB_DISCONNECTED` (`firmware/usb.c:900-930`). A valid interleaving is:
  1. UI publishes `USB_REC_STARTING` and is preempted before `queue_post(START)`.
  2. Files broadcasts `SYS_USB_CONNECTED`.
  3. UI posts START behind CONNECT.
  4. Recorder handles CONNECT while locally inactive, ACKs, then its disconnect wait consumes/discards START.
  5. Status remains `USB_REC_STARTING` after Files exits.

  Subsequent starts are rejected by the transient-state guard, and `usb_recorder_stop()` can move it to `USB_REC_STOPPING` while its STOP event is ignored because local `active` is false. The same stale STARTING outcome can occur if a new start is posted after active finalization but before the recorder enters the disconnect wait. Resolve transient state for commands discarded before disconnect, or serialize command publication/posting with the USB-storage lifecycle. Add an explicit test for both interleavings.

### Note

- **Medium — the focused test does not model the blocker.** `x5-research/test_v142_files_ack.py:63-126` models only a boolean `active`/`blocked` pair. `private_start()` while blocked records a trace marker but has no `USB_REC_STARTING` state published before enqueue, so it cannot detect the source's stale-state race. Its source checks are textual ordering checks, not an event/state interleaving test.

- **Low — finalization ignores `close()` failure.** `usb_recorder_finalize()` calls `close(fd)` but returns only the prior header-write/`fsync` result (`apps/fiiox5_usb_ui.c:228-244`). The handle-release call is correctly before ACK, so this is not the deadlock blocker, but a close failure can be reported as saved. Preserve/report close failure if Rockbox's close contract can return an error after `fsync`.

- **Evidence/provenance — `<TEMP_PATH>` is not actually based on v125.** Its old path is `artifacts/usb-mode-selector-v119/source-current/apps/fiiox5_usb_ui.c`, and it also contains the unrelated conditional 24-bit dashboard label. The lifecycle hunk is reviewable, but the supplied patch does not by itself prove an isolated v142 delta against the requested v125 baseline. Regenerate the packaging diff from the intended immediate baseline and separate or explain the display hunk.

- `plan.md` and `progress.md` requested by the task were absent (`ENOENT`), so no plan/progress assertions could be checked.

### Correct

- **Active path ordering is sound:** `usb_audio_record_stop()` → ring drain → WAV header rewrite → `fsync()` → `close()` → fd invalidation → status publication → exact `usb_acknowledge(SYS_USB_CONNECTED_ACK, event.data)` (`apps/fiiox5_usb_ui.c:246-305`). The compiled disassembly preserves this call order in `usb_recorder_stop_and_finalize` and `usb_recorder_thread` (`build/usb-mode-selector-v142-files-ack/fiiox5_usb_ui.dis`).
- **Idle path ACK is exact:** it uses the received broadcast sequence, matching the sequence check in `firmware/usb.c:609-629` and the exclusive-storage contract documented in `firmware/export/usb.h:67-76`.
- **Finalization failure still releases the handle before ACK:** the helper always invokes finalization/close and invalidates `fd`, then publishes `USB_REC_ERROR` before ACK.
- **The queue should remain broadcast-enabled.** `queue_init(&usb_recorder_queue, true)` is necessary because this persistent worker can own an SD-backed descriptor. Registered queues are counted by `queue_broadcast`; hiding it with `false` would allow `disk_unmount_all()` after other ACKs while the recorder still owns/uses the file. The defect is transient command/state cleanup during `usb_wait_for_disconnect()`, not broadcast registration.
- The focused test passed, full verifier log ends in `PORT VERIFICATION PASSED`, and the disassembly confirms the intended ACK call sequence. These checks do not cover the blocker above.
- No hardware was accessed and no source files were edited. Git reported no staged files.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete high-severity stale STARTING race cited in apps/fiiox5_usb_ui.c and firmware/usb.c, plus test and provenance findings."
    }
  ],
  "changedFiles": [
    "apps/fiiox5_usb_ui.c"
  ],
  "testsAddedOrUpdated": [
    "x5-research/test_v142_files_ack.py"
  ],
  "commandsRun": [
    {
      "command": "python3 x5-research/test_v142_files_ack.py",
      "result": "passed",
      "summary": "Printed: v142 Files ACK source/model checks passed; test does not model transient-state races."
    },
    {
      "command": "git diff --check -- firmware/export/usb.h firmware/usb.c",
      "result": "passed",
      "summary": "No whitespace errors reported for the inspected tracked files."
    },
    {
      "command": "git diff --ignore-space-at-eol -- firmware/export/usb.h firmware/usb.c",
      "result": "passed",
      "summary": "Inspected selector/exclusive-storage implementation; these are broad port changes, not an isolated v142 patch."
    },
    {
      "command": "git status --short -- apps/fiiox5_usb_ui.c firmware/export/usb.h firmware/usb.c x5-research/test_v142_files_ack.py build/usb-mode-selector-v142-files-ack/verify-port.log build/usb-mode-selector-v142-files-ack/fiiox5_usb_ui.dis; git diff --cached --name-only",
      "result": "passed",
      "summary": "Focused status showed usb.h/usb.c modified and fiiox5_usb_ui.c untracked; cached name list was empty."
    }
  ],
  "validationOutput": [
    "Focused source/model test passed.",
    "build/usb-mode-selector-v142-files-ack/verify-port.log ends with PORT VERIFICATION PASSED.",
    "Compiled disassembly confirms stop/drain/finalize/publish/ACK/wait ordering.",
    "No staged files."
  ],
  "residualRisks": [
    "Blocking START/Files race can leave recorder status permanently USB_REC_STARTING or USB_REC_STOPPING.",
    "Focused model omits transient state and enqueue/broadcast interleavings.",
    "close() failure is not reflected in recorder result.",
    "Supplied patch is based on v119 rather than v125 and includes an unrelated display hunk."
  ],
  "noStagedFiles": true,
  "diffSummary": "Lifecycle change factors stop/drain/finalize into a helper and adds recorder ACK/wait handling for Files; supplied patch also changes the DAC bit-depth label and is based on v119, not v125.",
  "reviewFindings": [
    "blocker: apps/fiiox5_usb_ui.c:282-305 and approximately 397-410 - STARTING is published separately from START enqueue, and usb_wait_for_disconnect can discard START without clearing transient state.",
    "medium: x5-research/test_v142_files_ack.py:63-126 - model cannot represent the stale-state race.",
    "low: apps/fiiox5_usb_ui.c:228-244 - close failure is ignored.",
    "note: <TEMP_PATH> - old side is v119 and includes an unrelated 24-bit label hunk."
  ],
  "manualNotes": "Ship verdict for offline packaging only: BLOCK. The requested intercom extension was unavailable due runner configuration; no supervisor bridge work was claimed. plan.md and progress.md were absent."
}
```
