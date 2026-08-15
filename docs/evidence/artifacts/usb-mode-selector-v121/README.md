# USB mode selector v121 — target-gated USB Audio Class 2

Date: 2026-07-21

Status: **offline-verified, packaged, never launched**. v119 remains the latest live-validated Dev/LCD baseline, v116 the live audio/recovery baseline, and v98 the last build actually tested in USB DAC mode. Windows UAC2, audio at every rate, HID/X5 Link coexistence, mode transitions, and recovery are still live-unqualified.

## Single bounded change

v121 replaces only the FiiO X5 DAC profile's UAC1 protocol with a target-gated UAC2 topology and a fresh DAC identity `0525:a4b2`:

- stereo signed little-endian PCM, 16-bit samples;
- exactly 44.1, 48, 88.2, and 96 kHz;
- adaptive isochronous OUT, one data endpoint, 1-ms service interval;
- 388-byte endpoint/FIFO reservation: 384 bytes for 96 stereo frames plus one 4-byte stereo frame of host packet tolerance;
- UAC2 IAD, AudioControl 2.0 header, programmable internal Clock Source, direct streaming Input Terminal to headphone Output Terminal, Type-I PCM format, and class-specific endpoint;
- Clock Source `CUR`/`RANGE` control with four 32-bit discrete rates; `SET_CUR` is rejected while the streaming alternate setting is active;
- fixed DAP gain: no Feature Unit and no USB mute/volume control;
- existing media-only HID, 64-byte transactional X5 Link, recorder serialization, 16-bit AIC/DMA path, LCD, storage, and recovery behavior retained.

The composite Device and Device Qualifier class is `EF/02/01` only in DAC mode and returns to `00/00/00` in other selector modes. On the X5 selector, JZ4760 initialization now remains physically disconnected until the selected PID, class, and class drivers are committed; `SOFTCONN` is asserted only by the subsequent `usb_attach()`.

Not included: microframe scheduling, 24-bit PCM, 176.4/192 kHz, DoP/native DSD, feedback endpoint, UI/status-bar changes, wheel reversal, LCD transport changes, or storage changes.

## Offline verification

A clean toolchain build and final non-parallel dependency pass completed with `make -q = 0`. The only compiler warnings are pre-existing unused PLL/LCD diagnostic helpers.

- full verifier: `PORT VERIFICATION PASSED`;
- focused compiled descriptor test: `UAC2_COMPILED_DESCRIPTOR_TESTS_OK`;
- exact compiled Audio function: 118 bytes;
- exact HID + UAC2 configuration total: 152 bytes / three interfaces;
- compiled UAC2 graph has Clock Source and terminals but no Feature Unit;
- current and OTHER_SPEED fixtures use `bInterval=4` at HS and `bInterval=1` at FS;
- X5 Link: six unit tests plus self-test passed;
- ZIP has 39 codecs and embeds the exact standalone image;
- ELF entry `0x80004000`, MIPS32 little-endian O32 soft-float;
- no undefined symbols and no NAND write/erase/program symbol.

The initial adversarial review found stale-build, pre-disconnect identity, compiled-descriptor coverage, and physical-attach-order blockers. All were corrected before the final clean build. The final oracle found no remaining offline source/image blocker and approved offline packaging. Review records are under `reviews/`.

## Hashes and sizes

```text
0cc9088cf0f7b442694af55b4cdc3944f23e29b8ca5fc2ce1fa0d19d39651031  rockbox.elf
1141dd5ba1e67ce2f929ba34d5f8f8a8ea357113a25e74d42fb041ac4cb34b83  rockbox.x5
dfb6654af073c30b966b9fdf69a0ff45b4821104a1cb291ab2260ba6cb4a2653  rockbox.zip
```

Sizes: ELF 1,375,784 B; X5 1,143,284 B; ZIP 3,060,385 B.

## Reproduction

```bash
export PATH=/opt/rockbox-toolchain/bin:$PATH
mkdir -p build/usb-mode-selector-v121
cd build/usb-mode-selector-v121
../../tools/configure --target=fiiox5 --type=normal
make -j"$(nproc)" zip
make zip
cd ../..
python3 x5-research/test_usb_audio_uac2_compiled.py \
  --source . --build-dir build/usb-mode-selector-v121 \
  --tool-prefix mipsel-elf-
python3 x5-research/verify-port.py --source . \
  --app-build build/usb-mode-selector-v121 \
  --selector-build build/usb-mode-selector-v121 \
  --boot-build build/boot-v60
```

The semantic patch uses immutable v117/v118/v119 source snapshots for the applicable baseline files and explicit reversal of the new target attach gate. `source-current/` is the authoritative source snapshot for this binary.

## Future RAM-only first-launch contract

1. Prefer first establishing the v118/v119 UAC1 Windows baseline at all four rates.
2. From WSL, confirm USB identity, run the validated ROM/DDR/hwstub prepare chain, park the audited 12,692-byte recovery stub at `0x82000000`, and hash it.
3. Upload **all** bytes of this `rockbox.x5` to `0x80004000`, read back and compare every byte before jumping.
4. Launch into Dev first; confirm TF1 and basic scheduler/CDC health. Do not issue `sdprobe`.
5. Select DAC, detach it from WSL, and verify native Windows shows `0525:a4b2`, a healthy USB composite parent, HID child, and `usbaudio2` audio child. Windows 10 1703 or newer is required for the inbox UAC2 driver.
6. Start with 44.1 kHz silence/low-level PCM, then test 48/88.2/96 kHz separately. Stop on descriptor error, dropout, underflow/overflow growth, wrong rate, noise, loss of controls, or UI/scheduler stall.
7. Validate local volume only, media HID, X5 Link, rate transitions with recording stopped/started, and mode re-enumeration as separate steps.
8. Return to Dev while the scheduler responds, invoke controlled `hwstub` recovery, and compare all 12,692 recovery bytes and SHA-256.

**Never issue `fast-on`. v120 is rejected and must not be relaunched.** No NAND write/erase/program, card format, `sdprobe`, 24-bit/high-rate/DSD experiment, or unrelated hardware probe belongs in this run.

## Host dependencies

WSL reproduction/launch requires Ubuntu 24.04, the verified `/opt/rockbox-toolchain` GCC 9.5.0/binutils 2.38 toolchain, Python 3, PyUSB/libusb access, root/sudo for USB, and Windows usbipd at `<USBIPD_PATH>`. Prime sudo with `sudo -v` if needed. Native Windows checking uses PowerShell (`Get-PnpDevice`, `Get-CimInstance`) and `x5-research/check-windows-usb-audio.ps1 -Profile RockboxUAC2`; X5 Link additionally needs native Windows Python, `hid`/hidapi and `winsdk` or compatible WinRT bindings.

No hardware, card, NAND, or USB-device operation occurred while building or packaging v121.
