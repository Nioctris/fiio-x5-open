## Review

- **Correct:** The v123-v122 delta is narrowly scoped to eight files: prebuffer policy/integration, PID `0525:a4b4`, host helpers, verifier, and one test. `usb_audio_microframe.h`, JZ4760 USB transport, descriptors, ring implementation, and debug transport remain byte-identical to v122.
- **Correct:** Thresholds are numerically safe:
  - 44.1/88.2 kHz: 47 groups per mixer frame, 94 for synchronous startup.
  - 48/96 kHz: 43 groups per frame, 86 for startup.
  - Running/stopped thresholds of 48/96 leave respective worst-case margins of 1/2 groups and remain below the 127-entry usable ring (`firmware/usbstack/usb_audio_prebuffer.h:18-34`).
- **Correct:** `pcm_is_playing()` has appropriate state semantics. It reports the PCM engine state (`firmware/pcm.c:236-239`), distinguishing the mixer’s one-frame running path from its two synchronous stopped-start frames (`firmware/pcm_mixer.c:265-285`). The decision and channel start occur under the IRQ-disabled section at `firmware/usbstack/usb_audio.c:2033-2052`, preventing a PCM-completion race between the check and start.
- **Correct:** Target gating is preserved through `FIIO_X5_USB_AUDIO_PREBUFFER_POLICY`; generic targets retain `MINIMUM_BUFFERS_QUEUED` (`firmware/usbstack/usb_audio.c:1939-1951`).
- **Correct:** PID updates are coherent in `fiiox5.h`, Windows checker, MSC diagnostics, X5 Link, and verifier. Legacy a4b3 recognition remains where appropriate.
- **Correct:** Memory/recovery layout is effectively unchanged: BSS remains 2,323,000 bytes; text increases by only 44 bytes. ELF entry is `0x80004000`, ABI is MIPS O32 soft-float, no undefined symbols or recovery overlap were found.

- **Blocker:** The new `pcm_is_playing()` call lacks its declaration.
  - `build/usb-mode-selector-v123/build.log:131-134` reports `implicit declaration of function 'pcm_is_playing'`.
  - Its declaration is in `firmware/export/pcm-internal.h:80`, but `usb_audio.c` does not include that header.
  - Therefore the stated “clean build” is false. Add the appropriate declaration/header and rebuild before packaging.

- **Blocker:** The host test does not accurately model double-rate mixer demand.
  - `x5-research/test_usb_audio_prebuffer_policy.py:48-51` always uses 2,048 samples per frame.
  - At 88.2/96 kHz, the production mixer doubles `mix_frame_size` (`firmware/pcm_mixer.c:327-335`), so the real demands are 4,096 and 8,192 samples for one/two frames.
  - Current thresholds remain safe because 44.1 kHz exercises the same worst-case group counts, but the test’s claimed four-rate coverage is not valid. Correct the model before package acceptance.

- **Note:** The full verifier passes despite the compiler warning because it checks source patterns and test output, not build-log cleanliness.
- **Note:** No files were edited or staged. No hardware operation occurred.
- **Note:** Supervisor coordination was unavailable because the configured `intercom` extension/tool is not installed.

## Verdict

**Do not package or launch v123 yet.** Runtime policy calculations appear sound, but the missing prototype and invalid high-rate test model must be corrected, followed by a clean rebuild and complete revalidation.