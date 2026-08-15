## Inherited decisions

- v121 remains RAM-only, UAC2-only, stereo 16-bit at exactly 44.1/48/88.2/96 kHz.
- Adaptive OUT, 1 ms, no feedback endpoint, 388-byte reservation, fixed gain/no Feature Unit, HID/X5 Link, PID `0525:a4b2`.
- No hardware, NAND, storage, LCD/fast-PIO, 24-bit, 192 kHz, or DSD changes.
- Packaging and launch require immutable versioned artifacts and ledger documentation.

## Diagnosis

The UAC2 implementation and rebuilt outputs are internally coherent:

- `firmware/usbstack/usb_audio.c`: exact 118-byte UAC2 audio function, Clock Source ID 4, no Feature Unit, adaptive OUT, strict CUR/RANGE handling, inactive-stream rate changes.
- `firmware/export/config/fiiox5.h`: 388-byte descriptor/allocation MPS and fresh PID `a4b2`.
- OTHER_SPEED interval now uses requested descriptor speed at `usb_audio_get_config_descriptor()`.
- `x5-research/test_usb_audio_uac2_compiled.py` validates compiled descriptor bytes, order and totals.
- Current objects and ELF postdate reviewed sources; `make -q` passes.
- Verifier, compiled test, ZIP embedding, entry `0x80004000`, soft-float ABI and undefined-symbol checks pass.

### Concrete remaining blocker — high

The dynamic identity is **still applied after the JZ4760 physically reconnects**:

1. `firmware/usb.c:558-570` calls `usb_stack_enable(true)` first.
2. This enters `usb_core_init()` through `firmware/target/mips/ingenic_jz47xx/usb-jz4760.c:1417-1422`.
3. `usb_core_init()` calls `usb_drv_init()` before resetting driver state (`firmware/usbstack/usb_core.c:458-475`).
4. `usb_drv_init()` sets `USB_POWER_SOFTCONN` at `usb-jz4760.c:1459-1464`, physically attaching the old identity.
5. Only afterward does `usb_configure_drivers()` apply PID/class at `firmware/usb.c:283-294`; its later `usb_attach()` is effectively a no-op because the core is already initialized.

EP0 setup is handled directly by `usb_core_setup_received()` (`usb_core.c:1388-1402`), so the old PID/class/driver topology can be observed before the live descriptor objects are mutated. This can defeat the fresh-PID cache boundary and expose Dev identity before UAC2 `EF/02/01`.

The verifier misses this because `x5-research/verify-port.py:1150-1163` checks only that identity precedes the textual `usb_attach()` call, not where this target actually asserts `SOFTCONN`.

## Drift / contradiction check

The assertion that identity is now applied “after detach and before attach” quietly assumes `usb_attach()` performs the physical attach. That assumption is false for JZ4760: physical attach occurs earlier inside `usb_drv_init()`.

Also, v121 is absent from `x5-research/BUILD_STATUS.md`, and no `artifacts/usb-mode-selector-v121/` exists. Those are launch prerequisites, although normally created during packaging.

## Recommendation

- **Package-offline verdict: BLOCK.** Do not freeze/package the current v121 image as ship-ready until physical attach is delayed until after DAC drivers and PID/class are committed, and the verifier tests the real JZ call order.
- **Launch verdict: BLOCK.** The current mutable build directory must not be launched.
- Record v121 as offline-blocked, use a new versioned v122 build/artifact, and preserve all frozen UAC2 behavior.
- After the sequencing fix, rebuild cleanly and rerun the compiled descriptor test and full verifier before packaging.

## Risks

Live-only qualifications after the offline blocker is fixed:

- Windows `usbaudio2` binding and exact composite children;
- real current/OTHER_SPEED descriptor capture;
- Clock CUR/RANGE and malformed-request STALL behavior;
- shared/exclusive playback at all four rates;
- adaptive drift, packet sizes, drops/underflows and soak;
- HID/X5 Link coexistence, reset/reconnect and protected recovery.

## Need from main agent

Approve a new v122 candidate that changes only JZ4760 attach sequencing plus corresponding verifier coverage. The unavailable `intercom` configuration prevented immediate supervisor coordination.

## Suggested execution prompt

> Record v121 as offline-blocked in BUILD_STATUS. Create v122 in new versioned build/artifact paths. On FiiO X5 only, keep JZ4760 physically disconnected through core initialization and mode identity/driver selection, then assert SOFTCONN exactly once afterward. Do not alter UAC2 descriptors, rates, 388-byte MPS, HID/X5 Link, gain, LCD, storage, or recovery behavior. Strengthen verify-port to follow the actual `usb_stack_enable -> usb_core_init -> usb_drv_init -> SOFTCONN` order. Clean-build and rerun compiled descriptor, X5 Link, ABI/symbol/ZIP and full verifier checks. No hardware.