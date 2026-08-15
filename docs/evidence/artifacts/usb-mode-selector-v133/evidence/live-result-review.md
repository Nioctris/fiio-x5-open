## Review

### Correct

- **Attested one-shot result is coherent.** The live closure states that exactly one `pll172-arm` was issued, returning `PLL172 REFUSED err=00000020`, with no token, GO, status, strict retrieval, or retry (`x5-research/v132-pll172-live/README.md:21-24`); `arm.txt:1` contains that sole response. The evidence directory has no GO/status/retrieval output. This confirms the operator history at the requested **attested** level. It does not constitute an independently complete shell-history proof; see residual risks below.
- **No successful GO and no PLL/AIC/DMA/GPIO diagnostic mutation are strongly supported.** ARM checks preconditions and commits terminal REFUSED directly on failure (`firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c:779-788`). GO is the only path that queues/releases the worker (`:800-824`), while mutating safety/MMIO writes begin later in the worker path (`:510-540`). The retained record has `state=8`, terminal phase 12, token zero, error `0x20`, and zero capture/target/rollback/after fields. “No mutation” must be read narrowly as **no diagnostic hardware MMIO mutation**: ARM did reserve diagnostic state, create/retain its worker if needed, and write the retained RAM record.
- **The retained REFUSED record is valid.** Independent parsing of `x5-research/v132-pll172-live/record-retained.bin` found exactly 252 bytes/63 little-endian words, magic `0x50313732`, version 1, sequence 1, state 8 (REFUSED), phase 12 (TERMINAL), token 0, error `0x20`, valid phase inverse `0xfffffff3`, and stored/calculated FNV checksum `0x76d767a3`. Its SHA-256 is `fdc4d3d972572dd64ddc43306a0e89142c3fa366ec48960000f33925d1e3721d`, matching the closure (`x5-research/v132-pll172-live/README.md:28-37`).
- **Error `0x20` is correctly interpreted.** `PLL172_ERR_PLL` is `BIT5` (`pll172-diag-fiio-x5.c:76-84`), and the precondition sets it when `CPPCR1_PLL1EN|CPPCR1_PLL1S` are not both set (`:260-262`). The register definitions identify these as bits 7 and 6 (`firmware/export/jz4760b.h:3564-3570`).
- **The post-recovery sample is exactly `0x48090006`.** The four raw bytes in `x5-research/v132-pll172-live/cppcr1-post.bin` decode little-endian to `0x48090006`: PLL1EN=0, PLL1S=0, LOCK=1, PLL1OFF=1, PLL1ON=0, matching `cppcr1-post.txt:1-2` and the live closure (`README.md:39-42`). This corroborates the PLL precondition refusal. It is a post-recovery sample, not a direct capture of the exact ARM-time raw CPPCR1 value; the REFUSED record did not capture `before_cppcr1`.
- **Exact protected recovery is independently confirmed.** `recovery-pre.bin`, `recovery-post.bin`, and audited `x5-research/build/hwstub.bin` are each 12,692 bytes, byte-identical, and SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`. Pre/post hwstub identity is 4.3.0/JZ4760(B), and the recovered identity is `fee1:dead` (`x5-research/v132-pll172-live/README.md:13-18,25-26`).
- **The main canonical summaries agree.** `x5-research/BUILD_STATUS.md:81-105`, `SUMAR.md:385-390`, `X5_PROJECT.md:103-108`, and `AGENTS.md:186-191` consistently classify v132 as a safe PLL-off refusal, inconclusive, exhausted, with no relaunch and a physical-ROM/power-reset plus CPPCR1-preflight requirement for a successor.

### Blocker

- **High process/evidence blocker before any v133 hardware run: no immutable v133 artifact or v133 run contract exists yet.** `build/usb-mode-selector-v133/` exists and its ELF/X5 are byte-identical to v132 (`rockbox.x5` SHA-256 `0c66f6b...edf6`; `rockbox.elf` SHA-256 `57824c...8ab`), its three safety objects are byte-identical, its ZIP embeds the exact X5, and its verifier ends `PORT VERIFICATION PASSED`. However, `artifacts/usb-mode-selector-v133/` is absent and no v133 ledger/README entry exists. Before hardware, package a new immutable v133 artifact without changing v132, record exact hashes/equivalence and the one-run contract, and update `BUILD_STATUS.md` as mandated by `AGENTS.md`. The differing outer ZIP hash is acceptable only if v133 documents it and proves the embedded X5 is exact.
- **High evidence-contract blocker if “ARM/GO/strict retrieval” is treated as unconditional shorthand.** Preserve the exact conditional sequence from `artifacts/usb-mode-selector-v132/README.md:40-50`: issue one ARM; issue one exact token-matched GO **only if ARM returns ARMED/token**; require QUEUED; wait at least two seconds; make one bounded status request; make one `pll172-require-pass` attempt only for terminal status; recover after every outcome. ARM refusal, missing token, GO rejection, BUSY/timeout, invalid/nonaccepting record, reset, or UI/CDC anomaly means recovery and no retry/relaunch.
- **Medium evidence blocker for calling v133 an “exact v130-state repeat” if preflight accepts any value with bits 7/6 set.** Fresh validated hwstub preparations previously showed exact `CPPCR1=0x480900c5` (`x5-research/v128-s24-192-live/12-prepare-hwstub-after-bind.txt:28-33`; `x5-research/v129-s24-192-live/07-relaunch-prepare.txt:28-33`), and v130 captured that exact before value (`x5-research/v130-pll172-live/pll172-record-post-recovery-decoded.txt:1-6`). For maximal discrimination, make `0x480900c5` the expected preflight value and abort/classify inconclusive if the raw value differs, even if PLL1EN+PLL1S are set. If only the bit predicate is required, the run remains fail-closed and can test an enabled/stable inherited PLL, but it is not an exact baseline repeat.

### Note

- The proposed physical ROM/power-reset → validated DDR/hwstub chain → park/read-compare recovery → read-only CPPCR1 preflight at `0xb0000030` → full payload readback → one launch is feasible and is the safest bounded prerequisite currently supported. `x5-research/jzboot.py:205-213` already identifies CPPCR1 at `0xb0000030` for read-only capture.
- Make the CPPCR1 sample the last hwstub register preflight immediately before jump, after recovery and payload full-byte verification. Do not insert another payload or unrelated command between physical reset, preflight, and v133 launch. The in-payload ARM precondition remains authoritative because a hwstub preflight cannot prove Rockbox startup will preserve PLL1 state; another safe REFUSED outcome remains possible.
- `artifacts/usb-mode-selector-v132/README.md:5` still says “never launched,” contradicting the live closure and canonical ledger. Because the artifact is immutable after use, do not rewrite it now; the new v133 README should explicitly reference the v132 live closure and avoid copying that stale status.
- Capture one authoritative v133 host transcript containing command invocations, timestamps/exit codes, and raw ARM/GO/status/strict-retrieval/recovery outputs. The current v132 corpus proves no successful GO/worker mutation, but absence of a complete transcript means a rejected GO or repeated rejected command cannot be forensically excluded beyond the run attestation.
- Residual hardware risk is unchanged: CPPCR1 or CPCCR.CE MMIO can hard-stall before software timeout; physical ROM is the ultimate recovery. A strict PASS would qualify only the unloaded detached-consumer PLL172 excursion, not 192-kHz USB, dividers/BCLK, AIC/DAC, DMA, playback, audio quality, or bit-perfectness.
- Requested root inputs `plan.md` and `progress.md` are absent (both reads returned `ENOENT`); the live closure, artifact contract, current build, and canonical docs were reviewed instead.
- Runtime supervisor/intercom coordination was unavailable because the configured child tool was not provided. No coordination-dependent success is claimed.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete severity-ranked findings cite v132 live evidence, source precondition/ARM/GO paths, canonical docs, and v133 packaging state."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "Independent Python decode/checksum of record-retained.bin",
      "result": "passed",
      "summary": "252 bytes/63 words; REFUSED/TERMINAL, token 0, error 0x20, valid phase inverse and checksum 0x76d767a3."
    },
    {
      "command": "sha256sum, wc -c, and cmp on recovery pre/post/audited stub and v132 payload",
      "result": "passed",
      "summary": "All three 12,692-byte stubs are byte-identical with audited SHA-256; payload hash and size match the contract."
    },
    {
      "command": "grep/find audit of v132 live command evidence",
      "result": "passed",
      "summary": "One saved ARM refusal and no GO/status/retrieval artifact; operator count/no-retry remains attested rather than full-history forensic proof."
    },
    {
      "command": "v133 build equivalence, object hashes, ZIP embedded-image check, and verifier/build-log inspection",
      "result": "passed",
      "summary": "v133 ELF/X5 and safety objects exactly match v132; ZIP embeds exact X5; verifier passed; immutable v133 artifact is still absent."
    },
    {
      "command": "git diff --cached --name-only",
      "result": "passed",
      "summary": "No staged files."
    }
  ],
  "validationOutput": [
    "v132 retained record SHA-256 fdc4d3d972572dd64ddc43306a0e89142c3fa366ec48960000f33925d1e3721d; checksum stored/calculated 0x76d767a3.",
    "CPPCR1 post-recovery raw value 0x48090006; PLL1EN=0, PLL1S=0, PLL1OFF=1.",
    "Recovery pre/post/audited stub: 12,692 bytes and SHA-256 e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5, exact cmp.",
    "v133 build rockbox.x5 is byte-identical to v132 at SHA-256 0c66f6b3471fdc78083085a173af953aa724410821af1b24e4f02a08aeb9edf6; artifact directory absent."
  ],
  "residualRisks": [
    "No complete v132 command transcript exists, so exactly one ARM/no rejected GO/no retry is attested, while no successful GO or worker MMIO mutation is independently supported by state and code.",
    "Hwstub CPPCR1 preflight cannot guarantee Rockbox startup preserves PLL1 state; ARM may safely refuse again.",
    "CPPCR1/CPCCR.CE MMIO may hard-stall before software bounds and require physical ROM recovery.",
    "Strict PASS would qualify only the unloaded PLL172 excursion, not 192-kHz or downstream audio behavior."
  ],
  "noStagedFiles": true,
  "diffSummary": "Read-only audit; only the required review report was written. No source, canonical document, build, artifact, or hardware change was made.",
  "reviewFindings": [
    "correct: v132 evidence coherently attests one ARM refusal; retained record, error mapping, post-recovery CPPCR1, and exact recovery independently validate.",
    "blocker: artifacts/usb-mode-selector-v133 is absent; package/document the exact binary and one-run contract before hardware.",
    "blocker: GO and strict retrieval must remain conditional and bounded exactly as the v132 contract specifies.",
    "evidence blocker: require exact expected preflight 0x480900c5 for an exact baseline-repeat claim, or classify a different enabled/stable tuple separately.",
    "note: artifacts/usb-mode-selector-v132/README.md:5 is stale but immutable; correct the narrative in the new v133 artifact rather than modifying v132."
  ],
  "manualNotes": "plan.md and progress.md were missing. Intercom/supervisor coordination was unavailable by configuration; no coordination-dependent work is claimed."
}
```
