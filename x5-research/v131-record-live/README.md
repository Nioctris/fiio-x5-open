# v131 record-only parser live result

Date: 2026-07-22

Status: **PASSED — one record-only RAM run completed; do not relaunch. Exact recovery.**

Authorized artifact: `artifacts/usb-mode-selector-v131/rockbox.x5`, 1,146,184
bytes, SHA-256
`98257e21d78ca631d78846ffe07a7bbd88bc184bd1d0438e88c19f29cafafe48`.

## Live result

- Both SD slots remained empty; no ARM/GO/audio/storage command was issued.
- Artifact hash passed. All 12,692 recovery bytes and all 1,146,184 image bytes
  passed complete pre-launch comparison.
- Dev enumerated only as `0525:a4aa`; `PONG tick=7764`.
- The only `pll172-selftest` returned `PLL172 SELFTEST TERMINAL`.
- Terminal status was exactly state 8 REFUSED, phase 12, error `00000100`, token
  `<TOKEN>`, checksum `b4efbd34`, 63 words and live generation 3.
- The corrected parser returned all 63 words. Host status/chunk/status checks
  passed and saved exactly 252 bytes, SHA-256
  `d1f610269a7957028e58b7a47edd7f63fc3a057e55204d8f082e701f94d1b1d3`.
- Decoder phase complement and checksum both passed. `accepting=0` was the
  expected synthetic non-PASS verdict.
- Controlled recovery succeeded; all 12,692 pre/post/audited stub bytes were
  identical, SHA-256
  `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.

Verdict: retained-record decimal parser and 63-word CDC chunk transport are
accepted. v131 is exhausted and must not be relaunched. This validates evidence
plumbing only and does not retroactively accept v130 or qualify PLL/audio.
