## Inherited decisions

- Audit is read-only: no edits and no hardware.
- v121 is RAM-only and must preserve protected recovery and NAND safety.
- Prior blocker: JZ4760 asserted `SOFTCONN` before mode identity and class drivers were committed.
- v120 is rejected; `fast-on` must not be issued.
- v119 remains the live-validated baseline; v121 is offline-only until tested.

## Diagnosis

No remaining source or compiled-image blocker was found in the reviewed delta.

- **Attach sequencing fixed:**  
  `firmware/target/mips/ingenic_jz47xx/usb-jz4760.c:1468-1475` keeps selector builds disconnected during `usb_drv_init()`.  
  `firmware/target/mips/ingenic_jz47xx/usb-jz4760.c:1425-1435` asserts `SOFTCONN` only from `usb_attach()` after core initialization.
- **Correct commit order:**  
  `firmware/usb.c:283-294` enables all mode-specific drivers, applies PID/device class, then calls `usb_attach()`. Compiled `firmware/usb.o` disassembly confirms the same order.
- **Composite identity coherent:**  
  `firmware/usbstack/usb_core.c:115-155` updates both device and qualifier descriptors. DAC receives PID `0525:a4b2` and class `EF/02/01`; other modes revert to per-interface class.
- **UAC2 topology and controls coherent:**  
  `firmware/usbstack/usb_audio.c:67-255` contains the target-gated 118-byte Audio function; `:1257-1360` bounds CUR/RANGE handling to the clock entity and advertised rates.
- **Verifier coverage:**  
  `x5-research/verify-port.py:1150-1190` checks attach ordering, identity, compiled symbols and focused descriptor validation.
- **Focused compiled validation:**  
  `x5-research/test_usb_audio_uac2_compiled.py:68-171` checks source/build freshness, exact descriptor bytes/order, 118-byte Audio function, and 152-byte HID+UAC2 configuration.
- Fresh build outputs postdate all reviewed sources. Full verifier rerun produced 128 lines identical to `build/usb-mode-selector-v121/verify-port.log`.
- ELF is MIPS32 LE, soft-float, entry `0x80004000`, with no undefined or NAND write/erase symbols. ZIP embeds the exact standalone image hash:
  `1141dd5ba1e67ce2f929ba34d5f8f8a8ea357113a25e74d42fb041ac4cb34b83`.

Build warnings are limited to existing unused PLL/LCD diagnostic functions and are not v121 blockers.

## Drift / contradiction check

One **release-process blocker** remains:

- **Blocker:** `artifacts/usb-mode-selector-v121/` does not exist, and v121 is absent from `x5-research/BUILD_STATUS.md`. There is consequently no immutable artifact README, recorded hashes, or launch contract. This conflicts with the mandatory pre-launch packaging and ledger policy.

No sequencing or UAC2 implementation drift was found.

## Recommendation

- **Package-offline readiness:** **GO.** The exact rebuilt output is technically ready to freeze and package; no source fix or rebuild is indicated.
- **Current launch verdict:** **HOLD / NO-GO until packaging and ledger completion.**
- After the exact image is packaged immutably and documented, the offline launch gate is **GO for one RAM-only first launch**, with protected recovery parked and full upload/readback verification.
- The launch contract must explicitly prohibit `fast-on`.

## Risks

Live-only qualifications—not offline blockers:

- Enumeration as `0525:a4b2`, Windows `usbaudio2`, HID and composite-parent binding.
- UAC2 CUR/RANGE host behavior and all four sample rates.
- Adaptive streaming, audio quality, underrun/overflow behavior and rate transitions.
- HID/X5 Link operation, mode re-enumeration and protected recovery on v121.
- v120’s dormant fast-PIO path remains unsafe if explicitly invoked.

## Need from main agent

No technical decision required. Complete immutable packaging and documentation before authorizing hardware.

## Suggested execution prompt

> Package the exact existing `build/usb-mode-selector-v121/` outputs into a new immutable `artifacts/usb-mode-selector-v121/` without rebuilding. Include hashes, semantic diff, verifier/test logs, ELF/ABI/NAND-safety evidence, and a RAM-only launch contract explicitly forbidding `fast-on`. Record v121 as offline-only in `x5-research/BUILD_STATUS.md` while retaining v119 as the latest live baseline. Do not launch hardware.

The configured oracle intercom bridge was unavailable due to the strict tool allowlist; the audit was completed using local read-only tools.