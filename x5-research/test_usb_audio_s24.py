#!/usr/bin/env python3
"""Compile and execute the exact packed S24_LE expansion used by firmware."""

import argparse
import subprocess
import tempfile
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=Path("."))
    parser.add_argument("--cc", default="cc")
    args = parser.parse_args()
    include = args.source.resolve() / "firmware/usbstack"
    program = r'''
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include "usb_audio_s24.h"

int main(void)
{
    static const unsigned char input[] = {
        0x00,0x00,0x00, 0x01,0x00,0x00,
        0xff,0xff,0x7f, 0x00,0x00,0x80,
        0xff,0xff,0xff, 0x23,0x01,0x00,
        0xdc,0xfe,0xff,
    };
    static const uint32_t expected[] = {
        0x000000, 0x000001, 0x7fffff, 0x800000,
        0xffffff, 0x000123, 0xfffedc,
    };
    uint32_t output[7] = {0};
    assert(usb_audio_s24le_expand(input, sizeof(input), output) == 7);
    for (unsigned i = 0; i < 7; ++i)
        assert(output[i] == expected[i]);
    puts("USB_AUDIO_S24_TESTS_OK");
    return 0;
}
'''
    with tempfile.TemporaryDirectory() as directory:
        directory = Path(directory)
        c_file = directory / "test.c"
        binary = directory / "test"
        c_file.write_text(program)
        subprocess.check_call([
            args.cc, "-std=c99", "-Wall", "-Wextra", "-Werror",
            "-I", str(include), str(c_file), "-o", str(binary),
        ])
        output = subprocess.check_output([str(binary)], text=True)
    if output.strip() != "USB_AUDIO_S24_TESTS_OK":
        raise RuntimeError(f"unexpected test output: {output!r}")
    print(output, end="")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
