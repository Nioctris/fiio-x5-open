## Review

- **Correct — descriptor/Windows contract:** The compiled UAC2 function remains a valid single adaptive stereo S24_LE stream: Type-I subslot/resolution is 3/24, the Audio function is 118 bytes, and the composite HID+Audio topology is 152 bytes (`x5-research/test_usb_audio_uac2_compiled.py:120-155,170-195`). Runtime descriptors select HS `wMaxPacketSize=150`, `bInterval=1` and FS/other-speed `wMaxPacketSize=294`, `bInterval=1` (`firmware/usbstack/usb_audio.c:1111-1203`; test fixtures at `x5-research/test_usb_audio_uac2_compiled.py:157-191`). Fresh PID `0525:a4b9` is consistently selected in target and Windows helper (`firmware/export/config/fiiox5.h:147-152`; `x5-research/check-windows-usb-audio.ps1:50-55`). This should force a fresh Windows `usbaudio2` binding rather than reuse v127's cached format, but actual Windows enumeration remains a live qualification item.

- **Correct — dynamic one-rate UAC2 policy:** Direct USB rate state is separate from `hw_freq_sampr[]`; local capabilities remain 44.1/48/88.2/96 with no `SAMPR_CAP_192` (`firmware/export/config/fiiox5.h:34-37`). Current speed chooses exactly HS 192 kHz or FS 48 kHz (`firmware/usbstack/usb_audio.c:641-656`), SET_CUR rejects any other rate and rejects changes while alt1 is active, and GET_CUR/RANGE return the speed-specific single rate (`firmware/usbstack/usb_audio.c:1450-1550`). Configuration initialization resets the logical direct rate for the newly negotiated speed (`firmware/usbstack/usb_audio.c:2000-2039`).

- **Correct — endpoint/FIFO/ring arithmetic:** HS nominal traffic is `192000 * 2 * 3 / 8000 = 144` bytes/microframe, with one stereo-frame tolerance to 150. Eight completions therefore use 1152 nominal / 1200 maximum bytes; expansion is 1536 / 1600 bytes, safely below each 4096-byte DSP slot. FS nominal traffic is 288 bytes/ms with MPS294. The endpoint allocator remains 294 and the physical FIFO is 512 bytes; speed-specific OUTMAXP is programmed by the JZ driver. The production path bounds every HS packet, poisons malformed groups, commits exactly eight ordered completions, and checks ring overwrite (`firmware/usbstack/usb_audio.c:708-713,2157-2303`; `firmware/target/mips/ingenic_jz47xx/usb-jz4760.c:1149-1155,1694-1705,1830-1858`). Updated executable state tests cover nominal 144-byte, maximum 150-byte, aligned variation, and overflow isolation (`x5-research/test_usb_audio_microframe_state.py:88-116`).

- **Correct — cadence/prebuffer/silence:** Each accepted HS group or FS packet remains one logical millisecond. The direct sink starts after 48 entries and DMA consumes one expanded ring entry per callback; depletion emits exactly 384 zero words at HS192 or 96 at FS48 (`firmware/usbstack/usb_audio.c:1237-1265,2083-2097,2157-2194,2324-2342`). The compiled `direct24_silence` symbol is 1536 bytes and `hs_group_buffer` is 1200 bytes, matching the source contract.

- **Correct — ownership, races, never-started teardown, and repeated alt:** Ordinary PCM frequency/start/stop mutations remain suppressed while direct ownership is held, lock accounting remains balanced, and the DMA IRQ dispatches active direct work before ordinary PCM (`firmware/target/mips/ingenic_jz47xx/pcm-jz4760.c:54-66,137-167,169-201,288-315`). Same-alt SET_INTERFACE is idempotent, alt1 stops ordinary PCM before claim/clock switch, and disconnect funnels through the same stop path (`firmware/usbstack/usb_audio.c:1268-1392,2042-2059`). A stream that never reaches 48-ms prebuffer still owns the sink; `fiiox5_pcm24_stop()` therefore restores OSS16/PACK16=0 and the disabled SWDH32/DWDH16/DS16BYTE command even when direct DMA never became active (`firmware/target/mips/ingenic_jz47xx/pcm-jz4760.c:231-267`). The focused lifecycle test asserts these paths (`x5-research/test_usb_audio_direct24_lifecycle.py:38-136`).

- **Correct — clock/register restoration:** Direct 192 uses PLL1 516 MHz, MCLK divider 21 and BCLK divider 2, yielding about 191,964.286 Hz (-186 ppm) with 64fs BCLK. Stop first masks/halts/drains/clears DMA and restores OSS16/PACK16=0/DWDH16/DS16BYTE under IRQ exclusion, then performs the 20-ms 48-kHz PLL/divider transition outside that IRQ-disabled section while ownership still excludes ordinary PCM (`firmware/target/mips/ingenic_jz47xx/fiio_x5/audiohw-fiio_x5.c:160-175,215-230`; `firmware/target/mips/ingenic_jz47xx/pcm-jz4760.c:231-267`; `firmware/usbstack/usb_audio.c:1324-1344`). This also covers disconnect and prebuffer-only alt1.

- **Correct — build/recovery/NAND safety:** The final ELF is current relative to reviewed sources, entry `0x80004000`, ELF32 little-endian MIPS soft-float, with zero undefined symbols. The stored verifier confirms no recovery overlap, no NAND write/erase entry point, the fresh PID, speed-specific endpoint contract, exact restoration, descriptor topology, and embedded-image identity (`build/usb-mode-selector-v128/verify-port.log:85-135`; final image SHA-256 `7a194e3ccd265652006f0d3b2607161d7b623f21b69e7fbad007d78a63db41c1`). The initial full build logged a now-fixed direct-code unused-variable warning (`build/usb-mode-selector-v128/build.log:131-133`); the final incremental rebuild recompiled `usb_audio.c`, relinked and regenerated the image without warnings (`build/usb-mode-selector-v128/rebuild.log:1-8`), and `make -q` reports current. Other warnings in the full log are inherited unrelated unused diagnostics.

- **Note — Medium, validation gap:** CUR/RANGE speed behavior and teardown are checked structurally/string-wise, not by an executable mocked control-request/lifecycle harness. Tests do not inject disconnect, bus reset, pending completion, repeated alt1/alt0, or never-started teardown while observing register state. The implementation order is coherent, but these remain the most valuable offline test additions before future reuse.

- **Note — Medium, live residual risk:** HS192, FS48 fallback, fresh Windows binding, silent-first output, DMA cadence under sustained 192-kHz traffic, repeated alt/disconnect, local-playback restoration, exact protected recovery, and low-eight-bit SDATA fidelity are not hardware-qualified by this offline review. The fixed clock is about -186 ppm while the endpoint is adaptive and has no feedback; the 48/128-ms ring can absorb short tests, but a long soak is required to determine drift/overflow behavior. Do not claim bit-perfect output from listening.

- **Note — Process:** v128 is not yet recorded in `x5-research/BUILD_STATUS.md`, `AGENTS.md`, or `SUMAR.md`, and no immutable `artifacts/usb-mode-selector-v128/` exists. Per repository policy, update the ledger/current-state docs and create the artifact README/hashes in the packaging turn before calling v128 current or packaged.

- **Note — Tool configuration:** The requested reviewer runtime advertised no usable `intercom`/supervisor extension because of the strict tool allowlist. No supervisor-dependent work is claimed.

- **Blocker:** No source, descriptor, arithmetic, lifecycle, register-restoration, recovery, or NAND-safety blocker found.

## Packaging verdict

**GO for offline packaging**, conditional on the mandatory v128 ledger/current-state/artifact documentation being completed in that same packaging turn. **No hardware launch is approved or claimed by this review**; any later launch must remain RAM-only and follow a silent-first, full-upload/readback, protected-recovery contract.

## Evidence summary

- **Changed implementation/host files reviewed against v127:** `firmware/export/config/fiiox5.h`, `firmware/target/mips/ingenic_jz47xx/fiio_x5/pcm-fiio-x5-direct.h`, `firmware/target/mips/ingenic_jz47xx/fiio_x5/audiohw-fiio_x5.c`, `firmware/target/mips/ingenic_jz47xx/pcm-jz4760.c`, `firmware/usbstack/usb_audio.c`, `x5-research/check-windows-usb-audio.ps1`, `x5-research/read-x5-msc-diag.py`, `x5-research/x5-link.py`, and `x5-research/verify-port.py`.
- **Tests updated:** `x5-research/test_usb_audio_direct24_lifecycle.py`, `x5-research/test_usb_audio_microframe_state.py`, and `x5-research/test_usb_audio_uac2_compiled.py`.
- **No staged files:** `git diff --cached --name-only` was empty.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete severity-tagged findings cite descriptor, transport, teardown, clock, test, build-log, verifier, recovery, and NAND-safety locations."
    }
  ],
  "changedFiles": [
    "firmware/export/config/fiiox5.h",
    "firmware/target/mips/ingenic_jz47xx/fiio_x5/pcm-fiio-x5-direct.h",
    "firmware/target/mips/ingenic_jz47xx/fiio_x5/audiohw-fiio-x5.c",
    "firmware/target/mips/ingenic_jz47xx/pcm-jz4760.c",
    "firmware/usbstack/usb_audio.c",
    "x5-research/check-windows-usb-audio.ps1",
    "x5-research/read-x5-msc-diag.py",
    "x5-research/x5-link.py",
    "x5-research/verify-port.py"
  ],
  "testsAddedOrUpdated": [
    "x5-research/test_usb_audio_direct24_lifecycle.py",
    "x5-research/test_usb_audio_microframe_state.py",
    "x5-research/test_usb_audio_uac2_compiled.py"
  ],
  "commandsRun": [
    {
      "command": "python3 x5-research/test_usb_audio_s24.py",
      "result": "passed",
      "summary": "Packed S24_LE vectors passed."
    },
    {
      "command": "python3 x5-research/test_usb_audio_microframe_state.py",
      "result": "passed",
      "summary": "HS192 nominal/max/variation/overflow grouping passed."
    },
    {
      "command": "python3 x5-research/test_usb_audio_direct24_lifecycle.py",
      "result": "passed",
      "summary": "Ownership, idempotence, speed gating, clock and restore structure passed."
    },
    {
      "command": "PATH=/opt/rockbox-toolchain/bin:$PATH python3 x5-research/test_usb_audio_uac2_compiled.py --build-dir build/usb-mode-selector-v128 --source .",
      "result": "passed",
      "summary": "Compiled UAC2/HID descriptors, HS150/FS294 fixtures and 1200-byte group passed."
    },
    {
      "command": "python3 x5-research/test_usb_audio_prebuffer_policy.py && python3 x5-research/test_x5_link.py",
      "result": "passed",
      "summary": "Prebuffer regression and eight X5 Link tests passed."
    },
    {
      "command": "git diff --check -- <reviewed v128 files>",
      "result": "passed",
      "summary": "No whitespace errors in reviewed tracked changes."
    },
    {
      "command": "PATH=/opt/rockbox-toolchain/bin:$PATH make -C build/usb-mode-selector-v128 -q",
      "result": "passed",
      "summary": "Final build is up to date."
    },
    {
      "command": "mipsel-elf-readelf/nm/sha256sum inspection of build/usb-mode-selector-v128/rockbox.elf/x5/zip",
      "result": "passed",
      "summary": "Entry 0x80004000, soft-float, zero undefined or NAND-mutation symbols; final X5 SHA-256 7a194e3c...41c1."
    },
    {
      "command": "read build/usb-mode-selector-v128/build.log rebuild.log verify-port.log",
      "result": "passed",
      "summary": "Final rebuild is clean and stored verifier ends PORT VERIFICATION PASSED."
    }
  ],
  "validationOutput": [
    "USB_AUDIO_S24_TESTS_OK",
    "USB_AUDIO_MICROFRAME_STATE_TESTS_OK",
    "USB_AUDIO_DIRECT24_LIFECYCLE_TESTS_OK",
    "UAC2_COMPILED_DESCRIPTOR_TESTS_OK",
    "USB_AUDIO_PREBUFFER_POLICY_TESTS_OK",
    "X5_LINK_UNIT_TESTS_OK",
    "PORT VERIFICATION PASSED"
  ],
  "residualRisks": [
    "HS192 and FS48 fallback are offline-only; Windows binding and hardware behavior remain unqualified.",
    "No executable mocked CUR/RANGE plus disconnect/repeated-alt/register-state stress test exists.",
    "Long-soak drift/overflow behavior of the fixed -186 ppm adaptive sink remains unqualified.",
    "Low eight bits require SDATA capture before any bit-perfect claim.",
    "Mandatory v128 ledger/current-state/artifact documentation is still pending before packaging is complete."
  ],
  "noStagedFiles": true,
  "diffSummary": "v128 extends v127 direct packed S24_LE to HS-only 192 kHz with FS 48-kHz fallback, fresh PID a4b9, MPS150/294, 1200-byte HS groups, speed-specific UAC2 rate controls, dedicated PLL516/div21/BCLKdiv2 clocking, and exact 48-kHz 16-bit DMA restoration.",
  "reviewFindings": [
    "no technical blockers",
    "medium: dynamic CUR/RANGE and lifecycle tests are structural rather than executable register/control simulations",
    "medium: HS192/FS48/Windows/soak/recovery/low-bit fidelity remain live qualification items",
    "process: update BUILD_STATUS.md, AGENTS.md, SUMAR.md and artifact README/hashes in the packaging turn"
  ],
  "manualNotes": "GO for offline packaging after mandatory documentation; no hardware launch performed or approved by this review. The intercom/supervisor extension was unavailable due runtime tool allowlist configuration."
}
```
