# Code Context

## Files Retrieved
1. `x5-research/v130-pll172-live/README.md` (lines 1-64) — authoritative v130 live result and retained PASS state.
2. `x5-research/v130-pll172-live/pll172-record-post-recovery-decoded.txt` (lines 1-6) — v130 exact inherited/restored CPPCR1 evidence.
3. `x5-research/v132-pll172-live/README.md` (lines 1-54) — authoritative v132 refusal and post-recovery CPPCR1 evidence.
4. `x5-research/v132-pll172-live/record-retained-decoded.txt` (lines 1-7) — proves refusal occurred before capture/mutation.
5. `x5-research/v132-pll172-live/cppcr1-post.txt` (lines 1-2) — direct read-only `0x48090006` decode.
6. `artifacts/usb-mode-selector-v132/README.md` (lines 1-35, 45-74) — v130/v132 critical-object equivalence and one-shot contract.
7. `firmware/target/mips/ingenic_jz47xx/system-jz4760.c` (lines 487-555, 720-770) — PLL1 programming/disable and X5 startup preservation behavior.
8. `firmware/target/mips/ingenic_jz47xx/fiio_x5/audiohw-fiio_x5.c` (lines 130-180, 250-292) — audio clock init and close paths that enable/disable PLL1.
9. `firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c` (lines 233-282, 493-589, 740-790) — fail-closed prerequisites, zero-write refusal, target and rollback.
10. `firmware/export/jz4760b.h` (lines 3374-3406, 3564-3582, 3698-3698) — CPPCR1 address and bit definitions.
11. `apps/main.c` (lines 655-720, 1179-1191) — full firmware startup reaches `audio_init()`; diagnostic branch also has an audio-init point.

## Key Code

- CPPCR1 is CPM base plus offset `0x30`, i.e. uncached MMIO `0xb0000030`; `PLL1EN=bit7`, `PLL1S=bit6`, `LOCK=bit2`, `PLL1OFF=bit1` (`firmware/export/jz4760b.h:3374-3406,3564-3582,3698`).
- On FiiO X5, `system_init()` deliberately skips both PLL reinitialization and `pll1_disable()` because those statements are inside `#ifndef FIIO_X5` (`system-jz4760.c:744-756`). Thus a RAM-jumped Rockbox image inherits the chain's CPPCR1 rather than establishing a canonical PLL1 state.
- Audio frequency application calls unbounded `pll1_init(pll1_speed)`, which writes a new tuple, applies CE, waits for `PLL1S`, and clears LOCK (`audiohw-fiio_x5.c:163-174`; `system-jz4760.c:487-503`). `audiohw_close()` disables PLL1 (`audiohw-fiio_x5.c:282-292`). Therefore startup/history and whether audio was initialized/closed can legitimately produce enabled/stable or disabled inherited states.
- The diagnostic precondition requires `(CPPCR1 & (PLL1EN|PLL1S)) == (PLL1EN|PLL1S)` (`pll172-diag-fiio-x5.c:233-263`). ARM evaluates this before issuing a token (`:779-789`); the worker repeats it before capture and returns REFUSED before any diagnostic writes (`:493-506`).
- v130 retained `before_cppcr1=after_cppcr1=0x480900c5`; target readback was `0x560e0084`, rollback `0x48090084`, and the record qualified fresh/stable (`v130-pll172-live/README.md:27-43`; decoded record lines 3-6). `0x...c5` has EN, S and LOCK set; LOCK is read-volatile/sanitized, explaining rollback programming/readback differences without loss of the enabled/stable invariant.
- v132 ARM returned `err=0x20` and no token; retained capture/after fields are all zero, proving refusal preceded capture and mutation (`v132-pll172-live/README.md:14-31`; `record-retained-decoded.txt:1-7`). The separate post-recovery read was `0x48090006`: EN=0, S=0, OFF=1 (`cppcr1-post.txt:1-2`).
- v132's PLL diagnostic, UDC and USB-manager objects are byte-identical to v130; only the parser differs (`artifacts/usb-mode-selector-v132/README.md:5-24`). The state difference is therefore environmental/history-dependent, not a v132 PLL implementation regression.

## Architecture

ROM/bootloader and the DDR/hwstub preparation chain establish clocks and SDRAM, then hwstub jumps directly to Rockbox in RAM. Rockbox's X5 `system_init()` intentionally preserves the inherited PLLs. Later audio init may enable/reprogram PLL1, while audio close disables it. Consequently, the exact sequence and prior power/runtime history are part of the initial condition.

The evidence supports this bounded explanation: v130 happened to enter ARM with an enabled, stable 72-ish MHz tuple (`0x480900c5`); v132 entered with the same tuple fields but PLL1 off (`0x48090006`). No repository evidence identifies which earlier external chain operation changed it, so attributing the transition specifically to ROM, hwstub, recovery, or a prior audio close would be guessing.

## Findings

1. **High severity / experiment validity:** A physical power/ROM reset followed immediately by the validated DDR/hwstub chain is the safest bounded prerequisite. It removes unknown warm-state history and is already the established recovery route. It is not by itself proof of the desired PLL state: the chain's exact CPPCR1 contract is not established in source/evidence, and X5 Rockbox preserves what it receives.
2. **High severity / gate definition:** A read-only CPPCR1 preflight is necessary but not sufficient if taken only before Rockbox launch. Startup/audio lifecycle can subsequently change PLL1. The decisive gate should be a read-only sample as late as possible after Dev is fully initialized and immediately before ARM, requiring at least EN=1 and S=1. ARM's existing full precondition remains authoritative for audio/DMA/GPIO/USB state.
3. **Medium severity / sampling limitation:** One MMIO read proves instantaneous bits, not sustained lock or provenance. For minimal host procedure, require the expected full value/masked programming plus EN/S immediately pre-ARM; two separated read-only samples would strengthen stability but would alter procedure, not target binary. Do not write CPPCR1 to manufacture the prerequisite.
4. **No source blocker:** No target source change is needed for an exact-binary v133 repeat. Repackage the exact v132 `rockbox.x5` bytes under a new immutable candidate/contract (or otherwise prove byte identity), change only host/operator sequencing: cold physical ROM/power reset, validated DDR/hwstub, full readback, launch, late read-only CPPCR1 gate, one ARM/GO, recovery. If “v133” must have a distinct embedded build/version string, it cannot simultaneously be exact-binary; treat that as a packaging-name-only successor.
5. **Blocker if preflight is unavailable after launch:** Existing ARM refusal is safe but consumes the one-shot authorization. A host-accessible late read-only MMIO route is therefore needed to avoid another non-discriminating refusal. If current Dev protocol cannot read arbitrary MMIO, use an already-audited read-only diagnostic/report; adding a new target command would violate exact-binary repetition.

## Residual Risks

- The physical reset/DDR/hwstub chain has no cited guarantee that CPPCR1 will be `0x480900c5`; cold state may still be off.
- A late preflight can pass and ARM's richer precondition can still refuse due to another state/race; this is correct fail-closed behavior.
- Any CPPCR1/CE write can still hard-stall before software bounds help; physical ROM remains mandatory recovery.
- v130 proves only an unloaded detached-consumer excursion, not 192-kHz playback or downstream audio.

## Start Here

Open `firmware/target/mips/ingenic_jz47xx/system-jz4760.c` at lines 744-756 first: it explains why X5 Rockbox inherits rather than normalizes PLL1, which is the key to reconciling v130 and v132.

## Supervisor coordination

The requested `intercom`/supervisor bridge tool was unavailable due to the runtime tool allowlist configuration. No tool-dependent supervisor coordination was claimed.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete severity-ranked findings cite v130/v132 live records and system/audio/diagnostic source paths and line ranges."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "read-only repository grep/find/read inspection",
      "result": "passed",
      "summary": "Traced CPPCR1 definitions, X5 system init, audio PLL lifecycle, diagnostic preconditions, and v130/v132 evidence."
    }
  ],
  "validationOutput": [
    "v130 before/after CPPCR1=0x480900c5 with PASS/error zero; v132 ARM REFUSED err=0x20 with post-recovery CPPCR1=0x48090006 and zero capture fields.",
    "v130/v132 critical PLL/USB objects are documented byte-identical; X5 system_init skips PLL1 normalization."
  ],
  "residualRisks": [
    "Cold ROM plus DDR/hwstub does not itself guarantee enabled/stable PLL1; late read-only preflight is still required.",
    "A single read is instantaneous and the existing full ARM precondition remains authoritative.",
    "CPPCR1/CE hardware access may hard-stall despite software bounds."
  ],
  "noStagedFiles": true,
  "diffSummary": "Added only the requested read-only forensic report; no project source or hardware changes.",
  "reviewFindings": [
    "high: system-jz4760.c:744-756 - FiiO X5 startup preserves inherited PLL1, so warm-chain history invalidates assumptions.",
    "high: pll172-diag-fiio-x5.c:233-263 - enabled/stable CPPCR1 is mandatory and v132 correctly refused before mutation.",
    "medium: a pre-launch-only CPPCR1 read is insufficient; gate immediately before ARM after Dev initialization.",
    "no source blocker: exact v132 target binary can be repeated as v133 with packaging/operator-contract changes only."
  ],
  "manualNotes": "No hardware was accessed and no source was edited. Supervisor bridge/intercom was unavailable by runtime configuration."
}
```
