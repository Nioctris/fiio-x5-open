# FiiO X5 Open Firmware

This repository is the working Rockbox fork for the first-generation FiiO X5.
The current port is experimental and is launched from RAM through the JZ4760
USB boot ROM. It must not write the player's NAND.

## Layout

- `firmware/`, `apps/`, `bootloader/`: Rockbox source and the X5 target port.
- `x5-research/`: boot-ROM loader, read-only NAND tools, decoded firmware,
  hardware notes, datasheets, probes, and captured artifacts.
- `artifacts/`: previously packaged builds and release material.
- `build/`: local out-of-tree builds.

## Current LCD result

`artifacts/usb-mode-selector-v119/` is the accepted live instrumentation
baseline. Its GPIO path measured 20 REQ/s, 17 PRES/s, 32 FLUSH/s and 248 kpix/s
with zero failures and 100% busy CPU under menu navigation; complete protected
recovery passed. v120's separate explicit fast-PIO probe hung LCD, CDC and
buttons on the first `fast-on`, so v120 is rejected and must not be relaunched.
Physical ROM re-entry restored the validated RAM-only DDR stage and hwstub 4.3;
the player is now safely in `fee1:dead`. No animation or 60-FPS claim is
enabled. v116 remains the live audio/recovery baseline. v121 is packaged as
the target-gated UAC2 candidate (`0525:a4b2`, 16-bit adaptive
44.1/48/88.2/96 kHz). Full RAM upload/readback passed and native Windows bound
healthy `usbaudio2`, composite and HID children. The user reported playback
`all cool and clear`; Dev telemetry proved 16-bit/48 kHz, 5,500,992 bytes and
zero drop/underflow/overflow. Full 12,692-byte protected recovery then matched
pre/post exactly. UAC2 enumeration, 48-kHz PCM and prompt recovery are
accepted; 44.1/88.2/96 kHz and X5 Link remain pending. v122 is packaged
offline under `0525:a4b3` and changes only HS scheduling to 125-us packets;
eight microframes are validated/coalesced back into the v121 1-ms ring
timebase. Full RAM upload/readback and Windows binding passed; the live HS
descriptor confirms MPS 52 / interval 1. The user reported clean 16-bit/48-kHz
PCM; 1,058,265 packets had zero transport-integrity errors, but three transient
mixer-depletion events were counted. Exact full recovery passed. v123 is now
packaged offline under fresh PID `0525:a4b4`; its only behavioral change is a
48/96-ms PCM-state-aware prebuffer covering one/two atomic JZ4760 mixer frames. Full recovery precheck and image upload/readback passed; Windows bound
fresh `0525:a4b4` to healthy `usbaudio2`, composite and HID. Run 1 was later
clarified as not being the requested test. Run 2 sounded good; its final
48-kHz session carried 310,198 packets with all packet/group/ring integrity
counters zero. Active DAC→Dev teardown then drained the queue and recorded one
underflow, so the zero-depletion fix is inconclusive rather than rejected. The
user reports matching longstanding sampling artifacts at 88.2 and 96 kHz,
leaving both double-rate modes unqualified. Both exact recoveries passed. The next candidate needs in-DAC or
lifecycle-aware event diagnostics before 24-bit work. v124 is packaged offline
under fresh PID `0525:a4b5`; it changes no audio behavior and adds only a
GET-only live HID snapshot of transport plus read-only PLL/I2S/AIC registers
and calculated clocks. Its build/tests/verifier/final review passed. Full
upload/readback, Windows and live HID passed; active 48 kHz showed zero counters
and LRCLK 47,991.071 Hz (-186.012 ppm). 44.1/48 stayed stable; 88.2/96
showed rapidly rising dropped groups while clocks remained correct, and the
user confirmed microjumps. The 96-kHz near-2:1 bad-group/bad-packet ratio proves
completion-time frame-number sampling produces 7/9 groups. Exact recovery
passed. v125 is packaged offline under fresh PID `0525:a4b6`; it groups eight
valid completions sequentially and changes no other audio behavior. Build,
tests, verifier and final review passed. Live 88.2 stayed all-zero over
+169,245 packets/20 s and sounded OK; 96 stayed all-zero over +501,653
packets/60 s, and the final session reached 8,778,752 packets with all in-DAC
errors zero. The 77 post-detach ring drops are lifecycle-only. Exact recovery
passed; an explicit final 96-kHz listening verdict was not collected. v126 is
packaged offline under fresh PID `0525:a4b7`; it changes no audio behavior and
adds only GET-only AIC/DMA contract telemetry before a true direct 24-in-32
path. Live 48/96 confirmed OSS16, PACK16=0, SWDH32/DWDH16, 16-byte DMA
units and physical DTAR `0x10020034`, with all counters zero. Exact recovery
passed; hardware remains recovered in `fee1:dead`. v127 is packaged offline
under fresh PID `0525:a4b8`: true packed S24_LE at 48 kHz only, expanded into
24-in-32 and sent through an exclusive OSS24/DWDH32 direct sink with exact
OSS16 restore. S24/lifecycle/descriptor/verifier tests and three review rounds
passed. Active live telemetry proved OSS24/PACK16=0/DWDH32/DS32 and 416,017
packets with every in-stream error/depletion counter zero; the user reported
exceptionally good sound. The int16 visualization is zero by design. Exact
recovery passed. Low eight bits still require SDATA capture before a bit-perfect
claim. v128 is packaged offline under fresh PID `0525:a4b9`; it extends the
same direct S24 path to exactly 192 kHz on High Speed with MPS150, eight-packet
1,200-byte groups and PLL516/MCLK-div21/BCLK-div2, while Full Speed truthfully
falls back to 48 kHz and local sample-rate capabilities remain unchanged.
Every stop restores 48-kHz OSS16/DWDH16 even before DMA starts. Build, focused
tests, full verifier and final review passed, but its first required S24/192
digital-zero stream immediately hung UI/HID and USB later disappeared. No
active telemetry or music stream was obtained. v128 is rejected and must not be
relaunched. Physical ROM re-entry plus the validated DDR/hwstub chain restored
exact 12,692-byte recovery; hardware is safe `fee1:dead`. An unbounded PLL1
516-MHz lock wait was the leading hypothesis. v129 used PID `0525:a4ba`,
PLL172/MCLK-div7/BCLK-div2 and bounded fail-silent rollback. Offline checks
passed, but its first digital-zero S24/192 stream also immediately hung UI/HID.
The lower-PLL-only hypothesis is falsified; v128/v129 are rejected and must not
be relaunched. Physical ROM plus validated DDR/hwstub restored exact recovery
and safe `fee1:dead`. v130 is the completed one-shot diagnostic: Serial-only Dev,
one delayed unloaded PLL172 excursion outside the USB thread, no
UAC/stream/divider/DMA, exact rollback and retained evidence. Lifecycle and
evidence blockers were corrected; two final audits approved the exact build for
`artifacts/usb-mode-selector-v130/`. Its single authorized RAM-only run reached
terminal PASS/error zero; the retained post-recovery record shows qualified
target/rollback and exact restoration. Strict CDC retrieval nevertheless failed
`PLL172REC INVALID` because the command used unsupported Rockbox `sscanf`
`%u`/`%c`. v130 is inconclusive/not accepted, exhausted and must not be
relaunched. Controlled recovery preserved all 12,692 stub bytes exactly. v131
was the immutable record-only repair: bounded decimal parser, one synthetic
terminal record, and no linked ARM/GO worker/PLL hardware path. Its single run
returned all 63 words/252 bytes with valid checksum and exact recovery. Evidence
transport is accepted; v131 is exhausted and must not be relaunched. v132 then
combined byte-identical v130 PLL/USB safety objects with that parser, but its
single ARM safely refused before mutation (`err=0x20`): inherited CPPCR1 was
`0x48090006`, PLL1 off. No GO/retry occurred and exact recovery passed. v132 is
inconclusive/exhausted. v133 completed its sole run from
`artifacts/usb-mode-selector-v133/`: after physical ROM/power reset, cold and
late CPPCR1 were exact `0x480900c5`; one ARM/token-matched GO returned a strict
63-word PASS with raw baseline, qualified target/rollback and exact full
recovery. It is accepted only for unloaded detached-consumer PLL172, exhausted,
and must not relaunch; it does not qualify 192 kHz or audio. A later package
audit created one undeclared `.pyc` under the immutable source snapshot; the
payload and 66 declared manifest entries remain verified and the artifact must
not be changed. v134 was an offline-only, never-launched MCLK candidate rejected
in review because its restoration reopened baseline BCLK before restored CDR
validation. v135 corrected that order but was never packaged/launched because
pre-package review required an in-code monitor whitelist. v136 added that gate,
but package review found TARGET_TIMEOUT/PASS_AMBIGUOUS did not explicitly
reassert fail-silent state. v137 preserves the v136 whitelist and routes both
non-PASS branches to `pll172_fail_silent()` after stopped-core restoration.
Its single physical-reset RAM-only run passed strict v2 evidence: exact cold/Dev
baseline, token `<TOKEN>`, phase-18/error-zero terminal record, MCLK/BCLK-stop
qualification `0xf`, exact register restoration and exact full recovery. It is
accepted only for this register-level MCLK /7-with-BCLK-stopped transition;
physical waveform, analog/audio, BCLK divider, AIC/DMA/UAC and 192 kHz remain
unqualified. `artifacts/usb-mode-selector-v137-mclk/` is immutable and v137 is
exhausted; evidence is `x5-research/v137-mclk-live/`. Post-copy audit verified
71 manifest entries; an immutable review prose line says 70 and is externally
documented without altering the package. 176.4 kHz and DSD remain separate
stages. v138 is the accepted, exhausted BCLK-divider diagnostic at
`artifacts/usb-mode-selector-v138-bclk/`: it retained v137's stopped-BCLK MCLK
`/7` staging and made only `AIC_I2SDIV` `/4 -> /2 -> /4`. Its one physical-reset
RAM run produced strict phase-26 PASS/error zero, target/restored divider `1/3`,
qualification `0x3f3f`, target/rollback locks `3/3` and exact full recovery;
evidence is `x5-research/v138-bclk-live/`. This is only software-attested
register evidence. v138 must not be relaunched and has no waveform/audio/AIC/
DMA/UAC/192-kHz claim. v139 completed its sole authorized RAM-only run from
`artifacts/usb-mode-selector-v139-oss24/` after v137/v138 staging. Exact
five-register/FIFO preflight, one ARM `17408195` and one GO yielded O241
phase-34 PASS/error zero: stopped-BCLK target `AIC_CR=01240000`, quiescent
OSS16 restore `010c0000`, qualification `0x3f3f3f3f` and exact worker baseline;
full 12,692-byte recovery was exact. Evidence is
`x5-research/v139-oss24-live/` (24/24 manifest entries). v139 is accepted only for that software
register transition/restoration, exhausted and prohibited from relaunch.
DMA/replay/FIFO/UAC/audio/storage/NAND, BCLK start, waveform and analog claims
stay excluded. v140 completed its sole authorized physical-reset RAM-only run from
`artifacts/usb-mode-selector-v140-bclk-on/` (108/108 manifest entries). Cold
`CPPCR1=480900c5`, exact Dev preflight, one ARM token `<TOKEN>`, and one
matching GO yielded strict B241 v1 sequence-1 PASS at phase 42/error zero. The
record retains BCLK-open `I2SCR=00000010` and re-stopped `00001010`, both under
OSS24 `01240000` with `03ff03ff` qualification, plus exact worker restoration;
immediate recovery matched all 12,692 bytes. Canonical evidence is
`x5-research/v140-bclk-on-live/`. v140 is accepted only for this software-
attested muted STPBK clear→set transition with inactive DMA/empty FIFO, is
exhausted and must not relaunch. No waveform, analog/audio, SDATA, DMA/FIFO
transfer, UAC, storage, 192-kHz, or bit-perfect claim follows. v141 reserves
that local-DMA direction but is blocked before implementation because no
available JZ4760B primary source proves the required clock-off descriptor
register access/retention and complete clock/request/doorbell ordering; it has
no source, build, artifact or launch. Any future DMAC work needs new evidence,
review and a new unused version.

The current live storage baseline is v142-files-ack. Earlier read-only Dev evidence
proved TF1 healthy, while Files after recorder initialization stalled with one
missing exclusive-storage acknowledgement. v142 reconstructs accepted v125
behavior and changes only recorder/Files lifecycle: START/STOP are serialized
against Files, raced transients become terminal, active WAV state is finalized
and closed before the exact ACK, and the recorder remains disk-inactive until
disconnect. Focused interleaving tests, normal/bootloader builds, full verifier,
615-object comparison (only the UI object differs), ELF safety audits,
independent corrected rereview and a final 42-file/41-hash package gate pass.
It is immutable at `artifacts/usb-mode-selector-v142-files-ack/`. Run 1 passed
the physical-ROM RAM chain, exact recovery self-test, full payload readback and
Dev enumeration, but failed the mandatory TF1 gate with `init_rc=-2`, zero
blocks/unmounted. DAC and Files were not entered; no SD probe/write occurred;
prompt exact recovery returned safe `fee1:dead`. After the user-confirmed TF1
remove≥3 s/reinsert and separate authorization, run 2 passed the same recovery
precheck, full upload/readback and Dev; it initialized normalized card-present
`det=1` and exact capacity but failed sector0 with `rc=10` and remained
unmounted. The old review's absent-card interpretation of `det=1` was incorrect.
DAC/Files and writes were skipped and recovery passed. Run 3 then passed healthy
Dev TF1, idle DAC recorder initialization, DAC→Files exact
`exclusive_enabled=1`/`acks_remaining=0`, read-only MSC capacity/FAT32 sector0,
empty LUN1, Files→Dev remount and a third exact recovery. v142 is narrowly
accepted for this idle Files lifecycle, read-only MSC/remount and prompt
recovery; recording finalization, writes, native Windows, soak and Dev top-level
mkdir/upload remain unqualified. After the user's explicit request, exact v142
was integrated in separately built/reviewed `sd-factory-rockbox-v5`. Its
immutable 29-file package retains v3/v4 loader MMIO/order and changes only the
payload length/hash; the 1,171,860-byte encoded file is
`ff443bdaa621d0bfc00dd7ccecc244eb11ef49ab7250a3c9540ac1cc509f41fc`.
It was copied transactionally to TF1 after preserving exact v4, safely
unmounted, then verified byte-identical read-only after physical card reset in
hwstub and a fresh v142 transport launch. Files exact capacity/FAT32/sole
trigger, Files→Dev remount and full recovery passed. Deployment evidence is
`x5-research/sd-factory-rockbox-v5-deploy/`. On 2026-07-25 one explicitly
authorized cold X-Boot run with TF2 absent launched v5 Files `0525:a4af`
without host upload. Files exposed exact 512-byte/122,191,872-block TF1 and
byte-exact FAT32/`55aa` sector0 with empty LUN1; Files→Dev proved autonomous
`<microSD0>` mount. All 12,692 recovery bytes remained exact, and the user
reported normal stock boot after card removal. v5 is accepted for that one
cold launch/mount/recovery/stock return. Repeated-run robustness, TF2, playback,
recording and writes remain unqualified. Live evidence:
`x5-research/sd-factory-rockbox-v5-live/`.

The current offline storage candidate is
`artifacts/usb-mode-selector-v144-files-exit/` (immutable 42-file/41-hash
package, never launched). It retains v142 recorder/exclusive-storage behavior
and changes only the exclusive Files screen: raw X5 input bypasses the saved
generic HID-action path, and exact Back/center releases request the existing
one-shot asynchronous switch to Charging. Focused compiled/interleaving tests,
v142 regression, full verifier, ELF/NAND audits and corrected package
provenance gates pass. A same-day control shows only `apps/gui/usb_screen.o`
different among 615 application objects and zero changes among 126 bootloader
objects. v143 remains reserved/unbuilt for Dev root mkdir/upload. v144 has no
backlight, VBUS or idle-power change and is not live-accepted or authorized;
physical buttons, post-disconnect settings persistence, TF1 remount/integrity
and exact recovery remain future RAM-only gates.

The current offline power prerequisite is
`artifacts/usb-mode-selector-v145-power-presence/` (immutable 58-file/57-hash
package, never launched). It reuses the single existing serialized AXP192
register-`0x00` read and adds only bounded RAM chronology plus argument-free
retained-state Dev CDC GETs. Read failures and every unqualified pattern are
UNKNOWN; physical ACIN/VBUS bit 7/5 is PRESENT; only successful exact `00/01`
is ABSENT. The inherited charger return value, `usb_detect()`, backlight,
storage, generic power-off machinery and any classifier-driven shutdown policy
are unchanged. Focused exhaustive/record/reply tests and full verifier pass;
only `power-fiio_x5.o` and `debug-fiio_x5.o` differ from v144 among 615 app
objects, while 126/126 checked boot objects are identical. v145 inherits but
does not accept v144 Files and is not authorized. Physical unplug raw values,
Dev reconnect retention and the inherited unbounded I2C receive wait remain
unknown; live qualification, non-DAC dimming and 20-minute shutdown are separate
later gates. v146 is reserved/unbuilt for one independent stock-derived PWM
midpoint (`TDFR1=240`, `TDHR1 22→114→22`) using the stock stop/reset/restart
order; generic `HAVE_BACKLIGHT`, fading, DAC policy and LCD sleep remain off.

## Current RAM boot chain

1. Enter JZ4760 USB boot mode (`601a:4760`).
2. Upload the 16 KiB stock-IPL/DDR/LZ4 stage.
3. The stage initializes the stock DDR configuration and starts hwstub
   (`fee1:dead`) from SDRAM.
4. Upload `rockbox.x5` at `0x80004000` and jump to that address.

The exact 16 KiB stage is reproducible with
`x5-research/ddr-chain/build_stage.py`; rebuilding it from the decoded IPL,
LZ4 chain, and current hwstub produces SHA-256
`bf37699aa81b9b40df5610cc2dd1818908213f5970a461595d6793e99bc0e372`.

`x5-research/x5_session.py` automates USB attachment, DDR/hwstub startup, state
capture, execution self-test at `0x80004000`, Rockbox launch, and post-failure
trace recovery. See `x5-research/LIVE_BRINGUP.md` for the one-command workflow.

The RAM application preserves the stock IPL clock and DDR state, skips storage,
and starts USB monitoring early. The diagnostic build additionally supports a
live hwstub beacon ladder; the normal RAM artifact contains no beacon or TCSM
trace dependency.

On 2026-07-17 the startup ladder passed through `lcd_init()`, `usb_init()`, and
`usb_start_monitoring()`. An earlier startup crash was caused by
hwstub leaving CP0 EBase at its TCSM handler address; the X5 entry code now sets
EBase to Rockbox's vectors at `0x80000000` before interrupts can run. The first
continuous launch later returned to the stock firmware, which exposed its
normal `2972:0005` USB Audio 2.0 controller. That identity is not evidence of
Rockbox USB enumeration. The dedicated USB-DAC image now parks after early USB
startup while a longer diagnostic ladder covers the remaining full boot.

The parked `usb-audio-ram-v2` image remained active instead of returning to
stock, but Windows reported `0000:0004 Unknown USB Device (Set Address Failed)`.
The JZ4760 driver was applying `FADDR` before the EP0 status packet completed;
the driver now defers the new address until the following EP0 interrupt and
reports hardware-managed status-packet completion back to `usb_core`.

`usb-audio-windows-soak-v27` is the first confirmed audible Windows build.
Windows 11 ARM64 bound `0525:a4a9 Rockbox media player` to Microsoft's USB
Audio driver. Exclusive and shared WASAPI 48 kHz stereo streams completed, and
audio was heard from the headphone output. The preceding diagnostic received
15,030 consecutive isochronous packets with no drops or overflow. See
`x5-research/USB_AUDIO_WINDOWS.md` for the root causes, target workarounds,
analog power sequence, reproduction command, and artifact hashes.

`usb-audio-lcd-pio-v28` adds the first integrated display candidate. It ports
the then-assumed 88-write R61509-family sequence and stock GPIO order, drives panel
power on `PF0`, and enables the real 50 kHz PWM1 backlight on `PE1`. `PC9`,
previously guessed to be the backlight, is the active-low panel chip select.
Framebuffer updates are bounded PIO for the first visual validation; the image
is RAM-only and passed offline verification. Its first device test produced no
visible display or USB enumeration. That observation did not localize a CPU
stall: the RAM handoff inherits a live MUSB state, so delaying USB setup can
also prevent the replacement firmware from enumerating.

`usb-audio-lcd-stage1-v29` is the follow-up isolation build. It configures the
LCD controller, panel power/reset GPIOs, and PWM1 backlight, but sends no panel
commands and makes every framebuffer update a no-op. USB Audio is otherwise
unchanged from the audible v27 path.

The first v29 RAM test also failed to enumerate, showing only that the same
handoff/enumeration failure can occur without the panel table or pixel path. The v30 live-step
image therefore leaves LCD initialization inert until USB Audio is online, then
applies controller setup, panel power, bus pinmux, chip select, reset,
command/data selection, and PWM backlight as seven timed groups. Host-side USB
polling can identify the first harmful group in one physical boot.

The v30 device run enumerated immediately as `0525:a4a9` and stayed connected
through all seven groups. The display remained visually black, as expected for
an R61509 panel whose register table and GRAM had not yet been initialized.
This proves the base controller/GPIO/PWM writes are safe after USB startup and
points to initialization order as the reason v29 never enumerated. v31 keeps
that ordering, then adds the panel table and a small RGB test pattern as two
separately timed steps.

The v31 host run kept USB continuously present through both new steps. A stock
disassembly audit then found a missing electrical timing detail: FiiO delays
one microsecond before and after every SLCD byte, while v31 relied only on the
controller BUSY flag. v32 reproduces those setup/hold delays exactly; this can
affect the external `PC18` command/data signal even when the JZ4760 controller
itself reports successful transfers.

Both v31 and v32 completed their host timelines with `0525:a4a9` continuously
present, but the panel remained completely black and showed no flash. The
one-microsecond timing correction is valid stock behavior but is not sufficient
by itself. A successful BUSY poll therefore cannot be treated as proof that the
SLCD pins toggled.

A five-way stock-firmware audit corrected three material assumptions. The
active panel routine contains 84 writes; the four leading window writes in the
earlier 88-entry replay belong to a separate helper. Its callback delays are
100/200 microseconds, not milliseconds, and one delay belongs after register
`0x0317`, not `0x0307`. Most importantly, the word `0x1f` previously labeled as
the pixel divider is `LCD_OSDC`; stock computes and writes `LPCDR=0x0d`, giving
about 41.14 MHz from the preserved 576 MHz PLL instead of v32's 18 MHz.

`usb-audio-lcd-clock-table-v33` applies those corrections without enabling LCD
DMA. It keeps USB-first ordering, replays the exact active 84-write table,
writes a bounded 16x400 black/white PIO strip, and enables the PWM backlight
only after pixels are present. Its RAM-only device test remained continuously
enumerated as healthy Microsoft USB Audio for 70 seconds, but the display stayed
completely dark with no backlight, flash, or visible strip. The next diagnostic
therefore separates PWM/backlight electrical state from SLCD panel state and
adds read-only USB register telemetry.

`usb-audio-lcd-telemetry-backlight-v34` fixes a material TCU mismatch found in
that follow-up audit. The previous driver used read-modify-write macros on the
write-only `TESR/TECR` registers; v34 uses stock's direct `= 2` writes, the
running stock maximum-brightness half count `22`, and the exact off remux to
PE1 GPIO-low. It also pulses PE1 static-high for one second, then returns it
low. A fixed device-recipient vendor-IN request (`0xc0/0x5a`) returns a
versioned read-only snapshot of LCD, SLCD, GPIO, TCU, and diagnostic state over
EP0 without adding endpoints or changing the working USB Audio descriptors.

The v34 device run stayed enumerated for the complete 70-second timeline, but
the panel and backlight remained completely dark, including the one-second
static-high PE1 test. Attaching the running device to WSL for the telemetry
request reset the bus and left Windows reporting `0000:0002 Device Descriptor
Request Failed`; an immediate second run reproduced the reset failure.

`usb-audio-reset-telemetry-v35` gave RESET priority over endpoint IRQs, but its
live `usbipd attach` test failed in the same way. The deeper audit found three
additional causes: stale transfer callbacks after reset, the first post-reset
SETUP being consumed while class deconfiguration was pending, and an EP0
status test based on `OUTPKTRDY` instead of `DATAEND`.

`usb-audio-ep0-reset-v36` fixes the full path. Reset now quietly retires stale
endpoints and leaves only EP0 active; the core buffers the first new SETUP; and
EP0 follows the local hwstub's proven acknowledgement sequencing with explicit
hardware status phases. `SET_ADDRESS` is published only after status-IN. The
image passes the expanded offline verifier and awaits a RAM-only reset test.

`usb-audio-lcd-bus-probe-v37` is prepared as the next isolated measurement. It
keeps LCD DMA disabled, holds PC9 high, slows SLCD, sends `0x55/0xaa`, and packs
BUSY plus physical PC pad transitions into the existing read-only snapshot.
It also clears and records PE1 trigger state. Because v37 contains the complete
v36 reset fix and the probe is bounded with the panel deselected, one direct
v37 run is the primary live test. v36 remains the isolation fallback.

The later GPIO bit-bang path produced first light and then a readable Rockbox
exception screen. Holding exceptions on screen identified the full-boot crash
as an SD clock-divider decode bug; after fixing it and allowing a no-storage
boot, v59 reached the normal Rockbox menu and accepted X5 button input. This is
the first complete interactive firmware session rather than a standalone LCD
probe. Its diagnostic USB identity is `0525:a4aa` and it remains RAM-only.

The first interactive image was rotated/mirrored and used an impractically
small 12-pixel fallback font. v60 switches to stock's logical 400x360 geometry,
transforms panel windows to the physical 360x400 GRAM mapping, and embeds a
20-pixel Terminus font so the menu is usable without an SD resource package.

The RAM-only v84 regular-use candidate adds the four-way USB mode selector.
`Charging only` is the safe default; `DAC`, `Files`, and `Dev` enumerate under
separate product IDs. Five consecutive unclean SD-backed boots temporarily
select `Dev`, while successful startup clears the counter. Mode changes now
force a bounded detach/reconnect even if Rockbox's logical cable state is
stale. The first Windows volume request after DAC enumeration no longer
overwrites the player volume loaded from settings; later host volume changes
remain active and use Rockbox's normal delayed status save.

```text
f97bbccdea825a6768bd8199ed4b5601a22125902b45260fd4da8554ef046cbd  rockbox.elf
93e7d4246885ca3d2ffc55b519fc306d57c20d6304ee087fdb67b3a633d83ba0  rockbox.x5
84df20d5fa0dbae620e491ed62338342155183f98a3286fab0b38ee2e55ec81f  rockbox.zip
```

The files are in `artifacts/usb-mode-selector-v84/`. The earlier v82 and v83
directories are mislabeled Dev-profile builds and contain an explicit invalid
artifact notice.

The v85 Dev snapshot command confirmed an audible DAC session from the same
selector image: alternate interface 1 was active at 48 kHz, 1,918,080 bytes
were received, the queue held 30 buffers, no frames were dropped, neither
underflow nor overflow was set, and the saved volume was `-22 dB`. The device
test confirmed that the output sounded clean.

The v86 candidate turns that telemetry into a live on-device DAC screen. It
shows the actual USB stream state, 44.1/48 kHz rate, fixed 16-bit stereo format,
saved/host volume, buffer depth, transfer count, and drop/underflow/overflow
status. Its two meters are driven by the real signed PCM samples received from
Windows. The root menu label now includes the active mode, and mode changes use
a 750 ms software detach plus an explicit JZ4760 disconnect readback so Windows
can rebind Dev, DAC, Files, or Charging without a physical cable cycle. v86 is
offline-verified and remains RAM-only pending its first live UI/re-enumeration
test.

```text
d985f20c1368d16bd4920a9d69b0d7dacd1cd5baae917160e5ea0819789eb2b3  rockbox.elf
5e526b9e080cc43b64f0fb3503709eb277a1e1e9ed0e8eb2e5776c3addf143a8  rockbox.x5
81c9c2110b25c5f148cd380b22773add2198e3d79d43157853deaf92ffb835d3  rockbox.zip
```

The v86 files are in `artifacts/usb-mode-selector-v86/`.

The first v86 live run confirmed the dashboard and dynamic sample-rate display,
but exposed two runtime issues. The meters behaved like a multi-second average,
and 44.1 kHz produced quiet repeated chopping. v87 updates only changed meter
segments, uses immediate attack with roughly 300 ms release, and changes the
44.1 kHz clock from the quantized 44,140.625 Hz (`+921 ppm`) to 44,097.222 Hz
(`-63 ppm`). The existing 48 kHz clock is 47,991.071 Hz (`-186 ppm`).

Switching v87 from Dev to DAC exposed an EP0 teardown race and panicked with
`usb_core: invalid control response ep_state=4`. v88 now disconnects the JZ4760
hardware first, lets already queued USB events drain while the device is
logically extracted, then retires the USB core 50 ms later. Core shutdown also
resets the EP0 state and pending-request flags before the 750 ms reconnect.
This preserves the separate DAC, Files, Dev, and Charging identities without
allowing a host control request to race partially destroyed class state.

v89 moves display damage tracking into the X5 LCD target driver. A 400x360
RGB565 shadow framebuffer plus a one-bit-per-pixel validity map uses 306 KiB of
the configured 64 MiB RAM. Every update is compared exactly in 20x20 tiles,
adjacent dirty tiles are coalesced, and unchanged updates send no panel data.
When at least half the requested tiles changed, the driver sends one rectangle
instead of opening many small panel windows. Each transfer is staged into the
shadow first and marked valid only after completion, so a concurrent draw
cannot make the cache claim pixels that were never sent. Emergency/panic output
still bypasses the mutex and invalidates the shadow. The full verifier passed,
and the first RAM-only boot enumerated as the safe Charging identity
`0525:a4ae`; interactive latency validation is in progress.

```text
9f800b1b0f00e23b1f8deec7be24bec679d762e9c5a8edc4c323561c68a9ead7  rockbox.elf
5f7b384fe8a8405a75ed6805b95003001bf80ad699caf3a645e3afb871070be2  rockbox.x5
ced1ac81b369abe0eb6cba6fa19b9259fce8a6127386de1c12435fad773bc636  rockbox.zip
```

The v89 files are in `artifacts/usb-mode-selector-v89/`.

v90 added compact CPU and RAM utilization indicators to the classic status
bar. The first CPU implementations were invalid: the CP0 version discarded the
sleep interval without accumulating active counts, while the replacement
cleared its scheduler-idle flag before the pending timer IRQ could sample it.
Both therefore tended to display 100%. The v94 live test then proved that this
target reads CP0 Count as a fixed `0xffffffff`, making that register unusable
for accounting. The current, not-yet-device-tested source instead dedicates
otherwise-unused TCU channel 2 to a 187.5 kHz counter and accumulates exact time
spent around scheduler `WAIT` calls over 500 ms. Channel 1 remains the
backlight PWM and channel 5 remains Rockbox's generic timer. RAM usage is
derived from the configured 64 MiB and `core_available()`. Because channels 1
and 2 cross asynchronously into the APB domain, each TCNT2 read checks
`TSTR.REAL2` with a bounded retry and exposes an invalid-read counter in Dev
telemetry.

The Dev monitor also exposes a read-only `clock` report containing both CPU
idle/busy values, TCU2 state, actual CCLK/PLL0, and raw CPCCR/CPPCR0. The RAM handoff currently
inherits the stock 576 MHz PLL and a 576 MHz CPU clock; Rockbox's generic
480 MHz constants and its `boost %` screen are not runtime CPU measurements on
this target. Adjustable-frequency support remains disabled until divider-only
transitions can be validated without changing DDR or peripheral clocks. The
read-only `power` report now includes AXP192 DCDC2 voltage and internal PMIC
temperature so heat can be correlated with load before any voltage work.

v92 adds lossless USB-DAC recording to the SD card. The center button on the
DAC dashboard arms recording while idle, starts it on the first active stream,
and stops/finalizes it when pressed again. The screen reports ARMED, REC,
elapsed audio time, file size, dropped bytes, SAVING, SAVED, and SD errors.
Recordings are standard 16-bit stereo WAV files under `/Recordings`, named from
the RTC when valid, and can be replayed through the normal Files browser.

The USB completion callback only copies the pre-DSP PCM packet into a 1 MiB
single-producer/single-consumer ring. A separate background thread drains that
ring through a 32 KiB buffer, performs all SD I/O, and rewrites the 44-byte RIFF
header at stop. At 48 kHz the ring covers about 5.46 seconds of blocked SD I/O;
if it fills, whole packets are counted and dropped instead of stalling USB or
playback. A sample-rate change finalizes the current WAV and starts another so
every file retains a valid fixed rate. Leaving DAC mode performs a bounded
stop and finalization. The application occupies about 3.25 MiB including BSS
out of the configured 64 MiB, and the complete port verifier passes.

```text
1c55395343d5430dfd2da6253968b77ef65cda6f14aa0acfa5bdcf1a8653b1ae  rockbox.elf
1306752cdb3627a700602aa94685476980cd1f2fbfabb9ee6a310a6ea7b35580  rockbox.x5
cda0a8f1afb175e7f550f0c357ed7272d9dcfffa109db35b5742c4ed8fbc964f  rockbox.zip
```

The v92 files are in `artifacts/usb-mode-selector-v92/`.

The first v92 device test reached the dashboard but displayed `REC ERROR 2`.
This is `ENOENT`, not an SD throughput failure: the X5 declares two SD drives
and Rockbox therefore exposes `/` as a virtual multi-volume namespace. The
recorder had incorrectly treated `/Recordings` as a writable volume root.
v93 resolves the first mounted FAT volume, creates
`/<microSDN>/Recordings`, and makes one local `disk_mount_all()` retry when a
recent Files-mode session has left the cards unmounted. Dev mode also gains a
read-only `storage` command reporting physical cards, mounted volumes, drives,
partitions, and the real root path.

```text
2f5653c776d803a13d56584784fb52b1a3a90896e90147f22ae74d1e8a6a6016  rockbox.elf
3926a6f7b2cb210b5f40c482c57396d2cd99fc0b7f68266eaabf1c8534bbf8b1  rockbox.x5
4341473e8a7bd783a7e687cd9669f26a00af169b975d73ae26667429a7953946  rockbox.zip
```

The v93 files are in `artifacts/usb-mode-selector-v93/`.

The current RAM-only development build now defaults to the `Dev` USB profile
(`0525:a4aa`) at both compile time and selector startup. This keeps the CDC
monitor available after every autonomous deploy; DAC, Files, and Charging-only
remain explicit menu choices with their own product IDs. A full port
verification confirms that the selector ZIP embeds this exact image and that
neither the application nor bootloader exports a NAND write or erase entry
point.

SD bring-up established the external slot as MSC1 on PD20-D25, with PD20 as
DAT0, PD24 as CLK, PD25 as CMD, and PB24 as active-low card detect. The second
slot maps to MSC0 on PE20-23/PE28/PE29 with PB26 detect. These mappings now match
both the stock disassembly and live CMD8 wire response
(`08 00 00 01 aa 13`), so the current fault is not a pin or controller swap.
The hardware controller also emitted valid early CMD55/ACMD41 traffic with the
stock `0x40ff8000` argument.

An audit found that normal initialization selected an 18 MHz MSC parent and
then an experimental cold-prime path silently reset the same controller back
to the stock 24 MHz parent. That duplicate CMD0/CMD8 path is now removed, wire
sampling is compile-time gated out of normal command polling, and the first
controlled test will keep one 18 MHz-parent/`CLKRT=7` configuration throughout.
LPM auto-clock and the stock `RESTO=0xffff` response window are applied in one
hardware-init path. No conclusion about OCR Busy or filesystem validity should
be drawn until that coherent build is tested. All tests through this point were
command-only or sector-zero reads; no card sector was written.

The driver now acknowledges `END_CMD_RES` in polling mode, rejects floating
`0xffffffff` R3 responses, masks only noisy reserved low OCR bits after upper
reserved-bit validation, and uses the decoded FiiO retry window. Experimental
controller-reset, forced-clock, and direct-CMD2 shortcuts were removed after
they failed the isolated probes. Standalone traces are retained under
`x5-research/msc-probe/` for the next physical-card comparison.

The long R2 response path is also corrected ahead of CMD2/CMD9: Ingenic's MSC
FIFO exposes CID/CSD as nine overlapping 16-bit reads, not eight linear reads.
The driver now reconstructs bytes 1-16 with the same framing used by Rockbox's
newer Ingenic controller driver. This path is compiled and verifier-covered,
but remains physically unexercised until the card sets OCR Busy.

```text
5060b3fedc69cf5a519a37b4dc25aac3da29c4e2c4c0b47aa4b044dfae420402  rockbox.elf
1ca1cacb2f2482d409a805dce49b7ed50b2e1bf72dfa2e1d17c0cb45dab7fec3  rockbox.x5
5a93ff07c4a6a774d1dece8e84641e5ebdea065a7b555180f321a10d53d4a19b  rockbox.zip
```

`usb-mode-selector-v94` is the first controlled build after the SD sequencing
audit. It booted from RAM as Dev `0525:a4aa`, retained MSC1 parent selector
`MSCCDR=0x8000001f`, `CLKRT=7`, and `LPM=1`, and returned to the parked hwstub
after read-only diagnostics. This disproved the cold-prime clock conflict as
the only remaining fault: CMD55 completed at the controller but supplied five
zero response bytes to the parser (`parse=18`), so initialization failed before
ACMD41 and no filesystem mounted. `storage`, `sector0`, and `fs-info` confirmed
that no sector was available or written.

The same test measured CCLK and PLL0 at 576 MHz, AXP192 DCDC2 at 1.400 V, and
the PMIC internal sensor at 42.8 C. It also showed CP0 Count fixed at
`0xffffffff`; therefore v94's derived `busy=0` is invalid and must not be used
for thermal conclusions. The exact outputs and hashes are preserved in
`artifacts/usb-mode-selector-v94/README.md`. No further SD image should be
deployed until response FIFO/status ordering and a replacement CPU metric have
been audited offline.

`usb-mode-selector-v95` performed that response-order test. Immediately before
the CMD55 response read, `STAT=0x00004940` and `IREG=0x00002084` showed command
completion with no timeout or CRC error. The driver then consumed all three
`MSC_RES` words before W1C, but they were already `0000/0000/0000`; clearing
`END_CMD_RES` left `IREG=0x00002080`. Thus W1C ordering is not the cause of the
zero response. The image again mounted no volume and performed no sector write,
then returned successfully to the parked hwstub.

The same run validates TCU2 CPU accounting. Two half-second windows reported
95-96% scheduler idle, 4-5% busy, `TSTR.REAL2` valid on every bounded read, and
zero invalid samples. CCLK/PLL0 remained 576 MHz, DCDC2 remained 1.400 V, and
the AXP192 internal sensor reached 49.3 C. Exact output and hashes are preserved
in `artifacts/usb-mode-selector-v95/README.md`.

Post-v95 comparison with the preserved standalone controller dump found the
remaining material difference. That probe returned valid CMD8
(`0800/0001/01aa`) and CMD55 (`3700/0001/0120`) responses with the same
`STAT=0x4940` and `IREG=0x2084` values seen in v95, but it used
`MSCCDR=0x80000017`: a 24 MHz parent and 187.5 kHz at `CLKRT=7`. v95 had
overridden the standard clock selector with `0x8000001f`, producing an 18 MHz
parent and 140.625 kHz. The override is now removed so
`__cpm_select_msc_clk(1)` restores the controller-proven 24 MHz parent. This
change is offline-only until a new RAM test explicitly confirms the register
and command response; it does not reintroduce the duplicate cold-prime reset.

```text
b5b7e397f1e1341d578632f5db3f70c19266974d91419b65da537e27b5ea27ff  rockbox.elf
8ce992bde3ff561baa5d4033a489c360de0238569e705e4b39d17d5a173c5790  rockbox.x5
1eda582b1113035ab0b828a0152a6280514d5c405a11fef1b70ff9f0613a205a  rockbox.zip
```

The candidate is preserved under
`artifacts/usb-mode-selector-v96/` with its exact test contract and safety
status.

The first v96 RAM launch uploaded and verified the complete ELF and jumped to
`0x80004000`, but the player did not re-enumerate as either Dev or hwstub. The
camera was not aimed at the display, so no SD result can be inferred from that
attempt. The next action is recovery through USB ROM/hwstub and preserved-trace
inspection before any source change or second launch.

A subsequent command-only v7 probe isolated MSC1 from the filesystem, DMA,
Rockbox UI, and USB startup. It ran CMD0/CMD8/CMD55/ACMD41 from SDRAM and
returned automatically to a parked hwstub. Starting from the cold DDR stage,
`MSCCDR` was initially zero; the probe applied `0x80000017`, waited for the
clock change to settle, and confirmed the value in a pre-command snapshot.
Every command reached `STAT=0x4940` and `IREG=0x2084`, but all three `MSC_RES`
words remained zero. The settling delay therefore does not explain the cold
failure. Captured CMD-pin windows also differ from the preserved warm-context
probe, so the next comparison must cover inherited board/pin/power state rather
than changing the response parser again.

As a physical control, stock FiiO firmware 2.6 successfully detected the same
card in the same slot, browsed its files, played an audio file from it, and
exported it as working USB storage to Windows. This rules out the card, FAT32
volume, slot contacts, and sustained read path. The remaining fault is a
stock-only board/controller pre-initialization step or inherited state missing
from the cold-ROM Rockbox path.

## Safety

- Do not issue NAND program or erase commands.
- Keep all device experiments RAM-only until a complete, repeated NAND dump
  and tested restore path exist.
- Generated builds belong in `build/`; deliverable snapshots belong in
  `artifacts/`.
