#!/usr/bin/env python3
"""Regression tests for the OSS24172 retained-record decoder."""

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
    require(len(decoder.V1_FIELDS) == 63 and len(decoder.V2_FIELDS) == 64 and
            len(decoder.BCLK_FIELDS) == 64 and len(decoder.OSS24172_FIELDS) == 68,
            "historical/OSS24172 word counts drifted")
    require(decoder.OSS24172_FIELDS[35] == "bclk_target_i2sdiv" and
            decoder.OSS24172_FIELDS[37] == "bclk_qualification" and
            decoder.OSS24172_FIELDS[38] == "oss24_target_aic_cr" and
            decoder.OSS24172_FIELDS[39] == "oss24_qualification" and
            decoder.OSS24172_FIELDS[40] == "oss24_restore_aic_cr" and
            decoder.OSS24172_FIELDS[43] == "bclk_restore_i2sdiv" and
            decoder.OSS24172_FIELDS[66] == "reserved" and
            decoder.OSS24172_FIELDS[-1] == "checksum",
            "OSS24172 evidence layout is not fixed")

    words = [0] * 68
    words[0:6] = [0x4F323431, 1, 9, 4, 34, (~34) & 0xFFFFFFFF]
    words[10] = 3
    words[14:21] = [0x480900C5, 0xC000000E, 0x10, 0x07180057,
                     0x010C4000, 3, 0x02000008]
    for before in range(13, 33):
        words[before + 33] = words[before]
    words[33:45] = [0x560E0080, 19, 1, 3, 0x3F3F,
                     0x01240000, 0x3F3F3F3F, 0x010C0000,
                     0x48090084, 21, 3, 3]
    words[45] = 3
    words[-1] = decoder.fnv(words[:-1])
    raw = struct.pack("<68I", *words)
    fields, phases, data, decoded = decoder.format_record(raw)
    require(fields is decoder.OSS24172_FIELDS and phases is decoder.OSS24172_PHASE and
            data["state"] == 4 and data["phase"] == 34 and
            data["oss24_target_aic_cr"] == 0x01240000 and
            data["oss24_qualification"] == 0x3F3F3F3F and
            data["oss24_restore_aic_cr"] == 0x010C0000 and
            len(decoded) == 68 and decoder.fnv(decoded[:-1]) == data["checksum"],
            "OSS24172 evidence did not decode/verify")
    try:
        decoder.format_record(raw[:-4])
    except ValueError:
        pass
    else:
        raise RuntimeError("OSS24172 decoder accepted a short retained record")
    print("OSS24172_RECORD_DECODER_TESTS_OK")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
