#!/usr/bin/env python3
"""Decode the fixed-width FiiO X5 JZ4760 EP0 trace buffer."""

from __future__ import annotations

import argparse
import struct
from pathlib import Path


EVENT_NAMES = {
    0x10: "IRQ",
    0x20: "EP0",
    0x30: "SETUP",
    0x40: "SEND",
    0x50: "SETADDR",
    0x51: "APPLYADDR",
    0x52: "STATUS",
    0x53: "ARMSTATUS",
    0x54: "ADDRSTATE",
    0x55: "ADDRDONE",
    0x56: "PRESTATUS",
    0x60: "RESET",
    0xee: "PANIC",
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    args = parser.parse_args()

    data = args.trace.read_bytes()
    if len(data) < 8:
        raise ValueError("trace is shorter than its header")
    magic, count = struct.unpack_from("<II", data)
    if magic != 0x58355542:
        raise ValueError(f"bad trace magic {magic:#010x}")
    if 8 + count * 16 > len(data):
        raise ValueError(f"trace declares {count} incomplete events")

    print(f"magic={magic:#010x} count={count}")
    for index in range(count):
        event, a, b, c = struct.unpack_from("<IIII", data, 8 + index * 16)
        name = EVENT_NAMES.get(event >> 24, "UNKNOWN")
        print(
            f"{index:03d} {name:9s} event={event:#010x} "
            f"a={a:#010x} b={b:#010x} c={c:#010x}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
