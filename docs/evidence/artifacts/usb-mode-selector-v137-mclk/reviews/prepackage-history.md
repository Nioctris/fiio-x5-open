# Review-driven offline progression

- v134 was rejected before packaging because generic restoration cleared STPBK
  before saved CDR validation.
- v135 repaired that BCLK ordering, but review required an in-code monitor gate.
- v136 added the gate, but review found TARGET_TIMEOUT/PASS_AMBIGUOUS could
  publish a non-PASS state after stopped-core restore without explicitly calling
  `pll172_fail_silent()`; saved TDMS could therefore be restored.
- v137 changes only the diagnostic object: both branches now reach the existing
  full fail-silent helper. Static source/ELF review verifies this shared tail;
  v136 debug whitelist object remains byte-identical.

None of these versions has been launched. This is offline review history, not
hardware evidence or authorization.
