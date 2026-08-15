#!/usr/bin/env python3
"""Turn the decoded stock IPL into a RAM-only DDR initializer."""

from __future__ import annotations

import argparse
import hashlib
import struct
from pathlib import Path


PATCHES = {
    0x0A0: (
        (0x3C08B000, 0x35080008, 0x8D090000, 0x31290004, 0x1520000E,
         0x00000000, 0x3C08B000, 0x35081004, 0x2409FFFF, 0xAD090000,
         0x3C1A0040, 0x375AFC04, 0x409A6000, 0x3C1A0080, 0x409A6800,
         0x3C1D8000),
        (0x3C1A0040, 0x375AFC04, 0x409A6000, 0x3C1A0080, 0x409A6800,
         0x3C1D8000, 0x37BD4000, 0x27BDFFE8, 0xAFBF0010, 0x0C000346,
         0x00000000, 0x0C0004AF, 0x00000000, 0x8FBF0010, 0x03E00008,
         0x27BD0018),
        # Run only stock pin setup + ddr_init, preserving the Boot ROM return.
    ),
}


def words(data: bytes, offset: int, count: int) -> tuple[int, ...]:
    return struct.unpack_from(f"<{count}I", data, offset)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    image = bytearray(args.input.read_bytes())
    if len(image) != 8192:
        parser.error(f"decoded IPL must be exactly 8192 bytes, got {len(image)}")

    for offset, (expected, replacement) in PATCHES.items():
        actual = words(image, offset, len(expected))
        if actual != expected:
            parser.error(f"unexpected instructions at {offset:#x}: {actual!r}")
        struct.pack_into(f"<{len(replacement)}I", image, offset, *replacement)

    args.output.write_bytes(image)
    digest = hashlib.sha256(image).hexdigest()
    print(f"wrote {len(image)}-byte RAM-only DDR stage to {args.output}")
    print(f"sha256 {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
