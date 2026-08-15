# v120 fast-PIO live result — 2026-07-21

**REJECTED — DO NOT RELAUNCH.**

The 1,143,092-byte RAM payload was uploaded and read back completely before execution. It initially enumerated Dev `0525:a4aa` and reported `ready=1 fast=0 failures=0`. The first and only explicit `fast-on` timed out. Dev remained enumerated, but LCD, all CDC monitor requests, and physical buttons became unresponsive. No navigation workload or repeated enable was attempted. WSL ownership was detached and physical ROM recovery requested.

No `sdprobe`, DAC test, Files/card write, or NAND operation was performed. Controlled parked-stub recovery could not be requested after the hang, so no v120 post-run stub hash exists.
