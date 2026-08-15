# v130 one-shot unloaded PLL172 live contract and evidence

Date: 2026-07-22

Status: **ONE RUN COMPLETED — INCONCLUSIVE / NOT ACCEPTED; DO NOT RELAUNCH. Recovery exact.**

This file is the authoritative operator addendum to the immutable
`artifacts/usb-mode-selector-v130/README.md`. It does not modify that artifact.
It closes the packaged-artifact review's procedural conditions.

Authorized payload only:

```text
artifacts/usb-mode-selector-v130/rockbox.x5
size    1,150,024 bytes
sha256  34f1841e1bd03ccfdf7eb7d01d9ad605cbd65df2771788cbc6b9226e94fd22d0
```

Audited recovery only:

```text
x5-research/build/hwstub.bin
size    12,692 bytes
sha256  e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5
parked  0x82000000
```

## Live result

- Artifact hashes passed; `fee1:dead` hwstub 4.3/JZ4760B was attached.
- All 12,692 parked recovery bytes matched before launch.
- All 1,150,024 image bytes were uploaded and read-compared before the RAM-only
  jump. Dev enumerated only as `0525:a4aa`; `PONG tick=7782` and the user's LCD/
  button check passed before ARM.
- One ARM returned token `<TOKEN>`; the only GO returned exact `QUEUED`.
- After the mandatory wait, terminal status was coherent:

  ```text
  state=4 PASS phase=12 err=00000000 sum=4203004b words=63 livegen=3
  ```

- The single strict retrieval failed immediately with
  `PLL172REC INVALID`; `pll172-require-pass` exited 1 and no CDC record file was
  produced. No retry or second GO was issued.
- Controlled `hwstub` recovery succeeded. All post-run 12,692 bytes matched both
  the audited stub and the pre-run capture exactly, SHA-256
  `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.
- A read-only post-recovery fetch of retained `0x81fff000` produced a valid
  252-byte record, checksum `4203004b`. It records state PASS/error zero,
  unchanged reset generation 3, target `560e0084`, rollback `48090084`, fresh+
  stable qualification `3/3`, and exact before/after clock/AIC/DMA/GPIO state.
  The same host invariant function returns offline
  `(True, 'strict unloaded PLL172 PASS')` when supplied retained live generation
  3. This is strong evidence that the unloaded excursion and rollback completed,
  but it does not satisfy the predeclared live strict-host retrieval path.
- Offline root cause for `PLL172REC INVALID`: the target command parser uses
  `sscanf(..., "%u %u%c", ...)`, while Rockbox's `firmware/libc/sscanf.c`
  implements `%x`, `%d`, `%n`, `%l...` and `%s`, but not `%u` or `%c`. The
  record command is therefore rejected before `fiiox5_pll172_diag_record()`.

Classification: **inconclusive/not accepted; v130 one-shot exhausted; do not
relaunch.** No 192-kHz, divider/BCLK, UAC, AIC/DAC, DMA or playback work is
unlocked by this result.

## Purpose

Run one RAM-only unloaded PLL1 excursion to raw `0x560e0080` and exact
rollback, outside UAC/SET_INTERFACE and without stream, divider-value, FIFO,
endpoint or DMA activity. This cannot qualify 192-kHz playback or any downstream
audio path.

## Mandatory pre-run

- Confirm only safe `fee1:dead` is attached to WSL.
- Recheck all artifact hashes with `sha256sum -c`.
- Read and compare all 12,692 parked recovery bytes before launch.
- Upload/read-compare every one of the 1,150,024 image bytes before jump.
- TF1 stays external; NAND/card remain untouched.
- Physically disconnect headphones and line-out; keep the USB cable untouched.
- Physical ROM recovery and the validated DDR/hwstub chain must be immediately
  available.
- Do not use v128/v129, `fast-on`, `sdprobe`, Files, DAC, playback, HID, GPIO
  probes, a signal generator, a second clock tuple or a second v130 launch.

## Exact one-shot sequence

1. Launch the exact artifact RAM-only, then require only Dev `0525:a4aa` CDC
   Serial plus responsive `ping`, UI, buttons and LCD. Any descriptor deviation,
   reset, identity loss, sound or anomaly ends the test with no ARM/GO.
2. Run `pll172-arm` once. Save the exact reply and token.
3. Run `pll172-go TOKEN` once. Require exact `PLL172 QUEUED`; never issue GO
   again, even after a wrong token, refusal or timeout.
4. Wait at least two seconds. Then run exactly one host-bounded status request:

   ```bash
   timeout 5s sudo python3 x5-research/x5-control.py pll172-status
   ```

   Only `PLL172 TERMINAL` permits record retrieval. Timeout or `PLL172 BUSY`
   ends the experiment without retry and proceeds directly to recovery.
5. For a terminal status, save one strict record attempt without allowing its
   expected nonzero result to skip recovery:

   ```bash
   set +e
   timeout 15s sudo python3 x5-research/x5-control.py \
       pll172-require-pass x5-research/v130-pll172-live/pll172-record.bin \
       |& tee x5-research/v130-pll172-live/pll172-require-pass.txt
   record_rc=${PIPESTATUS[0]}
   set -e
   ```

   If the 252-byte record exists, save SHA-256 and decode it with the packaged
   decoder. `accepting=1` is the only positive result.
6. **Recover after every outcome, not only PASS.** If CDC survives after PASS,
   TARGET_TIMEOUT, PASS_AMBIGUOUS, REFUSED, LIFECYCLE_FAILED or any other
   terminal state, request controlled `hwstub` exactly once and read/compare all
   12,692 bytes. The nonzero `pll172-require-pass` status must never suppress
   this recovery step.
7. If CDC is lost or the CPU hard-stalls, enter physical ROM once, use only the
   validated DDR/hwstub chain, and compare all 12,692 recovery bytes. Never
   relaunch v130. Missing retained SDRAM evidence is inconclusive.

## Classification

- **Positive discriminator:** strict state `PASS`, `accepting=1`, valid record,
  unchanged generations, exact target/rollback qualification and all
  restoration invariants, continuously responsive Dev/UI, then exact recovery.
- **Clean negative:** attested `TARGET_TIMEOUT` with exact rollback/restoration;
  end PLL172/192 pursuit, exact recovery, no retry.
- **Inconclusive:** `PASS_AMBIGUOUS`, BUSY after the bounded wait, missing/torn
  evidence or lost retained RAM; exact/physical recovery, no retry.
- **Reject/end line:** rollback timeout, quiescence/restoration/lifecycle/reset
  failure, invalid record, sound, UI/CDC/identity loss, hard stall or physical
  ROM requirement; recover once, no retry.

Even a positive result proves only the unloaded detached-consumer PLL172
excursion. It says nothing about UAC, 192 kHz, div2/BCLK, AIC/DAC, DMA,
playback, audio quality or low-bit correctness.
