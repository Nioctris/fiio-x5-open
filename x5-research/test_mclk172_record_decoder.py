#!/usr/bin/env python3
"""Regression tests for the dual v1 PLL172/v2 MCLK172 evidence decoder."""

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
    require(len(decoder.V1_FIELDS) == 63 and len(decoder.V2_FIELDS) == 64,
            "v1/v2 word counts drifted")
    require(decoder.V2_FIELDS[37] == "mclk_qualification" and
            decoder.V2_FIELDS[-1] == "checksum",
            "MCLK qualification was not inserted into the v2 wire layout")

    v1 = root / "x5-research/v130-pll172-live/pll172-record-post-recovery.bin"
    fields, phases, data, words = decoder.format_record(v1.read_bytes())
    require(fields is decoder.V1_FIELDS and phases is decoder.V1_PHASE and
            data["magic"] == 0x50313732 and data["version"] == 1 and
            len(words) == 63 and decoder.fnv(words[:-1]) == words[-1],
            "v1 historical evidence no longer decodes identically")

    words = [0] * 64
    words[0:6] = [0x4D313734, 2, 9, 4, 18, (~18) & 0xFFFFFFFF]
    words[14:17] = [0x480900C5, 0xC000000E, 0x10]
    words[33:42] = [0x560E0080, 1, 2, 3, 0xF, 0x48090084, 4, 5, 3]
    words[-1] = decoder.fnv(words[:-1])
    raw = struct.pack("<64I", *words)
    fields, phases, data, decoded = decoder.format_record(raw)
    require(fields is decoder.V2_FIELDS and phases is decoder.V2_PHASE and
            data["mclk_qualification"] == 0xF and len(decoded) == 64 and
            decoder.fnv(decoded[:-1]) == data["checksum"],
            "v2 MCLK evidence did not decode/verify")
    try:
        decoder.format_record(raw + b"\0\0\0\0")
    except ValueError:
        pass
    else:
        raise RuntimeError("v2 decoder accepted an oversized retained record")

    print("MCLK172_RECORD_DECODER_TESTS_OK")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
