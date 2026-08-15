## Review

### Evidence verdict

**INCONCLUSIVE / NOT ACCEPTED; v130 is exhausted and MUST NOT BE RELAUNCHED.** The retained RAM record is strong evidence that the unloaded PLL172 excursion and rollback passed, but it cannot replace the predeclared strict live CDC retrieval, which failed.

- Correct: The evidence set contains exactly one ARM response and one GO response: `x5-research/v130-pll172-live/arm.txt:1` and `x5-research/v130-pll172-live/go.txt:1`. The terminal record has sequence 1, and the authoritative closure attests that no retry or second GO occurred (`x5-research/v130-pll172-live/README.md:35-44`).
- Correct: Terminal status is coherent PASS with error zero: state 4, phase 12, inverse `fffffff3`, checksum `4203004b`, 63 words, and live generation 3 (`x5-research/v130-pll172-live/status-terminal.txt:1-2`).
- Correct: Strict retrieval failed exactly as reported. The first chunk returned `PLL172REC INVALID`, and `pll172-require-pass` exited 1 (`x5-research/v130-pll172-live/pll172-require-pass.txt:1-2`). Therefore the live accepting path in `x5-research/x5-control.py:94-145` did not complete.
- Correct: Controlled recovery was exact. Both captures are 12,692 bytes, each hashes to `e302fe3e...b09d5`, and independent `cmp` against each other and `x5-research/build/hwstub.bin` passed. The archived result also says `RECOVERY_POST_FULL_CMP_OK` (`x5-research/v130-pll172-live/recovery-result.txt:1`; closure at `README.md:45-47`).
- Correct: The post-recovery retained record is exactly 252 bytes/63 little-endian words. Independent decoding recomputed checksum `4203004b`, found PASS/error 0, unchanged generation 3, target `560e0084` with qualification 3, rollback `48090084` with qualification 3, bounded nonzero poll counts, and zero mismatches across all 20 restoration invariant pairs. This agrees with `x5-research/v130-pll172-live/pll172-record-post-recovery-decoded.txt:1-8`, `post-recovery-offline-attestation.txt:1-5`, and the acceptance rules at `x5-research/x5-control.py:67-91`.
- Correct: Parser root cause is verified from source. The target uses `sscanf(command + 11, "%u %u%c", ...)` and requires two assignments before calling the retained-record accessor (`firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.c:1279-1289`). Rockbox `sscanf` implements `x`, `d`, `n`, `lx`/`ld`, and `s`, while unsupported conversions fall through as literals; there are no `u` or `c` conversion cases (`firmware/libc/sscanf.c:171-258`). Thus the decimal record request cannot return 2 and deterministically yields `PLL172REC INVALID`.
- Correct: The required classification is consistently explicit in the authoritative live closure (`x5-research/v130-pll172-live/README.md:61-63`), chronology (`x5-research/BUILD_STATUS.md:78`), detailed ledger (`x5-research/BUILD_STATUS.md:115-128`), AGENTS (`AGENTS.md:175-182`), and summary (`SUMAR.md:375-381`). Strong retained PASS evidence does not unlock 192 kHz, UAC, divider/BCLK, AIC/DAC, DMA, or playback work (`README.md:61-70,137-139`).

### Documentation blocker

- Blocker (documentation, medium): The canonical current-state table contradicts the completed v130 run. `x5-research/BUILD_STATUS.md:25` still says the v130 artifact was “never launched,” while lines 22 and 78 and the detailed section at lines 115-128 document its one completed launch. Lines 26-27 also retain v129 as the current execution/recovery instead of v130's controlled recovery. `X5_PROJECT.md:90` similarly calls v130 the “current offline diagnostic” immediately before lines 94-99 describe its completed live run; `SUMAR.md:371` retains the same stale “offline” label. These stale labels should be corrected before treating the handoff documentation as internally consistent. No source or documentation was edited because this was a read-only audit.

### Residual risks / notes

- Note: The archive and sequence-1 record attest one ARM/GO; the evidence files are not a cryptographically bound full host shell transcript, so absence of commands outside the archived evidence cannot be independently proven. The authoritative closure explicitly states no retry/second GO.
- Note: The retained record passes the same invariant function offline, but the declared positive discriminator required successful strict live retrieval and `accepting=1`; retroactive post-recovery extraction cannot satisfy that contract (`x5-research/v130-pll172-live/README.md:48-55,124-135`).
- Note: The requested supervisor/intercom extension was unavailable because it is not in the runtime tool allowlist. This did not block the local read-only audit.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete evidence findings cite the v130 live outputs, target parser, Rockbox sscanf implementation, canonical docs, and exact line locations; residual risks and a documentation blocker are identified."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "grep archived text evidence for anchored PLL172 ARMED/QUEUED responses",
      "result": "passed",
      "summary": "Exactly one ARM response and one QUEUED GO response were found, in arm.txt and go.txt."
    },
    {
      "command": "wc -c, sha256sum, and cmp on recovery-pre.bin, recovery-post.bin, retained record, audited hwstub, and v130 artifact",
      "result": "passed",
      "summary": "Recovery captures and audited hwstub are identical 12,692-byte files with SHA-256 e302fe3e...b09d5; retained record is 252 bytes; artifact is 1,150,024 bytes with the documented hash."
    },
    {
      "command": "independent Python decode/checksum/qualification/invariant validation of pll172-record-post-recovery.bin",
      "result": "passed",
      "summary": "Checksum 4203004b matched; PASS/error 0, generation 3, target/rollback qualification 3/3, bounded polls, and all 20 restoration invariant pairs passed."
    },
    {
      "command": "read-only source and documentation inspection with nl/sed/grep/git diff --ignore-space-at-eol",
      "result": "passed",
      "summary": "Verified unsupported %u/%c parser root cause and found stale contradictory BUILD_STATUS/X5_PROJECT/SUMAR labels."
    },
    {
      "command": "git diff --cached --name-only",
      "result": "passed",
      "summary": "No staged files were present."
    }
  ],
  "validationOutput": [
    "Archived ARM count=1; archived GO count=1; terminal sequence=1.",
    "Terminal: state=4 PASS, phase=12, err=00000000, checksum=4203004b, words=63, livegen=3.",
    "Strict retrieval: PLL172REC INVALID; RECORD_RC=1.",
    "Recovery: 12,692 bytes pre/post/audited stub, identical SHA-256 and cmp.",
    "Retained record: 252 bytes, checksum valid, qualification 3/3, 20/20 invariant pairs matched, offline strict acceptance PASS.",
    "Final evidence classification: INCONCLUSIVE/NOT ACCEPTED; DO NOT RELAUNCH."
  ],
  "residualRisks": [
    "Canonical BUILD_STATUS current-state rows still falsely say v130 was never launched and retain v129 execution/recovery state; X5_PROJECT.md and SUMAR.md retain stale offline labels.",
    "The post-recovery retained PASS record is supporting evidence only because strict live CDC retrieval did not complete.",
    "The evidence archive attests one ARM/GO but is not a cryptographically bound complete host shell transcript."
  ],
  "noStagedFiles": true,
  "diffSummary": "Created only the required review artifact; no project source, evidence, or documentation files were edited.",
  "reviewFindings": [
    "correct: x5-research/v130-pll172-live/arm.txt:1 and go.txt:1 - exactly one archived ARM and GO response.",
    "correct: x5-research/v130-pll172-live/status-terminal.txt:1 - terminal PASS/error zero is coherent.",
    "correct: x5-research/v130-pll172-live/pll172-require-pass.txt:1-2 - strict CDC retrieval failed PLL172REC INVALID with exit 1.",
    "correct: x5-research/v130-pll172-live/recovery-result.txt:1 - exact 12,692-byte controlled recovery independently hash/cmp verified.",
    "correct: firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.c:1279-1289 and firmware/libc/sscanf.c:171-258 - unsupported %u/%c deterministically caused parser rejection.",
    "blocker (documentation, medium): x5-research/BUILD_STATUS.md:25-27 and X5_PROJECT.md:90 - stale current-state text contradicts the completed v130 launch and controlled recovery.",
    "verdict: INCONCLUSIVE/NOT ACCEPTED; v130 exhausted; DO NOT RELAUNCH."
  ],
  "manualNotes": "No hardware was accessed and no project files were edited. The intercom extension was unavailable under the runtime tool allowlist."
}
```
