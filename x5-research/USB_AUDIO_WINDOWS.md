# Windows USB audio bring-up

This note records the first working open-source USB DAC path on the
first-generation FiiO X5. All device tests described here loaded Rockbox into
RAM through the JZ4760 boot ROM. They did not program or erase NAND.

## Confirmed result

On 2026-07-17, `usb-audio-windows-soak-v27` enumerated on Windows 11 ARM64 as:

- USB identity: `0525:a4a9`
- device: `Rockbox media player`
- render endpoint: `Headphones (6- Rockbox media player)`
- format used in the test: stereo, signed 16-bit PCM, 48 kHz

Both exclusive and shared WASAPI streams completed without a host error. The
shared-mode test is the important normal-application path. Audio was heard from
the X5 headphone output. A diagnostic run immediately before the soak build
received and completed 15,030 consecutive 192-byte isochronous packets with
zero reported drops and zero receive overflow.

The soak image keeps the USB DAC running after its initial 90-second trace
window instead of returning to hwstub.

## Root causes

The first Windows builds enumerated but did not stream reliably for three
independent reasons:

1. Rockbox's asynchronous USB Audio implementation uses an explicit feedback
   endpoint. The implementation's own `7c4293af` commit notes that feedback does
   not work on Windows. The X5 now advertises an adaptive isochronous OUT
   endpoint and omits the feedback endpoint.
2. The JZ4760 endpoint structure was marked isochronous, but the MUSB hardware
   lost `OUTCSRH.ISO`. Windows delivered one packet and stopped. The receive
   rearm path now restores both `OUTMAXP=192` and `OUTCSRH.ISO`.
3. The original 32-entry receive ring treated equal read/write indices as both
   empty and full. On overflow, playback stopped before the recovery path could
   run. The X5 uses 128 entries and, as a real-time sink, discards the oldest
   packet if the queue fills instead of pausing USB and recursively rearming it
   from the PCM interrupt.

Fresh product IDs were used during descriptor experiments because Windows
caches USB Audio descriptors and interface state by device identity. The
current soak build uses `0525:a4a9`.

## USB implementation

The target configuration in `firmware/export/config/fiiox5.h` selects:

- `USB_AUDIO_ADAPTIVE_MODE`
- one adaptive isochronous OUT endpoint
- `wMaxPacketSize = 192`
- 48 kHz as the first/default advertised frequency
- high-speed interval 4, equivalent to one transfer per millisecond

The class changes are in `firmware/usbstack/usb_audio.c`. The JZ4760 MUSB
endpoint workaround is in
`firmware/target/mips/ingenic_jz47xx/usb-jz4760.c`.

## DAC recording

The v92 selector image can capture the incoming Windows stream as standard
16-bit stereo WAV on the SD card. In the DAC dashboard, the center button arms
the recorder before playback or starts it immediately during an active stream;
the next press stops and finalizes the file. Files are stored under
`/Recordings` and are playable from Rockbox's normal Files browser.

Capture occurs before Rockbox DSP and the PCM1792A hardware volume, preserving
the exact PCM sent by the host. The USB callback performs no filesystem work:
it copies into a 1 MiB lock-free ring while a background thread drains to SD.
The dashboard's DROP value is bytes rejected only when that ring is full. A
44.1/48 kHz change splits the recording into separate correctly described WAV
files, and leaving DAC mode requests a bounded finalization.

The first v92 test returned `ENOENT` because `/` is a virtual namespace on the
X5's two-drive configuration. v93 writes through the explicit first mounted
volume path (`/<microSDN>/Recordings`) and retries the local mount once after a
Files-mode handoff. The Dev monitor's read-only `storage` command exposes the
current physical and mounted-volume state for diagnosis.

## Analog path

The target audio driver in
`firmware/target/mips/ingenic_jz47xx/fiio_x5/audiohw-fiio_x5.c` reproduces the
mapped X5 signal path:

- AXP192 register `0x12`, bit 2 enables LDO2 when required
- `PC28` enables analog power
- `PE6=0` and `PF9=1` select the PCM/I2S route instead of S/PDIF
- PCM1792A control uses `PB21` data, `PB28` clock, and `PB29` latch
- I2S uses `PD12` BCLK, `PD13` LRCLK, `PE5` MCLK, and `PE7` SDATA
- headphone power/mute uses `PF5` and `PB12`; line mute uses `PA25`

The device-tested combination keeps the PCM1792A in the stock X5 24-bit I2S
mode (`reg18=0xd0`) while the JZ4760 AIC accepts Rockbox's 16-bit source samples.
This is distinct from the USB transport format, which is stereo signed 16-bit
PCM at 48 kHz. Shutdown remutes the outputs, stops AIC/PLL1, clears analog
power, and restores the original AXP192 output-control value if Rockbox changed
it.

## Reproduction

Enter the JZ4760 USB boot ROM and run the RAM-only session orchestrator:

```powershell
wsl.exe -d Ubuntu-24.04 -u root -- python3 \
  <LOCAL_PATH> rockbox \
  <LOCAL_PATH>
```

The stage-1 payload must enter at `0x800000a0`; `x5_session.py` supplies this
entry and performs the DDR/cache/execute self-test before launching Rockbox.

## Audible baseline artifact

```text
c51d11f3703275a5aff8eaab74cf7533da10eb030d786818850852473caae2aa  rockbox.x5
0e250728cd6a5afd36ecafc67f44810046bbe75c42d16ae56beb38815cef52d3  rockbox.elf
```

The files are in `artifacts/usb-audio-windows-soak-v27/`.

## Runtime USB modes and volume

The regular-use selector exposes one USB function at a time: `Charging only`,
`DAC`, `Files`, or `Dev`. Each function has a distinct product ID, and changing
the setting performs a software detach/reconnect cycle so Windows binds the new
class without rebooting the player. v86 extends the detach window from 250 ms
to 750 ms and forces a JZ4760 soft-connect readback before reconnecting; the
shorter interval could require a physical cable cycle when changing away from
Dev. The mode callback is applied only when the choice is accepted;
reconnection is not conditional on Rockbox's potentially stale logical cable
state.

Rockbox already records volume changes through `setvol()` and its delayed
status writer. Windows also sends a cached USB Audio volume request when it
opens a newly connected endpoint. On the X5, the first host volume request of
each connection is acknowledged but does not replace the volume loaded from
the player. Later Windows volume changes are accepted normally and saved by
the same Rockbox status path. This keeps, for example, `-20 dB` across a cable
disconnect/reconnect instead of resetting it to `0 dB`.

The first candidate, v80, changed the stored mode and dynamic product ID but
could leave the live USB controller attached when Rockbox had missed the
initial insertion event. The initially packaged v82 and v83 artifacts were
later found to be standalone Dev builds because the selector define was absent
from the final compile. v84 makes the selector the normal X5 build profile,
removes the stale-state gate, and verifies the selector symbol in the ELF.

v85 added a retained audio-session snapshot readable after switching from DAC
to Dev. A live Windows test reported `active=1`, `playing=1`, alternate setting
1, 48 kHz, 1,918,080 received bytes, 30 queued buffers, no dropped frames,
underflow, or overflow, and `volume=-22`; headphone playback was confirmed to
sound clean. This provides a reproducible control point for later USB and LCD
changes.

v86 adds an on-device DAC dashboard. The left/right meters scan the actual
signed 16-bit stereo PCM packets in the fast USB completion path and retain
only each channel's peak, keeping the interrupt work bounded. The screen also
shows streaming/idle state, sample rate, format, volume/mute, queue depth,
received KiB, drops, underflow, and overflow. LCD refreshes are limited to the
meter and status rectangles instead of retransmitting the full 400x360 frame.
The root menu displays `USB Mode: <mode>`, and entering DAC opens the dashboard;
Back returns to the menu without stopping USB playback.

The first v86 live test exposed periodic low-level chopping at 44.1 kHz. This
was not attributed to the source: the inherited `508 MHz / 3` PLL request
quantized to 44,140.625 Hz, an error of `+921 ppm`, while the USB host supplied
nominal 44.1 kHz packets. v87 keeps PLL1 at 508 MHz and uses MCLK divider 45,
producing 44,097.222 Hz (`-63 ppm`) without changing the already clean 48 kHz
path. The verifier now rejects either clock family above 250 ppm.

The first v87 Dev-to-DAC switch panicked in `usb_core_control_response()` with
EP0 state 4 (`EP0_EXPECT_TX_STATUS_COMP`). The software core and class drivers
had been retired while the JZ4760 was still physically connected, allowing a
new Windows control request to race teardown. v88 uses a two-phase transition:
`usb_drv_exit()` clears the hardware soft-connect first; queued transfer events
are discarded while the device is extracted; 50 ms later
`usb_stack_enable(false)` retires the core; and reconnect follows after the
existing 750 ms detach interval. `usb_core_exit()` explicitly resets EP0 and
both pending-request flags. This is the current mode-switching baseline.

v89 adds global LCD damage tracking below the dashboard. The dashboard's local
meter optimization remains useful, while the target driver now also suppresses
unchanged pixels for menus, status text, and every other screen. It stores an
exact RGB565 snapshot and validity bitmap, compares 20x20 tiles, coalesces
horizontal runs, and stages each run before the slow GPIO transfer. This does
not alter USB Audio packet handling, the 44.1/48 kHz clocks, or the PCM path.

The offline-verified v86 files are in `artifacts/usb-mode-selector-v86/`:

```text
d985f20c1368d16bd4920a9d69b0d7dacd1cd5baae917160e5ea0819789eb2b3  rockbox.elf
5e526b9e080cc43b64f0fb3503709eb277a1e1e9ed0e8eb2e5776c3addf143a8  rockbox.x5
81c9c2110b25c5f148cd380b22773add2198e3d79d43157853deaf92ffb835d3  rockbox.zip
```

```text
f97bbccdea825a6768bd8199ed4b5601a22125902b45260fd4da8554ef046cbd  rockbox.elf
93e7d4246885ca3d2ffc55b519fc306d57c20d6304ee087fdb67b3a633d83ba0  rockbox.x5
84df20d5fa0dbae620e491ed62338342155183f98a3286fab0b38ee2e55ec81f  rockbox.zip
```

The files are in `artifacts/usb-mode-selector-v84/`.

## Bus-reset hardening

The audible v27 path remains the streaming baseline. Later LCD telemetry work
showed that attaching an already configured `0525:a4a9` device through
`usbipd` triggers a bus reset that the inherited JZ4760 EP0 driver could not
survive. The failure was independent of audio streaming and LCD timing.

Progressive RAM traces established two additional EP0 ordering requirements:

1. `SET_ADDRESS` must arm its no-data status packet before entering the shared
   core, preserve that state while stale transfers are cancelled, and write
   `FADDR` only after the following hardware EP0 interrupt.
2. `usb_drv_cancel_all_transfers()` walks indexed endpoint registers and used
   to leave `USB_INDEX=2`. The subsequent `SET_CONFIGURATION` status path then
   accessed `CSR0` while endpoint 2 was selected. Its observed value was
   `0x6000`, actually `TXCSR2`, and Windows left the configuration URB pending.

The v47 trace fixes every EP0 path to select endpoint 0 explicitly and makes
transfer cancellation restore endpoint 0. Hardware events 103-110 show the
complete sequence: `SET_CONFIGURATION(1)`, correctly armed `CSR0=0x0008`, EP0
status completion, then Windows' `SET_INTERFACE(1)` request.

The normal non-tracing v48 image was then loaded into RAM on 2026-07-18.
Windows 11 ARM64 reported both the composite parent and `Rockbox media player`
child with `ProblemCode 0`, and exposed `Headphones (6- Rockbox media player)`
as an `OK` render endpoint. The v48 image contains no trace-return symbol and
no NAND program or erase entry point.

```text
b9914f421abe4f775afcfb0649230709b874dd50a775a1d40c17e5f6eb33c958  rockbox.elf
0cea31b92a7dc2b88c3f29f8aa896733b31a3f260aa0dd622b638fd1d069134e  rockbox.x5
3ad206540aa799b6f7e8245a2ca29693208e85c53db5dbcdbde60d01da38bef4  rockbox.zip
```

The files are in `artifacts/usb-audio-ep0-index-fix-v48/`.

## Audio and SD mass storage profile

The regular-use candidate combines USB Audio Class 1 and USB mass storage in
one composite device. It uses the fresh identity `0525:a4ab` so Windows does
not reuse descriptors cached for the DAC-only profile. Audio and storage use
separate bidirectional endpoint pairs; EP0 remains available for control and
the RAM-only return-to-hwstub request.

The build enables `USB_ENABLE_AUDIO` and `USB_ENABLE_STORAGE`, does not include
the serial debug interface, and exposes only the target's configured SD
storage. It contains no NAND program or erase entry point. This is preferable
to a runtime DAC/storage selector if it proves stable because playback and SD
access remain available without a USB disconnect and re-enumeration. The
serial monitor remains a separate `0525:a4aa` development profile.

The first combo candidate in `artifacts/usb-dac-storage-v76/` enumerated both
classes, then panicked in `usb_release_exclusive_storage()` when the host bus
reset caused `disk_mount_all()` to return zero. The v77 candidate treats an
unmountable local partition as non-fatal only for the X5 combo profile, keeping
USB Audio and EP0 recovery alive while the host owns the raw SD device. It is
in `artifacts/usb-dac-storage-v77/` and still requires simultaneous playback
and a read/write test on a disposable file on the SD card.
