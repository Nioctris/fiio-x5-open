#!/usr/bin/env python3
"""Verify a compiled BCLK172 candidate remains locked Serial-only Dev."""

import argparse
import re
import subprocess
from pathlib import Path


def require(value, message):
    if not value:
        raise RuntimeError(message)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=Path("."))
    parser.add_argument("--build-dir", type=Path, required=True)
    parser.add_argument("--objdump", default="mipsel-elf-objdump")
    parser.add_argument("--strings", default="mipsel-elf-strings")
    args = parser.parse_args()
    source = args.source.resolve()
    build = args.build_dir.resolve()
    usb_obj = build / "firmware/usb.o"
    serial_obj = build / "firmware/usbstack/usb_serial.o"
    debug_obj = build / "firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.o"
    diag_obj = build / "firmware/target/mips/ingenic_jz47xx/fiio_x5/pll172-diag-fiio-x5.o"
    require(all(path.is_file() for path in (usb_obj, serial_obj, debug_obj, diag_obj)),
            "compiled USB/Serial/monitor/diagnostic objects are missing")

    text = subprocess.check_output([args.objdump, "-dr", str(usb_obj)], text=True)
    start = text.index("<usb_configure_drivers.part.0>:")
    end = text.index("Disassembly of section", start + 1)
    function = text[start:end]
    instructions = []
    for line in function.splitlines():
        match = re.match(r"\s*([0-9a-f]+):\s+[0-9a-f]+\s+(.+)$", line)
        if match:
            instructions.append({"asm": match.group(2).strip(), "reloc": ""})
            continue
        reloc = re.search(r"R_MIPS_26\s+(\S+)", line)
        if reloc and instructions:
            instructions[-1]["reloc"] = reloc.group(1)

    registers = {"a0": None, "a1": None}

    def apply(asm):
        match = re.match(r"li\s+(a[01]),(0x[0-9a-f]+|-?\d+)$", asm)
        if match:
            registers[match.group(1)] = int(match.group(2), 0)
            return
        match = re.match(r"move\s+(a[01]),zero$", asm)
        if match:
            registers[match.group(1)] = 0

    calls = []
    for index, instruction in enumerate(instructions):
        apply(instruction["asm"])
        if instruction["reloc"] == "usb_core_enable_driver":
            require(index + 1 < len(instructions),
                    "USB driver call lacks delay slot")
            apply(instructions[index + 1]["asm"])
            calls.append((registers["a0"], registers["a1"]))

    # IDs from usb_core.h: MSC=0, Serial=1, Charging=2, Audio=3, HID=4.
    require(calls == [(0, 0), (4, 0), (3, 0), (1, 1), (2, 0)],
            f"compiled driver enable policy is not Serial-only: {calls}")
    require("li\tv0,2" in function or "li\tv0,0x2" in function or
            re.search(r"li\s+v0,2", function),
            "compiled startup does not force USB_MODE_DEBUG")

    config = (source / "firmware/export/config/fiiox5.h").read_text()
    usb_source = (source / "firmware/usb.c").read_text()
    debug_strings = subprocess.check_output([args.strings, str(debug_obj)], text=True)
    diag_text = subprocess.check_output([args.objdump, "-dr", str(diag_obj)], text=True)
    require(all(fragment in config for fragment in (
                "#define FIIO_X5_PLL172_BCLK_DIAGNOSTIC",
                "#define FIIO_X5_PLL172_DIAGNOSTIC",
                "#define FIIO_X5_USB_PID_DEV      0xa4aa",
                "#define USB_PRODUCT_ID FIIO_X5_USB_PID_DEV")) and
            "#define FIIO_X5_PLL172_MCLK_DIAGNOSTIC" not in config and
            "mode = USB_MODE_DEBUG;" in usb_source and
            "ERR bclk172-command-locked" in debug_strings and
            "commands: ping bclk172-preflight bclk172-arm bclk172-go "
            "bclk172-status bclk172-rec hwstub help" in debug_strings and
            "commands: ping lcd storage sector0" not in debug_strings and
            "mclk172-preflight" not in debug_strings,
            "compiled profile is not anchored to locked BCLK Dev PID 0525:a4aa")
    require(re.search(r"lui\s+\w+,0xb002", diag_text) and
            re.search(r"\bsw\s+\w+,48\(\w+\)", diag_text),
            "compiled BCLK candidate is missing the reviewed AIC I2SDIV store")
    print("BCLK_COMPILED_DEV_SERIAL_ONLY_OK")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
