# Focused v140 source snapshot scope

The immutable v139 package's `source-current/` is the baseline. This staging
snapshot copies it, then overlays every current v140-relevant source, host
protocol, test, analysis and canonical ledger/doc file. The complete focused
delta is `source-v139-to-v140.patch`, verified by applying it to the copied
v139 source snapshot and comparing every resulting path byte-for-byte.

Overlay set:

- canonical context: `AGENTS.md`, `SUMAR.md`, `X5_PROJECT.md`,
  `x5-research/BUILD_STATUS.md`;
- target implementation: `firmware/export/config/fiiox5.h`,
  `firmware/target/mips/ingenic_jz47xx/fiio_x5/{debug-fiio_x5.c,pll172-diag-fiio-x5.c,pll172-record-parse.h}`;
- host/tool/test evidence: `x5-research/{x5-control.py,decode-pll172-record.py,verify-port.py,test_pll172_record_parser.py}`, all five BCLKON241 tests and the v140 compiled-profile test;
- v140 design/analysis: `x5-research/v140-bclk-on-analysis/{README.md,PLAN.md}`;
- chronology updates to the inherited v137/v138/v139 analysis documents; and
- the v139 live README; its immutable retained O241 record is copied as root
  package evidence because v140's exact preflight/staging boundary inherits
  that accepted v139 record-level result.

The scope is intentionally not a whole working-tree export. Generated Python
bytecode and unrelated user experiments are excluded.
