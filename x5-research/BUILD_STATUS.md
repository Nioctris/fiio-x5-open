# FiiO X5 build-status ledger

Last updated: 2026-07-25

This is the canonical build and hardware-status index. Update it in the same
turn whenever a candidate is built, launched, accepted, rejected, abandoned,
or superseded. Artifact READMEs remain the source for exact hashes, commands,
and complete live output.

## Current validated state

| Field | Current value |
|---|---|
| Latest live-validated build | `usb-mode-selector-v121` (UAC2 enumeration + clean 16-bit/48-kHz PCM + exact recovery) |
| Latest completed experimental build | `usb-mode-selector-v123` (good 48-kHz audio/integrity; depletion fix inconclusive at teardown; 88.2/96-kHz artifacts reported; exact recovery) |
| Latest completed diagnostic | `usb-mode-selector-v124` (four-rate telemetry localized double-rate microjumps to racy USB-frame grouping; exact recovery) |
| Latest completed experimental build | `usb-mode-selector-v125` (sequential groups fixed 88.2/96 transport; exact recovery) |
| Latest completed diagnostic | `usb-mode-selector-v126` (live AIC/DMA 16-bit baseline captured; exact recovery) |
| Latest completed experimental build | `usb-mode-selector-v127` (S24_LE/48-kHz direct path sounded excellent, live contract/counters clean, exact recovery) |
| Latest rejected experimental build | `usb-mode-selector-v128` (first S24_LE/192-kHz zero stream hung player/HID; physical ROM recovery required; do not relaunch) |
| Latest rejected experimental build | `usb-mode-selector-v129` (first S24/192 zero stream again hung player/HID; lower bounded PLL did not fix v128; do not relaunch) |
| Latest completed diagnostic | `usb-mode-selector-v130` (one unloaded PLL172 run reached terminal PASS and valid retained record, but strict CDC record retrieval was impossible; inconclusive, do not relaunch) |
| Latest completed diagnostic | `usb-mode-selector-v140-bclk-on` (one physical-reset muted OSS24 BCLK-open/stop strict PASS; exact recovery; exhausted) |
| Latest MCLK diagnostic | `usb-mode-selector-v137-mclk` (register-level MCLK transition/BCLK-stop evidence; no waveform or audio claim) |
| Next hardware discriminator | v145 is the offline read-only AXP192 external-power telemetry candidate; it must qualify connected→physical-unplug→reconnect before any shutdown policy. v146 is separately reserved/unbuilt for one stock-derived backlight midpoint discriminator. v141 DMAC remains blocked and v143 remains reserved for Dev root upload. |
| Current offline storage candidate | `artifacts/usb-mode-selector-v144-files-exit/`: immutable 42-file/41-hash package; raw Back/center Files exit passed offline gates, never launched/not live-authorized |
| Current offline power candidate | `artifacts/usb-mode-selector-v145-power-presence/`: immutable 58-file/57-hash read-only AXP192 presence package; never launched/not live-authorized |
| Current LCD/Dev baseline | `usb-mode-selector-v119` |
| Current Files baseline | `usb-mode-selector-v142-files-ack` for recorder-initialized idle DAC→Files/read-only MSC/remount; v106 remains the dedicated historical Files baseline |
| Current live diagnostic artifact | `artifacts/usb-mode-selector-v140-bclk-on/` (immutable 108/108 package; one accepted narrow live run; exhausted) |
| Live evidence | `x5-research/v140-bclk-on-live/` (immutable 20/20 transcript, strict B241 record and full recovery evidence) |
| Current storage live evidence | `x5-research/v142-files-ack-live/` (44 files/43 non-self hashes; run 3 accepted idle Files lifecycle and exact recovery) |
| Current SD factory candidate | `sd-factory-rockbox-v5`: exact v142 payload; immutable package/deployment plus first authorized cold X-Boot Files/Dev mount, exact recovery and stock return accepted |
| Current SD factory live evidence | `x5-research/sd-factory-rockbox-v5-live/`: one cold run, TF2 absent, no host/scripted write or NAND action; autonomous exact TF1, full recovery, user-observed stock boot |
| Current storage candidate | `usb-mode-selector-v142-files-ack`: immutable 42-file package; run 3 narrowly accepted the idle recorder→Files fix, read-only MSC and Dev remount |
| Execution | After runs 1-2 stopped at TF1 preflight, run 3 passed healthy Dev TF1, idle DAC `a4b6`, Files `a4af` with `exclusive_enabled=1`/`acks_remaining=0`, exact 122191872×512 MSC/sector0, and Files→Dev remount |
| Recovery | v142 controlled recovery passed three times; every audited/pre/post parked-stub file is byte-identical across all 12,692 bytes |
| Last physical/USB state | Normal stock UI with TF1 removed; immediately before stock test, exact `fee1:dead` recovery was verified and detached |
| SD | v142 run 3 passed Dev before/after Files with normalized `det=1` (present), exact 122191872 sectors, FAT32/`55aa` and `<microSD0>` mounted; read-only MSC exposed 62,562,238,464-byte `TF1`, while LUN1 was empty. No `sdprobe`, recording or card write occurred. |
| Host result | v121 bound healthy Windows `usbaudio2`/composite/HID; user reported 16-bit/48-kHz playback “all cool and clear”; 5,500,992 bytes with zero drop/underflow/overflow |
| Resources | 39/39 v106 codecs installed and hash-verified |
| NAND | untouched; no permanent firmware installation |

v108 is the current live-validated GPIO/Dev candidate. v106 remains the
current dedicated Files baseline; Files was not re-enumerated under v108.
v95 remains a historical UI/DAC/Dev baseline.

## Selector build chronology

| Build | Offline | Live result | Status |
|---|---|---|---|
| v80-v94 | See each artifact README | Historical selector bring-up | Superseded |
| v95 | Passed | UI/DAC/Dev/CPU telemetry baseline; cold SD failed | Historical baseline |
| v96 | Passed | Restored stock 24 MHz MSC parent; first launch inconclusive | Superseded |
| v97 | Passed | Fixed cold TF1 initialization, mount, sector read and DAC recording | Accepted SD fix, superseded |
| v98 | Passed | Deferred saved USB mode; warm TF1 DAC test was clean | Accepted, superseded |
| v99 | Passed | Root-aware Dev sync candidate; live mkdir/sync remained unresolved | Superseded |
| v100 | Passed | Forced first-install Dev when `.rockbox` absent; Dev mkdir returned `EINVAL`; Files still failed | Superseded |
| v101 | Passed | FF_DEVPATH mkdir fallback still returned `EINVAL` live | Rejected |
| v102 | Built locally | Direct FAT-root mkdir experiment; never packaged or launched | Abandoned; no artifact |
| v103 | Passed | `X5M1` showed exclusive storage enabled but no CBW completion | Diagnostic, superseded |
| v104 | Passed | `X5M2` proved 31-byte CBW trapped in 512-byte DMA mode-1 receive | Diagnostic, superseded |
| v105 | Passed | 31-byte receive reached INQUIRY; bulk-IN DMA shifted payload and CSW by four bytes | Diagnostic, superseded |
| v106 | Passed | Full BOT/SCSI enumeration, capacity, FAT detection and Windows mount | **Current Files baseline** |
| v107 | Passed; packaged | Dev `0525:a4aa`; GPIO UI worked, but detail text overlapped and extended recovery failed | Superseded by v108 |
| v108 | Passed; packaged | Dev `0525:a4aa`; longest detail label has clean spacing; TF1 mounted; prompt recovery `fee1:dead` | **Current accepted GPIO/Dev candidate** |
| v109 | Passed; packaged | Dev `0525:a4aa`; 300 read-only AXP192 samples across Pair 1/empty/Pair 2 were identical zero values; prompt recovery `fee1:dead` | Accepted negative diagnostic; classifier remains `UNKNOWN` |
| v110 | Passed; packaged | Dev `0525:a4aa`; attempted `old_95|0x03`, readback failed, transaction aborted before ADC enable; exact baseline and recovery restored | Inconclusive: later stock audit found mandatory `0x95[7]` absent; keep `0x95` read-only |
| v111 | Passed; packaged | Dev `0525:a4aa`; 624 samples/two boots restored exactly; GPIO2 separates empty/connected but Pair 1/Pair 2 overlap | Accepted diagnostic; pair classifier remains `UNKNOWN` |
| v112 | Passed; packaged | Dev `0525:a4aa`; repeated square-wave clicks/crackle, disturbed GPIO2, and persistent DAC buzz after hwstub recovery until reboot | **Rejected; do not relaunch** |
| v113 | Passed; packaged | Dev `0525:a4aa`; no-tone recovery ran mixer reset/audio close, returned `fee1:dead`, and user confirmed silence with Pair 1 connected | **Accepted recovery fix** |
| v114 | Passed; packaged | Pair 1 x1, Pair 2 x2: exact restore/recovery; Pair 2 response reproduced, Pair 1 decayed toward same range | Bounded diagnostic complete; **UNKNOWN** |
| v115 | Passed; packaged | Dev mounted TF1; full `0x3194` stub SHA/cmp identical before/after prompt recovery to `fee1:dead` | **Accepted prompt protected recovery; long soak pending** |
| v116 | Passed; packaged | Fresh no-tone plus controlled local MP3/WAV: no clicks/distortion/lockup; PA25 commanded, PB25 untouched, full-stub recovery hash exact | **Accepted MP3/WAV + pin/recovery; line-out/other codecs pending** |
| v117 | Passed; packaged | Not launched: fixed-gain DAC + Consumer HID + transactional X5 Link, final adversarial rereview found no offline blockers | **Offline-only; superseded offline by v118; v116 remains live baseline** |
| v118 | Passed; packaged | Not launched: adds 16-bit stereo 88.2/96 kHz, 384-byte MPS, fresh `0525:a4b1`; recorder transitions serialized | **Offline USB baseline; Windows/hardware/recovery pending** |
| v119 | Passed; packaged | Dev `0525:a4aa`: GPIO idle clean; 10 Down + 10 Up measured 20 REQ/s, 17 PRES/s, 32 FLUSH/s, 248 kpix/s, zero failures and 100% busy CPU; full 12,692-byte recovery hash exact | **Accepted instrumentation/GPIO performance baseline** |
| v120 | Passed; packaged | RAM-only Dev `0525:a4aa`; full upload/readback passed; first explicit `fast-on` timed out and left LCD, CDC and buttons unresponsive while USB remained enumerated | **Rejected; do not relaunch; physical ROM recovery required** |
| v121 | Clean build, focused compiled-descriptor test, full verifier and final review passed; packaged | Full RAM upload/readback; healthy `usbaudio2`/composite/HID; clean 16-bit/48-kHz PCM, zero transport errors; exact full recovery | **Accepted UAC2 enumeration + 48-kHz PCM + recovery; other rates pending** |
| v122 | Clean build, descriptor/state-machine tests, full verifier and final review passed; packaged | Full RAM upload/readback; healthy Windows; live MPS52/interval1; clean 48-kHz audio; 1,058,265 packets with integrity counters zero but 3 depletion events; exact recovery | **Accepted microframe enumeration/descriptor/48-kHz packet integrity/recovery; zero-depletion stability pending** |
| v123 | Clean build, prebuffer/microframe/descriptor tests, full verifier and final review passed; packaged | Run 1 unqualified; run 2 good audio, final 48-kHz 310,198 packets with all integrity counters zero but one teardown depletion; 88.2/96-kHz sampling artifacts reported; exact recovery twice | **48-kHz audio/integrity accepted; zero-depletion policy inconclusive; 88.2/96 kHz unqualified** |
| v124 | Clean build, HID parser/clock tests, full verifier and final review passed; packaged | 44.1/48 stable; 88.2 `badgroup` 59→101; 96 `badgroup` 55→97 and `badpkt` 27→48 in 10 s; correct clocks; audible microjumps; exact recovery | **Accepted diagnostic; proves racy completion-time USB-frame grouping; superseded for playback** |
| v125 | Clean build, exact grouping/prebuffer/X5 Link/compiled-descriptor tests, full verifier and final review passed; packaged | Full upload/readback/Windows; 88.2 zero over +169,245 packets and sounded OK; 96 session 8,778,752 packets with all in-DAC errors zero; exact recovery | **Accepted double-rate transport fix; final explicit 96 subjective verdict not collected** |
| v126 | Clean build, parser/microframe/prebuffer/compiled-descriptor tests, full verifier and final review passed; packaged | Active 48/96: OSS16/PACK16=0, SWDH32/DWDH16, 16-byte unit, DTAR `0x10020034`; all counters zero; exact recovery | **Accepted AIC/DMA baseline diagnostic; superseded for playback by v125** |
| v127 | Clean build; S24 vectors, lifecycle/ownership, microframe, compiled-descriptor and full verifier passed; three review passes resolved DMA ownership/stale IRQ/lock/idempotence blockers; packaged | Active OSS24/DWDH32/DS32; 416,017 packets with every in-stream error/depletion counter zero; user reported exceptionally good sound; exact recovery | **Accepted first true S24 transport/AIC/DMA path at 48 kHz; low bits not digitally attested; visualization pending** |
| v128 | Clean build; HS192/FS48 rate policy, 150/294-byte MPS, 1,200-byte grouping, clock/lifecycle/descriptor tests and full verifier passed; final review GO; packaged | First zero S24/192 alt1 immediately hung UI/HID; USB later disappeared; physical ROM recovery restored exact stub | **Rejected; do not relaunch. Suspect unbounded PLL1 516-MHz lock wait, not proven** |
| v129 | Clean build; lower 172-MHz tuple, bounded new/rollback lock polls, fail-silent rollback, alt1 rejection tests and full verifier passed; final rereview GO; packaged | First zero S24/192 alt1 again hung UI/HID immediately; HID timed out; physical ROM recovery restored exact stub | **Rejected; do not relaunch. Lower PLL alone did not fix v128** |
| v130 | Corrective lifecycle/evidence work, clean build, exact tests/verifier/disassembly, immutable artifact and live-contract reviews passed | One run: terminal PASS/error 0; strict record command returned INVALID; retained post-recovery record valid; exact recovery | **Inconclusive/not accepted; one-shot exhausted; do not relaunch** |
| v131 | Strict manual decimal record parser, synthetic terminal record, ARM/GO compile-time refusal; final ELF excludes PLL hardware paths; tests/verifier/reviews passed; packaged | One selftest returned all 63 words/252 bytes, expected REFUSED/error 0x100/accepting=0; exact recovery | **Accepted record transport; exhausted; do not relaunch** |
| v132 | Exact v130 hardware objects plus accepted v131 parser; tests/verifier/object equivalence/reviews passed; immutable artifact packaged | One ARM safely REFUSED `err=0x20`; PLL1 inherited off; no GO/mutation; exact recovery | **Inconclusive; exhausted; do not relaunch** |
| v133 | Exact v130/v132 PLL+USB objects; two read-only CPPCR1 samples and terminal raw-baseline host attestation; immutable artifact/reviews pass | One physical-reset run: strict PASS/error zero, 63-word record, exact restoration/recovery | **Accepted unloaded PLL172 only; exhausted; do not relaunch** |
| v134 | Normal + bootloader offline build, host/model/parser/compiled tests and full verifier passed | Never launched | **Offline rejected before packaging:** review found generic restore cleared STPBK/BCLK before restored I2SCDR validation; build dirs immutable, do not package/launch |
| v135 | Corrected STPBK-held core restoration; normal + bootloader build, host/model/parser/decoder/compiled tests and full verifier passed | Never launched | **Offline superseded before packaging:** review required an in-code monitor whitelist; build dirs immutable, do not package/launch |
| v136 | v135 PLL object unchanged; Dev monitor whitelisted before sync/filesystem; normal + bootloader build, host/model/parser/decoder/compiled tests and full verifier passed | Never launched | **Offline superseded before packaging:** review found timeout/ambiguity did not explicitly reassert fail-silent; build dirs immutable, do not package/launch |
| v137 | v136 monitor object unchanged; timeout/ambiguity explicitly fail-silent; normal + bootloader build, host/model/parser/decoder/compiled tests, full verifier and package review passed; immutably packaged | One physical-reset RAM-only MCLK /7 run: exact raw preflight, token `<TOKEN>`, strict v2 phase-18 PASS/error zero/qualification `0xf`, exact recovery | **Accepted only for register-level MCLK/BCLK-stop transition and restoration; exhausted, do not relaunch.** No waveform/audio/BCLK-divider/AIC/DMA/UAC claim. |
| v138 | New BCLK-divider-only stage: MCLK `/7`/STPBK staging then only `AIC_I2SDIV` `/2`→saved `/4`; normal + bootloader build, BCLK host/model/parser/decoder/compiled tests, full verifier and independent package review passed; immutably packaged (88/88 manifest entries) | One physical-reset RAM-only run: exact four-register preflight, token `<TOKEN>`, strict BCLK v1 phase-26 PASS/error zero/qualification `0x3f3f`, exact recovery | **Accepted only for register-level stopped-BCLK divider transition/restoration; exhausted, do not relaunch.** No waveform/audio/AIC/DMA/UAC/192-kHz claim. |
| v139 | OSS24-only successor: retain v138 PLL172 `/7`, stopped-BCLK `/2` staging; then only `AIC_CR.OSS` `16→24→16` with PACK16 clear and TX FIFO empty; normal + bootloader build, host/model/decoder/structural/compiled tests, full verifier and package review passed; immutably packaged (99/99 manifest entries) | One physical-reset RAM-only run: exact five-register preflight, token `<TOKEN>`, strict O241 phase-34 PASS/error zero/qualification `0x3f3f3f3f`, exact recovery | **Accepted only for software-attested stopped-BCLK OSS16→OSS24→OSS16 register transition/restoration; exhausted, do not relaunch.** No waveform/audio/AIC-DMA/FIFO/UAC/192-kHz claim. |
| v140 | BCLK-on successor: restage v139 PLL172 `/7`, BCLK `/2` and OSS24, then only `AIC_I2SCR.STPBK` clear→set under mute, `ERPL|TDMS=0`, empty FIFO, inactive DMA and read-only stock pinmux proof; strict target/host CR/LF-only framing rejects trailing whitespace/noncanonical chunks; normal + bootloader builds, B241 host/model/decoder/structural/compiled tests, full verifier and independent package review passed; immutably packaged (108/108) | One physical-reset RAM-only run: exact preflight, token `<TOKEN>`, strict B241 phase-42 PASS/error zero with BCLK-open/stopped qualification `0x03ff03ff`, exact recovery | **Accepted only for software-attested muted STPBK clear→set register gating; exhausted, do not relaunch.** No waveform/analog/audio/SDATA/DMA-FIFO transfer/UAC/storage/192-kHz/bit-perfect claim. |
| v141 | Documentation review only; no source, build or artifact. JZ4760 manual and JZ4760B AN01 do not prove descriptor-register access/retention with the channel clock off, nor complete B-specific DCKE/DCKES/DCKEC/EN/NDES/request/doorbell ordering. | Never launched | **Blocked/deferred; number reserved, no implementation or authorization.** Any later DMAC experiment requires new primary evidence and a new unused version. |
| v142 | Reconstructed effective v125 baseline, then changed only recorder exclusive-storage lifecycle: serialize START/STOP against Files, cancel raced transients, stop/drain/finalize/close before exact ACK, and wait through disconnect. Normal + bootloader builds, focused race model, full verifier, 615-object comparison (only `fiiox5_usb_ui.o` differs), ELF/ABI/undefined/NAND/direct24/PLL audits, corrected source rereview and final package gate passed; immutably packaged (42 files/41 non-self hashes). | Runs 1-2 safely stopped at failed TF1 preflight. Run 3 passed full upload, healthy Dev TF1, idle DAC initialization, DAC→Files exact requested/enabled/zero-ACK state, read-only MSC capacity/FAT32 sector0/LUN1, Files→Dev remount and third exact recovery. | **Accepted narrowly for idle recorder-initialized Files lifecycle, read-only MSC/remount and prompt recovery.** Active recording, writes, native Windows, soak, Dev top-level mkdir and factory cold boot remain unqualified. Exact v142 may be used only as input to a separately built/reviewed factory v5. |
| v143 | Number reserved for the separate Dev FAT namespace/top-level mkdir and upload defect. v101 failed live and v102 was abandoned before launch; no robust v143 design, source, build or artifact exists. | Never launched | **Reserved/unbuilt.** Must not be combined with Files-button, backlight or power-policy work. |
| v144 | v142-based Files local-exit candidate. Exact single scope: bypass the irrelevant saved HID-action path in exclusive Files, consume raw X5 buttons, and let exact Back-release or center-release request the existing one-shot asynchronous switch to Charging. Counted ACKs, recorder close/wait, USB teardown, exclusive release/remount and save-after-real-disconnect remain unchanged. Focused tests, normal + checked bootloader builds, full verifier, ELF/ABI/undefined/NAND audits and independent post-build review passed; same-day control proves only `usb_screen.o` differs across 615 app objects and zero of 126 boot objects differ. Corrected provenance/manifests and final immutable-copy gate passed; packaged 42 files/41 non-self hashes at `artifacts/usb-mode-selector-v144-files-exit/`. Analysis: `x5-research/v144-files-exit-analysis/`. | Never launched. Application `build/usb-mode-selector-v144-files-exit/`; valid bootloader `build/fiiox5-bootloader-v144-files-exit-b/`. The similarly named non-`-b` directory is an excluded normal build caused by unsupported `--type=boot`; copy-source transcript proves no package file came from it. | **Offline-only immutable candidate; not accepted live and not hardware-authorized.** Remaining gate is separate RAM/live authorization for physical Back/center, settings persistence, remount/integrity and exact recovery. |
| v145 | Read-only AXP192 external-power diagnostic. It reuses the one existing serialized register-`0x00` read and retains a bounded RAM chronology: read error→UNKNOWN, physical ACIN/VBUS bit 7/5→PRESENT, only exact successful `00/01`→ABSENT, every other value→UNKNOWN. Argument-free Dev CDC GETs copy retained state only; returned charger flags, `usb_detect()`, backlight, classifier-driven shutdown, storage and NAND behavior are unchanged. Focused classifier/record/reply-bound tests and full verifier pass. Relative to v144 only `power-fiio_x5.o` and `debug-fiio_x5.o` differ among 615 app objects; all 126 checked bootloader objects and binaries are identical. Initial package review blockers for exact test/I2C dependencies and wording were corrected; final 58-file/57-hash manifest and immutable-copy audit passed at `artifacts/usb-mode-selector-v145-power-presence/`. Analysis: `x5-research/v145-power-presence-analysis/`. | Never launched. Application `build/usb-mode-selector-v145-power-presence/`; checked bootloader `build/fiiox5-bootloader-v145-power-presence-b/`. Output hashes: X5 `a7589f62...dc30`, ELF `5821b06f...83a2b`, ZIP `8ec9e303...42cf`. | **Offline-only immutable diagnostic; not live-accepted and not hardware-authorized.** It inherits but does not accept v144 Files. A later Dev-only RAM run must retain connected→physical-unplug→reconnect and exact recovery; any non-`00/01` unplug raw, error, loss or reset is inconclusive. No 20-minute timer or v145 power-presence shutdown policy exists. |
| v146 | Reserved design only for one bounded stock-derived PWM1 midpoint transition. Offline stock v2.0 reverse engineering proves table requests `5,8,14,24,34,46,58,70,84,100`, literal `TDFR1=240`, `/110` duty arithmetic and exact `TDHR1=230,223,210,188,166,140,114,88,57,22`. The plan uses only `22→114→22` through the stock stop/reset/restart envelope, exact preflight/ownership/retained restoration, and keeps generic `HAVE_BACKLIGHT` disabled. Analysis: `x5-research/v146-backlight-analysis/`. | No source, build, artifact, launch or authorization. | **Reserved/unbuilt.** First future run can qualify only a visual/software midpoint and exact restoration; full sweep, generic non-DAC fade, LCD sleep, waveform and shutdown remain later candidates. |

## v143 reservation and v144 Files local-exit candidate

- Date: 2026-07-25. v143 remains reserved for the independent Dev root
  mkdir/upload problem; it has no source, build, artifact or live authorization.
- v144 uses accepted v142 behavior as its baseline and changes only exclusive
  Files input handling. Files must consume raw X5 events regardless of the
  saved generic HID setting, recognize only exact Back/Select releases, and
  request Charging once through `usb_set_mode()`.
- The existing sequence ACK remains before the input loop. No direct return,
  fabricated disconnect, extra ACK, storage mount/unmount or recorder change is
  allowed. Existing Charging persistence occurs only after the real disconnect
  returns from the loop and must be declared as a possible settings write in a
  future live contract.
- Verified build paths are `build/usb-mode-selector-v144-files-exit/` and
  `build/fiiox5-bootloader-v144-files-exit-b/`. The earlier non-`-b`
  `fiiox5-bootloader-v144-files-exit` directory used unsupported `--type=boot`,
  selected a normal application build and is excluded from every boot/package
  claim.
- Focused compiled predicate and four-order lifecycle tests, v142 recorder
  regression, full verifier, ZIP equality, ELF/soft-float/undefined/NAND audits
  and `make -q` pass. Normal warnings are the same six inherited unused helpers;
  checked bootloader warnings add only inherited `wheel_sample`.
- A same-day v142 control has 615/615 common application objects with only
  `apps/gui/usb_screen.o` different; 126/126 bootloader objects are identical.
  Application ELF/X5/ZIP hashes are `305efb19...57f8a`,
  `18d76c83...f7b18`, `87636779...3029`; checked bootloader ELF/bin hashes are
  `54310eb8...1259d`, `cd74e4cc...60d0`.
- Independent post-build review returned GO for offline packaging. The first
  stage review then blocked provenance because the erroneously normal build was
  byte-identical to the intended normal build; a command-level copy transcript
  recopied only from the canonical normal and `--type=b` paths and closed that
  blocker. Corrected review, final 42-file/41-hash gate and recursive immutable
  copy audit passed. Artifact: `artifacts/usb-mode-selector-v144-files-exit/`.
- v144 remains offline-only and never launched. Hardware and any factory
  successor require separate authorization; live exit may save settings after
  the real disconnect/remount and therefore is not a read-only v142-equivalent
  claim.

## v145 read-only AXP192 power-presence candidate

- Date: 2026-07-25. v145 is the next isolated diagnostic and inherits v144
  source without exercising or accepting Files. v142 remains the live Files
  baseline; v143 remains reserved/unbuilt for Dev mkdir/upload.
- Exact classification is frozen: failed read UNKNOWN; successful register
  `0x00` with ACIN/VBUS presence bit `0x80/0x20` PRESENT; only exact `0x00` or
  `0x01` ABSENT; every other successful value UNKNOWN. Exhaustive result is
  62 UNKNOWN, 2 ABSENT and 192 PRESENT.
- `power_input_status()` still performs one AXP read and returns the exact
  inherited charger flags. v145 adds only an eight-segment ordinary-RAM record,
  an independently retained completed ABSENT interval, and argument-free
  `pwrpresence`/`pwrsegments` CDC GETs. It adds no I2C transaction or PMIC write.
- Clean build paths are `build/usb-mode-selector-v145-power-presence/` and
  `build/fiiox5-bootloader-v145-power-presence-b/`. Focused tests, fresh full
  verifier, warning review, ZIP equality, ELF/ABI/undefined/NAND audits and two
  post-build reviews pass. Exactly `power-fiio_x5.o` and `debug-fiio_x5.o`
  differ across 615 app objects; 126/126 boot objects and both boot outputs are
  byte-identical to v144.
- Application hashes are ELF `5821b06f...83a2b`, X5
  `a7589f62...dc30`, ZIP `8ec9e303...42cf`; checked bootloader ELF/bin remain
  `54310eb8...1259d` / `cd74e4cc...60d0`.
- The first package review blocked missing exact focused-test headers, the
  modified direct I2C backend and overbroad shutdown wording. All four sources
  were copied/provenanced, packaged-source tests passed, and the wording now
  distinguishes inherited generic power-off machinery from absent
  classifier-driven policy. Corrective review, final 58-file/57-hash gate and
  recursive read-only copy audit passed. Immutable artifact:
  `artifacts/usb-mode-selector-v145-power-presence/`.
- v145 remains never launched and not authorized. Physical unplug values and
  reconnect retention are unknown. Any later run stays Dev-only, requires fresh
  RAM upload/readback and exact recovery, and is inconclusive unless the complete
  unplug interval consists solely of successful `00/01` samples. No USB
  detector, idle timer, backlight or v145 presence-driven shutdown changed.

## v139 OSS24-only live result

- Design date: 2026-07-22; offline package and one authorized live run: 2026-07-23. Single mutation after accepted v137/v138 staging:
  with MCLK `/7`, I2SDIV `/2`, STPBK and mute retained, change only
  `AIC_CR.OSS` from 16 to 24 and restore the OSS field to 16 before BCLK/MCLK/
  PLL/GPIO restoration. PACK16 is required clear; replay, DMA, FIFO write/flush,
  BCLK start, UAC, storage and NAND are forbidden.
- Build paths: `build/usb-mode-selector-v139-oss24/` and matching
  `build/usb-mode-selector-v139-oss24-bootloader/`; immutable offline package
  is `artifacts/usb-mode-selector-v139-oss24/` (99/99 manifest entries), and
  analysis is `x5-research/v139-oss24-analysis/`. Normal image is 1,153,128 bytes,
  SHA-256 `07b45809436505ec7cc6f3a77b15ac686b11f4bd48f0fa62c59a5dadd7063d8d`;
  normal ELF/ZIP hashes are `cc4e730ca529692ee73ef5031523efe03f836593cfcee0a9d6c213e5b29e992c` /
  `1e13da8767ae9e6ca64d5c78680399af19b0dada050184f167531a9550f2a581`.
  Matching bootloader ELF/bin hashes are
  `6f3f5cdf01176194d67e8d734dd29c947c11c8e670c283264e0baf4d0c52f64b` /
  `406411cee3f859729917ec2b89675349dbced472a7b8e928286477a82bf5a131`.
- Offline: OSS24 preflight/decoder/model/structural/compiled/parser tests and
  full verifier pass. Entry is `0x80004000`, MIPS32/o32 soft-float, with no
  undefined or NAND-destructive symbols. Package review corrected and rechecked
  terminal phase 34 before the immutable copy.
- Live: after physical ROM reset and empty-card/disconnected-analog gate, full
  image upload/readback and full parked-recovery precheck passed. Dev preflight
  was exact for `CPPCR1/I2SCDR/I2SCR/I2SDIV/AIC_CR` =
  `480900c5/c000000e/00000010/00000003/010c4000`, FIFO `0/0`. One ARM token
  `<TOKEN>` and one matching GO yielded O241 v1 sequence 1 PASS at phase 34,
  error zero, USB generation `3->3`, target `AIC_CR=01240000`, quiescent
  OSS16 restore `010c0000`, qualification `3f3f3f3f`, and exact final baseline.
  Immediate recovery returned `fee1:dead`; pre/post/audited 12,692-byte hwstub
  files are identical. Evidence: `x5-research/v139-oss24-live/` (24/24
  manifest entries).
- Required evidence: distinct retained-record schema must capture target and
  quiescent-restored raw AIC_CR plus two target/restore qualifications. Any
  mismatch/reset stays muted/external/STPBK until immediate recovery.
- Status: accepted only for software-attested stopped-BCLK OSS field
  transition/restoration. v139 is exhausted and must not be relaunched. Its
  immutable artifact retains historical pre-launch wording; do not alter it.
  Any future experiment requires a new versioned, reviewed and separately
  authorized candidate.

## v141 documentation gate and v142 Files-ACK candidate

- Date: 2026-07-24. v141 is reserved for the proposed DMAC descriptor-register
  diagnostic but is blocked before implementation: the primary JZ4760 manual
  opens the channel clock before configuration, while JZ4760B AN01 only names
  `DCKES/DCKEC` and does not prove clock-off register access, retention or the
  required request/doorbell ordering. No v141 source, build, package, live
  authorization or hardware action exists.
- The same date's SD diagnosis proved TF1 healthy in Dev (`122191872` sectors,
  readable FAT32 sector zero/`55aa`, `<microSD0>` mounted), while Files after
  DAC initialization showed `exclusive_requested=1`, `exclusive_enabled=0`,
  `acks_remaining=1`. The recorder queue was broadcast-registered but lacked
  the required `SYS_USB_CONNECTED` lifecycle/ACK handler. Exact running payload
  version was not recoverable from the card; no requested FLAC bytes were
  written because Dev top-level creation still returned `EINVAL`.
- v142 reconstructs the accepted v125 behavior baseline: recorder-enabled
  16-bit UAC2 at 44.1/48/88.2/96 kHz, PID `0525:a4b6`, HS MPS 52 and sequential
  eight-completion grouping. Current config/USB-audio/host inputs were restored
  from immutable v119/v122/v124/v125 provenance. A pre-fix reconstruction and
  v142 each contain 615 objects; 614 are byte-identical and only
  `apps/fiiox5_usb_ui.o` differs.
- Single change: keep the recorder queue broadcast-enabled; serialize
  STARTING/STOPPING publication plus private queue posts against a Files lock;
  cancel a transient command if CONNECT was already ahead; stop/drain/finalize,
  `fsync` and close any active WAV before acknowledging the exact sequence;
  then perform no recorder disk activity until `SYS_USB_DISCONNECTED`. Close
  and finalization failures become terminal errors before ACK.
- Final clean build paths: `build/usb-mode-selector-v142-files-ack-final/` and
  `build/fiiox5-bootloader-v142-files-ack-final/`. Normal ELF/X5/ZIP hashes are
  `4e6ec3382b308426fff6e740e0a13dc86c1ca26f461785aaa997105655a5bfa3` /
  `23c201c5cd89f5fa5586521e5f67b039f8e445f4b8cc3dcfba09a02ad2ea6bb1` /
  `8d64a9ff6e6e876fd7b79de032ae79a0a610b12816c5eaf2813c67ea2fa977be`;
  sizes are 1,380,380 / 1,145,716 / 3,046,629 bytes. Checked bootloader ELF/bin
  hashes are `e055b4f072ef9818a91b388f2de518a0d4626ad24963113edb5ab4893de27ddf` /
  `0b9b21346c9ccc29d6c8bd6684eaee2676fca1ac705a9e456ab3269dcd91980f`.
- Offline: focused source/interleaving tests and full `verify-port.py` pass;
  application entry is `0x80004000`, ABI is MIPS soft-float, undefined and
  NAND-mutation symbol sets are empty, ZIP embeds the exact X5 image, and final
  ELF has no direct24/PLL/MCLK/BCLK/OSS24/DMAC diagnostic symbols. Independent
  rereview closed the stale-STARTING race and returned SHIP for offline
  packaging. The final clean 42-file/41-hash gate passed and the immutable
  package is `artifacts/usb-mode-selector-v142-files-ack/`. Analysis is
  `x5-research/v142-files-ack-analysis/`.
- Live run 1: from physical ROM, the validated DDR/hwstub chain, exact load-
  address self-test, full parked-recovery precheck and all 1,145,716 v142 bytes
  uploaded/read-compared successfully. Dev `0525:a4aa` appeared, but its
  mandatory read-only TF1 gate returned `det=0`, PF7 latch high, `init=0`,
  `init_rc=-2`, `blocks=0`, no mount and sector0 failure. Per contract, DAC and
  Files were not entered and no `sdprobe`/write/retry occurred. Prompt recovery
  returned `fee1:dead`; audited/pre/post 12,692-byte files match exactly.
- Live run 2: while safe in recovered hwstub, the user confirmed TF1 removal
  for at least three seconds and reinsertion and explicitly authorized the
  unchanged retry. A dropped usbipd attachment caused no device command; after
  reattach, the full recovery precheck and 1,145,716-byte upload/readback passed.
  Dev returned PF7 latch high, normalized card-present `det=1`, `init=1`,
  `init_rc=0` and exact `blocks=122191872`, but sector0 failed `rc=10` and no
  mount existed. DAC/Files and writes were again skipped. Prompt recovery was
  exact for all 12,692 bytes. The earlier run-2 review's claim that `det=1`
  meant absent was corrected from source: `card_detect_target()` returns one
  for present.
- Live run 3: after user confirmation that TF1 was fully inserted/latched and
  explicit authorization, full recovery precheck and 1,145,716-byte upload/
  readback passed. Dev showed normalized present `det=1`, exact capacity,
  valid FAT32/`55aa` sector0 and `<microSD0>` mounted. Idle DAC `0525:a4b6`
  initialized the recorder queue; direct DAC→Files `0525:a4af` produced X5M2
  `exclusive_requested=1`, `exclusive_enabled=1`, `acks_remaining=0`, LUN
  present/exclusive, 512-byte blocks and exact `122191872` count. Linux exposed
  read-only-tested `<BLOCK_DEVICE>` as 62,562,238,464-byte vfat `TF1`; LUN1 was
  empty. A one-sector MSC read was FAT32/`55aa`. Files→Dev restored the exact
  capacity/sector0/mount. Prompt recovery again preserved all 12,692 bytes.
  Evidence and three independent reviews: `x5-research/v142-files-ack-live/`
  (44 files, 43 non-self hashes).
- Status: v142 is accepted narrowly for the idle recorder-initialized DAC→Files
  lifecycle, exact ACK/exclusive storage, read-only MSC, Dev remount and prompt
  recovery. Active WAV finalization/races, playback, writes, native Windows,
  soak, TF2 and Dev root mkdir/upload remain unqualified. The immutable artifact
  README retains historical pre-launch wording. After the user's explicit
  request to place this firmware on TF1, exact v142 is eligible only as input to
  a new separately built/reviewed factory v5. Factory cold X-Boot, autonomous
  mount/recovery and stock boot after card removal remain separate live gates.

## v140 BCLK-on/BCLK-stop OSS24 live result

- Date: 2026-07-23. Single next discriminator after exhausted v137/v138/v139:
  restage target PLL172, MCLK `/7`, I2SDIV `/2` and quiescent OSS24, then clear
  `AIC_I2SCR.STPBK` once and set it again. The active interval requires
  `AIC_CR=01240000`, PACK16 clear, `ERPL|TDMS=0`, mute latches asserted, empty
  TX FIFO, inactive AIC-TX DMA and unchanged stock I2S pinmux. It has two
  100-us-separated BCLK-on samples and two BCLK-stopped samples before OSS16
  restore. No TDMS/replay/DMA/FIFO/PACK16/UAC/storage/NAND mutation or pinmux
  write belongs in the candidate.
- Build paths: `build/usb-mode-selector-v140-bclk-on/` and matching bootloader
  directory. Normal image is 1,154,344 bytes, SHA-256
  `b13b35e60c2755206985fa1bb4bd9740c9b12800004be7e6fb665281c8407964`;
  normal ELF/ZIP hashes are
  `8cb11dc0d5e72530b3a54108ebd4f4470802bb0d6f1d7202a2c79b02c900eeaf` /
  `959ec23121df783243e1c1b58f8753d6c9e58ee021ee337be9b98f75652a5d2e`.
  Bootloader ELF/bin hashes are unchanged
  `6f3f5cdf01176194d67e8d734dd29c947c11c8e670c283264e0baf4d0c52f64b` /
  `406411cee3f859729917ec2b89675349dbced472a7b8e928286477a82bf5a131`.
- Offline: B241 v1 (`0x42323431`) retains an 80-word/320-byte record with raw
  BCLK-on/stopped I2SCR/AIC_CR/AIC_SR/I2SSR samples, two qualifications and
  before/after packed I2S pinmux `0x2cd`; terminal phase is 42. BCLKON command
  and host response framing remove only CR/LF, so trailing argument/response
  whitespace is rejected rather than normalized; each retained-record chunk
  requires the exact decimal offset plus single-space-separated 8-hex words.
  Focused
  preflight/decoder/model/structural/compiled tests, shared parser, normal and
  bootloader builds, ZIP equality, ABI/undefined/NAND audits and full verifier
  pass. Only `pll172-diag-fiio-x5.o` and `debug-fiio_x5.o` differ from v139.
- Live: operator-confirmed physical reset/empty-card/disconnected-analog gate;
  cold `CPPCR1=480900c5`; self-test, full image upload/readback and full parked
  recovery precheck passed. Dev preflight was exact. One ARM token `<TOKEN>`
  and matching GO yielded B241 v1 sequence-1 PASS, phase 42, error zero,
  checksum `4067a339`, live generation `3->3`, BCLK-open/re-stopped
  `I2SCR=00000010/00001010` under OSS24 `01240000` and qualification
  `03ff03ff`. Strict host retrieval and offline replay accept the 320-byte
  record `a50b656794ad174f94b7c45ef2ec51d1516b9e59b911cb0d1f4e871684b6e28c`.
  Immediate recovery returned `fee1:dead`; all 12,692 recovery bytes matched.
  Evidence: `x5-research/v140-bclk-on-live/` (20/20 manifest entries).
- Status: **accepted only for software-attested muted OSS24 STPBK clear→set
  register gating; exhausted and must not relaunch.** The artifact retains its
  historical pre-launch wording. No waveform, analog/audio, SDATA, DMA/FIFO
  transfer, UAC, storage, 192-kHz or bit-perfect conclusion follows. The next
  discriminator requires a new separately reviewed local-DMA isolation
  candidate.

## v138 BCLK-divider-only live result

- Date: 2026-07-22. Single change over accepted/exhausted v137: while its
  reviewed PLL172/7 MCLK staging retains STPBK, write only `AIC_I2SDIV=1` (`/2`),
  qualify CDR/STPBK/divider twice, restore saved `3` (`/4`) and qualify twice
  before MCLK detach/rollback/baseline BCLK or GPIO restoration.
- Build paths: `build/usb-mode-selector-v138-bclk/` and matching
  `build/usb-mode-selector-v138-bclk-bootloader/`. Application image is
  1,151,912 bytes, SHA-256
  `772c01ca53ee43c4585f164950990443ade56cc175aa644cf2cd2d294973e8ca`;
  ELF entry is `0x80004000`, MIPS32/o32 soft-float, undefined/NAND audits are
  empty. Only `pll172-diag-fiio-x5.o` and `debug-fiio_x5.o` differ from v137;
  USB/PCM/audiohw/bootloader objects are byte-identical.
- Offline: BCLK preflight, decoder, structural, fault model (including detach
  and rollback failures), compiled Serial-only Dev test and full verifier pass.
  The immutable package has 88/88 verified entries.
- Live: one authorized physical-reset RAM-only run cold-booted `601a:4760`,
  verified the DDR/hwstub chain and every payload byte, then observed exact
  four-register preflight. One ARM token `<TOKEN>` and matching GO yielded a
  256-byte strict BCLK v1 PASS: phase 26, error zero, USB generation `3->3`,
  target `/2`, restored `/4`, qualification `0x3f3f`, target/rollback locks
  `3/3`, checksum `f169bb51`, and exact captured final state. Immediate recovery
  matched all 12,692 bytes. Evidence: `x5-research/v138-bclk-live/` (26/26
  manifest entries).
- Status: accepted only for the software-attested register-level stopped-BCLK
  divider transition/restoration. v138 is exhausted and must not be relaunched;
  it makes no waveform, analog/audio, AIC/DMA/UAC or 192-kHz claim. v137 must
  not be relaunched.

## v134-v137 MCLK-only sequence

- Date: 2026-07-22. v134 was never packaged/launched; source review found it
  cleared STPBK before restored-CDR validation. v135 corrected BCLK order but
  package review found its unrelated Dev command surface only procedural. v136
  added the pre-dispatch `ping`/`help`/`hwstub`/`mclk172-*` whitelist, but package
  review found TARGET_TIMEOUT/PASS_AMBIGUOUS did not explicitly fail silent.
  All v134-v136 build dirs are immutable and prohibited.
- v137 is the sole current correction at `build/usb-mode-selector-v137-mclk/`
  plus `build/usb-mode-selector-v137-mclk-bootloader/`: it retains v136's
  monitor object and changes only `pll172-diag-fiio-x5.o` so timeout/ambiguity
  enter `pll172_fail_silent()` after stopped-core restoration. Its target and
  boot ELF entry/ABI/NAND/undefined audits pass; all non-diagnostic `.o` files
  compare byte-identically v136→v137.
- v137 image is 1,151,176 bytes, SHA-256
  `b4a9b462fdcccfcbc415e5b7a0bc18f9fe0b48dc8a90997faf2483cf8ab1bd8d`.
  Host/model/parser/decoder/compiled checks, full `verify-port.py`, stage audit
  and independent package review passed. It is immutably packaged at
  `artifacts/usb-mode-selector-v137-mclk/`. Post-copy audit
  verified all 71 manifest entries; an immutable review prose line says 70 and
  is documented in `x5-research/v137-mclk-analysis/artifact-provenance-exception.md`.
  On 2026-07-22 its single authorized physical-reset RAM-only run passed: cold
  and Dev preflights were exact, one token `<TOKEN>` GO returned strict v2
  phase-18 PASS/error zero with MCLK/BCLK-stop qualification `0xf`, and immediate
  recovery matched all 12,692 bytes. Evidence:
  `x5-research/v137-mclk-live/`; its independent live-evidence review passed.
  v137 is exhausted; only a new separately reviewed BCLK-divider candidate may
  follow.

## v133 exact-baseline preflight result

- Date: 2026-07-22. Exact immutable artifact:
  `artifacts/usb-mode-selector-v133/rockbox.x5`, 1,150,312 bytes, SHA-256
  `110e16bf141e33ab47c7764b30c1592621f20c5af6568b85f14c68df82dabbcc`.
  It came only from `build/usb-mode-selector-v133-preflight/`; stale
  `build/usb-mode-selector-v133/` is v132-identical and prohibited.
- Single delta from v132: `pll172-preflight` makes two 100-us-separated,
  read-only CPPCR1 samples and requires raw `0x480900c5`. Compiled preflight
  has two loads and no MMIO store. Host strict acceptance additionally requires
  retained raw `before_cppcr1=0x480900c5`.
- Offline: parser/preflight/model/structure/Serial-only/full verifier, ZIP,
  ABI/NAND audits, critical-object equality and two package reviews passed.
  PLL diagnostic, UDC and USB-manager objects are byte-identical v130/v132.
- Live: user physical ROM/power reset produced `601a:4760`; validated DDR/hwstub
  cold and post-park CPPCR1 reads were `0x480900c5`. All 12,692 recovery bytes
  and all 1,150,312 payload bytes passed full comparison. Dev `0525:a4aa`, ping
  and LCD were healthy. One accepting preflight, one ARM token `<TOKEN>`, and
  one matching GO reached terminal PASS/error zero.
- Live strict record: all 63 words/252 bytes returned; SHA-256
  `b37e5358a18e9561b1b92e71d590b80a1e064bed4c5e3b94fa2ae772a3e15648`;
  checksum `9f410f56`, raw baseline `480900c5`, target `560e0084`, rollback
  `48090084`, qualifications `3/3`, generation `3/3`, `accepting=1`.
- Controlled recovery returned `fee1:dead`; pre/post/audited 12,692-byte hashes
  are exact `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.
  Independent live reviews accept only the unloaded detached-consumer PLL172
  scope. v133 is exhausted and must not relaunch.
- Immutable-artifact provenance exception: a package audit created undeclared
  `source-current/x5-research/__pycache__/x5-control.cpython-312.pyc` after
  manifest creation. The 66 declared entries and exact payload remain verified;
  do not alter/re-manifest the artifact. Evidence is in
  `x5-research/v133-pll172-live/artifact-provenance-exception.md`.
- Next stage requires a new separately reviewed candidate: MCLK with BCLK
  stopped, then BCLK divider, OSS24, local DMA, and only later UAC.

## v132 strict-evidence unloaded PLL172 candidate

- Date: 2026-07-22.
- Single change from v130's hardware contract: replace the broken `%u`/`%c`
  record parser with v131's live-accepted strict decimal parser. Target tuple,
  safety envelope, timing, rollback, lifecycle gates and retained layout remain
  unchanged. `pll172-selftest` is compiled out.
- Preliminary build `build/usb-mode-selector-v132/` passes parser C vectors,
  PLL structural/model tests, compiled Serial-only policy and full verifier.
  Image is 1,150,120 bytes, SHA-256
  `0c66f6b3471fdc78083085a173af953aa724410821af1b24e4f02a08aeb9edf6`.
- Immutable artifact: `artifacts/usb-mode-selector-v132/`, with complete source
  additions and corrected 1,150,120-byte contract. Hash/ZIP/source evidence,
  compiled object equivalence and reviews pass.
- Live: all 1,150,120 payload bytes and all 12,692 recovery bytes verified.
  Dev/LCD were healthy. Exactly one ARM safely returned `REFUSED err=0x20`
  before mutation; no GO or retry was issued. The retained 63-word terminal
  REFUSED record had a valid checksum. Controlled recovery preserved all
  12,692 bytes exactly.
- Read-only post-recovery CPPCR1 was `0x48090006` (`PLL1EN=0`, `PLL1S=0`,
  `PLL1OFF=1`), explaining the refusal versus v130's inherited
  `before_cppcr1=0x480900c5`. v132 is inconclusive and exhausted. A successor
  requires a physical ROM/power-reset bring-up and CPPCR1 preflight.

## v131 record-only retained-evidence transport candidate

- Date: 2026-07-22.
- Single change/hypothesis: repair the deterministic `pll172-rec` parser defect
  without executing or linking the PLL excursion. Replace unsupported Rockbox
  `sscanf` `%u`/`%c` with a bounded manual decimal parser.
- `FIIO_X5_PLL172_RECORD_ONLY` makes ARM/GO return state refusal, exposes one
  RAM-only synthetic terminal record, and lets the linker discard worker,
  target/rollback polling, restoration and fail-silent MMIO functions.
- Executable host-C parser tests cover exact valid input, malformed syntax and
  `UINT_MAX` overflow. Compiled symbol audit proves only record/status/selftest
  support remains; Serial-only Dev policy and full verifier pass.
- Exact build: `build/usb-mode-selector-v131-package/`; immutable artifact:
  `artifacts/usb-mode-selector-v131/`. Fresh ZIP/image equality, parser/Dev/
  structural/model tests, full verifier, ABI/symbol/NAND audits and two final
  reviews pass. Image is 1,146,184 bytes, SHA-256
  `98257e21d78ca631d78846ffe07a7bbd88bc184bd1d0438e88c19f29cafafe48`.
- Live: one record-only run completed with both cards absent and no ARM/GO/
  PLL/AIC/DMA/audio/storage command. One synthetic selftest produced terminal
  REFUSED/error `0x100`, token `<TOKEN>`, and the fixed parser returned all 63
  words/252 bytes with checksum `b4efbd34` and expected `accepting=0`.
  Controlled recovery preserved all 12,692 bytes exactly. v131 accepts the
  evidence transport only; it is exhausted and must not be relaunched.

## v130 Dev-only unloaded PLL172 diagnostic candidate

- Date: 2026-07-22.
- Single discriminator: no UAC/HID/Audio/Files/Charge profile, stream, divider,
  FIFO or DMA. Dev `0525:a4aa` queues one worker-thread excursion from the
  inherited locked PLL1 to raw `0x560e0080` (172 MHz) and exact rollback.
- Runtime is hard-locked to Serial-only Dev before attach. ARM reserves PCM,
  validates idle/recovery/USB/GPIO/DMA state and returns a token; GO replies
  QUEUED, then the worker waits 500 ms before MMIO. Bus-reset generation and
  host-ready state are rechecked immediately before writes.
- Safety scaffolding asserts PA25/PB12 mute, clears AIC replay/TX request, stops
  BCLK and selects EXCLK without changing divider bits. Target/rollback use a
  1,000,000-poll plus 100-ms tick bound and two high samples separated 100 us.
  All terminal mismatch paths re-enter full fail-silent state.
- A 252-byte checksummed/phase-complement record at uncached `0xa1fff000`
  captures before/after reset generation, AIC, DMA, GPIO, context and PLL state;
  host chunk reads recompute the checksum and separately report strict PASS
  acceptance. `PASS_AMBIGUOUS` is non-accepting.
- Initial and clean rereviews found reservation/evidence/failure blockers, a
  saved-IE liveness error and reset-generation races at capture, quiescence,
  pre-restore and terminal boundaries. Final source validates saved pre-mask IE,
  reads back every safety gate, makes generation/readiness through target+CE
  IRQ-atomic, checks again before restore, publishes terminal evidence under IRQ
  mask, includes live generation in both host status reads, and immediately
  reapplies fail-silent from a post-mutation UDC-reset hook.
- Exact packaged build: `build/usb-mode-selector-v130-package/`; immutable
  artifact: `artifacts/usb-mode-selector-v130/`. Model, structural, compiled
  Serial-only and regression tests, ZIP/image equality, full verifier,
  disassembly/MMIO, ABI, undefined-symbol and NAND-mutation audits pass. Two
  independent final audits returned packaging GO.
- Artifact image is 1,150,024 bytes, SHA-256
  `34f1841e1bd03ccfdf7eb7d01d9ad605cbd65df2771788cbc6b9226e94fd22d0`.
  Packaged-artifact review plus the authoritative
  `x5-research/v130-pll172-live/README.md` closure authorized exactly one
  RAM-only Dev diagnostic; no repeated or broader hardware work was authorized.
- Live one-shot result: all artifact and pre-run recovery bytes passed; the full
  image readback passed; Dev `0525:a4aa`, ping, LCD and buttons were healthy.
  One ARM/GO reached coherent terminal state 4 PASS, error zero, checksum
  `4203004b`, live generation 3. The mandatory strict retrieval failed at its
  first chunk with `PLL172REC INVALID`, so acceptance failed and no retry was
  made. Rockbox `sscanf` lacks the parser's `%u`/`%c` conversions, making this a
  deterministic protocol defect.
- Controlled recovery succeeded and all 12,692 pre/post stub bytes matched.
  Read-only post-recovery RAM extraction yielded a valid 252-byte retained PASS
  record: target/rollback both fresh+stable and all requested before/after
  invariants exact. This is supporting evidence only; it cannot replace the
  failed strict live contract. v130 is inconclusive, exhausted and prohibited
  from relaunch. v128/v129 remain prohibited; hardware is safe `fee1:dead`;
  NAND/card untouched.

## v129 bounded lower-PLL S24_LE 192-kHz candidate

- Date: 2026-07-22.
- Single hypothesis: v128 froze in the unbounded PLL1 516-MHz lock wait. v129
  changes only direct HS192 clock/fault containment: PLL1 172 MHz, MCLK div7,
  BCLK div2; fresh PID `0525:a4ba`. It preserves the same 191,964.286-Hz
  LRCLK, descriptors, transport, DMA, buffers, local rates and UI behavior.
- `pll1_init_bounded()` limits both new-lock and enabled-old-PLL rollback to
  1,000,000 polls. Failed lock restores prior CPPCR1, leaves dividers intact,
  resumes/unmutes only after observed rollback lock, otherwise remains silent,
  rejects alt1, releases ownership and never arms isochronous OUT.
- Paths: `build/usb-mode-selector-v129/`, immutable
  `artifacts/usb-mode-selector-v129/`. Image SHA-256
  `8977feaeebde5858fb6d90f3627cf174023dd3f4c83f54ba22f81bee717f145b`.
- Offline: clean final build, all focused/compiled tests and full verifier
  passed; ELF entry/soft-float/undefined/NAND-symbol audits passed. Review found
  and caused repair of disabled-old-PLL unmute; final rereview returned GO for
  packaging and controlled RAM-only zero launch.
- Live: two full upload/readback launches and fresh healthy Windows binding
  passed; the first ended in later physical ROM before streaming. On the second,
  idle HID remained responsive, with cold inherited PLL1 432 MHz and alt0.
- The first required digital-zero S24/192 stream immediately made UI/HID
  unresponsive again. A bounded HID query timed out with no output. No active
  PLL/AIC/DMA snapshot or music was obtained; there was no retry.
- Physical ROM re-entry and the validated DDR/hwstub stage restored
  `fee1:dead`; all 12,692 bytes matched exactly. v129 is **rejected and must not
  be relaunched**. Evidence: `x5-research/v129-s24-192-live/`.
- The lower-PLL-only hypothesis is falsified. Next discrimination must not
  advertise/stream 192 kHz: isolate PLL172 in Dev outside SET_INTERFACE, or
  defer the clock transition to thread context before alt1 acceptance. v127
  remains the accepted direct S24/48-kHz baseline.

## v128 direct S24_LE 192-kHz HS candidate

- Date: 2026-07-21.
- Single feature: extend v127's direct packed S24 sink to exactly 192 kHz on
  actual High Speed. Full Speed truthfully remains 48 kHz. Local
  `HW_SAMPR_CAPS` remains 44.1/48/88.2/96; visualization and all unrelated
  behavior are unchanged. Fresh PID `0525:a4b9`.
- HS contract: MPS150/125 us, eight ordered completions, 1,152-byte nominal and
  1,200-byte maximum packed groups, expanded to 1,536/1,600 bytes in a
  4,096-byte slot. FS contract remains MPS294/1 ms at 48 kHz. Prebuffer remains
  48 one-ms entries; silence is 384 words at HS192 and 96 at FS48.
- Clock: dedicated USB-direct PLL1 516 MHz, MCLK divisor 21, BCLK divisor 2,
  calculated LRCLK 191,964.286 Hz (-186.012 ppm). Direct logical rate is
  separate from local Rockbox indices.
- Every teardown, including prebuffer-only alt1, restores disabled OSS16/
  PACK16=0/SWDH32/DWDH16/DS16BYTE under IRQ exclusion, then restores the
  48-kHz clock outside the IRQ-disabled section before releasing ownership.
- Paths: `build/usb-mode-selector-v128/` and immutable
  `artifacts/usb-mode-selector-v128/`. Image SHA-256
  `7a194e3ccd265652006f0d3b2607161d7b623f21b69e7fbad007d78a63db41c1`.
- Offline: clean final rebuild; S24, 192-kHz microframe, lifecycle, prebuffer,
  X5 Link and compiled-descriptor tests passed; full verifier ended
  `PORT VERIFICATION PASSED`; final independent review found no technical
  blocker and returned GO for offline packaging.
- Live: all 12,692 recovery bytes and all 1,141,640 image bytes passed exact
  pre-launch comparison. Fresh `0525:a4b9` bound healthy Microsoft `usbaudio2`,
  composite and HID children; idle UAC2 telemetry reported 192 kHz.
- The first required digital-zero S24/192 stream immediately made the player UI
  and HID diagnostics unresponsive. The user reported no operation/output;
  both active diagnostic requests failed with HID read errors, so OSS24/DMA/
  clock state was never observed. USB initially remained enumerated, then
  disappeared completely. No music/nonzero stream was attempted.
- Physical ROM re-entry and the validated DDR/hwstub stage restored
  `fee1:dead`; all 12,692 bytes matched exactly. v128 is **rejected and must not
  be relaunched**. Evidence: `x5-research/v128-s24-192-live/`.
- Leading unproven hypothesis: PLL1 request 516 MHz never asserts `PLL1S`, and
  `pll1_init()` waits forever. A future candidate must use one lower validated
  PLL ratio plus a bounded lock timeout/fail-safe restore. FS48, soak and SDATA
  proof remain unqualified; no bit-perfect claim is permitted.

## v127 direct S24_LE 48-kHz candidate

- Date: 2026-07-21.
- Single feature: stereo packed USB S24_LE at exactly 48 kHz, expanded without
  truncation into one low-24-bit 32-bit word per channel and sent through a
  direct AIC DMA sink. UAC2 subslot 3/24; HS MPS42/125 us; FS MPS294/1 ms.
- Direct sink bypasses the 16-bit DSP/mixer, claims exclusive PCM/DMA ownership
  for alt1, uses OSS24/PACK16=0/SWDH32/DWDH32/DS32, starts after 48 ms, and
  provides aligned 1-ms silence on transient depletion.
- Teardown masks IRQ, halts/drains, clears TT/CT/AR/HLT, flushes, restores
  OSS16/PACK16=0, releases ownership and clears suppressed PCM state. Same-alt
  SET_INTERFACE is idempotent. USB recorder is disabled rather than mislabeling
  S24 bytes. Fresh PID `0525:a4b8`.
- Paths: `build/usb-mode-selector-v127/`, immutable
  `artifacts/usb-mode-selector-v127/`. Image SHA-256
  `8f3d07e498b9e83c2f9d73d6201b67bf9b2ad7bb95a38f17e22e16b22dbad54c`.
- Offline: all tests/full verifier passed. First review found ordinary PCM
  ownership; second found stale DMA IRQ, unbalanced locks and repeated-alt
  restart; all were repaired. Final rereview found no blocker.
- Live: full upload/readback and healthy Windows binding passed. Active
  telemetry proved OSS24/PACK16=0/SWDH32/DWDH32/DS32 and physical DTAR
  `0x10020034`; 416,017 packets had every in-stream error/depletion counter
  zero. The user reported exceptionally good sound. The old 16-bit meter stays
  zero by design. End-of-stream teardown recorded one queue-zero depletion but
  no packet/group/ring drop. Exact recovery passed. Evidence:
  `x5-research/v127-s24-direct-live/`.
- Listening cannot attest low eight bits; digital SDATA capture remains
  required before a bit-perfect claim. Local playback restore, FS, soak and
  repeated ownership stress remain pending.

## v126 AIC/DMA contract diagnostic candidate

- Date: 2026-07-21.
- Single change: no audio behavior change; add GET-only HID Feature report ID6
  with read-only AIC control/status and AIC TX DMA registers. Host `dma-diag`
  decodes OSS/PACK16, port widths and transfer unit. `AIC_DR` is never read.
- Rationale: current UAC/DSP/mixer/AIC/DMA path is genuinely 16-bit; merely
  changing descriptors would be fake 24-bit. Stock has a separate OSS24/
  PACK16=0/DWDH32 path. Capture the live baseline before a direct 24-in-32 sink.
- Paths: `build/usb-mode-selector-v126/`, immutable
  `artifacts/usb-mode-selector-v126/`. Fresh PID `0525:a4b7`.
- Offline: all tests/verifier passed; final review found no blocker. Image
  SHA-256 `e50e8e6dfaf3e78fe7556c8024000d6abf5f7c07cb8668dc9a6b5190559f920a`.
- Live: active 48/96 snapshots confirmed OSS16, PACK16=0, SWDH32/DWDH16,
  16-byte transfer units, AICOUT request `0x18`, and physical FIFO target
  `0x10020034`. All packet/group/ring/depletion counters remained zero.
- Controlled recovery matched all 12,692 protected bytes exactly. Next v127:
  separately reviewed direct S24_LE→24-in-32 sink, initially 48 kHz only,
  restoring this exact baseline on stop.

## v125 sequential microframe grouping candidate

- Date: 2026-07-21.
- Single change: replace completion-time frame-number grouping with one 1-ms
  ring entry per eight consecutive HS endpoint completions. Malformed data
  poisons only its current eight-completion group; max remains 8×52=416 bytes.
- No format, clock, AIC/DMA, descriptor, prebuffer, DAC, UI, storage or recovery
  behavior change. Fresh PID `0525:a4b6`.
- Paths: `build/usb-mode-selector-v125/`, immutable
  `artifacts/usb-mode-selector-v125/`.
- Offline: all tests and full verifier passed; final review found no blocker.
  Image SHA-256 `fd9c4afb8d972602a9b441126b447019503ea900bc823f914ddc5b6944764395`.
- Live: full upload/readback and Windows passed. At 88.2 kHz all counters
  remained zero over +169,245 packets/20 s and the user said it appeared OK.
  At 96 kHz all counters remained zero over +501,653 packets/60 s. This is a
  decisive improvement over v124's ~42 dropped groups per ten seconds at both
  rates. Evidence: `x5-research/v125-sequential-live/`.
- Final session: 421,380,096 bytes / 8,778,752 packets with every in-DAC
  packet/group/depletion counter zero. DAC→Dev teardown then recorded 77 ring
  overflows after the mixer stopped; this is lifecycle-only and does not alter
  the preserved in-DAC result.
- Controlled recovery matched all 12,692 protected bytes exactly. Optional
  ordinary-rate regression and explicit 96-kHz subjective verdict remain.

## v124 live clock/AIC diagnostic candidate

- Date: 2026-07-21.
- Single change: no audio behavior change; add a GET-only 64-byte HID Feature
  report with live transport counters and raw read-only `CPPCR1`, `I2SCDR`,
  `AIC_SR`, `AIC_I2SSR`, `AIC_I2SDIV`, plus host-calculated PLL1/MCLK/BCLK/
  LRCLK/ppm. `AIC_DR` is never read. Fresh PID `0525:a4b5`.
- Rationale: 44.1/48 are good while both 88.2/96 have matching artifacts;
  double-rate BCLK/AIC behavior is a better discriminator than blind PLL edits.
- Paths: `build/usb-mode-selector-v124/`, immutable
  `artifacts/usb-mode-selector-v124/`.
- Offline: build/test/verifier passed; final review found no blocker. Image
  SHA-256 `7953c3adb55fa8c7711773a7f8411cc5ef92d41c7ba5b2d39e2f04ab393d569c`.
- Live: full recovery/image precheck and Windows binding passed. GET-only HID
  report ID5 works during playback. First active 48-kHz snapshot: queue 45,
  172,071 packets, every transport/depletion counter zero; raw clock decode
  PLL1 86 MHz, MCLK 12.285714 MHz, BCLK 3.071429 MHz, LRCLK 47,991.071 Hz
  (`-186.012 ppm`). Evidence: `x5-research/v124-clock-diag-live/`.
- Four-rate result: 44.1/48 stable. At 88.2 kHz, `badgroup/dropped`
  rose 59→101 in ten seconds; at 96 kHz they rose 55→97 and `badpkt`
  rose 27→48. Clocks were correct and the user confirmed microjumps.
- Diagnosis: completion-time USB frame-number sampling splits ordered packets
  into alternating 7/9 groups. At 96 kHz each ninth 48-byte packet also exceeds
  the 416-byte group buffer, explaining the near-exact 2:1 relationship.
- Controlled recovery matched all 12,692 protected bytes exactly. Next v125:
  group eight consecutive valid completions independent of frame-number timing.
  No clock write, 24-bit or high-rate extension. `fast-on` prohibited.

## v123 mixer-aware prebuffer offline candidate

- Date: 2026-07-21.
- Single bounded hypothesis: v122's three mixer-depletion events come from
  starting after 16 one-ms entries while JZ4760 consumes 2,048-sample mixer
  frames and prepares two frames synchronously when PCM is stopped.
- Change: target-gated prebuffer threshold 48 entries while PCM is running or
  96 while stopped; the usable ring remains 127 entries. Fresh DAC PID
  `0525:a4b4`; host/verifier/test updates only. Microframe transport, format,
  UAC2 topology, AIC/DMA, HID/X5 Link, UI/storage/recovery remain unchanged.
- Paths: `build/usb-mode-selector-v123/` and immutable
  `artifacts/usb-mode-selector-v123/`.
- Offline: clean build and `make -q=0`; exact production policy test models
  one/two mixer frames at all four rates including doubled 88.2/96-kHz mixer
  frames; microframe and compiled descriptor tests passed; full verifier ended
  `PORT VERIFICATION PASSED`; final review found no source/image blocker.
- Image SHA-256:
  `d70b4e97e6b6ab330ed63d1af2fb742542dc7964230ca841d93eee40aca560de`.
  ZIP SHA-256:
  `6965bbb8b984c49459392058dfcf0b631def372cb10c41d9abd90ce97fcc7037`.
- Live launch: hwstub 4.3/JZ4760B and all 12,692 recovery bytes passed; every
  one of the 1,144,756 image bytes was uploaded/read-compared before the
  RAM-only jump. v123 selected fresh DAC `0525:a4b4`; Windows bound healthy
  Microsoft `usbaudio2`, `usbccgp`, Consumer Control and vendor HID children.
  Evidence: `x5-research/v123-prebuffer-live/`.
- Run 1 was initially interpreted as the requested test, but the user clarified
  it had not been performed. Its transition counters remain evidence only and
  must not reject v123.
- Run 2 relaunched the same immutable artifact after full recovery/image
  verification. Windows binding passed and the user reported good audio while
  testing 48 and 96 kHz. They report the same longstanding sampling artifacts at 88.2 and 96 kHz;
  both double-rate modes are unqualified and the single-session snapshot did
  not preserve them.
- Final 48-kHz session: 7,444,752 bytes, 310,198 packets,
  `statuserr=badpkt=badgroup=ringdrop=dropped=0`, overflow/allocation zero.
  Direct active DAC→Dev teardown drained the queue and recorded one underflow;
  current post-detach telemetry cannot prove whether any earlier event existed.
  Thus 48-kHz audio and transport integrity are accepted, while v123's
  zero-depletion policy is **inconclusive**, not rejected.
- Both controlled recoveries returned hwstub 4.3/JZ4760B and all 12,692 bytes
  matched SHA-256
  `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.
  Player left `fee1:dead` attached to WSL.
- Next candidate needs an in-DAC snapshot or lifecycle-aware first/last event
  indices and queue depth. 24-bit remains blocked pending that and the 96-kHz
  double-rate issue. `fast-on` is prohibited.

## v122 UAC2 microframe offline candidate

- Date: 2026-07-21.
- Single bounded hypothesis: change only High-Speed UAC2 scheduling from one
  packet per millisecond to one packet per 125-us microframe. Stereo 16-bit,
  exactly 44.1/48/88.2/96 kHz, adaptive OUT, no feedback, fixed gain, UAC2
  topology, HID/X5 Link, recorder, AIC/DMA, LCD, storage and recovery remain.
- Paths: `build/usb-mode-selector-v122/` and immutable
  `artifacts/usb-mode-selector-v122/`; fresh DAC PID `0525:a4b3`.
- Descriptor/controller contract: HS MPS 52 and `bInterval=1`; FS/OTHER_SPEED
  MPS 388 and `bInterval=1`; allocator remains 388; JZ4760 programs current
  `OUTMAXP` as 52/388.
- Eight HS packets are bounded into a 416-byte group and committed only as one
  valid 1-ms DSP/ring entry. This preserves v121's 128-ms ring and 16-ms
  prebuffer. Initial partial, malformed, 7/9-packet, overflow and gap groups
  are dropped and counted; cancellation is never rearmed.
- Dev `audio` adds cumulative packets/status/bad packet/bad group/ring drop/
  underflow-event counters. Production state-machine host tests execute initial
  partial, exact eight, 7/9, capacity and non-capacity nine-packet cases,
  malformed poisoning, frame wrap and gap.
- Offline: clean build and `make -q=0`; compiled UAC2 descriptor test and exact
  state-machine test passed; full verifier ended `PORT VERIFICATION PASSED`;
  final independent review found no offline blocker. Entry `0x80004000`, MIPS
  O32 soft-float, no undefined/NAND mutation symbols, recovery cap preserved.
- Image SHA-256:
  `7d7abfbb3b41b5d1cae6f1656ffe6c51cec07544419611669a111ee513eede56`.
  ZIP SHA-256:
  `739d56ceb9f4d7bb13b54282b219366e9b532328c7073c9699063b603ec906c9`.
- Live launch: from audited hwstub 4.3, all 1,144,724 image bytes were uploaded
  and read/compared before the RAM-only jump. v122 selected saved DAC mode and
  enumerated as fresh PID `0525:a4b3`; native Windows bound healthy Microsoft
  `usbaudio2`, `usbccgp`, Consumer Control and vendor-defined HID children.
- The device was attached temporarily to WSL and the real HS descriptor was
  captured: UAC2 protocol 32, adaptive data OUT EP1, `wMaxPacketSize=0x0034`
  (52 bytes), `bInterval=1` (125 us). It was returned to Windows and binding
  remained healthy. Evidence: `x5-research/v122-microframe-live/`.
- PCM result: the user reported the bounded 16-bit/48-kHz playback worked
  correctly. Dev snapshot: 25,398,360 bytes, 1,058,265 packets, queued 43,
  `statuserr=badpkt=badgroup=ringdrop=0`, final underflow/overflow zero and no
  allocation failure. This accepts real microframe packet/group integrity.
- The explicit zero-depletion criterion failed: `underevents=3`. These were
  transient (final underflow false) and not audible to the user, but v122 is
  not a zero-depletion stability baseline. v123 must isolate lifecycle versus
  steady-state depletion before any 24-bit work.
- Controlled recovery returned hwstub 4.3/JZ4760B. Every protected byte matched
  the pre-run image: 12,692-byte SHA-256
  `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`
  and exact `cmp`. The player was left `fee1:dead` attached to WSL.
- Other rates and X5 Link remain separate. `fast-on` is prohibited.

## v121 UAC2 offline candidate

- Date: 2026-07-21.
- Single bounded hypothesis: replace only the X5 DAC profile's UAC1 protocol
  with target-gated UAC2 while preserving stereo 16-bit PCM, exactly
  44.1/48/88.2/96 kHz, adaptive 1-ms OUT, fixed DAP gain, HID/X5 Link and the
  existing AIC/DMA path. No microframes, 24-bit, 176.4/192 kHz, DSD, UI,
  wheel, LCD, storage or recovery feature was added.
- Paths: `build/usb-mode-selector-v121/` and immutable
  `artifacts/usb-mode-selector-v121/`.
- Fresh DAC PID: `0525:a4b2`; UAC2 topology has a real programmable Clock
  Source, direct Input-to-Output Terminal path, no Feature Unit and 32-bit
  Clock `CUR`/`RANGE` controls. Active-stream `SET_CUR` is rejected.
- Adaptive endpoint reservation is 388 bytes/ms: the 384-byte 96-kHz stereo
  payload plus one four-byte stereo-frame tolerance. There is no feedback
  endpoint and no sub-millisecond scheduling claim.
- The JZ4760 selector remains physically disconnected through core init;
  mode PID/class/drivers are committed before `SOFTCONN`. DAC publishes
  composite class `EF/02/01`; other modes restore `00/00/00`.
- Offline result: clean build and `make -q=0`; exact compiled 118-byte Audio
  function and 152-byte HID+UAC2 configuration passed; full verifier ended
  `PORT VERIFICATION PASSED`; X5 Link tests passed; final review found no
  remaining offline source/image blocker. ELF entry is `0x80004000`, MIPS
  O32 soft-float, with no undefined or NAND mutation symbols.
- Image SHA-256:
  `1141dd5ba1e67ce2f929ba34d5f8f8a8ea357113a25e74d42fb041ac4cb34b83`.
  ZIP SHA-256:
  `dfb6654af073c30b966b9fdf69a0ff45b4821104a1cb291ab2260ba6cb4a2653`.
- Live result: v118 first provided a healthy Windows UAC1 `usbaudio` + HID
  enumeration baseline. Its Dev preflight found TF1 mounted with the exact
  122,191,872-sector capacity, then controlled recovery returned hwstub 4.3.
  The complete pre-v121 12,692-byte recovery image matched the audited SHA.
- v121 was uploaded to `0x80004000`; `jzboot.py` read and compared all
  1,143,284 bytes before the RAM-only jump. It selected the saved DAC mode and
  enumerated as fresh PID `0525:a4b2`. Native Windows bound healthy Microsoft
  `usbaudio2`, `usbccgp`, HID input, Consumer Control and vendor-defined HID
  children. Exact evidence: `x5-research/v121-uac2-live/`.
- First PCM result: the user played at reduced level and reported `all cool
  and clear`; the post-playback Windows driver check remained healthy. Dev
  telemetry then proved the authoritative rate was 48,000 Hz, not 44.1 kHz:
  5,500,992 bytes, `dropped=0 underflow=0 overflow=0 alloc_failed=0`.
- Controlled recovery returned hwstub 4.3/JZ4760B. The complete post-run
  12,692-byte image retained SHA-256
  `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`
  and matched the pre-launch image byte-for-byte.
- Current status: UAC2 protocol/enumeration, 16-bit/48-kHz playback and prompt
  protected recovery are accepted. 44.1/88.2/96 kHz and HID/X5 Link behavior
  are not yet qualified. v119 remains the LCD/Dev baseline; v116 remains the
  accepted local-audio/recovery baseline.
- v122 now packages that isolated 125-us High-Speed microframe change under
  fresh PID `0525:a4b3`; it is offline-verified but not yet launched. No
  24-bit or 176.4/192 kHz is included. `fast-on` is prohibited.

## v119 instrumentation and v120 fast-PIO result

- Date: 2026-07-21.
- v119 was launched RAM-only after complete payload readback verification. It
  first enumerated Files from the saved selector mode, then Dev `0525:a4aa`.
- GPIO idle was stable with `fast=0`, zero LCD failures, 100% idle CPU and
  43.4 C. The exact 10 Down + 10 Up workload measured 20 REQ/s, 17 PRES/s,
  32 FLUSH/s, 248 kpix/s, three unchanged requests, zero failures and 100%
  busy CPU. These are request/presentation rates, not VSYNC FPS.
- Controlled v119 recovery returned hwstub 4.3. All 12,692 parked bytes matched
  the audited image exactly, SHA-256
  `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.
  Evidence: `x5-research/v119-lcd-live/`.
- v120 single hypothesis: before setting fast-ready, explicit `fast-on` clears
  readiness and runs a bounded no-pixel SLCD begin/end probe. Build, verifier,
  package and independent review passed. Paths:
  `build/usb-mode-selector-v120/` and
  `artifacts/usb-mode-selector-v120/`; image SHA-256
  `3b75b8fe0ec510899fcc8455372fac11ed2fb2d0629e21eac2e0789c115b9e18`.
- v120 live: complete upload/readback passed and Dev initially answered with
  `ready=1 fast=0 failures=0`. The first and only `fast-on` timed out. USB
  remained enumerated as Dev, but LCD, all CDC monitor commands and physical
  buttons were unresponsive. No navigation workload or second enable was
  attempted; the device was detached and physical ROM recovery requested.
  The user re-entered `601a:4760`; the validated RAM-only DDR stage then
  restored `fee1:dead`, and hwstub 4.3 identified JZ4760B successfully.
- Safety: RAM-only; no `sdprobe`, Files/card write, DAC test or NAND mutation.
  v120 is rejected and must not be relaunched. The next candidate must isolate
  controller reinitialization from bus pinmux and be statically/disassembly
  reviewed before any further live fast-PIO attempt. No animation is allowed.

## v107-v108 GPIO-monitor result

- Date: 2026-07-19.
- v107 single change: replace the FiiO X5 raw GPIO hex screen with a live,
  read-only dashboard for all 166 bonded JZ4760B pins.
- v107 paths: `build/usb-mode-selector-v107/` and
  `artifacts/usb-mode-selector-v107/`.
- v107 offline: passed; image SHA-256
  `eced1d9c03209dc001ed62372cb2d71aa5b423a0d835dec37c3d8f0c5ed84dcd`.
- v107 live: Dev `0525:a4aa`; A/F overview, pagination, Port-F count,
  PB18/PB19 holes, IRQ/ALT/pull rendering, detail navigation and Back passed;
  TF1 remained mounted. The longest BIAS label overlapped LATCH. After the
  extended capture session both CDC and EP0 recovery requests left Dev
  running; the user restored ROM physically. v107 was superseded.
- v108 single change: move and shorten only the detail `LATCH/IRQ` field,
  leaving a 10-pixel gap after the longest 10x20 BIAS string.
- v108 paths: `build/usb-mode-selector-v108/` and
  `artifacts/usb-mode-selector-v108/`.
- v108 offline: passed; image SHA-256
  `9f2cda38ae37d973e5f4e457c684ffc9cda6b1cc2a9155d951f9ad3f92b5d60e`.
- v108 live: Dev `0525:a4aa`; PA00 and longest PB16 `Pull-down enabled`
  captures showed correct spacing and no clipping; TF1 remained mounted;
  prompt recovery succeeded as `fee1:dead` and hwstub 4.3 was queried.
- Safety: no GPIO writes, PMIC ADC activation, audio stimulus, volume change,
  analog switching, or NAND mutation. Current status: v108 accepted for GPIO
  dashboard/Dev; v106 remains the Files baseline.
- Remaining blocker: explain and fix the v107 extended-session overwrite or
  loss of the parked recovery stub before calling long-session recovery robust.

## Host full-RAM verification hardening

- Date: 2026-07-19; host-only, no firmware version or NAND operation.
- `jzboot.py` now reads/compares every payload byte before every call/jump;
  old 64 KiB sample-offset verification was removed from all four loaders.
- Live read-only validation under v116 hwstub fully verified the 1,134,676-byte
  v116 image in 17.438 s without executing it, then fully verified the
  12,692-byte parked stub. Updated `verify-port.py` passed.
- Details: `x5-research/HOST_FULL_RAM_VERIFY.md`.

## Stock X-Boot read-only extraction and SD factory-hwstub v1

- Date: 2026-07-20.
- Exact hypothesis: determine whether stock X-Boot has a separate RAM-only SD
  factory path before the persistent `x5.fw` updater.
- Live operation: from accepted v116, controlled recovery returned `fee1:dead`;
  the full parked stub first matched audited SHA. The pinned 788-byte read-only
  helper issued only NAND page-read `0x00/0x30` commands.
- NAND pages `0x400..0x5ff` were read raw twice. Both 1 MiB passes are exactly
  identical, SHA-256
  `40b67b4d30926e952d49eb3a61810097721c4ded60bff2ebc709bb37e5003454`.
  Paths: `x5-research/nand-dumps/xboot-2026-07-20/`.
- Static result: X-Boot opens `factory.x5`, reads it to `0x80001000`, applies
  the repeating prime-XOR transform, and executes it at `0x82012810`. This is
  before the separate `x5.fw` update branch and its erase/write paths.
- Host hardening: `jzboot.py dump-nand-pages` now refuses any helper except
  SHA-256
  `23b71bc4507052763fb1ac9b2cbd70c40a30468c66bdc41d4ee05939890b158b`
  and reads helper results in 64-byte transfers. Tampered-helper rejection and
  Python compilation passed offline.
- Artifact: `artifacts/sd-factory-hwstub-v1/`; encoded `factory.x5` SHA-256
  `433668bd2cb2620ac3925b01b7c5d0c0b4c39e8a1483862ec87ec22e1eceb859`.
  Decoding matches the complete audited hwstub byte-for-byte.
- Card preparation: Dev-sync root creation was rejected before transfer with
  `ERR fs-put errno=22`; direct Windows card-reader preparation was therefore
  used. FAT32 label `TF1`, exact file size/hash and absence of `x5.fw`,
  `sys.bin`, `factory.x1` and `x3ii.bin` were checked before and after a safe
  eject/reinsert cycle.
- Live cold SD result: **accepted**. Holding upper-left/Shortcuts while
  inserting USB caused stock X-Boot to load the small `factory.x5` and enumerate
  directly as `fee1:dead`. Read-only `stub-info` reported protocol 4.3,
  JZ4760B revision B and the expected TCSM layout. No USB-ROM host loader,
  helper, MMIO write or NAND access was used.
- Persistent fallback: after detach, physical power-off and removal of TF1,
  stock firmware booted normally without a recovery gesture.
- Status: X-Boot extraction, pre-updater RAM-only factory branch and the exact
  audited-hwstub SD launch are accepted. NAND remained untouched. This result
  enabled the separate full Rockbox factory candidate below.

## SD factory Rockbox v1 RAM-handoff candidate

- Date: 2026-07-20.
- Exact hypothesis: a 12 KiB prefix loaded at stock factory address
  `0x80001000` can verify embedded v116/recovery, park recovery, flush JZ4760B
  caches and start v116 at `0x80004000` without any NAND code.
- Paths: source/build under `x5-research/sd-factory-loader/`; immutable artifact
  `artifacts/sd-factory-rockbox-v1/` packaged after the RAM result.
- Offline: 1,936-byte MIPS32 LE/O32 soft-float loader, entry `0x80001000`, no
  undefined/relocation/NAND symbols or NAND MMIO. Standard SHA-256 empty/`abc`
  vectors passed. Bundle builder pins exact v116 and recovery size/hash and
  encode/decode roundtrip is exact.
- Layout: exact v116 at `0x80004000..0x80119053`; recovery source at
  `0x8011a000..0x8011d193`. Decoded 1,163,668-byte bundle SHA-256
  `6db88d9623a6591d0041c003d618bcbbb7192fe7bb97979286366537434e4b66`;
  encoded `factory.x5` SHA-256
  `506db9ae6c5bf79b4da9342142d39cd526a9b10f978cc7d95127f2415854a9a5`.
- Live RAM-only: decoded bundle was uploaded/read back completely through
  hwstub at `0x80001000`, then executed. v116 returned as Dev `0525:a4aa`,
  `PONG` passed and `fs-info mounted=1`. Controlled recovery returned hwstub
  4.3/JZ4760B and all 12,692 bytes copied by the loader to `0x82000000`
  matched the audited SHA exactly.
- Live cold SD/X-Boot: after the small proof and a second host hash/eject/
  reinsert cycle, stock X-Boot launched the encoded bundle directly from TF1.
  v116 enumerated Dev `0525:a4aa`; `PONG` passed. Controlled recovery returned
  hwstub 4.3/JZ4760B and the full 12,692-byte copied recovery image matched
  SHA-256 `e302fe3e...0b09d5` exactly.
- Storage failure: this launch reported `fs-info mounted=0` and
  `STORAGE d0=1 d1=0 root= mounted=`. A second fully verified v116 launch from
  that recovery state reproduced it: PF7/card detect and MSC1 selection were
  correct, but init ended `init_rc=19`/header mismatch at CMD6, sector0 failed,
  `MSCCDR=0x80000017`, and `sdtrace` had no useful retained samples.
- Status: **factory boot and protected recovery accepted; autonomous storage
  rejected for v1**. The immutable v1 card must not be described as a usable
  standalone player. NAND was untouched. Next discriminating candidate must
  reset the card/controller state inherited after X-Boot reads `factory.x5`,
  preferably by a bounded PF7 card power-cycle or equivalent independently
  reviewed handoff, then require mounted TF1 and sector0 before acceptance.

## SD factory Rockbox v2 early-PF7 candidate

- Date: 2026-07-20.
- Exact single change from immutable factory Rockbox v1: after interrupt
  disable and before the first SHA, atomically write `0x80` to GPIOF `PXDATS`
  `0xb0010514`, restoring common TF power that X-Boot explicitly clears via
  `PXDATC 0xb0010518` after closing `factory.x5`.
- Rationale: v1 left TF1 unpowered through the long v116/recovery verification
  interval, then v116 allowed only 10 ms after PF7 high. v2 uses all SHA/copy
  time as stabilization; it does not pulse low or change v116, MSC, clock,
  pinmux, cache or NAND behavior. Independent audit plus oracle arbitration
  rejected another low write as redundant/non-discriminating.
- Paths: `x5-research/sd-factory-loader-v2/` and immutable packaged artifact
  `artifacts/sd-factory-rockbox-v2/`.
- Offline: 1,948-byte MIPS32 LE/O32 soft-float loader, entry `0x80001000`, one
  RX segment, no undefined/relocation. Disassembly has exactly the expected
  `b001:0514 = 0x80` store before first SHA and no `0x518` clear or added
  MSC/NAND path. Host SHA vectors, encode/decode, zero gaps and every embedded
  v116/recovery byte passed.
- Hashes: decoded bundle
  `08a0e4f03438dca9401c3a5dcf5b117274b9740de9a26e772f367210203b930e`;
  encoded `factory.x5`
  `f23ba572dc3f2a8890a3980722dd0b03141b025caa035da83917a852a5c72fcd`.
- Live RAM regression: all 1,163,668 decoded bytes were read back before
  execution at `0x80001000`; v116 returned Dev/PONG and controlled recovery
  returned all 12,692 audited stub bytes exactly. PF7 was already high, so this
  validates only SHA/copy/cache/boot/recovery, not the cold hypothesis.
- Live cold SD: Dev/PONG passed, but storage reproduced v1 exactly:
  `init=0 init_rc=19 cmd=6 cmd_rc=19 blocks=498432`, no root/mount and
  `sector0 rc=-1`, despite correct PF7/detect/MSC1/`MSCCDR=0x80000017`.
- Discriminating physical hotplug while unmounted: user removed TF1 for three
  seconds and reinserted it. Without firmware/host payload change the normal
  hotplug path passed: `init=1 init_rc=0 blocks=122191872`, mounted
  `<microSD0>`, valid FAT32 sector0/`55aa`. This proves a genuine card-reset/
  contact-isolation equivalent is required; high-settle time alone is not.
- Recovery after hotplug returned all 12,692 audited stub bytes exactly.
- Status: **rejected for autonomous storage; boot/recovery accepted**. v2 is
  immutable. Next candidate requires separately reviewed bounded TF1 pin
  isolation plus power reset; no `sdprobe`, NAND or bundled unrelated change.

## SD factory Rockbox v3 TF1 isolation/reset candidate

- Date: 2026-07-20.
- Exact single hypothesis: physical TF1 removal recovered storage after v2;
  emulate its electrical reset in the factory loader only by stopping MSC1's
  external card clock, isolating all PD20..PD25 contacts, holding PF7 low
  throughout existing bounded SHA/copy/SHA work, then raising PF7 once before
  unchanged v116 takes over.
- Paths: `x5-research/sd-factory-loader-v3/` and immutable artifact
  `artifacts/sd-factory-rockbox-v3/`.
- Ordered MMIO: read only `CPM_CLKGR0`; if MSC1 ungated, 16-bit
  `STRPCL=STOP` plus at most 1,000,000 `STAT.CLK_EN` reads; then PD DIRC,
  PXPES, PXSELC, PXFUNC mask `0x03f00000`; PF7 `PXDATC=0x80`; all hashes/copy;
  PF7 `PXDATS=0x80`; cache/jump. A stop timeout isolates/lowers rail and waits.
  No CPM write, MSC reset/start/command/FIFO, CP0 Count, timer, DMA, PMIC,
  detect, NAND or filesystem operation.
- Offline: independent compiled-code review initially caught an off-by-two
  poll bound; it was corrected and re-reviewed GO. Final loader is 2,108 B,
  MIPS32 LE/O32 soft-float, entry `0x80001000`, one RX segment, no
  undefined/relocation. Host SHA vectors, exact encoded/decoded roundtrip,
  zero gaps, unchanged embedded v116/recovery bytes and MMIO order passed.
- Hashes: decoded bundle
  `1db86c01009680a018316c8789ef225777bd850de263ba3dcc270716a75e238a`;
  encoded `factory.x5`
  `581043adb8c58957951ab27e1b641c8298fe5e5a1fbc03b2286f635f0b6c5c32`.
- Live cold runs: **accepted twice independently**. Both upper-left/Shortcuts
  launches returned Rockbox Files `0525:a4af` (saved selector setting) with
  TF2 absent. Run 1 was Windows-verified as healthy 58.27 GiB FAT32 `TF1`,
  and the card's `factory.x5` remained exactly 1,163,668 B/hash-pinned.
  Read-only X5M2 snapshots on both runs reported exclusive LUN present,
  512-byte sectors and exactly `122191872` blocks, clean CSW state and normal
  BOT capacity traffic.
- Recovery: both runs used vendor-controlled Files→hwstub recovery and returned
  protocol 4.3/JZ4760B; each full 12,692-byte image at `0x82000000` matched
  audited SHA `e302fe3e...0b09d5` exactly.
- Persistent fallback: after run 1, user powered off, removed TF1 and confirmed
  normal stock boot before power-off/reinsert/second independent cold run.
- Status: **accepted for autonomous TF1 factory boot, Files mount and protected
  recovery**. NAND remained untouched. TF2/dual-card, codec/soak and line-out
  are unchanged blockers. The v3 artifact and its card payload are immutable;
  no `sdprobe` or manual reinsertion occurred during accepted runs.

## SD factory Rockbox v4 v119 integration candidate

- Date: 2026-07-21.
- Exact integration change over accepted v3: embed immutable v119 instead of
  v116 and move only the recovery bundle source from `0x8011a000` to
  `0x8011c000`; v119 ends at `0x8011b0d4`, leaving 3,884 zero bytes before the
  exact recovery image. Recovery destination remains protected `0x82000000`.
- Paths: `x5-research/sd-factory-loader-v4/` and packaged artifact
  `artifacts/sd-factory-rockbox-v4/`.
- Offline: MIPS32 O32 soft-float loader, entry `0x80001000`, one 2,108-byte RX
  LOAD, no relocations/undefined/mutation symbols, host SHA vectors, XOR
  roundtrip, exact layout and independent compiled review passed. Across 447
  instructions only the intended v119 length and recovery address/copy-loop
  immediates differ from v3; MMIO order and <=1,000,000 STAT reads are unchanged.
- Encoded `factory.x5`: 1,171,860 bytes, SHA-256
  `b5996e373c3d7df1615a141eb1263520a0fdb2bbf13b68972ddefd1f6c308178`.
  Embedded v119 SHA-256 is
  `69d173c81ac49d2946999ad3d73718b83f5e24c902f6bfad877f27fbbb601703`;
  recovery remains
  `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.
- Card preflight: external reader exposes 62,546,935,808-byte FAT32 `TF1`;
  root contains exact accepted v3 `factory.x5` and ordinary media, with no
  prohibited updater/alternate names. The accepted v3 root payload was then
  replaced transactionally through a fully hashed temporary file; final card
  size/hash are 1,171,860 bytes and
  `b5996e373c3d7df1615a141eb1263520a0fdb2bbf13b68972ddefd1f6c308178`.
  Sync, unmount and reader detach passed; physical reinsert/read-only post-hash
  and live cold launch remain pending. No NAND operation occurred.
- Status: **offline accepted, packaged and copied to TF1; post-reinsert
  verification pending**. First live run is
  Dev/storage/recovery only with no `fast-on`, DAC, playback, `sdprobe`, card
  write or NAND operation; TF2 must be absent.

## SD factory Rockbox v5 v142 integration candidate

- Date: 2026-07-24.
- User scope: after v142 run 3 narrowly accepted idle recorder-initialized
  DAC→Files, read-only MSC/remount and recovery, the user explicitly requested
  placing this exact firmware on TF1. This supersedes the earlier planning gate
  only for a new separately built/reviewed factory v5; it does not accept a
  factory cold launch or any NAND installation.
- Exact integration delta from v4: change only Rockbox size `0x1170d4 ->
  0x117b74` and the 32-byte digest to exact immutable v142. Recovery source
  remains the first aligned page `0x8011c000`, destination `0x82000000`, and
  recovery size/hash remain exact. Two stale source comments were corrected
  without compiled effect.
- Layout: v142 `0x80004000..0x8011bb74`, 1,164 zero bytes, recovery source
  `0x8011c000..0x8011f194`. Decoded/encoded bundle size is 1,171,860 bytes.
- Source/final build: `x5-research/sd-factory-loader-v5/` and
  `build/sd-factory-rockbox-v5-final/`. Loader ELF/bin hashes are
  `84ea0765acce58a3eff75a7d697c4c1d613d8e0deb7e4ed6a67b8521138525ae` /
  `1870fa20cff3c397d1fc8835c6cefaa9c485bde13c388e409a27db56b68883a7`.
  Decoded/encoded hashes are
  `51a5b2f9e8d8e95bd098dc8bb33e5b53e48595db72506c3cecae22fa218eb9af` /
  `ff443bdaa621d0bfc00dd7ccecc244eb11ef49ab7250a3c9540ac1cc509f41fc`.
- Offline: exact layout/padding/XOR roundtrip, host SHA vectors, altered-input
  refusal, entry `0x80001000`, MIPS32/O32 soft-float, one 2,108-byte RX LOAD,
  no relocations/undefined/NAND mutation symbols and no warnings pass. Relative
  to v4, 447-instruction disassembly changes only the payload-length immediate;
  the 2,108-byte binaries differ in exactly 34 bytes (two immediate bytes plus
  payload digest). MMIO order, at-most-1,000,000 MSC1 polls, PD20..PD25
  isolation, PF7-low hash/copy window, PF7-high handoff, recovery copy/hash,
  cache handoff and entry are unchanged. Source/oracle reviews found no offline
  blocker. Analysis: `x5-research/sd-factory-rockbox-v5-analysis/`.
- Package: independent package review and final copy gate passed. Immutable
  `artifacts/sd-factory-rockbox-v5/` contains 29 regular files and 28 non-self
  hashes; every manifest hash and a post-copy comparison passed. It is
  read-only and must not be modified.
- TF1 deployment: **transactional copy and post-reset read-only verification
  accepted**. Under the user's explicit request, v142 Files exposed exact
  62,562,238,464-byte TF1 with `exclusive_enabled=1`/`acks_remaining=0`.
  Read-only inventory found exact prior v4 `factory.x5` (1,171,860 bytes,
  `b5996e37...c308178`), copied it byte-exact off-card, and found no competing
  trigger. v5 was copied first as `.v5-upload.tmp`, synced/hash-checked, replaced
  only root `factory.x5`, synced, hash-checked and safely unmounted.
- Post-copy: physical remove/reinsert while Files owned storage left an empty
  LUN and inherited unmounted `rc=19`/`rc=10` state; these are excluded from
  integrity conclusions. After exact recovery, a second physical card reset
  while in hwstub followed by fresh full v142 upload/readback restored exact
  capacity/Files. A read-only mount proved FAT32/`55aa`, sole trigger
  `factory.x5`, exact size and full SHA-256
  `ff443bdaa621d0bfc00dd7ccecc244eb11ef49ab7250a3c9540ac1cc509f41fc`;
  its complete host copy compares byte-for-byte with the immutable artifact.
  Files→Dev then remounted TF1 with exact capacity and sector0 `rc=0`.
- Final recovery: all 12,692 bytes matched audited/pre/intermediate/final stub
  SHA-256 `e302fe3e...b09d5`; hardware was left safe `fee1:dead` attached to WSL.
  Evidence: `x5-research/sd-factory-rockbox-v5-deploy/`.
- First cold launch (2026-07-25): after exact package/deployed-readback and
  parked-recovery preflight, the user explicitly said `autorizez` and confirmed
  TF2 physically absent. One full-power-off upper-left/Shortcuts X-Boot gesture
  produced Files `0525:a4af` without host upload. X5M2 reported exact 512-byte /
  122,191,872-block LUN0, `exclusive_enabled=1`, `acks_remaining=0` and empty
  LUN1. Host capacity was 62,562,238,464 bytes. A raw, unmounted read returned
  exact prior FAT32/`55aa` sector0 SHA-256 `2ba42e36...1403ca7`.
- Files→Dev `0525:a4aa` then proved autonomous normalized-present `det=1`,
  `init=1`, `init_rc=0`, exact capacity, mounted `<microSD0>`, sector0 `rc=0`
  FAT32/`55aa` and root `/`; no card reinsert or host payload upload occurred.
  Dev immediately requested recovery.
- Cold-run recovery: `fee1:dead` returned and the full 12,692 bytes at
  `0x82000000` matched audited and pre-cold captures exactly at SHA-256
  `e302fe3e...b09d5`. The user then removed TF1, power-cycled normally without
  a held button/card and directly reported `stock pornit`, accepting normal
  stock return as human-observed evidence. The player was left running stock
  without TF1 inserted; the v5 card is external.
- Status: **accepted for this one autonomous cold stock-X-Boot launch, exact
  v142 Files/Dev TF1 mount, protected recovery and normal stock return**.
  Evidence: `x5-research/sd-factory-rockbox-v5-live/`. No host filesystem mount,
  deliberate/scripted card-write command, DAC, playback, recording, `sdprobe`,
  music copy or NAND action occurred; no whole-card post-run immutability claim
  is made. TF2/dual-card, active recording, playback/codecs/soak and repeated
  cold-run robustness remain unqualified.

## v119 LCD presentation instrumentation candidate

- Date: 2026-07-20.
- Exact change over v118: add 64-bit LCD accepted/unchanged/presented/failed,
  completed-flush and presented-pixel counters; report one-second rates through
  Dev `lcd` and the DAC screen as `PRES/s`.
- Semantics: `PRES/s` is completed update requests, not VSYNC/coherent FPS.
  Multi-run requests count as presented only after every planned flush passes;
  completed early runs of a failed request still contribute exact pixels.
- Paths: `build/usb-mode-selector-v119/` and immutable artifact
  `artifacts/usb-mode-selector-v119/`.
- Offline: ELF
  `297a078852818535c91c288ca0a5516b6fd19c28e61920714ba68b9dff3589c2`,
  image
  `69d173c81ac49d2946999ad3d73718b83f5e24c902f6bfad877f27fbbb601703`,
  ZIP
  `b842a2c3657e0e7d566c753da34e034c127a78f3afa2264b2639f1b504606dfd`.
  Build, verifier, 39 codecs, image embedding, ABI/map/symbol safety and final
  review passed.
- Review corrections: removed an overlapping classic-statusbar counter,
  renamed false `FPS` terminology to `PRES/s`, enlarged the Dev reply to 448 B
  so CRLF cannot truncate, and strengthened complete/failed accounting checks.
- Fast PIO remains explicit `fast-on` only; autostart and animation are absent.
- Live: not run. Next test must establish GPIO baseline rates/CPU/temperature
  and recovery before a separate fast-PIO candidate; animation follows only
  after fast-path visible correctness and USB-audio margin.

## v118 double-rate 16-bit USB PCM candidate

- Date: 2026-07-20.
- Exact extension over immutable v117: advertise 88.2/96 kHz in addition to
  44.1/48 kHz, retain stereo 16-bit UAC1, raise descriptor/allocation MPS to
  exactly 384 B, use fresh DAC PID `0525:a4b1`, and select BCLK divisor 2 for
  double-rate while retaining the existing PLL/MCLK families.
- Paths: `build/usb-mode-selector-v118/` and immutable packaged artifact
  `artifacts/usb-mode-selector-v118/`.
- Clock/FIFO evidence: 88,194.444 Hz (-63 ppm), 95,982.143 Hz (-186 ppm),
  64fs BCLK; 384 B/ms is below the JZ4760 512-byte directional FIFO.
- Review fix: accepted `SET_CUR` and recorder start share a mutex; active
  capture stops before a rate change, and a stale queued start removes its
  empty file and fails with `EAGAIN`, preventing mixed-rate WAV or restart
  after cancellation.
- Offline: ELF
  `698a83c6d6ebb9cef98515ee2e89b9e0287508411949d82c1a60193e72829253`,
  image
  `791af495391609029713c05bb463859b038adfd5f119870b69428773c6afa1f3`,
  ZIP
  `8af666e56242971504b30db5f3b6ee5e95d12af2806f23c08e7cf797dfaffc6c`.
  Entry/soft-float, undefined/NAND symbols, protected recovery, four clocks,
  exact MPS/allocation, 39 codecs, embedded image, host tests and verifier pass.
  Final functional review found no remaining offline blocker.
- Live: **not run**; no device/card/NAND operation. Windows binding, all four
  rates, transition/PIO/queue/recorder soak and complete recovery remain
  pending. At 96 kHz the 1 MiB recorder ring provides about 2.73 s margin.
- Scope exclusion: not 24-bit, 176.4/192 kHz, UAC2 or DSD. DSD remains blocked
  by unknown dedicated-pin routing; higher widths/rates require separate
  AIC/DMA and sub-millisecond USB work.

## v117 fixed-gain DAC, media HID and X5 Link candidate

- Date: 2026-07-20.
- Exact feature: DAC-only fresh PID `0525:a4b0`; omit the UAC1 Feature Unit so
  host controls cannot mutate DAP gain; add media-only HID Consumer Control and
  separate transactional 64-byte HID Feature metadata.
- Paths: `build/usb-mode-selector-v117/` and immutable packaged artifact
  `artifacts/usb-mode-selector-v117/`.
- Offline: final ELF SHA-256
  `9e1593de2d681ba62f774d28539190e7a3e319a737a6d26ad129bcd77cb1c1df`;
  image SHA-256
  `9386f3a6f1f5f34817cf8f73e3660e708e51be207d360d03914c7aa5a9bd1efa`;
  ZIP SHA-256
  `289d67fa43d6b2e875b4d074a840b538997e0fb5563cdec8c28134a2fca2e8cc`.
  Entry `0x80004000`, MIPS soft-float, no undefined or NAND mutation symbols,
  39 codecs, exact embedded image, six host tests and full verifier passed.
- Adversarial review initially found EP0 short-transfer, transaction poison,
  UTF-8, HID lifecycle, UAC malformed-request, reconnect and host-boundary
  blockers. All were corrected; final independent rereview reported no
  remaining offline release blockers.
- Live: **not run**. No firmware launch, card write, hardware mutation or NAND
  operation occurred. Native Windows composite binding, fixed hardware gain,
  Consumer commands, GSMTC/hidapi, malformed reports, 44.1/48 kHz audio and
  full-stub recovery remain pending.
- Status: packaged offline-only. It does not supersede live v116.

## v116 stock PA25 line-mute candidate

- Date: 2026-07-19.
- Single firmware change from v115: `GPIO_LINE_MUTE` changes from PB25 to PA25,
  matching stock FW2.0/FW2.6/FW2.7 instruction streams. Documentation and
  verifier corrected with the same evidence.
- Paths: `build/usb-mode-selector-v116/` and
  `artifacts/usb-mode-selector-v116/`; artifact packaged.
- Offline: compiled object emits GPIOA bit-25 control; v115 memory protection,
  map, ABI, undefined/NAND checks and 39-codec archive pass. Image SHA-256
  `fb53e7490543d88f2f93b50590281c1c63291bf9c1008b172756c7aa23d1fb3f`.
- Live fresh ROM: self-test and full pre-stub SHA passed; Dev mounted TF1;
  no audio/active PMIC command. Recovery returned silent `fee1:dead`; full stub
  post-read matched pre-read/audited SHA. Post-close PA25 was GPIO output with
  latch high, while PB25 remained input/latch low. User heard no click/buzz.
- PA25 physical `PXPIN` remained low in five reads despite its high latch, so
  line-out behavior remains unqualified.
- Controlled local playback: user tested MP3 and WAV from TF1 on multiple
  headphones with no clicks, distortion or lockup. Controlled (not physical)
  recovery returned `fee1:dead`; the full stub again matched audited SHA, PA25
  remained output/latch high and PB25 remained uncommanded.
- Status: accepted for MP3/WAV, pin command and protected recovery. FLAC,
  AAC/M4A, Opus, deeper seek/rate transitions, long soak and line-out remain.

## v115 protected-recovery allocation candidate

- Date: 2026-07-19.
- Single firmware change from v114: target-specific `audiobufend=0x81fff000`
  with linker assertion. Existing recovery at `0x82000000`, codec
  `0x83e00000`, and plugin `0x83f00000` remain unchanged.
- Paths: `build/usb-mode-selector-v115/` and
  `artifacts/usb-mode-selector-v115/`; artifact packaged.
- Offline: exact ELF map passed; no LOAD segment enters the protected interval;
  audited 12,692-byte hwstub fits 16 KiB and hashes to
  `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`;
  `PORT VERIFICATION PASSED`; entry/ABI/undefined/NAND checks passed. Image
  SHA-256 `857df96f8e07a0b3376ae56e54c542426d519a9c1686db35a6efbb26b8ab745d`.
- Live: full ROM/self-test passed; pre-launch all-`0x3194` stub bytes matched
  audited SHA. Dev `0525:a4aa` mounted TF1 and passed `ping/fs-info`; no audio
  or PMIC-active command. Immediate recovery returned `fee1:dead`, protocol
  4.3, and full post-read matched pre-read and audited SHA byte-for-byte.
- Status: accepted for prompt protected recovery. Long playback/DAC/Files
  memory-pressure qualification remains pending.

## Post-v114 offline stock/recovery research

- Date: 2026-07-19; no build, artifact launch, hardware access or NAND change.
- Reports/hashes: `x5-research/overnight-research-2026-07-19/`.
- Critical recovery finding: v114 maps `audiobuffer/_end=0x80347f7c` through
  `audiobufend=0x83e00000`, so parked hwstub
  `0x82000000..0x82003194` is inside legal buflib/playback memory. This is
  compatible with, but does not prove, v107's long-session recovery loss.
- Recommended next one-change candidate: cap FiiO X5 `audiobufend` at
  `0x81fff000`, leave codec/plugin and recovery addresses unchanged, add map
  assertions and full-stub hash checks, then qualify long memory-pressure
  recovery. Not built or accepted yet.
- Stock FW2.0/2.6/2.7 independently prove line mute is PA25; current Rockbox
  uses PB25. Correct only in a separate candidate after recovery reservation.
- Stock GPIO3 ADC uses `(old_95 & 0x7c) | 0x83` plus range/enable setup. v110
  omitted master bit `0x80`; its failure is inconclusive. Because bit 7 also
  affects shared GPIO3/GPIO4 external-charge function, `0x95` remains strictly
  read-only pending a separately reviewed stock-state study.
- These corrections do not support model/pair/impedance identification.
  Classifier and profile application remain `UNKNOWN`/disabled.

## v114 clean-sine candidate

- Date: 2026-07-19.
- Single feature from accepted v113: one-shot `hpfps` PCM sine, 37 Hz, 800 ms,
  amplitude 512, 100 ms fade-in/out, one mixer start/stop around the unchanged
  restored ADC transaction. No repeated-tone/CSV command.
- Paths: `build/usb-mode-selector-v114/` and
  `artifacts/usb-mode-selector-v114/`; artifact packaged.
- Offline: `PORT VERIFICATION PASSED`; entry `0x80004000`; soft-float; zero
  undefined and NAND mutation symbols. Image SHA-256
  `6ab5195bdbbc9b6f9dad9df702baa1ee032cf2a98c728fe88615d5341a22424f`.
- Pair 1 live: one pulse returned `rc=0/0/0`, `held=0`, exact restore and
  baseline; GPIO0 `0xafa..0xb22`, GPIO1 `0xaf5..0xb1f`, GPIO2
  `0x6ea..0x704`. Central tone was constant; user reported mild brief
  low-frequency roughness at onset/cutoff but no severe crackle. Recovery
  returned silent `fee1:dead` with no persistent output report.
- Pair 2 live in two launches: GPIO0 `0xaf5..0xaf9` / `0xaf5..0xaf8`,
  GPIO1 `0xaf2..0xaf4` / `0xaf1..0xaf4`, GPIO2 `0x702..0x715` both;
  exact restore and recovery both times. Tone audibility is not a criterion.
- Pair 1's only trajectory decayed toward Pair 2's range. No safe held-out
  separation exists; classification remains `UNKNOWN`. Broader future capture
  may read already-enabled AXP ADC channels, but no JZ headphone identity GPIO
  is known. v114 was finally relaunched in Dev for user UI exploration.

## v113 audio-quiesced recovery candidate

- Date: 2026-07-19.
- Single feature relative to accepted v111: after stub/probe validation, call
  `mixer_reset()` then `audiohw_close()` before IRQ disable and hwstub jump.
  Rejected v112 tone commands are absent.
- Paths: `build/usb-mode-selector-v113/` and
  `artifacts/usb-mode-selector-v113/`; artifact packaged.
- Offline: `PORT VERIFICATION PASSED`; entry `0x80004000`; soft-float; zero
  undefined and NAND mutation symbols. Image SHA-256
  `31409c26e81fe7a4cb0b75140aa14e6fa03c8cf5568f72c55a5f8ece39e87966`.
- Live: full ROM prepare/self-test passed; Dev `0525:a4aa`, TF1 mounted, no
  tone/active ADC run. Recovery returned `fee1:dead`; with Pair 1 connected the
  user confirmed complete silence and no persistent buzz/click train.
- Status: accepted recovery fix and mandatory baseline for later stimulus
  work. Classification remains `UNKNOWN`.

## v112 low-level stimulus candidate

- Date: 2026-07-19.
- Exact single change from v111: add worker command `hpfpt` with fixed 37 Hz,
  700 ms, digital amplitude 64 stimulus around the unchanged restored ADC
  transaction; reject active playback and stop the beep afterward.
- Paths: `build/usb-mode-selector-v112/` and
  `artifacts/usb-mode-selector-v112/`; artifact packaged.
- Offline: `PORT VERIFICATION PASSED`; entry `0x80004000`; soft-float; zero
  undefined and NAND mutation symbols. Image SHA-256
  `a6141c3a4e09e5983053c9c040cc4b97d53c74fec71666079f801b256a13a10b`.
- Live with Pair 1 connected/not worn: one pulse and 104-sample capture had
  exact AXP restore, but repeated square-wave starts sounded like crackling,
  not a clean pulse. GPIO2 spanned `1798..3598`, invalidating the dataset.
- Recovery jumped without quiescing audio, leaving a persistent DAC buzz in
  hwstub until physical reboot restored ROM `601a:4760`.
- Status: rejected; do not relaunch. v113 must only add
  `mixer_reset()`/`audiohw_close()` before recovery and be tested without tone.
  Classification remains `UNKNOWN`.

## v111 GPIO0-2-only ADC candidate

- Date: 2026-07-19.
- Exact single change from v110: leave GPIO3 control `0x95` read-only and
  temporarily configure only GPIO0-2 (`0x90/0x92/0x93`, `0x83` bits 3..1).
- Paths: `build/usb-mode-selector-v111/` and
  `artifacts/usb-mode-selector-v111/`; artifact packaged.
- Offline: `PORT VERIFICATION PASSED`; entry `0x80004000`; soft-float; zero
  undefined and NAND mutation symbols. Image SHA-256
  `571c8539bd79e1f14023734475ca42fd002f64388bdac5c9f13e3057203b33eb`.
- Live: two RAM-only Dev `0525:a4aa` launches; 624 samples across EMPTY,
  Pair 1, and Pair 2. All 78 transactions had zero error masks, `held=0`,
  active `8e/04/04/04/00`, and exact final `80/07/07/07/00`. TF1 remained
  mounted; prompt recovery succeeded to `fee1:dead` after both boots.
- Result: EMPTY GPIO2 `3591..3598`; Pair 1 and Pair 2 both `1798..1804`.
  GPIO0/1 also overlap. Presence is separable, but pair identity is not.
- Dataset: `x5-research/headphone-fingerprints/v111/`; conservative range
  analyzer reports zero Pair 1/Pair 2 separation on every channel.
- Status: accepted as a reversible presence diagnostic only. Pair
  classification remains `UNKNOWN`; no per-pair volume profile is permitted.
- Next discriminating step, if pursued, must be a separate reviewed stimulus
  candidate. Static ADC measurements are exhausted.

## v110 temporary GPIO-ADC candidate

- Date: 2026-07-19.
- Single hypothesis: temporarily select AXP192 GPIO0-3 ADC input modes and set
  only ADC-enable2 bits 3..0, collect eight samples, then restore every saved
  register before replying.
- Paths: `build/usb-mode-selector-v110/` and
  `artifacts/usb-mode-selector-v110/`; artifact packaged.
- Offline: build passed with only six known pre-existing warnings;
  `PORT VERIFICATION PASSED`; entry `0x80004000`; MIPS soft-float; zero
  undefined symbols and zero NAND mutation symbols. Image SHA-256
  `d088dd72c05a0ab97447f845a85f65ced47b3d6ac8c90e7937420d7fefa11986`.
- Writes are statically confined to AXP192 `0x83`, `0x90`, `0x92`, `0x93`,
  and `0x95`; `0x85` is read-only. No rate/range, rail, audio, volume, SoC
  GPIO, storage, or NAND mutation is added.
- Recovery requests are deferred while the transaction is active; host capture
  requires a read-only preflight and exact original/final baseline each cycle.
- Review: oracle accepted the bounded design after those guards; the general
  reviewer timed out without findings, recorded as a residual limitation.
- Live: with EMPTY jack on Dev `0525:a4aa`, read-only baseline was
  `80/07/07/07/00`. The sole active attempt returned
  `rc=00000000/00000010/00000000`: GPIO3 `0x95` did not confirm ADC mode.
  The command aborted before writing ADC enable, restored GPIO0-2 exactly,
  and the immediate read-only baseline matched. TF1 remained mounted and
  prompt recovery succeeded to `fee1:dead`.
- Status: rejected safely as a four-channel candidate; no dataset was created.
  Next discriminating test is a separate v111 excluding GPIO3 while keeping
  `0x95` read-only. Classification remains `UNKNOWN`.

## v109 read-only headphone-fingerprint result

- Date: 2026-07-19.
- Single feature/hypothesis: serialize AXP192 access and expose bounded,
  read-only Dev snapshots of `0x64..0x6b`, `0x82..0x84`, and `0x90..0x97`,
  plus a fixed 100-sample host CSV capture. No PMIC state was changed.
- Paths: `build/usb-mode-selector-v109/` and
  `artifacts/usb-mode-selector-v109/`; artifact packaged.
- Offline: clean build apart from six known pre-existing warnings;
  `PORT VERIFICATION PASSED`; entry `0x80004000`; MIPS soft-float; zero
  undefined symbols and zero NAND mutation symbols. Image SHA-256
  `49241515fb832207c2608ae37cff76aeaa6dd950d693fa044a3357677e24a568`.
- Live identity/result: Dev `0525:a4aa`, TF1 mounted. Pair 1, empty jack, and
  Pair 2 each produced 100/100 successful I2C reads with the exact shared
  signature `adc=0000000000000000 enable=cf80b2
  control=07a0070700000000 g=0/0/0/0`.
- Dataset: `x5-research/headphone-fingerprints/v109/`; exact hashes and the
  corrected first-capture label are documented in its README.
- Recovery: prompt return succeeded to parked hwstub `fee1:dead` after the
  final capture.
- Status: accepted as a negative diagnostic. The inherited PMIC configuration
  provides no separable static feature; classifier output remains `UNKNOWN`.
  v108 remains the accepted GPIO/Dev candidate and v106 the Files baseline.
- Safety: no ADC enable, PMIC write, audio stimulus, volume/gain change,
  analog switching, GPIO write, or NAND mutation occurred.
- Next discriminating test: a separate v110 with exact save, masked temporary
  GPIO-ADC enable, readback, bounded sampling, and guaranteed restore/readback
  on every exit path. No tone or audio-setting change belongs in that build.

## v106 evidence

- BOT command receives are armed for `sizeof(struct command_block_wrapper)`
  (31 bytes), not the 512-byte allocation capacity.
- Selector bulk IN/OUT uses FIFO PIO. The DAC isochronous path is unchanged.
- Initial Linux probe completed 113 CBWs and 313 class transfers.
- Observed 20 TEST UNIT READY and 2 READ CAPACITY(10) commands.
- LUN0: present, 512-byte sectors, 122,191,872 sectors.
- LUN1: empty second card slot, expected 0-byte removable device.
- `blkid` identified FAT label `TF1`.
- After `usbipd unbind --busid <BUSID>` and replug, Windows mounted `D:`.
- `.rockbox/codecs` contains all 39 codecs from v106 `rockbox.zip`; every
  target file matched the extracted source byte-for-byte/hash-for-hash.

## Known remaining work

- Test `artifacts/sd-factory-hwstub-v1/` once from a disposable TF1 card with
  no `x5.fw`; require only RAM `fee1:dead`, then restore normal v116.
- After the small hwstub proof, test `sd-factory-rockbox-v1` once from the same
  disposable TF1 card; the stage is already accepted for RAM handoff but not
  for stock-X-Boot/SD inherited state.
- Qualify the protected recovery stub after long playback/DAC/Files sessions.
- Validate local playback of representative MP3, FLAC, AAC, Opus and WAV files
  using the installed codecs.
- Test Files write/copy/eject behavior conservatively before calling writes
  fully stable; the successful codec copy was performed by Windows and
  verified, but a broader soak has not been recorded.
- Re-test DAC and Dev after the selector-wide bulk PIO change. Isochronous DAC
  data was not changed, but Dev CDC bulk now also uses PIO.
- Permanent boot/installation is not implemented or authorized. Continue
  RAM-only operation and never mutate NAND.

## Artifact inventory

Every directory below is immutable historical evidence once launched or used
as a baseline. Read its README before reuse.

### Selector and integrated builds

`usb-mode-selector-v80` through `usb-mode-selector-v101`; v102 had no
packaged artifact; then `usb-mode-selector-v103` through
`usb-mode-selector-v119`; `usb-dac-full-v75`; `usb-dac-storage-v76`;
`usb-dac-storage-v77`; `closed-loop-debug-v74`; `debug-screen-v75`;
`hwstub-recovery-v71`; `lcd-safe-recovery-v72`; `wheel-poll-usb-pio-v73`;
`serial-monitor-v69`; `serial-monitor-raw-v70`.

### USB audio and endpoint diagnostics

`usb-audio-ram-v1` through `usb-audio-ram-v7`;
`audio-local-trace-v8`; `audio-local-trace-v9`; `audio-stock-format-v10`;
`audio-stock-spi-v11`; `audio-i2s-route-v12`; `audio-analog-rail-v13`;
`usb-audio-analog-v14`; `usb-stream-trace-v15`; `usb-stream-trace-v16`;
`usb-state-trace-v17`; `usb-state-timeline-v18`;
`usb-audio-adaptive-timeline-v19`; `usb-audio-adaptive-fresh-pid-v20`;
`usb-out-endpoint-trace-v21`; `usb-out-mps-fix-v22`;
`usb-out-iso-rearm-v23`; `usb-audio-ring-recovery-v24`;
`usb-audio-ring-fresh-pid-v25`; `usb-audio-drop-oldest-v26`;
`usb-audio-windows-soak-v27`; `usb-audio-ep0-reset-v36`;
`usb-audio-lcd-bus-probe-v37`; `usb-audio-reset-telemetry-v35`;
`usb-audio-ep0-fix-v42`; `usb-audio-class-start-trace-v43` through `v46`;
`usb-audio-ep0-index-fix-v48`.

### LCD, wheel and UI diagnostics

`usb-audio-lcd-pio-v28`; `usb-audio-lcd-stage1-v29`;
`usb-audio-lcd-live-steps-v30`; `usb-audio-lcd-panel-pattern-v31`;
`usb-audio-lcd-stock-byte-timing-v32`;
`usb-audio-lcd-clock-table-v33`;
`usb-audio-lcd-telemetry-backlight-v34`; `lcd-ena-sdram-trace-v49`;
`lcd-rotated-font20-v60`; `lcd-transposed-font20-v61`;
`wheel-font20-v62`; `wheel-irq-font20-v63`; `wheel-events-font20-v64`;
`wheel-detent-font20-v65`; `lcd-hybrid-wheel-detent-v66`;
`lcd-hybrid-pio-v67`; `lcd-deferred-pio-v68`.

### EP0, boot-chain and miscellaneous historical artifacts

`usb-ep0-trace`; `usb-ep0-trace-v2`; `usb-ep0-trace-v38`;
`usb-ep0-trace-append-v39`; `usb-ep0-deferred-address-v40`;
`usb-ep0-prearmed-status-v41`; `usb-ep0-index-restore-v47`;
`diag-beacon-ladder`; `diag-cpm-markers`; `diag-crt0-rtc-markers`;
`diag-early-usb-audio`; `diag-preserve-clocks`; `diag-rtc-markers`;
`diag-tcsm-trace`; `fiio-x5-experimental`; `release3-package`;
`sd-factory-hwstub-v1` (offline-only, pending first SD launch);
`sd-factory-rockbox-v1` (factory boot/recovery accepted, storage rejected);
`sd-factory-rockbox-v2` (boot/recovery accepted, storage rejected; physical
hotplug recovered TF1 and proved the reset requirement);
`sd-factory-rockbox-v3` (accepted autonomous TF1/Files/recovery baseline);
`sd-factory-rockbox-v4` (offline accepted v119 integration; exact prior card
payload preserved off-card, now superseded on TF1 by v5; never cold-launched);
`sd-factory-rockbox-v5` (immutable exact-v142 package/deployment and one
explicitly authorized cold X-Boot Files/Dev mount, protected recovery and stock
return accepted; repeated cold-run robustness remains unqualified).

## Required update template

Append or amend the chronology using this shape:

```text
| vNNN | Passed/Failed/Pending | Exact live observation and identity | Current/Accepted/Rejected/Superseded |
```

Then update the current-state table, remaining work, the matching artifact
README, `SUMAR.md`, and `AGENTS.md` if the latest validated state changed.
