# USB mode selector v131 — record-only retained-evidence transport test

Date: 2026-07-22

Status: **offline-verified and immutably packaged; never launched**.

v130 completed its only unloaded PLL172 excursion and retained a valid PASS record, but its live `pll172-rec` command always returned `INVALID`. The exact defect was format parsing: target code used `%u %u%c`, while Rockbox's small `sscanf` implements neither `%u` nor `%c`.

v131 changes only the evidence transport:

- replaces that format with a strict bounded manual decimal parser;
- rejects signs, tabs, missing fields, trailing data and `UINT_MAX` overflow;
- adds one `pll172-selftest` command that writes a synthetic checksummed terminal record to retained RAM;
- compile-time `FIIO_X5_PLL172_RECORD_ONLY` makes ARM and GO refuse;
- final linked ELF discards the PLL probe, worker, worker factory, wait-lock, restoration, fail-silent and mutation-state symbols;
- the UDC-reset diagnostic hook is an empty function;
- USB remains hard-locked to Dev `0525:a4aa`, CDC Serial only.

The synthetic record intentionally reports `REFUSED`, error `0x00000100`, token `0x1310c0de`, terminal phase 12 and equal retained/live reset generations. `pll172-record` must download all 63 words/252 bytes, validate both terminal status snapshots and checksum, save the binary, and report `accepting=0`. Non-acceptance is expected: this candidate tests transport, not PLL behavior.

## Explicitly absent from the linked v131 diagnostic

- no reachable ARM/GO excursion;
- no PLL target/rollback worker or polling;
- no AIC/BCLK/I2S/DMA/endpoint/FIFO mutation;
- no audio/UAC/HID/Files/Charge profile;
- no card or NAND command.

Generic full-firmware startup still contains ordinary local audio/storage initialization. Both SD slots must therefore remain empty for the live test.

## Offline evidence

Exact build: `build/usb-mode-selector-v131-package/`.

- strict parser C harness passed valid, malformed and overflow vectors;
- compiled record-only ELF contains selftest/status/record support but none of the forbidden hardware-path symbols;
- compiled USB policy is MSC/HID/Audio/Charge off, Serial on;
- structural/model regressions pass;
- full verifier ends `PORT VERIFICATION PASSED` and ZIP embeds the exact image;
- ELF entry `0x80004000`, MIPS32/o32 soft-float;
- undefined-symbol and NAND-mutation reports are empty;
- only inherited unused-function warnings remain;
- independent reviewer and oracle returned GO for immutable packaging and one record-only RAM run.

## Artifact hashes

```text
9be9c1ba5e0c745de69290a151be44a6f26b7823af4815b2489393a0751115b4  rockbox.elf
98257e21d78ca631d78846ffe07a7bbd88bc184bd1d0438e88c19f29cafafe48  rockbox.x5
f004f5913d92164d4be1ae61a915f66815b324577ed371515bb0232c8e1353fa  rockbox.zip
```

Sizes: ELF 1,380,408 bytes; X5 1,146,184 bytes; ZIP 3,061,602 bytes.

`source-current/` is authoritative. Initial stale-evidence NO-GO reports and the final fresh-build GO reports are retained chronologically under `reviews/`.

## Exactly one RAM-only live contract

1. Keep both SD slots empty, headphones/line-out disconnected and USB physically untouched. Never issue `fast-on`, `sdprobe`, Files, DAC, audio, filesystem, GPIO, ARM or GO commands.
2. Verify all artifact hashes. Confirm safe `fee1:dead`, park and compare all 12,692 recovery bytes to SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.
3. Upload/read-compare all 1,146,184 image bytes before the RAM-only jump to `0x80004000`.
4. Require only Dev `0525:a4aa` CDC Serial and a healthy baseline `ping`/LCD/buttons.
5. Issue `pll172-selftest` exactly once and require `PLL172 SELFTEST TERMINAL`.
6. Issue one bounded `pll172-status`; require valid terminal state 8, phase 12, error `00000100`, 63 words.
7. Issue `pll172-record x5-research/v131-record-live/pll172-record.bin` once. Require a 252-byte file, checksum agreement, status/chunk/status coherence and `accepting=0`.
8. Decode the record and verify token `<TOKEN>`, state REFUSED, error `00000100`, equal reset generations and valid phase complement/checksum.
9. Recover immediately after every outcome. If CDC survives, request controlled `hwstub` once and compare all 12,692 bytes. On CDC loss, use the validated physical-ROM recovery once. Never relaunch v131.

A passing v131 qualifies only the retained-record parser/chunk transport. It does not retroactively accept v130 and does not qualify any PLL, 192-kHz, divider, BCLK, AIC, DMA or playback behavior.
