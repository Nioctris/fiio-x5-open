# v130 independent packaged-artifact / hardware authorization audit

## Inherited decisions

- v128 and v129 are rejected and must not be relaunched.
- v130 is one RAM-only discriminator only: Serial-only Dev `0525:a4aa`, one delayed unloaded transition to raw PLL1 tuple `0x560e0080` and exact rollback.
- UAC/192-kHz advertisement or streaming, divider-value changes, BCLK/replay start, FIFO, endpoint, DMA, storage, card and NAND operations are outside the contract.
- PA25/PB12 mute, AIC replay/TX-request gating, BCLK stop and source-only EXCLK detachment are inherited safety scaffolding, not a second experiment.
- Only strict attested `PASS` can qualify the unloaded PLL172 excursion. It cannot qualify 192-kHz USB/audio or any downstream divider/BCLK/AIC/DAC/DMA behavior.
- The artifact and all previous versioned build/artifact baselines are immutable by project policy.

## Diagnosis

### Explicit verdict

**CONDITIONAL GO for exactly one RAM-only v130 run of the exact bytes below.**

This is not authorization for v128/v129, a second v130 launch, 192-kHz streaming, another clock tuple, playback, or broader PLL work. The procedural pre-run conditions below are mandatory. No hardware was accessed by this audit.

### Exact-byte and evidence-chain findings

- **No binary blocker:** all 39 paths named by `artifacts/usb-mode-selector-v130/SHA256SUMS` recomputed successfully. `FILES.txt` names those same 39 payload/evidence paths; the only additional files are the expected control manifests `FILES.txt` and `SHA256SUMS` themselves.
- **No byte drift:** artifact ELF/image/ZIP are byte-identical to `build/usb-mode-selector-v130-package/`. ZIP integrity passes and `.rockbox/rockbox.x5` is byte-identical to the standalone image.
- **Authorized payload:** `artifacts/usb-mode-selector-v130/rockbox.x5`, 1,150,024 bytes, SHA-256 `34f1841e1bd03ccfdf7eb7d01d9ad605cbd65df2771788cbc6b9226e94fd22d0`.
- **Companion hashes:** ELF `ba6ded1040e22ea033e6cd8633715600c7e859b3ec049d9ddf2efffa0221f86e`; ZIP `72692339009ef0f04e07eb13c56c0d467a7b73560a5d2d09389df378191e9bfa` (`artifacts/usb-mode-selector-v130/README.md`, `final-hashes.txt`, and `SHA256SUMS`).
- **Source provenance is reproducible:** repository HEAD is exact base `c35271a3f060dc16e63786d5cf34510774910e39`; reverse application of `source-working-tree.patch` matches the current tracked tree; every artifact `source-current/` file is byte-identical to its working-tree counterpart. The four packaged review copies match `x5-research/v130-analysis/` exactly.
- **Dependencies are present and version-matched:** GCC 9.5.0, binutils 2.38, GNU Make 4.3, Python 3.12.3, pyusb 1.2.1, `usbipd-win`, `build/boot-v60/bootloader.elf`, `x5_session.py`, and `x5-control.py`. `make -q` reports the exact package build current.
- **Fresh independent verification passes:** PLL172 model and structural tests, S24/direct-lifecycle/microframe/prebuffer/X5-Link regressions, compiled v130 Serial-only policy, compiled UAC2 regression, and the full verifier all pass; the verifier ends `PORT VERIFICATION PASSED` and identifies the exact image hash above.
- **ELF/safety evidence is coherent:** entry `0x80004000`, ELF32 little-endian MIPS32/o32 soft-float, `audiobufend=0x81fff000`, empty undefined-symbol and NAND-mutation reports, no build errors, and only six inherited non-v130 unused-function warnings.
- **Recovery dependency is available:** `x5-research/build/hwstub.bin` is exactly 12,692 bytes with SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`, matching the accepted pre/post recovery corpus and v128/v129 physical-ROM recoveries.
- **Final safety closure is present in approved bytes:** `artifacts/usb-mode-selector-v130/source-current/firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c:546-569` makes generation/readiness through target CPPCR1+CE one IRQ-masked edge. Mismatch fails silent and returns before target. The retained model includes the exact `before_target` reset case with no `CPPCR1_TARGET`.
- **Strict host acceptance is real:** `artifacts/usb-mode-selector-v130/source-current/x5-research/x5-control.py:67-145` requires two identical terminal statuses, exactly 63 words/252 bytes, header/status/checksum coherence, unchanged reset generation, exact target/rollback qualification and restoration invariants. `pll172-require-pass` saves negative evidence before returning nonzero.

## Drift / contradiction check

1. **Medium — canonical summary pointer is stale.** `x5-research/BUILD_STATUS.md:22` and the v130 ledger section correctly say v130 is immutably packaged and pending this review, while `AGENTS.md:175-180`, `SUMAR.md:371-376`, `X5_PROJECT.md:90-95`, and the artifact README agree. But `x5-research/BUILD_STATUS.md:25` still says `Current artifact | artifacts/usb-mode-selector-v129/`. The live execution/recovery rows may correctly remain v129; only the current artifact pointer must become v130. This audit was read-only and did not correct it.

2. **Medium — the literal run sequence needs a bounded terminal wait.** The worker deliberately sleeps `HZ/2` before MMIO (`pll172-diag-fiio-x5.c:37,687-690`), but README step 6 says to run `pll172-require-pass` “immediately.” `x5-control.py:67` samples status once and rejects `PLL172 BUSY`; it does not poll. Running it too soon can waste the sole run without retrieving evidence. Before hardware, define a bounded host wait/status check: after the single `QUEUED` reply, wait at least two seconds, then issue a bounded `pll172-status`; only after `PLL172 TERMINAL` run `pll172-require-pass` once. A still-BUSY result after the bounded window is non-accepting and ends the run without another GO.

3. **Low — recovery wording is explicit only for PASS.** README step 8 requires immediate controlled recovery on strict PASS, but every CDC-surviving terminal result should end the same way. Extend the operator contract, without changing bytes: after PASS, clean TARGET_TIMEOUT, PASS_AMBIGUOUS, REFUSED, or any other terminal state, request `hwstub` once and compare all 12,692 bytes. If CDC is lost, use physical ROM recovery once. Never relaunch v130.

No source/binary safety assumption quietly changed. The earlier packaging NO-GO reviews are retained as chronological evidence; the two final reviews explicitly close the pre-target race and approve the final `34f1841e...22d0` bytes.

## Recommendation

Authorize the one run only after the following pre-run conditions are acknowledged:

1. Reconcile `x5-research/BUILD_STATUS.md:25` to `artifacts/usb-mode-selector-v130/` while retaining v129 as the latest live execution/recovery outcome. Do not modify the immutable artifact.
2. Use only the exact 1,150,024-byte payload/hash above; re-run `sha256sum -c` and full-byte RAM readback before the jump to `0x80004000`.
3. Confirm the only X5 identity is safe `fee1:dead`; compare all 12,692 parked recovery bytes to the audited hash. Confirm the physical-ROM recovery gesture/validated DDR-hwstub path is immediately available.
4. Keep TF1 external, outputs disconnected, and the USB cable physically untouched. Do not use `fast-on`, `sdprobe`, Files, DAC, playback, GPIO probes, a signal generator, another tuple, or any card/NAND operation.
5. Require live Dev `0525:a4aa` with CDC Serial only and healthy baseline ping/UI/buttons/LCD before arming. Any descriptor deviation, reset, identity loss, sound, refusal, or anomaly aborts with no GO retry.
6. Issue `pll172-arm` once, preserve its token/status, then `pll172-go TOKEN` once and require the exact `QUEUED` reply.
7. Wait at least two seconds; use a host-bounded `pll172-status`. Only a terminal status permits one `pll172-require-pass` record retrieval. Save raw command output, the 252-byte record, SHA-256, and output from the packaged `decode-pll172-record.py`. `accepting=1` is the only positive result.
8. Recover after every surviving terminal outcome, not only PASS: request `hwstub` once and compare all 12,692 bytes. On CDC loss/hard stall, perform one physical-ROM recovery and exact stub verification. Never relaunch v130.

This is the best move because the discriminator is materially narrower than the two rejected streaming candidates, isolates the remaining clock-transition hypothesis, preserves a proven RAM-only recovery path, and has no remaining binary/source blocker. The nonzero residual risk is justified only for this single bounded diagnostic.

## Stop / accept / recovery criteria

- **Accept discriminator only:** strict `PASS`, `accepting=1`, valid 252-byte record/checksum, unchanged generations, exact target and rollback qualification/restoration, continuously responsive Dev/UI, followed by exact controlled recovery.
- **Clean negative:** `TARGET_TIMEOUT` with attested exact rollback/restoration. End PLL172/192 pursuit, recover, no retry.
- **Inconclusive:** `PASS_AMBIGUOUS`, missing/torn evidence, or missing retained RAM after physical reset. Recover and do not retry.
- **Reject v130 / end line:** rollback timeout, lifecycle/reset failure, quiescence or restoration mismatch, invalid record, sound, UI/CDC/identity loss, hard stall, or physical-ROM requirement. Recover once; no second v130 launch.
- **Never broaden a PASS:** it says nothing about 192-kHz transport, div2/BCLK, AIC/DAC, DMA, playback, audio quality, or low-bit correctness.

## Risks

- **Residual hardware risk:** CPPCR1 or CPCCR.CE MMIO itself may hard-stall the CPU/interconnect before software polling or tick bounds execute. This is the principal remaining risk and may require physical ROM recovery.
- The post-mutation UDC-reset fail-silent path is statically reviewed but not live-qualified.
- X5 has no independent physical VBUS sensing in this path; cable stability is an operator condition, not target evidence.
- PA25 historically had latch-high/pad-low behavior, so analog mute effectiveness is not independently proven; digital AIC/BCLK/source gates reduce but do not eliminate uncertainty.
- Retained SDRAM evidence may not survive physical recovery; absence of evidence after a stall is inconclusive.
- The stale BUILD_STATUS pointer and README timing/recovery wording are procedural issues, not payload-byte defects, but must be resolved as run conditions to avoid launching or classifying the wrong thing.

## Need from main agent

Acknowledge the three procedural corrections above before treating this as executable hardware GO. No source or binary decision is required.

## Suggested execution prompt

No worker implementation handoff is warranted. This is a parent/operator-controlled, one-shot hardware run after the preconditions are incorporated into the run sheet.

Runtime coordination note: the requested `intercom`/`contact_supervisor` bridge is unavailable in this child runtime configuration. No coordination-dependent success is claimed.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete severity-ranked findings cite artifacts/usb-mode-selector-v130 manifests, exact hashes/bytes, source/disassembly/host evidence, x5-research/BUILD_STATUS.md:25, and the README terminal-wait/recovery contract gaps; residual risks and a conditional one-run GO are explicit."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>",
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "sha256sum -c artifacts/usb-mode-selector-v130/SHA256SUMS; manifest comparison; artifact/build cmp; unzip -t and embedded-image cmp",
      "result": "passed",
      "summary": "All 39 attested files passed; artifact ELF/image/ZIP match the package build; ZIP is valid and embeds the exact image."
    },
    {
      "command": "source-current/current-tree cmp; git apply --check --reverse source-working-tree.patch; packaged/canonical review cmp",
      "result": "passed",
      "summary": "Source snapshots match current files, the patch reverses cleanly against exact base HEAD, and all four packaged review copies match canonical analysis."
    },
    {
      "command": "make -C build/usb-mode-selector-v130-package -q; dependency/tool version checks",
      "result": "passed",
      "summary": "Exact package build is current; required toolchain, pyusb, usbipd, boot verifier input, host tools and audited recovery bytes are present."
    },
    {
      "command": "PLL172 model/structural, S24, direct-lifecycle, microframe, prebuffer, X5-Link, compiled-v130 and compiled-UAC2 tests",
      "result": "passed",
      "summary": "All focused regressions passed, including V130_COMPILED_DEV_SERIAL_ONLY_OK."
    },
    {
      "command": "python3 x5-research/verify-port.py --source . --app-build build/usb-mode-selector-v130-package --selector-build build/usb-mode-selector-v130-package --boot-build build/boot-v60 --tool-prefix mipsel-elf-",
      "result": "passed",
      "summary": "Fresh independent run ended PORT VERIFICATION PASSED and verified embedded image SHA-256 34f1841e...fd22d0."
    },
    {
      "command": "python3 x5-research/test_usb_audio_s24.py . (initial guessed invocation in a combined test command)",
      "result": "failed",
      "summary": "The script requires --source; corrected invocation with --source . passed. No project file changed."
    },
    {
      "command": "git diff --cached --quiet",
      "result": "passed",
      "summary": "No staged files."
    },
    {
      "command": "Hardware/USB/card/NAND operations",
      "result": "not-run",
      "summary": "Explicitly prohibited by the read-only audit."
    }
  ],
  "validationOutput": [
    "Conditional hardware verdict: GO for exactly one RAM-only v130 run after stated preconditions.",
    "rockbox.x5: 1,150,024 bytes; SHA-256 34f1841e1bd03ccfdf7eb7d01d9ad605cbd65df2771788cbc6b9226e94fd22d0.",
    "All 39 SHA256SUMS entries passed; package and ZIP bytes match; PORT VERIFICATION PASSED.",
    "Compiled runtime policy is Dev 0525:a4aa Serial-only; final generation/readiness-to-target edge is IRQ-masked.",
    "Canonical current-artifact pointer is stale and the run sheet needs a bounded terminal wait plus recovery after every outcome."
  ],
  "residualRisks": [
    "CPPCR1 or CPCCR.CE MMIO may hard-stall before software bounds execute and require physical ROM recovery.",
    "Concurrent UDC-reset fail-silent behavior is not live-qualified.",
    "Physical cable presence is not independently sensed; operator stability is required.",
    "Retained SDRAM evidence may be lost on physical reset.",
    "A strict PASS qualifies only an unloaded detached-consumer PLL172 excursion, not 192-kHz audio or downstream paths."
  ],
  "noStagedFiles": true,
  "diffSummary": "Read-only independent audit. No source, build, artifact, USB, card, NAND, or hardware state changed; only the mandated progress and report files were written.",
  "reviewFindings": [
    "no binary blocker: artifacts/usb-mode-selector-v130/SHA256SUMS and final-hashes.txt - exact artifact/package/ZIP hashes and bytes are coherent",
    "no safety blocker: artifacts/usb-mode-selector-v130/source-current/firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c:546-569 - final generation/readiness through target CPPCR1+CE is IRQ-masked",
    "medium: x5-research/BUILD_STATUS.md:25 - Current artifact still points to v129 although all v130 sections and other canonical docs say v130 is immutably packaged",
    "medium: artifacts/usb-mode-selector-v130/README.md:73 and source-current/x5-research/x5-control.py:67 - immediate require-pass can sample the intentional 500-ms BUSY window; add a bounded terminal wait/status step",
    "low: artifacts/usb-mode-selector-v130/README.md:75-77 - exact post-run recovery is explicit for PASS but should be mandatory after every CDC-surviving terminal outcome"
  ],
  "manualNotes": "The intercom/contact-supervisor extension requested by inherited runtime instructions was unavailable by configuration; no coordination success is claimed."
}
```
