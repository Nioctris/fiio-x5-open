# USB mode selector v125 — sequential eight-microframe grouping

Date: 2026-07-21

Status: **offline-verified, packaged, never launched**.

## Live evidence selecting this fix

v124 proved that clocks are correct while audible microjumps at 88.2/96 kHz coincide with discarded HS groups. At 88.2 kHz `badgroup/dropped` rose 59→101 in ten seconds. At 96 kHz `badgroup/dropped` rose 55→97 and `badpkt` 27→48. The near-exact 2:1 ratio at 96 kHz means completion-time frame-number sampling classified ordered endpoint completions as alternating 7/9 groups; the ninth 48-byte packet also overflowed the 416-byte group buffer. 44.1/48 remained stable. v124 recovered with all 12,692 protected bytes exact.

## Single bounded change

v125 retains v124's formats, clocks, UAC2 descriptors, MPS52/125-us scheduling, 128-entry ring, prebuffer policy, diagnostics, DAC settings, UI, storage and recovery.

The HS callback no longer uses `usb_drv_get_frame_number()` to decide a group boundary. At `bInterval=1`, each ordered endpoint completion corresponds to one 125-us transaction, so every eight consecutive completions form exactly one 1-ms ring entry regardless of phase relative to the racy 1-ms frame counter.

- seven completions never commit;
- completion eight commits and resets the state;
- legal fractional packet sizes accumulate normally;
- one malformed/oversize completion poisons only its current eight-completion group;
- eight maximum 52-byte packets exactly fit the 416-byte buffer;
- nonzero completion status still does not rearm a cancelled endpoint.

Fresh DAC PID: `0525:a4b6`; Windows profile: `RockboxUAC2Sequential`.

## Offline verification

- clean build, `make -q=0`; six inherited unused-function warnings only;
- exact production-header test covers 8-commit, fractional 44/48-byte packets, malformed isolation, 416-byte bound, and sixteen completions→two 8-packet commits;
- prebuffer, X5 Link and compiled UAC2 descriptor tests passed;
- full verifier: `PORT VERIFICATION PASSED`;
- final independent review found no blocker and confirmed callback ordering, bounds, reset, cancellation, one completion per HS transaction and unchanged ring/prebuffer behavior;
- versus v124: text -132 bytes, data/BSS unchanged.

## Hashes

```text
b342a014ac54f02ba3911441019ce629169cb5d3a90c414509a2d375bd1c2dd3  rockbox.elf
fd9c4afb8d972602a9b441126b447019503ea900bc823f914ddc5b6944764395  rockbox.x5
64360e171d7271f0ae72a10d86edd8fb56e5bb9169c580a63faa2f60134ce005  rockbox.zip
```

Sizes: ELF 1,380,248 B; X5 1,145,172 B; ZIP 3,061,100 B.

## RAM-only test contract

1. Confirm hwstub 4.3/JZ4760B and compare all 12,692 protected bytes.
2. Upload/read-compare all 1,145,172 bytes before entry `0x80004000`.
3. Verify healthy Windows `RockboxUAC2Sequential` under `0525:a4b6`.
4. Test active 88.2 kHz first for at least 20 seconds. Capture two live `audio-diag` samples before detach. Require no growth in `badpkt`, `badgroup`, `ringdrop`, `dropped` or `underevents`; user must report no microjump.
5. Repeat active 96 kHz with the same contract.
6. Confirm 44.1/48 briefly only after double-rate success.
7. Stop on severe noise, counter growth, UI/USB loss or scheduler failure.
8. Switch to Dev, then controlled hwstub recovery and full 12,692-byte comparison.

A genuinely absent USB transaction is not independently detectable by completion counting; live counters and listening remain mandatory. Do not infer support for 24-bit, 176.4/192 kHz, DoP or DSD.

No `fast-on`, `sdprobe`, card/NAND write, clock write or unrelated feature belongs here.

`source-current/` is authoritative. The patch uses immutable v124 snapshots where available and immutable v122 snapshots for the microframe files unchanged by v123/v124.
