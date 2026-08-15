#!/usr/bin/env python3
"""Extract constant command/data writes from the stock X5 LCD routine."""

from __future__ import annotations

import argparse
from pathlib import Path

from capstone import CS_ARCH_MIPS, CS_MODE_LITTLE_ENDIAN, CS_MODE_MIPS32, Cs
from capstone.mips import MIPS_OP_IMM, MIPS_OP_REG

BASE = 0x80001000
LCD_DATA = 0x800226F0
LCD_COMMAND = 0x80022788


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("--start", type=lambda x: int(x, 0), default=0x800229DC)
    parser.add_argument("--end", type=lambda x: int(x, 0), default=0x800235F8)
    parser.add_argument("--raw", action="store_true", help="show individual byte writes")
    args = parser.parse_args()

    image = args.image.read_bytes()
    offset = args.start - BASE
    disassembler = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 | CS_MODE_LITTLE_ENDIAN)
    disassembler.detail = True
    instructions = list(
        disassembler.disasm(image[offset : offset + args.end - args.start], args.start)
    )

    a0 = None
    pending_call = None
    events: list[tuple[int, str, int | None]] = []
    for instruction in instructions:
        operands = instruction.operands
        if instruction.mnemonic in ("addiu", "ori") and len(operands) == 3:
            destination, source, immediate = operands
            if (
                destination.type == MIPS_OP_REG
                and instruction.reg_name(destination.reg) == "a0"
                and source.type == MIPS_OP_REG
                and instruction.reg_name(source.reg) == "zero"
                and immediate.type == MIPS_OP_IMM
            ):
                a0 = immediate.imm & 0xFFFFFFFF
        elif instruction.mnemonic == "move" and len(operands) == 2:
            destination, source = operands
            if (
                destination.type == MIPS_OP_REG
                and instruction.reg_name(destination.reg) == "a0"
                and source.type == MIPS_OP_REG
                and instruction.reg_name(source.reg) == "zero"
            ):
                a0 = 0

        if pending_call is not None:
            kind = "CMD" if pending_call == LCD_COMMAND else "DATA"
            events.append((instruction.address - 4, kind, None if a0 is None else a0 & 0xff))
            pending_call = None

        if instruction.mnemonic == "jal" and operands:
            target = operands[0].imm & 0xFFFFFFFF
            if target in (LCD_COMMAND, LCD_DATA):
                pending_call = target

    if args.raw:
        for address, kind, value in events:
            text = "?" if value is None else f"0x{value:02x}"
            print(f"{address:#010x} {kind:4s} {text}")
        return

    index = 0
    while index < len(events):
        group = events[index : index + 4]
        if len(group) == 4 and [event[1] for event in group] == ["CMD", "CMD", "DATA", "DATA"]:
            values = [event[2] for event in group]
            if all(value is not None for value in values):
                register = (values[0] << 8) | values[1]
                value = (values[2] << 8) | values[3]
                print(f"{group[0][0]:#010x} REG 0x{register:04x} = 0x{value:04x}")
                index += 4
                continue

        address, kind, value = events[index]
        text = "?" if value is None else f"0x{value:02x}"
        print(f"{address:#010x} {kind:4s} {text}")
        index += 1


if __name__ == "__main__":
    main()
