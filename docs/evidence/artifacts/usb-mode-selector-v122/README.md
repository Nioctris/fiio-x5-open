# USB mode selector v122 — UAC2 High-Speed microframe transport

Date: 2026-07-21

Status: **offline-verified, packaged, never launched**. v121 remains the live-accepted UAC2 baseline: healthy Windows enumeration, clean 16-bit/48-kHz PCM with zero drop/underflow/overflow, and exact protected recovery.

## Single bounded change

v122 changes only the High-Speed UAC2 transport schedule from one packet per millisecond to one packet per 125-us microframe, under fresh DAC PID `0525:a4b3`.

Preserved unchanged from v121:

- stereo signed little-endian 16-bit PCM;
- exactly 44.1, 48, 88.2, and 96 kHz;
- adaptive OUT, no feedback endpoint;
- fixed DAP gain, no Feature Unit or USB mute/volume;
- UAC2 topology and Clock Source controls;
- media-only HID, transactional X5 Link and recorder;
- AIC/DMA/sample format, LCD, wheel, storage and recovery layout.

Explicitly absent: 24-bit PCM, 176.4/192 kHz, DoP/native DSD, UI changes, LCD transport changes, or storage changes.

## Transport contract

- High Speed: `wMaxPacketSize=52`, `bInterval=1` (125 us).
- Full Speed and OTHER_SPEED: `wMaxPacketSize=388`, `bInterval=1` (1 ms).
- Endpoint allocator/FIFO reservation remains 388 bytes, below the 512-byte directional FIFO.
- JZ4760 `OUTMAXP` is programmed and restored as 52 at HS or 388 at FS.

Eight HS microframes are copied into one bounded 416-byte group and only then passed through DSP as one 1-ms ring entry. This preserves v121's 128-ms ring and 16-ms prebuffer timebase instead of shrinking them eightfold. The first partial USB frame is discarded. Only synchronized groups with exactly eight valid packets commit; malformed, seven/nine-packet, capacity-overflow, or gap cases are counted and dropped as a complete group.

A nonzero transfer status, including deliberate endpoint cancellation, is counted but never rearmed. This preserves teardown semantics and prevents a cancelled endpoint from retaining a freed buffer.

Dev `audio` adds cumulative `packets`, `statuserr`, `badpkt`, `badgroup`, `ringdrop`, and `underevents` fields. Live acceptance requires all data-integrity counters to remain zero; one lifecycle cancellation may appear only after teardown and is not a streaming success claim.

## Offline verification

- clean build and final dependency pass: `make -q=0`;
- full verifier: `PORT VERIFICATION PASSED`;
- exact compiled descriptor test: `UAC2_COMPILED_DESCRIPTOR_TESTS_OK`;
- production state-machine host execution: `USB_AUDIO_MICROFRAME_STATE_TESTS_OK`;
- state tests cover initial partial frame, exact eight packets, seven packets, nine packets with and without capacity overflow, malformed packet poisoning, frame-number wrap, and frame gap;
- compiled Audio function remains 118 bytes; HID+UAC2 configuration remains 152 bytes;
- X5 Link unit tests and self-test passed;
- ZIP contains 39 codecs and embeds the exact standalone image;
- ELF entry `0x80004000`, MIPS32 little-endian O32 soft-float;
- no undefined symbols or NAND write/erase/program symbol;
- final independent review found no remaining offline firmware/image blocker.

The initial implementation review blocked a 128-entry packet ring and later blocked cancellation rearm plus invalid-group playback. The final implementation coalesces to the validated 1-ms ring timebase, does not rearm cancellation, drops poisoned groups, and executes the exact production state machine in host tests. Review records are under `reviews/`.

## Hashes and sizes

```text
497a7f5accf3ac2ec8304a5645902586ae7a4155ce8df3fc1cb0d9447ac370d4  rockbox.elf
7d7abfbb3b41b5d1cae6f1656ffe6c51cec07544419611669a111ee513eede56  rockbox.x5
739d56ceb9f4d7bb13b54282b219366e9b532328c7073c9699063b603ec906c9  rockbox.zip
```

Sizes: ELF 1,376,116 B; X5 1,144,724 B; ZIP 3,060,959 B.

## Reproduction

```bash
export PATH=/opt/rockbox-toolchain/bin:$PATH
mkdir -p build/usb-mode-selector-v122
cd build/usb-mode-selector-v122
../../tools/configure --target=fiiox5 --type=normal
make -j"$(nproc)" zip
make zip
cd ../..
python3 x5-research/test_usb_audio_microframe_state.py --source .
python3 x5-research/test_usb_audio_uac2_compiled.py \
  --source . --build-dir build/usb-mode-selector-v122 \
  --tool-prefix mipsel-elf-
python3 x5-research/verify-port.py --source . \
  --app-build build/usb-mode-selector-v122 \
  --selector-build build/usb-mode-selector-v122 \
  --boot-build build/boot-v60
```

`source-current/` is authoritative for this binary. `source-v121-to-v122.patch` is based on the immutable v121 snapshot, with explicitly reconstructed v121 versions only for prior files not included in that snapshot.

## RAM-only first-launch contract

1. Confirm current `fee1:dead`, hwstub 4.3/JZ4760B, then read/hash all 12,692 recovery bytes.
2. Upload this exact 1,144,724-byte image at `0x80004000`; read and compare every byte before jumping.
3. Start in Dev and confirm scheduler/storage state without `sdprobe`.
4. Select DAC and verify native Windows binds fresh `0525:a4b3` to healthy `usbaudio2`, composite and HID children.
5. Before PCM, capture the HS descriptor from WSL or USBPcap and require MPS 52 / interval 1.
6. First play low-level 16-bit/48-kHz PCM with recording disabled. Stop immediately on noise, dropout, UI/CDC loss, or counter growth.
7. Return to Dev and require: bytes advanced, `packets>0`, `badpkt=0`, `badgroup=0`, `ringdrop=0`, `underevents=0`, streaming `statuserr=0`, underflow/overflow zero.
8. Only after that first recovery loop, test 44.1, 88.2 and 96 kHz separately. Do not combine recorder or X5 Link qualification with the first transport run.
9. Finish every run with controlled recovery and a full 12,692-byte pre/post comparison.

**Never issue `fast-on`; v120 is rejected.** No NAND operation, card write/format, `sdprobe`, 24-bit/high-rate/DSD experiment, or unrelated hardware probe belongs in this run.

## Host dependencies

WSL requires Ubuntu 24.04, `/opt/rockbox-toolchain`, Python 3, a native C compiler for the state-machine test, PyUSB/libusb, root/sudo, and Windows usbipd at `<USBIPD_PATH>`. Native Windows validation uses PowerShell profile `RockboxUAC2Microframe`; X5 Link additionally needs Python `hid`/hidapi and WinRT bindings.

No hardware, card, NAND, or USB-device operation occurred during v122 development or packaging.
