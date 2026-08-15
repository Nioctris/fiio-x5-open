#!/usr/bin/env python3
"""Regression tests for the BCLK172 retained-record decoder."""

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
            len(decoder.BCLK_FIELDS) == 64,
            "historical/BCLK word counts drifted")
    require(decoder.BCLK_FIELDS[35] == "bclk_target_i2sdiv" and
            decoder.BCLK_FIELDS[37] == "bclk_qualification" and
            decoder.BCLK_FIELDS[40] == "bclk_restore_i2sdiv" and
            decoder.BCLK_FIELDS[-1] == "checksum",
            "BCLK evidence layout is not fixed")

    v1 = root / "x5-research/v130-pll172-live/pll172-record-post-recovery.bin"
    fields, phases, data, words = decoder.format_record(v1.read_bytes())
    require(fields is decoder.V1_FIELDS and phases is decoder.V1_PHASE and
            data["magic"] == 0x50313732 and data["version"] == 1 and
            len(words) == 63 and decoder.fnv(words[:-1]) == words[-1],
            "v1 historical evidence no longer decodes identically")

    words = [0] * 64
    words[0:6] = [0x42313732, 1, 9, 4, 26, (~26) & 0xFFFFFFFF]
    words[10] = 3
    words[14:17] = [0x480900C5, 0xC000000E, 0x10]
    words[19] = 3
    for before in range(13, 33):
        words[before + 30] = words[before]
    words[33:42] = [0x560E0080, 19, 1, 3, 0x3F3F,
                     0x48090084, 21, 3, 3]
    words[42] = 3
    words[-1] = decoder.fnv(words[:-1])
    raw = struct.pack("<64I", *words)
    fields, phases, data, decoded = decoder.format_record(raw)
    require(fields is decoder.BCLK_FIELDS and phases is decoder.BCLK_PHASE and
            data["bclk_target_i2sdiv"] == 1 and
            data["bclk_qualification"] == 0x3F3F and
            data["bclk_restore_i2sdiv"] == 3 and
            len(decoded) == 64 and decoder.fnv(decoded[:-1]) == data["checksum"],
            "BCLK evidence did not decode/verify")
    try:
        decoder.format_record(raw + b"\0\0\0\0")
    except ValueError:
        pass
    else:
        raise RuntimeError("BCLK decoder accepted an oversized retained record")

    print("BCLK172_RECORD_DECODER_TESTS_OK")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
