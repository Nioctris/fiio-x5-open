#!/usr/bin/env python3
from __future__ import annotations

import struct
import sys
from pathlib import Path


def main() -> None:
    data = Path(sys.argv[1]).read_bytes()
    value = struct.unpack("<" + "I" * (len(data) // 4), data)
    print(
        f"magic={value[0]:08x} version={value[1]} "
        f"CLKGR0={value[2]:08x} MSCCDR={value[3]:08x}"
    )
    if value[1] >= 11:
        count = 11
    elif value[1] >= 10:
        count = 12
    elif value[1] >= 9:
        count = 8
    elif value[1] >= 8:
        count = 7
    elif value[1] >= 7:
        count = 4
    elif value[1] >= 4:
        count = 15
    elif value[1] >= 3:
        count = 12
    elif value[1] >= 2:
        count = 6
    else:
        count = 3
    for index in range(count):
        if value[1] >= 11 and index == 8:
            print("bit-bang CMD8/CMD55/ACMD41 control sequence:")
        elif value[1] >= 11 and index == 4:
            print("controller with internal CMD/DAT0-DAT3 pull-ups:")
        elif value[1] >= 11 and index == 0:
            print("controller with internal CMD/DAT0 pull-ups:")
        elif value[1] >= 10 and index == 8:
            print("full six-pin mux with stock double-reset/clock/start order:")
        elif value[1] >= 10 and index == 4:
            print("controller sequence with full PD20-PD25 mux:")
        elif value[1] >= 9 and index == 4:
            print("controller sequence with internal CMD/DAT0 pull-ups:")
        elif value[1] >= 8 and index == 4:
            print("bit-bang CMD8/CMD55/ACMD41 control sequence:")
        elif value[1] >= 7 and index == 0:
            print("controller-only CMD0/CMD8/CMD55/ACMD41 sequence:")
        elif value[1] >= 6 and index == 0:
            print("fresh CMD0/CMD8 OCR argument sweep:")
        elif value[1] < 6 and index == 3:
            print("sequential legacy IREG clear (stop + start):")
        elif value[1] < 6 and index == 6:
            print("Rockbox clear-all IREG (auto-start + start):")
        elif value[1] < 6 and index == 9:
            print("Rockbox clear-all IREG with delayed RES reads:")
        elif value[1] < 6 and index == 12:
            print("clear-all IREG with internal CMD/DAT pull-ups:")
        item = value[4 + index * 17:21 + index * 17]
        arg = f" arg={item[3]:08x}" if value[1] == 6 else ""
        print(
            f"CMD{item[0]} cmdat={item[1]:x}{arg} "
            f"init={item[2]}:{item[3]:08x}/{item[4]:04x} "
            f"run={item[5]} stat={item[6]:08x} ireg={item[7]:04x} "
            f"RES={item[8]:04x}/{item[9]:04x}/{item[10]:04x} "
            f"pin={item[11]:08x}"
        )
        print(
            f"  wire samples={item[12]} clk_edges={item[13]} "
            f"cmd_edges={item[14]} bits={item[15]:08x}{item[16]:08x}"
        )
    done_index = 4 + (15 if value[1] >= 4 else count) * 17
    print(f"done={value[done_index]:08x}")


if __name__ == "__main__":
    main()
