#!/usr/bin/env python3
"""Executable host/source checks for the MCLK raw-clock preflight."""

import importlib.util
import sys
from pathlib import Path

sys.dont_write_bytecode = True


BASELINE_CPPCR1 = 0x480900C5
BASELINE_I2SCDR = 0xC000000E
BASELINE_I2SCR = 0x00000010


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
        "MCLK172 PREFLIGHT cppcr1=480900c5/480900c5 "
        "i2scdr=c000000e/c000000e i2scr=00000010/00000010 exact=1"
    )
    values, accepting = control.mclk172_parse_preflight(accepted)
    require(values == (BASELINE_CPPCR1, BASELINE_CPPCR1,
                       BASELINE_I2SCDR, BASELINE_I2SCDR,
                       BASELINE_I2SCR, BASELINE_I2SCR) and accepting,
            "exact v133 raw clock baseline was not accepted")

    rejected = (
        "MCLK172 PREFLIGHT cppcr1=480900c5/480900c5 "
        "i2scdr=c0000006/c0000006 i2scr=00001010/00001010 exact=0",
        "MCLK172 PREFLIGHT cppcr1=480900c4/480900c5 "
        "i2scdr=c000000e/c000000e i2scr=00000010/00000010 exact=1",
        "MCLK172 PREFLIGHT cppcr1=480900c5/480900c5 "
        "i2scdr=c000000e/c000000e i2scr=00000010/00000010 exact=0",
    )
    for response in rejected:
        _, accepting = control.mclk172_parse_preflight(response)
        require(not accepting, f"non-baseline preflight accepted: {response}")

    for response in (
        accepted + " trailing",
        "MCLK172 PREFLIGHT cppcr1=480900c5/480900c5",
        "MCLK172 PREFLIGHT cppcr1=-1/480900c5 "
        "i2scdr=c000000e/c000000e i2scr=00000010/00000010 exact=1",
    ):
        try:
            control.mclk172_parse_preflight(response)
        except RuntimeError:
            pass
        else:
            raise RuntimeError(f"malformed preflight accepted: {response}")

    debug = (source / "firmware/target/mips/ingenic_jz47xx/fiio_x5/"
             "debug-fiio_x5.c").read_text()
    branch = command_branch(
        debug,
        'else if (!strcmp(command, "mclk172-preflight"))',
        'else if (!strcmp(command, "mclk172-arm"))',
    )
    require(branch.count("REG_CPM_CPPCR1;") == 2 and
            branch.count("REG_CPM_I2SCDR;") == 2 and
            branch.count("REG_AIC_I2SCR;") == 2 and
            "udelay(100);" in branch,
            "preflight must make two separated read-only samples of all clocks")
    require("REG_CPM_CPPCR1 =" not in branch and
            "REG_CPM_I2SCDR =" not in branch and
            "REG_AIC_I2SCR =" not in branch,
            "preflight contains a clock or BCLK MMIO write")
    require(all(item in debug for item in (
                "MCLK172_BASELINE_CPPCR1 0x480900c5u",
                "MCLK172_BASELINE_I2SCDR 0xc000000eu",
                "MCLK172_BASELINE_I2SCR  0x00000010u",
                '"mclk172-preflight"')),
            "target preflight raw baseline contract drifted")

    print("MCLK172_PREFLIGHT_TESTS_OK")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
