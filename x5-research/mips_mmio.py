#!/usr/bin/env python3
"""Find direct MMIO loads and stores in a raw little-endian MIPS32 image."""

from __future__ import annotations

import argparse
from pathlib import Path

from capstone import CS_ARCH_MIPS, CS_MODE_LITTLE_ENDIAN, CS_MODE_MIPS32, Cs
from capstone.mips import MIPS_OP_IMM, MIPS_OP_MEM, MIPS_OP_REG, MIPS_REG_ZERO

BASE = 0x80001000
LOADS = {"lb", "lbu", "lh", "lhu", "lw"}
STORES = {"sb", "sh", "sw"}


def signed16(value: int) -> int:
    value &= 0xFFFF
    return value - 0x10000 if value & 0x8000 else value


def parse_range(value: str) -> tuple[int, int]:
    parts = value.split(":", 1)
    start = int(parts[0], 0)
    end = int(parts[1], 0) if len(parts) == 2 else start
    if end < start:
        raise argparse.ArgumentTypeError("range end precedes start")
    return start, end


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("--range", dest="address_range", type=parse_range, default=(0xB0000000, 0xBFFFFFFF))
    parser.add_argument("--context", type=int, default=3)
    args = parser.parse_args()

    disassembler = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 | CS_MODE_LITTLE_ENDIAN)
    disassembler.detail = True
    disassembler.skipdata = True
    instructions = list(disassembler.disasm(args.image.read_bytes(), BASE))
    constants: dict[int, int] = {MIPS_REG_ZERO: 0}
    history = []

    for instruction in instructions:
        if instruction.id == 0:
            constants = {MIPS_REG_ZERO: 0}
            history.append(instruction)
            continue
        operands = instruction.operands
        match = None
        if instruction.mnemonic in LOADS | STORES and len(operands) == 2 and operands[1].type == MIPS_OP_MEM:
            memory = operands[1].mem
            if memory.base in constants:
                address = (constants[memory.base] + memory.disp) & 0xFFFFFFFF
                if args.address_range[0] <= address <= args.address_range[1]:
                    value = constants.get(operands[0].reg) if operands[0].type == MIPS_OP_REG else None
                    match = (address, value)

        if match:
            for old in history[-args.context :]:
                print(f"  {old.address:08x}: {old.mnemonic:8s} {old.op_str}")
            value_text = f" value={match[1]:#010x}" if match[1] is not None and instruction.mnemonic in STORES else ""
            print(f"> {instruction.address:08x}: {instruction.mnemonic:8s} {instruction.op_str}  ; {match[0]:#010x}{value_text}")
            print()

        destination = operands[0].reg if operands and operands[0].type == MIPS_OP_REG else None
        new_value = None
        if instruction.mnemonic == "lui" and len(operands) == 2 and operands[1].type == MIPS_OP_IMM:
            new_value = (operands[1].imm & 0xFFFF) << 16
        elif instruction.mnemonic in {"ori", "xori"} and len(operands) == 3:
            if operands[1].type == MIPS_OP_REG and operands[2].type == MIPS_OP_IMM and operands[1].reg in constants:
                operator = int.__or__ if instruction.mnemonic == "ori" else int.__xor__
                new_value = operator(constants[operands[1].reg], operands[2].imm & 0xFFFF) & 0xFFFFFFFF
        elif instruction.mnemonic in {"addiu", "addi"} and len(operands) == 3:
            if operands[1].type == MIPS_OP_REG and operands[2].type == MIPS_OP_IMM and operands[1].reg in constants:
                new_value = (constants[operands[1].reg] + signed16(operands[2].imm)) & 0xFFFFFFFF
        elif instruction.mnemonic == "move" and len(operands) == 2:
            if operands[1].type == MIPS_OP_REG and operands[1].reg in constants:
                new_value = constants[operands[1].reg]

        if destination is not None and destination != MIPS_REG_ZERO:
            if new_value is None:
                constants.pop(destination, None)
            else:
                constants[destination] = new_value

        history.append(instruction)
        if instruction.mnemonic in {"b", "bal", "beq", "beqz", "bne", "bnez", "j", "jal", "jalr", "jr"}:
            constants = {MIPS_REG_ZERO: 0}


if __name__ == "__main__":
    main()
