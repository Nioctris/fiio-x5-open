# v131 pre-package oracle audit

## Inherited decisions

- v130 is exhausted/inconclusive and must not be relaunched. v131 is only a retained-record parser/transport self-test; it must not execute the PLL172 worker.
- The authorized run remains RAM-only, Dev `0525:a4aa`, USB Serial only, both cards absent, no NAND operation, with parked and byte-compared recovery.
- No ARM/GO, UAC/HID/MSC, `fast-on`, `sdprobe`, playback, storage, or filesystem command is authorized.
- “No PLL hardware path” means no **v131 diagnostic** PLL worker/MMIO path. The inherited full-firmware local-audio implementation was not selected for removal.

## Diagnosis

### Source and current ELF gates that pass

- **Root cause is correct:** `firmware/libc/sscanf.c:173-252` supports `%x`, `%d`, `%n`, `%lx`, `%ld`, and `%s`, but not v130's `%u` or `%c`. `debug-fiio_x5.c:1289-1296` now calls the manual parser instead of `sscanf("%u %u%c")`.
- **Parsing is strict and overflow-safe:** `pll172-record-parse.h:10-42` requires exactly two unsigned decimal fields, literal space separation, no sign/tab/trailing byte, and checks `value > (UINT_MAX - digit) / 10` before arithmetic. The command layer requires `1 <= count <= 8`; `pll172-diag-fiio-x5.c:838-858` uses `offset > total || count > total - offset`, avoiding addition wrap. The executable parser test passed malformed and `UINT_MAX+1` cases against the current ELF.
- **All 63 record words are supported:** the record is exactly 63 `uint32_t` words. Selftest at `pll172-diag-fiio-x5.c:715-737` makes one terminal REFUSED/error-STATE record with magic/version/sequence, equal generations, phase complement, token, and checksum-last commit. Independent mocked end-to-end host retrieval passed chunks `(0,8)` through `(48,8)` and `(56,7)`, saved 252 bytes, and correctly reported `accepting=0`. Actual maximum command including newline is 16 bytes versus the 32-byte command buffer; maximum reply is 90 bytes versus 448.
- **ARM/GO cannot reach the worker:** current `build/usb-mode-selector-v131-final/rockbox.elf` disassembly shows ARM writes token 0/error `0x100` and returns false; GO writes error `0x100` and returns false. The USB-reset hook is only `jr ra; nop`.
- **Diagnostic hardware path is absent:** current ELF/nm excludes `pll172_probe_run`, `pll172_worker`, `pll172_wait_lock`, `pll172_restore_modified_state`, `pll172_fail_silent`, `pll172_ensure_worker`, and now also `pll172_mutation_started`. `build/usb-mode-selector-v131-final/pll172-symbols.txt` contains only checksum, terminal/status/record/selftest/refusal state.
- **Serial-only Dev is compiled:** `firmware/usb.c:283-304` forces Debug and enables `(MSC=0, HID=0, Audio=0, Serial= <SERIAL>
- **NAND contract remains:** `CONFIG_STORAGE` is SD, not NAND; current ELF has no NAND write/erase mutation symbol and no undefined symbol. The run must still physically omit cards and avoid every storage command.
- **Freshness now passes:** source mtime `12:31:14` precedes object/ELF `12:31:42`, and `make -C build/usb-mode-selector-v131-final -q` returns 0.

## Drift / contradiction check

### Packaging blocker — ZIP and verifier evidence were not regenerated after the cleanup rebuild

The current raw image changed after `pll172_mutation_started` was preprocessor-elided:

- current `rockbox.x5`: SHA-256 `98257e21d78ca631d78846ffe07a7bbd88bc184bd1d0438e88c19f29cafafe48`, mtime `12:31:42`;
- ZIP-embedded `.rockbox/rockbox.x5`: SHA-256 `5d296ec4db5b478e5ebca512510adb5fd99e598eccfffc97b5ce5c1014937e53`, ZIP mtime `12:28:31`.

`cmp` fails at byte 1345. The existing `verify-port.log` also predates the cleanup and explicitly attests the old embedded hash `5d296e...`; it therefore does not attest the current ELF/image and its ZIP-equality gate would fail now. `build.log`, focused-test logs, and ZIP likewise predate the incremental rebuild, although the focused tests were rerun independently by this audit and passed.

Default `make -q == 0` does not cover the separate ZIP target, so it does not close this contradiction.

### Wording boundary, not a diagnostic blocker

The full ELF still contains generic local-audio `pll1_init`, `pll1_init_bounded`, and `pll1_disable`. They are not reachable from ARM/GO or enabled USB drivers, but a literal claim that the entire full-firmware ELF contains no PLL-capable code is false. Attest only that **the v131 diagnostic PLL worker/MMIO path is absent**, and preserve the no-card/no-playback run contract.

## Recommendation

- **Packaging status: NO-GO on the current directory.** Regenerate `rockbox.zip` from the current `98257e...` image, rerun the full verifier against the current source/build/ZIP, and capture current build/test/symbol evidence. Require ZIP/image equality and `make -q == 0` afterward. No source redesign is indicated.
- **Hardware-run status: NO-GO until the corrected current image is immutably packaged and its verifier/equality evidence passes.** Once closed, one record-only RAM run is GO: no cards; exact recovery precheck; full image upload/readback; confirm Dev `0525:a4aa`; issue `pll172-selftest` once; retrieve with `pll172-record` (not `pll172-require-pass`); expect terminal REFUSED/error `0x100`, 252 bytes, valid checksum, and `accepting=0`; issue no ARM/GO or unrelated command; recover immediately and compare all 12,692 hwstub bytes.

## Risks

- The synthetic record deliberately cannot pass PLL acceptance; `pll172-require-pass` would fail by design.
- Unrelated hazardous Dev commands remain exposed. Safety depends on the narrow command list.
- Generic local-audio PLL code remains linked; do not overstate the nm audit.
- Runtime coordination tooling requested for this child (`intercom`/`contact_supervisor`) is unavailable due configuration. No coordination-tool success is claimed.

## Need from main agent

No design decision. Regenerate and reverify the final package before authorizing hardware.

## Suggested execution prompt

A narrow packaging handoff is warranted:

> Without changing source or touching hardware, regenerate `rockbox.zip` from the current v131-final image, rerun parser and compiled Serial-only tests plus the full verifier, refresh symbol/hash/build evidence, prove current standalone/bin/ZIP-embedded image equality and `make -q == 0`, then package immutably. Do not authorize hardware until those exact-current gates pass.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete file/line findings cover parser safety, 63-word retrieval, ARM/GO refusal, linked-symbol/USB/NAND gates, and the exact stale-ZIP packaging blocker."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "python3 x5-research/test_pll172_record_parser.py --source . --build-dir build/usb-mode-selector-v131-final",
      "result": "passed",
      "summary": "PLL172_RECORD_PARSER_TESTS_OK against current ELF."
    },
    {
      "command": "python3 x5-research/test_v130_dev_compiled.py --source . --build-dir build/usb-mode-selector-v131-final",
      "result": "passed",
      "summary": "V130_COMPILED_DEV_SERIAL_ONLY_OK against current objects."
    },
    {
      "command": "mocked x5-control.py read_pll172_record over a checksum-valid 63-word synthetic REFUSED record",
      "result": "passed",
      "summary": "Retrieved all eight chunks, saved 252 bytes, and returned accepting=0."
    },
    {
      "command": "mipsel-elf-nm/objdump on build/usb-mode-selector-v131-final/rockbox.elf",
      "result": "passed",
      "summary": "ARM/GO are refusal stubs; reset hook is no-op; mutation_started and every diagnostic worker/hardware symbol are absent."
    },
    {
      "command": "make -C build/usb-mode-selector-v131-final -q",
      "result": "passed",
      "summary": "Returned 0 after the cleanup rebuild."
    },
    {
      "command": "cmp current rockbox.x5 with ZIP-embedded .rockbox/rockbox.x5",
      "result": "failed",
      "summary": "Current 98257e... image differs from stale ZIP-embedded 5d296e... image at byte 1345."
    }
  ],
  "validationOutput": [
    "PLL172_RECORD_PARSER_TESTS_OK",
    "V130_COMPILED_DEV_SERIAL_ONLY_OK",
    "SYNTHETIC_63_WORD_E2E_OK",
    "NO_DIAGNOSTIC_HARDWARE_SYMBOLS",
    "NO_NAND_MUTATION_SYMBOLS",
    "make-q passed",
    "ZIP/image equality failed"
  ],
  "residualRisks": [
    "ZIP and full-verifier evidence predate the current cleanup image and must be regenerated.",
    "Generic local-audio PLL symbols remain linked but are outside the v131 diagnostic route.",
    "Unrelated risky Dev commands must remain procedurally excluded."
  ],
  "noStagedFiles": true,
  "diffSummary": "Read-only audit; no project source/build was modified by this reviewer. Only this required report was updated.",
  "reviewFindings": [
    "blocker: build/usb-mode-selector-v131-final/rockbox.zip - embedded image is stale (5d296e...) versus current standalone image (98257e...); existing verify-port.log attests the old ZIP",
    "pass: pll172-record-parse.h:10-42 and debug-fiio_x5.c:1289-1296 - strict overflow-safe manual parsing replaces unsupported sscanf %u/%c",
    "pass: pll172-diag-fiio-x5.c:715-737,838-858 and x5-control.py:95-146 - coherent synthetic terminal record supports all 63 words/eight chunks",
    "pass: current rockbox.elf - ARM/GO refuse and mutation_started plus all v131 diagnostic PLL hardware symbols are absent",
    "pass: firmware/usb.c:283-304 - compiled USB profile is Serial-only Dev 0525:a4aa with MSC/HID/Audio/Charge disabled",
    "caution: current rockbox.elf - generic local-audio PLL symbols remain; only diagnostic-path absence is attested"
  ],
  "manualNotes": "Packaging and hardware run remain NO-GO until current ZIP equality and current full verifier pass; after that, one narrowly bounded record-only RAM run is GO."
}
```
