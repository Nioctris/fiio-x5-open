#!/usr/bin/env python3
"""Executable host/source checks for the stopped-BCLK OSS24 preflight."""

import importlib.util
import sys
from pathlib import Path

sys.dont_write_bytecode = True

BASELINE = (0x480900C5, 0xC000000E, 0x10, 3, 0x010C4000)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def load_control(source):
    path = source / "x5-research/x5-control.py"
    spec = importlib.util.spec_from_file_location("x5_control", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def branch(text, start, end):
    first = text.index(start)
    return text[first:text.index(end, first)]


def main():
    source = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    control = load_control(source)
    accepted = (
        "OSS24172 PREFLIGHT cppcr1=480900c5/480900c5 "
        "i2scdr=c000000e/c000000e i2scr=00000010/00000010 "
        "i2sdiv=00000003/00000003 aiccr=010c4000/010c4000 "
        "txfifo=0/0 exact=1"
    )
    values, txfifo, accepting = control.oss24172_parse_preflight(accepted)
    require(values == (BASELINE[0], BASELINE[0], BASELINE[1], BASELINE[1],
                       BASELINE[2], BASELINE[2], BASELINE[3], BASELINE[3],
                       BASELINE[4], BASELINE[4]) and txfifo == (0, 0) and accepting,
            "exact five-register/empty-FIFO baseline was not accepted")

    for response in (
        accepted.replace("010c4000/010c4000", "01240000/010c4000"),
        accepted.replace("txfifo=0/0", "txfifo=1/0"),
        accepted.replace("exact=1", "exact=0"),
        accepted + " trailing",
        "OSS24172 PREFLIGHT cppcr1=480900c5/480900c5",
    ):
        try:
            _, _, good = control.oss24172_parse_preflight(response)
        except RuntimeError:
            continue
        require(not good, f"invalid OSS24 preflight accepted: {response}")

    debug = (source / "firmware/target/mips/ingenic_jz47xx/fiio_x5/"
             "debug-fiio_x5.c").read_text()
    sample = branch(debug,
                    'else if (!strcmp(command, "oss24172-preflight"))',
                    'else if (!strcmp(command, "oss24172-arm"))')
    require(all(sample.count(item) == 2 for item in (
                "REG_CPM_CPPCR1;", "REG_CPM_I2SCDR;", "REG_AIC_I2SCR;",
                "REG_AIC_I2SDIV;", "REG_AIC_CR;", "__aic_get_transmit_resident();")) and
            "udelay(100);" in sample,
            "preflight must make two separated raw OSS24/FIFO samples")
    require(not any(item in sample for item in (
                "REG_CPM_CPPCR1 =", "REG_CPM_I2SCDR =", "REG_AIC_I2SCR =",
                "REG_AIC_I2SDIV =", "REG_AIC_CR =", "AIC_DR")),
            "OSS24 preflight contains an MMIO/FIFO write")
    require(all(item in debug for item in (
                "OSS24172_BASELINE_CPPCR1 0x480900c5u",
                "OSS24172_BASELINE_I2SCDR 0xc000000eu",
                "OSS24172_BASELINE_I2SCR  0x00000010u",
                "OSS24172_BASELINE_I2SDIV 0x00000003u",
                "OSS24172_BASELINE_AIC_CR 0x010c4000u",
                '"oss24172-preflight"')),
            "target OSS24 preflight contract drifted")
    print("OSS24172_PREFLIGHT_TESTS_OK")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
