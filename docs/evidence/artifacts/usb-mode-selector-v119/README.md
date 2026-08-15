# USB mode selector v119 — LCD presentation instrumentation

Date: 2026-07-20

Status: **offline-only instrumentation candidate; never launched; fast PIO remains disabled by default; no 60-FPS claim**.

v119 is based on v118 and adds only measurement needed before changing the rendering transport.

## What is measured

The LCD driver now keeps mutex-consistent 64-bit cumulative counters and one-second rates for:

- accepted update requests (`REQ/s`);
- unchanged requests suppressed by the shadow framebuffer;
- fully presented requests (`PRES/s`);
- completed panel flushes (`FLUSH/s`);
- successfully presented pixel throughput (`kpix/s`);
- partial/failed requests.

A presented request is not necessarily a coherent visual frame: one GUI frame may make several requests, and one request may use several flush rectangles. The DAC screen therefore labels the value `PRES/s`, not FPS. It updates only once per second. The Dev `lcd` command reports all rates with a bounded 448-byte newline-terminated reply.

The classic statusbar was deliberately left unchanged to avoid overlapping its RTC clock and to reduce measurement feedback. On-device telemetry contributes its own small update to the following interval; Dev telemetry is the clean baseline.

## Rendering state

The exact shadow framebuffer, 20×20 dirty tiles, unchanged suppression, run coalescing and complete-request accounting remain enabled. The existing hybrid SLCD fast-PIO code remains available only through the explicit Dev `fast-on` command. `FIIO_X5_LCD_FAST_PIO_AUTOSTART` is still absent.

The next rendering candidate must first use v119 live to measure GPIO baseline throughput, then separately enable fast PIO with a bounded begin/end self-test. Animation belongs in a later candidate after visible correctness, USB audio margin and recovery pass.

## Offline verification

- final independent review: no remaining functional/offline blockers;
- verifier: `PORT VERIFICATION PASSED`;
- entry `0x80004000`, MIPS soft-float, no undefined/NAND mutation symbols;
- v118 44.1/48/88.2/96-kHz USB, fixed gain, HID, X5 Link and recorder checks retained;
- ZIP contains 39 codecs and embeds the exact image.

```text
297a078852818535c91c288ca0a5516b6fd19c28e61920714ba68b9dff3589c2  rockbox.elf
69d173c81ac49d2946999ad3d73718b83f5e24c902f6bfad877f27fbbb601703  rockbox.x5
b842a2c3657e0e7d566c753da34e034c127a78f3afa2264b2639f1b504606dfd  rockbox.zip
```

Sizes: ELF 1,375,660 B; X5 1,142,996 B; ZIP 3,060,221 B.

## Future RAM-only test contract

1. Fresh ROM/self-test, park and hash recovery, full-byte upload verification.
2. Launch Dev only and record idle `lcd` telemetry for at least 10 seconds.
3. Exercise menu scrolling and DAC dashboard separately; capture `REQ/s`, `PRES/s`, `FLUSH/s`, `kpix/s`, unchanged/failures, CPU and temperature.
4. Do not issue `fast-on` during the baseline run.
5. Verify all v118 USB rates separately if DAC is tested; stop on any drop/underflow/overflow.
6. Controlled recovery and full protected-stub hash comparison.

No device, card or NAND operation occurred during v119 development.
