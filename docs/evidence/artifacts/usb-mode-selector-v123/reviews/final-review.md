## Review

- **Correct:** Both prior blockers are fixed:
  - `pcm-internal.h` is conditionally included with the target policy at `firmware/usbstack/usb_audio.c:39-42`.
  - The clean build has no implicit declaration; only the same unrelated unused-function warnings as v122 (`build/usb-mode-selector-v123/build.log:142-164`).
  - The production test models mixer multipliers `{1,1,2,2}` at `x5-research/test_usb_audio_prebuffer_policy.py:35-56`.

- **Correct:** Thresholds are safe:
  - One-frame demand is `{47,43,47,43}` groups for 44.1/48/88.2/96 kHz.
  - Stopped startup demand is `{94,86,94,86}` groups.
  - Thresholds 48/96 leave 1/2 groups worst-case margin and remain below the 127-entry usable ring (`firmware/usbstack/usb_audio_prebuffer.h:18-34`).

- **Correct:** Race handling is coherent. `pcm_is_playing()` and channel restart execute inside the IRQ-disabled region at `firmware/usbstack/usb_audio.c:2034-2053`, while the mixer’s stopped path synchronously prepares exactly two frames (`firmware/pcm_mixer.c:265-285`).

- **Correct:** Generic behavior remains gated. Only FiiO X5 defines the policy (`firmware/export/config/fiiox5.h:95-103`); other targets retain the old 16-buffer branch at `firmware/usbstack/usb_audio.c:1944-1952`.

- **Correct:** The v122 delta is limited to six modified files plus the policy header and production test. Microframe transport, JZ4760 USB driver, and debug telemetry are byte-identical to v122. Image growth is minimal: text +44 bytes, BSS unchanged, entry `0x80004000`, soft-float ABI, no undefined or NAND mutation symbols, and no recovery overlap.

- **Note:** `x5-research/BUILD_STATUS.md` still describes v123 only as future work. Packaging must create the immutable artifact README/hashes/delta and update the mandatory ledger/current-state documentation before launch.

- **Blocker:** None in current source or image.

## Verdict

**Approved for packaging.**  
**Approved for one first RAM-only launch only after** creating the immutable `artifacts/usb-mode-selector-v123/` package and required documentation. Launch must use full upload/readback, fresh PID `0525:a4b4`, zero-error telemetry, and exact protected recovery comparison.

Live-only risks remain: actual zero-depletion behavior is unproven, lifecycle versus steady-state events still require measurement, 44.1/88.2/96 kHz remain unqualified, and the increased prebuffer adds approximately 48/96 ms restart latency. Never issue `fast-on`.

Supervisor coordination was unavailable because the configured `intercom` tool is not installed; this did not affect the local review.