## Review

- **Correct — live chain and launch are attested.** `x5-research/v133-pll172-live/rom-identity.txt` records `601a:4760`; `prepare-chain.txt:1-25` then records the RAM/cache-only 16,384-byte DDR stage and hwstub 4.3 on JZ4760(B). `recovery-pre-result.txt` and an independent `cmp` confirm the parked 12,692-byte recovery image equals `x5-research/build/hwstub.bin`, SHA-256 `e302fe3e...840b09d5`. `cppcr1-hwstub-pre.txt` records exact raw `0x480900c5`. The physical reset gesture itself is necessarily a manual fact, but the captured device identity proves the required subsequent ROM→DDR→hwstub chain.

- **Correct — exact candidate image was launched RAM-only.** `launch-contract.txt:2-3` and `launch.txt:1-17` identify the immutable image as 1,150,312 bytes, SHA-256 `110e16bf...dabbcc`, fully uploaded/read-compared at `0x80004000`, then jumped RAM-only. Independent manifest verification passed, and the 22 declared focused source files under `artifacts/usb-mode-selector-v133/source-current/` match current source. `dev-identity.txt` records Dev `0525:a4aa`; `ping-pre.txt` and `lcd-pre.txt` show the one permitted healthy Dev baseline.

- **Correct — preflight, one ARM/GO, and strict terminal record meet the technical contract.** `preflight-dev.txt` has both samples `480900c5` and `exact=1`; `preflight-dev-assertion.txt` confirms host acceptance. There is one each of the recorded `preflight-dev`, `arm`, `go`, `status`, `require-pass`, and `recover-command` files; their mtimes order preflight → ARM → GO → terminal status/retrieval → recovery. `arm.txt` returns token `<TOKEN>`; `go.txt` returns `QUEUED`. The target rejects a nonmatching token at `firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c:800-816`, so `QUEUED` attests token matching. This is attested transcript evidence, not a cryptographic proof that no unrecorded host command occurred.

- **Correct — host acceptance is fail-closed and independently reproduces PASS.** `x5-research/x5-control.py:59-109` requires exactly 63 words, clean PASS/error zero, stable reset generation, raw `before_cppcr1 == 0x480900c5`, target/rollback qualification, bounded polls, and restoration invariants. `pll172-record.bin` is exactly 252 bytes; independent decoding produced stored/calculated checksum `9f410f56`, `before_cppcr1=480900c5`, target `560e0084`, rollback `48090084`, generations `3/3`, qualifications `3/3`, and polls `9782/9656`. `pll172-record-decoded.txt` also shows all captured/restored fields match, with the defined volatile CPPCR1 bits excepted. `require-pass.txt` reports `accepting=1`; `strict-acceptance-recheck.txt` independently passes.

- **Correct — controlled recovery is exact.** `recover-command.txt` reports the controlled hwstub jump. `recovery-identity.txt` records `fee1:dead`; `stub-info-post.txt` confirms hwstub 4.3/JZ4760(B). `recovery-post.bin` is 12,692 bytes and independently byte-compares equal to both `recovery-pre.bin` and `x5-research/build/hwstub.bin`, all at `e302fe3e...840b09d5`.

- **Blocker (process/canonical state) — acceptance is not yet recorded where the repository requires it.** `x5-research/BUILD_STATUS.md:24,27-29,83,98-99` still calls v133 unlaunched and authorizes one future run. `x5-research/v133-pll172-live/README.md:5` says `NOT LAUNCHED`, and `artifacts/usb-mode-selector-v133/README.md:5` says `never launched`. `SUMAR.md:389-395`, `X5_PROJECT.md:107-111`, and `AGENTS.md:190-195` likewise still describe conditional authorization. This directly conflicts with the captured completed run and violates the mandatory same-turn ledger/summary maintenance in `AGENTS.md`. Do not treat v133 as formally accepted/current until these mutable canonical records are reconciled; do not change the immutable artifact.

- **Note (artifact-process integrity) — an undeclared byte exists inside the immutable artifact.** `artifacts/usb-mode-selector-v133/source-current/x5-research/__pycache__/x5-control.cpython-312.pyc` is not listed by either `FILES.txt` or `SHA256SUMS` (mtime `2026-07-22 14:44:08 +0300`). The manifest still validates all declared entries, the executable image hash is exact, and the 22 declared focused source files match current source, so this does not undermine the launched payload or record acceptance. It is nevertheless an immutability/provenance violation that must be documented rather than removed or silently ignored.

- **Note — scope is strictly limited.** The technical evidence supports acceptance only for one unloaded, detached-consumer PLL172 excursion with restoration. It does not qualify 192 kHz, divider/BCLK changes, AIC/DAC/DMA, playback, audio quality, or bit-perfectness. The one-shot has been consumed: v133 **must not be relaunched**, regardless of the documentation repair.

### Verdict

**Technical live result: ACCEPTED (attested), narrowly for unloaded detached-consumer PLL172.** Every required live observable is present: ROM/DDR/hwstub chain, raw preflight baseline, complete image verification, healthy Dev, accepting late preflight, one recorded ARM/token-matched queued GO, terminal 63-word clean PASS with strict host acceptance, target/rollback/restoration invariants, and exact recovery.

**Formal repository acceptance: BLOCKED pending canonical-status correction and recording of the artifact-directory provenance exception.** Neither issue authorizes a retry; v133 remains exhausted and must not relaunch.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete severity-ranked findings cite live evidence, source/host acceptance logic, immutable artifact checks, canonical-contract conflicts, and residual risks."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "cd artifacts/usb-mode-selector-v133 && sha256sum -c SHA256SUMS",
      "result": "passed",
      "summary": "All declared manifest entries validated."
    },
    {
      "command": "sha256sum/cmp v133 live record, recovery pre/post, reference hwstub, and image",
      "result": "passed",
      "summary": "252-byte record and both 12,692-byte recovery captures have expected hashes; pre/post/reference recovery bytes are identical."
    },
    {
      "command": "Python decode of pll172-record.bin through current x5-control.py acceptance logic",
      "result": "passed",
      "summary": "63 words, valid checksum 9f410f56, exact raw baseline, generation/target/rollback/restoration invariants, and accepting PASS."
    },
    {
      "command": "Compare declared artifact source-current files with current focused source",
      "result": "passed",
      "summary": "All 22 declared focused source files match; one undeclared pycache bytecode file was separately found and reported."
    },
    {
      "command": "git diff --cached --quiet",
      "result": "passed",
      "summary": "No staged files."
    }
  ],
  "validationOutput": [
    "ROM 601a:4760 -> DDR stage -> hwstub 4.3/JZ4760(B)",
    "CPPCR1 hwstub and Dev preflight: 0x480900c5",
    "RAM launch fully verified: 1,150,312 bytes / 110e16bf...dabbcc",
    "Terminal record: 63 words / 252 bytes / PASS error=0 / checksum=9f410f56 / accepting=1",
    "Recovery pre/post/reference: 12,692 bytes / e302fe3e...840b09d5"
  ],
  "residualRisks": [
    "Physical power/ROM reset is a manual prerequisite; the captured ROM identity attests the resulting ROM chain but cannot independently prove the human physical gesture.",
    "Transcript file counts and order attest the one-shot sequence but cannot cryptographically exclude an unrecorded host command.",
    "Canonical BUILD_STATUS, artifact/live README, SUMAR, X5_PROJECT, and AGENTS state falsely say v133 is unlaunched and must be corrected before formal acceptance.",
    "An undeclared pycache bytecode file exists under the immutable artifact source snapshot; payload/source declarations remain exact, but artifact provenance was not perfectly preserved.",
    "Acceptance does not extend to audio, 192 kHz, dividers/BCLK, AIC/DAC/DMA, playback, or bit-perfectness."
  ],
  "noStagedFiles": true,
  "diffSummary": "Read-only audit; no project source, live hardware, build product, artifact payload, or canonical document was changed. Only this required review report was written.",
  "reviewFindings": [
    "correct: x5-research/v133-pll172-live/launch.txt - full 1,150,312-byte RAM upload/readback and jump are recorded.",
    "correct: x5-research/v133-pll172-live/pll172-record-decoded.txt and x5-research/x5-control.py:59-109 - exact-baseline strict PASS and all required restoration invariants hold.",
    "correct: x5-research/v133-pll172-live/recovery-comparison.sha256 - pre/post/reference 12,692-byte hwstub recovery is exact.",
    "blocker: x5-research/BUILD_STATUS.md:24,27-29,83,98-99 and v133 READMEs:5 - canonical state still says v133 is unlaunched despite completed one-shot evidence.",
    "medium: artifacts/usb-mode-selector-v133/source-current/x5-research/__pycache__/x5-control.cpython-312.pyc - undeclared post-manifest artifact content violates provenance, without affecting exact launched payload.",
    "no technical live-evidence blocker: v133 attests only the unloaded detached-consumer PLL172 result and must not relaunch."
  ],
  "manualNotes": "No hardware was accessed during this audit. Requested root plan.md and progress.md were absent."
}
```