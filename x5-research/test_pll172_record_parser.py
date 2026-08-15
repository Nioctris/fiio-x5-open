#!/usr/bin/env python3
"""Executable parser and compiled record-only policy tests for v131."""

import argparse
import subprocess
import tempfile
from pathlib import Path


def require(value, message):
    if not value:
        raise RuntimeError(message)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=Path("."))
    parser.add_argument("--build-dir", type=Path)
    parser.add_argument("--cc", default="cc")
    parser.add_argument("--nm", default="mipsel-elf-nm")
    args = parser.parse_args()
    source = args.source.resolve()
    include_dir = source / "firmware/target/mips/ingenic_jz47xx/fiio_x5"

    harness = r'''
#include <stdio.h>
#include <string.h>
#include "pll172-record-parse.h"

struct test_case { const char *text; int valid; unsigned int off; unsigned int count; };
int main(void) {
    const struct test_case cases[] = {
        {"0 8", 1, 0, 8}, {"56 7", 1, 56, 7},
        {"1    2", 1, 1, 2}, {"4294967295 8", 1, 4294967295u, 8},
        {"0 0", 1, 0, 0}, {"", 0, 0, 0}, {" 0 8", 0, 0, 0},
        {"+0 8", 0, 0, 0}, {"-1 8", 0, 0, 0}, {"0", 0, 0, 0},
        {"0 8 ", 0, 0, 0}, {"0 8x", 0, 0, 0}, {"0\t8", 0, 0, 0},
        {"4294967296 8", 0, 0, 0}, {"0 4294967296", 0, 0, 0},
    };
    for (unsigned int i = 0; i < sizeof(cases) / sizeof(cases[0]); ++i) {
        unsigned int off = 0xdeadbeef, count = 0xdeadbeef;
        int valid = fiiox5_pll172_parse_record_args(cases[i].text, &off, &count);
        if (valid != cases[i].valid ||
            (valid && (off != cases[i].off || count != cases[i].count))) {
            fprintf(stderr, "case %u failed: %s valid=%d off=%u count=%u\n",
                    i, cases[i].text, valid, off, count);
            return 1;
        }
    }
    const struct test_case hex_cases[] = {
        {"0", 1, 0, 0}, {"deadBEEF", 1, 0xdeadbeefu, 0},
        {"FFFFFFFF", 1, 0xffffffffu, 0},
        {"", 0, 0, 0}, {"0x1", 0, 0, 0}, {" 1", 0, 0, 0},
        {"deadbeef ", 0, 0, 0}, {"1 ", 0, 0, 0},
        {"123456789", 0, 0, 0}, {"z", 0, 0, 0},
    };
    for (unsigned int i = 0; i < sizeof(hex_cases) / sizeof(hex_cases[0]); ++i) {
        unsigned long token = 0xdeadbeef;
        int valid = fiiox5_pll172_parse_hex_token(hex_cases[i].text, &token);
        if (valid != hex_cases[i].valid ||
            (valid && token != hex_cases[i].off)) {
            fprintf(stderr, "hex case %u failed: %s valid=%d token=%lx\\n",
                    i, hex_cases[i].text, valid, token);
            return 1;
        }
    }
    puts("PLL172_RECORD_PARSERS_C_OK");
    return 0;
}
'''
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        c_file = tmp / "test.c"
        exe = tmp / "test"
        c_file.write_text(harness)
        subprocess.run([args.cc, "-std=c99", "-Wall", "-Wextra", "-Werror",
                        "-I", str(include_dir), str(c_file), "-o", str(exe)],
                       check=True)
        output = subprocess.check_output([str(exe)], text=True)
        require("PLL172_RECORD_PARSERS_C_OK" in output,
                "compiled parser harness did not pass")

    debug = (include_dir / "debug-fiio_x5.c").read_text()
    config = (source / "firmware/export/config/fiiox5.h").read_text()
    diag = (include_dir / "pll172-diag-fiio-x5.c").read_text()
    host = (source / "x5-research/x5-control.py").read_text()
    require(("fiiox5_pll172_parse_record_args(command + 11" in debug or
             "fiiox5_pll172_parse_record_args(command + 12" in debug or
             "fiiox5_pll172_parse_record_args(command + 13" in debug or
             "fiiox5_pll172_parse_record_args(command + 14" in debug) and
            'sscanf(command + 11, "%u %u%c"' not in debug and
            'sscanf(command + 12, "%u %u%c"' not in debug and
            'sscanf(command + 13, "%u %u%c"' not in debug and
            'sscanf(command + 14, "%u %u%c"' not in debug,
            "target record command does not use the strict parser")
    record_only = "#define FIIO_X5_PLL172_RECORD_ONLY" in config
    mclk_only = "#define FIIO_X5_PLL172_MCLK_DIAGNOSTIC" in config
    bclk_only = "#define FIIO_X5_PLL172_BCLK_DIAGNOSTIC" in config
    oss24_only = "#define FIIO_X5_PLL172_OSS24_DIAGNOSTIC" in config
    bclk_on_only = "#define FIIO_X5_PLL172_BCLK_ON_DIAGNOSTIC" in config
    if bclk_on_only:
        require("fiiox5_pll172_parse_hex_token(command + 13, &token)" in debug and
                'sscanf(command + 13, "%lx%c"' not in debug,
                "BCLKON241 GO command does not use the strict hex parser")
    require("#define FIIO_X5_PLL172_DIAGNOSTIC" in config,
            "strict parser is not attached to the PLL172 protocol")
    if record_only:
        require("fiiox5_pll172_diag_record_selftest" in diag and
                '"pll172-selftest"' in host,
                "v131 record-only self-test is not hard-gated end to end")

    if args.build_dir:
        elf = args.build_dir.resolve() / "rockbox.elf"
        require(elf.is_file(), "PLL172 ELF is missing")
        symbols = subprocess.check_output([args.nm, str(elf)], text=True)
        hardware = (("pll172_worker", "pll172_wait_lock",
                     "pll172_state_matches", "pll172_fail_silent") if
                    (mclk_only or bclk_only or oss24_only or bclk_on_only) else
                    ("pll172_worker", "pll172_wait_lock",
                     "pll172_restore_modified_state", "pll172_fail_silent"))
        if record_only:
            require("fiiox5_pll172_diag_record_selftest" in symbols,
                    "compiled self-test entry is missing")
            for forbidden in hardware:
                require(forbidden not in symbols,
                        f"record-only ELF retained hardware path: {forbidden}")
        else:
            for required in hardware:
                require(required in symbols,
                        f"full diagnostic ELF is missing: {required}")

    print("PLL172_RECORD_PARSER_TESTS_OK")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
