# v119 LCD live result — 2026-07-21

Accepted instrumentation/GPIO performance baseline. RAM-only full payload verification passed. Dev `0525:a4aa`, `fast=0` throughout.

- idle: zero update rates/failures, CPU 100% idle, 43.4 C;
- 10 Down + 10 Up: 20 REQ/s, 17 PRES/s, 32 FLUSH/s, 248 kpix/s, 3 unchanged/s, zero failures, CPU 100% busy;
- these are command-mode request/presentation rates, not VSYNC FPS;
- controlled recovery returned hwstub 4.3;
- all 12,692 bytes compared equal, SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.

No `fast-on`, `sdprobe`, DAC test, card write, or NAND operation was performed.
