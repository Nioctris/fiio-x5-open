#!/usr/bin/env python3
"""Rebuild the 16 KiB stock-IPL/DDR/hwstub RAM-only stage."""

from __future__ import annotations

import argparse
import hashlib
import struct
from pathlib import Path

import lz4.block


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_IPL = ROOT / "x5-research" / "nand-dumps" / "ipl-decoded-8k-v2.bin"
DEFAULT_CHAIN = ROOT / "x5-research" / "ddr-chain" / "lz4-chain.bin"
DEFAULT_HWSTUB = ROOT / "utils" / "hwstub" / "stub" / "jz4760b" / "build" / "hwstub.bin"
EXPECTED_IPL_SHA256 = "fe8dd40aefcabeb0de5dd5d7bbda612a54280934f867b539e3c946b7d4c84686"
STAGE_SIZE = 0x4000
IPL_SIZE = 0x2000
ENTRY_OFFSET = 0xA0
COMPRESSED_OFFSET = 0x2000
CHAIN_OFFSET = 0x3700
STOCK_MAIN = 0x800007F0
CHAIN_ENTRY = 0x80003700


def jump_instruction(address: int) -> int:
    return 0x08000000 | ((address >> 2) & 0x03FFFFFF)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def build_stage(ipl: bytes, chain: bytes, hwstub: bytes) -> bytes:
    if len(ipl) != IPL_SIZE:
        raise ValueError(f"decoded IPL must be exactly {IPL_SIZE} bytes, got {len(ipl)}")
    if sha256(ipl) != EXPECTED_IPL_SHA256:
        raise ValueError("decoded IPL hash is not the captured X5 IPL used for this stage")

    compressed = lz4.block.compress(
        hwstub, mode="high_compression", compression=12, store_size=False
    )
    if COMPRESSED_OFFSET + len(compressed) > CHAIN_OFFSET:
        raise ValueError("compressed hwstub overlaps the chain loader")
    if CHAIN_OFFSET + len(chain) > STAGE_SIZE:
        raise ValueError("chain loader does not fit in the 16 KiB ROM limit")
    if lz4.block.decompress(compressed, uncompressed_size=len(hwstub)) != hwstub:
        raise ValueError("internal LZ4 round-trip failed")

    stage = bytearray(STAGE_SIZE)
    stage[:IPL_SIZE] = ipl

    # Enter the captured IPL's normal DDR path without the NAND flag prologue.
    entry_patch = struct.pack(
        "<9I",
        0x3C1A0040,  # lui k0, 0x40
        0x375AFC04,  # ori k0, k0, 0xfc04
        0x409A6000,  # mtc0 k0, Status
        0x3C1A0080,  # lui k0, 0x80
        0x409A6800,  # mtc0 k0, Cause
        0x3C1D8000,  # lui sp, 0x8000
        0x37BD4000,  # ori sp, sp, 0x4000
        jump_instruction(STOCK_MAIN),
        0,
    )
    stage[ENTRY_OFFSET:ENTRY_OFFSET + len(entry_patch)] = entry_patch

    # Replace the stock NAND continuation with the RAM-resident LZ4 chain.
    stage[0x8B8:0x8C0] = struct.pack("<II", jump_instruction(CHAIN_ENTRY), 0)
    stage[COMPRESSED_OFFSET:COMPRESSED_OFFSET + len(compressed)] = compressed
    stage[CHAIN_OFFSET:CHAIN_OFFSET + len(chain)] = chain
    return bytes(stage)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--ipl", type=Path, default=DEFAULT_IPL)
    parser.add_argument("--chain", type=Path, default=DEFAULT_CHAIN)
    parser.add_argument("--hwstub", type=Path, default=DEFAULT_HWSTUB)
    args = parser.parse_args()

    stage = build_stage(
        args.ipl.read_bytes(), args.chain.read_bytes(), args.hwstub.read_bytes()
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(stage)
    print(f"wrote {len(stage)} bytes to {args.output}")
    print(f"sha256 {sha256(stage)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
