#!/usr/bin/env python3
"""Build a cache stage that initializes DDR and chains directly to hwstub."""

from __future__ import annotations

import argparse
import hashlib
import struct
from pathlib import Path

import lz4.block


COMPRESSED_OFFSET = 0x2000
DECODER_OFFSET = 0x3700
STAGE_SIZE = 0x4000
HWSTUB_SIZE = 12692

ENTRY_EXPECTED = (
    0x3C08B000, 0x35080008, 0x8D090000, 0x31290004, 0x1520000E,
    0x00000000, 0x3C08B000, 0x35081004, 0x2409FFFF,
)
ENTRY_REPLACEMENT = (
    0x3C1A0040, 0x375AFC04, 0x409A6000, 0x3C1A0080, 0x409A6800,
    0x3C1D8000, 0x37BD4000,
    0x080001FC, 0x00000000,  # stock IPL main at 0x800007f0
)
CHAIN_EXPECTED = (0x3C048000, 0x0C0002AE)
CHAIN_REPLACEMENT = (0x08000DC0, 0x00000000)  # decoder at 0x80003700


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ipl", type=Path)
    parser.add_argument("hwstub", type=Path)
    parser.add_argument("decoder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    ipl = args.ipl.read_bytes()
    hwstub = args.hwstub.read_bytes()
    decoder = args.decoder.read_bytes()
    if len(ipl) != 8192:
        parser.error(f"IPL must be 8192 bytes, got {len(ipl)}")
    if len(hwstub) != HWSTUB_SIZE:
        parser.error(f"hwstub must be {HWSTUB_SIZE} bytes, got {len(hwstub)}")

    compressed = lz4.block.compress(hwstub, mode="high_compression",
                                    compression=12, store_size=False)
    if COMPRESSED_OFFSET + len(compressed) > DECODER_OFFSET:
        parser.error("compressed hwstub overlaps the decoder")
    if DECODER_OFFSET + len(decoder) > STAGE_SIZE:
        parser.error("decoder exceeds the 16 KiB cache stage")

    image = bytearray(STAGE_SIZE)
    image[:len(ipl)] = ipl
    actual = struct.unpack_from(f"<{len(ENTRY_EXPECTED)}I", image, 0xA0)
    if actual != ENTRY_EXPECTED:
        parser.error(f"unexpected IPL entry instructions: {actual!r}")
    struct.pack_into(f"<{len(ENTRY_REPLACEMENT)}I", image, 0xA0,
                     *ENTRY_REPLACEMENT)
    actual = struct.unpack_from(f"<{len(CHAIN_EXPECTED)}I", image, 0x8B8)
    if actual != CHAIN_EXPECTED:
        parser.error(f"unexpected post-DDR instructions: {actual!r}")
    struct.pack_into(f"<{len(CHAIN_REPLACEMENT)}I", image, 0x8B8,
                     *CHAIN_REPLACEMENT)
    image[COMPRESSED_OFFSET:COMPRESSED_OFFSET + len(compressed)] = compressed
    image[DECODER_OFFSET:DECODER_OFFSET + len(decoder)] = decoder
    args.output.write_bytes(image)

    print(f"stage={len(image)} compressed={len(compressed)} decoder={len(decoder)}")
    print(f"sha256 {hashlib.sha256(image).hexdigest()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
