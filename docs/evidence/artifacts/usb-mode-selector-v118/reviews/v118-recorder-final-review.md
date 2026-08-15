## Review

- **Blocker (medium): the stale-file retry can consume a queued stop and restart recording after cancellation.** In `apps/fiiox5_usb_ui.c:293-305`, a stale `START` closes/removes its header-only file, publishes `USB_REC_STARTING`, posts a replacement `START`, and immediately continues. If the user stops or exits while the first `START` is preparing its file, `usb_recorder_stop()` publishes `USB_REC_STOPPING` and queues `STOP` (`apps/fiiox5_usb_ui.c:381-390`). The stale branch can then overwrite that state with `STARTING` and append its retry behind the already queued `STOP`. The worker next consumes `STOP` while `active == false`, so the stop branches at `apps/fiiox5_usb_ui.c:311-341` ignore it; it then consumes the replacement `START` and enables capture. On screen exit, `usb_recorder_stop_and_wait()` can consequently time out after two seconds while the background recorder remains active (`apps/fiiox5_usb_ui.c:393-405,891-894`). The retry must preserve cancellation/stop ordering rather than unconditionally reposting `START`, and the verifier needs this `START(old) -> STOP -> stale retry` interleaving covered.

- **No other blocker found in the requested scope.** `SET_CUR` and `usb_audio_record_start(expected)` use the same mutex, so either start validates/enables at the old rate before `SET_CUR` stops it, or `SET_CUR` changes the rate first and start rejects it (`firmware/usbstack/usb_audio.c:506-525,1067-1078`). The mutex is initialized once from class-driver init and deliberately not reinitialized across `usb_core_exit()`/`usb_core_init()` cycles (`firmware/usbstack/usb_audio.c:687-695`; `firmware/usbstack/usb_core.c:447-483`), matching the kernel prohibition on reinitializing a published mutex (`firmware/kernel/mutex.c:28-35`). The current objects are newer than the reviewed sources; `build-final-2.log:1-15` rebuilds both affected objects and links without warnings. The saved and independently rerun verifier both end in `PORT VERIFICATION PASSED` (`build/usb-mode-selector-v118/verify-port.log:112-121`), but its recorder assertion at `x5-research/verify-port.py:1103-1117` is lexical and does not detect the stop/retry event-order blocker above.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "One medium functional blocker is demonstrated with a concrete queue interleaving and citations to apps/fiiox5_usb_ui.c:293-305,311-341,381-405,891-894; mutex, lifecycle, current-build, verifier evidence, and residual risk are also cited."
    }
  ],
  "changedFiles": [],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "PATH=/opt/rockbox-toolchain/bin:$PATH python3 x5-research/verify-port.py --source . --app-build build/usb-mode-selector-v118 --selector-build build/usb-mode-selector-v118 --boot-build build/boot-v60",
      "result": "passed",
      "summary": "Current verifier completed all checks and ended PORT VERIFICATION PASSED."
    },
    {
      "command": "stat source/object/build timestamps; mipsel-elf-readelf/nm; git diff --check on scoped files; git diff --cached --name-only",
      "result": "passed",
      "summary": "Affected objects and ELF are newer than reviewed sources; entry is 0x80004000, ABI is soft-float, no undefined or NAND-mutation symbols were found, scoped diff check passed, and there are no staged files."
    },
    {
      "command": "inspect build/usb-mode-selector-v118/build-final-2.log and verify-port.log; compare ZIP-embedded and standalone rockbox.x5",
      "result": "passed",
      "summary": "Final build log recompiles recorder/UI sources without warnings; saved verifier passes; ZIP has 212 entries/39 codecs and embeds the exact standalone image SHA-256 c2ae24cbce42c177ebf9ac0ffb9e07879255d58834db29e6e91fbcd5345e24ea."
    }
  ],
  "validationOutput": [
    "Shared mutex makes SET_CUR versus expected-frequency start mutually exclusive and prevents stale-rate capture enablement.",
    "Mutex initialization is one-time across repeated USB core lifecycle calls.",
    "build/usb-mode-selector-v118/verify-port.log:121: PORT VERIFICATION PASSED.",
    "Remaining failure sequence: START(old) -> user STOP queued -> stale START handler reposts START(new) -> inactive worker discards STOP -> retry starts recording."
  ],
  "residualRisks": [
    "A stale empty-file retry can override USB_REC_STOPPING, consume STOP while inactive, and enable recording after the user cancelled or left the DAC screen; the current verifier does not model this queue interleaving."
  ],
  "noStagedFiles": true,
  "diffSummary": "The reviewed fix adds shared SET_CUR/start mutex serialization, expected-rate validation, stale header-only file removal/retry, one-time mutex initialization, rebuilt v118 outputs, and lexical verifier coverage; retry cancellation ordering remains incorrect.",
  "reviewFindings": [
    "medium blocker: apps/fiiox5_usb_ui.c:293-305,311-341,381-405 - stale retry can queue behind STOP, causing STOP to be ignored while inactive and recording to restart after cancellation.",
    "no other blockers: firmware/usbstack/usb_audio.c:506-525,687-695,1067-1078 and build/usb-mode-selector-v118/verify-port.log:112-121 verify serialization, lifecycle, current build, and passing offline verifier."
  ],
  "manualNotes": "Read-only review only; no source/build files were edited and no hardware was accessed. The requested intercom/supervisor tool was unavailable due child-tool configuration, so no supervisor contact is claimed."
}
```
