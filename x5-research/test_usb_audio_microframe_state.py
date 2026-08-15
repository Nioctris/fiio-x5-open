#!/usr/bin/env python3
"""Compile and execute the exact pure HS packet grouping state machine."""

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
#include <stdbool.h>
#include <stdio.h>
#include "usb_audio_microframe.h"

static enum usb_audio_microframe_event packet(
    struct usb_audio_microframe_state *s, unsigned length,
    unsigned capacity, bool valid, unsigned *bytes)
{
    bool accepted = usb_audio_microframe_note_packet(
        s, valid ? length : 0, capacity, valid);
    assert(accepted == valid);
    return usb_audio_microframe_finish_packet(s, bytes);
}

int main(void)
{
    struct usb_audio_microframe_state s;
    unsigned bytes;
    enum usb_audio_microframe_event e;

    usb_audio_microframe_reset(&s);
    assert(s.bytes == 0 && s.packets == 0 && !s.invalid);

    /* Seven completions never commit; the eighth commits exactly 1 ms. */
    for (unsigned i = 0; i < 7; ++i)
        assert(packet(&s, 48, 416, true, &bytes) ==
               USB_AUDIO_MICROFRAME_NONE);
    e = packet(&s, 48, 416, true, &bytes);
    assert(e == USB_AUDIO_MICROFRAME_COMMIT && bytes == 384);
    assert(s.bytes == 0 && s.packets == 0 && !s.invalid);

    /* Fractional-rate packet sizes still form one ordered eight-packet group. */
    for (unsigned i = 0; i < 7; ++i)
        assert(packet(&s, 44, 416, true, &bytes) ==
               USB_AUDIO_MICROFRAME_NONE);
    e = packet(&s, 48, 416, true, &bytes);
    assert(e == USB_AUDIO_MICROFRAME_COMMIT && bytes == 356);

    /* One malformed completion poisons only its current eight-packet group. */
    for (unsigned i = 0; i < 3; ++i)
        assert(packet(&s, 48, 416, true, &bytes) ==
               USB_AUDIO_MICROFRAME_NONE);
    assert(packet(&s, 0, 416, false, &bytes) ==
           USB_AUDIO_MICROFRAME_NONE);
    for (unsigned i = 0; i < 3; ++i)
        assert(packet(&s, 48, 416, true, &bytes) ==
               USB_AUDIO_MICROFRAME_NONE);
    e = packet(&s, 48, 416, true, &bytes);
    assert(e == USB_AUDIO_MICROFRAME_DROP_INVALID && bytes == 336);
    assert(s.bytes == 0 && s.packets == 0 && !s.invalid);

    /* Maximum legal 96-kHz tolerance occupies the exact 416-byte capacity. */
    for (unsigned i = 0; i < 7; ++i)
        assert(packet(&s, 52, 416, true, &bytes) ==
               USB_AUDIO_MICROFRAME_NONE);
    e = packet(&s, 52, 416, true, &bytes);
    assert(e == USB_AUDIO_MICROFRAME_COMMIT && bytes == 416);

    /* Live v124 saw completion-time frame labels split as 7/9. There is no
     * frame-label input now: sixteen ordered completions always commit 8+8. */
    for (unsigned group = 0; group < 2; ++group)
    {
        for (unsigned i = 0; i < 7; ++i)
            assert(packet(&s, 48, 416, true, &bytes) ==
                   USB_AUDIO_MICROFRAME_NONE);
        e = packet(&s, 48, 416, true, &bytes);
        assert(e == USB_AUDIO_MICROFRAME_COMMIT && bytes == 384);
    }

    /* v128 packed S24_LE/192: nominal 144-byte packets total 1152 B/ms. */
    usb_audio_microframe_reset(&s);
    for (unsigned i = 0; i < 7; ++i)
        assert(packet(&s, 144, 1200, true, &bytes) ==
               USB_AUDIO_MICROFRAME_NONE);
    e = packet(&s, 144, 1200, true, &bytes);
    assert(e == USB_AUDIO_MICROFRAME_COMMIT && bytes == 1152);

    /* One stereo-frame tolerance: eight 150-byte packets fill 1200 exactly. */
    for (unsigned i = 0; i < 7; ++i)
        assert(packet(&s, 150, 1200, true, &bytes) ==
               USB_AUDIO_MICROFRAME_NONE);
    e = packet(&s, 150, 1200, true, &bytes);
    assert(e == USB_AUDIO_MICROFRAME_COMMIT && bytes == 1200);

    /* Legal 138/144-byte variation remains bounded and sample-aligned. */
    for (unsigned i = 0; i < 7; ++i)
        assert(packet(&s, 138, 1200, true, &bytes) ==
               USB_AUDIO_MICROFRAME_NONE);
    e = packet(&s, 144, 1200, true, &bytes);
    assert(e == USB_AUDIO_MICROFRAME_COMMIT && bytes == 1110);

    /* Capacity overflow poisons only the current eight-completion group. */
    for (unsigned i = 0; i < 7; ++i)
        assert(packet(&s, 150, 1200, true, &bytes) ==
               USB_AUDIO_MICROFRAME_NONE);
    assert(!usb_audio_microframe_note_packet(&s, 156, 1200, true));
    e = usb_audio_microframe_finish_packet(&s, &bytes);
    assert(e == USB_AUDIO_MICROFRAME_DROP_INVALID && bytes == 1050);

    puts("USB_AUDIO_MICROFRAME_STATE_TESTS_OK");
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

    if output.strip() != "USB_AUDIO_MICROFRAME_STATE_TESTS_OK":
        raise RuntimeError(f"unexpected test output: {output!r}")
    print(output, end="")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
