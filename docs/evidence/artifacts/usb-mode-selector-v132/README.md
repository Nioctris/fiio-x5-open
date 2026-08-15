# USB mode selector v132 — strict-evidence unloaded PLL172 repeat

Date: 2026-07-22

Status: **offline-verified and immutably packaged; never launched**.

v130's only unloaded PLL172 run reached terminal PASS/error zero and left a valid retained PASS record, but strict live retrieval failed because `%u/%c` were unsupported by Rockbox `sscanf`. v131 repaired and live-qualified the decimal parser plus all 63 record words, without linking a PLL worker.

v132 makes one active change to v130: it uses the v131 strict record parser. The PLL diagnostic, USB lifecycle target and USB manager objects are byte-identical to v130. The target tuple, quiescence, IRQ-atomic generation/target edge, rollback, pre-restore lifecycle gate, UDC fail-silent hook, retained layout and host acceptance rules are unchanged.

`FIIO_X5_PLL172_RECORD_ONLY` is absent. ARM/GO and the full worker are present; the v131 synthetic selftest symbol/string/token are absent from the linked ELF. Runtime remains hard-locked to Dev PID `0525:a4aa`, CDC Serial only.

## Exact equivalence and offline evidence

Build: `build/usb-mode-selector-v132/`.

- v130/v132 `pll172-diag-fiio-x5.o` byte-identical, SHA-256 `3ccf5cac0051e491d976fbf650dcb1160e415637fbb2e9ccaadefa7ac591bc0b`;
- v130/v132 `usb-jz4760.o` byte-identical, SHA-256 `f7336347e61df40ade0a6fa3cc2d41d7d4266aebcd93231dba92cfe7de906433`;
- v130/v132 `firmware/usb.o` byte-identical, SHA-256 `311ccece81a59f718aed37a9ae60f4502c5696ee5df9ffe0e071113b708c043e`;
- normalized fail-silent, preconditions, restore, state match, wait-lock and complete 493-line worker disassembly are exact;
- strict parser C/ELF tests, PLL structural/model tests and compiled Serial-only policy pass;
- full verifier ends `PORT VERIFICATION PASSED`; ZIP embeds the exact image;
- ELF entry `0x80004000`, MIPS32/o32 soft-float, `audiobufend=0x81fff000`;
- undefined-symbol and NAND-mutation reports are empty;
- only inherited unused-function warnings remain;
- reviewer and oracle returned packaging GO and conditional one-run GO.

## Artifact hashes

```text
57824c78098b1cbc68428e771bec63fa2ec1a20ca3b9a0596839a8b6ce2f48ab  rockbox.elf
0c66f6b3471fdc78083085a173af953aa724410821af1b24e4f02a08aeb9edf6  rockbox.x5
d05405269324a0e60dc86006e7eab50ad81fb13d3041413c7e4a21cc54e5b31c  rockbox.zip
```

Sizes: ELF 1,385,084 bytes; X5 1,150,120 bytes; ZIP 3,063,950 bytes.

`source-current/` contains the complete authoritative snapshot, including both new parser/test files. Explicit `/dev/null` additions are included alongside the tracked working-tree patch.

## Exactly one RAM-only live contract

1. Both SD slots empty, headphones/line-out disconnected, USB untouched. No NAND/card operation. Never issue `pll172-selftest`, `fast-on`, `sdprobe`, Files, DAC, audio, filesystem, GPIO or unrelated commands.
2. Verify artifact hashes. Require safe `fee1:dead`; park/read-compare all 12,692 recovery bytes to SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.
3. Upload/read-compare all 1,150,120 image bytes before the RAM-only jump to `0x80004000`.
4. Require only Dev `0525:a4aa` CDC Serial plus healthy ping/UI/buttons/LCD. Any identity/reset/sound/anomaly aborts before ARM.
5. Run `pll172-arm` once, save its token, then run one exact token-matched `pll172-go`. Require `QUEUED`; never retry GO or relaunch v132.
6. Wait at least two seconds. Run one host-bounded `pll172-status`. BUSY/timeout is inconclusive and proceeds to recovery.
7. For terminal status, make one bounded `pll172-require-pass` attempt and save its exit code without suppressing recovery. Require one coherent 63-word/252-byte record and `accepting=1` for positive acceptance.
8. Decode and require state PASS/error zero, unchanged arm/after/live generation, exact tuple, target+rollback fresh/stable qualification, bounded polls, checksum/phase complement and every restoration invariant.
9. Recover after every outcome. If CDC survives, request controlled `hwstub` once and compare all 12,692 bytes. On loss/hard stall, use physical ROM once. Never relaunch v132.

Only a strict `accepting=1` plus exact recovery qualifies the unloaded detached-consumer PLL172 excursion. It does not qualify 192-kHz USB, dividers/BCLK, AIC/DAC, DMA, playback, audio quality or bit-perfectness.
