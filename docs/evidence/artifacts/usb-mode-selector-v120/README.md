# USB mode selector v120 — bounded manual fast-PIO qualification

Date: 2026-07-21

Status: **offline-reviewed manual fast-PIO candidate; not autostart; live result pending**.

Single change over live-measured v119: `fast-on` clears readiness, requires an initialized panel, reinitializes the SLCD controller, performs a no-pixel bounded `slcd_pixel_bus_begin()`/`slcd_pixel_bus_end()` probe that restores GPIO ownership, and marks fast PIO ready only on success. Normal updates retain same-rectangle GPIO fallback after any fast failure. No animation or autostart is enabled.

v119 GPIO navigation baseline: 20 REQ/s, 17 PRES/s, 32 FLUSH/s, 248 kpix/s, zero LCD failures and 100% CPU busy during the workload; full recovery hash passed.

```text
f241b3d63fb8e1c9cd8c62f60e0d3fb85c5d271947992c84c265ffc3bd7d5817  rockbox.elf
3b75b8fe0ec510899fcc8455372fac11ed2fb2d0629e21eac2e0789c115b9e18  rockbox.x5
f478a025a506cea0d45f1f16487061d9186bfdf5babac33d85b4adff15d6d173  rockbox.zip
```

Offline build/verifier and independent review passed. Future live test: launch RAM-only with protected recovery, confirm `fast=0`, issue one `fast-on`, require `fast=1` and zero failures, repeat the exact 10 Down + 10 Up workload, inspect visible correctness/telemetry, issue `fast-off`, then recover and compare the complete stub. No NAND/card writes.
