## Review

- **Correct:** The stale-verifier attestation blocker is resolved. `build/usb-mode-selector-v118/verify-port.log:1-23,107-121` now records the exact four rates, 384-byte descriptor/allocation MPS, fresh PID `0525:a4b1`, recorder-order check, 39-codec archive, exact embedded image hash, and ends in `PORT VERIFICATION PASSED`. I independently reran the current verifier against the current v118 build and obtained the same pass.
- **Correct:** The direct active-recording path now stops capture before changing the rate: `firmware/usbstack/usb_audio.c:1028-1057` validates an advertised rate, calls `usb_audio_record_stop()` when it differs, then calls `set_playback_sampling_frequency()`. `usb_audio_record_stop()` disables capture under IRQ exclusion at `firmware/usbstack/usb_audio.c:517-523`. This fixes the prior mixed-rate window for a recorder that is already active.
- **Correct:** Verifier hardening covers the earlier static gaps: exact effective `HW_SAMPR_CAPS` at `x5-research/verify-port.py:180-183`, descriptor/allocation MPS equality and 512-byte FIFO bound at `x5-research/verify-port.py:371-376`, and stop-before-rate-change order at `x5-research/verify-port.py:1103-1109`. Build artifacts are coherent: entry `0x80004000`, MIPS soft-float, no undefined/NAND mutation symbols, 212 ZIP entries/39 codecs, and embedded/standalone image SHA-256 `26b1e578...09dc2` match.

- **Blocker (functional, medium): the recorder-rate fix is still incomplete for a queued/starting recording.** `usb_recorder_start()` publishes `USB_REC_STARTING` and queues the old frequency (`apps/fiiox5_usb_ui.c:352-365`). The worker may then spend time finding/mounting storage, creating the file, and writing its old-rate header before unconditionally calling `usb_audio_record_start()` (`apps/fiiox5_usb_ui.c:259-295`). If `SET_CUR` runs during that interval, its stop sees capture disabled and changes the rate; afterward the worker re-enables capture with the stale header. The dashboard only detects rate mismatch once state is `USB_REC_ACTIVE` and on its polling loop (`apps/fiiox5_usb_ui.c:844-860`), so new-rate PCM can again enter an old-rate WAV. The verifier's lexical order assertion does not exercise this STARTING race. Before release, start and rate transition need generation/expected-rate coordination so a stale queued start cannot enable capture, and a regression test/verifier assertion must cover that sequence.

- **Blocker (offline release process, low): v118 release records are incomplete.** The canonical chronology still ends at v117 (`x5-research/BUILD_STATUS.md:48-56,257-270`), while the repository states it must be updated whenever a candidate is built (`x5-research/BUILD_STATUS.md:5-8`). `X5_PROJECT.md:15-21` and `SUMAR.md:187-188` still identify v117 as the current offline candidate, and `artifacts/usb-mode-selector-v118/` does not exist. After the functional blocker is fixed and rebuilt, record final hashes/result/unlaunched status, update current-state docs, then package a new immutable v118 artifact and README.
- **Note (documentation, low):** `x5-research/X5_LINK.md` is mostly updated for v118/a4b1 (`:3,20-23`) but still says “future v117 launch” at `:130` and tells the v118 live test to enumerate stale PID `0525:a4b0` at `:189`. Correct these before packaging.
- **Residual risks:** 88.2/96 kHz enumeration/audio, Windows binding, fixed-gain behavior, recorder throughput, clean rate transitions, high-rate soak, and protected recovery remain hardware/native-Windows validation items. At 96 kHz the 1 MiB recorder ring still provides only about 2.73 seconds of blocked-I/O margin. No hardware was used in this review.
- **Note:** The requested child intercom/supervisor bridge was unavailable due tool configuration. This did not block the read-only review; no supervisor contact is claimed.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Severity-ranked findings cite usb_audio.c, fiiox5_usb_ui.c, verify-port.py, verify-port.log, X5_LINK.md, BUILD_STATUS.md, X5_PROJECT.md, and SUMAR.md; residual offline and hardware risks are explicit."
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
      "command": "python3 x5-research/test_x5_link.py && python3 x5-research/x5-link.py self-test && python3 -m py_compile ...",
      "result": "passed",
      "summary": "Six unit tests and nine-report self-test passed; Python files compiled."
    },
    {
      "command": "ELF readelf/nm plus ZIP image/hash/codec inspection",
      "result": "passed",
      "summary": "Entry 0x80004000, soft-float, no undefined/NAND mutation symbols, 39 codecs, exact embedded image."
    },
    {
      "command": "git diff --check -- <v118 scoped files>; git diff --cached --name-only",
      "result": "passed",
      "summary": "No scoped whitespace errors and no staged files."
    }
  ],
  "validationOutput": [
    "build/usb-mode-selector-v118/verify-port.log:121: PORT VERIFICATION PASSED",
    "Current v118 hashes: ELF 730801cc451f2cd2c83fa607a92ffe1960bb171a92fa6a828e3f9f4b7ca5235c; X5 26b1e578d4ab2dd57fe09fae20a284a43f371db00baad649681e0ac638209dc2; ZIP 6ad9a1189ac10f49f27cbb8870ab0bd0eeeff84fe93d15d68a81dea1ea13dc6b.",
    "Persisted verifier confirms four rates, 384-byte MPS, a4b1, recorder ordering, 212 entries, 39 codecs, and exact embedded image."
  ],
  "residualRisks": [
    "Queued USB_REC_START can re-enable capture after SET_CUR stopped it, allowing new-rate PCM into the stale old-rate WAV header.",
    "v118 is absent from the canonical ledger/current-state docs and has no immutable artifact/README yet.",
    "X5_LINK.md retains stale v117/a4b0 live-test references.",
    "88.2/96 kHz Windows/hardware audio, throughput, soak, transitions, and protected recovery remain unvalidated."
  ],
  "noStagedFiles": true,
  "diffSummary": "Current v118 adds 88.2/96 kHz and PID a4b1 over v117, hardens exact capability/MPS/rate-order verification, and adds a synchronous recorder stop before accepted rate changes; the STARTING-state race remains.",
  "reviewFindings": [
    "medium blocker: apps/fiiox5_usb_ui.c:259-295,352-365 and firmware/usbstack/usb_audio.c:1053-1056 - a queued old-rate recorder start can run after SET_CUR and re-enable capture with a stale WAV rate.",
    "low release blocker: x5-research/BUILD_STATUS.md:48-56 and X5_PROJECT.md:15-21 - v118 is not recorded as the built offline candidate and has no immutable artifact.",
    "low documentation issue: x5-research/X5_LINK.md:130,189 - stale v117/a4b0 live instructions remain.",
    "resolved: build/usb-mode-selector-v118/verify-port.log:1-121 now contains a complete passing final attestation."
  ],
  "manualNotes": "Review-only: no source/build/artifact was edited and no hardware was accessed. This report file is the only written output. Intercom was unavailable due child-tool configuration."
}
```
