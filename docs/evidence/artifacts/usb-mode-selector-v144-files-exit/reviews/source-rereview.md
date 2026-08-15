# v144 Files local-exit corrective source rereview

Date: 2026-07-25

Verdict: **SHIP before build.** The three prior test blockers are closed. This verdict authorizes the planned clean normal/bootloader build and later offline gates only; it does not authorize packaging or hardware execution.

## Review

- **Correct — actual header-derived predicate vectors:** `x5-research/test_v144_files_exit.py:36-67` reads the current numeric definitions from `firmware/export/button.h`, the X5 `button-target.h`, and `firmware/kernel/include/queue.h`, then expands the current system-event encoding. The resulting values are `BUTTON_REL=0x02000000`, `BUTTON_REPEAT=0x04000000`, `BUTTON_REDRAW=0x20000000`, `SYS_TIMEOUT=0x80000000`, `SYS_USB_DISCONNECTED=0x90000002`, and `SYS_CHARGER_DISCONNECTED=0xa0000002`, matching `firmware/export/button.h:93-101`, `firmware/target/mips/ingenic_jz47xx/fiio_x5/button-target.h:8-17`, and `firmware/kernel/include/queue.h:28-58`. The compiled vectors at `x5-research/test_v144_files_exit.py:73-113` include the actual predicate header and accept only exact Back/Select releases while rejecting press, repeat, combined release, Shortcut/wheel release, redraw, timeout, USB disconnect, charger disconnect, zero, and `-1`.
- **Correct — exact production predicate:** `apps/gui/fiiox5_usb_exit.h:10-14` uses equality for only `BUTTON_BACK | BUTTON_REL` and `BUTTON_SELECT | BUTTON_REL`; it does not mask modifiers or accept combinations.
- **Correct — explicit conditional mode-save assertion:** `x5-research/test_v144_files_exit.py:148-157` searches specifically for the X5 `if (mode_changed) settings_save()` block, requires it after the event-loop call, and requires exactly one candidate condition. This now targets `apps/gui/usb_screen.c:342-344`, rather than accidentally accepting the unrelated HID keypad save at lines 322-326. Production still ACKs before input at `apps/gui/usb_screen.c:315-317`, and `handle_usb_events()` returns only on real `SYS_USB_DISCONNECTED` at lines 118-123.
- **Correct — queued asynchronous interleavings:** `x5-research/test_v144_files_exit.py:169-248` separates local release, queued mode handling, teardown/release, and Charging reconnect. `model_contract()` at lines 251-264 inserts the recorder ACK in all four required positions: before mode handling, between mode and teardown, after teardown, and after Charging reconnect. Every case asserts zero stranded ACKs, no remaining request/enable, one disconnect broadcast, a released recorder waiter, no queued manager work, and one remount iff the recorder ACK enabled Files before mode handling. The observed summaries were respectively remount counts `1,0,0,0`, with `acks=0`, `requested=0`, `enabled=0`, `disconnects=1`, and `recorder_released=1` in every case.
- **Correct — source/model correspondence:** `apps/gui/usb_screen.c:125-130` only latches the one-shot Charging request; `firmware/usb.c:120-140,186-193` queues the mode change. The manager marks the host absent and schedules teardown at `firmware/usb.c:651-670`; exclusive release is idempotent and broadcasts the real disconnect at `firmware/usb.c:1041-1056`. On the normal host-present path, `usb_set_host_present(false)` can release at mode handling; on teardown/core deconfiguration the release is safely repeated/no-op. The model's before/after-release states cover both a waiting recorder and an already-pending disconnect.
- **Correct — v142 recorder regression retained:** `apps/fiiox5_usb_ui.c:295-331` still closes/finalizes before the exact recorder ACK and then waits for disconnect. It is byte-identical to the immutable v142 source snapshot, and `x5-research/test_v142_files_ack.py` passes.
- **Note — scope of this verdict:** no clean v144 build, object-delta comparison, full verifier, package, or live run was part of this corrective source rereview. Those remain mandatory later gates in `x5-research/v144-files-exit-analysis/PLAN.md`.
- **Note — persistence risk:** a successful local exit intentionally permits `settings_save()` after the real disconnect/remount. A future live contract must include that filesystem write and integrity checks; v142's blanket read-only claim does not carry over.
- **Note — repository state:** the candidate production delta inspected is the modified `apps/gui/usb_screen.c` plus new `apps/gui/fiiox5_usb_exit.h`; the focused test is `x5-research/test_v144_files_exit.py`. The repository has extensive pre-existing port and line-ending changes, so only the focused semantic diff was used. No staged files exist.
- **Note — tooling configuration:** the reviewer runtime advertised an unavailable `intercom` child tool. No tool-dependent supervisor action was needed; this review used only local read-only inspection/test commands plus this requested report write.

## Validation

- `python3 x5-research/test_v144_files_exit.py` — passed: `V144_FILES_EXIT_OK`.
- `python3 x5-research/test_v142_files_ack.py` — passed: `v142 Files ACK source/model checks passed`.
- `cmp -s apps/fiiox5_usb_ui.c artifacts/usb-mode-selector-v142-files-ack/source-current/apps/fiiox5_usb_ui.c` — passed; byte-identical.
- `git diff --check -- apps/gui/usb_screen.c` — passed.
- Focused four-position model state dump — passed; all terminal invariants held, with the expected remount vector `1,0,0,0`.
- `git diff --cached --name-only` — empty; no staged files.

## Residual risks

- Build/link behavior, v142-to-v144 object isolation, ABI/undefined/NAND audits, ZIP/image equality, and the full verifier remain untested until the planned new versioned builds.
- Both physical exit buttons, settings persistence, remount integrity, and recovery remain live-unqualified.
