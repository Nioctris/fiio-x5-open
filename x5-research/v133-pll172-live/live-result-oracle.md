# v133 one-authorized-run independent oracle review (read-only)

## Inherited decisions

- v128/v129 are rejected and permanently prohibited after 192-kHz streaming hangs. v130's only unloaded PLL172 run reached a retained PASS but was **inconclusive** because its live strict-record command could not parse; v131 accepted evidence transport only; v132's sole ARM safely refused (`err=0x20`) at PLL1-off `CPPCR1=0x48090006`, with no GO.
- v133 was authorized exactly once, RAM-only and Serial-only Dev, only after physical ROM/power reset, exact hwstub/recovery/image gates, and a late read-only CPPCR1 preflight. It may qualify only an unloaded, detached-consumer PLL172 excursion—not 192-kHz USB/audio, clocks/dividers, AIC/DAC/DMA, playback, or audio quality. No retry/relaunch is authorized.
- The exact permitted v133 image is `artifacts/usb-mode-selector-v133/rockbox.x5`, SHA-256 `110e16bf141e33ab47c7764b30c1592621f20c5af6568b85f14c68df82dabbcc`, 1,150,312 bytes. The similarly named stale build is prohibited.

## Diagnosis

**Verdict: ACCEPT — attested strict PASS for the narrowly defined unloaded PLL172 excursion. v133 is consumed and must not be relaunched.** This is not an acceptance of any 192-kHz or audio/playback capability.

### Raw sequence and gates

1. **Correct immutable artifact — pass.** Independent SHA-256 is the authorized `110e...dabbcc`; it byte-compares to `build/usb-mode-selector-v133-preflight/rockbox.x5` and differs from stale `build/usb-mode-selector-v133/rockbox.x5`. The latter is the v132-sized/image lineage. `artifacts/usb-mode-selector-v133/SHA256SUMS` verified all 66 declared entries and its ZIP X5 member byte-compares to the standalone image.
2. **ROM/cold gate — attested pass.** `x5-research/v133-pll172-live/rom-identity.txt` records `601a:4760`; `prepare-chain.txt` then records ROM → DDR/stage1 → hwstub 4.3/JZ4760(B). Its initial snapshot has `CPPCR1=0x480900c5`. The explicit read-only hwstub check in `cppcr1-hwstub-pre.txt` is also `0x480900c5`, with PLL1EN/PLL1S/LOCK set and PLL1OFF clear. `recovery-pre.bin` is a full 12,692-byte compare to the audited stub (`e302...b09d5`).
3. **RAM-only launch and healthy Dev gate — pass.** `launch.txt` records full upload/readback of all 1,150,312 bytes to `0x80004000`, then the RAM jump. `dev-identity.txt` records only `0525:a4aa`; `ping-pre.txt` and `lcd-pre.txt` show a responsive Dev/LCD baseline.
4. **Immediate late preflight — pass.** `preflight-dev.txt` contains exactly `first=480900c5 second=480900c5 exact=1`, followed by host `accepting=1`. File mtimes place it immediately before `arm.txt` (about 67 ms) and `go.txt` (about 76 ms later). The saved evidence contains no other Dev-command result in that interval.
5. **One ARM/token-matched GO — attested pass.** `arm.txt` has the sole preserved ARM response, token `<TOKEN>`; `<TOKEN_FILE>` is the same token. `go.txt` records the sole preserved `QUEUED` response, and `go-assertion.txt` says `V133_GO_QUEUED_ONCE_OK`. The raw run directory has one ARM result and one GO result; no refusal, second token, second queue, or retry result is present.
6. **Terminal record/parser strictness — pass.** `status.txt` reports terminal `state=4`, `phase=12`, phase inverse `fffffff3`, `err=00000000`, 63 words, and `livegen=3`. `require-pass.txt` succeeds (`.exit` is 0), saves exactly 252 bytes, and reports `accepting=1`. Independent decode of `pll172-record.bin` (SHA-256 `b37e...5648`) confirms checksum and phase complement, PASS/error zero, and **word 14 / `before_cppcr1=0x480900c5`**. This is the v133-specific strict criterion that v130 could not carry through its broken live parser.
7. **Generation, target/rollback, and restoration — pass.** The record has start/reset generation word 10 = 3, after generation word 41 = 3, and status live generation = 3. It records target `0x560e0084`, rollback `0x48090084`, target and rollback qualification both 3, bounded nonzero poll counts, and restored raw CPPCR1 `0x480900c5`. Its decoded after CPCCR/I2S/AIC/DMA/GPIO values match the before values under the documented volatile/strobe masks. `strict-acceptance-recheck.txt` independently reports `accepting=1`.
8. **Post-run recovery — pass.** `recover-command.txt` records controlled hwstub recovery, `recovery-identity.txt` confirms `fee1:dead`, and all three files in `recovery-comparison.sha256`—pre-run read, post-run read, and audited hwstub—are the same 12,692-byte SHA-256 `e302...b09d5`. Direct pre/post and post/audited byte comparisons pass.

### Comparison with the predecessors

- **v130:** began from the same raw baseline (`before_cppcr1=0x480900c5`) and reached a retained PASS/error-zero record, but `x5-research/v130-pll172-live/README.md` documents that the sole live `pll172-require-pass` returned `INVALID` due to unsupported `%u`/`%c`; it is correctly inconclusive despite strong retained evidence.
- **v132:** `x5-research/v132-pll172-live/README.md` documents the contrasting PLL1-off `0x48090006`, one safe ARM refusal `err=0x20`, no token/GO, and exact recovery. It proves a reset/start-state discriminator, not the PLL transition.
- **v133:** resolves both deficiencies: ROM/hwstub and late Dev samples are exact `0x480900c5`, terminal record word 14 independently repeats that raw baseline, and the v131-derived parser returns the required strict live `accepting=1`. It is therefore the first attested run satisfying the full predeclared strict-evidence path.

## Drift / contradiction check

- **MAJOR procedural/documentation drift:** `x5-research/v133-pll172-live/README.md:5` still says **NOT LAUNCHED**. `x5-research/BUILD_STATUS.md:27-29,83,105` says v133 is never launched/has a run remaining and requires post-run comparison. Those statements conflict with the dated raw live evidence and create an unsafe risk of an unauthorized relaunch. The immutable artifact must remain untouched, but mutable canonical ledger and summaries need a same-turn result update before any later work can rely on current status.
- **LIMITATION, not contradictory evidence:** preserved outputs attest one ARM and one GO, but they are not an append-only command journal. Files/timestamps and `one-shot-evidence-audit.txt` support no-retry compliance; raw files alone cannot mathematically exclude an unlogged host command. Likewise, ROM enumeration and the resulting fresh CPPCR1 state attest the ROM gate, but no host log can independently prove the user's physical hand action. At the requested *attested* level these are acceptable, but should not be overclaimed as cryptographic proof of physical action or command absence.
- No binary-identity, terminal-state, word-14, generation, restoration, or recovery contradiction was found.

## Recommendation

Accept and record **only**: “v133 completed its sole RAM-only run with an attested strict unloaded PLL172 PASS, terminal error zero, exact restoration evidence, and exact 12,692-byte recovery.” Mark v133 exhausted/no relaunch. Update `BUILD_STATUS.md`, `SUMAR.md`, `X5_PROJECT.md`, `AGENTS.md` current-state text as required by repository policy; do not modify the immutable v133 artifact.

Do **not** pivot to or authorize 192 kHz, USB UAC, dividers/BCLK, AIC/DAC/DMA, playback, quality, or bit-perfect claims. Those were expressly outside this isolated run.

## Risks

- CPPCR1 preflight and ARM are separate operations; terminal word-14 evidence bounds but cannot atomically eliminate the time-of-check/time-of-use interval.
- Run evidence is attested saved output, not an append-only hardware/host audit trail; physical reset action and absolute absence of unlogged commands remain externally unprovable.
- The tested scope is an unloaded detached-consumer PLL excursion only. It does not reduce the known risk of streaming 192 kHz, which remains prohibited by v128/v129 failures.
- Stale authoritative documentation is a practical safety risk until updated because it says the one-shot remains available.

## Need from main agent

No decision is required for this verdict. The required follow-up is documentation/ledger reconciliation only; no hardware action and no v133 relaunch.

## Suggested execution prompt

No executor handoff is warranted.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete severity-ranked findings cite the raw v133 run files, artifact hashes, strict word-14 parser evidence, generation/restoration record fields, predecessor evidence, and full recovery comparison."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "sha256sum/cmp artifact, authoritative v133-preflight build, stale sibling, recovery captures, and audited hwstub",
      "result": "passed",
      "summary": "Authorized image identity, stale-build exclusion, and exact pre/post/audited recovery equality confirmed."
    },
    {
      "command": "cd artifacts/usb-mode-selector-v133 && sha256sum -c SHA256SUMS; unzip -p rockbox.zip .rockbox/rockbox.x5 | cmp",
      "result": "passed",
      "summary": "All 66 declared manifest entries passed and embedded ZIP image equals standalone image."
    },
    {
      "command": "python3 x5-research/decode-pll172-record.py x5-research/v133-pll172-live/pll172-record.bin; read record words",
      "result": "passed",
      "summary": "252-byte/63-word valid terminal PASS record has error zero, checksum/phase complement valid, word14=480900c5, generation 3 unchanged, qualified target/rollback and restored state."
    },
    {
      "command": "inspect raw v133 sequence, exit files, timestamps, ROM/hwstub/Dev identities, and predecessor READMEs",
      "result": "passed",
      "summary": "Evidence supports one preserved ARM/token-matched GO, strict host acceptance, controlled recovery, and correct v130/v132 distinction."
    }
  ],
  "validationOutput": [
    "v133 image sha256=110e16bf141e33ab47c7764b30c1592621f20c5af6568b85f14c68df82dabbcc; bytes=1150312",
    "terminal state=PASS phase=TERMINAL error=00000000 words=63 livegen=3",
    "strict acceptance=1; before_cppcr1/word14=480900c5",
    "recovery pre/post/audited sha256=e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5"
  ],
  "residualRisks": [
    "Preflight-to-ARM remains non-atomic; terminal raw word-14 attestation mitigates but cannot eliminate TOCTOU.",
    "Saved evidence is attested rather than append-only: physical reset action and absence of unlogged commands cannot be proven absolutely from files.",
    "PASS scope excludes all 192-kHz/USB/audio/playback claims.",
    "Stale canonical status documents could lead to an unauthorized relaunch until reconciled."
  ],
  "noStagedFiles": true,
  "diffSummary": "Read-only oracle review; no source, artifact, ledger, or hardware changes. Only this mandated findings report was written.",
  "reviewFindings": [
    "accept: x5-research/v133-pll172-live/preflight-dev.txt, arm.txt, go.txt, status.txt, require-pass.txt - exact baseline, one preserved ARM/GO, terminal PASS/error zero, and strict accepting record.",
    "accept: x5-research/v133-pll172-live/pll172-record.bin and pll172-record-decoded.txt - 252-byte valid record, word14 before_cppcr1=480900c5, generation unchanged, qualified target/rollback, and restoration snapshot.",
    "accept: x5-research/v133-pll172-live/recovery-comparison.sha256 - pre/post/audited 12,692-byte recovery images identical.",
    "major: x5-research/v133-pll172-live/README.md:5 and x5-research/BUILD_STATUS.md:27-29,83,105 - obsolete never-launched/run-remaining status conflicts with completed one-shot and risks relaunch.",
    "limitation: x5-research/v133-pll172-live/one-shot-evidence-audit.txt - supports but cannot cryptographically prove absence of unlogged commands or physical user reset action."
  ],
  "manualNotes": "Technical verdict is ACCEPT at the requested attested level only; v133 is exhausted. Reconcile mutable status documentation before any subsequent work."
}
```
