## Review

- **Correct:** The prior STOP/retry blocker is gone. On a stale start, the worker closes and removes the empty WAV, publishes terminal `USB_REC_ERROR/EAGAIN`, and returns without posting another `START` or publishing `STARTING` (`apps/fiiox5_usb_ui.c:293-304`). Thus, for `START(old) -> STOP -> stale rejection`, the queued `STOP` may later be ignored while inactive, but there is no replacement `START` behind it and recording cannot restart after cancellation. `usb_recorder_stop_and_wait()` also sees the terminal error and exits instead of timing out on a restarted recorder (`apps/fiiox5_usb_ui.c:380-405`).
- **Correct:** The stale-rate exclusion remains sound. Recorder start and `SET_CUR` serialize on the same mutex; start enables capture only if its expected rate still equals the active rate (`firmware/usbstack/usb_audio.c:506-525`), while a differing accepted `SET_CUR` stops capture before changing the rate (`firmware/usbstack/usb_audio.c:1046-1080`). This prevents new-rate PCM from entering an old-rate WAV.
- **Correct:** The rebuilt v118 objects and ELF are newer than both reviewed source files. The current full offline verifier passes and explicitly reports `USB recorder serializes rate changes and cancels stale starts` followed by `PORT VERIFICATION PASSED`.
- **Blocker:** None found in the requested functional offline scope.
- **Residual risk:** The verifier's recorder check is structural rather than a scheduled concurrency test. The STOP/stale-start interleaving was therefore confirmed by direct control-flow inspection, not runtime hardware execution, as required by this no-hardware review.
- **Note:** The supervisor/intercom bridge was unavailable because the child tool was not configured; no supervisor contact is claimed.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete findings cite apps/fiiox5_usb_ui.c:293-304,380-405 and firmware/usbstack/usb_audio.c:506-525,1046-1080; no remaining functional offline blocker was found and the residual concurrency-test limitation is stated."
    }
  ],
  "changedFiles": [],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "PATH=/opt/rockbox-toolchain/bin:$PATH python3 x5-research/verify-port.py --source . --app-build build/usb-mode-selector-v118 --selector-build build/usb-mode-selector-v118 --boot-build build/boot-v60",
      "result": "passed",
      "summary": "Full current verifier ended PORT VERIFICATION PASSED and accepted stale-start cancellation."
    },
    {
      "command": "source inspection with numbered lines and source/object/ELF timestamp comparison",
      "result": "passed",
      "summary": "Confirmed shared rate serialization, terminal EAGAIN cancellation, no replacement START, and build outputs newer than reviewed sources."
    },
    {
      "command": "read-only stale-branch structural assertions",
      "result": "passed",
      "summary": "Confirmed the stale branch removes the file and publishes EAGAIN error without reposting START or publishing STARTING."
    }
  ],
  "validationOutput": [
    "START(old) -> STOP -> stale rejection now terminates in USB_REC_ERROR/EAGAIN; no queued retry exists to restart capture.",
    "SET_CUR and record_start share usb_record_rate_mutex; a differing rate stops capture before set_playback_sampling_frequency().",
    "PORT VERIFICATION PASSED."
  ],
  "residualRisks": [
    "No remaining functional offline blocker found; event ordering is source-inspected rather than hardware/runtime stress-tested under this no-hardware contract."
  ],
  "noStagedFiles": true,
  "diffSummary": "Reviewed stale recorder start now cancels with terminal EAGAIN after removing the empty file instead of reposting START; the previous STOP/retry restart path is eliminated.",
  "reviewFindings": [
    "no blockers: apps/fiiox5_usb_ui.c:293-304 - stale start terminates with error and does not queue a retry.",
    "resolved: apps/fiiox5_usb_ui.c:380-405 - a queued STOP cannot be followed by an internally reposted START, so cancellation cannot restart recording.",
    "correct: firmware/usbstack/usb_audio.c:506-525,1046-1080 - start/rate-change serialization prevents mixed-rate capture."
  ],
  "manualNotes": "Read-only review; no source/docs/build files were edited and no hardware was accessed. Supervisor bridge unavailable due child-tool configuration."
}
```
