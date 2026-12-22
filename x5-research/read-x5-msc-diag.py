#!/usr/bin/env python3
"""Read the FiiO X5 USB mass-storage diagnostic snapshot over EP0."""

from __future__ import annotations

import struct

import usb.core


MAGIC = 0x324D3558
VERSION = 2
PIDS = (0xA4AF, 0xA4AA, 0xA4C0, 0xA4B6, 0xA4B5, 0xA4B4, 0xA4B3, 0xA4B2, 0xA4B1, 0xA4A9, 0xA4AE)
LABELS = (
    "usb_state", "usb_mode", "host_present", "exclusive_requested",
    "exclusive_enabled", "acks_remaining", "broadcast_sequence",
    "reconnect_ready", "msc_init_count", "msc_connection_count",
    "msc_disconnect_count", "msc_control_count", "msc_transfer_count",
    "msc_cbw_count", "msc_last_opcode", "msc_last_lun",
    "msc_last_csw_status", "msc_test_ready_count",
    "msc_capacity10_count", "msc_capacity16_count", "msc_block_size",
    "msc_block_count_lo", "msc_block_count_hi", "msc_lun_present",
    "msc_exclusive_at_cbw", "msc_bot_state",
    "out_rearm_count", "out_handler_count", "out_irq_count",
    "out_complete_count", "out_last_size", "out_type_fifo_size",
    "out_busy", "out_length", "out_received", "out_csr", "out_count",
    "out_requested_actual_mps", "out_interrupt_enable",
    "out_interrupt_pending", "usb_power",
)


def main() -> int:
    device = None
    for pid in PIDS:
        device = usb.core.find(idVendor=0x0525, idProduct=pid)
        if device is not None:
            break
    if device is None:
        raise RuntimeError("FiiO X5 Rockbox USB identity not found")

    raw = bytes(device.ctrl_transfer(0xC0, 0x5C, VERSION, 0, 256,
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
    print(f"device=0525:{device.idProduct:04x} magic=X5M2 "
          f"version={version} size={size} tick={tick}")
    for label, value in zip(LABELS, values):
        print(f"{label:25s} {value:10d} 0x{value:08x}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
