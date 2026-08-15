#!/usr/bin/env python3
"""Find simple MIPS32 references to strings or virtual addresses in a raw image."""

from __future__ import annotations

import argparse
from pathlib import Path

from capstone import CS_ARCH_MIPS, CS_MODE_LITTLE_ENDIAN, CS_MODE_MIPS32, Cs
from capstone.mips import MIPS_OP_IMM, MIPS_OP_REG

BASE = 0x80001000


def sign_extend_16(value: int) -> int:
    return value - 0x10000 if value & 0x8000 else value


def resolve_target(data: bytes, query: str) -> tuple[int, str]:
    if query.lower().startswith("0x"):
        address = int(query, 16)
        return address, f"address {address:#010x}"
    needle = query.encode("ascii")
    offset = data.find(needle)
    if offset < 0:
        raise ValueError(f"string not found: {query!r}")
    return BASE + offset, f"{query!r} at {BASE + offset:#010x}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("query", help="ASCII string or virtual address such as 0xb0000000")
    parser.add_argument("--window", type=int, default=5)
    args = parser.parse_args()

    data = args.image.read_bytes()
    target, description = resolve_target(data, args.query)
    disassembler = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 | CS_MODE_LITTLE_ENDIAN)
    disassembler.detail = True
    disassembler.skipdata = True
    instructions = list(disassembler.disasm(data, BASE))
    print(description)

    matches: set[int] = set()
    for index, instruction in enumerate(instructions):
        if instruction.mnemonic != "lui" or len(instruction.operands) != 2:
            continue
        destination, immediate = instruction.operands
        if destination.type != MIPS_OP_REG or immediate.type != MIPS_OP_IMM:
            continue
        upper = (immediate.imm & 0xFFFF) << 16
        for later_index in range(index + 1, min(index + args.window + 1, len(instructions))):
            later = instructions[later_index]
            if later.mnemonic not in ("addiu", "ori") or len(later.operands) != 3:
                continue
            out_reg, in_reg, low = later.operands
            if (
                out_reg.type != MIPS_OP_REG
                or in_reg.type != MIPS_OP_REG
                or low.type != MIPS_OP_IMM
                or in_reg.reg != destination.reg
            ):
                continue
            low_value = low.imm & 0xFFFF
            value = upper | low_value
            if later.mnemonic == "addiu":
                value = (upper + sign_extend_16(low_value)) & 0xFFFFFFFF
            if value == target:
                matches.add(index)

    if not matches:
        print("no simple lui/addiu or lui/ori references found")
        return
    for index in sorted(matches):
        start = max(0, index - 8)
        end = min(len(instructions), index + args.window + 5)
        print()
        for instruction in instructions[start:end]:
            marker = ">" if instruction.address == instructions[index].address else " "
            print(f"{marker} {instruction.address:08x}: {instruction.mnemonic:8s} {instruction.op_str}")


if __name__ == "__main__":
    main()
