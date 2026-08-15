# USB mode selector v123 — JZ4760 mixer-aware prebuffer

Date: 2026-07-21

Status: **offline-verified, packaged, never launched**. v122 remains the latest live microframe result: clean 16-bit/48-kHz playback, exact packet/group integrity and recovery, but three transient mixer-depletion events.

## Single bounded change

v123 changes only the FiiO X5 USB-audio start/restart prebuffer policy, plus the required fresh identity `0525:a4b4` and matching host/verifier/tests.

v122 started after 16 one-millisecond ring entries. The JZ4760 mixer consumes 2,048-sample frames atomically and, when stopped, synchronously prepares two frames. Across 44.1/48/88.2/96 kHz this requires as many as 47 groups for one frame or 94 for two. v123 therefore starts/restarts at:

- 48 groups when the PCM engine is already running;
- 96 groups when the PCM engine is stopped.

Both thresholds fit below the 127-entry usable portion of the unchanged 128-entry ring. The `pcm_is_playing()` decision and mixer-channel start execute inside the existing IRQ-disabled critical section. Generic targets retain the original 16-entry policy.

Unchanged from v122: HS MPS 52 / interval 1, FS MPS 388 / interval 1, eight-packet validation/coalescing, stereo 16-bit 44.1/48/88.2/96 kHz, adaptive OUT, no feedback endpoint, UAC2 topology/controls, fixed gain, HID/X5 Link, recorder, AIC/DMA, LCD, wheel, storage and recovery. No 24-bit, 176.4/192 kHz, DoP or DSD is included.

## Offline verification

- clean build and `make -q=0`;
- no new compiler warning; only inherited unused-function warnings;
- `USB_AUDIO_PREBUFFER_POLICY_TESTS_OK` using the exact production header;
- test models one/two 2,048-sample frames at 44.1/48 kHz and doubled 4,096-sample mixer frames at 88.2/96 kHz;
- negative assertions prove the old 16-entry threshold is insufficient;
- `USB_AUDIO_MICROFRAME_STATE_TESTS_OK`;
- `UAC2_COMPILED_DESCRIPTOR_TESTS_OK` (118-byte Audio function; 152-byte HID+UAC2 configuration);
- `PORT VERIFICATION PASSED`;
- X5 Link unit tests and self-test passed;
- entry `0x80004000`, MIPS32 O32 soft-float, no undefined/NAND mutation symbol, no recovery overlap;
- v122 delta: six modified files plus one policy header and one executable test; USB controller, microframe state machine and debug telemetry are byte-identical to v122;
- final independent review found no source/image blocker.

The first review blocked packaging because `pcm_is_playing()` lacked its prototype and the test did not model doubled high-rate mixer frames. Both were fixed, followed by a clean rebuild and final re-review.

## Hashes and sizes

```text
2d8fff4faacf5ecc5b9dbcecf95466a6c5576d05666d36f4794a3898efb55830  rockbox.elf
d70b4e97e6b6ab330ed63d1af2fb742542dc7964230ca841d93eee40aca560de  rockbox.x5
6965bbb8b984c49459392058dfcf0b631def372cb10c41d9abd90ce97fcc7037  rockbox.zip
```

Sizes: ELF 1,376,116 B; X5 1,144,756 B; ZIP 3,061,000 B. Relative to v122: text +44 B, data unchanged, BSS unchanged.

## First RAM-only test contract

1. Confirm `fee1:dead`, hwstub 4.3/JZ4760B and read/hash all 12,692 recovery bytes.
2. Upload this exact image at `0x80004000`; read and compare every byte before jumping.
3. Confirm Dev preflight without `sdprobe`, then select DAC and verify fresh `0525:a4b4` with Windows profile `RockboxUAC2Prebuffer`.
4. Recording disabled, play low-level 16-bit/48-kHz audio long enough to exceed v122's 132-second run. Include one stop/restart if practical.
5. Return to Dev and require bytes/packets advanced with `statuserr=badpkt=badgroup=ringdrop=dropped=underevents=0`, final underflow/overflow zero and no allocation failure.
6. If any depletion remains, stop: add packet-index/queue-depth diagnostics in a later candidate rather than relaxing acceptance. Do not begin 24-bit.
7. Finish with controlled recovery and exact comparison of all 12,692 bytes.

Live-only risks: zero-depletion behavior remains unproven; the larger prebuffer adds about 48/96 ms start/restart latency; 44.1/88.2/96 kHz and X5 Link remain unqualified. Never issue `fast-on`. No NAND/card-write/format/`sdprobe`, 24-bit, high-rate or DSD action belongs in this run.

## Reproduction

```bash
export PATH=/opt/rockbox-toolchain/bin:$PATH
mkdir -p build/usb-mode-selector-v123
cd build/usb-mode-selector-v123
../../tools/configure --target=fiiox5 --type=normal
make -j"$(nproc)" zip && make zip && make -q
cd ../..
python3 x5-research/test_usb_audio_prebuffer_policy.py --source .
python3 x5-research/test_usb_audio_microframe_state.py --source .
python3 x5-research/test_usb_audio_uac2_compiled.py \
  --source . --build-dir build/usb-mode-selector-v123 \
  --tool-prefix mipsel-elf-
python3 x5-research/verify-port.py --source . \
  --app-build build/usb-mode-selector-v123 \
  --selector-build build/usb-mode-selector-v123 \
  --boot-build build/boot-v60
```

`source-current/` is authoritative; `source-v122-to-v123.patch` is against the immutable v122 source snapshot. No hardware, card, NAND, or USB-device operation occurred during v123 development or packaging.
