## Review

- **Blocker: none.** The prior v117 blockers are resolved in the current source:
  - EP0 dispatch now distinguishes actual OUT-data completion from synthetic IN setup dispatch, rejects short/error OUT stages, and supplies full response capacity for IN (`firmware/usbstack/usb_core.c:501-524,1248-1263,1322-1325`).
  - Reconnect validity no longer depends on the preserved generation alone; cleared publication is detected from sequence/state (`x5-research/x5-link.py:360-364,489-495`), including the preserved-generation regression case (`x5-research/test_x5_link.py:93-113`).
  - HID lifecycle checks, busy reservation, and endpoint submission are serialized with disconnect and competing callers (`firmware/usbstack/usb_hid.c:928-945,1166-1196,1208-1232`).
  - Host normalization now replaces surrogates and the same Unicode noncharacters rejected by firmware (`x5-research/x5-link.py:113-134`; `firmware/usbstack/usb_hid.c:238-284`), covered by `x5-research/test_x5_link.py:69-91`.
  - The verifier now checks EP0 direction/length handling and executes the six-test host suite (`x5-research/verify-port.py:991-998,1121-1131`). A fresh verifier run ended `PORT VERIFICATION PASSED`; the final v117 image/ZIP are current according to `make -q` and the final build logs.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "No remaining release blockers found; each prior blocker was rechecked with current file:line evidence, current build outputs, unit tests, and a fresh full verifier run."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "python3 x5-research/test_x5_link.py; python3 x5-research/x5-link.py self-test; python3 -m py_compile x5-research/x5-link.py x5-research/test_x5_link.py x5-research/verify-port.py; make -C build/usb-mode-selector-v117 -q",
      "result": "passed",
      "summary": "Six unit tests passed, self-test produced nine fixed-size reports, Python compilation passed, and v117 build outputs are current."
    },
    {
      "command": "PATH=/opt/rockbox-toolchain/bin:$PATH python3 x5-research/verify-port.py --source . --app-build build/usb-mode-selector-v117 --selector-build build/usb-mode-selector-v117 --boot-build build/boot-v60",
      "result": "passed",
      "summary": "Fresh complete static/artifact verification ended PORT VERIFICATION PASSED, including EP0 direction handling and execution of the host unit suite."
    },
    {
      "command": "git diff --ignore-space-at-eol --check -- firmware/usbstack/usb_core.c firmware/usbstack/usb_hid.c x5-research/x5-link.py x5-research/test_x5_link.py x5-research/verify-port.py",
      "result": "passed",
      "summary": "No scoped whitespace errors."
    },
    {
      "command": "native Windows HID/GSMTC and RAM-only target validation",
      "result": "not-run",
      "summary": "This was the requested read-only source/build blocker review."
    }
  ],
  "validationOutput": [
    "Ran 6 tests: OK; X5_LINK_UNIT_TESTS_OK.",
    "X5_LINK_SELF_TEST_OK reports=9 report_size=64.",
    "PORT VERIFICATION PASSED.",
    "Current image SHA-256: 9386f3a6f1f5f34817cf8f73e3660e708e51be207d360d03914c7aa5a9bd1efa."
  ],
  "residualRisks": [
    "Native Windows HID collection/GSMTC interoperability and target-side USB reset/media-key stress remain live-validation work; offline review cannot attest hardware behavior."
  ],
  "noStagedFiles": true,
  "diffSummary": "Read-only final re-review of the current v117 EP0 dispatch, reconnect detection, HID synchronization, Unicode policy, verifier coverage, and final build outputs; no project source was edited.",
  "reviewFindings": [
    "no blockers"
  ],
  "manualNotes": "The requested intercom extension was not allowlisted, so no tool-dependent supervisor coordination is claimed."
}
```
