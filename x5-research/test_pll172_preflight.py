#!/usr/bin/env python3
"""Executable checks for v133's read-only exact CPPCR1 preflight."""

import argparse
import importlib.util
import struct
import subprocess
import sys

sys.dont_write_bytecode = True
from pathlib import Path


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def load_control(source):
    path = source / "x5-research/x5-control.py"
    spec = importlib.util.spec_from_file_location("x5_control", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", nargs="?", default=".", type=Path)
    args = parser.parse_args()
    source = args.source.resolve()
    if "#define FIIO_X5_PLL172_MCLK_DIAGNOSTIC" in (
            source / "firmware/export/config/fiiox5.h").read_text():
        output = subprocess.check_output(
            [sys.executable, str(source / "x5-research/test_mclk172_preflight.py"),
             str(source)], text=True)
        require("MCLK172_PREFLIGHT_TESTS_OK" in output,
                "v134 MCLK preflight contract failed")
        print("PLL172_PREFLIGHT_TESTS_OK")
        return
    control = load_control(source)

    for text in (
        "PLL172 PREFLIGHT first=480900c5 second=480900c5 exact=1",
        "PLL172 PREFLIGHT first=480900C5 second=480900C5 exact=1\r\n",
    ):
        first, second, accepting = control.pll172_parse_preflight(text)
        require((first, second) == (0x480900C5, 0x480900C5) and accepting,
                "exact v130 baseline was not accepted")

    for text in (
        "PLL172 PREFLIGHT first=48090006 second=48090006 exact=0",
        "PLL172 PREFLIGHT first=480900c5 second=480900c5 exact=0",
        "PLL172 PREFLIGHT first=480900c5 second=480900c4 exact=1",
    ):
        _, _, accepting = control.pll172_parse_preflight(text)
        require(not accepting, f"non-baseline preflight accepted: {text}")

    for text in (
        "PLL172 PREFLIGHT first=480900c5 second=480900c5 exact=1 trailing",
        "PLL172 PREFLIGHT first=480900c5 second=480900c5",
        "PLL172 PREFLIGHT first=-1 second=480900c5 exact=1",
    ):
        try:
            control.pll172_parse_preflight(text)
        except RuntimeError:
            pass
        else:
            raise RuntimeError(f"malformed preflight accepted: {text}")

    target = (source / "firmware/target/mips/ingenic_jz47xx/fiio_x5/"
              "debug-fiio_x5.c").read_text()
    start = target.index('else if (!strcmp(command, "pll172-preflight"))')
    end = target.index('#ifdef FIIO_X5_PLL172_RECORD_ONLY', start)
    branch = target[start:end]
    require(branch.count("REG_CPM_CPPCR1;") == 2,
            "target preflight must contain exactly two CPPCR1 reads")
    require("REG_CPM_CPPCR1 =" not in branch and "udelay(100);" in branch,
            "target preflight is not a read-only separated sample")
    require("PLL172_BASELINE_CPPCR1 0x480900c5u" in target,
            "target exact v130 baseline constant drifted")

    retained = source / "x5-research/v130-pll172-live/pll172-record-post-recovery.bin"
    require(retained.is_file(), "v130 retained baseline record is missing")
    raw = retained.read_bytes()
    require(len(raw) == 63 * 4, "v130 retained record length drifted")
    words = list(struct.unpack("<63I", raw))
    accepting, reason = control.pll172_acceptance(words, words[41])
    require(accepting, f"exact v130 record rejected: {reason}")
    words[14] ^= 1
    accepting, _ = control.pll172_acceptance(words, words[41])
    require(not accepting, "terminal acceptance ignored raw baseline drift")

    print("PLL172_PREFLIGHT_TESTS_OK")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
