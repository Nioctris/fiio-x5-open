#!/usr/bin/env python3
"""Read the fixed, read-only FiiO X5 diagnostic snapshot over USB EP0."""

from __future__ import annotations

import struct

import usb.core


MAGIC = 0x31443558
VERSION = 1
LABELS = (
    "diag_step", "diag_result", "lcd_ready", "lcd_bus_probe",
    "cpm_cpccr", "cpm_clkgr0", "cpm_lpcdr",
    "lcd_cfg", "lcd_ctrl", "lcd_state",
    "slcd_cfg", "slcd_ctrl", "slcd_state",
    "pc_pin", "pc_dat", "pc_fun", "pc_sel", "pc_dir",
    "pe_pin", "pe_dat", "pe_fun", "pe_sel", "pe_dir",
    "pf_pin", "pf_dat", "pf_fun", "pf_sel", "pf_dir",
    "tcu_ter", "tcu_tsr", "tcu_tcsr1_tcnt1", "tcu_tdhr1_tdfr1",
    "bl_pwm_tcsr_tcnt", "bl_pwm_tdhr_tdfr", "bl_static_high_pin",
    "bl_static_high_dat", "bl_static_high_mux",
)
LCD_BUS_MASK = 0x000C30FC
BACKLIGHT_PIN = 1 << 1


def yes_no(value: bool) -> str:
    return "yes" if value else "no"


def decode(values: tuple[int, ...]) -> None:
    state = dict(zip(LABELS, values))
    probe = state["lcd_bus_probe"]
    transitions = probe & LCD_BUS_MASK
    writes = (probe >> 20) & 0xF

    mux = state["bl_static_high_mux"]
    mux_names = ("function", "select", "direction", "trigger")
    mux_state = ", ".join(
        f"{name}={yes_no(bool(mux & (1 << bit)))}"
        for bit, name in enumerate(mux_names)
    )

    print("decoded:")
    print(
        "  lcd probe: "
        f"writes={writes}, pin-transitions=0x{transitions:08x}, "
        f"busy-seen={yes_no(bool(probe & (1 << 31)))}, "
        f"timeout={yes_no(bool(probe & (1 << 30)))}"
    )
    print(
        "  backlight PE1: "
        f"pin-high={yes_no(bool(state['bl_static_high_pin'] & BACKLIGHT_PIN))}, "
        f"latch-high={yes_no(bool(state['bl_static_high_dat'] & BACKLIGHT_PIN))}, "
        f"{mux_state}"
    )
    print(
        "  panel power PF0: "
        f"pin-high={yes_no(bool(state['pf_pin'] & 1))}, "
        f"latch-high={yes_no(bool(state['pf_dat'] & 1))}"
    )


def main() -> int:
    device = usb.core.find(idVendor=0x0525, idProduct=0xA4A9)
    if device is None:
        raise RuntimeError("FiiO X5 Rockbox device 0525:a4a9 not found")

    raw = bytes(device.ctrl_transfer(0xC0, 0x5A, VERSION, 0, 256,
                                     timeout=2000))
    if len(raw) < 12:
        raise RuntimeError(f"short diagnostic response: {len(raw)} bytes")

    magic, version, size, tick = struct.unpack_from("<IHHI", raw)
    if magic != MAGIC or version != VERSION or size != len(raw):
        raise RuntimeError(
            f"invalid header magic=0x{magic:08x} version={version} "
            f"size={size} received={len(raw)}"
        )

    values = struct.unpack_from(f"<{len(LABELS)}I", raw, 12)
    print(f"magic=X5D1 version={version} size={size} tick={tick}")
    for label, value in zip(LABELS, values):
        print(f"{label:22s} 0x{value:08x}")
    decode(values)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
