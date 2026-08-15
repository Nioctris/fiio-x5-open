#!/usr/bin/env python3
"""Executable host/source checks for the BCLK-divider raw preflight."""

import importlib.util
import sys
from pathlib import Path

sys.dont_write_bytecode = True

BASELINE_CPPCR1 = 0x480900C5
BASELINE_I2SCDR = 0xC000000E
BASELINE_I2SCR = 0x00000010
BASELINE_I2SDIV = 0x00000003


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def load_control(source):
    path = source / "x5-research/x5-control.py"
    spec = importlib.util.spec_from_file_location("x5_control", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def command_branch(text, marker, end_marker):
    start = text.index(marker)
    end = text.index(end_marker, start)
    return text[start:end]


def main():
    source = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    control = load_control(source)

    accepted = (
        "BCLK172 PREFLIGHT cppcr1=480900c5/480900c5 "
        "i2scdr=c000000e/c000000e i2scr=00000010/00000010 "
        "i2sdiv=00000003/00000003 exact=1"
    )
    values, accepting = control.bclk172_parse_preflight(accepted)
    require(values == (BASELINE_CPPCR1, BASELINE_CPPCR1,
                       BASELINE_I2SCDR, BASELINE_I2SCDR,
                       BASELINE_I2SCR, BASELINE_I2SCR,
                       BASELINE_I2SDIV, BASELINE_I2SDIV) and accepting,
            "exact four-register BCLK baseline was not accepted")

    rejected = (
        "BCLK172 PREFLIGHT cppcr1=480900c5/480900c5 "
        "i2scdr=c000000e/c000000e i2scr=00000010/00000010 "
        "i2sdiv=00000001/00000003 exact=0",
        "BCLK172 PREFLIGHT cppcr1=480900c4/480900c5 "
        "i2scdr=c000000e/c000000e i2scr=00000010/00000010 "
        "i2sdiv=00000003/00000003 exact=1",
        "BCLK172 PREFLIGHT cppcr1=480900c5/480900c5 "
        "i2scdr=c000000e/c000000e i2scr=00000010/00000010 "
        "i2sdiv=00000003/00000003 exact=0",
    )
    for response in rejected:
        _, accepting = control.bclk172_parse_preflight(response)
        require(not accepting, f"non-baseline preflight accepted: {response}")

    for response in (
        accepted + " trailing",
        "BCLK172 PREFLIGHT cppcr1=480900c5/480900c5",
        "BCLK172 PREFLIGHT cppcr1=-1/480900c5 "
        "i2scdr=c000000e/c000000e i2scr=00000010/00000010 "
        "i2sdiv=00000003/00000003 exact=1",
    ):
        try:
            control.bclk172_parse_preflight(response)
        except RuntimeError:
            pass
        else:
            raise RuntimeError(f"malformed preflight accepted: {response}")

    debug = (source / "firmware/target/mips/ingenic_jz47xx/fiio_x5/"
             "debug-fiio_x5.c").read_text()
    branch = command_branch(
        debug,
        'else if (!strcmp(command, "bclk172-preflight"))',
        'else if (!strcmp(command, "bclk172-arm"))',
    )
    require(branch.count("REG_CPM_CPPCR1;") == 2 and
            branch.count("REG_CPM_I2SCDR;") == 2 and
            branch.count("REG_AIC_I2SCR;") == 2 and
            branch.count("REG_AIC_I2SDIV;") == 2 and
            "udelay(100);" in branch,
            "preflight must make two separated read-only samples of all clocks")
    require(all(item not in branch for item in (
                "REG_CPM_CPPCR1 =", "REG_CPM_I2SCDR =",
                "REG_AIC_I2SCR =", "REG_AIC_I2SDIV =")),
            "preflight contains a clock/divider MMIO write")
    require(all(item in debug for item in (
                "BCLK172_BASELINE_CPPCR1 0x480900c5u",
                "BCLK172_BASELINE_I2SCDR 0xc000000eu",
                "BCLK172_BASELINE_I2SCR  0x00000010u",
                "BCLK172_BASELINE_I2SDIV 0x00000003u",
                '"bclk172-preflight"')),
            "target preflight four-register contract drifted")

    print("BCLK172_PREFLIGHT_TESTS_OK")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
