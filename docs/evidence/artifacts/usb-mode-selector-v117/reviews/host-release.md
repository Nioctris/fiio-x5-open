## Review

**Verdict: blockers are present. Do not call v117 packaged/released or host-ready yet.** The firmware build is internally consistent and retains the established RAM/recovery safety properties, but the autonomous Windows companion has two correctness failures, the verifier can report green without covering them, and the mandatory artifact/ledger work is absent.

- **Correct:** `x5-research/x5-link.py:120-194` constructs fixed 64-byte, little-endian, RESET/TEXT/STATE/COMMIT transactions and enforces per-field byte limits. The four existing tests pass, as do `self-test`, `py_compile`, and a dry-run packet-length check.
- **Correct:** HID collection selection is defensive: `x5-research/x5-link.py:233-261` prefers Usage Page `0xff31`, probes each candidate with GET_REPORT, validates protocol/version/payload size, and closes failed candidates rather than assuming the first composite HID path is correct.
- **Correct:** Final build outputs are current (`make -q` returned 0). `rockbox.elf` is MIPS32 little-endian, entry `0x80004000`, soft-float, with no undefined or NAND mutation symbols found by an independent scan. Recovery allocation/hash/map and ZIP embedding pass in `build/usb-mode-selector-v117/verify-port.log:75-93`; the embedded image hash is `2624bae2ab476be577a68e6e2973cc150dfa4e51c2fafe16ddf816eacfeaf571`.
- **Correct:** The final incremental link rebuilt both changed USB objects and the image (`build/usb-mode-selector-v117/build-incremental.log:1-9`). The two initial v117 USB warnings shown in the earlier full log were absent from that final incremental build; six known unrelated warnings remain in the original full log.

- **Blocker (high): reconnect does not resend paused/stopped metadata.** `x5-research/x5-link.py:443-461` sends only when the snapshot changes, except for periodic updates while playing. After a successful paused/stopped snapshot, an unplug/mode switch is not detected because no HID operation occurs; after DAC re-enumeration firmware metadata is empty, but an unchanged paused/stopped snapshot makes `should_send` false forever. This contradicts the complete-resend promise in `x5-research/X5_LINK.md:145-146`. Add a bounded connection/status heartbeat or force a complete resend after handle loss/re-enumeration, and test paused and stopped reconnects.

- **Blocker (high): normal GSMTC strings can disable all mirroring instead of being bounded for the wire.** GSMTC title/artist/album/AUMID are copied unchanged at `x5-research/x5-link.py:425-440`; `metadata_reports()` then raises on any UTF-8 field over its limit at `x5-research/x5-link.py:155-161`. The watcher catches the exception, closes HID, and retries the same unsendable snapshot (`x5-research/x5-link.py:462-469`). Demonstrated locally with a 96-byte title and 48-byte source. Keep strict rejection for explicit CLI input if desired, but the autonomous adapter must truncate/normalize by UTF-8 bytes without splitting a code point, and tests must cover ASCII and multibyte boundaries for every field.

- **Blocker (high): packaging and mandatory ledger obligations are not met.** `artifacts/usb-mode-selector-v117/` does not exist, and `x5-research/BUILD_STATUS.md:31-55` stops at v116 even though v117 has been built. This violates the same-turn build ledger rule in `AGENTS.md:158-179`. `X5_LINK.md:3` already labels v117 an offline implementation, so the ledger must record its exact hypothesis, build path, offline result, no-live status, pending Windows/hardware contract, and whether it was packaged. Do not change the current live baseline from v116 unless live evidence supports it.

- **High: the verifier produces a false-green host/GSMTC claim.** `x5-research/verify-port.py:1111-1118` checks three source strings and runs only the small built-in self-test; it never runs `test_x5_link.py`, mocks hidapi, or exercises `watch_windows()`. Nevertheless `build/usb-mode-selector-v117/verify-port.log:111` says autonomous GSMTC sync passed. The acceptance requirement in `x5-research/X5_LINK.md:171-174` is therefore overstated. Make verifier execution of the unit suite mandatory and add mocked HID/GSMTC tests for candidate selection, 63/64-byte GET_REPORT variants, short writes, device semantic errors, reconnect, overlength metadata, timeline conversion, and privacy-safe error logging.

- **Medium: protocol state validation does not match the documented one-of-three contract.** Host code masks arbitrary state bits instead of rejecting them (`x5-research/x5-link.py:184-190`), and firmware likewise accepts combinations or zero (`firmware/usbstack/usb_hid.c:285-299`), while `x5-research/X5_LINK.md:83-86` specifies Playing `1`, Paused `2`, or Stopped `4`. Existing tests cover only Playing (`x5-research/test_x5_link.py:22-46`). Validate exactly one legal state on both sides or explicitly document combinations/zero.

- **Medium: NAND verifier coverage is narrower than the project safety rule.** `x5-research/verify-port.py:875-877` and `:949-952` search write/erase naming but omit `program` and generic `flash` mutation names required by `AGENTS.md:31-35`. The current v117 ELF independently showed no such symbols and its map does not pull in `ata-nand-jz4760.o`, so this is not evidence of a current NAND path; it is a future false-negative risk that should be closed before relying on the verifier as a release gate.

- **Note:** Native Windows/hidapi/GSMTC behavior remains untested, as correctly stated by `x5-research/X5_LINK.md:3,176-185`. Dependency documentation is not reproducible: `X5_LINK.md:109-110,138-140` names packages but gives no exact installation command, tested versions, supported Python architecture/version, or requirements/lock file.
- **Note:** The requested `<LOCAL_PATH>` and `<LOCAL_PATH>` do not exist. Unrelated prior subagent files under `<REDACTED_RESEARCH_RECORD> were not treated as authoritative task inputs.
- **Note:** The runtime reported the requested `intercom` extension unavailable. No tool-dependent supervisor coordination was claimed or performed.

## Packaging checklist

### Already evidenced

- [x] Final build dependency state is current (`make -q` = 0).
- [x] ELF entry `0x80004000`, MIPS little-endian soft-float, no undefined symbols.
- [x] Independent current-image scan found no NAND write/erase/program/flash symbol; no NAND object is present in the final map.
- [x] Protected recovery interval/hash checks pass; `fiiox5_return_to_hwstub` is linked.
- [x] `rockbox.zip` is structurally valid, includes the codec set, and embeds the exact `rockbox.x5`.
- [x] Host self-test, four current unit tests, Python compilation, and dry-run packet generation pass.
- [x] Current hashes recorded for review: ELF `d3bcf8b3429a4c7f61e5fcfc5c13ba40e8109b6093be7c9059d60787f6963b8b`; X5 `2624bae2ab476be577a68e6e2973cc150dfa4e51c2fafe16ddf816eacfeaf571`; ZIP `9d2ee138f2e8301d036251644937a4505a8dbb4eeb6e1c4c92cf2da2a10c3776`.

### Required before packaging/release

- [ ] Fix paused/stopped reconnect/resend and overlength GSMTC normalization.
- [ ] Enforce or document the state-bit contract.
- [ ] Expand `test_x5_link.py` with mocked hidapi/GSMTC and malformed/boundary vectors; make `verify-port.py` run it.
- [ ] Harden verifier mutation-symbol matching to include program/flash naming and retain map/object checks.
- [ ] Validate native Windows with the exact intended Python + hidapi + `winsdk`/`winrt` packages; record versions, architecture, install commands, enumeration output, and both 63/64-byte backend behavior.
- [ ] Re-run a final build/verifier after fixes; retain full and incremental logs with warning disposition and the exact verifier command/build inputs.
- [ ] Create a new immutable `artifacts/usb-mode-selector-v117/` containing at least `rockbox.elf`, `rockbox.x5`, `rockbox.zip`, README, `SHA256SUMS`, configure/build/incremental/zip/verifier/test logs, exact source delta, `x5-link.py`, `test_x5_link.py`, `X5_LINK.md`, and a dependency manifest.
- [ ] Ensure the source delta actually captures the host files: all four reviewed `x5-research` files are excluded by `.git/info/exclude`, so an ordinary `git diff` patch will silently omit them. Copy/hash them explicitly or generate an auditable no-index delta.
- [ ] README must say **offline-only, not launched, Windows/hardware pending**, document fresh PID `0525:a4b0`, expected composite topology, host privacy behavior, no-NAND/RAM-only restriction, and the exact live/recovery contract.
- [ ] Add v117 to `x5-research/BUILD_STATUS.md` with build/artifact status and pending live result; update artifact inventory. Update `AGENTS.md`/`SUMAR.md` only without displacing v116 as the latest live baseline until v117 is actually validated.
- [ ] Before any later launch: full ROM/self-test, park and hash the audited recovery stub, upload/read-compare the full image, run only RAM, verify Audio+Consumer+vendor HID, metadata boundaries/reconnect/malformed rejection, 44.1/48 kHz, local-vs-host volume isolation, and full post-recovery stub hash. NAND remains untouched.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete blocker/high/medium findings cite x5-research/x5-link.py, test_x5_link.py, verify-port.py, X5_LINK.md, firmware protocol code, build logs, AGENTS.md, and BUILD_STATUS.md; residual risks and a packaging checklist are included."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "python3 x5-research/x5-link.py self-test && python3 x5-research/test_x5_link.py",
      "result": "passed",
      "summary": "Self-test passed; all 4 existing unit tests passed."
    },
    {
      "command": "python3 -m py_compile x5-research/x5-link.py x5-research/test_x5_link.py x5-research/verify-port.py",
      "result": "passed",
      "summary": "All reviewed Python files compile."
    },
    {
      "command": "snapshot --dry-run plus 64-byte packet assertions",
      "result": "passed",
      "summary": "Generated 6 reports; every decoded report was exactly 64 bytes."
    },
    {
      "command": "make -C build/usb-mode-selector-v117 -q",
      "result": "passed",
      "summary": "Return code 0: build outputs are up to date."
    },
    {
      "command": "readelf/nm/map/ZIP/hash inspection of build/usb-mode-selector-v117",
      "result": "passed",
      "summary": "Entry 0x80004000, soft-float, no undefined or NAND mutation symbols, protected recovery symbols present, ZIP valid and embedded image exact."
    },
    {
      "command": "native Windows hidapi/GSMTC and hardware validation",
      "result": "not-run",
      "summary": "No Windows runtime/device launch was authorized or available; documentation also marks these pending."
    }
  ],
  "validationOutput": [
    "X5_LINK_SELF_TEST_OK reports=9 report_size=64",
    "Ran 4 tests: OK",
    "DRY_RUN_OK 6",
    "make_q_rc=0",
    "rockbox.x5 SHA-256 2624bae2ab476be577a68e6e2973cc150dfa4e51c2fafe16ddf816eacfeaf571",
    "PORT VERIFICATION PASSED in existing log, but its autonomous GSMTC claim is a demonstrated false-green gate"
  ],
  "residualRisks": [
    "Native Windows hidapi collection/report-length behavior and GSMTC projection compatibility remain unvalidated.",
    "No hardware enumeration, audio, controls, malformed-report, or full-stub recovery run exists for v117.",
    "Required root plan.md and progress.md were absent.",
    "Runtime intercom extension was unavailable, so no supervisor bridge operation was performed."
  ],
  "noStagedFiles": true,
  "diffSummary": "Read-only review; no project/source file changed. Added only this review artifact.",
  "reviewFindings": [
    "blocker: x5-research/x5-link.py:443-469 - unchanged paused/stopped metadata is never resent after DAC re-enumeration",
    "blocker: x5-research/x5-link.py:155-161,425-469 - overlength GSMTC metadata causes an endless reject/reopen loop instead of bounded normalization",
    "blocker: artifacts/usb-mode-selector-v117 and x5-research/BUILD_STATUS.md:31-55 - release artifact is absent and mandatory build ledger stops at v116",
    "high: x5-research/verify-port.py:1111-1118 - verifier claims autonomous GSMTC support from source strings/self-test and does not run the unit suite or watcher tests",
    "medium: firmware/usbstack/usb_hid.c:285-299 - zero/combined state flags are accepted despite the documented one-of-three contract",
    "medium: x5-research/verify-port.py:875-877,949-952 - NAND mutation regex omits program/flash naming; current image independently scanned clean"
  ],
  "manualNotes": "Blockers are present; v117 should remain an offline, unlaunched candidate until corrected, repackaged, ledgered, and validated on native Windows and RAM-only hardware."
}
```
