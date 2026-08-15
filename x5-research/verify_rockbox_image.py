#!/usr/bin/env python3
"""Validate a FiiO X5 Rockbox ELF and its flat RAM image."""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
from pathlib import Path


EXPECTED_ENTRY = 0x80004000
RAM_START = 0x80000000
RAM_END = 0x84000000
PT_LOAD = 1


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_elf32(elf: bytes) -> tuple[int, list[dict[str, int]]]:
    if elf[:7] != b"\x7fELF\x01\x01\x01":
        raise ValueError("expected a 32-bit little-endian ELF")
    if len(elf) < 52:
        raise ValueError("truncated ELF header")
    header = struct.unpack_from("<16sHHIIIIIHHHHHH", elf, 0)
    entry, phoff, phentsize, phnum = header[4], header[5], header[9], header[10]
    if phentsize != 32:
        raise ValueError(f"unexpected program-header size {phentsize}")

    segments = []
    for index in range(phnum):
        offset = phoff + index * phentsize
        if offset + phentsize > len(elf):
            raise ValueError("truncated program-header table")
        fields = struct.unpack_from("<IIIIIIII", elf, offset)
        segment = dict(zip(
            ("type", "offset", "vaddr", "paddr", "filesz", "memsz", "flags", "align"),
            fields,
        ))
        if segment["type"] == PT_LOAD:
            segments.append(segment)
    return entry, segments


def reconstruct_flat_image(elf: bytes, segments: list[dict[str, int]]) -> tuple[int, bytes]:
    file_segments = [segment for segment in segments if segment["filesz"]]
    if not file_segments:
        raise ValueError("ELF has no file-backed PT_LOAD segments")
    base = min(segment["paddr"] for segment in file_segments)
    end = max(segment["paddr"] + segment["filesz"] for segment in file_segments)
    image = bytearray(end - base)
    occupied: list[tuple[int, int]] = []

    for segment in sorted(file_segments, key=lambda item: item["paddr"]):
        file_start = segment["offset"]
        file_end = file_start + segment["filesz"]
        if file_end > len(elf):
            raise ValueError("PT_LOAD segment extends beyond the ELF")
        start = segment["paddr"] - base
        stop = start + segment["filesz"]
        if any(start < old_stop and stop > old_start for old_start, old_stop in occupied):
            raise ValueError("file-backed PT_LOAD segments overlap")
        occupied.append((start, stop))
        image[start:stop] = elf[file_start:file_end]
    return base, bytes(image)


def validate(
    elf_path: Path,
    image_path: Path,
    require_diagnostics: bool = False,
) -> dict[str, object]:
    elf = elf_path.read_bytes()
    image = image_path.read_bytes()
    entry, segments = parse_elf32(elf)
    if entry != EXPECTED_ENTRY:
        raise ValueError(f"entry is {entry:#010x}, expected {EXPECTED_ENTRY:#010x}")

    for segment in segments:
        for field in ("vaddr", "paddr"):
            start = segment[field]
            end = start + segment["memsz"]
            if not RAM_START <= start <= end <= RAM_END:
                raise ValueError(
                    f"PT_LOAD {field} range {start:#010x}..{end:#010x} is outside RAM"
                )

    load_address, reconstructed = reconstruct_flat_image(elf, segments)
    if load_address != EXPECTED_ENTRY:
        raise ValueError(
            f"flat image begins at {load_address:#010x}, expected {EXPECTED_ENTRY:#010x}"
        )
    if image != reconstructed:
        raise ValueError("flat image does not exactly match the ELF PT_LOAD contents")

    expected_prefix = struct.pack("<III", 0x3C0CF400, 0x358C3FE0, 0x3C0D5835)
    has_diagnostics = image.startswith(expected_prefix)
    if require_diagnostics and not has_diagnostics:
        raise ValueError("entry does not begin with the expected TCSM diagnostic marker")

    return {
        "entry": f"{entry:#010x}",
        "load_address": f"{load_address:#010x}",
        "image_size": len(image),
        "elf_sha256": sha256(elf),
        "image_sha256": sha256(image),
        "diagnostics": has_diagnostics,
        "load_segments": segments,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("elf", type=Path)
    parser.add_argument("image", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument(
        "--require-diagnostics",
        action="store_true",
        help="require the hwstub ladder marker at the image entry point",
    )
    args = parser.parse_args()

    report = validate(args.elf, args.image, args.require_diagnostics)
    rendered = json.dumps(report, indent=2) + "\n"
    print(rendered, end="")
    if args.manifest:
        args.manifest.write_text(rendered, encoding="ascii")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
