#!/usr/bin/env python3
"""Verify compiled v139 remains Serial-only Dev and exposes only OSS24172."""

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
    instructions = []
    for line in function.splitlines():
        match = re.match(r"\s*([0-9a-f]+):\s+[0-9a-f]+\s+(.+)$", line)
        if match:
            instructions.append({"asm": match.group(2).strip(), "reloc": ""})
        else:
            reloc = re.search(r"R_MIPS_26\s+(\S+)", line)
            if reloc and instructions:
                instructions[-1]["reloc"] = reloc.group(1)
    regs = {"a0": None, "a1": None}
    calls = []
    for index, item in enumerate(instructions):
        match = re.match(r"li\s+(a[01]),(0x[0-9a-f]+|-?\d+)$", item["asm"])
        if match:
            regs[match.group(1)] = int(match.group(2), 0)
        elif re.match(r"move\s+(a[01]),zero$", item["asm"]):
            regs[item["asm"].split()[1].split(",")[0]] = 0
        if item["reloc"] == "usb_core_enable_driver":
            if index + 1 < len(instructions):
                delay = instructions[index + 1]["asm"]
                match = re.match(r"li\s+(a[01]),(0x[0-9a-f]+|-?\d+)$", delay)
                if match:
                    regs[match.group(1)] = int(match.group(2), 0)
                elif re.match(r"move\s+(a[01]),zero$", delay):
                    regs[delay.split()[1].split(",")[0]] = 0
            calls.append((regs["a0"], regs["a1"]))
    return function, calls


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=Path("."))
    parser.add_argument("--build-dir", type=Path, required=True)
    parser.add_argument("--objdump", default="mipsel-elf-objdump")
    parser.add_argument("--strings", default="mipsel-elf-strings")
    args = parser.parse_args()
    source = args.source.resolve()
    build = args.build_dir.resolve()
    usb = build / "firmware/usb.o"
    serial = build / "firmware/usbstack/usb_serial.o"
    debug = build / "firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.o"
    diag = build / "firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.o"
    require(all(path.is_file() for path in (usb, serial, debug, diag)),
            "compiled USB/Serial/monitor/diagnostic objects are missing")
    function, calls = driver_calls(args.objdump, usb)
    require(calls == [(0, 0), (4, 0), (3, 0), (1, 1), (2, 0)] and
            re.search(r"li\s+v0,(?:2|0x2)", function),
            f"compiled driver policy is not Serial-only Dev: {calls}")
    config = (source / "firmware/export/config/fiiox5.h").read_text()
    usb_source = (source / "firmware/usb.c").read_text()
    debug_strings = subprocess.check_output([args.strings, str(debug)], text=True)
    diag_text = subprocess.check_output([args.objdump, "-dr", str(diag)], text=True)
    require(all(item in config for item in (
                "#define FIIO_X5_PLL172_OSS24_DIAGNOSTIC",
                "#define FIIO_X5_PLL172_DIAGNOSTIC",
                "#define FIIO_X5_USB_PID_DEV      0xa4aa",
                "#define USB_PRODUCT_ID FIIO_X5_USB_PID_DEV")) and
            "#define FIIO_X5_PLL172_BCLK_DIAGNOSTIC" not in config and
            "mode = USB_MODE_DEBUG;" in usb_source and
            "ERR oss24172-command-locked" in debug_strings and
            "commands: ping oss24172-preflight oss24172-arm oss24172-go "
            "oss24172-status oss24172-rec hwstub help" in debug_strings and
            "bclk172-preflight" not in debug_strings and
            "commands: ping lcd storage sector0" not in debug_strings,
            "compiled profile is not locked OSS24172 Dev PID 0525:a4aa")
    require(re.search(r"lui\s+\w+,0xb002", diag_text) and
            re.search(r"\bsw\s+\w+,4\(\w+\)", diag_text),
            "compiled OSS24172 candidate is missing reviewed AIC_CR write path")
    print("OSS24172_COMPILED_DEV_SERIAL_ONLY_OK")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
