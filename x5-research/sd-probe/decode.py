#!/usr/bin/env python3
from __future__ import annotations

import struct
import sys
from pathlib import Path


def words(data: bytes) -> tuple[int, ...]:
    return struct.unpack("<" + "I" * (len(data) // 4), data)


def show_bus(name: str, values: tuple[int, ...]) -> None:
    print(
        f"{name} id={values[0]:08x} pre={values[1]:08x} "
        f"external={values[2]:08x} gpio={values[3]:08x} warm={values[4]:08x} "
        f"cmd0={values[5]:08x} drive8={values[6]:08x} "
        f"release={values[7]:08x} end={values[8]:08x}"
    )
    print(
        f"  bits={values[9]} waited={values[10]} transitions={values[11]} "
        f"response={values[12]:08x}{values[13]:08x}"
    )
    print("  CMD samples:", " ".join(f"{v:08x}" for v in values[14:18]))
    print("  D0  samples:", " ".join(f"{v:08x}" for v in values[18:22]))


def main() -> None:
    data = Path(sys.argv[1]).read_bytes()
    value = words(data)
    print(
        f"magic={value[0]:08x} version={value[1]} "
        f"PB={value[2]:08x} PF={value[3]:08x}"
    )
    show_bus("PD/MSC1", value[4:26])
    show_bus("PE/MSC0", value[26:48])
    print(f"done={value[48]:08x}")


if __name__ == "__main__":
    main()
