## Review

### Verdict

- **GO for immutable v130 packaging from the exact current source and `build/usb-mode-selector-v130-release/`.** No exact source, object, ABI, symbol, ZIP, verifier, or test blocker was found.
- This is a packaging GO only. It does **not** authorize hardware until the newly created immutable artifact, README, hashes, test contract, and synchronized status documents receive their separately required packaged-artifact review.

### Correct

- The saved-IRQ fix is present and compiled correctly. The final pre-mutation check passes the saved `irq_flags` to `pll172_preconditions()` while live IE is deliberately masked, then sets `pll172_mutation_started` and performs both mute writes before IRQ restore (`firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c:508-529`). The object preserves the returned pre-mask CP0 Status and passes it as argument at `build/usb-mode-selector-v130-release/pll172-diag.dis:724-755`; the model also rejects saved-IE-off with zero writes (`x5-research/test_pll172_diag_model.py:66-89,213-217`).
- Reset/fail-silent ordering is coherent. `udc_reset()` increments generation before calling the diagnostic hook (`firmware/target/mips/ingenic_jz47xx/usb-jz4760.c:1178-1183`). Before mutation the hook writes nothing; afterward it immediately applies both mute latches, AIC replay/TX-request gating, stopped BCLK, EXCLK selection and CE (`pll172-diag-fiio-x5.c:370-387`).
- A post-rollback generation/readiness check precedes every restore/unmute operation, and the check plus restoration remains IRQ-masked (`pll172-diag-fiio-x5.c:587-621`). The disassembly preserves this ordering: IRQ save and generation/readiness calls precede both restore calls at `pll172-diag.dis:978-1039`.
- Final evidence publication is IRQ-atomic: the after snapshot, generation comparison, optional lifecycle-failure/fail-silent recapture, terminal phase, complement and checksum are committed before IRQ restore (`pll172-diag-fiio-x5.c:649-664`). Every terminal status carries live generation (`:805-834`).
- Host attestation obtains two byte-identical terminal statuses around all eight record chunks, requires exactly 63 words, cross-checks status/header/error/checksum, and compares retained arm/after/live generations before accepting (`x5-research/x5-control.py:67-145`). The explicit `pll172-require-pass` saves evidence first and then raises on non-PASS (`:586-594`); an independent negative harness saved all 252 bytes and returned `REQUIRE_PASS_NEGATIVE_OK` with a nonzero-path exception.
- Model coverage passes and includes zero-write arm/queued/capture/saved-IE refusals, exact nonempty allowlisted write sequences, every quiescence gate, lock programming/second-sample failures, rollback/restore failures, reset before restore, pre-terminal, post-terminal and during host retrieval (`x5-research/test_pll172_diag_model.py:202-334`). Structural and compiled Serial-only tests also pass. Compiled USB startup is exactly `(MSC off, HID off, Audio off, Serial on, Charge off)` under Dev PID `0525:a4aa`.
- Object/disassembly scope matches intent. The worker changes only PA25/PB12 latches, owned AIC gate/BCLK bits, source-only `I2SCDR`, CPCCR CE and target/rollback `CPPCR1`; DMAC addresses in the object are read-only. There is no divider assignment, `AIC_DR`, FIFO, endpoint, stream, or DMA-channel programming call/store. `pll172-diag-fiio-x5.o` SHA-256 is `c0994d39a9014f8be7538dc1aaaa6d0d979313cc536c82df248299f45e4cac1e`.
- Build evidence is clean and current. `make -q` returns 0; source timestamps precede objects/ELF. The clean log contains only six inherited unused-function warnings and no error or v130 warning (`build/usb-mode-selector-v130-release/build.log:141,152-164`). The fresh full verifier ends `PORT VERIFICATION PASSED` (`verify-port.log:137`).
- ELF/package checks pass: entry `0x80004000`, ELF32 little-endian MIPS32/o32 soft-float, empty undefined- and NAND-mutation-symbol lists, `audiobufend=0x81fff000`, and no LOAD overlap with the recovery reservation. `rockbox.bin`, `rockbox.x5`, and ZIP-embedded `.rockbox/rockbox.x5` are identical.

### Blocker

- **None for immutable packaging.**

### Note

- Exact release hashes: ELF `457d82d65b8fc244073726bb7926f9edb3ba885156a85a754469d970f4a128e6`; image `f22d16e024a0598eba88b4eb7560e142d2c8c69921fc2c785830fde66789f2a9`; ZIP `cf11257053c1ff1cd4e04156b802e65e92ad121d9cfcf72f40643d097abc27e5`. Sizes are 1,385,084 / 1,149,896 / 3,063,855 bytes.
- `plan.md` and `progress.md`, explicitly requested as inputs, are absent at repository root (`ENOENT`). The canonical v130 ledger entry, current source, prior review findings, and exact release build were inspected instead.
- Residual hardware risks remain unchanged: a PLL/CE access can hard-stall before software timeout; physical cable presence is not independently observable; and even a PASS qualifies only an unloaded detached-consumer PLL172 excursion—not UAC, 192 kHz, dividers/BCLK, AIC/DAC, DMA, playback, quality, or bit-perfectness.
- No hardware, USB, card, NAND, source, build, or existing artifact operation was performed. The only write was this required review report. Runtime configuration did not provide the requested `intercom` child tool, so no tool-dependent supervisor coordination is claimed.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Current source and compiled objects remain narrowly target-gated to one delayed Serial-only Dev unloaded PLL172 excursion; disassembly shows no UAC/stream/divider/FIFO/endpoint/DMAC mutation path, and all safety/retention changes are within the reviewed envelope."
    },
    {
      "id": "criterion-2",
      "status": "satisfied",
      "evidence": "Independent commands reproduced focused/model/compiled-profile tests, full verifier PASS, make-q currency, object ordering/MMIO review, ELF ABI/symbol/recovery checks, exact hashes and ZIP equality; findings cite current source and disassembly lines."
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
    "x5-research/verify-port.py",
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
      "summary": "Both requested repository-root inputs are absent (ENOENT); canonical ledger/current source/prior reviews were used."
    },
    {
      "command": "PYTHONDONTWRITEBYTECODE=1 python3 x5-research/test_pll172_diag_model.py && python3 x5-research/test_pll172_diag.py . && test_v130_dev_compiled.py --build-dir build/usb-mode-selector-v130-release",
      "result": "passed",
      "summary": "Printed PLL172_DIAGNOSTIC_MODEL_TESTS_OK, PLL172_DIAGNOSTIC_TESTS_OK and V130_COMPILED_DEV_SERIAL_ONLY_OK."
    },
    {
      "command": "PATH=/opt/rockbox-toolchain/bin:$PATH make -C build/usb-mode-selector-v130-release -q",
      "result": "passed",
      "summary": "Build is current relative to exact source."
    },
    {
      "command": "python3 x5-research/verify-port.py --source . --app-build build/usb-mode-selector-v130-release --selector-build build/usb-mode-selector-v130-release --boot-build build/boot-v60 --tool-prefix mipsel-elf-",
      "result": "passed",
      "summary": "Fresh independent run ended PORT VERIFICATION PASSED."
    },
    {
      "command": "cmp/hash ZIP-embedded .rockbox/rockbox.x5, rockbox.x5 and rockbox.bin",
      "result": "passed",
      "summary": "All image bytes are identical; SHA-256 f22d16e024a0598eba88b4eb7560e142d2c8c69921fc2c785830fde66789f2a9."
    },
    {
      "command": "mipsel-elf-readelf/nm/map plus pll172 object disassembly/store/call audit",
      "result": "passed",
      "summary": "Entry 0x80004000, o32/MIPS32 soft-float, no undefined or NAND-mutation symbols, protected recovery layout, saved-IRQ/restore/terminal ordering and MMIO allowlist all pass."
    },
    {
      "command": "Mocked pll172-require-pass against a checksum-valid TARGET_TIMEOUT record",
      "result": "passed",
      "summary": "Saved the complete 252-byte negative record, printed accepting=0, then raised the required non-PASS error."
    },
    {
      "command": "git diff --cached --quiet; targeted git diff --check",
      "result": "passed",
      "summary": "No staged files and no targeted whitespace errors."
    },
    {
      "command": "Hardware/USB/card/NAND operations",
      "result": "not-run",
      "summary": "Explicitly prohibited by the task."
    }
  ],
  "validationOutput": [
    "Immutable packaging verdict: GO; exact blocker list: none.",
    "PORT VERIFICATION PASSED; make -q and all focused/model/compiled-profile tests passed.",
    "ELF/image/ZIP SHA-256: 457d82d6...a128e6 / f22d16e0...9f2a9 / cf112570...c27e5.",
    "Standalone/bin/ZIP image equality passed; undefined-symbols.txt and nand-mutation-symbols.txt are both empty.",
    "Compiled final precondition uses saved pre-mask CP0 Status; restore and terminal publication retain the required IRQ ordering."
  ],
  "residualRisks": [
    "A PLL1 or CPCCR.CE MMIO transaction can still hard-stall before software timeout; physical ROM remains ultimate recovery.",
    "Physical USB cable presence is not independently observable and must remain an operator-controlled condition.",
    "A v130 PASS qualifies only the unloaded detached-consumer PLL172 excursion, not 192-kHz transport or downstream audio behavior.",
    "The newly created immutable artifact still requires README/hash/status synchronization and the separately mandated packaged-artifact review before hardware."
  ],
  "noStagedFiles": true,
  "diffSummary": "v130 adds a target-gated delayed one-shot PLL172 diagnostic, hard-locks runtime to Serial-only Dev, reserves audio/DMA entry points, tracks UDC reset generation with immediate post-mutation fail-silent handling, retains a checksummed 252-byte before/after record, and adds strict host/model/compiled-profile verification. This review changed only its required report.",
  "reviewFindings": [
    "no blockers for immutable packaging from build/usb-mode-selector-v130-release",
    "correct: pll172-diag-fiio-x5.c:508-529 and pll172-diag.dis:724-755 - saved pre-mask CP0 Status qualifies the IRQ-masked final check before first mute",
    "correct: pll172-diag-fiio-x5.c:587-664 - generation/readiness precede restore and final after-snapshot/terminal commit is IRQ-atomic",
    "correct: x5-control.py:67-145,586-594 - two identical status snapshots, retained/live generation and strict require-pass behavior are enforced",
    "correct: verify-port.log:137 and release hashes/ZIP equality - exact final build evidence is coherent"
  ],
  "manualNotes": "No hardware was accessed. plan.md/progress.md were absent. The intercom extension requested by inherited runtime instructions was unavailable by configuration; no coordination success is claimed."
}
```
