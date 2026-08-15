# USB mode selector v133 — exact-baseline unloaded PLL172 repeat

Date: 2026-07-22

Status: **offline-verified and immutably packaged; never launched**.

This is a new one-shot candidate after v132's safe precondition refusal. v132
used the v130 hardware path plus v131's strict record parser, but its sole ARM
returned `PLL172 REFUSED err=00000020` before mutation because inherited
CPPCR1 was `0x48090006` (PLL1 disabled). v132 is exhausted and must not be
relaunched.

## Identity guard

Package **only** the exact products copied from
`build/usb-mode-selector-v133-preflight/`:

```text
2e1993e5a44f5fba161529d8be9acb38969f3e06a1c0323ae4c643c68da087a5  rockbox.elf
110e16bf141e33ab47c7764b30c1592621f20c5af6568b85f14c68df82dabbcc  rockbox.x5
d159c4c366a94ab3015cf58ce67ac94f4670d1eac5aa3d8d8380e0632f0e4e79  rockbox.zip
```

Sizes: ELF 1,385,084 bytes; X5 1,150,312 bytes; ZIP 3,064,101 bytes.

`build/usb-mode-selector-v133/` is a stale v132-identical build
(`rockbox.x5` SHA-256 `0c66f6...edf6`) and is explicitly **not** this candidate.
Never package or launch it as v133. The ZIP member `.rockbox/rockbox.x5` is
byte-identical to the standalone image.

## Single code delta and compiled scope

The only target-side delta from v132 is Dev command `pll172-preflight`. It:

1. reads CPPCR1 (`0xb0000030`) once;
2. waits 100 microseconds;
3. reads CPPCR1 again;
4. reports success only when both raw values are exact v130 baseline
   `0x480900c5`.

The compiled window has exactly two loads from `0xb0000030`, a call to
`udelay(100)`, and no CPPCR1/MMIO store. Stack/reply-buffer stores are not
hardware writes. The host parser accepts only the exact response grammar,
two exact samples and `exact=1`; malformed/mismatched data aborts.

The existing strict record acceptance now additionally rejects a terminal PASS
unless raw record word `before_cppcr1` is exactly `0x480900c5`. This closes the
preflight-to-delayed-worker evidence gap; `pll172-require-pass` must report
`accepting=1` and the decoded record must show the same raw value.

The safety-critical hardware objects remain byte-identical to v130/v132:

```text
3ccf5cac0051e491d976fbf650dcb1160e415637fbb2e9ccaadefa7ac591bc0b  pll172-diag-fiio-x5.o
f7336347e61df40ade0a6fa3cc2d41d7d4266aebcd93231dba92cfe7de906433  usb-jz4760.o
311ccece81a59f718aed37a9ae60f4502c5696ee5df9ffe0e071113b708c043e  firmware/usb.o
```

Thus the reviewed target tuple, quiescence, IRQ-atomic generation/target edge,
rollback, pre-restore lifecycle gate, UDC fail-silent hook and retained layout
are unchanged. `FIIO_X5_PLL172_RECORD_ONLY` is absent: ARM/GO/worker symbols
are present and the synthetic selftest symbol/string/token are absent. Runtime
is Serial-only Dev `0525:a4aa`; no UAC/stream/divider/DMA path is enabled.

## Offline evidence

- `PLL172_PREFLIGHT_TESTS_OK`: positive, non-baseline, contradictory and
  malformed host vectors; target branch read-only shape; actual v130 retained
  PASS record accepted and one-bit `before_cppcr1` drift rejected.
- `PLL172_RECORD_PARSER_TESTS_OK`, `PLL172_DIAGNOSTIC_MODEL_TESTS_OK`,
  `PLL172_DIAGNOSTIC_TESTS_OK`, and `V130_COMPILED_DEV_SERIAL_ONLY_OK`.
- Full `verify-port.py` ends `PORT VERIFICATION PASSED` and verifies ZIP/image
  equality and 39 codecs.
- ELF entry is `0x80004000`, MIPS32/o32 soft-float, `audiobufend=0x81fff000`;
  undefined-symbol and NAND-mutation reports are empty.
- Only six inherited unused-function warnings appear in the build log.
- `source-current/` is the complete authoritative focused snapshot, and
  `source-v132-to-v133.patch` carries full additions including the preflight
  test. `evidence/` preserves v130's accepted raw baseline record and v132's
  safe refusal context.

## Exactly one RAM-only run contract

This artifact is not permission to skip its final artifact-integrity review or
the physical prerequisite. The first launch consumes v133 regardless of result.

1. Both SD slots must be empty and headphones/line-out disconnected. Do not use
   NAND/card, audio, Files, DAC, `sdprobe`, `fast-on`, selftest, GPIO,
   filesystem or unrelated monitor commands.
2. The user performs a physical power/ROM reset. Run the validated ROM → DDR →
   hwstub chain; do not reuse v132's warm `fee1:dead` state.
3. Before Rockbox, require hwstub 4.3/JZ4760(B), park/read-compare all 12,692
   recovery bytes to SHA-256
   `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`,
   then make a read-only hwstub CPPCR1 read at `0xb0000030`. It must be exactly
   `0x480900c5`. Any mismatch is a no-launch/no-ARM abort.
4. Verify this artifact, upload, and read-compare all 1,150,312 image bytes
   before the RAM-only jump to `0x80004000`.
5. Require only Dev `0525:a4aa`, healthy ping/LCD/UI, and no reset/sound/anomaly.
   Immediately before ARM, issue exactly one `pll172-preflight`; require both
   samples `480900c5`, `exact=1`, host `accepting=1`, and successful exit.
   No other Dev command may intervene before ARM.
6. Issue exactly one `pll172-arm`. Only an `ARMED` response with its token
   permits exactly one token-matched `pll172-go`; require `QUEUED`. ARM refusal,
   malformed reply, timeout or anomaly means no GO, no retry, recovery.
7. After GO wait at least two seconds. Run one bounded standalone status query.
   If terminal, make at most one `pll172-require-pass` retrieval attempt. Busy,
   timeout, malformed/nonaccepting evidence or CDC/UI loss means recovery,
   never retry.
8. Positive acceptance requires the exact 63-word/252-byte record, checksum and
   phase complement, PASS/error zero, host `accepting=1`, **decoded raw
   `before_cppcr1=480900c5`**, unchanged reset generation, exact target and
   rollback qualification/restoration, and full exact recovery.
9. Recover after every outcome. If CDC survives, issue one controlled `hwstub`;
   otherwise use physical ROM once. Compare every one of the 12,692 bytes.
   Never relaunch v133.

A PASS qualifies only the unloaded, detached-consumer PLL172 excursion. It does
not qualify 192-kHz USB, dividers/BCLK, AIC/DAC, DMA, playback, audio quality,
or bit-perfectness.
