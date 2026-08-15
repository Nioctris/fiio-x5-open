## Review

**Verdict: blockers remain. v117 is not ready for packaging or a hardware launch.**

- **Blocker (critical) — the EP0 short-OUT fix stalls every data-bearing control-IN request.** `process_setup_request()` represents an IN SETUP request by queueing a synthetic completion with `length == 0` (`firmware/usbstack/usb_core.c:1241-1246`). The updated handler derives `dir` but does not use it, and rejects every control event whose length differs from `wLength` (`firmware/usbstack/usb_core.c:501-516`). Therefore normal requests such as `GET_DESCRIPTOR` and HID `GET_REPORT`, whose `wLength` is nonzero, are stalled before dispatch. It also passes zero rather than the control-buffer capacity to any surviving IN handler. The actual status/length equality check must apply only to a completed OUT data stage; setup-dispatched IN requests still need `sizeof(usb_control_data)` as response capacity (or a separately represented capacity). This prevents USB enumeration and subsumes all v117 live functionality.

- **Blocker (high) — the paused/stopped reconnect heartbeat still misses a valid-handle bus reset or reconfiguration.** Firmware clearing intentionally preserves global `x5_link_generation`: `x5_link_clear_locked()` clears staging/published state but not that counter (`firmware/usbstack/usb_hid.c:198-207`), and `GET_REPORT` returns the preserved global counter (`firmware/usbstack/usb_hid.c:1049-1066`). The watcher only forces an unchanged paused/stopped resend when `status.generation == 0` (`x5-research/x5-link.py:463-479`). A bus reset or repeated configuration can clear published metadata while the Windows HID handle remains usable and reports a nonzero old generation; the watcher then leaves the screen empty indefinitely. Physical detach is handled by the exception/reopen path, and Playing is periodically resent, but this reset path is not. Expose published validity/session state or compare a reliable published sequence/state token and force a complete resend.

- **Blocker (high) — HID send/deconfigure state is still racy after the lifecycle fix.** Setting `active = false` in `usb_hid_init()` and checking it while queue slots are reserved fixes the original preconfiguration path (`firmware/usbstack/usb_hid.c:907-925,1188-1222`). However, `usb_hid_try_send_drv()` checks `active`, `EP_IN`, and `currently_sending`, then mutates/submits without the IRQ critical section used by disconnect (`firmware/usbstack/usb_hid.c:928-945,1166-1185`). It is called from both USB completion handling and the UI producer (`firmware/usbstack/usb_hid.c:949-964,1268`). A thread switch after the checks can let disconnect deinitialize the endpoint, after which the resumed sender sets `currently_sending` and submits on stale allocation state; two callers can also both pass the busy check. The send reservation and lifecycle check need one shared critical section/lock.

- **Blocker (validation, high) — the verifier is green while missing the critical EP0 regression and reconnect/lifecycle behavior.** The verifier checks source fragments for HID bounds/poisoning and runs the host suite (`x5-research/verify-port.py:1064-1123`), but contains no assertion over `usb_core_handle_transfer_completion()`, `event->ep`, or IN-versus-OUT length propagation. The five tests cover packet generation, normalization, and status parsing only (`x5-research/test_x5_link.py:21-100`); none mocks `X5LinkDevice`, `watch_windows()`, handle loss, preserved-generation reset, short writes, or HID lifecycle. `build/usb-mode-selector-v117/verify-port-review-fixes.log` nevertheless ends `PORT VERIFICATION PASSED`. Add executable/static EP0 direction cases and mocked reconnect tests before treating the verifier as a release gate.

- **Note (medium) — autonomous text normalization still does not match firmware's accepted Unicode subset.** Firmware rejects Unicode noncharacters at COMMIT (`firmware/usbstack/usb_hid.c:238-293,365-389`), while `_clean_text()` only replaces C0 controls (`x5-research/x5-link.py:113-125`). A local probe showed `U+FDD0` survives normalization and packet construction, so firmware will reject it and the watcher will retry; an unpaired surrogate raises `UnicodeEncodeError` before normalization completes. Replace/reject the same scalar set on the host to avoid persistent retry loops. This does not reintroduce partial publication because the poison latch is correct.

- **Correct — transaction poison and firmware UTF-8 validation are now coherent.** Any semantic error while a transaction is open latches `x5_link_transaction_poisoned`; subsequent reports, including COMMIT, return `BAD_SEQUENCE` until RESET (`firmware/usbstack/usb_hid.c:310-389`). COMMIT validates complete fields, so multibyte code points may safely span TEXT chunks, and publication occurs only afterward (`firmware/usbstack/usb_hid.c:238-294,365-377`).

- **Correct — UAC malformed direction/rate handling is fixed at source level.** `SET_CUR` now requires OUT direction, exactly three received bytes, and an exact member of the advertised `hw_freq_sampr[0..HW_FREQ_44]` list; `GET_CUR` requires IN direction and length three; unsupported opcodes return false and are stalled by core (`firmware/usbstack/usb_audio.c:1017-1085`). On X5, `HW_SAMPR_CAPS` is only 44.1/48 kHz (`firmware/export/config/fiiox5.h:35`), and the adaptive endpoint is OUT with a 192-byte maximum (`firmware/usbstack/usb_audio.c:199-230,337-349`; `firmware/export/config/fiiox5.h:123-126`). These paths cannot function until the EP0 blocker is fixed.

- **Correct — host bounding and the basic test gate improved.** `normalize_metadata()` truncates each autonomous field by UTF-8 bytes without splitting a code point (`x5-research/x5-link.py:120-136`), state is restricted to exactly one legal value (`x5-research/x5-link.py:164-167`), and `verify-port.py` now executes `test_x5_link.py` (`x5-research/verify-port.py:1113-1123`). The current five tests and self-test pass.

- **Note — runtime configuration:** the requested `intercom` child tool was not allowlisted. No supervisor/tool-dependent coordination success is claimed.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Four concrete blockers and one medium residual risk are reported with current file:line evidence; corrected poison/UTF-8, UAC direction/rates, normalization, and verifier-suite execution are separately attested."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "python3 x5-research/test_x5_link.py && python3 x5-research/x5-link.py self-test && python3 -m py_compile x5-research/x5-link.py x5-research/test_x5_link.py x5-research/verify-port.py",
      "result": "passed",
      "summary": "Five unit tests passed, self-test reported nine 64-byte reports, and all reviewed Python files compiled."
    },
    {
      "command": "git diff --ignore-space-at-eol --check -- firmware/usbstack/usb_core.c firmware/usbstack/usb_hid.c firmware/usbstack/usb_audio.c x5-research/x5-link.py x5-research/test_x5_link.py x5-research/verify-port.py",
      "result": "passed",
      "summary": "No whitespace errors in the scoped changes."
    },
    {
      "command": "make -C build/usb-mode-selector-v117 -q",
      "result": "passed",
      "summary": "Existing v117 build outputs are current; this does not validate the EP0 control flow."
    },
    {
      "command": "UTF-8 normalization probe with U+FDD0 and an unpaired surrogate",
      "result": "passed",
      "summary": "Demonstrated that U+FDD0 is packetized while an unpaired surrogate raises UnicodeEncodeError."
    },
    {
      "command": "native Windows USB/HID and RAM-only hardware validation",
      "result": "not-run",
      "summary": "Read-only offline re-review only; no hardware run was requested or safe before blocker resolution."
    }
  ],
  "validationOutput": [
    "Ran 5 tests: OK; X5_LINK_UNIT_TESTS_OK; X5_LINK_SELF_TEST_OK reports=9 report_size=64.",
    "make -q returned 0 and existing verify-port-review-fixes.log ends PORT VERIFICATION PASSED.",
    "Static control-flow proof: control-IN is queued with length 0 at usb_core.c:1245, then rejected against nonzero wLength at usb_core.c:510.",
    "No source files were edited by this review."
  ],
  "residualRisks": [
    "No native Windows collection, reconnect, 63/64-byte backend, or GSMTC projection test exists.",
    "No target-side malformed EP0, bus-reset, media-key race, UAC 44.1/48 kHz, or recovery run exists for the fixed source.",
    "Host Unicode normalization does not yet match firmware noncharacter/surrogate policy.",
    "The intercom extension was unavailable due to runtime allowlist configuration."
  ],
  "noStagedFiles": true,
  "diffSummary": "Read-only re-review of the six requested v117 blocker-fix files. Poisoning, firmware UTF-8 validation, UAC filtering, text byte bounding, and execution of the host unit suite improved, but EP0 IN handling, reset resend detection, HID send lifecycle synchronization, and verifier coverage remain blocking.",
  "reviewFindings": [
    "blocker critical: firmware/usbstack/usb_core.c:501-516,1241-1246 - every data-bearing control-IN request is rejected because its synthetic event length is zero but wLength is nonzero",
    "blocker high: firmware/usbstack/usb_hid.c:198-207,1049-1066 and x5-research/x5-link.py:463-479 - preserved generation makes paused/stopped heartbeat miss metadata clearing across a valid-handle reset/reconfiguration",
    "blocker high: firmware/usbstack/usb_hid.c:928-964,1166-1185 - send reservation is not synchronized with disconnect or competing try-send callers",
    "blocker validation high: x5-research/verify-port.py:1064-1123 and x5-research/test_x5_link.py:21-100 - green verifier has no EP0 direction or mocked reconnect/lifecycle tests",
    "medium: firmware/usbstack/usb_hid.c:238-293 and x5-research/x5-link.py:113-136 - host accepts noncharacters firmware rejects and cannot normalize unpaired surrogates"
  ],
  "manualNotes": "Do not launch/package v117 from this state; the EP0 regression prevents enumeration."
}
```
