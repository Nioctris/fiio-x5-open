# Code Context

## Files Retrieved
1. `firmware/target/mips/ingenic_jz47xx/fiio_x5/lcd-fiio-x5.c` (lines 39-46, 112-120, 700-812, 936-1051) - X5 shadow framebuffer, damage detection, transfer path, and locking.
2. `firmware/export/config/fiiox5.h` (lines 1-28, 62-85, 140-153) - 400x360 RGB565 display, CPU clocks, plugin/codec reservations, enabled X5 meters.
3. `apps/gui/wps.c` (lines 740-880) - now-playing refresh loop and its `HZ/5` action wait.
4. `apps/recorder/peakmeter.c` (lines 886-947) - existing cached playback peak interface used by skins.
5. `apps/plugins/fft/fft.c` (lines 47-125, 748-800, 1070-1090, 1270-1290) - reusable 1024-point KISS real FFT, mixer-buffer snapshot, plotting/update loop.
6. `apps/plugins/vu_meter.c` (lines 973-1043) - callback-free PCM peak sampling and a one-tick redraw loop.
7. `apps/plugins/oscilloscope.c` (lines 920-989) - callback-free mixer peak access and dirty-rectangle animation patterns.
8. `firmware/target/mips/ingenic_jz47xx/kernel-jz4760.c` (lines 30-81, 96-142) - half-second CPU utilization telemetry based on TCU2 idle time.
9. `firmware/target/mips/ingenic_jz47xx/system-target.h` (lines 118-174) - bounded TCU reads and idle accumulation around CPU `wait`.
10. `apps/gui/statusbar.c` (lines 136-186, 261-285, 357-389) - existing CPU/RAM display and 0.5-second polling cadence.
11. `firmware/target/mips/ingenic_jz47xx/app.lds` (lines 12-31) - DRAM layout and X5 audio-buffer ceiling below parked recovery stub.
12. `apps/plugins/test_fps.c` (lines 169-225, 368-421, 477-528) - existing offline/on-target LCD FPS benchmark structure.

## Key Code

### LCD damage and transfer

The target allocates 20x20 damage tiles and a complete RGB565 shadow plus one validity bit per pixel:

```c
#define LCD_DAMAGE_TILE_WIDTH 20
#define LCD_DAMAGE_TILE_HEIGHT 20
static fb_data lcd_shadow[LCD_WIDTH * LCD_HEIGHT];
static unsigned char lcd_shadow_valid[(LCD_WIDTH * LCD_HEIGHT + 7) / 8];
```

At 400x360 this is 288,000 bytes of shadow and 18,000 bytes of validity state (about 299 KiB total), in addition to Rockbox's framebuffer. `lcd_update_rect()` clips, locks `lcd_mutex`, compares every pixel in intersecting tiles, and either:

- returns with no panel traffic when unchanged;
- sends one whole requested rectangle when at least half of inspected tiles are dirty; or
- coalesces horizontal dirty-tile runs per 20-pixel-high row.

Before panel I/O each run is copied into the shadow, explicitly freezing it against concurrent GUI drawing. Pixel output is column-major because of panel orientation. The hybrid fast PIO path is attempted when ready and falls back to proven GPIO bit-bang on failure; the current config defines both `FIIO_X5_LCD_GPIO_BITBANG` and `FIIO_X5_LCD_HYBRID_PIO`.

**Performance consequence:** animation confined to a narrow, aligned band is favored. A full-screen visualizer changes >=50% of tiles and forces a 144,000-pixel transaction each frame, plus a full damage scan and shadow copy. Sparse bars still incur comparison over the rectangle passed by the caller; pass the smallest union/individual rectangles rather than `lcd_update()`.

### GUI cadence

The WPS main loop waits with `skin_wait_for_action(..., HZ/5)` and performs non-static skin updates around that loop, so the ordinary now-playing baseline is approximately 5 Hz absent events. Existing status CPU/RAM values update only every `MAX(1, HZ/2)`. The stock `vu_meter` plugin redraws full-screen every tick (`button_get_w_tmo(1)`), but that is generic code and not evidence that this X5's GPIO/SLCD path sustains that rate.

### PCM access without callbacks

Two safe, already-established read paths exist:

- GUI/WPS meter: `peak_meter_current_vals()` returns cached L/R values through the normal peakmeter machinery.
- Plugins: `mixer_channel_calculate_peaks(PCM_MIXER_CHAN_PLAYBACK, &peaks)` (VU/oscilloscope) or `mixer_channel_get_buffer(PCM_MIXER_CHAN_PLAYBACK, &count)` (FFT).

The FFT plugin snapshots up to 1024 stereo frames from the playback mixer, downmixes to mono, applies Hann/Hamming, yields, runs fixed-point KISS FFT, and yields again. It explicitly accepts discontinuous windows. This is polling from UI/plugin context; no audio callback modification is required.

### Reusable visualization/DSP pieces

- `apps/plugins/fft/{fft.c,kiss_fft.c,kiss_fftr.c,...}`: complete fixed-point spectrum implementation; X5's max LCD dimension selects `FFT_SIZE 1024`.
- `apps/plugins/oscilloscope.c`: scrolling/peaks visualizations with OSD dirty-update helpers.
- `apps/plugins/vu_meter.c`: simplest stereo level prototype.
- `apps/recorder/peakmeter.[ch]` and `apps/gui/skin_engine/skin_display.c`: integrated WPS peak meters if no spectrum is needed.
- `lib/rbcodec/codecs/lib/fft-ffmpeg.c`: codec-side FFT exists, but coupling UI to codec internals would be a poor first prototype; plugin KISS FFT is isolated and proven.

### CPU/TCU and memory telemetry

`FIIO_X5_SYSTEM_METERS` is enabled. TCU channel 2 counts at EXTAL/64 while the CPU is in WAIT; idle deltas are accumulated by `core_sleep()`, and the tick ISR publishes `100-idle%` every `HZ/2`. `fiiox5_cpu_usage()` is therefore suitable for coarse adaptive telemetry, not per-frame timing. Direct TCU reads require the bounded REAL2 validity protocol; do not duplicate raw register sampling in visualization code. For frame timing use `current_tick`; for coarse load use the existing meter.

RAM usage already uses `core_available()` against configured `MEMORYSIZE`. The target reserves 1 MiB each for codec and plugin buffers. More importantly, `app.lds` caps X5 buflib at `0x81fff000`, immediately below the parked recovery hwstub at `0x82000000`; a visualizer must not enlarge the audio arena or place buffers across that boundary. The existing LCD shadow already costs ~299 KiB. A 1024-point FFT's working data is modest relative to the 1 MiB plugin reservation, but an integrated WPS copy would add permanent BSS unless allocated conditionally.

## Architecture

Playback decoder/DSP feeds the mixer. Existing mixer APIs expose either inexpensive channel peaks or a read-only PCM window to foreground plugin/UI code. Visualization then updates the software framebuffer through normal screen APIs. `lcd_update_rect()` compares it to the target shadow, stages changed runs, and serializes panel writes with `lcd_mutex`. CPU utilization is independently derived from scheduler idle time and can be displayed/recorded at 2 Hz.

No DAC-driver access is needed: the useful samples are pre-DAC mixer PCM. Reading PCM1792 registers would not provide spectral data and would add unsafe hardware coupling.

## Findings and severity

- **High:** A full-screen, high-rate spectrum is likely panel-bus-bound. Current full updates serialize 144,000 pixel writes and become a single transaction when >=50% of tiles change (`lcd-fiio-x5.c:1007-1015`). Do not set a 25-100 Hz target from generic plugin behavior.
- **Medium:** Damage detection is not free: every pixel in the requested area is compared before output, and changed runs are copied again into shadow. Calling full-screen update for a small visualizer defeats most benefits.
- **Medium:** Integrating the FFT directly into WPS permanent code could consume BSS and complicate playback scheduling. Reuse it first as a plugin/offline module and poll mixer data; do not touch codec/audio callbacks.
- **Medium:** CPU telemetry is a half-second average and includes LCD/UI work but cannot diagnose individual frame stalls. Use tick deltas and dropped-frame counters alongside it.
- **Low:** The existing peak API is enough for meters and is substantially cheaper/safer than FFT. It should be the first feasibility stage.
- **Low:** Simulator FPS validates renderer complexity and dirty geometry, not X5 GPIO/SLCD throughput.

## Likely safe frame-rate targets

These are conservative hypotheses pending measurement, not hardware attestations:

1. **5 Hz initial WPS/integrated target**, matching the existing WPS wait cadence.
2. **10 Hz stretch target for a small fixed band** (for example 400x80 or narrower bars), using exact dirty rectangles and peak meters or 1024 FFT no more often than redraw.
3. **15-20 Hz only for sparse/narrow peak animation** after proving CPU headroom and bounded update times.
4. **Avoid >10 Hz full-screen animation** until `test_fps`-style on-target numbers prove it; begin full-screen spectrum at 5 Hz.

Back off when half-second CPU exceeds roughly 70-80%, update duration approaches the frame budget, or audio buffering/interaction shows regression. CPU percentage alone is not an acceptance test.

## Offline prototype plan

1. Create no firmware candidate yet. Build/run the existing simulator target and existing `fft`, `vu_meter`, and `test_fps` plugins to establish functional rendering and allocations.
2. Prototype a standalone plugin mode that generates deterministic synthetic PCM (sine sweep + impulses) into the existing 1024-point KISS FFT. This tests bins/window/scaling without playback, mixer access, callbacks, or hardware.
3. Render only a 400x80 visualization viewport. Track old bar heights and update only changed bar rectangles; align/redraw in 20-pixel tile-aware bands where practical. Add selectable 5/10/15/20 Hz caps based on `current_tick` and count rendered/skipped frames.
4. Add a compile-time or runtime synthetic workload mode showing frame time, skipped frames, approximate pixels requested, and FFT count. Keep CPU telemetry behind the existing target API when eventually built for X5; use simulator timing offline.
5. Separately prototype the read-only plugin polling call (`mixer_channel_calculate_peaks` first, then `mixer_channel_get_buffer`) using existing APIs only. Never retain mixer buffer pointers beyond immediate copying.
6. Compare three offline renderers: stereo peaks, 16/32 FFT bars, and full 200-bin line plot. Reject designs that require full-screen clearing each frame.
7. Only after offline review, package a new RAM-only candidate with one change and an explicit test contract. Actual safe FPS still requires on-target panel timing and audio-underrun observation; that later work is outside this read-only audit.

## Start Here

Open `firmware/target/mips/ingenic_jz47xx/fiio_x5/lcd-fiio-x5.c` lines 936-1051 first. Its tile threshold and rectangle behavior determine whether any visualization geometry is viable; then use `apps/plugins/fft/fft.c` lines 748-800 as the read-only PCM/FFT reference.

## Residual risks

- No on-target LCD throughput measurement was run, so frame-rate recommendations remain conservative estimates.
- Simulator rendering cannot reproduce GPIO bit-bang, SLCD wait budgets, mutex contention, cache effects, or audio underruns.
- The generated build's exact `MEMORYSIZE`, final map free space, and plugin size were not measured in this audit; validate the map before integration.
- `mixer_channel_get_buffer()` ownership/lifetime must remain immediate-copy only; the FFT plugin is the reference behavior.
- The requested supervisor/intercom extension was unavailable due tool configuration; no tool-dependent supervisor coordination is claimed.

## Supervisor coordination

No decision was required. The configured `intercom`/supervisor bridge was unavailable, so findings are provided directly in this artifact.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete review findings with severity and exact source paths are listed under Findings and severity; residual risks are explicitly enumerated."
    }
  ],
  "changedFiles": [],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "Targeted repository read/grep/find inspection",
      "result": "passed",
      "summary": "Traced LCD damage/shadow, WPS cadence, mixer PCM/peaks, FFT/plugins, TCU CPU meter, RAM meter, and linker constraints read-only."
    }
  ],
  "validationOutput": [
    "LCD uses 20x20 damage tiles, ~299 KiB shadow/validity storage, and >=50% dirty-tile whole-rectangle fallback.",
    "WPS baseline wait is HZ/5; CPU/RAM telemetry refreshes at HZ/2.",
    "Existing plugins poll mixer PCM/peaks without modifying audio callbacks.",
    "No repository source files were edited."
  ],
  "residualRisks": [
    "No on-target panel throughput or audio-underrun validation was performed.",
    "Simulator results cannot establish GPIO/SLCD performance.",
    "Exact final build map/free memory remains to be measured before integration."
  ],
  "noStagedFiles": true,
  "diffSummary": "No source diff; only the required audit artifact was written.",
  "reviewFindings": [
    "high: firmware/target/mips/ingenic_jz47xx/fiio_x5/lcd-fiio-x5.c:1007-1015 - full-screen/high-damage animation collapses to one large serialized panel transaction.",
    "medium: firmware/target/mips/ingenic_jz47xx/fiio_x5/lcd-fiio-x5.c:978-1005 - requested rectangles are pixel-compared before output, so oversized updates waste CPU even when sparse.",
    "medium: firmware/target/mips/ingenic_jz47xx/app.lds:19-25 - X5 buflib is capped below the parked recovery stub; visualization buffers must respect this boundary.",
    "low: apps/plugins/fft/fft.c:758-800 - a callback-free immediate-copy PCM/FFT reference already exists."
  ],
  "manualNotes": "Read-only feasibility audit. Intercom/supervisor extension was unavailable by configuration; no supervisor tool call is claimed."
}
```
