# Code Context

## Files Retrieved
1. `firmware/export/config/fiiox5.h` (lines 121-161) - v127 packet/FIFO allocation constants and DAC PID.
2. `firmware/usbstack/usb_audio.c` (lines 68-86, 86-234, 546-562, 598-646, 696-701, 804-840, 931-985, 1049-1160, 1205-1308, 1382-1498, 1957-1990, 2036-2055, 2111-2300) - descriptors, rate state/control, ring/group sizing, direct sink, silence, speed split, diagnostics.
3. `firmware/usbstack/usb_audio_microframe.h` (lines 13-72) - fixed eight-completion grouping and capacity rejection.
4. `firmware/target/mips/ingenic_jz47xx/pcm-jz4760.c` (lines 54-91, 145-165, 203-275) - direct 24-in-32 DMA ownership and AIC format setup.
5. `firmware/target/mips/ingenic_jz47xx/usb-jz4760.c` (lines 297-305, 1118-1159, 1695-1704, 1848-1857) - physical 512-byte EP1 FIFO, speed-specific OUTMAXP, endpoint allocation.
6. `firmware/pcm_sampr.c` (lines 44-61) - hardware-rate index table (descending, including 192 kHz where enabled).
7. `x5-research/test_usb_audio_uac2_compiled.py` (lines 100-207) - exact compiled descriptors, 336-byte group symbol, HS42/FS294 fixtures.
8. `x5-research/test_usb_audio_microframe_state.py` (lines 45-112) - 336-byte v127 group/capacity cases.
9. `x5-research/test_usb_audio_direct24_lifecycle.py` (lines 1-104) - direct ownership, clock-call ordering, FS S24 validation.
10. `x5-research/verify-port.py` (lines 392-404, 1104-1164, 1283-1390, 1422-1432) - hard-coded v127 PID/rate/MPS/group/silence/verifier contracts.

## Key Code

### Constants and paths tied to v127's 48 kHz contract

- **Packet/FIFO constants — blocker for 192 kHz:** `firmware/export/config/fiiox5.h:130-141`
  - direct24 HS MPS `42`; FS MPS, generic MPS, and endpoint allocation MPS `294`.
  - 42 = seven packed stereo S24 frames, allowing one frame above nominal 6 frames/125 us at 48 kHz.
  - 294 = 49 stereo S24 frames, one above nominal 48 frames/ms.
- **336-byte HS group — blocker:** `firmware/usbstack/usb_audio.c:696-701` computes `HS_MAX_PACKET_SIZE * 8`; v127 is 42*8=336. `usb_audio_commit_hs_group()` at `2111-2185` expands packed 6-byte frames to two 32-bit DMA words. For 192 kHz HS, nominal is 144 bytes/microframe and a one-frame tolerance is 150, making group capacity 1200 bytes.
- **48-kHz advertised rate — blocker:** `firmware/usbstack/usb_audio.c:1382-1392` defines direct24 `UAC2_RATE_COUNT 1` and `{48000}`. RANGE and SET_CUR both use this global list at `1394-1498`.
- **Current frequency index/default — blocker:** `as_playback_freq_idx` is global state (`usb_audio.c:550`). `set_playback_sampling_frequency()` (`931-951`) finds the nearest `hw_freq_sampr[]` index and calls `mixer_set_frequency`; connection init explicitly forces direct24 to 48000 (`1957-1990`). Direct start then calls `audiohw_set_frequency(as_playback_freq_idx)` (`1274-1283`). A speed-dependent contract must set the initial index to HS=192000 and FS=48000 because Windows may omit SET_CUR.
- **96-word silence — blocker:** `USB_AUDIO_DIRECT24_SILENCE_WORDS` is 112 words, but underflow submits a hard-coded `96 * sizeof(uint32_t)` (`usb_audio.c:640-644, 1205-1224`), exactly 1 ms of stereo 48 kHz. At 192 kHz one millisecond requires 384 words. The backing array must be at least the submitted size; replace both magic values with a rate-derived/current-rate-safe contract. Current 112 allocation cannot support 192 kHz.
- **Prebuffer:** `USB_AUDIO_DIRECT24_PREBUFFER 48` is a count of complete 1-ms groups, not samples (`640-642, 1208-1216, 2036-2042`); it remains 48 ms at either rate if groups remain 1 ms. No mandatory change unless latency policy changes.
- **Receive/ring capacity:** `BUFFER_SIZE 1023`, `DSP_BUF_SIZE 4092`, 128 ring entries (`598-646`). A 192-kHz packed group is 1152 bytes nominal and expanded output is 1536 bytes, so `hs_group_buffer`/DSP slot can handle expanded output only after HS group capacity becomes >=1200. The generic RX buffer remains per-packet (150), so 1023 is sufficient. **FS cannot carry 192-kHz packed stereo S24:** 1152 bytes/ms exceeds USB FS isochronous max 1023 and this controller's 512-byte EP1 FIFO.

### Clock setup and direct sink

- `usb_audio_start_playback()` calls `audiohw_set_frequency(as_playback_freq_idx)` before data (`usb_audio.c:1274-1283`). The direct path claims ordinary PCM ownership first.
- `fiiox5_pcm24_start()` configures OSS24, unpack/PACK16 off behavior, 32-bit DMA destination width and starts AIC (`pcm-jz4760.c:203-228`); `set_dma24()` uses one 32-bit DMA transfer per expanded sample (`70-91`). This path is rate-agnostic once the codec clock index is correct.
- `hw_freq_sampr[]` is indexed in descending supported-rate order (`firmware/pcm_sampr.c:44-61`), so do not assume a numeric fixed index; continue resolving by exact 192000/48000 through `set_playback_sampling_frequency()`.

### Endpoint and FIFO allocation

- Audio requests one mandatory isochronous OUT endpoint with `.mps = USB_AUDIO_EP_ALLOC_MAX_PACKET_SIZE` (`usb_audio.c:546-562`).
- Descriptor speed is selected from `max_packet_size == 512`; descriptor emits HS/FS MPS and interval 1 (`usb_audio.c:1080-1156`).
- JZ driver has a physical 512-byte EP1 FIFO (`usb-jz4760.c:297-305`) and separately programs speed-specific `OUTMAXP` (`1149-1155`, `1695-1704`). Endpoint allocation stores the requested MPS as `fifo_size` (`1848-1857`).
- Recommended v128 sizing: HS MPS 150, FS MPS 294, allocation/generic MPS 294. Both fit the physical 512-byte FIFO. Do **not** allocate 1158 for 192-kHz FS; advertise only 48 kHz at FS.

### Diagnostics

`usb_audio_capture_debug_snapshot()` (`usb_audio.c:804-840`) already reports `hw_freq_sampr[as_playback_freq_idx]`, packet/group/ring/underflow counters, PLL/I2S/AIC and DMA state. Host parsers/PID allowlists also need the fresh v128 PID (`x5-research/x5-link.py`, `read-x5-msc-diag.py`, `check-windows-usb-audio.ps1`; verifier currently pins a4b8 at `verify-port.py:1104-1125,1293-1298`). UI strings such as `RockboxUAC2S24Direct` and any explicit 48-kHz checks should be versioned/updated.

## Architecture

The core builds separate HS and FS configuration descriptors at enumeration, already selecting speed-specific MPS. At runtime the host queries the UAC2 clock entity RANGE/CUR and may SET_CUR while AS alt0. The selected rate updates `as_playback_freq_idx`; alt1 then programs the codec clock. HS completions are collected in fixed groups of eight, expanded S24_LE -> 24-in-32 into a 1-ms ring, and DMA consumes each group. FS commits one packet directly.

### Is dynamic HS192 / FS48 advertisement valid?

**Yes, with explicit speed-aware clock control.** This stack already generates speed-specific descriptors and `usb_drv_port_speed()` is used throughout endpoint setup/completion, so RANGE may return `{192000}` at HS and `{48000}` at FS. UAC2 permits different capabilities for the device's high/full-speed configurations; the clock source remains programmable and SET_CUR must be validated against the active-speed list.

Do not merely make `uac2_rates` contain both values: that would advertise/select 192 kHz at FS, which is impossible. Introduce a helper returning active speed rate/count (or branch in RANGE and SET_CUR), use it for connection default, SET validation and RANGE. CUR must always match the current speed's advertised value. Residual uncertainty: confirm Windows re-queries RANGE after a speed-changing reconnect; a fresh PID avoids stale cached properties.

## Tests/verifier changes

1. `test_usb_audio_uac2_compiled.py`: direct24 fixtures to HS `(150,1)`, FS `(294,1)`; compiled `hs_group_buffer` expected size 1200; optionally assert speed-aware rate helper/control structure. Descriptor byte topology/118-byte size is unchanged.
2. `test_usb_audio_microframe_state.py`: replace/add direct cases for nominal eight*144=1152, tolerance eight*150=1200, valid six-byte alignment, malformed/over-capacity rejection. Keep generic legacy cases if shared behavior coverage is desired.
3. `test_usb_audio_direct24_lifecycle.py`: retain ownership checks; replace hard-coded silence expectation with 384 words/current-rate logic; assert connection default and clock selection are speed-aware; retain FS packed validation.
4. Add a focused UAC2 speed/rate policy test: HS RANGE/CUR/SET accepts only 192000; FS accepts only 48000; wrong-speed SET stalls/rejects; alt1 rate changes reject; truncated RANGE remains bounded.
5. `verify-port.py:392-404`: required packet math must distinguish HS192 (150) from FS48/allocation (294), rather than one `USB_AUDIO_MAX_PACKET_SIZE` formula.
6. `verify-port.py:1104-1164`: fresh PID, expected HS MPS 150, FS 294, allocation 294.
7. `verify-port.py:1283-1390`: replace exact `{48000}`, `UAC2_RATE_COUNT 1`, `96 * sizeof(uint32_t)`, and a4b8 assertions with speed-aware 192/48 contract and 384-word silence safety.
8. Keep S24 conversion/lifecycle tests and compiled descriptor test invocation. Update Windows helper identity/name and host PID lists.

## Start Here

Open `firmware/usbstack/usb_audio.c` first, especially lines 1205-1498 and 1957-2300: it owns all coupled rate advertisement, current index/default, silence duration, HS grouping and direct commit behavior. Then adjust config MPS/allocation constants in `firmware/export/config/fiiox5.h`.

## Constraints, risks, open questions

- **Blocker:** FS 192 kHz is physically/protocol impossible in this design; speed-gated advertisement is mandatory.
- **High:** silence storage/submission is currently unsafe for 192 kHz and would under-clock silence DMA by 4x even if enlarged incompletely.
- **High:** a global two-rate list would permit invalid FS192 SET_CUR.
- **Medium:** verify codec `audiohw_set_frequency()` truly has a validated 192-kHz clock entry on X5 live; the generic table containing 192 kHz is not hardware proof.
- **Medium:** 1200-byte group expansion is 1536 bytes and fits the 4092-byte DSP slot, but test sustained DMA deadline/underflow at 4x interrupt bandwidth.
- Existing source files are modified/untracked in the working tree and are the repository source of truth; reconnaissance made no edits.
- Runtime bridge requested unavailable `intercom`; supervisor contact was not possible due to configuration.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete v127 constants, data paths, severity-ranked blockers, dynamic-speed validity, and exact test/verifier locations are mapped above."
    }
  ],
  "changedFiles": [],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "targeted find/grep/read inspection of v127 source, artifact snapshot, tests, and verifier",
      "result": "passed",
      "summary": "Mapped rate, MPS, group, silence, endpoint/FIFO, clock, diagnostics, and validation paths."
    },
    {
      "command": "git diff --cached --name-only; git status --short -- <inspected files>",
      "result": "passed",
      "summary": "No staged files; pre-existing working-tree modifications/untracked fiiox5.h observed."
    }
  ],
  "validationOutput": [
    "Read-only reconnaissance completed; no files changed except this required report artifact.",
    "HS192 requires MPS150 and 1200-byte groups; FS remains 48 kHz/MPS294."
  ],
  "residualRisks": [
    "192-kHz codec clock requires offline register review and live validation.",
    "Windows speed-specific RANGE re-query behavior should be tested under a fresh PID.",
    "Sustained 192-kHz DMA timing and underflow behavior remain unvalidated."
  ],
  "noStagedFiles": true,
  "diffSummary": "No source or test edits; only the requested reconnaissance report was written.",
  "reviewFindings": [
    "blocker: firmware/usbstack/usb_audio.c:1382-1498 - direct24 globally advertises only 48000 and lacks active-speed gating.",
    "blocker: firmware/usbstack/usb_audio.c:1205-1224 - 96-word underflow DMA is fixed to 48 kHz; backing allocation is only 112 words.",
    "blocker: firmware/export/config/fiiox5.h:130-141 - HS MPS42/group336 cannot carry 192-kHz S24.",
    "high: advertising 192 kHz at FS would exceed FS isochronous and controller FIFO limits."
  ],
  "manualNotes": "Unavailable intercom child tool was a runtime configuration error; no supervisor bridge call could be made."
}
```
