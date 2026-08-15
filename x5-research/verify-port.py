#!/usr/bin/env python3
"""Static acceptance checks for the experimental FiiO X5 Rockbox port."""

from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import sys
import zipfile
from pathlib import Path


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)
    print(f"OK  {message}")


def run(*args: str) -> str:
    result = subprocess.run(args, check=True, text=True, capture_output=True)
    return result.stdout


def function_body(source: str, name: str) -> str:
    match = re.search(rf"\b{name}\s*\([^)]*\)\s*\{{", source)
    if not match:
        raise RuntimeError(f"function not found: {name}")

    start = match.end()
    depth = 1
    pos = start
    while pos < len(source) and depth:
        if source[pos] == "{":
            depth += 1
        elif source[pos] == "}":
            depth -= 1
        pos += 1
    if depth:
        raise RuntimeError(f"unterminated function: {name}")
    return source[start : pos - 1]


def python_function_body(source: str, name: str) -> str:
    match = re.search(rf"^def\s+{re.escape(name)}\s*\(", source, re.M)
    if not match:
        raise RuntimeError(f"Python function not found: {name}")
    next_function = re.search(r"^def\s+", source[match.end():], re.M)
    end = (match.end() + next_function.start()
           if next_function else len(source))
    return source[match.start():end]


def macro_int(source: str, name: str) -> int:
    match = re.search(
        rf"^#define\s+{re.escape(name)}\s+((?:0x[0-9a-f]+)|(?:\d+))[uUlL]*\s*$",
        source,
        re.I | re.M,
    )
    if not match:
        raise RuntimeError(f"integer macro not found: {name}")
    return int(match.group(1), 0)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def elf_symbol_value(nm_output: str, name: str) -> int:
    match = re.search(
        rf"^([0-9a-f]+)\s+\S\s+{re.escape(name)}$",
        nm_output,
        re.I | re.M,
    )
    if not match:
        raise RuntimeError(f"ELF symbol not found: {name}")
    return int(match.group(1), 16) & 0xffffffff


def load_segments(readelf_output: str) -> list[tuple[int, int]]:
    segments = []
    for line in readelf_output.splitlines():
        fields = line.split()
        if fields and fields[0] == "LOAD":
            start = int(fields[2], 16)
            size = int(fields[5], 16)
            segments.append((start, start + size))
    return segments


def jz4760_pll_rate(requested: int, xtal: int = 12_000_000) -> int:
    """Return the PLL rate selected by Rockbox's pll_calc_m_n_od()."""
    best_distance = 0xffffffff
    best_rate = 0
    for od in (1, 2, 4, 8):
        if not 500_000_000 <= requested * od <= 1_500_000_000:
            continue
        for n in range(2, 16):
            if xtal // n < 1_000_000:
                break
            for encoded_m in range(4, 0x80):
                rate = xtal * (encoded_m * 2) // (n * od)
                distance = abs(rate - requested)
                if distance < best_distance:
                    best_distance = distance
                    best_rate = rate
                    if distance == 0:
                        return best_rate
    return best_rate


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--app-build", type=Path, required=True)
    parser.add_argument("--audio-build", type=Path)
    parser.add_argument("--combo-build", type=Path)
    parser.add_argument("--selector-build", type=Path)
    parser.add_argument("--boot-build", type=Path, required=True)
    parser.add_argument("--tool-prefix", default="mipsel-elf-")
    args = parser.parse_args()

    source = args.source.resolve()
    app = args.app_build.resolve()
    audio_build = args.audio_build.resolve() if args.audio_build else None
    combo_build = args.combo_build.resolve() if args.combo_build else None
    selector_build = args.selector_build.resolve() if args.selector_build else None
    boot = args.boot_build.resolve()
    config_text = (source / "firmware/export/config/fiiox5.h").read_text()
    usb_text = (source / "firmware/target/mips/ingenic_jz47xx/usb-jz4760.c").read_text()
    audio_text = (source / "firmware/usbstack/usb_audio.c").read_text()
    hid_text = (source / "firmware/usbstack/usb_hid.c").read_text()
    hid_header_text = (source / "firmware/usbstack/usb_hid.h").read_text()
    x5_link_host_text = (source / "x5-research/x5-link.py").read_text()
    x5_control_host_text = (source / "x5-research/x5-control.py").read_text()
    pll172_diag_text = (source / "firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c").read_text() if (source / "firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.c").is_file() else ""
    codec_text = (source / "firmware/drivers/audio/pcm1792.c").read_text()
    target_audio_text = (source / "firmware/target/mips/ingenic_jz47xx/fiio_x5/audiohw-fiio_x5.c").read_text()
    system_text = (source / "firmware/target/mips/ingenic_jz47xx/system-jz4760.c").read_text()
    pcm_text = (source / "firmware/target/mips/ingenic_jz47xx/pcm-jz4760.c").read_text()
    power_text = (source / "firmware/target/mips/ingenic_jz47xx/fiio_x5/power-fiio_x5.c").read_text()
    lcd_text = (source / "firmware/target/mips/ingenic_jz47xx/fiio_x5/lcd-fiio-x5.c").read_text()
    backlight_text = (source / "firmware/target/mips/ingenic_jz47xx/fiio_x5/backlight-fiio_x5.c").read_text()
    timer_text = (source / "firmware/target/mips/ingenic_jz47xx/timer-jz4760.c").read_text()
    core_text = (source / "firmware/usbstack/usb_core.c").read_text()
    core_header_text = (source / "firmware/export/usb_core.h").read_text()
    audio_def_text = (source / "firmware/usbstack/usb_audio_def.h").read_text()
    usb_manager_text = (source / "firmware/usb.c").read_text()
    build_config_text = (source / "firmware/export/config.h").read_text()
    button_text = (source / "firmware/target/mips/ingenic_jz47xx/fiio_x5/button-fiio_x5.c").read_text()
    gpio_debug_text = (source / "firmware/target/mips/ingenic_jz47xx/debug-jz4760.c").read_text()
    kernel_text = (source / "firmware/target/mips/ingenic_jz47xx/kernel-jz4760.c").read_text()
    keymap_text = (source / "apps/keymaps/keymap-xduoox3.c").read_text()
    main_text = (source / "apps/main.c").read_text()
    settings_text = (source / "apps/settings.c").read_text()
    session_text = (source / "x5-research/x5_session.py").read_text()
    jzboot_text = (source / "x5-research/jzboot.py").read_text()
    serial_text = (source / "firmware/usbstack/usb_serial.c").read_text()
    debug_monitor_text = (source / "firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.c").read_text()
    sd_driver_text = (source / "firmware/target/mips/ingenic_jz47xx/ata-sd-jz4760.c").read_text()
    control_host_text = (source / "x5-research/x5-control.py").read_text()
    msc_diag_host_text = (source / "x5-research/read-x5-msc-diag.py").read_text()
    windows_audio_text = (source / "x5-research/check-windows-usb-audio.ps1").read_text()
    usb_header_text = (source / "firmware/export/usb.h").read_text()
    settings_list_text = (source / "apps/settings_list.c").read_text()
    settings_menu_text = (source / "apps/menus/settings_menu.c").read_text()
    root_menu_text = (source / "apps/root_menu.c").read_text()
    usb_screen_text = (source / "apps/gui/usb_screen.c").read_text()
    usb_ui_text = (source / "apps/fiiox5_usb_ui.c").read_text()
    app_sources_text = (source / "apps/SOURCES").read_text()
    statusbar_text = (source / "apps/gui/statusbar.c").read_text()
    statusbar_header_text = (source / "apps/gui/statusbar.h").read_text()
    app_linker_text = (
        source / "firmware/target/mips/ingenic_jz47xx/app.lds"
    ).read_text()
    icons_text = (source / "apps/recorder/icons.c").read_text()
    icons_header_text = (source / "apps/recorder/icons.h").read_text()
    system_target_text = (source / "firmware/target/mips/ingenic_jz47xx/system-target.h").read_text()
    selector_default = "#define FIIO_X5_USB_MODE_SELECTOR" in config_text
    x5_hid_link = "#define FIIO_X5_USB_HID_LINK" in config_text
    x5_uac2 = "#define FIIO_X5_USB_AUDIO_UAC2" in config_text
    x5_uac2_microframes = (
        "#define FIIO_X5_USB_AUDIO_HS_MICROFRAMES" in config_text
    )
    x5_uac2_prebuffer = (
        "#define FIIO_X5_USB_AUDIO_PREBUFFER_POLICY" in config_text
    )
    x5_audio_live_diag = (
        "#define FIIO_X5_USB_AUDIO_LIVE_DIAGNOSTICS" in config_text
    )
    x5_sequential_microframes = (
        "usb_audio_microframe_finish_packet" in audio_text
    )
    x5_dma_diagnostics = (
        "#define FIIO_X5_USB_AUDIO_DMA_DIAGNOSTICS" in config_text
    )
    x5_direct24 = "#define FIIO_X5_USB_AUDIO_DIRECT_24" in config_text
    x5_pll172_diag = "#define FIIO_X5_PLL172_DIAGNOSTIC" in config_text
    x5_pll172_mclk = (
        "#define FIIO_X5_PLL172_MCLK_DIAGNOSTIC" in config_text
    )
    x5_pll172_bclk = (
        "#define FIIO_X5_PLL172_BCLK_DIAGNOSTIC" in config_text
    )
    x5_pll172_oss24 = (
        "#define FIIO_X5_PLL172_OSS24_DIAGNOSTIC" in config_text
    )
    x5_pll172_bclk_on = (
        "#define FIIO_X5_PLL172_BCLK_ON_DIAGNOSTIC" in config_text
    )
    x5_pll172_record_only = (
        "#define FIIO_X5_PLL172_RECORD_ONLY" in config_text
    )
    serial_diagnostics = (
        (app / "firmware/usbstack/usb_serial.o").is_file()
        and not (app / "firmware/usbstack/usb_audio.o").is_file()
    )

    require(re.search(
                r"#define HW_SAMPR_CAPS\s+\(SAMPR_CAP_44 \| SAMPR_CAP_48 \|\s*\\?\s*SAMPR_CAP_88 \| SAMPR_CAP_96\)",
                config_text),
            "target advertises exactly 44.1/48/88.2/96 kHz PCM")
    if selector_default:
        require(macro_int(config_text, "USB_VENDOR_ID") == 0x0525 and
                macro_int(config_text, "FIIO_X5_USB_PID_DEV") == 0xa4aa and
                "#define USB_PRODUCT_ID FIIO_X5_USB_PID_DEV" in config_text,
                "target defaults to the selector Dev identity 0525:a4aa")
    else:
        expected_product_id = 0xa4aa if serial_diagnostics else 0xa4a9
        require(macro_int(config_text, "USB_VENDOR_ID") == 0x0525 and
                macro_int(config_text, "USB_PRODUCT_ID") == expected_product_id,
                f"target uses the expected Rockbox USB identity 0525:{expected_product_id:04x}")
    if serial_diagnostics:
        require("#define USB_ENABLE_SERIAL" in build_config_text and
                "#undef USB_ENABLE_AUDIO" in build_config_text,
                "diagnostic profile enables CDC serial and disables USB Audio")
        serial_complete = function_body(serial_text, "usb_serial_transfer_complete")
        require("fiiox5_debug_serial_receive(receive_buffer" in serial_complete and
                serial_complete.find("fiiox5_debug_serial_receive(receive_buffer") <
                serial_complete.find("usb_drv_recv_nonblocking(EP_OUT"),
                "CDC monitor handles bounded input before rearming reception")
        require("#ifdef FIIO_X5_USB_SERIAL_MONITOR" in serial_text and
                ".bmCapabilities     = 0" in serial_text,
                "CDC monitor avoids the unneeded line-coding control-OUT handshake")
        require("transit_buffer_storage[TRANSIT_BUFFER_SIZE + 1]" in serial_text and
                "receive_buffer_storage[RECV_BUFFER_SIZE + 1]" in serial_text and
                "&transit_buffer_storage[1]" in serial_text and
                "&receive_buffer_storage[1]" in serial_text,
                "CDC monitor forces bounded short packets through target PIO")
        require(all(f'!strcmp(command, "{command}")' in debug_monitor_text
                    for command in ("ping", "lcd", "storage", "sector0", "sdstate", "sdprobe", "power", "hpfp", "hpfpa", "hpfps", "audio", "fast-on", "fast-off",
                                    "fb-info", "hwstub", "help")) and
                all(f'!strcmp(command, "key-{key}")' in debug_monitor_text
                    for key in ("up", "down", "select", "back", "shortcut",
                                "prev", "next")) and
                "ERR unknown command" in debug_monitor_text and
                not re.search(r"REG_[A-Z0-9_]+\s*=", debug_monitor_text) and
                "memcpy(command, data, used)" in debug_monitor_text,
                "serial monitor exposes only bounded whitelisted diagnostics")
        fingerprint = function_body(power_text, "fiiox5_headphone_fingerprint")
        require(all(address in fingerprint for address in
                    ("0x64", "0x82", "0x90")) and
                all(size in fingerprint for size in
                    ("sizeof(adc)", "sizeof(enable)", "sizeof(control)")) and
                "mutex_lock(&axp192_i2c_mutex)" in fingerprint and
                "mutex_unlock(&axp192_i2c_mutex)" in fingerprint and
                "fiiox5_headphone_fingerprint(fingerprint);" in debug_monitor_text and
                "HPFP tick=%lu" in debug_monitor_text and
                'monitor.text("hpfp")' in control_host_text and
                'args.command == "hpfp-csv"' in control_host_text and
                "HPFP_SAMPLES = 100" in control_host_text,
                "Dev exposes serialized read-only AXP192 headphone fingerprint capture")
        active_fingerprint = function_body(
            power_text, "fiiox5_headphone_active_fingerprint")
        require(all(register in active_fingerprint for register in
                    ("AXP192_REG_ADC_ENABLE2", "AXP192_REG_ADC_INPUT_RANGE",
                     "AXP192_REG_GPIO0_CONTROL", "AXP192_REG_GPIO1_CONTROL",
                     "AXP192_REG_GPIO2_CONTROL", "AXP192_REG_GPIO3_CONTROL")) and
                "#define AXP192_GPIO_ADC_ENABLE_MASK 0x0e" in power_text and
                "#define FIIOX5_HP_ACTIVE_REGISTERS  4" in power_text and
                "AXP192_GPIO_ADC_ENABLE_MASK" in active_fingerprint and
                "AXP192_GPIO012_ADC_MODE" in active_fingerprint and
                "FIIOX5_HP_ACTIVE_REGISTERS" in active_fingerprint and
                "Keep 0x95 in the saved/reported baseline, but never write it" in
                    active_fingerprint and
                "axp192_read_unlocked(registers[4]" in active_fingerprint and
                "headphone_probe_active = true;" in active_fingerprint and
                "headphone_probe_active = false;" in active_fingerprint and
                "sleep(MAX(HZ / 10, 1))" in active_fingerprint and
                "sleep(MAX(HZ / 20, 1))" in active_fingerprint and
                "goto restore;" in active_fingerprint and
                "axp192_write_verify_unlocked(registers[0]" in active_fingerprint and
                "FIIOX5_HP_ACTIVE_SAMPLES" in active_fingerprint and
                "fiiox5_headphone_active_fingerprint(fingerprint);" in debug_monitor_text and
                "fiiox5_hwstub_return_deferred" in debug_monitor_text and
                "fiiox5_headphone_probe_active()" in
                    function_body(debug_monitor_text, "fiiox5_return_to_hwstub") and
                'monitor.text("hpfp")' in
                    function_body(control_host_text,
                                  "capture_active_headphone_fingerprints") and
                'monitor.text("hpfpa")' in control_host_text and
                'args.command == "hpfpa-csv"' in control_host_text and
                "HPFPA_CYCLES = 13" in control_host_text,
                "Dev active probe is bounded, backgrounded, baseline-checked, and restored")
        require("hpfpt" not in debug_monitor_text and
                "hpfpt" not in control_host_text and
                "beep_play" not in debug_monitor_text,
                "rejected v112 square-wave stimulus is absent")
        sine_probe = function_body(debug_monitor_text,
                                   "sync_headphone_sine_probe")
        sine_prepare = function_body(debug_monitor_text, "sync_prepare_sine")
        require("#define X5_SINE_FREQUENCY_HZ  37" in debug_monitor_text and
                "#define X5_SINE_DURATION_MS   800" in debug_monitor_text and
                "#define X5_SINE_FADE_MS       100" in debug_monitor_text and
                "#define X5_SINE_AMPLITUDE     512" in debug_monitor_text and
                "fp_sincos(phase, NULL)" in sine_prepare and
                "envelope = i" in sine_prepare and
                "envelope = remaining" in sine_prepare and
                "audio_status() != 0" in sine_probe and
                "mixer_channel_play_data(PCM_MIXER_CHAN_BEEP" in sine_probe and
                "fiiox5_headphone_active_fingerprint(fingerprint);" in sine_probe and
                "mixer_channel_stop(PCM_MIXER_CHAN_BEEP);" in sine_probe and
                "fiiox5_sine_probe_active = true;" in sine_probe and
                "fiiox5_sine_probe_active = false;" in sine_probe and
                'sync_headphone_sine_probe();' in debug_monitor_text and
                '"hpfps"' in control_host_text and
                "hpfps-csv" not in control_host_text and
                not re.search(r"audiohw_set_(?:volume|frequency)|sound_set|setvol",
                              sine_probe),
                "clean sine probe is single-shot, faded, bounded, and recovery-guarded")
        sector0 = function_body(debug_monitor_text, "fiiox5_debug_serial_receive")
        require("storage_read_sectors(0, 0, 1, sector0)" in sector0 and
                "storage_write_sectors" not in debug_monitor_text and
                "p%d=%02x:%lu:%lu" in sector0,
                "Dev monitor exposes one bounded read-only sector-zero diagnostic")
        require("fiiox5_sd_debug_state(0, sd);" in sector0 and
                "REG_MSC_STAT(channel)" in sd_driver_text and
                "sd_debug_last_cmd[drive] = cmd;" in sd_driver_text,
                "Dev monitor exposes bounded read-only SD init telemetry")
        require("fiiox5_sd_bitbang_probe(sd);" in sector0 and
                "fiiox5_sd_bb_send(bus, cmd0);" in sd_driver_text and
                "fiiox5_sd_bb_send(bus, cmd8);" in sd_driver_text and
                "fiiox5_sd_bb_probe_bus(&msc1_pd, state);" in sd_driver_text and
                "fiiox5_sd_bb_probe_bus(&msc0_pe, state + 8);" in sd_driver_text and
                "sd_init_gpio();" in function_body(sd_driver_text, "fiiox5_sd_bitbang_probe"),
                "Dev monitor exposes a bounded CMD0/CMD8 GPIO probe and restores pinmux")
        require("usb_audio_get_debug_snapshot" in debug_monitor_text and
                "bytes_received" in audio_text and
                "usb_audio_capture_debug_snapshot();" in
                    function_body(audio_text, "usb_audio_disconnect"),
                "Dev mode retains a bounded snapshot of the preceding DAC session")
        fb_send = function_body(debug_monitor_text, "debug_send_fb")
        fb_parse = function_body(debug_monitor_text, "debug_parse_fb_offset")
        require("lcd_framebuffer_default.get_address_fn" in fb_send and
                "X5_FB_CHUNK_PIXELS" in fb_send and
                "value >= LCD_WIDTH * LCD_HEIGHT" in fb_parse and
                "dump_framebuffer" in control_host_text and
                "format=rgb565le" in control_host_text,
                "host can dump only the bounded logical LCD framebuffer")
        require("create_thread(sync_thread" in debug_monitor_text and
                "sync_valid_relative_path" in debug_monitor_text and
                "X5_SYNC_MAX_FILE_SIZE" in debug_monitor_text and
                "crc_32r" in debug_monitor_text and
                "fsync(sync_transfer.fd)" in debug_monitor_text and
                ".x5sync.tmp" in debug_monitor_text and
                "path_strip_volume(RB_ROOT_CONTENTS_DIR" in debug_monitor_text and
                'strlcpy(root, "/", root_size);' in debug_monitor_text and
                "root[strlen(root) - 1] == '/'" in debug_monitor_text and
                "fiiox5_debug_serial_disconnect();" in serial_text,
                "Dev mode provides root-aware bounded file sync with CRC and cleanup")
        require(all(command in control_host_text for command in
                    ('"fs-info"', '"fs-stat"', '"fs-mkdir"', '"put"',
                     '"sync"', '"themes"')) and
                "self.sync_info()" in control_host_text and
                "zlib.crc32" in control_host_text,
                "host control tool provides checked file and theme synchronization")
        hwstub_return = function_body(debug_monitor_text,
                                      "fiiox5_return_to_hwstub")
        require('jzboot("stub-load", str(HWSTUB), "--address", "0x82000000")' in session_text and
                "((void (*)(void))0x82000000)();" in debug_monitor_text and
                "fiiox5_sine_probe_active" in hwstub_return and
                "mixer_reset();" in hwstub_return and
                "audiohw_close();" in hwstub_return and
                hwstub_return.find("fiiox5_headphone_probe_active()") <
                    hwstub_return.find("mixer_reset();") <
                    hwstub_return.find("audiohw_close();") <
                    hwstub_return.find("disable_irq();") <
                    hwstub_return.find("((void (*)(void))0x82000000)();") and
                "stub[0] != 0x04100001" in debug_monitor_text and
                "HWSTUB_RETURN_CHORD" in button_text and
                "fiiox5_return_to_hwstub();" in
                    function_body(button_text, "fiiox5_recovery_tick") and
                "fiiox5_recovery_tick();" in function_body(kernel_text, "TCU0"),
                "normal sessions park a validated hwstub and expose ISR recovery")
        require("#define GPIO_LINE_MUTE  (32 * 0 + 25)" in
                    target_audio_text and
                "#define GPIO_LINE_MUTE  (32 * 1 + 25)" not in
                    target_audio_text,
                "line mute uses stock PA25 rather than unrelated PB25")
    hwstub_screen = function_body(debug_monitor_text, "fiiox5_show_hwstub_screen")
    emergency_update = function_body(lcd_text, "fiiox5_lcd_emergency_update")
    require("DEBUG MODE" in hwstub_screen and "USB fee1:dead" in hwstub_screen and
            "fiiox5_lcd_emergency_update();" in hwstub_screen and
            "gpio_bus_init();" in emergency_update and
            "panel_set_window(0, 0, LCD_WIDTH, LCD_HEIGHT)" in emergency_update and
            "mutex_lock" not in emergency_update,
            "hwstub recovery leaves a lock-independent debug screen on the LCD")
    require("#define HAVE_USB_DEVICE_VENDOR_REQUEST" in config_text,
            "target enables fixed read-only USB diagnostic requests")
    packet_size = macro_int(config_text, "USB_AUDIO_MAX_PACKET_SIZE")
    if x5_direct24:
        required_packet = (48000 * 2 * 3 + 999) // 1000 + 2 * 3
    else:
        required_packet = (96000 * 2 * 2 + 999) // 1000
        if x5_uac2:
            required_packet += 2 * 2  # one additional stereo audio slot
    require(packet_size == required_packet and packet_size <= 512 and
            macro_int(config_text,
                      "USB_AUDIO_EP_ALLOC_MAX_PACKET_SIZE") == packet_size,
            f"audio descriptor/allocation packet size {packet_size} safely covers the target stereo format within the 512-byte FIFO")
    if x5_direct24:
        hs_packet = macro_int(config_text, "USB_AUDIO_HS_MAX_PACKET_SIZE")
        require(hs_packet == (192000 * 2 * 3 // 8000) + 2 * 3 and
                hs_packet * 8 == 1200 and
                (hs_packet * 8 // 3) * 4 <= 4096 and
                macro_int(config_text, "USB_AUDIO_FS_MAX_PACKET_SIZE") == 294,
                "direct S24 uses bounded HS192 microframes and a valid FS48 fallback")
    require(macro_int(config_text, "USB_NUM_ENDPOINTS") == 3,
            "endpoint budget is EP0 plus two bidirectional endpoint numbers")
    if x5_hid_link:
        require("#define USB_HAS_INTERRUPT" in config_text and
                "USB_DISABLE_HID" not in config_text,
                "X5 DAC allocates media HID on an independent interrupt-IN direction")
    else:
        require("#define USB_DISABLE_HID" in config_text,
                "HID is disabled when X5 Link is not configured")

    completion = function_body(usb_text, "ep_transfer_complete_and_notify")
    release_pos = completion.find("ep_transfer_completed(ep);")
    notify_pos = completion.find("usb_core_transfer_complete(")
    require(0 <= release_pos < notify_pos,
            "JZ4760 releases an endpoint before invoking reentrant completion callbacks")
    require(usb_text.count("ep_transfer_complete_and_notify(ep, endpoint, USB_DIR_OUT") >= 2,
            "PIO and DMA OUT completions use the reentrant-safe helper")

    fast = function_body(audio_text, "usb_audio_fast_transfer_complete")
    require("EP_NUM(EP_ISO_OUT)" in fast and "dir == USB_DIR_OUT" in fast,
            "audio data completion is matched by endpoint number and OUT direction")
    require("EP_NUM(EP_ISO_FEEDBACK_IN)" in fast and "dir == USB_DIR_IN" in fast,
            "feedback completion is matched independently by IN direction")
    require("length <= 4" not in fast,
            "audio packets are not classified by a feedback-length heuristic")

    record_capture = function_body(audio_text, "usb_audio_record_capture")
    record_thread = function_body(usb_ui_text, "usb_recorder_thread")
    record_drain = function_body(usb_ui_text, "usb_recorder_drain")
    record_finalize = function_body(usb_ui_text, "usb_recorder_finalize")
    record_stop = function_body(usb_ui_text, "usb_recorder_stop_and_finalize")
    record_start_request = function_body(usb_ui_text, "usb_recorder_start")
    record_stop_request = function_body(usb_ui_text, "usb_recorder_stop")
    if not x5_direct24:
        require("#define FIIO_X5_USB_RECORDING" in config_text and
                macro_int(audio_text, "USB_RECORD_RING_SIZE") == 1024 * 1024 and
                "usb_audio_record_capture(rx_buffer, length);" in fast and
                fast.find("usb_audio_record_capture(rx_buffer, length);") <
                    fast.find("dsp_process(dsp, &src, &dst, false);") and
                "memcpy" in record_capture and
                not re.search(r"\b(?:open|write|fsync|mkdir)\s*\(", record_capture),
                "DAC recorder taps PCM into a 1 MiB lock-free ring before DSP")
        require("queue_wait_w_tmo" in record_thread and
                "usb_audio_record_read" in record_drain and
                "usb_recorder_drain" in record_thread and
                'open(filename, O_CREAT | O_TRUNC | O_WRONLY' in record_thread and
                "usb_recorder_finalize" in record_thread and
                "lseek(fd, 0, SEEK_SET)" in record_finalize and
                "fsync(fd)" in record_finalize and
                'memcpy(&header[0], "RIFF", 4)' in usb_ui_text and
                'USB_REC_FOLDER          "Recordings"' in usb_ui_text and
                "volume_ismounted(volume)" in usb_ui_text and
                "make_volume_root(volume, volume_root)" in usb_ui_text and
                "disk_mount_all();" in usb_ui_text,
                "background recorder writes and finalizes standard WAV files on SD")
        connected_pos = record_thread.find("if (event.id == SYS_USB_CONNECTED)")
        lock_pos = record_thread.find(
            "usb_recorder_storage_locked = true;", connected_pos)
        cancel_pos = record_thread.find(
            "usb_recorder_status.state == USB_REC_STARTING", lock_pos)
        cancel_state_pos = record_thread.find(
            "usb_recorder_publish_locked(USB_REC_ERROR", cancel_pos)
        finish_pos = record_thread.find(
            "usb_recorder_stop_and_finalize", cancel_state_pos)
        inactive_pos = record_thread.find("active = false;", finish_pos)
        ack_pos = record_thread.find(
            "usb_acknowledge(SYS_USB_CONNECTED_ACK, event.data);", connected_pos)
        wait_pos = record_thread.find(
            "usb_wait_for_disconnect(&usb_recorder_queue);", ack_pos)
        unlock_pos = record_thread.find(
            "usb_recorder_storage_locked = false;", wait_pos)
        resume_pos = record_thread.find("continue;", unlock_pos)
        normal_drain_pos = record_thread.find(
            "if (active && event.id != USB_REC_EVENT_STOP")
        start_publish_pos = record_start_request.find(
            "usb_recorder_publish_locked(USB_REC_STARTING")
        start_post_pos = record_start_request.find(
            "queue_post(&usb_recorder_queue, USB_REC_EVENT_START")
        stop_publish_pos = record_stop_request.find(
            "usb_recorder_publish_locked(USB_REC_STOPPING")
        stop_post_pos = record_stop_request.find(
            "queue_post(&usb_recorder_queue, USB_REC_EVENT_STOP")
        require("queue_init(&usb_recorder_queue, true);" in usb_ui_text and
                "queue_init(&usb_recorder_queue, false);" not in usb_ui_text and
                0 <= connected_pos < lock_pos < cancel_pos < cancel_state_pos <
                    finish_pos < inactive_pos < ack_pos < wait_pos < unlock_pos <
                    resume_pos < normal_drain_pos and
                record_thread.count("usb_recorder_stop_and_finalize") == 2 and
                "!usb_recorder_storage_locked" in record_start_request and
                0 <= start_publish_pos < start_post_pos <
                    record_start_request.find(
                        "mutex_unlock(&usb_recorder_mutex);", start_post_pos) and
                "!usb_recorder_storage_locked" in record_stop_request and
                0 <= stop_publish_pos < stop_post_pos <
                    record_stop_request.find(
                        "mutex_unlock(&usb_recorder_mutex);", stop_post_pos) and
                0 <= record_stop.find("usb_audio_record_stop();") <
                    record_stop.find("usb_recorder_drain(") <
                    record_stop.find("usb_recorder_finalize(") <
                    record_stop.find("*fd = -1;") and
                "*error = saved_errno;" in record_stop and
                "if (close(fd) < 0)" in record_finalize,
                "recorder serializes commands, closes before exact Files ACK, and waits for disconnect")
        dac_screen = function_body(usb_ui_text, "fiiox5_usb_dac_screen")
        require("case ACTION_WPS_PLAY:" in dac_screen and
                "ARMED   waiting for audio" in usb_ui_text and
                "REC  %02lu:%02lu" in usb_ui_text and
                "SAVED  %02lu:%02lu" in usb_ui_text and
                "recording.frequency != snapshot.frequency" in dac_screen and
                "usb_recorder_stop_and_wait();" in dac_screen,
                "DAC dashboard arms, reports, splits, and safely stops recordings")

    require("PCM1792_ATLD_ON | PCM1792_FMT_24_I2S" in codec_text,
            "PCM1792A uses the device-tested stock X5 24-bit I2S mode")
    target_init = function_body(target_audio_text, "pcm1792_target_init")
    require("__i2s_select_i2s();" in target_init and
            "__i2s_set_oss_sample_size(16);" in target_init,
            "JZ4760 AIC accepts Rockbox's 16-bit source samples")
    require("DMAC_DCMD_SWDH_32" in pcm_text and "DMAC_DCMD_DWDH_16" in pcm_text,
            "PCM DMA reads stereo pairs and writes 16-bit FIFO samples")

    clock_sets = (
        (44_100, 508_000_000, 45, 4),
        (88_200, 508_000_000, 45, 2),
        (48_000, 516_000_000 // 2 // 3, 7, 4),
        (96_000, 516_000_000 // 2 // 3, 7, 2),
    )
    require("case HW_FREQ_88:" in target_audio_text and
            "case HW_FREQ_96:" in target_audio_text and
            "__i2s_set_i2sdiv(bclk_div - 1);" in target_audio_text,
            "I2S clocking selects 64fs BCLK for base and double-rate families")
    for nominal_rate, pll_request, mclk_div, bclk_div in clock_sets:
        pll_rate = jz4760_pll_rate(pll_request)
        actual_rate = pll_rate / mclk_div / bclk_div / 64
        error_ppm = (actual_rate / nominal_rate - 1) * 1_000_000
        require(abs(error_ppm) < 250,
                f"{nominal_rate} Hz clock resolves to {actual_rate:.3f} Hz ({error_ppm:+.1f} ppm)")
    if x5_direct24:
        direct_rate = jz4760_pll_rate(172_000_000) / 7 / 2 / 64
        direct_ppm = (direct_rate / 192_000 - 1) * 1_000_000
        require(abs(direct_ppm) < 250 and
                "pcm1792_target_apply_clock_bounded(172000000, 7, 2)" in
                    target_audio_text and
                "516000000, 21, 2" not in
                    function_body(target_audio_text,
                                  "fiiox5_pcm24_set_frequency") and
                "SAMPR_CAP_192" not in config_text,
                f"direct USB clock resolves to {direct_rate:.3f} Hz ({direct_ppm:+.1f} ppm) with bounded PLL lock and without enabling local 192 kHz")

    axp_write = function_body(power_text, "axp192_write_unlocked")
    require("i2c_readmem" in power_text and
            len(re.findall(r"\bi2c_write\s*\(", power_text)) == 1 and
            "const unsigned char command[2] = { reg, value };" in axp_write and
            "i2c_writemem" not in power_text and
            all(register in power_text for register in
                ("AXP192_REG_ADC_ENABLE2", "AXP192_REG_GPIO0_CONTROL",
                 "AXP192_REG_GPIO1_CONTROL", "AXP192_REG_GPIO2_CONTROL",
                 "AXP192_REG_GPIO3_CONTROL")) and
            "AXP192_REG_ADC_INPUT_RANGE, &range, 1" in power_text and
            "axp192_write_unlocked(AXP192_REG_ADC_INPUT_RANGE" not in power_text,
            "AXP192 writes are confined to the bounded GPIO0-2 ADC transaction; GPIO3 range/control stay read-only")

    gpio_snapshot = function_body(gpio_debug_text, "gpio_monitor_snapshot")
    require(all(register in gpio_snapshot for register in
                ("REG_GPIO_PXPIN", "REG_GPIO_PXDAT", "REG_GPIO_PXIM",
                 "REG_GPIO_PXPE", "REG_GPIO_PXFUN", "REG_GPIO_PXSEL",
                 "REG_GPIO_PXDIR", "REG_GPIO_PXTRG", "REG_GPIO_PXFLG")) and
            not re.search(r"REG_GPIO_[A-Z0-9_]+\s*\([^)]*\)\s*=", gpio_snapshot) and
            all(mask in gpio_debug_text for mask in
                ("0x7fffffff", "0xfff3ffff", "0xfffe3fff", "0x00000fff")),
            "FiiO GPIO monitor reads every physical JZ4760B pin without register writes")
    require("#define GPIO_MON_PAGE_PINS 16" in gpio_debug_text and
            "((s->trigger & bit) ? 2 : 0)" in gpio_debug_text and
            "if (s->pull_disable & bit)" in gpio_debug_text and
            "WHEEL PAGE  OPTION PORT  SELECT DETAIL" in gpio_debug_text,
            "GPIO monitor paginates the 10x20 UI and decodes ALT, IRQ, and fixed pull state")

    require("GPIO_WHEEL_A" in button_text and "GPIO_WHEEL_B" in button_text and
            "wheel_transition[(wheel_state << 2) | new_state]" in button_text,
            "wheel input uses the measured PE17/PE15 quadrature decoder")
    recovery_tick = function_body(button_text, "fiiox5_recovery_tick")
    require("wheel_sample();" in recovery_tick and
            "system_enable_irq(IRQ_GPIO_0 + GPIO_WHEEL_A)" not in button_text and
            "system_enable_irq(IRQ_GPIO_0 + GPIO_WHEEL_B)" not in button_text,
            "system tick polling bounds wheel work without GPIO IRQ storms")
    button_read = function_body(button_text, "button_read_device")
    require("wheel_phase >= 4" in button_text and
            "wheel_phase <= -4" in button_text and
            "wheel_steps < 1" in button_text and
            "wheel_steps > -1" in button_text and
            "wheel_steps > 0" in button_read and
            "wheel_steps < 0" in button_read and
            "button_queue_post(wheel_button, 0)" in button_read and
            "button_queue_post(wheel_button | BUTTON_REL, 0)" in button_read and
            "wheel_steps = 0" not in button_read,
            "wheel debounces detents and coalesces redraw work to one pending step")
    require("ACTION_STD_PREV,        BUTTON_SCROLL_BACK" in keymap_text and
            "ACTION_STD_NEXT,        BUTTON_SCROLL_FWD" in keymap_text and
            "ACTION_WPS_VOLUP,       BUTTON_SCROLL_BACK" in keymap_text and
            "ACTION_WPS_VOLDOWN,     BUTTON_SCROLL_FWD" in keymap_text,
            "FiiO X5 wheel navigates lists and controls playback volume")

    sd_target_text = (source / "firmware/target/mips/ingenic_jz47xx/fiio_x5/ata-sd-target.h").read_text()
    sd_init_body = function_body(sd_driver_text, "sd_init")
    power_on_body = function_body(sd_target_text, "fiiox5_sd_power_on")
    require("REG_GPIO_PXFUNS(4) = 0x30f00000;" in sd_target_text and
            "REG_GPIO_PXFUNS(3) = 0x03f00000;" in sd_target_text and
            "__gpio_as_msc0_pe_4bit();" in sd_target_text and
            "__gpio_as_msc1_pd_4bit();" in sd_target_text and
            "sd_enable_4bit_gpio(drive);" in sd_driver_text and
            "__gpio_as_msc2_pb_4bit();" not in sd_target_text and
            "#ifdef FIIO_X5\n#define MSC_CHN(n) (1-(n))" in sd_driver_text and
            "sd_dma_rx_request(drive)" in sd_driver_text and
            "sd_dma_tx_request(drive)" in sd_driver_text and
            "REG_MSC_LPM(MSC_CHN(drive))" in sd_driver_text and
            "#define SD_DMA_ENABLE 0" in sd_driver_text and
            "#define SD_DMA_INTERRUPT 0" in sd_driver_text,
            "X5 maps full MSC1/MSC0 pin groups and keeps first data validation on PIO")
    require("FIIO_X5_SD_POWER_MASK (1u << 7)" in sd_target_text and
            power_on_body.index("REG_GPIO_PXFUNC") <
                power_on_body.index("REG_GPIO_PXSELC") <
                power_on_body.index("REG_GPIO_PXDIRS") <
                power_on_body.index("REG_GPIO_PXPES") <
                power_on_body.index("REG_GPIO_PXDATS") and
            sd_init_body.index("fiiox5_sd_power_on();") <
                sd_init_body.index("udelay(10000);") <
                sd_init_body.index("__cpm_select_msc_clk(1);") and
            'strcmp(command, "sdpower")' in debug_monitor_text,
            "X5 enables the stock-observed PF7 SD supply before MSC initialization")
    require("__cpm_select_msc_clk(1);" in function_body(sd_driver_text, "sd_init") and
            "REG_CPM_MSCCDR = 0x8000001f" not in sd_driver_text and
            "REG_MSC_RESTO(MSC_CHN(drive)) = 0xffff" in sd_driver_text and
            "REG_MSC_LPM(MSC_CHN(drive)) = MSC_SET_LPM" in
                function_body(sd_driver_text, "jz_sd_hardware_init") and
            "REG_MSC_IREG(n) = (bits)" in sd_driver_text and
            "MMC_CLOCK_SLOW    200000" in sd_driver_text and
            "#define SD_AUTO_CLOCK 1" in sd_driver_text and
            "FIIO_X5_SD_WIRE_TRACE" in sd_driver_text and
            "fiiox5_sd_cold_prime" not in sd_driver_text and
            "MSC_STRPCL_CLOCK_CONTROL_START |" in
                function_body(sd_driver_text, "jz_sd_start_clock") and
            function_body(sd_driver_text, "jz_sd_exec_cmd").index(
                "jz_sd_get_response(drive, request);") <
            function_body(sd_driver_text, "jz_sd_exec_cmd").rindex(
                "SD_IRQ_CLEAR(MSC_CHN(drive), MSC_IREG_END_CMD_RES);") and
            "sd_debug_cmd_ireg_before" in sd_driver_text and
            "sd_debug_cmd_ireg_after" in sd_driver_text and
            "pre=%08lx/%08lx post=%08lx" in debug_monitor_text and
            "deadline = current_tick + HZ * 5" in sd_driver_text and
            "ocr = 0x40ff8000" in sd_driver_text and
            "r3.ocr & 0x1e000000" in sd_driver_text and
            "buf[1 + i * 4] = data & 0xff" in
                function_body(sd_driver_text, "jz_sd_get_response") and
            "buf[4 + i * 4] = (data >> 8) & 0xff" in
                function_body(sd_driver_text, "jz_sd_get_response") and
            "__sd_init_device(drive) != 0" in sd_driver_text,
            "SD init uses the controller-proven 24 MHz parent, guarded retries, and R2 FIFO framing")

    cpu_tick = function_body(kernel_text, "TCU0")
    cpu_sleep = function_body(system_target_text, "core_sleep")
    statusbar_meters = function_body(statusbar_text, "gui_statusbar_system_meters")
    require("#define FIIO_X5_SYSTEM_METERS" in config_text and
            "#define FIIO_X5_CPU_IDLE_TIMER 2" in system_target_text and
            "fiiox5_cpu_idle_timer_read()" in cpu_sleep and
            "REG_TCU_TCNT(FIIO_X5_CPU_IDLE_TIMER)" in system_target_text and
            "__tcu_read_real_value(FIIO_X5_CPU_IDLE_TIMER)" in system_target_text and
            "fiiox5_cpu_timer_invalid_reads" in system_target_text and
            "fiiox5_cpu_idle_ticks +=" in cpu_sleep and
            "fiiox5_cpu_idle_ticks" in cpu_tick and
            "CPU_USAGE_TIMER_HZ" in cpu_tick and
            "expected_ticks" in cpu_tick and
            "__cpm_get_cclk()" in cpu_tick and
            "fiiox5_cpu_meter_init" in kernel_text and
            "TCSR_EXT_EN | TCSR_PRESCALE64" in kernel_text and
            "fiiox5_cpu_debug_state" in kernel_text and
            'strcmp(command, "clock")' in debug_monitor_text and
            "tstr=" in debug_monitor_text and "invalid=" in debug_monitor_text and
            "CPU_USAGE_INTERVAL" in kernel_text and
            "#define BACKLIGHT_PWM 1" in backlight_text and
            "#define TIMER_ID 5" in timer_text and
            "core_available()" in statusbar_text and
            "bar->meter_update_tick = current_tick + MAX(1, HZ / 2)" in statusbar_text and
            "Icon_CPU" in statusbar_meters and "Icon_RAM" in statusbar_meters and
            "cpu_usage" in statusbar_header_text and
            "Icon_CPU" in icons_header_text and "CPU chip" in icons_text,
            "status bar reports TCU2 idle-time CPU and RAM utilization meters")

    require("AXP192_REG_DCDC2_VOLTAGE" in power_text and
            "AXP192_REG_INTERNAL_TEMP" in power_text and
            "AXP192_REG_ADC_ENABLE2" in power_text and
            "700 + (dcdc2 & 0x3f) * 25" in power_text and
            "(int32_t)state[19] - 1447" in power_text and
            'strcmp(command, "power")' in debug_monitor_text and
            "dcdc2=" in debug_monitor_text and "temp=" in debug_monitor_text,
            "Dev telemetry reads the AXP192 core rail and internal temperature")

    require(macro_int(lcd_text, "LCD_CLOCK_DIVIDER") == 0x0d,
            "SLCD uses stock runtime LPCDR divider 0x0d")
    require(macro_int(lcd_text, "LCD_PROBE_CLOCK_DIVIDER") == 0x7ff,
            "deselected-panel probe slows SLCD to the bounded maximum divider")
    require((macro_int(lcd_text, "LCD_CTRL_STOCK") & 0x8) == 0,
            "base LCD control value starts with scan output disabled")
    controller = function_body(lcd_text, "lcd_controller_init_pio")
    controller_order = [
        "__cpm_stop_lcd();",
        "REG_LCD_CTRL = LCD_CTRL_STOCK;",
        "REG_LCD_CFG = LCD_CFG_STOCK;",
        "REG_SLCD_CTRL = 0;",
        "REG_SLCD_CFG = SLCD_CFG_STOCK;",
        "REG_CPM_LPCDR = LCD_CLOCK_DIVIDER;",
        "REG_CPM_CPCCR |= CPCCR_CE;",
        "__cpm_start_lcd();",
        "REG_LCD_CTRL |= LCD_CTRL_ENA;",
    ]
    controller_positions = [controller.find(item) for item in controller_order]
    require(all(pos >= 0 for pos in controller_positions) and
            controller_positions == sorted(controller_positions),
            "PIO controller setup preserves the audited stock clock/register order")
    require("defined(FIIO_X5_LCD_ENA_ONLY) || defined(FIIO_X5_LCD_TRACE_RETURN)" in controller and
            "REG_SLCD_CTRL = 0;" in controller,
            "ENA-only diagnostic matches stock command timing without enabling DMA")

    panel_match = re.search(
        r"static const struct panel_register panel_init\[\]\s*=\s*\{(.*?)\n\};",
        lcd_text,
        re.S,
    )
    require(panel_match is not None, "panel initialization table is present")
    panel_entries = [
        (int(reg, 16), int(value, 16), int(delay))
        for reg, value, delay in re.findall(
            r"\{\s*(0x[0-9a-f]+)\s*,\s*(0x[0-9a-f]+)\s*,\s*(\d+)\s*\}",
            panel_match.group(1),
            re.I,
        )
    ]
    require(len(panel_entries) == 84 and panel_entries[0][:2] == (0x0003, 0x0020),
            "panel table is the active 84-write stock routine without window preamble")
    expected_panel_delays = {
        (0x06f4, 0x0001): 100,
        (0x0302, 0x1609): 100,
        (0x0317, 0x190f): 100,
        (0x0589, 0x0090): 100,
        (0x0598, 0x00f2): 200,
        (0x0111, 0x0001): 200,
        (0x0201, 0x0000): 200,
        (0x0007, 0x0100): 200,
    }
    actual_panel_delays = {
        (reg, value): delay for reg, value, delay in panel_entries if delay
    }
    require(actual_panel_delays == expected_panel_delays,
            "panel delay callbacks match the audited microsecond positions")

    require(macro_int(config_text, "LCD_WIDTH") == 400 and
            macro_int(config_text, "LCD_HEIGHT") == 360,
            "Rockbox uses the stock logical 400x360 framebuffer geometry")
    window = function_body(lcd_text, "panel_set_window")
    require("LCD_PHYSICAL_X_OFFSET + LCD_HEIGHT - y - height" in window and
            "LCD_PHYSICAL_X_OFFSET + LCD_HEIGHT - y - 1" in window and
            "unsigned short top = x;" in window and
            "unsigned short bottom = x + width - 1;" in window,
            "partial updates map logical coordinates into rotated panel GRAM")
    update = function_body(lcd_text, "lcd_update_rect")
    flush = function_body(lcd_text, "lcd_flush_rect_locked")
    column_loop = flush.find("for (column = 0; column < width; ++column)")
    row_loop = flush.find("for (row = 0; row < height; ++row)")
    require(0 <= column_loop < row_loop and
            "lcd_shadow[(y + row) * LCD_WIDTH" in flush,
            "pixel stream transposes 400x360 logical columns into 360-pixel panel rows")
    damage_check = function_body(lcd_text, "lcd_damage_tile_changed")
    damage_stage = function_body(lcd_text, "lcd_shadow_stage_rect")
    damage_validate = function_body(lcd_text, "lcd_shadow_validate_rect")
    perf_state = function_body(lcd_text, "fiiox5_lcd_perf_state")
    require(macro_int(lcd_text, "LCD_DAMAGE_TILE_WIDTH") == 20 and
            macro_int(lcd_text, "LCD_DAMAGE_TILE_HEIGHT") == 20 and
            "lcd_shadow_valid[LCD_VALID_BYTES]" in lcd_text and
            "lcd_shadow[index] != *(fb_data *)fbaddr(x, y)" in damage_check and
            "lcd_shadow_valid[index >> 3] &= ~" in damage_stage and
            "lcd_shadow_valid[index >> 3] |= " in damage_validate and
            "dirty_count * 2 >= tile_count" in update and
            "lcd_flush_rect_locked(left, top" in update,
            "global LCD damage tracking snapshots exact pixels and coalesces dirty tiles")
    require(all(fragment in lcd_text for fragment in (
                "uint64_t lcd_perf_requests",
                "uint64_t lcd_perf_presented",
                "uint64_t lcd_perf_flush_completed",
                "uint64_t lcd_perf_presented_pixels",
                "++lcd_perf_unchanged",
                "++lcd_perf_failed")) and
            "mutex_lock(&lcd_mutex);" in perf_state and
            "lcd_perf_presented - lcd_perf_sample_presented" in perf_state and
            "lcd_perf_presented_pixels - lcd_perf_sample_pixels" in perf_state and
            "req_s=%lu pres_s=%lu flush_s=%lu" in debug_monitor_text and
            "#define X5_DEBUG_REPLY_SIZE   448" in debug_monitor_text and
            '"PRES/s %lu"' in usb_ui_text and
            '"FPS %lu"' not in usb_ui_text and
            "if (all_ok && lcd_ready)" in update and
            "++lcd_perf_presented" in update and
            "++lcd_perf_failed" in update,
            "LCD instrumentation reports bounded, complete presentation rates")
    pixel_bus_begin = function_body(lcd_text, "slcd_pixel_bus_begin")
    pixel_bus_end = function_body(lcd_text, "slcd_pixel_bus_end")
    require("#define FIIO_X5_LCD_GPIO_BITBANG" in config_text and
            "#define FIIO_X5_LCD_HYBRID_PIO" in config_text and
            "defined(FIIO_X5_LCD_HYBRID_PIO)" not in controller and
            "LCD_DATA_MASK | (1u << 19)" in pixel_bus_begin and
            "__gpio_set_pin(LCD_COMMAND_DATA)" in pixel_bus_begin and
            "slcd_pixel_mode();" in pixel_bus_begin and
            "gpio_bus_init();" in pixel_bus_end,
            "hybrid LCD keeps GPIO commands and uses SLCD without scan DMA")
    fast_enable = function_body(lcd_text, "fiiox5_lcd_enable_fast_pio")
    require("lcd_fast_pio_ready = false;" in function_body(lcd_text, "lcd_init_device") and
            "lcd_controller_init_pio();" in fast_enable and
            "defined(FIIO_X5_LCD_FAST_PIO_AUTOSTART)" in main_text and
            "#define FIIO_X5_LCD_FAST_PIO_AUTOSTART" not in config_text and
            "fiiox5_lcd_enable_fast_pio();" in debug_monitor_text,
            "hardware PIO requires an explicit monitor command")
    require(0 <= flush.find("slcd_pixel_bus_begin()") < column_loop and
            macro_int(lcd_text, "SLCD_WAIT_LIMIT") <= 8192 and
            "slcd_wait_budget(&fast_wait_budget)" in flush and
            "REG_SLCD_DATA = *pixel;" in flush and
            flush.find("slcd_pixel_bus_end()", row_loop) > row_loop and
            "lcd_fast_pio_ready = false;" in flush and
            flush.count("panel_set_window(x, y, width, height)") >= 2 and
            "gpio_data16(*pixel);" in flush,
            "framebuffer updates use frame-bounded PIO and restart on GPIO fallback")

    pattern = function_body(lcd_text, "panel_write_test_strip")
    require("panel_set_window(0, 0, 400, 16)" in pattern and
            "i < 16 * 400" in pattern and "0xffff" in pattern and "0x0000" in pattern,
            "LCD diagnostic emits a bounded endian-independent 16x400 pattern")
    diagnostic = function_body(lcd_text, "fiiox5_lcd_diag_step")
    require(0 <= diagnostic.find("panel_write_test_strip()") < diagnostic.find("backlight_hw_init()"),
            "diagnostic writes pixels before enabling the backlight")
    require(0 <= diagnostic.find("__gpio_set_pin(LCD_CHIP_SELECT);") <
            diagnostic.find("slcd_probe_bus();") <
            diagnostic.find("__gpio_clear_pin(LCD_CHIP_SELECT);"),
            "SLCD transition probe runs only while the panel is deselected")
    probe = function_body(lcd_text, "slcd_probe_bus")
    require("slcd_probe_byte(0x55" in probe and
            "slcd_probe_byte(0xaa" in probe and
            "REG_CPM_LPCDR = LCD_CLOCK_DIVIDER;" in probe and
            "LCD_PROBE_TIMEOUT" in probe,
            "SLCD probe is two-pattern, bounded, and restores the stock clock")
    trace_capture = function_body(lcd_text, "lcd_trace_capture")
    require("X5_LCD_TRACE_WORDS" in trace_capture and
            "REG_LCD_CTRL" in trace_capture and
            "REG_SLCD_STATE" in trace_capture and
            "REG_GPIO_PXPIN(2)" in trace_capture and
            "REG_GPIO_PXPIN(4)" in trace_capture and
            "REG_GPIO_PXPIN(5)" in trace_capture and
            "REG_TCU_TER" in trace_capture,
            "LCD trace captures controller, bus, power, and backlight state")

    vendor_core = function_body(core_text, "request_handler_device")
    require("USB_TYPE_VENDOR" in vendor_core and
            "usb_drv_device_vendor_request" in vendor_core and
            vendor_core.find("USB_TYPE_MASK") < vendor_core.find("switch(req->bRequest)"),
            "USB core type-checks and routes the device vendor request before standard requests")
    vendor_target = function_body(usb_text, "usb_drv_device_vendor_request")
    require("USB_DIR_IN | USB_TYPE_VENDOR | USB_RECIP_DEVICE" in vendor_target and
            "req->wValue != X5_DIAG_VERSION" in vendor_target and
            "req->wIndex != 0" in vendor_target and
            "response_capacity < SNAPSHOT_SIZE" in vendor_target and
            "USB_DIR_OUT | USB_TYPE_VENDOR | USB_RECIP_DEVICE" in vendor_target and
            "X5_RECOVERY_REQUEST" in vendor_target and
            "req->wLength == 0" in vendor_target and
            "x5_recovery_pending = true" in vendor_target and
            usb_text.count("x5_finish_recovery_request();") >= 3,
            "target exposes bounded diagnostics and deferred EP0 hwstub recovery")
    reset = function_body(usb_text, "udc_reset")
    require("usb_core_bus_reset();" in reset and
            "usb_core_transfer_complete(" not in reset and
            "setup_endpoint(" not in reset,
            "JZ4760 reset quietly discards stale endpoint work")
    require("REG_USB_INTRINE  = USB_INTR_EP(0);" in reset and
            "REG_USB_INTROUTE = 0;" in reset and
            "REG_USB_INTRUSBE = USB_INTR_RESET;" in reset,
            "bus reset leaves only EP0 and reset interrupts enabled")
    otg = function_body(usb_text, "OTG")
    require(0 <= otg.find("if (intrUSB & USB_INTR_RESET)") < otg.find("if (intrIn & USB_INTR_EP(0))"),
            "JZ4760 gives bus reset priority over sampled endpoint IRQ bits")

    ep0_handler = function_body(usb_text, "EP0_handler")
    require(0 <= ep0_handler.find("csr0 & USB_CSR0_DATAEND") <
            ep0_handler.find("ep0_finish_status_in()"),
            "EP0 waits for hardware to clear DATAEND before status completion")
    status_in = function_body(usb_text, "ep0_finish_status_in")
    status_out = function_body(usb_text, "ep0_finish_status_out")
    require("EP0_HW_STATUS_IN_DONE" in status_in and
            "EP0_HW_STATUS_OUT_DONE" in status_out,
            "EP0 latches hardware status completion until the core is ready")
    latch_status = function_body(usb_text, "ep0_latch_hw_status")
    set_address = function_body(usb_text, "usb_drv_set_address")
    status_sender = function_body(usb_text, "usb_drv_send_internal")
    require("csr0 & USB_CSR0_DATAEND" in latch_status and
            "EP0_HW_STATUS_IN_ACTIVE" in latch_status and
            "EP0_HW_STATUS_OUT_ACTIVE" in latch_status and
            "ep0_latch_hw_status(csr0);" in ep0_handler and
            "ep0_latch_hw_status(REG_USB_CSR0);" not in set_address and
            "ep0_latch_hw_status(REG_USB_CSR0);" not in status_sender,
            "SET_ADDRESS waits for the hardware EP0 status-completion IRQ")
    require(0 <= ep0_handler.find("ep_transfer_completed(ep_recv);") <
            ep0_handler.find("usb_core_setup_received(&ep0_rx.request);"),
            "SETUP receive state is retired before a synchronous OUT re-arm")
    ep0_send = function_body(usb_text, "EP0_send")
    require("ep0_csr_command(USB_CSR0_SVDOUTPKTRDY);" in ep0_send and
            "ep0_csr_command(USB_CSR0_INPKTRDY | USB_CSR0_DATAEND);" in ep0_send,
            "control-IN data preserves CSR0 and acknowledges SETUP before sending")
    ep0_recv = function_body(usb_text, "usb_drv_recv_nonblocking")
    require("ep0_ack_pending && !ep0_data_requested" in ep0_recv and
            "USB_CSR0_INPKTRDY | USB_CSR0_DATAEND" not in ep0_recv,
            "pre-armed status-OUT cannot consume a control-IN data SETUP")
    cancel = function_body(usb_text, "usb_drv_cancel_all_transfers")
    require("preserve_setup_ack = ep0_ack_pending" in cancel and
            "ep0_ack_pending = preserve_setup_ack" in cancel and
            "ep0_set_address_request = preserve_set_address" in cancel and
            "ep0_hw_status = preserve_hw_status" in cancel,
            "SET_ADDRESS cancellation preserves its armed hardware status")
    require("select_endpoint(0);" in set_address and
            "select_endpoint(0);" in status_sender and
            "select_endpoint(0);" in ep0_recv and
            "select_endpoint(0);" in cancel,
            "all EP0 control paths explicitly restore endpoint zero selection")
    require("if (ep0_set_address_request)" in ep0_handler and
            "ep0_csr_command(USB_CSR0_SVDOUTPKTRDY |" in ep0_handler,
            "no-data SET_ADDRESS arms status before entering the shared core")

    core_reset = function_body(core_text, "usb_core_bus_reset")
    require(0 <= core_reset.find("have_pending_request = false;") <
            core_reset.find("if(bus_reset_pending)"),
            "each reset invalidates a SETUP buffered by an older bus generation")
    core_setup = function_body(core_text, "usb_core_setup_received")
    require("if(bus_reset_pending)" in core_setup and
            "pending_request = *req;" in core_setup and
            "have_pending_request = true;" in core_setup,
            "the first post-reset SETUP is buffered during class deconfiguration")
    core_notify = function_body(core_text, "usb_core_handle_notify")
    bus_reset_case = core_notify[core_notify.find("case USB_NOTIFY_BUS_RESET:"):]
    require(0 <= bus_reset_case.find("do_bus_reset();") <
            bus_reset_case.find("check_for_new_setup();"),
            "buffered post-reset SETUP runs after the core returns to DEFAULT")

    require(macro_int(backlight_text, "BACKLIGHT_STOCK_MAX_HALF") == 22,
            "PWM diagnostic uses the audited stock maximum-brightness half count")
    backlight_on = function_body(backlight_text, "backlight_hw_on")
    require("REG_TCU_TESR = BACKLIGHT_PIN;" in backlight_on and
            "__tcu_start_counter" not in backlight_text and
            "__tcu_stop_counter" not in backlight_text,
            "PWM start/stop uses direct writes to write-only TCU registers")
    backlight_init = function_body(backlight_text, "backlight_hw_init")
    require("REG_GPIO_PXTRGC(4) = BACKLIGHT_PIN;" in backlight_init,
            "backlight PWM explicitly clears inherited PE1 trigger state")
    static_test = function_body(backlight_text, "backlight_hw_static_test")
    require(0 <= static_test.find("REG_GPIO_PXDATS(4)") < static_test.find("REG_GPIO_PXDATC(4)") and
            "mdelay(999)" in static_test,
            "backlight diagnostic pulses PE1 high for one bounded second and returns low")

    full_verify = python_function_body(jzboot_text,
                                       "hwstub_verify_payload")
    require("for offset in range(0, len(payload), 64):" in full_verify and
            "actual != expected" in full_verify and
            all("hwstub_verify_payload" in
                    python_function_body(jzboot_text, name) and
                "sample_offsets" not in
                    python_function_body(jzboot_text, name)
                for name in ("stub_load_call", "stub_load_run", "stub_load",
                             "stub_load_recovery_run")),
            "all hwstub payload loaders verify every byte before execution")

    require("#ifdef FIIO_X5" in app_linker_text and
            "#define AUDIOBUFEND    0x81fff000" in app_linker_text and
            "audiobufend = AUDIOBUFEND;" in app_linker_text and
            "ASSERT(_end <= AUDIOBUFEND" in app_linker_text,
            "X5 linker caps buflib below the parked recovery stub")
    hwstub = source / "utils/hwstub/stub/jz4760b/build/hwstub.bin"
    require(hwstub.is_file() and hwstub.stat().st_size <= 0x4000 and
            sha256(hwstub.read_bytes()) ==
            "e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5",
            "parked recovery hwstub fits the 16 KiB reservation and has the audited hash")

    app_elf = app / "rockbox.elf"
    boot_elf = boot / "bootloader.elf"
    for elf in (app_elf, boot_elf):
        require(elf.is_file(), f"artifact exists: {elf.name}")
        require(not run(args.tool_prefix + "nm", "-u", str(elf)).strip(),
                f"{elf.name} has no undefined symbols")
        symbols = run(args.tool_prefix + "nm", str(elf))
        require(not re.search(r"\b(?:nand_(?:write|erase|program|flash)|(?:write|program)_page|erase_block|flash_nand)\b", symbols, re.I),
                f"{elf.name} exposes no NAND write/erase entry point")

    app_symbols = run(args.tool_prefix + "nm", "-n", str(app_elf))
    image_end = elf_symbol_value(app_symbols, "_end")
    require(elf_symbol_value(app_symbols, "audiobuffer") == image_end and
            image_end < 0x81fff000 and
            elf_symbol_value(app_symbols, "audiobufend") == 0x81fff000 and
            elf_symbol_value(app_symbols, "codecbuf") == 0x83e00000 and
            elf_symbol_value(app_symbols, "pluginbuf") == 0x83f00000,
            "ELF map protects recovery while preserving codec/plugin addresses")
    program_headers = run(args.tool_prefix + "readelf", "-W", "-l",
                          str(app_elf))
    protected_start = 0x81fff000
    protected_end = 0x83e00000
    require(all(end <= protected_start or start >= protected_end
                for start, end in load_segments(program_headers)),
            "no ELF load segment overlaps the protected recovery interval")

    attributes = run(args.tool_prefix + "readelf", "-A", str(app_elf))
    require("Tag_GNU_MIPS_ABI_FP: Soft float" in attributes,
            "application uses the Rockbox soft-float ABI")
    usb_class = "usb_serial.o" if serial_diagnostics else "usb_audio.o"
    require((app / "firmware/usbstack" / usb_class).is_file(),
            f"{usb_class} is linked into the application build")
    if serial_diagnostics:
        require(not (app / "firmware/usbstack/usb_audio.o").exists(),
                "USB Audio is absent from the CDC serial diagnostic build")
    if x5_hid_link:
        require((app / "firmware/usbstack/usb_hid.o").is_file(),
                "X5 media-control/metadata HID class is linked")
    else:
        require(not (app / "firmware/usbstack/usb_hid.o").exists(),
                "USB HID class driver is absent when X5 Link is disabled")
    if audio_build:
        audio_elf = audio_build / "rockbox.elf"
        require(audio_elf.is_file(), "USB DAC artifact exists: rockbox.elf")
        require(not run(args.tool_prefix + "nm", "-u", str(audio_elf)).strip(),
                "USB DAC rockbox.elf has no undefined symbols")
        audio_symbols = run(args.tool_prefix + "nm", str(audio_elf))
        require("fiiox5_return_to_hwstub" in audio_symbols and
                not re.search(r"\b(?:nand_(?:write|erase|program|flash)|(?:write|program)_page|erase_block|flash_nand)\b",
                              audio_symbols, re.I),
                "USB DAC image keeps recovery and exposes no NAND write/erase entry point")
        require((audio_build / "firmware/usbstack/usb_audio.o").is_file() and
                not (audio_build / "firmware/usbstack/usb_serial.o").exists(),
                "USB DAC profile links Audio and excludes CDC serial")
    if combo_build:
        combo_elf = combo_build / "rockbox.elf"
        require(combo_elf.is_file(), "USB DAC+storage artifact exists: rockbox.elf")
        require(not run(args.tool_prefix + "nm", "-u", str(combo_elf)).strip(),
                "USB DAC+storage rockbox.elf has no undefined symbols")
        combo_symbols = run(args.tool_prefix + "nm", str(combo_elf))
        require("fiiox5_return_to_hwstub" in combo_symbols and
                not re.search(r"\b(?:nand_(?:write|erase|program|flash)|(?:write|program)_page|erase_block|flash_nand)\b",
                              combo_symbols, re.I),
                "USB DAC+storage image keeps recovery and exposes no NAND write/erase entry point")
        require((combo_build / "firmware/usbstack/usb_audio.o").is_file() and
                (combo_build / "firmware/usbstack/usb_storage.o").is_file() and
                not (combo_build / "firmware/usbstack/usb_serial.o").exists(),
                "combined profile links Audio+Storage within the endpoint budget")
        require("defined(FIIO_X5_USB_COMBO_PROFILE)" in usb_manager_text and
                "no local partition after slave mode" in usb_manager_text,
                "combined profile survives a bus-reset remount with no local partition")

    if selector_build:
        selector_elf = selector_build / "rockbox.elf"
        require(selector_elf.is_file(),
                "USB mode-selector artifact exists: rockbox.elf")
        require(not run(args.tool_prefix + "nm", "-u", str(selector_elf)).strip(),
                "USB mode-selector rockbox.elf has no undefined symbols")
        selector_symbols = run(args.tool_prefix + "nm", str(selector_elf))
        selector_binary = selector_elf.read_bytes()
        require("fiiox5_return_to_hwstub" in selector_symbols and
                not re.search(r"nand.*(write|erase|program|flash)|(write|erase|program|flash).*nand",
                              selector_symbols, re.I),
                "USB mode-selector keeps recovery and exposes no NAND write/erase entry point")
        require("fiiox5_usb_mode_menu" in selector_symbols and
                b"x5-boot-health.bin" in selector_binary,
                "USB mode-selector behavior is linked into the final ELF")
        selector_zip = selector_build / "rockbox.zip"
        selector_x5 = (selector_build / "rockbox.x5").read_bytes()
        with zipfile.ZipFile(selector_zip) as archive:
            selector_embedded = archive.read(".rockbox/rockbox.x5")
        require(selector_embedded == selector_x5,
                f"selector ZIP embeds the current image ({sha256(selector_x5)})")
        require(all((selector_build / obj).is_file() for obj in (
                    "firmware/usbstack/usb_audio.o",
                    "firmware/usbstack/usb_hid.o",
                    "firmware/usbstack/usb_storage.o",
                    "firmware/usbstack/usb_serial.o",
                    "firmware/usbstack/usb_charging_only.o")),
                "selector compiles DAC+HID, Files, Dev, and Charging-only drivers")
        require(all(fragment in usb_manager_text for fragment in (
                    "USB_DRIVER_MASS_STORAGE, files",
                    "USB_DRIVER_AUDIO, dac",
                    "USB_DRIVER_HID, dac",
                    "USB_DRIVER_SERIAL, dev",
                    "USB_DRIVER_CHARGING_ONLY, charge",
                    "USB_MODE_CHANGED",
                    "USB_MODE_TEARDOWN",
                    "HZ / 20",
                    "(HZ * 3) / 4")),
                "selector activates one class and re-enumerates after a two-phase bounded detach")
        require(re.search(
                    r"case USB_MODE_CHANGED:\s*(?:/\*.*?\*/\s*)?"
                    r"usb_drv_exit\(\);.*?case USB_MODE_TEARDOWN:.*?"
                    r"usb_stack_enable\(false\);",
                    usb_manager_text, re.S),
                "mode switching detaches hardware before retiring stale core state")
        core_exit = function_body(core_text, "usb_core_exit")
        require("have_pending_request = false" in core_exit and
                "bus_reset_pending = false" in core_exit and
                "set_ep0_state(EP0_READY)" in core_exit,
                "core shutdown resets EP0 and discards pending control requests")
        core_control_complete = function_body(
            core_text, "usb_core_handle_transfer_completion")
        require("if(dir == DIR_OUT)" in core_control_complete and
                "event->status != 0" in core_control_complete and
                "event->length != event->req->wLength" in
                    core_control_complete and
                "sizeof(usb_control_data)" in core_control_complete,
                "EP0 rejects short/error OUT data but preserves IN response capacity")
        mode_schedule = function_body(usb_manager_text,
                                      "usb_schedule_mode_change")
        require("queue_post(&usb_queue, USB_MODE_CHANGED, 0)" in mode_schedule and
                "usb_state" not in mode_schedule and
                "F_CB_ON_SELECT_ONLY|F_CB_ONLY_IF_CHANGED" in settings_list_text,
                "mode selection applies once and cannot be suppressed by stale USB state")
        require(all(fragment in config_text for fragment in (
                    "FIIO_X5_USB_PID_DAC",
                    "FIIO_X5_USB_PID_DEV",
                    "FIIO_X5_USB_PID_FILES",
                    "FIIO_X5_USB_PID_CHARGE")) and
                "USBMODE_DEFAULT USB_MODE_DEBUG" in usb_header_text,
                "selector uses distinct PIDs and defaults to Dev")
        require(all(fragment in main_text for fragment in (
                    "X5_BOOT_FAILURE_LIMIT 5",
                    "x5_begin_boot_health",
                    "x5_mark_boot_healthy",
                    "mkdir(ROCKBOX_DIR)",
                    "global_settings.usb_mode = USB_MODE_DEBUG")),
                "five unclean SD-backed boots fall back to Dev and create .rockbox when needed")
        require("#ifndef FIIO_X5_USB_MODE_SELECTOR\n    usb_set_mode(global_settings.usb_mode);" in settings_text and
                main_text.index('CHART(">init")') <
                    main_text.index("x5_mark_boot_healthy();") <
                    main_text.index("if (!dir_exists(ROCKBOX_DIR))") <
                    main_text.index("global_settings.usb_mode = USB_MODE_DEBUG;") <
                    main_text.index("usb_set_mode(global_settings.usb_mode);") and
                "FIIO_X5_USB_MODE_SELECTOR\n    /* Keep the known-good Dev profile" in
                    main_text,
                "saved X5 USB mode is deferred and first setup remains in Dev")
        require("fiiox5_usb_mode_menu" in settings_menu_text and
                "usb_set_mode(global_settings.usb_mode)" in settings_menu_text and
                '"usb_mode", &fiiox5_usb_mode_item' in root_menu_text and
                "usb_mode_added" in root_menu_text and
                "!usb_mode_added && menu_item_count < MAX_MENU_ITEMS" in root_menu_text and
                "BACK/CENTER: MODES" in usb_screen_text and
                "fiiox5_usb_exit_button(button)" in usb_screen_text and
                "usb_set_mode(USB_MODE_CHARGE)" in usb_screen_text and
                '"files,charge,dev,dac"' in settings_list_text,
                "selector is available in the root menu and Files has a safe raw exit")
        require("V144_FILES_EXIT_OK" in run(
                    sys.executable,
                    str(source / "x5-research" / "test_v144_files_exit.py")),
                "Files raw Back/center predicate and lifecycle model pass")
        require("V145_POWER_PRESENCE_OK" in run(
                    sys.executable,
                    str(source / "x5-research" /
                        "test_v145_power_presence.py")),
                "AXP192 external-power classifier and retained telemetry are fail-closed")
        if x5_pll172_diag:
            set_mode = function_body(usb_manager_text, "usb_set_mode")
            configure_drivers = function_body(usb_manager_text,
                                              "usb_configure_drivers")
            serial_compiled_test = (
                "test_v140_bclk_on_compiled.py" if x5_pll172_bclk_on else
                "test_v139_oss24_compiled.py" if x5_pll172_oss24 else
                "test_v138_bclk_compiled.py" if x5_pll172_bclk else
                "test_v134_mclk_compiled.py" if x5_pll172_mclk else
                "test_v130_dev_compiled.py")
            serial_compiled_marker = (
                "BCLKON241_COMPILED_DEV_SERIAL_ONLY_OK" if x5_pll172_bclk_on else
                "OSS24172_COMPILED_DEV_SERIAL_ONLY_OK" if x5_pll172_oss24 else
                "BCLK_COMPILED_DEV_SERIAL_ONLY_OK" if x5_pll172_bclk else
                "MCLK_COMPILED_DEV_SERIAL_ONLY_OK" if x5_pll172_mclk else
                "V130_COMPILED_DEV_SERIAL_ONLY_OK")
            serial_compiled_args = (
                sys.executable, str(source / "x5-research" / serial_compiled_test),
                "--source", str(source), "--build-dir", str(selector_build),
                "--objdump", args.tool_prefix + "objdump")
            if x5_pll172_bclk_on or x5_pll172_oss24 or x5_pll172_bclk or x5_pll172_mclk:
                serial_compiled_args += ("--strings", args.tool_prefix + "strings")
            require("mode = USB_MODE_DEBUG;" in set_mode and
                    all(fragment in configure_drivers for fragment in (
                        "usb_mode = USB_MODE_DEBUG;",
                        "const bool files = false;", "const bool dac = false;",
                        "const bool dev = true;", "const bool charge = false;")) and
                    "PLL172_RECORD_ADDR       0xa1fff000u" in pll172_diag_text and
                    serial_compiled_marker in run(*serial_compiled_args),
                    "PLL172 target is hard-locked to compiled Serial-only Dev")
            if x5_pll172_bclk_on:
                probe_run = function_body(pll172_diag_text, "pll172_probe_run")
                restore_core = function_body(
                    pll172_diag_text, "pll172_restore_core_stopped")
                restore_bclk = function_body(
                    pll172_diag_text, "pll172_restore_bclk_baseline")
                require(not x5_pll172_record_only and not x5_pll172_mclk and
                        not x5_pll172_bclk and not x5_pll172_oss24 and
                        all(symbol in selector_symbols for symbol in (
                            "fiiox5_pll172_diag_arm", "fiiox5_pll172_diag_go",
                            "fiiox5_pll172_diag_status")) and
                        all(fragment in pll172_diag_text for fragment in (
                            "PLL172_RECORD_MAGIC      0x42323431u",
                            "PLL172_I2S_PIN_STATE      0x000002cdu",
                            "PLL172_BCLKON_STAGE_MASK",
                            "sizeof(struct pll172_record) == 320")) and
                        probe_run.count("REG_AIC_I2SCR &= ~AIC_I2SCR_STPBK;") == 1 and
                        probe_run.index("AIC_CR_OSS(24);") <
                        probe_run.index("PLL172_PHASE_BEFORE_BCLK_ON") <
                        probe_run.index("REG_AIC_I2SCR &= ~AIC_I2SCR_STPBK;") <
                        probe_run.index("PLL172_PHASE_BEFORE_BCLK_STOP",
                                        probe_run.index("REG_AIC_I2SCR &= ~AIC_I2SCR_STPBK;")) <
                        probe_run.index("REG_AIC_I2SCR |= AIC_I2SCR_STPBK;",
                                        probe_run.index("REG_AIC_I2SCR &= ~AIC_I2SCR_STPBK;")) <
                        probe_run.index("PLL172_PHASE_BEFORE_OSS24_RESTORE") <
                        probe_run.index("PLL172_PHASE_BEFORE_BCLK_RESTORE") <
                        probe_run.index("PLL172_PHASE_BEFORE_MCLK_DETACH") <
                        probe_run.index("REG_CPM_CPPCR1 = old_programming;") and
                        "REG_AIC_I2SCR |= AIC_I2SCR_STPBK;" in restore_core and
                        restore_core.index("REG_AIC_I2SCR |= AIC_I2SCR_STPBK;") <
                        restore_core.index("REG_CPM_I2SCDR = saved_i2scdr;") and
                        "REG_AIC_I2SCR == saved_i2scr;" in restore_bclk and
                        "__i2s_start_bitclk" not in pll172_diag_text and
                        all(fragment in x5_control_host_text for fragment in (
                            '"bclkon241-arm"', 'args.command == "bclkon241-go"',
                            "read_bclkon241_record")) and
                        "BCLKON241_PREFLIGHT_TESTS_OK" in run(
                            sys.executable,
                            str(source / "x5-research/test_bclkon241_preflight.py"),
                            str(source)) and
                        "BCLKON241_DIAGNOSTIC_MODEL_TESTS_OK" in run(
                            sys.executable,
                            str(source / "x5-research/test_bclkon241_diag_model.py")) and
                        "BCLKON241_DIAGNOSTIC_TESTS_OK" in run(
                            sys.executable,
                            str(source / "x5-research/test_bclkon241_diag.py"),
                            str(source)) and
                        "PLL172_RECORD_PARSER_TESTS_OK" in run(
                            sys.executable,
                            str(source / "x5-research/test_pll172_record_parser.py"),
                            "--source", str(source),
                            "--build-dir", str(selector_build),
                            "--nm", args.tool_prefix + "nm"),
                        "BCLKON241 candidate permits only a reviewed BCLK-on/stop OSS24 gate")
            elif x5_pll172_oss24:
                probe_run = function_body(pll172_diag_text, "pll172_probe_run")
                restore_core = function_body(
                    pll172_diag_text, "pll172_restore_core_stopped")
                restore_bclk = function_body(
                    pll172_diag_text, "pll172_restore_bclk_baseline")
                require(not x5_pll172_record_only and not x5_pll172_mclk and
                        not x5_pll172_bclk and
                        all(symbol in selector_symbols for symbol in (
                            "fiiox5_pll172_diag_arm", "fiiox5_pll172_diag_go",
                            "fiiox5_pll172_diag_status")) and
                        all(fragment in pll172_diag_text for fragment in (
                            "PLL172_RECORD_MAGIC      0x4f323431u",
                            "PLL172_RECORD_VERSION    1u",
                            "PLL172_BASELINE_AIC_CR   0x010c4000u",
                            "PLL172_QUIESCED_AIC_CR   0x010c0000u",
                            "PLL172_OSS24_AIC_CR      0x01240000u",
                            "PLL172_OSS24_QUALIFIED")) and
                        "REG_AIC_I2SDIV = PLL172_BCLK_I2SDIV;" in probe_run and
                        "AIC_CR_OSS(24);" in probe_run and
                        "PLL172_PHASE_BEFORE_OSS24_RESTORE" in probe_run and
                        "REG_AIC_I2SDIV =\n                                                pll172_record->before_aic_i2sdiv;" in probe_run and
                        probe_run.count("AIC_CR_OSS(24);") == 1 and
                        probe_run.index("REG_AIC_I2SDIV = PLL172_BCLK_I2SDIV;") <
                        probe_run.index("AIC_CR_OSS(24);") <
                        probe_run.index("PLL172_PHASE_BEFORE_OSS24_RESTORE") <
                        probe_run.index("PLL172_PHASE_BEFORE_BCLK_RESTORE") <
                        probe_run.index("PLL172_PHASE_BEFORE_MCLK_DETACH") <
                        probe_run.index("REG_CPM_CPPCR1 = old_programming;") and
                        "REG_AIC_I2SCR |= AIC_I2SCR_STPBK;" in restore_core and
                        restore_core.index("REG_AIC_I2SCR |= AIC_I2SCR_STPBK;") <
                        restore_core.index("REG_CPM_I2SCDR = saved_i2scdr;") and
                        "REG_AIC_I2SCR == saved_i2scr;" in restore_bclk and
                        "__i2s_start_bitclk" not in pll172_diag_text and
                        all(fragment in x5_control_host_text for fragment in (
                            '"oss24172-arm"', 'args.command == "oss24172-go"',
                            "read_oss24172_record")) and
                        "OSS24172_PREFLIGHT_TESTS_OK" in run(
                            sys.executable,
                            str(source / "x5-research/test_oss24172_preflight.py"),
                            str(source)) and
                        "OSS24172_DIAGNOSTIC_MODEL_TESTS_OK" in run(
                            sys.executable,
                            str(source / "x5-research/test_oss24172_diag_model.py")) and
                        "OSS24172_DIAGNOSTIC_TESTS_OK" in run(
                            sys.executable,
                            str(source / "x5-research/test_oss24172_diag.py"),
                            str(source)) and
                        "PLL172_RECORD_PARSER_TESTS_OK" in run(
                            sys.executable,
                            str(source / "x5-research/test_pll172_record_parser.py"),
                            "--source", str(source),
                            "--build-dir", str(selector_build),
                            "--nm", args.tool_prefix + "nm"),
                        "OSS24 candidate permits only reviewed stopped-BCLK OSS16/24 routing")
            elif x5_pll172_bclk:
                probe_run = function_body(pll172_diag_text, "pll172_probe_run")
                restore_core = function_body(
                    pll172_diag_text, "pll172_restore_core_stopped")
                restore_bclk = function_body(
                    pll172_diag_text, "pll172_restore_bclk_baseline")
                require(not x5_pll172_record_only and not x5_pll172_mclk and
                        all(symbol in selector_symbols for symbol in (
                            "fiiox5_pll172_diag_arm", "fiiox5_pll172_diag_go",
                            "fiiox5_pll172_diag_status")) and
                        all(fragment in pll172_diag_text for fragment in (
                            "PLL172_RECORD_MAGIC      0x42313732u",
                            "PLL172_RECORD_VERSION    1u",
                            "PLL172_BASELINE_I2SDIV   0x00000003u",
                            "PLL172_BCLK_I2SDIV       0x00000001u",
                            "PLL172_BCLK_QUALIFIED")) and
                        "REG_CPM_I2SCDR = PLL172_MCLK_I2SCDR;" in probe_run and
                        "REG_AIC_I2SDIV = PLL172_BCLK_I2SDIV;" in probe_run and
                        "REG_AIC_I2SDIV =\n                                pll172_record->before_aic_i2sdiv;" in probe_run and
                        probe_run.count("REG_AIC_I2SDIV =") == 2 and
                        "PLL172_PHASE_BEFORE_MCLK_DETACH" in probe_run and
                        "REG_CPM_CPPCR1 = old_programming;" in probe_run and
                        "REG_AIC_I2SCR |= AIC_I2SCR_STPBK;" in restore_core and
                        restore_core.index("REG_AIC_I2SCR |= AIC_I2SCR_STPBK;") <
                        restore_core.index("REG_CPM_I2SCDR = saved_i2scdr;") and
                        "REG_AIC_I2SCR == saved_i2scr;" in restore_bclk and
                        probe_run.index("REG_AIC_I2SDIV = PLL172_BCLK_I2SDIV;") <
                        probe_run.index("PLL172_PHASE_BEFORE_MCLK_DETACH") <
                        probe_run.index("REG_CPM_CPPCR1 = old_programming;") and
                        "__i2s_start_bitclk" not in pll172_diag_text and
                        all(fragment in x5_control_host_text for fragment in (
                            '"bclk172-arm"', 'args.command == "bclk172-go"',
                            "read_bclk172_record")) and
                        "BCLK172_PREFLIGHT_TESTS_OK" in run(
                            sys.executable,
                            str(source / "x5-research/test_bclk172_preflight.py"),
                            str(source)) and
                        "BCLK172_DIAGNOSTIC_MODEL_TESTS_OK" in run(
                            sys.executable,
                            str(source / "x5-research/test_bclk172_diag_model.py")) and
                        "BCLK172_DIAGNOSTIC_TESTS_OK" in run(
                            sys.executable,
                            str(source / "x5-research/test_bclk172_diag.py"),
                            str(source)) and
                        "PLL172_RECORD_PARSER_TESTS_OK" in run(
                            sys.executable,
                            str(source / "x5-research/test_pll172_record_parser.py"),
                            "--source", str(source),
                            "--build-dir", str(selector_build),
                            "--nm", args.tool_prefix + "nm"),
                        "BCLK candidate permits only reviewed /2 divider routing while BCLK remains stopped")
            elif x5_pll172_mclk:
                probe_run = function_body(pll172_diag_text, "pll172_probe_run")
                restore_core = function_body(
                    pll172_diag_text, "pll172_restore_core_stopped")
                restore_bclk = function_body(
                    pll172_diag_text, "pll172_restore_bclk_baseline")
                require(not x5_pll172_record_only and
                        all(symbol in selector_symbols for symbol in (
                            "fiiox5_pll172_diag_arm", "fiiox5_pll172_diag_go",
                            "fiiox5_pll172_diag_status")) and
                        all(fragment in pll172_diag_text for fragment in (
                            "PLL172_RECORD_MAGIC      0x4d313734u",
                            "PLL172_RECORD_VERSION    2u",
                            "PLL172_BASELINE_I2SCDR   0xc000000eu",
                            "PLL172_BASELINE_I2SCR    0x00000010u",
                            "PLL172_MCLK_I2SCDR       0xc0000006u")) and
                        "REG_CPM_I2SCDR = PLL172_MCLK_I2SCDR;" in probe_run and
                        "PLL172_PHASE_BEFORE_MCLK_DETACH" in probe_run and
                        "REG_CPM_CPPCR1 = old_programming;" in probe_run and
                        "REG_AIC_I2SCR |= AIC_I2SCR_STPBK;" in restore_core and
                        restore_core.index("REG_AIC_I2SCR |= AIC_I2SCR_STPBK;") <
                        restore_core.index("REG_CPM_I2SCDR = saved_i2scdr;") and
                        "REG_AIC_I2SCR == saved_i2scr;" in restore_bclk and
                        probe_run.index("pll172_restore_core_stopped();") <
                        probe_run.index("pll172_state_matches(false, true)") <
                        probe_run.index("pll172_restore_bclk_baseline()") <
                        probe_run.index("pll172_restore_gpio();") and
                        "__i2s_start_bitclk" not in pll172_diag_text and
                        not re.search(r"REG_AIC_I2SDIV\\s*=(?!=)",
                                      pll172_diag_text) and
                        all(fragment in x5_control_host_text for fragment in (
                            '"mclk172-arm"', 'args.command == "mclk172-go"',
                            "read_mclk172_record")) and
                        "MCLK172_PREFLIGHT_TESTS_OK" in run(
                            sys.executable,
                            str(source / "x5-research/test_mclk172_preflight.py"),
                            str(source)) and
                        "MCLK172_DIAGNOSTIC_MODEL_TESTS_OK" in run(
                            sys.executable,
                            str(source / "x5-research/test_mclk172_diag_model.py")) and
                        "MCLK172_DIAGNOSTIC_TESTS_OK" in run(
                            sys.executable,
                            str(source / "x5-research/test_mclk172_diag.py"),
                            str(source)) and
                        "PLL172_RECORD_PARSER_TESTS_OK" in run(
                            sys.executable,
                            str(source / "x5-research/test_pll172_record_parser.py"),
                            "--source", str(source),
                            "--build-dir", str(selector_build),
                            "--nm", args.tool_prefix + "nm"),
                        "MCLK candidate permits only reviewed PLL1/7 routing with BCLK held through restoration readback")
            elif x5_pll172_record_only:
                require("fiiox5_pll172_diag_record_selftest" in selector_symbols and
                        all(symbol not in selector_symbols for symbol in (
                            "pll172_probe_run", "pll172_worker",
                            "pll172_wait_lock", "pll172_fail_silent")) and
                        "PLL172_RECORD_PARSER_TESTS_OK" in run(
                            sys.executable,
                            str(source / "x5-research/test_pll172_record_parser.py"),
                            "--source", str(source),
                            "--build-dir", str(selector_build),
                            "--nm", args.tool_prefix + "nm"),
                        "v131 is a strict record-only parser self-test with no linked PLL worker")
            else:
                probe_run = function_body(pll172_diag_text,
                                          "pll172_probe_run")
                probe_worker = function_body(pll172_diag_text,
                                             "pll172_worker")
                require(all(symbol in selector_symbols for symbol in (
                            "fiiox5_pll172_diag_arm", "fiiox5_pll172_diag_go",
                            "fiiox5_pll172_diag_status")) and
                        "PLL172_TARGET_CPPCR1     0x560e0080u" in pll172_diag_text and
                        "sleep(PLL172_WORKER_DELAY);" in probe_worker and
                        "REG_CPM_CPPCR1 = PLL172_TARGET_CPPCR1;" in probe_run and
                        "REG_CPM_CPPCR1 = old_programming;" in probe_run and
                        not re.search(r"REG_AIC_I2SDIV\s*=(?!=)",
                                      pll172_diag_text) and
                        "__i2s_start_bitclk" not in pll172_diag_text and
                        '"pll172-arm"' in x5_control_host_text and
                        'args.command == "pll172-go"' in x5_control_host_text and
                        "PLL172_DIAGNOSTIC_TESTS_OK" in run(
                            sys.executable,
                            str(source / "x5-research/test_pll172_diag.py"),
                            str(source)) and
                        "PLL172_RECORD_PARSER_TESTS_OK" in run(
                            sys.executable,
                            str(source / "x5-research/test_pll172_record_parser.py"),
                            "--source", str(source),
                            "--build-dir", str(selector_build),
                            "--nm", args.tool_prefix + "nm") and
                        "PLL172_PREFLIGHT_TESTS_OK" in run(
                            sys.executable,
                            str(source / "x5-research/test_pll172_preflight.py"),
                            str(source)),
                        "PLL172 excursion uses strict parser and read-only exact baseline preflight without UAC/divider/DMA")
        require(all(symbol in selector_symbols for symbol in (
                    "fiiox5_usb_dac_screen",
                    "fiiox5_usb_mode_name",
                    "usb_audio_take_peak_levels")) and
                "fiiox5_usb_ui.c" in app_sources_text and
                "USB Mode: %s" in root_menu_text and
                "usb_audio_take_peak_levels" in usb_ui_text and
                "STREAMING" in usb_ui_text and
                "16-bit" in usb_ui_text and
                "update_meter" in usb_ui_text and
                "display_l - 4" in usb_ui_text and
                "fiiox5_usb_dac_screen();" in settings_menu_text,
                "selector links a live DAC dashboard and shows the current mode in root")
        expected_dac_pid = (0xa4ba if x5_direct24 else
                            0xa4b7 if x5_dma_diagnostics else
                            0xa4b6 if x5_sequential_microframes else
                            0xa4b5 if x5_audio_live_diag else
                            0xa4b4 if x5_uac2_prebuffer else
                            0xa4b3 if x5_uac2_microframes else
                            0xa4b2 if x5_uac2 else 0xa4b1)
        require(macro_int(config_text, "FIIO_X5_USB_PID_DAC") == expected_dac_pid and
                "FIIO_X5_USB_FIXED_DAP_VOLUME" in config_text and
                "#define USB_HAS_INTERRUPT" in config_text and
                "USB_DISABLE_HID" not in config_text,
                f"DAC Link uses fresh PID 0525:{expected_dac_pid:04x} and interrupt HID")
        selector_audio_symbols = run(
            args.tool_prefix + "nm",
            str(selector_build / "firmware/usbstack/usb_audio.o"))
        if x5_uac2:
            expected_fs_packet = 294 if x5_direct24 else 388
            require(macro_int(config_text, "USB_AUDIO_MAX_PACKET_SIZE") == expected_fs_packet and
                    macro_int(config_text, "USB_AUDIO_EP_ALLOC_MAX_PACKET_SIZE") == expected_fs_packet and
                    "USB_DT_INTERFACE_ASSOCIATION" in audio_text and
                    all(fragment in audio_def_text for fragment in (
                        "USB_AUDIO_PROTOCOL_V2",
                        "USB_SUBCLASS_AUDIO_STREAMING",
                        "USB_AC_CLOCK_SOURCE",
                        "USB_AC2_CLOCK_INTERNAL_PROGRAMMABLE",
                        "USB_AC2_REQUEST_CUR",
                        "USB_AC2_REQUEST_RANGE")),
                    "UAC2 target reserves the required adaptive packet and defines the wire constants")
            if x5_uac2_microframes:
                hs_microframe_complete = function_body(
                    audio_text, "usb_audio_hs_microframe_complete")
                hs_commit = function_body(audio_text,
                                          "usb_audio_commit_hs_group")
                audio_debug_reply = function_body(
                    debug_monitor_text, "fiiox5_debug_serial_receive")
                expected_hs_packet = 150 if x5_direct24 else 52
                require(macro_int(config_text,
                                  "USB_AUDIO_HS_MAX_PACKET_SIZE") == expected_hs_packet and
                        macro_int(config_text,
                                  "USB_AUDIO_FS_MAX_PACKET_SIZE") == expected_fs_packet and
                        macro_int(config_text,
                                  "USB_AUDIO_EP_ALLOC_MAX_PACKET_SIZE") == expected_fs_packet and
                        "descriptor_high_speed ?\n        USB_AUDIO_HS_MAX_PACKET_SIZE : USB_AUDIO_FS_MAX_PACKET_SIZE" in
                            audio_text and
                        "as_iso_audio_out_ep.bInterval = 1" in audio_text,
                        "microframe target emits the required HS/FS 125-us/1-ms endpoint contracts")
                require(all(fragment in hs_microframe_complete for fragment in (
                            "length <= USB_AUDIO_HS_MAX_PACKET_SIZE",
                            "packet_status_errors++",
                            "bad_packets++",
                            "USB_AUDIO_MICROFRAME_COMMIT",
                            "USB_AUDIO_MICROFRAME_DROP_INVALID",
                            "bad_microframe_groups++",
                            "usb_audio_commit_hs_group(completed_bytes)",
                            "usb_audio_microframe_note_packet(",
                            "usb_drv_recv_nonblocking(EP_ISO_OUT")) and
                        ((("(length % 6) == 0" in hs_microframe_complete) if
                           x5_direct24 else
                           ("(length & 3) == 0" in hs_microframe_complete))) and
                        ((x5_sequential_microframes and
                          "usb_audio_microframe_finish_packet(" in
                              hs_microframe_complete and
                          "usb_audio_microframe_advance(" not in
                              hs_microframe_complete and
                          "usb_drv_get_frame_number()" not in
                              hs_microframe_complete and
                          hs_microframe_complete.index(
                              "usb_audio_microframe_note_packet(") <
                          hs_microframe_complete.index(
                              "usb_audio_microframe_finish_packet(")) or
                         (not x5_sequential_microframes and
                          "usb_audio_microframe_advance(" in
                              hs_microframe_complete)) and
                        "packet_status_errors++;\n        return true;" in
                            hs_microframe_complete and
                        all(fragment in hs_commit for fragment in (
                            "dsp_process(dsp, &src, &dst, false)",
                            "rx_usb_idx = (rx_usb_idx + 1) % NR_BUFFERS",
                            "ring_drops++",
                            "prebuffering_done()")) and
                        "#define NR_BUFFERS      128" in audio_text and
                        "#define MINIMUM_BUFFERS_QUEUED 16" in audio_text and
                        "USB_AUDIO_MICROFRAME_STATE_TESTS_OK" in run(
                            sys.executable,
                            str(source / "x5-research/test_usb_audio_microframe_state.py"),
                            "--source", str(source)),
                        "microframe target coalesces only valid eight-packet groups into the 1-ms ring timebase")
                require(audio_debug_reply.find("packets=%lu") >= 0 and
                        all(field in audio_debug_reply for field in (
                            "statuserr=%lu", "badpkt=%lu", "badgroup=%lu",
                            "ringdrop=%lu", "underevents=%lu")) and
                        all(field in audio_text for field in (
                            "packets_received", "packet_status_errors",
                            "bad_packets", "bad_microframe_groups",
                            "ring_drops", "underflow_events")),
                        "microframe target exposes cumulative packet, group, ring, and underflow telemetry")
                require(usb_text.count("USB_AUDIO_HS_MAX_PACKET_SIZE") >= 2 and
                        usb_text.count("USB_AUDIO_FS_MAX_PACKET_SIZE") >= 2 and
                        all(f"0x{pid:04X}" in msc_diag_host_text for pid in
                            (0xA4AF, 0xA4AA, expected_dac_pid, 0xA4AE)),
                        "JZ4760 programs speed-specific OUTMAXP and host diagnostics recognize the configured UAC2 PID")
                if x5_uac2_prebuffer:
                    prebuffering_done = function_body(
                        audio_text, "prebuffering_done")
                    require("usb_audio_prebuffer.h" in audio_text and
                            "usb_audio_prebuffer_ready(diff, pcm_is_playing())" in
                                prebuffering_done and
                            "USB_AUDIO_PREBUFFER_POLICY_TESTS_OK" in run(
                                sys.executable,
                                str(source / "x5-research/test_usb_audio_prebuffer_policy.py"),
                                "--source", str(source)) and
                            "RockboxUAC2Prebuffer" in windows_audio_text,
                            "v123 prebuffers one or two complete JZ4760 mixer demands before restart")
                if x5_audio_live_diag:
                    capture_snapshot = function_body(
                        audio_text, "usb_audio_capture_debug_snapshot")
                    hid_get_report = function_body(hid_text,
                                                   "usb_hid_get_report")
                    hid_report_descriptor = function_body(
                        hid_text, "descriptor_report_get")
                    require(all(reg in capture_snapshot for reg in (
                                "REG_CPM_CPPCR1", "REG_CPM_I2SCDR",
                                "REG_AIC_SR", "REG_AIC_I2SSR",
                                "REG_AIC_I2SDIV")) and
                            "= REG_AIC_DR" not in capture_snapshot and
                            all(fragment in hid_get_report for fragment in (
                                "X5_AUDIO_DIAG_REPORT_ID",
                                "usb_audio_get_debug_snapshot(&audio)",
                                "audio.packet_status_errors",
                                "audio.bad_microframe_groups",
                                "audio.underflow_events", "audio.cppcr1",
                                "audio.i2scdr", "audio.aic_sr",
                                "audio.aic_i2ssr")) and
                            "X5_AUDIO_DIAG_REPORT_ID" in
                                hid_report_descriptor and
                            "AUDIO_DIAG_REPORT_ID = 5" in x5_link_host_text and
                            "def parse_audio_diagnostics" in x5_link_host_text and
                            '"audio-diag"' in x5_link_host_text and
                            "RockboxUAC2ClockDiag" in windows_audio_text,
                            "v124 exposes read-only live transport and AIC clock telemetry through a separate HID Feature report")
                if x5_sequential_microframes:
                    require(("PID_DAC_LINK = 0xA4B6" in x5_link_host_text or
                             x5_dma_diagnostics) and
                            "RockboxUAC2Sequential" in windows_audio_text and
                            "usb_audio_microframe_finish_packet" in audio_text and
                            "usb_audio_microframe_advance" not in audio_text,
                            "v125 groups eight ordered HS completions without racy frame-number classification")
                if x5_dma_diagnostics:
                    capture_snapshot = function_body(
                        audio_text, "usb_audio_capture_debug_snapshot")
                    hid_get_report = function_body(hid_text,
                                                   "usb_hid_get_report")
                    hid_report_descriptor = function_body(
                        hid_text, "descriptor_report_get")
                    require(all(reg in capture_snapshot for reg in (
                                "REG_AIC_FR", "REG_AIC_CR",
                                "REG_DMAC_DCCSR(DMA_AIC_TX_CHANNEL)",
                                "REG_DMAC_DSAR(DMA_AIC_TX_CHANNEL)",
                                "REG_DMAC_DTAR(DMA_AIC_TX_CHANNEL)",
                                "REG_DMAC_DTCR(DMA_AIC_TX_CHANNEL)",
                                "REG_DMAC_DRSR(DMA_AIC_TX_CHANNEL)",
                                "REG_DMAC_DCMD(DMA_AIC_TX_CHANNEL)")) and
                            "= REG_AIC_DR" not in capture_snapshot and
                            all(fragment in hid_get_report for fragment in (
                                "X5_DMA_DIAG_REPORT_ID",
                                "usb_audio_get_debug_snapshot(&audio)",
                                "audio.aic_fr", "audio.aic_cr",
                                "audio.dma_dccsr", "audio.dma_dsar",
                                "audio.dma_dtar", "audio.dma_dtcr",
                                "audio.dma_drsr", "audio.dma_dcmd")) and
                            "X5_DMA_DIAG_REPORT_ID" in
                                hid_report_descriptor and
                            ("PID_DAC_LINK = 0xA4B7" in x5_link_host_text or
                             x5_direct24) and
                            "DMA_DIAG_REPORT_ID = 6" in x5_link_host_text and
                            "def parse_dma_diagnostics" in x5_link_host_text and
                            '"dma-diag"' in x5_link_host_text and
                            "RockboxUAC2DmaDiag" in windows_audio_text,
                            "v126 exposes a separate GET-only read-only AIC/DMA contract snapshot")
                if x5_direct24:
                    direct_commit = function_body(
                        audio_text, "usb_audio_commit_hs_group")
                    direct_get_more = function_body(
                        audio_text, "fiiox5_usb_pcm24_get_more")
                    direct_start = function_body(pcm_text,
                                                 "fiiox5_pcm24_start")
                    direct_stop = function_body(pcm_text,
                                                "fiiox5_pcm24_stop")
                    normal_dma = function_body(pcm_text, "set_dma")
                    direct_clock = function_body(target_audio_text,
                                                 "fiiox5_pcm24_set_frequency")
                    direct_usb_stop = function_body(audio_text,
                                                    "usb_audio_stop_playback")
                    direct_usb_start = function_body(audio_text,
                                                     "usb_audio_start_playback")
                    bounded_clock = function_body(
                        target_audio_text,
                        "pcm1792_target_apply_clock_bounded")
                    bounded_pll = function_body(system_text,
                                                "pll1_init_bounded")
                    require("PID_DAC_LINK = 0xA4BA" in x5_link_host_text and
                            "RockboxUAC2S24Direct192Safe" in windows_audio_text and
                            "#define FIIO_X5_USB_RECORDING" not in config_text and
                            "UAC2_RATE_COUNT 1" in audio_text and
                            "USB_AUDIO_DIRECT24_HS_RATE 192000UL" in audio_text and
                            "USB_AUDIO_DIRECT24_FS_RATE 48000UL" in audio_text and
                            "SAMPR_CAP_192" not in config_text and
                            all(fragment in direct_commit for fragment in (
                                "(group_size % 6) != 0",
                                "usb_audio_s24le_expand(",
                                "samples * sizeof(uint32_t)",
                                "fiiox5_pcm24_start(start, size)")) and
                            all(fragment in direct_get_more for fragment in (
                                "USB_AUDIO_DIRECT24_PREBUFFER",
                                "direct24_silence",
                                "(direct24_rate / 1000) * 2 * sizeof(uint32_t)")) and
                            all(fragment in direct_start for fragment in (
                                "__aic_enable_unpack16()",
                                "__i2s_set_oss_sample_size(24)",
                                "set_dma24(addr, size)",
                                "__aic_enable_replay()")) and
                            all(fragment in direct_stop for fragment in (
                                "__dmac_channel_disable_irq",
                                "DMAC_DCCSR_HLT", "__aic_get_transmit_resident()",
                                "__aic_disable_replay()", "__aic_flush_tfifo()",
                                "pcm24_direct_active = false",
                                "if (pcm24_direct_owned)",
                                "__i2s_set_oss_sample_size(16)",
                                "__aic_enable_unpack16()",
                                "DMAC_DCMD_DS_16BYTE", "DMAC_DCMD_DWDH_16")) and
                            direct_stop.index("__dmac_channel_disable_irq") <
                                direct_stop.index("DMAC_DCCSR_HLT") <
                                direct_stop.index("__aic_get_transmit_resident()") <
                                direct_stop.index("__aic_disable_replay()") <
                                direct_stop.index("pcm24_direct_active = false") <
                                direct_stop.index("if (pcm24_direct_owned)") <
                                direct_stop.index("__i2s_set_oss_sample_size(16)") <
                                direct_stop.index("DMAC_DCMD_DWDH_16") and
                            all(fragment in direct_clock for fragment in (
                                "frequency == 192000",
                                "pcm1792_target_apply_clock_bounded(172000000, 7, 2)",
                                "frequency == 48000",
                                "pcm1792_target_apply_clock(516000000 / 2 / 3, 7, 4)")) and
                            "516000000, 21, 2" not in direct_clock and
                            all(fragment in bounded_clock for fragment in (
                                "pll1_init_bounded",
                                "USB_DIRECT_PLL1_LOCK_POLLS",
                                "&previous_restored",
                                "if (previous_restored)",
                                "return false;")) and
                            all(fragment in bounded_pll for fragment in (
                                "old_cppcr1 = REG_CPM_CPPCR1",
                                "remaining-- != 0",
                                "REG_CPM_CPPCR1 & CPPCR1_PLL1S",
                                "REG_CPM_CPPCR1 = old_cppcr1 & ~(CPPCR1_PLL1S | CPPCR1_LOCK);",
                                "If the previous PLL was disabled, leave previous_restored false",
                                "return false;")) and
                            bounded_pll.count("*previous_restored = true;") == 1 and
                            bounded_pll.count("previous_restored != NULL") == 2 and
                            direct_usb_start.index(
                                "if (!fiiox5_pcm24_set_frequency(") <
                                direct_usb_start.index(
                                    "fiiox5_pcm24_release();") <
                                direct_usb_start.index(
                                    "usb_drv_recv_nonblocking(") and
                            direct_usb_stop.index("fiiox5_pcm24_stop();") <
                                direct_usb_stop.index(
                                    "fiiox5_pcm24_set_frequency(USB_AUDIO_DIRECT24_FS_RATE);") <
                                direct_usb_stop.index("fiiox5_pcm24_release();") and
                            "fiiox5_pcm24_set_frequency" not in direct_stop and
                            "DMAC_DCMD_DWDH_32" in
                                function_body(pcm_text, "set_dma24") and
                            "DMAC_DCMD_DWDH_16" in normal_dma and
                            "USB_AUDIO_S24_TESTS_OK" in run(
                                sys.executable,
                                str(source / "x5-research/test_usb_audio_s24.py"),
                                "--source", str(source)) and
                            "USB_AUDIO_DIRECT24_LIFECYCLE_TESTS_OK" in run(
                                sys.executable,
                                str(source / "x5-research/test_usb_audio_direct24_lifecycle.py"),
                                "--source", str(source)),
                            "v129 retries direct S24 HS192/FS48 with a lower bounded PLL, rollback, and exact clock/DMA restoration")
            format_fragments = ((".bSubslotSize       = 3",
                                 ".bBitResolution     = 24") if x5_direct24 else
                                (".bSubslotSize       = 2",
                                 ".bBitResolution     = 16"))
            require(all(fragment in audio_text for fragment in (
                        ".bFunctionProtocol  = USB_AUDIO_PROTOCOL_V2",
                        ".bInterfaceProtocol = USB_AUDIO_PROTOCOL_V2",
                        ".bcdADC             = 0x0200",
                        ".bCategory          = USB_AC2_FUNCTION_CONVERTER",
                        ".bDescriptorSubType = USB_AC_CLOCK_SOURCE",
                        ".bmAttributes       = USB_AC2_CLOCK_INTERNAL_PROGRAMMABLE",
                        ".bmControls         = USB_AC2_CLOCK_FREQ_CONTROL_RW",
                        ".bCSourceId         = AC_PLAYBACK_CLOCK_SOURCE_ID",
                        ".bFormatType        = USB_AS_FORMAT_TYPE_I",
                        ".bmAttributes       = 0",
                        ".bLockDelayUnits    = 0")) and
                    all(fragment in audio_text for fragment in format_fragments) and
                    audio_text.count(".bCSourceId         = AC_PLAYBACK_CLOCK_SOURCE_ID") == 2 and
                    "USB_AUDIO_ADAPTIVE_MODE" in config_text and
                    "USB_ENDPOINT_SYNC_ADAPTIVE" in audio_text,
                    "UAC2 descriptors expose one adaptive stereo stream with a programmable internal clock source")
            uac2_request = function_body(audio_text,
                                         "usb_audio_uac2_clock_request")
            uac2_entity_request = function_body(
                audio_text, "usb_audio_ac_set_get_request")
            uac2_interface_request = function_body(
                audio_text, "usb_audio_interface_request")
            require(all(fragment in uac2_request for fragment in (
                        "req->wValue != (USB_AC2_CLOCK_FREQ_CONTROL << 8)",
                        "req->bRequest == USB_AC2_REQUEST_CUR",
                        "req->bRequest == USB_AC2_REQUEST_RANGE",
                        "(req->bRequestType & USB_DIR_IN) == USB_DIR_IN",
                        "usb_as_playback_intf_alt != 0",
                        "set_playback_sampling_frequency(requested);",
                        "response_size = MIN(req->wLength, UAC2_RATE_RANGE_SIZE)")) and
                    ((x5_direct24 and
                      "requested == usb_audio_direct24_rate_for_speed()" in
                          uac2_request and
                      "uint32_t rate = usb_audio_direct24_rate_for_speed();" in
                          uac2_request and
                      "FIIO_X5_USB_RECORDING" not in config_text) or
                     (not x5_direct24 and
                      "mutex_lock(&usb_record_rate_mutex)" in uac2_request and
                      "usb_audio_record_stop();" in uac2_request and
                      "44100, 48000, 88200, 96000" in audio_text and
                      uac2_request.find("usb_audio_record_stop();") <
                          uac2_request.find("set_playback_sampling_frequency(requested);"))) and
                    "(req->wIndex >> 8) == AC_PLAYBACK_CLOCK_SOURCE_ID" in
                        uac2_entity_request and
                    "usb_audio_uac2_clock_request(req, reqdata, reqdata_size)" in
                        uac2_entity_request and
                    "case USB_AC2_REQUEST_CUR:" in uac2_interface_request and
                    "case USB_AC2_REQUEST_RANGE:" in uac2_interface_request,
                    "UAC2 clock CUR/RANGE handling is entity-scoped, bounded, and changes rate only while streaming is inactive")
            mode_set = function_body(usb_manager_text, "usb_set_mode")
            mode_configure = function_body(usb_manager_text,
                                           "usb_configure_drivers")
            target_usb_init = function_body(usb_text, "usb_drv_init")
            target_usb_attach = function_body(usb_text, "usb_attach")
            require(all(fragment in usb_manager_text for fragment in (
                        "usb_mode_apply_identity",
                        "USB_CLASS_MISC, 0x02, 0x01",
                        "USB_CLASS_PER_INTERFACE, 0, 0")) and
                    "usb_mode_apply_identity" not in mode_set and
                    mode_configure.find("usb_mode_apply_identity(usb_mode)") <
                        mode_configure.find("usb_attach()") and
                    mode_configure.find("usb_core_enable_driver(USB_DRIVER_AUDIO, dac)") <
                        mode_configure.find("usb_attach()") and
                    "#ifndef FIIO_X5_USB_MODE_SELECTOR\n    REG_USB_POWER |= USB_POWER_SOFTCONN;" in
                        target_usb_init and
                    target_usb_attach.find("usb_enable(true)") <
                        target_usb_attach.find("REG_USB_POWER |= USB_POWER_SOFTCONN") and
                    "#ifdef FIIO_X5_USB_MODE_SELECTOR" in target_usb_attach and
                    "usb_core_set_device_class" in core_header_text and
                    "qualifier_descriptor.bDeviceClass = device_class" in core_text and
                    "static const struct usb_qualifier_descriptor" not in core_text,
                    "X5 stays physically disconnected until the selected PID, class, and drivers are committed")
            expected_pid_text = f"0x{expected_dac_pid:04X}"
            require(f"PID_DAC_LINK = {expected_pid_text}" in x5_link_host_text and
                    f"VID_0525&PID_{expected_dac_pid:04X}" in windows_audio_text and
                    "Services = '^usbaudio2$'" in windows_audio_text and
                    "-and" in windows_audio_text and
                    "Class -eq 'HIDClass'" in windows_audio_text and
                    "Class -eq 'USB'" in windows_audio_text,
                    "UAC2 host helpers require the fresh PID, usbaudio2, HID, and composite parent")
            require(all(symbol in selector_audio_symbols for symbol in (
                        "ac2_iad", "ac_playback_clock", "ac_playback_input",
                        "ac_playback_output", "usb_descriptors_list")) and
                    "ac_playback_feature" not in selector_audio_symbols and
                    "UAC2_COMPILED_DESCRIPTOR_TESTS_OK" in run(
                        sys.executable,
                        str(source / "x5-research/test_usb_audio_uac2_compiled.py"),
                        "--source", str(source),
                        "--build-dir", str(selector_build),
                        "--tool-prefix", args.tool_prefix),
                    "compiled UAC2 objects have the exact 118-byte Audio function and 152-byte HID composite topology")
        require("feature_unit_set_volume" not in selector_audio_symbols and
                "feature_unit_set_mute" not in selector_audio_symbols and
                "#ifndef FIIO_X5_USB_FIXED_DAP_VOLUME" in audio_text and
                ".bSourceId          = AC_PLAYBACK_INPUT_TERMINAL_ID" in audio_text and
                "fixed DAP gain rejects entity" in audio_text,
                "fixed-gain DAC omits the UAC Feature Unit and rejects stale entity controls")
        fixed_request = function_body(audio_text,
                                      "usb_audio_ac_set_get_request")
        fixed_branch = fixed_request.split("#else", 1)[0]
        require("global_status.volume =" not in fixed_branch and
                "global_settings.volume =" not in fixed_branch and
                "setvol();" not in fixed_branch,
                "fixed UAC control request cannot mutate DAP gain or settings")

        hid_descriptor = function_body(hid_text, "descriptor_report_get")
        hid_consumer = function_body(hid_text, "buf_set_consumer")
        hid_set_report = function_body(hid_text, "usb_hid_set_report")
        hid_link_apply = function_body(hid_text, "x5_link_apply_report_inner")
        dac_screen = function_body(usb_ui_text, "fiiox5_usb_dac_screen")
        require(all(name in hid_descriptor for name in (
                    "HID_CONSUMER_USAGE_PLAY_PAUSE",
                    "HID_CONSUMER_USAGE_SCAN_NEXT_TRACK",
                    "HID_CONSUMER_USAGE_SCAN_PREVIOUS_TRACK",
                    "HID_CONSUMER_USAGE_STOP",
                    "HID_CONSUMER_USAGE_FAST_FORWARD",
                    "HID_CONSUMER_USAGE_REWIND")) and
                all(name in hid_consumer for name in (
                    "HID_CONSUMER_USAGE_PLAY_PAUSE",
                    "HID_CONSUMER_USAGE_SCAN_NEXT_TRACK",
                    "HID_CONSUMER_USAGE_SCAN_PREVIOUS_TRACK")) and
                "HID_CONSUMER_USAGE_VOLUME" not in dac_screen and
                "HID_CONSUMER_USAGE_VOLUME" not in hid_consumer,
                "DAC HID exposes source transport controls but no host volume usage")
        require("usb_hid_queue_reports(press, length, release)" in hid_text and
                "send_buffer_len[first]" in hid_text and
                "send_buffer_len[second]" in hid_text,
                "HID queues every media-key press/release pair atomically")
        audio_set_rate = function_body(
            audio_text, "usb_audio_uac2_clock_request" if x5_uac2 else
            "usb_audio_as_ctrldata_endpoint_request")
        audio_record_start = function_body(audio_text,
                                           "usb_audio_record_start")
        recorder_thread = function_body(usb_ui_text,
                                        "usb_recorder_thread")
        require(audio_set_rate.find("usb_audio_record_stop();") <
                audio_set_rate.find("set_playback_sampling_frequency(requested);") and
                "mutex_lock(&usb_record_rate_mutex);" in audio_set_rate and
                "expected_frequency == usb_audio_get_playback_sampling_frequency()" in
                    audio_record_start and
                "mutex_lock(&usb_record_rate_mutex);" in audio_record_start and
                "if (!usb_audio_record_start(frequency))" in recorder_thread and
                "remove(filename);" in recorder_thread and
                "usb_recorder_publish(USB_REC_ERROR, 0, frequency, EAGAIN" in
                    recorder_thread,
                "USB recorder serializes rate changes and cancels stale starts")
        require(all(fragment in hid_set_report for fragment in (
                    "USB_HID_REPORT_TYPE_FEATURE",
                    "X5_LINK_REPORT_ID",
                    "req->wLength != X5_LINK_REPORT_SIZE",
                    "reqdata_size < X5_LINK_REPORT_SIZE",
                    "x5_link_apply_report(reqdata)")) and
                all(fragment in hid_link_apply for fragment in (
                    "length > X5_LINK_PAYLOAD_SIZE",
                    "offset != strlen(buffer)",
                    "(size_t)offset + length >= capacity",
                    "payload[i] == 0 || payload[i] < 0x20",
                    "x5_link_staging_valid_utf8()",
                    "x5_link_published = x5_link_staging")) and
                "x5_link_transaction_poisoned = true" in hid_text and
                "X5_LINK_REPORT_SIZE     64" in hid_text and
                "X5_LINK_FILENAME_SIZE  128" in hid_header_text,
                "X5 Link uses bounded transactional 64-byte HID feature reports")
        require(all(fragment in dac_screen for fragment in (
                    "HID_CONSUMER_USAGE_PLAY_PAUSE",
                    "HID_CONSUMER_USAGE_SCAN_NEXT_TRACK",
                    "HID_CONSUMER_USAGE_SCAN_PREVIOUS_TRACK",
                    "HID_CONSUMER_USAGE_STOP",
                    "ACTION_WPS_QUICKSCREEN",
                    "usb_hid_x5_link_get_metadata")) and
                "X5 Link: waiting for host" in usb_ui_text,
                "DAC screen maps physical source controls and renders committed metadata")
        require(f"PID_DAC_LINK = 0x{expected_dac_pid:04X}" in x5_link_host_text and
                "REPORT_SIZE = 64" in x5_link_host_text and
                "GlobalSystemMediaTransportControlsSessionManager" in
                    x5_link_host_text and
                "X5_LINK_SELF_TEST_OK" in
                    run(sys.executable, str(source / "x5-research/x5-link.py"),
                        "self-test") and
                "X5_LINK_UNIT_TESTS_OK" in run(
                    sys.executable,
                    str(source / "x5-research/test_x5_link.py")),
                "host X5 Link tool and unit suite validate bounded GSMTC packets")
    codec_object = app / "firmware/drivers/audio/pcm1792.o"
    codec_disassembly = run(args.tool_prefix + "objdump", "-dr", str(codec_object))
    require(re.search(r"\bli\s+\w+,208\b", codec_disassembly) and
            re.search(r"\bli\s+\w+,209\b", codec_disassembly),
            "compiled PCM1792A object writes stock 0xd0 unmuted and 0xd1 muted")
    require(not re.search(r"\bli\s+\w+,(?:192|193)\b", codec_disassembly),
            "compiled PCM1792A object does not fall back to 16-bit 0xc0/0xc1")

    rockbox_zip = app / "rockbox.zip"
    rockbox_x5 = (app / "rockbox.x5").read_bytes()
    with zipfile.ZipFile(rockbox_zip) as archive:
        names = archive.namelist()
        embedded = archive.read(".rockbox/rockbox.x5")
    require(len(names) >= 200, f"resource archive contains {len(names)} entries")
    require(sum(name.endswith(".codec") for name in names) >= 39,
            "resource archive contains the expected codec set")
    require(embedded == rockbox_x5,
            f"embedded rockbox.x5 matches standalone image ({sha256(embedded)})")

    print("PORT VERIFICATION PASSED")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, subprocess.CalledProcessError, zipfile.BadZipFile) as exc:
        print(f"FAIL  {exc}", file=sys.stderr)
        sys.exit(1)
