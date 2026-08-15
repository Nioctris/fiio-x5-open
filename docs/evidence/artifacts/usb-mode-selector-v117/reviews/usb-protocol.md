## Review

- **Blocker — HID can transmit before its class configuration is active.** `usb_hid_init()` sets `active = true` even though USB core calls every class driver's `init()` regardless of whether that driver is enabled/configured (`firmware/usbstack/usb_hid.c:833-851`; core convention at `firmware/usbstack/usb_core.c:666-725`). The only queue gate is `active` (`firmware/usbstack/usb_hid.c:1109-1117`), and sending uses the mutable/stale `EP_IN` allocation directly (`firmware/usbstack/usb_hid.c:1087-1105`). This is reachable because the mode menu enters the DAC screen immediately after scheduling re-enumeration (`apps/menus/settings_menu.c:290-304`), while that screen accepts media actions immediately (`apps/fiiox5_usb_ui.c:696-737`); mode teardown/reconnect is deliberately delayed by 50 ms plus 750 ms (`firmware/usb.c:629-649`). After an earlier DAC session, the HID report table and endpoint allocation can remain populated while a subsequent non-DAC core initialization marks HID active again. A press in that interval can therefore submit on an endpoint owned by the old profile; if the allocation is zero, the JZ driver indexes EP0 (`firmware/target/mips/ingenic_jz47xx/usb-jz4760.c:1584-1595`). **Smallest safe fix:** initialize HID with `active = false`; set it true only in `usb_hid_init_connection()` after `SET_CONFIGURATION`, and keep disconnect false. Also reject sends when `EP_IN == 0`; add a mode-switch test that presses media keys before, during, and after configuration.

- **High — malformed UAC endpoint requests do not fail closed.** The sampling-frequency handler returns `true` without issuing ACK or STALL for every unsupported `bRequest` (`firmware/usbstack/usb_audio.c:1028-1061`). Under the class-driver convention, returning false is what makes the core STALL (`firmware/usbstack/usb_core.c:728-772`); returning true here leaves EP0 in its handling state until timeout/a later SETUP. The same handler does not validate request direction and accepts any three-byte `SET_CUR`, then rounds arbitrary/unadvertised rates to the nearest supported rate (`firmware/usbstack/usb_audio.c:1030-1042`, `firmware/usbstack/usb_audio.c:675-690`). For a malformed IN-direction `SET_CUR`, core dispatches without receiving an OUT data stage (`firmware/usbstack/usb_core.c:1234-1250`), so stale control-buffer bytes can change the stream rate. **Smallest safe fix:** require exact class/endpoint recipient and direction for `SET_CUR`/`GET_CUR`, require three actual bytes for SET, accept only an exactly advertised discrete rate, and return false (or explicitly STALL and return true) for every other request. Add malformed direction/opcode/rate cases.

- **Medium — an errored X5 Link transaction can still publish a partial snapshot.** A bad TEXT/STATE report returns an error without closing or poisoning the open transaction (`firmware/usbstack/usb_hid.c:237-299`); the caller only records that status (`firmware/usbstack/usb_hid.c:894-910`). A following valid COMMIT unconditionally publishes the staging object and resets status to OK (`firmware/usbstack/usb_hid.c:302-312`). Thus `RESET → valid title chunk → bad offset → COMMIT` publishes the partial title, contradicting the documented “no ... partial commit” guarantee (`x5-research/X5_LINK.md:98-101`). Current tests exercise host packet construction, not firmware error-state transitions (`x5-research/test_x5_link.py:21-72`). **Smallest safe fix:** latch a transaction-error/poisoned state on any semantic error and reject COMMIT until a new RESET; test each error followed by COMMIT and verify generation/published metadata remain unchanged.

- **Correct — fixed DAP volume is source-level enforced.** `FIIO_X5_USB_FIXED_DAP_VOLUME` is enabled (`firmware/export/config/fiiox5.h:94-97`); the Audio Output Terminal links directly to the Streaming Input Terminal and the Feature Unit is omitted from both descriptor lists (`firmware/usbstack/usb_audio.c:115-150`, `firmware/usbstack/usb_audio.c:287-328`). Stale AudioControl entity requests return false and are stalled by core (`firmware/usbstack/usb_audio.c:1339-1358`; `firmware/usbstack/usb_core.c:768-772`). The built `usb_audio.o` exposes no feature-unit volume/mute setter or `setvol`/`global_status` reference. HID advertises transport usages but no volume/mute usage (`firmware/usbstack/usb_hid.c:660-705`).

- **Correct — descriptor topology is internally coherent at source level.** DAC-only HID enablement is explicit (`firmware/usb.c:264-286`); adaptive AudioStreaming declares one endpoint and emits the standard isochronous OUT descriptor before its class-specific endpoint descriptor (`firmware/usbstack/usb_audio.c:173-182`, `firmware/usbstack/usb_audio.c:301-328`). The target caps it at 192 bytes/ms, sufficient for 48 kHz × stereo × 16-bit (`firmware/export/config/fiiox5.h:118-126`). HID is non-boot 0/0, has one interrupt-IN endpoint, a two-byte Consumer report (ID plus six-bit bitmap), and a 64-byte Feature report (ID plus 63 bytes) (`firmware/usbstack/usb_hid.c:101-142`, `firmware/usbstack/usb_hid.c:660-780`, `firmware/usbstack/usb_hid.c:796-815`). Press/release queue slots are reserved together (`firmware/usbstack/usb_hid.c:1109-1138`).

- **Note — residual interoperability evidence is offline only.** The project itself marks v117 hardware/Windows validation pending (`x5-research/X5_LINK.md:1-3`, `x5-research/X5_LINK.md:176-185`), and there is no immutable `artifacts/usb-mode-selector-v117/` package. The existing verifier log passes, the host packet tests pass, and the fresh PID `0525:a4b0` avoids the v116 descriptor cache (`firmware/export/config/fiiox5.h:127-132`), but none of those demonstrates Windows composite binding, real `HidD_SetFeature` framing, media-key behavior, or slider isolation. Resolve the blocker/high findings before the planned RAM-only Windows run.

**Verdict:** blockers are present; v117 should not be packaged or launched as the next hardware candidate until the HID lifecycle and UAC malformed-request paths are fixed.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Three concrete protocol findings are reported with severity, exact file:line evidence, impact, and smallest safe fixes; verified-correct UAC/HID descriptor properties and residual Windows risks are also identified."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "python3 x5-research/x5-link.py self-test",
      "result": "passed",
      "summary": "X5_LINK_SELF_TEST_OK; generated nine fixed 64-byte reports."
    },
    {
      "command": "python3 x5-research/test_x5_link.py",
      "result": "passed",
      "summary": "Four offline host packet/status tests passed."
    },
    {
      "command": "git diff --ignore-space-at-eol --check -- firmware/export/config/fiiox5.h firmware/usb.c firmware/usbstack/usb_audio.c firmware/usbstack/usb_audio.h firmware/usbstack/usb_hid.c firmware/usbstack/usb_hid.h firmware/usbstack/usb_core.c apps/fiiox5_usb_ui.c",
      "result": "passed",
      "summary": "No semantic whitespace errors in reviewed files."
    },
    {
      "command": "mipsel-elf-nm/readelf inspection of build/usb-mode-selector-v117",
      "result": "passed",
      "summary": "Entry is 0x80004000, ABI is MIPS soft-float, and usb_audio.o has no fixed-profile feature-unit volume/mute setter or DAP-volume mutation reference."
    }
  ],
  "validationOutput": [
    "build/usb-mode-selector-v117/verify-port.log ends with PORT VERIFICATION PASSED.",
    "Source-level UAC topology omits Feature Unit and HID topology uses non-boot Consumer plus vendor Feature reports.",
    "Adversarial lifecycle/control-flow inspection found a pre-configuration HID send path and a no-response UAC error path not covered by the verifier."
  ],
  "residualRisks": [
    "No v117 live Windows enumeration, HID feature-report, media-control, slider-isolation, stream-soak, or recovery evidence exists.",
    "No immutable v117 artifact/README exists; only build output is present.",
    "The requested repository-root plan.md and progress.md were absent, so review used current source, canonical project docs, v117 build logs, and X5_LINK.md."
  ],
  "noStagedFiles": true,
  "diffSummary": "Reviewed the semantic USB changes implementing DAC-only UAC1 adaptive audio, non-boot HID media controls, fixed local DAP volume, and 64-byte X5 Link Feature reports; no project/source file was modified.",
  "reviewFindings": [
    "blocker: firmware/usbstack/usb_hid.c:833-851 - HID is marked active before class configuration, permitting stale/zero endpoint sends during delayed mode re-enumeration.",
    "high: firmware/usbstack/usb_audio.c:1028-1061 - unsupported or malformed sampling-frequency controls can leave EP0 unanswered or consume stale data.",
    "medium: firmware/usbstack/usb_hid.c:237-312 - semantic report errors do not poison the transaction, so a later COMMIT can publish partial staging data."
  ],
  "manualNotes": "Child-tool configuration error: the requested intercom extension is unavailable, so no supervisor bridge could be used. Review remained read-only except for this required output artifact."
}
```
