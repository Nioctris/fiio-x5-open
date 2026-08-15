## Review

### Verdict

**GO only for continued offline corrective work; NO-GO to call v130 offline-validated, package it, or perform a hardware run.** The Dev hardlock, delayed worker, fixed uncached breadcrumb alias, and bounded PLL polling are sound foundations, but the current implementation violates the reviewed PLL-only MMIO contract and leaves material one-shot/state-capture races unclosed.

### Correct

- **Dev-only enumeration is correctly hard-locked.** `firmware/usb.c:120-140` pins every `usb_set_mode()` request to `USB_MODE_DEBUG`; `firmware/usb.c:277-307` enables only Serial and explicitly disables Files, Audio, HID, and Charging before `usb_attach()`. `firmware/target/mips/ingenic_jz47xx/usb-jz4760.c:1431-1441` applies the soft-connect only after those mode-specific choices. Although `usb_audio.o` and `usb_hid.o` remain linked in `build/usb-mode-selector-v130`, `usb_core` emits descriptors only for enabled drivers (`firmware/usbstack/usb_core.c:700-748,825-852`). I found no runtime path in this candidate that advertises Audio/HID/UAC through the selector. The device PID also remains Dev `0525:a4aa` (`firmware/export/config/fiiox5.h:152-157`).
- **CDC does not execute the PLL MMIO inline.** `firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.c:1216-1249` only arms/queues and sends `QUEUED`; `pll172-diag-fiio-x5.c:464-470` waits on a dedicated worker and delays 500 ms before running. This satisfies the essential USB-thread ordering objective.
- **The target tuple and lock bounds are correct.** `pll172-diag-fiio-x5.c:29-34` uses `0x560e0080`, which decodes to the exact 12 MHz × 172 / (3 × 4) = 172 MHz tuple with PLL1 enabled. `pll172-diag-fiio-x5.c:235-275` uses both 1,000,000 reads and a nominal 100-ms tick deadline, requires programming readback plus `PLL1S`, and performs a second qualification read after 100 us. Absence of an observed low status is conservatively reported as ambiguous (`pll172-diag-fiio-x5.c:440-446`).
- **The breadcrumb address and aliases are coherent.** `0xa1fff000` (`pll172-diag-fiio-x5.c:26,138-139`) is the KSEG1 alias of physical `0x01fff000`, exactly the protected page beginning at cached `0x81fff000`; `app.lds:20-24,136-142` ends buflib there, while the parked stub begins at cached `0x82000000`/uncached `0xa2000000`. The record is at most 256 bytes and cannot overlap the stub. Uncached record accesses avoid dirty KSEG0 cache lines in the protected, non-allocatable page.
- **Binary basics pass.** `build/usb-mode-selector-v130/rockbox.elf` has entry `0x80004000`, MIPS soft-float ABI, no undefined symbols, and no linked symbol matching NAND/write-page/erase-block/flash. The current image SHA-256 observed was `03ec4b69cf3acd7a0dba67651a83c4cb48d1aaa2d290c60bd3b23bc9d2e52ae1`.

### Blocker

- **Critical — v130 is not PLL-only because it changes `I2SCDR` and issues two additional CPM change strobes.** The reviewed contract explicitly said to leave `I2SCDR` untouched and change only PLL1 plus its required CE. Current code clears `I2SCDR_I2CS` and strobes CE before the target write (`pll172-diag-fiio-x5.c:362-371`), then rewrites the source bit and strobes CE during restoration (`pll172-diag-fiio-x5.c:278-290`). This introduces a clock-mux transition and two extra CE operations into the discriminator, so a hang would no longer isolate the PLL1 write/CE. **Smallest fix:** remove both `REG_CPM_I2SCDR` writes and the associated detach/restore CE strobes; keep `I2SCDR` capture and exact comparison only. Muting, clearing `ERPL|TDMS`, and setting `STPBK` are sufficient quiescence. Update `test_pll172_diag.py:98-105`, which currently requires the forbidden `I2SCDR` mutation.

- **Critical — the 500-ms one-shot window has no reservation against playback/probe start or USB disconnect.** Preconditions are instantaneous (`pll172-diag-fiio-x5.c:184-211`) and are rerun only once at worker entry (`:348-359`). After `go`, another thread can mutate the assumptions before or during capture/MMIO: active headphone/sine commands run on the independent sync thread (`debug-fiio_x5.c:805-850`), while `hpfpa`/`hpfps` are accepted without a PLL diagnostic gate (`:708-769,900-931`). Physical/UI playback can similarly start after the check. `fiiox5_pll172_diag_active()` excludes the `ARMED` state (`pll172-diag-fiio-x5.c:551-554`), and queued work also proceeds after cable extraction because preconditions check only the logical mode, not `usb_inserted()`. **Smallest fix:** establish an audio/probe reservation before publishing `ARMED`, keep it through terminal state, reject `hpfpa`/`hpfps` and PCM/direct starts while reserved, and rerun all assumptions immediately before the first MMIO under that reservation. Add `usb_inserted()` to the queued-worker precondition so a disconnect during the delay produces a zero-write refusal. Running work should remain non-cancellable once the first MMIO occurs. Test armed/queued/running disconnect/reset and concurrent playback/probe attempts.

- **High — old-state capture and comparison omit required safety evidence.** The record captures `AIC_FR` but never compares or reports it, and does not capture `AIC_SR`, `AIC_I2SSR`, DMA controller/channel clock and IRQ state, GPIO function/direction state, or a worker/IRQ-context indicator (`pll172-diag-fiio-x5.c:86-133,214-233,305-335`). The GPIO precondition checks direction only (`:208-210`), not that PA25/PB12 are actually GPIO rather than alternate-function outputs. Consequently a terminal `PASS` cannot attest the minimum state contract from `next-experiment-review.md`, and the mute writes could target pins still assigned to an alternate function. **Smallest fix:** add the missing fields while retaining the 256-byte assertion; require GPIO function bits to indicate GPIO plus output direction; capture/compare `FR`, `SR`, `I2SSR`, `DMACKE`, DMA pending/IRQ mask state, and GPIO FUN/DIR/data; record a thread/context marker and CP0 interrupt-enabled state. Registers not owned by the probe must be comparison-only, never blindly restored.

- **High — rollback sanitization does not follow the reviewed exact-old-programming rule.** `PLL172_VOLATILE_MASK` includes `PLL1OFF|PLL1ON` (`pll172-diag-fiio-x5.c:30-31`), and `old_programming` clears all four status bits before rollback (`:359-360,387-393`). The accepted design required sanitizing only `PLL1S|LOCK` in the value written back; the existing bounded helper likewise writes `old_cppcr1 & ~(CPPCR1_PLL1S | CPPCR1_LOCK)` (`system-jz4760.c:530-534`). **Smallest fix:** split the masks: use `PLL1S|LOCK` for the rollback write sanitization, and a separately documented status/readback mask (which may include `PLL1ON|PLL1OFF`) only for comparison/qualification.

- **High — status transport is neither atomic nor host-attested.** `fiiox5_pll172_diag_status()` reads the volatile record field-by-field while the worker may be modifying it (`pll172-diag-fiio-x5.c:556-593`), so a poll can combine fields from different phases. It omits magic/version/sequence and many captured fields, making the printed checksum impossible for the host to recompute. `x5-control.py:481-494` only prints arm/status/go replies; it has no PLL status parser, phase-complement/checksum validation, terminal-state policy, or arm→token→queue orchestration. **Smallest fix:** snapshot the record with a sequence/checksum retry (or return `BUSY` until a coherent snapshot exists), expose either the complete record or an explicit target-validated `valid=1` plus sequence, and add a host parser that rejects bad magic/version/phase complement/checksum and nonterminal/mismatch states.

- **High — the structural test does not cover the behavioral acceptance gates and currently blesses the forbidden mux write.** `x5-research/test_pll172_diag.py:28-134` is source-string inspection only. It has no executable/model cases for zero-write refusal, target success/timeout, success-path rollback, rollback timeout fail-silent behavior, deadline/poll boundaries, repeat/token races, disconnect/reset, coherent breadcrumb validation, or host parsing. Lines `98-105` positively require transient `I2SCDR` writes. **Smallest fix:** retain structural call-graph checks, but add an executable Python/C model with MMIO write logging and injected PLL status sequences for every reviewed branch; assert the write whitelist is GPIO mute, owned AIC bits, BCLK stop, target/rollback `CPPCR1`, and required PLL CE only—never `I2SCDR`, dividers, DMA, endpoints, or data.

### Note

- `plan.md` and `progress.md`, requested as review inputs, are absent at repository root; both reads returned `ENOENT`.
- The structural test passes after the latest source adjustment, but the full `verify-port.py` run was not possible from the inspected tree because it requires a bootloader build and none exists under `build/`. A fresh clean v130 build plus full verifier remains required after the blockers are fixed.
- `build/usb-mode-selector-v130/build.log:171-217` retains warnings from earlier incremental compilations (implicit `pcm_is_playing` declaration and volatile-pointer discards). The latest object is newer than the source and links without undefined symbols, but final acceptance should use a fresh clean log so stale warnings cannot be mistaken for current output.
- No source, build, plan, progress, artifact baseline, or hardware state was edited or accessed by this review. The only write is this mandated review output.
- Runtime coordination tooling reported the `intercom` extension unavailable by configuration. No coordination/tool-dependent success is claimed.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete severity-tagged findings cite pll172-diag-fiio-x5.c, debug-fiio_x5.c, usb.c, x5-control.py, test_pll172_diag.py, app.lds, system-jz4760.c, and the v130 binary/build outputs; each blocker includes the smallest corrective action and residual risks are enumerated."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "Read plan.md and progress.md",
      "result": "failed",
      "summary": "Both requested root files are absent (ENOENT)."
    },
    {
      "command": "python3 x5-research/test_pll172_diag.py .",
      "result": "passed",
      "summary": "Printed PLL172_DIAGNOSTIC_TESTS_OK; review found the test is structural-only and incorrectly requires I2SCDR mutation."
    },
    {
      "command": "Inspect current source, v130 map/log/disassembly, ELF headers, symbols, and hashes",
      "result": "passed",
      "summary": "Verified current object is newer than source, entry 0x80004000, soft-float ABI, no undefined/NAND-write symbols, worker call graph, MMIO accesses, linked USB classes, and Dev runtime hardlock."
    },
    {
      "command": "python3 x5-research/verify-port.py --source . --app-build build/usb-mode-selector-v130 ...",
      "result": "not-run",
      "summary": "Full verifier requires --boot-build; no bootloader.elf exists under build/."
    },
    {
      "command": "git diff --cached --name-only",
      "result": "passed",
      "summary": "No staged files."
    }
  ],
  "validationOutput": [
    "GO only for continued offline corrective work; NO-GO for offline acceptance, packaging, or hardware launch.",
    "Dev 0525:a4aa is runtime hard-locked to Serial; Audio/HID/UAC objects are linked but disabled before soft-connect and are not advertised by the inspected path.",
    "Current rockbox.x5 SHA-256: 03ec4b69cf3acd7a0dba67651a83c4cb48d1aaa2d290c60bd3b23bc9d2e52ae1.",
    "Fixed KSEG1 breadcrumb 0xa1fff000 correctly aliases protected physical 0x01fff000; parked stub alias is 0xa2000000/0x82000000."
  ],
  "residualRisks": [
    "A PLL1/CE MMIO operation can still hard-stall the CPU before software timeout or breadcrumb completion; physical ROM remains the ultimate recovery.",
    "SDRAM breadcrumb retention across physical reset is not guaranteed; an absent post-reset marker is inconclusive.",
    "A successful unloaded transition would not qualify 192-kHz USB, AIC/DAC output, audio quality, bit-perfectness, or soak behavior.",
    "Current code transiently changes I2SCDR and has unclosed audio/probe/disconnect races, incomplete state capture, and non-atomic status transport.",
    "Full verifier and clean-build warning audit remain pending."
  ],
  "noStagedFiles": true,
  "diffSummary": "Review-only output; repository implementation was not modified.",
  "reviewFindings": [
    "critical: firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c:278-290,362-371 - forbidden transient I2SCDR mux writes and extra CE strobes invalidate the PLL-only discriminator.",
    "critical: firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c:184-211,464-470,551-554 and debug-fiio_x5.c:708-769,805-850 - no reservation closes playback/probe/disconnect races during arm/queue/delay/run.",
    "high: firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c:86-133,208-233,305-335 - required AIC/DMA/GPIO/context state is missing or not compared.",
    "high: firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c:30-31,359-360 - rollback clears PLL1ON/OFF in addition to the reviewed PLL1S/LOCK sanitization.",
    "high: firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c:556-593 and x5-research/x5-control.py:481-494 - status may be torn and the host does not parse or attest the record.",
    "high: x5-research/test_pll172_diag.py:28-134 - source-string test omits required behavioral/race/fault-injection cases and requires the forbidden I2SCDR write.",
    "correct: firmware/usb.c:120-140,277-307 - v130 is hard-locked to Dev Serial with Audio/HID/Files/Charge disabled before attach."
  ],
  "manualNotes": "Runtime intercom tooling was unavailable by configuration. No hardware was accessed."
}
```
