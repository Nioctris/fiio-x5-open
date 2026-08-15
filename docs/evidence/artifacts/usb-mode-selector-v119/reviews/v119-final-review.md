## Review

- **Correct:** No remaining functional/offline blocker found in the final v119 instrumentation scope.
- **Correct:** The statusbar presentation-rate overlay is gone. The X5-specific statusbar path now samples and renders only CPU/RAM meters (`apps/gui/statusbar.c:261-273,357-393`), leaving the RTC area untouched.
- **Correct:** The DAC dashboard explicitly labels the metric `PRES/s`, not FPS, and updates only its bounded rectangle once per slow-status interval (`apps/fiiox5_usb_ui.c:517-529,847-857`).
- **Correct:** The Dev reply buffer is 448 bytes (`firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.c:98-100`). An over-conservative maximum expansion of every numeric field is 405 bytes including CRLF, leaving 42 payload bytes before the terminating NUL; the actual byte-sized SLCD fields make the real maximum smaller. The `lcd` reply remains newline-terminated (`debug-fiio_x5.c:940-964`).
- **Correct:** Request accounting remains mutex-consistent and semantically separated: unchanged requests are counted without presentation, single-flush success/failure is distinguished, and a multi-run request is presented only after every run succeeds (`firmware/target/mips/ingenic_jz47xx/fiio_x5/lcd-fiio-x5.c:553-594,1052-1140`).
- **Correct:** The strengthened verifier requires 64-bit counters, mutex sampling, request/presentation/pixel deltas, the 448-byte buffer, `PRES/s`, absence of the old DAC `FPS` label, and complete-request accounting tokens (`x5-research/verify-port.py:697-714`). A fresh full run passed.
- **Note:** The verifier's reply-capacity check is still lexical—it pins `448` but does not itself calculate the maximum formatted length. This is not a current blocker because the present 405-byte conservative bound was independently exercised, but future additions to the reply format could evade that assertion.
- **Note:** Residual qualification risks are unchanged: v119 has no hardware/visual/recovery run; inherited v118 88.2/96-kHz behavior remains offline-only; `PRES/s` measures completed update requests rather than VSYNC-coherent frames, and the DAC overlay can contribute to the following interval's count.
- **Note:** The configured intercom/supervisor extension was unavailable in this runner, so no tool-dependent supervisor coordination is claimed.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete path/line findings verify removal of the statusbar overlay, DAC PRES/s labeling, 448-byte bounded reply, complete-request counter semantics, and strengthened verifier checks; residual risks are explicit."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "PATH=/opt/rockbox-toolchain/bin:$PATH make -C build/usb-mode-selector-v119 -q",
      "result": "passed",
      "summary": "v119 build products are current relative to source."
    },
    {
      "command": "PATH=/opt/rockbox-toolchain/bin:$PATH python3 x5-research/verify-port.py --source . --app-build build/usb-mode-selector-v119 --selector-build build/usb-mode-selector-v119 --boot-build build/boot-v60",
      "result": "passed",
      "summary": "Full static validation ended PORT VERIFICATION PASSED."
    },
    {
      "command": "mipsel-elf readelf/nm inspection of build/usb-mode-selector-v119/rockbox.elf",
      "result": "passed",
      "summary": "ELF32 little-endian MIPS, entry 0x80004000, soft-float, zero undefined symbols, and no matched NAND mutation symbols."
    },
    {
      "command": "Python worst-case expansion of the Dev LCD reply format",
      "result": "passed",
      "summary": "Over-conservative result is 405 bytes including CRLF versus 447-byte payload capacity; 42-byte margin remains."
    },
    {
      "command": "python3 artifacts/usb-mode-selector-v118/test_x5_link.py",
      "result": "passed",
      "summary": "All six inherited X5 Link unit tests passed."
    },
    {
      "command": "git diff --check on scoped v119 files and git diff --cached --quiet",
      "result": "passed",
      "summary": "No scoped whitespace errors and no staged files."
    }
  ],
  "validationOutput": [
    "PORT VERIFICATION PASSED",
    "make_q_rc=0",
    "v119 rockbox.x5 SHA-256 69d173c81ac49d2946999ad3d73718b83f5e24c902f6bfad877f27fbbb601703",
    "Worst-case Dev LCD response: 405 bytes including CRLF; buffer payload capacity: 447 bytes.",
    "ELF entry 0x80004000; Tag_GNU_MIPS_ABI_FP: Soft float; undefined symbol count 0."
  ],
  "residualRisks": [
    "No v119 hardware, visual-layout, USB-audio contention, thermal, or protected-recovery validation was performed.",
    "Inherited v118 88.2/96-kHz support remains offline-only.",
    "PRES/s is a completed request rate, not coherent panel FPS, and the DAC overlay has a small observer effect.",
    "The verifier pins the current reply buffer size but does not dynamically recompute formatted reply length."
  ],
  "noStagedFiles": true,
  "diffSummary": "Final read-only review only; no product source edits. The scoped fixes remove statusbar presentation telemetry, rename the DAC metric to PRES/s, expand the Dev reply to 448 bytes, and strengthen static instrumentation assertions.",
  "reviewFindings": [
    "no blockers: apps/gui/statusbar.c:261-273,357-393 - no presentation-rate statusbar overlay remains.",
    "correct: apps/fiiox5_usb_ui.c:517-529 - DAC metric is explicitly labeled PRES/s.",
    "correct: firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.c:98-100,940-964 - 448-byte reply safely contains the bounded newline-terminated LCD response.",
    "correct: firmware/target/mips/ingenic_jz47xx/fiio_x5/lcd-fiio-x5.c:1052-1140 - complete and failed presentation requests are accounted correctly.",
    "note: x5-research/verify-port.py:697-714 - current assertions pass and cover intended tokens, but reply-length safety is not dynamically calculated."
  ],
  "manualNotes": "No product edits or hardware operations. Intercom/supervisor tooling was unavailable due runner configuration."
}
```
