## Review

### Verdict

- **Clean final offline build:** **GO**. The implementation blockers from `implementation-review.md` and `oracle-consistency.md` are substantially corrected, and the current incremental object matches the source closely enough to justify starting the required clean build.
- **Packaging as hardware-ready:** **NO-GO in the current snapshot.** Do not package the present `rockbox.x5`; first close the reset/capture race and the behavioral-test gaps below, then perform a fresh clean build, full verifier, final disassembly/hash audit, and documentation/artifact transaction.
- **One RAM-only Dev probe:** **NO-GO now.** It becomes eligible for a final independent GO only after the corrected clean artifact satisfies all offline gates. No hardware action was performed.

### Correct

- **Prior reservation/audio-race blocker is resolved.** `fiiox5_pll172_diag_arm()` publishes `PLL172_ARMED` before mutable preconditions (`firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c:600-615`). Frequency, ordinary DMA start, direct claim, and direct start reject while reserved (`firmware/target/mips/ingenic_jz47xx/pcm-jz4760.c:62-72,193-211,215-230`). Both direct CDC routing and the independent sync worker reject `hpfpa`/`hpfps` while reserved (`firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.c:771-780,924-934,1153-1164`). The worker repeats audio/direct/DMA/GPIO/USB prerequisites before probe MMIO (`pll172-diag-fiio-x5.c:226-261,424-433`).
- **Dev is compiled Serial-only.** Source pins all requested modes to Dev and enables only Serial (`firmware/usb.c:120-140,277-307`). `test_v130_dev_compiled.py` passed against the current objects and decoded the exact driver policy as MSC off, HID off, Audio off, Serial on, Charge off. PID remains Dev `0525:a4aa`.
- **USB lifecycle evidence is materially improved.** Host presence and inserted state are required (`firmware/usb.c:969-973`), and every UDC reset increments a target-gated generation (`firmware/target/mips/ingenic_jz47xx/usb-jz4760.c:99-105,1175-1179`). A reset/disconnect already visible when the delayed worker checks prerequisites produces a terminal refusal before probe MMIO.
- **The retained record now meets the size/state-content contract.** The struct is exactly 64 words/256 bytes (checksum at offset 252) and includes context, CP0 status, CPM/PLL, full requested AIC state, TX-DMA channel/controller/clock/IRQ state, and GPIO function/direction/data before and after (`pll172-diag-fiio-x5.c:89-158,264-291,529-552`). KSEG1 address `0xa1fff000`, phase complement, FNV checksum, and `sync` barriers provide ordered torn-record detection (`:160-210`).
- **Rollback and failure containment now follow the reviewed design.** Only `PLL1S|LOCK` are removed from the rollback write, while `PLL1ON|PLL1OFF` are comparison-only volatile bits (`pll172-diag-fiio-x5.c:30-34,435-436,463-475`). Target and rollback each require a matching-programming low observation and two high samples 100 us apart for an accepting `PASS`; stale-high becomes `PASS_AMBIGUOUS` (`:294-335,454-475,512-525`). Rollback timeout and either restoration mismatch invoke the complete fail-silent envelope: both mute latches, `ERPL|TDMS` clear, `STPBK` set, and I2S detached (`:365-373,477-511`).
- **Retained I2S source detachment is coherent safety scaffolding, not scope drift.** The worker changes only `I2SCDR.I2CS`, preserving every divisor bit, and leaves `AIC_I2SDIV` comparison-only (`pll172-diag-fiio-x5.c:338-350,438-446`). `CAPTURED` and `QUIESCED` bracket the detachment CE before the target write. This agrees with `stock-clock-forensics.md`; it must be described as an unloaded PLL discriminator with quiescence, not literally “CPPCR1-only MMIO.”
- **Current object/disassembly agrees with source.** `make -q` reports current. The inlined worker is `0x474` bytes at linked address `0x8008fdf8`; its writes resolve only to PA25/PB12 GPIO data set/clear, AIC CR/I2SCR, `I2SCDR`, `CPPCR1`, `CPCCR.CE`, and uncached record/state memory. There are no worker stores to DMAC (`0xb342...`), endpoint/UDC (`0xb344...`), `AIC_I2SDIV` (`0xb0020030`), or `AIC_DR` (`0xb0020034`), and no call/ref to `pll1_init`, the 192-kHz setter, USB receive, DMA start, NAND, or flash mutation.

### Blocker

- **High — UDC generation is checked too early to guarantee the claimed zero-write abort through the entire pre-mutation window.** `pll172_probe_run()` checks reset generation in `pll172_preconditions()`, then captures roughly 30 registers and commits `CAPTURED`, and only afterward performs its first mutating MMIO (`pll172-diag-fiio-x5.c:424-446`). A UDC reset arriving after the check at `:426` but before the first mute write at `:440` is not rechecked, so the probe can mutate hardware despite the generation having changed before its first probe MMIO. The model reduces this lifecycle to one `queued_preconditions` boolean and cannot expose the interval (`x5-research/test_pll172_diag_model.py:62-69,149-158`). **Required correction:** perform a final generation/host/audio/DMA prerequisite check after capture and immediately before the first mutating MMIO, with the check-to-first-write boundary made atomic as far as this IRQ-driven reset path permits; test a reset injected during capture and prove zero mutating MMIO.
- **High — the executable model does not model the compiled lock qualification and its write-allowlist assertion is vacuous.** `ProbeModel.qualify()` accepts the first high immediately and has no separately injected 100-us second sample (`x5-research/test_pll172_diag_model.py:46-60`), whereas C requires the second programming-matched high (`pll172-diag-fiio-x5.c:327-335`). The tests never inject target/rollback programming mismatch or second-high failure. More importantly, the write allowlist at model lines 197-200 checks the final token/replay model from lines 191-195; that model was queued but never run, so `model.writes` is empty and the allowlist passes trivially. **Required correction:** assert exact write sequences from executed success, timeout, rollback-failure, and restore-failure models; model programming readback and second-sample faults for both target and rollback; add reset-during-capture zero-write injection.

### Note

- Host checksum attestation is real: the target exposes terminal-only chunks and recomputes checksum before each chunk (`pll172-diag-fiio-x5.c:666-690`), while the host reconstructs all chunks and recomputes FNV (`x5-research/x5-control.py:67-109`). For stricter status/chunk coherence, the host should also compare status `seq` and `err` with record words 2 and 7 and require exactly 64 words; it currently parses those status values but does not compare them (`x5-control.py:69-103`). This is a small evidence-hardening follow-up, not the principal safety blocker.
- The current incremental ELF is structurally healthy: entry `0x80004000`, MIPS32/o32, GNU ABI soft-float, no undefined symbols, and no NAND/flash mutation symbol match. Current hashes are source `b07ee2e84fa60814c1d2c25f28b235aefe24597ea0cbd0b615c901d58ed6fde7`, ELF `016884a01b8c36070aa9c2a00895f6a23f9bfd0a6e231d107ea9e18f876dbd76`, and image `9840948fb07a6b98038a885ac38fd9a53ce19716a214a4c03d53947635457163`.
- This is not clean-build/package evidence. `build/usb-mode-selector-v130/build.log:858-874` still contains an earlier failed compile/link and stale warnings even though later incremental rebuilds succeeded. No `bootloader.elf` exists under `build/`, so the current full `verify-port.py` invocation could not be repeated. No v130 artifact exists. These are mandatory final offline steps, not reasons to edit immutable prior artifacts.
- `plan.md` and `progress.md`, explicitly requested as inputs, are absent at repository root; both reads returned `ENOENT`.
- A successful unloaded probe would qualify only the detached-consumer PLL172 excursion. It would not qualify UAC, 192 kHz, dividers, BCLK, AIC/DAC playback, DMA, audio quality, or bit-perfectness. A blocking CPPCR1/CE transaction can still wedge the CPU before software timeout; physical ROM remains the ultimate recovery.
- Runtime coordination reported that the `intercom` extension is unavailable by configuration. No coordination-dependent work is claimed.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "The reviewed implementation remains target-gated to FIIO_X5_PLL172_DIAGNOSTIC and the current compiled profile is Dev 0525:a4aa Serial-only; retained I2SCDR source-bit detachment changes no divisor and is the explicitly approved safety scaffolding."
    },
    {
      "id": "criterion-2",
      "status": "satisfied",
      "evidence": "Source line citations, current object/disassembly addresses, executable test results, ELF ABI/symbol checks, hashes, process gaps, and two reproducible residual blockers are provided for independent acceptance review."
    }
  ],
  "changedFiles": [
    "firmware/SOURCES",
    "firmware/export/config/fiiox5.h",
    "firmware/usb.c",
    "firmware/target/mips/ingenic_jz47xx/usb-jz4760.c",
    "firmware/target/mips/ingenic_jz47xx/pcm-jz4760.c",
    "firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.c",
    "firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c",
    "firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.h",
    "x5-research/x5-control.py",
    "x5-research/BUILD_STATUS.md",
    "AGENTS.md",
    "SUMAR.md",
    "X5_PROJECT.md",
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [
    "x5-research/test_pll172_diag.py",
    "x5-research/test_pll172_diag_model.py",
    "x5-research/test_v130_dev_compiled.py"
  ],
  "commandsRun": [
    {
      "command": "Read plan.md and progress.md",
      "result": "failed",
      "summary": "Both requested repository-root files are absent (ENOENT)."
    },
    {
      "command": "python3 x5-research/test_pll172_diag_model.py && python3 x5-research/test_pll172_diag.py .",
      "result": "passed",
      "summary": "Printed PLL172_DIAGNOSTIC_MODEL_TESTS_OK and PLL172_DIAGNOSTIC_TESTS_OK; review found the model coverage/allowlist defects described above."
    },
    {
      "command": "PATH=/opt/rockbox-toolchain/bin:$PATH python3 x5-research/test_v130_dev_compiled.py --source . --build-dir build/usb-mode-selector-v130",
      "result": "passed",
      "summary": "Printed V130_COMPILED_DEV_SERIAL_ONLY_OK."
    },
    {
      "command": "make -C build/usb-mode-selector-v130 -q",
      "result": "passed",
      "summary": "Returned 0; current build targets are newer than their dependencies."
    },
    {
      "command": "mipsel-elf-objdump/readelf/nm inspection of current v130 object and ELF",
      "result": "passed",
      "summary": "Verified worker MMIO/call allowlist, entry 0x80004000, MIPS soft-float ABI, no undefined symbols, and no NAND/flash mutation symbol match."
    },
    {
      "command": "python3 x5-research/verify-port.py --help; search build/**/bootloader.elf",
      "result": "not-run",
      "summary": "Verifier interface was inspected, but no bootloader.elf exists under build/, so a current full verifier run was not possible."
    },
    {
      "command": "git diff --check on reviewed tracked files; git diff --cached --name-only",
      "result": "passed",
      "summary": "No selected whitespace errors and no staged files."
    },
    {
      "command": "Hardware/USB/card/NAND operations",
      "result": "not-run",
      "summary": "Prohibited by the read-only review task."
    }
  ],
  "validationOutput": [
    "Clean final offline build: GO; packaging the current snapshot as hardware-ready: NO-GO.",
    "One RAM-only Dev probe: NO-GO until lifecycle/test corrections, clean build, full verifier, immutable packaging, and final independent GO.",
    "Current tests print PLL172_DIAGNOSTIC_MODEL_TESTS_OK, PLL172_DIAGNOSTIC_TESTS_OK, and V130_COMPILED_DEV_SERIAL_ONLY_OK.",
    "Current ELF entry is 0x80004000, ABI is soft-float, undefined-symbol list is empty, and make -q returns 0.",
    "Current rockbox.x5 SHA-256 is 9840948fb07a6b98038a885ac38fd9a53ce19716a214a4c03d53947635457163."
  ],
  "residualRisks": [
    "UDC reset after the sole worker precondition check but before first probe MMIO is not rechecked and can violate the claimed zero-write abort.",
    "The behavioral model omits second-sample/programming mismatch faults and checks the write allowlist against an unexecuted model with an empty log.",
    "Current build log is not clean, full verifier was not rerun, and no immutable v130 artifact exists.",
    "A CPPCR1 or CPCCR.CE MMIO transaction may hard-stall before software timeout; physical ROM recovery remains necessary.",
    "Even a PASS would not qualify 192-kHz USB/audio or any downstream divider/BCLK/AIC/DMA behavior."
  ],
  "noStagedFiles": true,
  "diffSummary": "v130 is target-gated Serial-only Dev and adds a delayed one-shot PLL172 worker, lifecycle reservation/guards, reset-generation checks, exact rollback/fail-silent containment, a 256-byte retained record and host attestation, plus structural/model/compiled-profile tests. This rereview made no source or hardware changes; only the mandated review report was written.",
  "reviewFindings": [
    "correct: pll172-diag-fiio-x5.c:600-628 and pcm-jz4760.c:62-72,193-230 - reservation precedes preconditions and blocks new frequency/DMA/direct starts.",
    "correct: pll172-diag-fiio-x5.c:338-373,438-475 - I2S source detachment preserves divisors; rollback sanitizes only PLL1S|LOCK; full fail-silent is centralized.",
    "blocker: pll172-diag-fiio-x5.c:424-446 - UDC reset can occur after the sole generation check and before first mutating MMIO.",
    "blocker: test_pll172_diag_model.py:46-60,191-200 - no second-high/programming mismatch injection and write-allowlist assertion is vacuous because it checks an unexecuted model.",
    "note: x5-control.py:69-103 - checksum attestation works, but status sequence/error are parsed without comparison to record words 2/7."
  ],
  "manualNotes": "No hardware was accessed. Intercom was unavailable by runtime configuration."
}
```
