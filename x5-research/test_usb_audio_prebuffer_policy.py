#!/usr/bin/env python3
"""Compile and execute the exact v123 USB-audio prebuffer policy."""

import argparse
from pathlib import Path
import subprocess
import tempfile


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=Path("."))
    args = parser.parse_args()
    source = args.source.resolve()
    include_dir = source / "firmware/usbstack"

    program = r'''
#include <assert.h>
#include <stdbool.h>
#include "usb_audio_prebuffer.h"

#define RING_ENTRIES 128u
#define OLD_THRESHOLD 16u
#define MIX_FRAME_SAMPLES 2048u

static unsigned int groups_for_samples(unsigned int samples,
                                       unsigned int minimum_samples_per_group)
{
    return (samples + minimum_samples_per_group - 1u) /
           minimum_samples_per_group;
}

int main(void)
{
    const unsigned int minimum_group_samples[] = {44u, 48u, 88u, 96u};
    const unsigned int mixer_frame_multipliers[] = {1u, 1u, 2u, 2u};

    assert(usb_audio_prebuffer_threshold(true) == 48u);
    assert(usb_audio_prebuffer_threshold(false) == 96u);
    assert(!usb_audio_prebuffer_ready(47u, true));
    assert(usb_audio_prebuffer_ready(48u, true));
    assert(!usb_audio_prebuffer_ready(95u, false));
    assert(usb_audio_prebuffer_ready(96u, false));
    assert(USB_AUDIO_PREBUFFER_PCM_RUNNING < RING_ENTRIES);
    assert(USB_AUDIO_PREBUFFER_PCM_STOPPED < RING_ENTRIES);

    for (unsigned int i = 0; i < 4u; ++i)
    {
        unsigned int mixer_frame_samples =
            MIX_FRAME_SAMPLES * mixer_frame_multipliers[i];
        unsigned int one_frame = groups_for_samples(
            mixer_frame_samples, minimum_group_samples[i]);
        unsigned int two_frames = groups_for_samples(
            mixer_frame_samples * 2u, minimum_group_samples[i]);
        assert(USB_AUDIO_PREBUFFER_PCM_RUNNING >= one_frame);
        assert(USB_AUDIO_PREBUFFER_PCM_STOPPED >= two_frames);
        assert(OLD_THRESHOLD < one_frame);
        assert(OLD_THRESHOLD < two_frames);
    }

    return 0;
}
'''

    with tempfile.TemporaryDirectory(prefix="x5-prebuffer-") as tmp:
        tmpdir = Path(tmp)
        c_file = tmpdir / "test.c"
        exe_file = tmpdir / "test"
        c_file.write_text(program, encoding="utf-8")
        subprocess.run(
            ["cc", "-std=c99", "-Wall", "-Wextra", "-Werror",
             "-I", str(include_dir), str(c_file), "-o", str(exe_file)],
            check=True,
        )
        subprocess.run([str(exe_file)], check=True)

    print("USB_AUDIO_PREBUFFER_POLICY_TESTS_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
