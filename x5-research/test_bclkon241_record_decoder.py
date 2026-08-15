#!/usr/bin/env python3
"""Regression tests for the B241 retained-record decoder."""

import importlib.util
import struct
import sys
from pathlib import Path

sys.dont_write_bytecode = True


def require(value, message):
    if not value:
        raise RuntimeError(message)


def load_decoder(root):
    path = root / "x5-research/decode-pll172-record.py"
    spec = importlib.util.spec_from_file_location("decode_pll172", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    decoder = load_decoder(root)
    require(len(decoder.OSS24172_FIELDS) == 68 and
            len(decoder.BCLKON241_FIELDS) == 80,
            "historical/B241 word counts drifted")
    require(decoder.BCLKON241_FIELDS[33] == "before_i2s_pin_state" and
            decoder.BCLKON241_FIELDS[41] == "bclk_on_i2scr" and
            decoder.BCLKON241_FIELDS[45] == "bclk_on_qualification" and
            decoder.BCLKON241_FIELDS[46] == "bclk_stop_i2scr" and
            decoder.BCLKON241_FIELDS[50] == "bclk_stop_qualification" and
            decoder.BCLKON241_FIELDS[77] == "after_i2s_pin_state" and
            decoder.BCLKON241_FIELDS[-1] == "checksum",
            "B241 evidence layout is not fixed")

    words = [0] * 80
    words[0:6] = [0x42323431, 1, 9, 4, 42, (~42) & 0xFFFFFFFF]
    words[10] = 3
    words[14:22] = [0x480900C5, 0xC000000E, 0x10, 0x07180057,
                     0x010C4000, 3, 0x02000008, 0]
    words[33] = 0x2CD
    words[34:56] = [0x560E0080, 19, 1, 3, 0x3F3F,
                     0x01240000, 0x3F3F3F3F,
                     0x10, 0x01240000, 0x02000008, 0, 0x03FF03FF,
                     0x1010, 0x01240000, 0x02000008, 0, 0x03FF03FF,
                     0x010C0000, 0x48090084, 21, 3, 3]
    for before in range(13, 34):
        words[before + 44] = words[before]
    words[78] = 0
    words[-1] = decoder.fnv(words[:-1])
    raw = struct.pack("<80I", *words)
    fields, phases, data, decoded = decoder.format_record(raw)
    require(fields is decoder.BCLKON241_FIELDS and
            phases is decoder.BCLKON241_PHASE and data["phase"] == 42 and
            data["bclk_on_i2scr"] == 0x10 and
            data["bclk_stop_i2scr"] == 0x1010 and
            data["bclk_on_qualification"] == 0x03FF03FF and
            len(decoded) == 80 and decoder.fnv(decoded[:-1]) == data["checksum"],
            "B241 evidence did not decode/verify")
    try:
        decoder.format_record(raw[:-4])
    except ValueError:
        pass
    else:
        raise RuntimeError("B241 decoder accepted a short retained record")
    print("BCLKON241_RECORD_DECODER_TESTS_OK")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
