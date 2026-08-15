# FiiO X5 v128/v129 stock-clock forensics

Date: 2026-07-22  
Scope: static/read-only analysis only; no source edits, build, hardware access, card access, or NAND access.

## Executive verdict

**Most likely mechanism (medium confidence, about 0.65):** the common failure is in the synchronous audio-clock transition before USB OUT is armed, most likely when the code exposes the first unvalidated **24.571 MHz MCLK / 12.286 MHz BCLK** clock domain (`I2SCDR`/`AIC_I2SDIV`, then clearing AIC `STPBK`), or in the preceding live `CPPCR1`/`CPCCR.CE` transition itself. It is **not most likely a USB packet, S24 expansion, or direct-DMA failure**.

v129 falsifies the narrow “516 MHz alone does not lock” explanation. It does **not** prove that 172 MHz locked correctly or that the function reached the divider/bit-clock writes, because:

1. no phase marker or active register snapshot survived;
2. `pll1_init_bounded()` polls only for `PLL1S == 1`, not for a fresh low-to-high lock transition;
3. one million MMIO polls is an iteration bound, not a wall-clock bound;
4. an MMIO/CPM bus wedge at the `CPPCR1` write or `CPCCR.CE` write cannot be contained by a later software poll limit.

The **single safest next discriminator** is therefore one Dev-only, asynchronous, clock-only `172 MHz` excursion with AIC/I2S disconnected from PLL1, no UAC descriptor, no stream, no DMA, no divider/BCLK change, exact bounded rollback, and exact parked-stub hashes before and after. Do not test the final 192-clock divider or start BCLK in this candidate.

## Evidence

### 1. Both live failures occur at the first alt1 transition

- v128 was healthy at alt0 with logical 192 kHz but physical 48-kHz clocks, no DMA and responsive diagnostics. The first digital-zero alt1 immediately killed UI/HID; no active clock/AIC/DMA snapshot exists (`x5-research/v128-s24-192-live/README.md:7-13`).
- v129 reproduced the same immediate failure with 172 MHz and bounded polling. The second launch was healthy at alt0 and inherited `CPPCR1=0x480900c5` (decoded as 432 MHz by current tooling), `I2SCDR=0xc000000e`, AIC alt0 and inactive DMA; the first zero alt1 then timed out in HID (`x5-research/v129-s24-192-live/README.md:18-27`; raw idle state in `x5-research/v129-s24-192-live/12-relaunch-idle.txt:1-5`).
- Both physical ROM recoveries restored `fee1:dead` and all 12,692 parked bytes exactly (`x5-research/v128-s24-192-live/README.md:15-20`; `x5-research/v129-s24-192-live/README.md:29-39`).

**Important correction to the v129 hypothesis:** the failing v129 run did not begin from the validated 86-MHz tuple; it began from inherited 432 MHz. Thus “same M/N as validated 86 MHz, only OD changed” describes the target tuple, not the actual live transition (`artifacts/usb-mode-selector-v129/README.md:14-16,32`; `x5-research/v129-s24-192-live/README.md:23`).

### 2. Current call path localizes the failure before USB receive and direct DMA

`SET_INTERFACE` is dispatched through the USB event/thread path, then invokes the class setter synchronously:

- no-data control requests are queued as completion events (`firmware/usbstack/usb_core.c:1248-1264`);
- the USB core calls the class driver's `set_interface()` and does not ACK until it returns (`firmware/usbstack/usb_core.c:753-773`);
- alt1 calls `usb_audio_start_playback()` (`firmware/usbstack/usb_audio.c:1365-1400`).

The direct start order is decisive:

1. stop ordinary PCM;
2. claim direct ownership;
3. call `fiiox5_pcm24_set_frequency()`;
4. only after success arm isochronous OUT with `usb_drv_recv_nonblocking()` (`firmware/usbstack/usb_audio.c:1310-1332`).

Direct DMA is later still: `fiiox5_pcm24_start()` sets OSS24 and arms DMAC only when a prebuffer is supplied (`firmware/target/mips/ingenic_jz47xx/pcm-jz4760.c:203-228`). v128/v129 both fail before any evidence of that point. Therefore packet grouping, S24 expansion, 1,200-byte groups and DMA bandwidth are poor explanations for the *initial* freeze.

A synchronous USB-thread stall explains HID/control starvation, but **does not by itself explain a dead on-device UI**, which is why a CPM/AIC global hardware effect remains more likely than a mere long USB callback.

### 3. The common new hardware state is the high serial clock, not PLL frequency

The current ordinary path has repeatedly worked at:

- 48/96 family: PLL1 86 MHz, MCLK 12.286 MHz, BCLK up to 6.143 MHz;
- 44.1/88.2 family: PLL1 508 MHz, MCLK 11.289 MHz, BCLK up to 5.644 MHz.

Live examples are in `x5-research/v124-clock-diag-live/03-active-44100.txt`, `05-active-88200.txt`, `07-active-96000.txt`, and the long clean v125 runs. The implementation is `firmware/target/mips/ingenic_jz47xx/fiio_x5/audiohw-fiio-x5.c:162-215`.

Both failed candidates converge on the same final serial clocks:

- v128: PLL1 516 MHz / 21 / 2;
- v129: PLL1 172 MHz / 7 / 2;
- both: MCLK about 24.571 MHz and BCLK about 12.286 MHz (`artifacts/usb-mode-selector-v128/README.md:25-38`; `artifacts/usb-mode-selector-v129/README.md:23-34`).

The v129 setter writes PLL first, then selects PLL1, writes `I2SCDR`, writes AIC `I2SDIV`, starts BCLK, waits 20 ms and unmutes (`firmware/target/mips/ingenic_jz47xx/fiio_x5/audiohw-fiio-x5.c:220-260`). Those post-lock writes are not covered by the PLL timeout. This makes “first activation of the doubled MCLK/BCLK domain” the strongest common mechanism.

### 4. The bounded helper does not prove a fresh lock

`pll_calc_m_n_od()` is internally consistent with the JZ4760 `{1,2,4,8}` OD decode (`firmware/target/mips/ingenic_jz47xx/system-jz4760.c:357-406`; `firmware/export/jz4760b.h:3989-4007`). Offline recomputation gives:

| Request | Programmed tuple before status bits |
|---:|---:|
| 86 MHz | `CPPCR1=0x560f0080` |
| 172 MHz | `CPPCR1=0x560e0080` |
| 516 MHz | `CPPCR1=0x2b080080` |
| 508 MHz | `CPPCR1=0x7f180080` |

But v129's helper writes the new tuple and accepts the first observed `PLL1S` high (`firmware/target/mips/ingenic_jz47xx/system-jz4760.c:508-528`). It never requires `PLL1S` to clear after reprogramming, never verifies M/N/OD readback before success, and never samples lock twice with elapsed time. The artifact disassembly confirms this exact logic (`artifacts/usb-mode-selector-v129/system-jz4760.dis:554-604`).

**Severity: high diagnostic gap.** This does not prove the helper is wrong on this silicon, but it means v129 cannot distinguish a fresh lock from a stale/too-early status observation. The rollback path has the same limitation (`system-jz4760.c:530-550`).

### 5. Stock firmware evidence: dynamic PLL1 changes exist, but are not live X5/192 qualification

Stock FW2.6's table-driven clock routine is at `0x8001e8c8` in `x5-research/sys26.dec.bin`, loaded at base `0x80001000`. It:

- retains the requested value in `s2` (`x5-research/overnight-research-2026-07-19/stock-reverse-engineering.md:8064-8070`);
- searches 119 24-byte records at `0x802f1cf0` (`.../stock-reverse-engineering.md:8098-8118`);
- writes `I2SCDR` first at `0xb0000060`;
- writes table `CPPCR1 | 0x80` at `0xb0000030`;
- sets `CPCCR.CE` at `0xb0000000`;
- waits unboundedly for `CPPCR1_PLL1S` bit 6;
- then writes AIC `I2SDIV` at `0xb0020030` (`.../stock-reverse-engineering.md:8129-8162`).

A direct binary decode found 16 records whose first field is `192000` in `sys26.dec.bin` at virtual `0x802f2218..0x802f2397` (file offsets starting `0x2f1218`). This proves a generic 192000 clock policy is compiled into stock firmware. It does **not** prove that the first-generation X5 UI/decoder reaches those rows, that they target this PCM1792A board mode, or that stock streams 192 kHz successfully. Reachability and board qualification remain **UNKNOWN**.

Stock's ordering differs from Rockbox: stock writes the selected I2S divider **before** changing PLL1, while current X5 code changes PLL1 before divider programming. That difference is potentially relevant, but v129's inherited `/15` divider and final `/7` make it insufficient by itself to identify the failing instruction.

### 6. X-Boot/boot-clock evidence is limited

The validated ROM/stock-IPL DDR stage snapshot before the v129 relaunch showed:

- `CPCCR=0x03633310` at `0xb0000000`;
- `CPPCR0=0x60098520` at `0xb0000010`;
- `CPPCR1=0x480900c5` at `0xb0000030` (`x5-research/v129-s24-192-live/07-relaunch-prepare.txt:25-33`).

The subsequent v129 idle snapshot retained that 432-MHz PLL1 state. A review of `x5-research/nand-dumps/xboot-2026-07-20/xboot.dis` found no simple direct `0xb0000030` programming sequence; this absence does not exclude indirect access. Therefore the exact component that established `0x480900c5` is **UNKNOWN**, and X-Boot provides no evidence that 172/516-MHz live audio transitions are safe.

## Ranked mechanism assessment

1. **High severity / medium confidence:** high-rate clock-domain activation (`I2SCDR` plus AIC `I2SDIV`, then BCLK start) wedges or destabilizes AIC/CPM/system at 24.571-MHz MCLK / 12.286-MHz BCLK. This is the only identical new physical endpoint state in v128 and v129.
2. **High severity / medium-low confidence:** the live `CPPCR1` or `CPCCR.CE` write wedges the CPM/bus before polling can help, or stale `PLL1S` lets code proceed before true lock. v129 did not instrument these phases.
3. **Medium severity / low confidence:** synchronous SET_INTERFACE execution magnifies a clock stall into USB control loss. It is a context risk, not a sufficient explanation for the dead UI.
4. **Low likelihood as initial cause:** USB packet grouping, S24 expansion, direct DMA, silence DMA or sustained bandwidth. The source path does not arm OUT until the clock setter returns, and direct DMA begins only after prebuffer.

The exact failing instruction remains **UNKNOWN**.

## Single safest Dev-only diagnostic

### Candidate: asynchronous isolated `PLL172` excursion only

Use a fresh RAM-only Dev candidate based on the accepted protected-recovery/Dev baseline, with **no UAC Audio interface enabled or advertised**. Add one one-shot Dev command handled by a dedicated worker thread; the command must ACK/return to the host before the worker touches clocks.

The worker performs exactly one operation:

1. **Precondition, no writes on failure:** require Dev identity; PCM stopped; AIC replay off; DMAC AIC-TX `DCCSR.EN/TT/CT/AR/HLT` clear; no direct ownership; no recovery-stub overlap; 12-MHz EXTAL configuration expected. Capture `CPCCR`, `CPPCR1`, `I2SCDR`, AIC FR/CR/I2SCR/I2SDIV and AIC-TX DMA registers.
2. Assert existing digital/analog mute, stop BCLK, disable AIC replay/DMA request, and gate/quiesce AIC. Do not touch card/storage.
3. Temporarily select I2S external clock (disconnect I2S/MCLK from PLL1) while preserving the exact old `I2SCDR` for rollback.
4. Write only raw target `CPPCR1=0x560e0080` (172 MHz from 12 MHz EXTAL) and set `CPCCR.CE`. **Do not write `I2SCDR` divisor, AIC `I2SDIV`, OSS, FIFO, replay, or any DMA register. Do not start BCLK or unmute.**
5. Bound lock by the existing 3-MHz TCU timer, not a poll count: maximum 5 ms. Record target M/N/OD readback and PLL1S samples. Strong success requires exact target fields plus two `PLL1S=1` reads separated by at least 100 us; observing a low-to-high edge is stronger evidence, while no observed low edge is reported as ambiguous rather than silently accepted.
6. Immediately restore the exact saved `CPPCR1` programming, set `CPCCR.CE`, apply the same 5-ms/two-sample lock qualification if the old PLL was enabled, then restore the exact saved I2S source/divider. Leave audio muted, BCLK stopped and DMA disabled; do not resume playback in this run.
7. Report all phase results through Dev, request controlled hwstub recovery, and compare all `0x3194` bytes at `0x82000000` to SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.

### Interpretation

- **172 target and rollback both complete, UI/Dev remain responsive:** direct 172-MHz PLL programming outside SET_INTERFACE and without a PLL1 consumer is supported. The next suspect becomes final I2S divider/BCLK activation or live-consumer ordering; do **not** add that second test to this candidate.
- **Dev/UI freeze at target write/CE despite isolated I2S:** PLL/CPM MMIO sequencing is the leading cause; do not retry or test high serial clocks.
- **Target times out but exact rollback succeeds:** 172-MHz lock is rejected safely; v129's software-visible success may have been stale/early PLL1S.
- **Rollback or readback mismatch:** result is unsafe/UNKNOWN; do not restore audio or run another command.

### Mandatory stop conditions

- Pre-run parked-stub hash mismatch, RAM upload mismatch, wrong USB identity, active PCM/DMA/AIC replay, or unexpected clock source: **abort without clock writes**.
- No initial command ACK, UI/Dev latency over 500 ms, USB identity loss, any noise, target not qualified within 5 ms, rollback not qualified within 5 ms, or any unsaved register change: **stop; no retry**.
- If Dev remains alive, go directly to controlled `hwstub` and full-stub comparison. If the CPU/USB wedges, use physical ROM recovery once; do not invoke any further payload before exact recovery verification.
- Prohibited: UAC enumeration, SET_INTERFACE, any 192 advertisement, any audio/zero stream, BCLK start at the proposed high rate, DMA arm, NAND/card read/write/probe, `fast-on`, DSD/DoP, or a second clock tuple.

## Review findings

- **High:** `firmware/target/mips/ingenic_jz47xx/system-jz4760.c:518-527` — bounded lock acceptance is not edge- or time-qualified; v129 does not prove a fresh 172-MHz lock.
- **High:** `firmware/target/mips/ingenic_jz47xx/fiio_x5/audiohw-fiio-x5.c:242-250` — divider programming, BCLK start, 20-ms wait and unmute occur after the bounded helper and have no phase markers/fault containment.
- **High:** `firmware/usbstack/usb_audio.c:1313-1332` — clock setup is synchronous in SET_INTERFACE before OUT arm; a stall blocks USB control and prevents the telemetry needed to localize it.
- **Medium:** v129's failing run started at inherited PLL1 432 MHz, not the 86-MHz baseline assumed by the “OD-only” rationale (`x5-research/v129-s24-192-live/README.md:23`).
- **Medium:** stock has compiled 192000 table rows and a similar unbounded PLL wait, but reachability and X5/PCM1792 live qualification are UNKNOWN; it must not be cited as proof that stock 192 works.

## Residual risks

- No post-alt1 phase marker exists, so CPPCR1 write, CE write, lock poll, divider write, BCLK start and unmute cannot yet be separated.
- The proposed isolated clock write can still wedge CPM and require physical ROM; parked recovery protects DDR content only while execution remains controllable. Full pre/post hashing remains mandatory.
- Selecting EXCLK/gating AIC improves safety but means a successful result does not prove live-consumer PLL switching is safe.
- Stock X-Boot's role in establishing inherited PLL1 state remains UNKNOWN.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete severity-ranked findings cite current source paths/lines, stock FW2.6 virtual addresses and MMIO registers, v128/v129 live evidence, falsification results, residual risks, and one bounded Dev-only diagnostic with stop conditions."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "read/grep/nl inspection of v128/v129 artifact and live READMEs, current USB/audio/PLL/AIC sources, stock FW2.6 disassembly, X-Boot disassembly, and boot snapshots",
      "result": "passed",
      "summary": "Localized alt1 ordering, verified pre-DMA clock path, compared stock sequencing, and found no direct X-Boot evidence for dynamic PLL1 validation."
    },
    {
      "command": "Python read-only decode of x5-research/sys26.dec.bin clock table at 0x802f1cf0",
      "result": "passed",
      "summary": "Found 16 compiled records with first field 192000 at 0x802f2218..0x802f2397; reachability remains UNKNOWN."
    },
    {
      "command": "Python recomputation of pll_calc_m_n_od tuples for 86/172/516/508 MHz",
      "result": "passed",
      "summary": "Confirmed raw tuples 0x560f0080, 0x560e0080, 0x2b080080 and 0x7f180080."
    },
    {
      "command": "git diff --cached --name-only",
      "result": "passed",
      "summary": "No staged files."
    }
  ],
  "validationOutput": [
    "v128 and v129 both fail before usb_drv_recv_nonblocking and before direct DMA can start.",
    "v129's failing launch inherited CPPCR1=0x480900c5 (432 MHz), not the validated 86-MHz baseline.",
    "Stock FW2.6 writes I2SCDR, CPPCR1, CPCCR.CE, waits for PLL1S, then writes AIC_I2SDIV."
  ],
  "residualRisks": [
    "Exact failing instruction remains UNKNOWN because no active snapshot or phase marker survived.",
    "The proposed clock-only diagnostic can still wedge CPM and require physical ROM recovery.",
    "Stock 192000 table presence is not proof of reachable or working X5/PCM1792 192-kHz playback."
  ],
  "noStagedFiles": true,
  "diffSummary": "No repository source/test changes; only the required forensic report artifact was written.",
  "reviewFindings": [
    "high: firmware/target/mips/ingenic_jz47xx/system-jz4760.c:518-527 - PLL1S success is poll-bounded but not fresh-edge or wall-time qualified.",
    "high: firmware/target/mips/ingenic_jz47xx/fiio_x5/audiohw-fiio-x5.c:242-250 - high-rate divider/BCLK activation remains uninstrumented and outside PLL fault containment.",
    "high: firmware/usbstack/usb_audio.c:1313-1332 - synchronous SET_INTERFACE clock setup blocks control telemetry before OUT is armed.",
    "medium: x5-research/v129-s24-192-live/README.md:23 - failing v129 transition began from inherited 432 MHz, weakening the OD-only rationale."
  ],
  "manualNotes": "Hardware remains safe fee1:dead per supplied live evidence. Do not relaunch v128/v129; no hardware was accessed in this analysis."
}
```
