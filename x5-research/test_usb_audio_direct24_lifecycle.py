#!/usr/bin/env python3
"""Structural lifecycle contract test for exclusive direct-24 PCM ownership."""

import argparse
from pathlib import Path


def body(text: str, name: str) -> str:
    marker = name + "("
    start = text.index(marker)
    opening = text.index("{", start)
    depth = 0
    for pos in range(opening, len(text)):
        if text[pos] == "{":
            depth += 1
        elif text[pos] == "}":
            depth -= 1
            if depth == 0:
                return text[opening:pos + 1]
    raise RuntimeError(f"unterminated function {name}")


def require(value: bool, message: str) -> None:
    if not value:
        raise RuntimeError(message)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=Path("."))
    args = parser.parse_args()
    source = args.source.resolve()
    pcm = (source / "firmware/target/mips/ingenic_jz47xx/pcm-jz4760.c").read_text()
    usb = (source / "firmware/usbstack/usb_audio.c").read_text()
    audiohw = (source / "firmware/target/mips/ingenic_jz47xx/fiio_x5/audiohw-fiio_x5.c").read_text()
    config = (source / "firmware/export/config/fiiox5.h").read_text()
    system = (source / "firmware/target/mips/ingenic_jz47xx/system-jz4760.c").read_text()

    for function in ("sink_set_freq", "sink_dma_start", "sink_dma_stop"):
        require("pcm24_direct_owned" in body(pcm, function),
                f"ordinary PCM operation is not blocked while owned: {function}")
    for function in ("sink_lock", "sink_unlock"):
        lock_body = body(pcm, function)
        require("pcm24_direct_owned" in lock_body and
                "return;" not in lock_body,
                f"PCM lock pairing is not balanced while owned: {function}")

    claim = body(pcm, "fiiox5_pcm24_claim")
    release = body(pcm, "fiiox5_pcm24_release")
    require("disable_irq_save" in claim and
            "pcm24_direct_owned = true" in claim,
            "claim is not atomic")
    require("disable_irq_save" in release and
            "pcm24_direct_owned = false" in release,
            "release is not atomic")

    start = body(usb, "usb_audio_start_playback")
    stop = body(usb, "usb_audio_stop_playback")
    require(start.index("pcm_play_stop();") <
            start.index("fiiox5_pcm24_claim();") <
            start.index("if (!fiiox5_pcm24_set_frequency("),
            "alt1 does not stop PCM before claiming and setting the direct clock")
    require(start.index("if (!fiiox5_pcm24_set_frequency(") <
            start.index("fiiox5_pcm24_release();") <
            start.index("usb_audio_playing = false;") <
            start.index("return false;") <
            start.index("usb_drv_recv_nonblocking("),
            "failed PLL transition can arm isochronous OUT or retain ownership")
    require(stop.index("fiiox5_pcm24_stop();") <
            stop.index("fiiox5_pcm24_set_frequency(USB_AUDIO_DIRECT24_FS_RATE);") <
            stop.index("fiiox5_pcm24_release();") <
            stop.index("pcm_play_stop();"),
            "alt0 does not stop DMA, restore 48 kHz, release, and clear PCM")

    direct_start = body(pcm, "fiiox5_pcm24_start")
    require("!pcm24_direct_owned" in direct_start and
            "size == 0" in direct_start and "(uintptr_t)addr" in direct_start and
            "sizeof(uint32_t)" in direct_start,
            "direct DMA start does not reject unowned or malformed buffers")

    direct_stop = body(pcm, "fiiox5_pcm24_stop")
    require(direct_stop.index("__dmac_channel_disable_irq") <
            direct_stop.index("DMAC_DCCSR_HLT") <
            direct_stop.index("__aic_get_transmit_resident()") <
            direct_stop.index("__dmac_channel_clear_transmit_end") <
            direct_stop.index("__dmac_channel_clear_count_terminated") <
            direct_stop.index("__dmac_channel_clear_address_error") <
            direct_stop.index("__dmac_channel_clear_transmit_halt") <
            direct_stop.index("pcm24_direct_active = false") <
            direct_stop.index("if (pcm24_direct_owned)") <
            direct_stop.index("__i2s_set_oss_sample_size(16)") <
            direct_stop.index("DMAC_DCMD_DWDH_16"),
            "direct stop does not retire DMA then restore OSS16/DWDH16")
    require("DMAC_DCMD_DS_16BYTE" in direct_stop and
            direct_stop.rfind("REG_DMAC_DCCSR(DMA_AIC_TX_CHANNEL) = 0") >
            direct_stop.index("DMAC_DCMD_DWDH_16"),
            "disabled ordinary 16-byte DMA baseline is not restored exactly")

    set_interface = body(usb, "usb_audio_set_interface")
    require("alt == usb_as_playback_intf_alt" in set_interface and
            set_interface.index("alt == usb_as_playback_intf_alt") <
            set_interface.index("usb_audio_stop_playback();") <
            set_interface.index("if (alt == 1 && !usb_audio_start_playback())") <
            set_interface.index("usb_as_playback_intf_alt = alt"),
            "SET_INTERFACE is not idempotent or commits alt1 before clock success")
    require("usb_as_playback_intf_alt = 0;" in set_interface and
            "return -1;" in set_interface,
            "failed direct clock transition does not reject alt1")

    fast = body(usb, "usb_audio_fast_transfer_complete")
    require("(length % 6) != 0" in fast and
            "memcpy(hs_group_buffer, rx_buffer, length);" in fast and
            "usb_audio_commit_hs_group(length);" in fast,
            "full-speed direct path does not validate and commit packed S24")

    get_more = body(usb, "fiiox5_usb_pcm24_get_more")
    require("(direct24_rate / 1000) * 2 * sizeof(uint32_t)" in get_more and
            "USB_AUDIO_DIRECT24_SILENCE_WORDS" in usb and
            "USB_AUDIO_DIRECT24_HS_RATE / 1000" in usb,
            "silence DMA is not one millisecond at both HS192 and FS48")

    set_rate = body(usb, "set_playback_sampling_frequency")
    clock_request = body(usb, "usb_audio_uac2_clock_request")
    init_connection = body(usb, "usb_audio_init_connection")
    require("usb_audio_direct24_rate_for_speed" in set_rate and
            "requested == usb_audio_direct24_rate_for_speed()" in clock_request and
            "uint32_t rate = usb_audio_direct24_rate_for_speed();" in clock_request and
            "set_playback_sampling_frequency(usb_audio_direct24_rate_for_speed())" in init_connection,
            "HS192/FS48 logical UAC2 rate policy is not speed-gated")
    require("SAMPR_CAP_192" not in config,
            "v128 must not enable unqualified local 192-kHz playback")

    direct_clock = body(audiohw, "fiiox5_pcm24_set_frequency")
    bounded_apply = body(audiohw, "pcm1792_target_apply_clock_bounded")
    bounded_pll = body(system, "pll1_init_bounded")
    require("frequency == 192000" in direct_clock and
            "pcm1792_target_apply_clock_bounded(172000000, 7, 2)" in direct_clock and
            "516000000, 21, 2" not in direct_clock and
            "frequency == 48000" in direct_clock and
            "pcm1792_target_apply_clock(516000000 / 2 / 3, 7, 4)" in direct_clock,
            "safe direct 192-kHz clock or exact 48-kHz restore tuple is missing")
    require("pll1_init_bounded" in bounded_apply and
            "USB_DIRECT_PLL1_LOCK_POLLS" in bounded_apply and
            "&previous_restored" in bounded_apply and
            "if (previous_restored)" in bounded_apply and
            bounded_apply.index("pll1_init_bounded") <
            bounded_apply.index("__cpm_set_i2sdiv") and
            "return false;" in bounded_apply,
            "direct clock mutates dividers before bounded PLL lock or cannot fail silent")
    require("old_cppcr1 = REG_CPM_CPPCR1" in bounded_pll and
            "remaining-- != 0" in bounded_pll and
            "REG_CPM_CPPCR1 & CPPCR1_PLL1S" in bounded_pll and
            "REG_CPM_CPPCR1 = old_cppcr1 & ~(CPPCR1_PLL1S | CPPCR1_LOCK);" in bounded_pll and
            bounded_pll.count("*previous_restored = true;") == 1 and
            bounded_pll.count("previous_restored != NULL") == 2 and
            "If the previous PLL was disabled, leave previous_restored false" in bounded_pll and
            "return false;" in bounded_pll,
            "bounded PLL helper lacks finite polling, exact fail-silent rollback, or rollback status")
    require("fiiox5_pcm24_set_frequency" not in direct_stop,
            "clock transition must not run inside IRQ-disabled DMA stop")

    irq = body(pcm, "DMA_CALLBACK")
    require("if (pcm24_direct_active)" in irq and
            "fiiox5_usb_pcm24_get_more" in irq and
            irq.index("if (pcm24_direct_active)") <
            irq.index("play_dma_callback();"),
            "DMA IRQ does not route direct ownership before ordinary PCM")

    print("USB_AUDIO_DIRECT24_LIFECYCLE_TESTS_OK")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
