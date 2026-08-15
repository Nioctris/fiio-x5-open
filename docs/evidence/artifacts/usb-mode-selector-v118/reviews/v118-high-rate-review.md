## Review

- **Correct:** The high-rate UAC shape is internally coherent. `firmware/export/config/fiiox5.h:34-37` produces the descending enum `[96 kHz, 88.2 kHz, 48 kHz, 44.1 kHz]`; therefore the existing `0..HW_FREQ_44` descriptor, initialization, selection, and request-validation bounds in `firmware/usbstack/usb_audio.c:199-213,647-687,1039-1049` cover exactly four discrete rates. The compiled format descriptor has `bLength=20`, `bSamFreqType=4`, stereo, 2-byte subframes, and 16-bit resolution. This is a valid UAC1 discrete-rate representation.
- **Correct:** The 384-byte endpoint is bounded correctly for one 1 ms service interval: 96,000 × 2 channels × 2 bytes / 1000 = 384 bytes. `firmware/export/config/fiiox5.h:120-129` uses 384 for both the descriptor and allocation. The JZ4760 endpoint directions each have a physical 512-byte FIFO (`firmware/target/mips/ingenic_jz47xx/usb-jz4760.c:297-305`), allocation installs the requested MPS (`usb-jz4760.c:1796-1836`), and isochronous PIO completes every packet regardless of it being full-sized (`usb-jz4760.c:958-980`). Audio OUT and HID IN remain independently allocatable directions; no feedback endpoint is present in adaptive mode.
- **Correct:** The clock/AIC/DMA extension is minimal. `audiohw-fiio_x5.c:157-200` retains the established PLL/MCLK families and changes AIC BCLK division from 4 to 2 only at double rate. Independently reproduced actual rates are 44,097.222 Hz and 88,194.444 Hz (-63.0 ppm), and 47,991.071 Hz and 95,982.143 Hz (-186.0 ppm). Thus BCLK remains 64fs, MCLK changes from about 256fs at base rate to about 128fs at double rate, and the established 16-bit source / 32-bit source read / 16-bit AIC write path is unchanged (`pcm-jz4760.c:51-89`). These are not exact nominal clocks, but they preserve the already accepted family errors and are within the verifier's 250 ppm bound.
- **Correct:** Fresh identity is present end-to-end in the proposed source and built ELF: `fiiox5.h:131-132` and `x5-research/x5-link.py:20-21,262-289` use `0525:a4b1`; the v118 ELF contains `a4b1` and no `a4b0`. Host packet self-test and all six X5 Link tests pass. The rebuilt image is entry `0x80004000`, MIPS soft-float, has no undefined symbols or NAND mutation symbols, retains `audiobufend=0x81fff000`, and packages 39 codecs.

- **Blocker (functional, medium): recorder rate boundaries are not atomic.** USB packets are copied into the recording ring in the fast completion path (`firmware/usbstack/usb_audio.c:1617-1619`), while `SET_CUR` changes the active rate immediately without stopping capture (`usb_audio.c:1039-1050`). The supposed WAV split is detected only by the dashboard thread (`apps/fiiox5_usb_ui.c:844-859`), whose loop can wait `HZ/20`. Consequently, after a host rate change, up to roughly 50 ms of new-rate PCM (about 19.2 KiB at 96 kHz) can be appended to the old-rate WAV before capture is stopped; the old WAV header continues to declare the old rate. The same latent defect existed for 44.1/48 kHz, but advertising double rates makes the recorder-safety review fail explicitly. **Smallest fix:** when an accepted `SET_CUR` differs from the current rate, synchronously call `usb_audio_record_stop()` before `set_playback_sampling_frequency()`. Let the existing UI/thread finalize and restart the next file, and add an order assertion/test proving capture is disabled before the rate index/hardware clock changes.

- **Blocker (attestation/process, low): the saved v118 verifier evidence says FAIL.** `build/usb-mode-selector-v118/verify-port.log:1` is from an earlier verifier revision and rejects the new PID as not being `a4b0`. Running the current verifier against the same v118 build completed with `PORT VERIFICATION PASSED`, but review-only constraints prevented replacing the stale log. **Smallest fix:** after the recorder fix and rebuild, rerun the current verifier and overwrite the v118 log with the final passing run.

- **Note (compatibility/docs, medium): the current companion and current protocol document disagree.** `x5-research/X5_LINK.md:3,17-19,184-185` explicitly documents v117 at `0525:a4b0`, while the repository-level `x5-link.py` now opens only `a4b1`. The immutable v117 artifact still contains its pinned companion, but following the repository document with the repository tool no longer works. **Smallest fix:** either update the document to v118 and point v117 users to the artifact-pinned tool, or make the host tool prefer `a4b1` with an explicit/fallback `a4b0` option and test PID selection.
- **Note (verification gap):** `x5-research/verify-port.py:180-183` checks sample-rate capabilities by substring presence, and `verify-port.py:371-374` checks descriptor MPS but not equality with `USB_AUDIO_EP_ALLOC_MAX_PACKET_SIZE`. It also does not attest the compiled UAC rate count/values. Manual inspection shows the current candidate is correct, but a commented capability or mismatched allocation could pass later. Small hardening is to check the exact effective caps, descriptor/allocation MPS equality, and compiled/runtime-equivalent `[96000, 88200, 48000, 44100]` descriptor bytes.
- **Note (release ledger):** v118 is built but is absent from the canonical chronology (`x5-research/BUILD_STATUS.md:21,56,257-264` stop at v117). Before packaging or calling v118 an offline candidate, add its exact change, paths, hashes, offline result, unlaunched status, and remaining Windows/hardware blockers; update the current-state docs and create a new immutable artifact only after final review.
- **Residual risk:** No static defect was found in descriptor sizing, enum bounds, FIFO capacity, endpoint allocation, clock selection, AIC framing, PCM DMA width, WAV header arithmetic, or fresh PID selection. Nevertheless, 88.2/96 kHz remain unvalidated on the X5 and native Windows. The adaptive endpoint has no feedback and uses fixed clocks with the ppm errors above; long-stream queue drift/drop behavior remains a soak item. At 96 kHz the 1 MiB recorder ring covers only about 2.73 seconds (half the 48 kHz margin), and USB PIO + IRQ DSP/peak/record-copy + SD throughput have not been measured. Local 88.2/96 kHz playback is also enabled globally by `HW_SAMPR_CAPS`, not only USB DAC playback.
- **Note:** The requested child `intercom`/supervisor bridge was unavailable due tool configuration. This did not block the local read-only review, but no tool-dependent supervisor contact is claimed.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete severity-ranked findings cite fiiox5.h, audiohw-fiio_x5.c, usb_audio.c, usb-jz4760.c, fiiox5_usb_ui.c, x5-link.py, verify-port.py, BUILD_STATUS.md, X5_LINK.md, and the v118 verifier log; residual hardware/Windows risks are enumerated."
    }
  ],
  "changedFiles": [],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "diff -u immutable v117 source-current files against current scoped files",
      "result": "passed",
      "summary": "Confirmed caps/MPS/PID/host/verifier changes; usb_audio.c itself is unchanged from v117."
    },
    {
      "command": "PATH=/opt/rockbox-toolchain/bin:$PATH python3 x5-research/verify-port.py --source . --app-build build/usb-mode-selector-v118 --selector-build build/usb-mode-selector-v118 --boot-build build/boot-v60",
      "result": "passed",
      "summary": "Current verifier ended PORT VERIFICATION PASSED, including all four clock calculations, FIFO/MPS, PID, ABI, map, symbols, ZIP, and codecs."
    },
    {
      "command": "python3 x5-research/test_x5_link.py && python3 x5-research/x5-link.py self-test",
      "result": "passed",
      "summary": "Six unit tests passed and self-test generated nine valid 64-byte reports."
    },
    {
      "command": "git diff --check; Python py_compile; ELF readelf/nm/map/hash inspection",
      "result": "passed",
      "summary": "No scoped whitespace errors, Python syntax errors, undefined/NAND mutation symbols, ABI/entry/map violations, or build errors were found."
    }
  ],
  "validationOutput": [
    "UAC discrete rates resolve to [96000, 88200, 48000, 44100], descriptor length 20, four rates, stereo 16-bit.",
    "Actual clocks: 44097.222 (-63.0 ppm), 88194.444 (-63.0 ppm), 47991.071 (-186.0 ppm), 95982.143 (-186.0 ppm).",
    "v118 hashes inspected: ELF 2dbc360d67183d6b76defb9004708de802e2039c437dac967a867c7ac367b363; X5 1d0c741a063e6edde4098d99e36adb26d34e25cb4279d8a40afc277257e8ae05; ZIP 4f9b6d21b68eef7a42d79c0b73ffbe49528ac29a7b3475ba4a8936b5b1f1a202."
  ],
  "residualRisks": [
    "Recorder must stop capture atomically before an accepted sample-rate transition to prevent mixed-rate WAV data.",
    "88.2/96 kHz native Windows enumeration, streaming, fixed-gain behavior, hardware clocks/audio, long soak, recorder throughput, and recovery remain untested.",
    "At 96 kHz the 1 MiB recording ring has about 2.73 seconds of blockage margin.",
    "Repository X5 Link documentation still names v117/a4b0 while the current host tool opens only v118/a4b1."
  ],
  "noStagedFiles": true,
  "diffSummary": "Relative to immutable v117, v118 adds 88.2/96 kHz capabilities, raises USB audio descriptor/allocation MPS from 192 to 384, adds double-rate BCLK cases while retaining PLL/MCLK families, and moves DAC/X5 Link to PID a4b1; usb_audio.c behavior changes through HW_SAMPR_CAPS only.",
  "reviewFindings": [
    "blocker: firmware/usbstack/usb_audio.c:1039-1050 and apps/fiiox5_usb_ui.c:844-859 - recorder capture can append up to one UI polling interval of new-rate PCM to the old-rate WAV.",
    "blocker: build/usb-mode-selector-v118/verify-port.log:1 - persisted attestation is stale and records FAIL, although the current verifier passes interactively.",
    "medium: x5-research/X5_LINK.md:17-19 versus x5-research/x5-link.py:20-21 - documented v117 PID and current companion PID disagree.",
    "note: no descriptor, FIFO, endpoint, clock, AIC, PCM DMA, enum-bound, or fresh-PID implementation blocker found beyond the recorder transition."
  ],
  "manualNotes": "Review only: no source/build/artifact was edited and no hardware was launched. The report file is the only written output."
}
```
