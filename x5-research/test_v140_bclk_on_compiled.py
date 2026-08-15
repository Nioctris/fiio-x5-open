#!/usr/bin/env python3
"""Verify compiled v140 remains Serial-only Dev and exposes only BCLKON241."""

import argparse
import re
import subprocess
from pathlib import Path


def require(value, message):
    if not value:
        raise RuntimeError(message)


def driver_calls(objdump, obj):
    text = subprocess.check_output([objdump, "-dr", str(obj)], text=True)
    start = text.index("<usb_configure_drivers.part.0>:")
    end = text.index("Disassembly of section", start + 1)
    function = text[start:end]
    instructions, regs, calls = [], {"a0": None, "a1": None}, []
    for line in function.splitlines():
        match = re.match(r"\s*([0-9a-f]+):\s+[0-9a-f]+\s+(.+)$", line)
        if match:
            instructions.append({"asm": match.group(2).strip(), "reloc": ""})
        else:
            reloc = re.search(r"R_MIPS_26\s+(\S+)", line)
            if reloc and instructions:
                instructions[-1]["reloc"] = reloc.group(1)
    for index, item in enumerate(instructions):
        match = re.match(r"li\s+(a[01]),(0x[0-9a-f]+|-?\d+)$", item["asm"])
        if match:
            regs[match.group(1)] = int(match.group(2), 0)
        elif re.match(r"move\s+(a[01]),zero$", item["asm"]):
            regs[item["asm"].split()[1].split(",")[0]] = 0
        if item["reloc"] == "usb_core_enable_driver":
            if index + 1 < len(instructions):
                delayed = instructions[index + 1]["asm"]
                match = re.match(r"li\s+(a[01]),(0x[0-9a-f]+|-?\d+)$", delayed)
                if match:
                    regs[match.group(1)] = int(match.group(2), 0)
                elif re.match(r"move\s+(a[01]),zero$", delayed):
                    regs[delayed.split()[1].split(",")[0]] = 0
            calls.append((regs["a0"], regs["a1"]))
    return function, calls


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=Path("."))
    parser.add_argument("--build-dir", type=Path, required=True)
    parser.add_argument("--objdump", default="mipsel-elf-objdump")
    parser.add_argument("--strings", default="mipsel-elf-strings")
    args = parser.parse_args()
    source, build = args.source.resolve(), args.build_dir.resolve()
    usb = build / "firmware/usb.o"
    debug = build / "firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.o"
    diag = build / "firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.o"
    require(all(path.is_file() for path in (usb, debug, diag)),
            "compiled USB/monitor/diagnostic objects are missing")
    function, calls = driver_calls(args.objdump, usb)
    require(calls == [(0, 0), (4, 0), (3, 0), (1, 1), (2, 0)] and
            re.search(r"li\s+v0,(?:2|0x2)", function),
            f"compiled driver policy is not Serial-only Dev: {calls}")
    config = (source / "firmware/export/config/fiiox5.h").read_text()
    strings = subprocess.check_output([args.strings, str(debug)], text=True)
    dis = subprocess.check_output([args.objdump, "-dr", str(diag)], text=True)
    require(all(item in config for item in (
                "#define FIIO_X5_PLL172_BCLK_ON_DIAGNOSTIC",
                "#define FIIO_X5_PLL172_DIAGNOSTIC",
                "#define FIIO_X5_USB_PID_DEV      0xa4aa",
                "#define USB_PRODUCT_ID FIIO_X5_USB_PID_DEV")) and
            "#define FIIO_X5_PLL172_OSS24_DIAGNOSTIC" not in config and
            "ERR bclkon241-command-locked" in strings and
            "commands: ping bclkon241-preflight bclkon241-arm bclkon241-go "
            "bclkon241-status bclkon241-rec hwstub help" in strings and
            "oss24172-preflight" not in strings,
            "compiled profile is not locked BCLKON241 Dev PID 0525:a4aa")
    require(re.search(r"\blui\s+\w+,0xb002", dis) and
            re.search(r"\bsw\s+\w+,8\(\w+\)", dis) and
            "bclkon241" in subprocess.check_output([args.strings, str(diag)], text=True),
            "compiled BCLKON241 candidate is missing reviewed I2SCR write path")
    print("BCLKON241_COMPILED_DEV_SERIAL_ONLY_OK")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
