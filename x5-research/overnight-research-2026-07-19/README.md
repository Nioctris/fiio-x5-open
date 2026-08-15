# Overnight read-only research — 2026-07-19

Status: research reports preserved for human review. No hardware was accessed,
no payload was launched, and no source or NAND was modified by the research
runs.

Run: `<GUID>`

Phase 1 reports:

- `stock-reverse-engineering.md`
- `observability-and-experiment-design.md`
- `firmware-roadmap.md`
- `final-report.md`

Phase 2 independent checks and addendum, run
`<GUID>`:

- `phase2-recovery-memory.md`
- `phase2-stock-gpio-crosscheck.md`
- `phase2-stock-version-diff.md`
- `phase2-innovation.md`
- `phase2-addendum.md`

Where older reports disagree, `phase2-addendum.md` has priority. In particular,
stock line mute is PA25, GPIO3 ADC is supported with `0x95[7]` set, v110 was
inconclusive rather than proof of unsupported GPIO3, and v111's range-zero
raw values must not use stock's high-range voltage conversion.

The first orchestration run failed because child coordination/web extensions
were unavailable. Its completed partial reports were used as input to a second
read-only run with a dedicated extension-free analyst. Parent web searches
provided AXP192/JZ4760/FW2.6/FW2.7 leads; sources not fetched by the analysts
are explicitly marked unverified.

## Parent spot checks

Two highest-impact findings were independently checked after synthesis:

1. v114 ELF symbols place allocatable audio memory across parked recovery
   address `0x82000000`: `_end/audiobuffer=0x80347f7c`,
   `audiobufend/codecbuf=0x83e00000`, `pluginbuf=0x83f00000`. The overlap is a
   fact; whether it caused v107's long-session recovery loss remains a
   hypothesis.
2. FW2.6 instructions at `0x8001e748..0x8001e77c` write bit 25 to
   `0xb0010014/0xb0010018`, which is GPIO port A set/clear. Stock line mute is
   therefore PA25, while current Rockbox code names PB25. This must be fixed
   only in a separate reviewed candidate after read-only/live confirmation.

No automatic Pair 1/Pair 2 classifier is supported. `UNKNOWN` remains the only
safe verdict.
