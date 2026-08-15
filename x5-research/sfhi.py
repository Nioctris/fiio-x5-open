#!/usr/bin/env python3
"""Inspect and conservatively rebuild Ingenic SFHI firmware containers."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import sys
from dataclasses import asdict, dataclass
from pathlib import Path, PureWindowsPath

SECTOR_SIZE = 512
CATALOG_OFFSET = 0x800
RECORD_SIZE = 0x40
NAME_SIZE = 0x38
FILE_COUNT_OFFSET = 0x1C
MACHINE_OFFSET = 0x30
MACHINE_SIZE = 8


def _make_crc_table() -> tuple[int, ...]:
    table = []
    for value in range(256):
        crc = value << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
        table.append(crc)
    return tuple(table)


CRC_TABLE = _make_crc_table()


class FormatError(ValueError):
    pass


@dataclass(frozen=True)
class Entry:
    index: int
    catalog_offset: int
    path: str
    sector: int
    size: int

    @property
    def offset(self) -> int:
        return self.sector * SECTOR_SIZE

    @property
    def padded_size(self) -> int:
        return (self.size + SECTOR_SIZE - 1) // SECTOR_SIZE * SECTOR_SIZE


@dataclass(frozen=True)
class Image:
    data: bytes
    entries: tuple[Entry, ...]

    @property
    def footer(self) -> int:
        return struct.unpack_from("<I", self.data, len(self.data) - 4)[0]

    @property
    def model(self) -> str:
        return _cstring(self.data[MACHINE_OFFSET : MACHINE_OFFSET + MACHINE_SIZE])

    @property
    def timestamp(self) -> str:
        return self.data[0x10:0x1C].decode("ascii", errors="strict")

    @property
    def declared_entries(self) -> int:
        return struct.unpack_from("<I", self.data, FILE_COUNT_OFFSET)[0]

    @property
    def calculated_footer(self) -> int:
        return sfhi_crc(self.data[:-4])

    @property
    def footer_valid(self) -> bool:
        return self.footer == self.calculated_footer


def _cstring(raw: bytes) -> str:
    return raw.split(b"\0", 1)[0].decode("ascii", errors="strict")


def sfhi_crc(data: bytes, crc: int = 0) -> int:
    """Return the 32-bit Ingenic package check used by SFHI images."""
    for value in data:
        index = value ^ ((crc & 0xFF00) >> 8)
        crc = (CRC_TABLE[index] ^ (crc << 8)) & 0xFFFFFFFF
    return crc


def parse(path: Path) -> Image:
    data = path.read_bytes()
    if len(data) < CATALOG_OFFSET + RECORD_SIZE + 4:
        raise FormatError("file is too short to be an SFHI image")
    if data[:4] != b"SFHI":
        raise FormatError(f"bad magic {data[:4]!r}, expected b'SFHI'")

    declared_entries = struct.unpack_from("<I", data, FILE_COUNT_OFFSET)[0]
    if not 0 < declared_entries <= 2048:
        raise FormatError(f"invalid declared file count: {declared_entries}")

    entries: list[Entry] = []
    cursor = CATALOG_OFFSET
    previous_end = 0
    for index in range(declared_entries):
        if cursor + RECORD_SIZE > len(data) - 4:
            raise FormatError("catalog extends beyond end of image")
        record = data[cursor : cursor + RECORD_SIZE]
        name_raw = record[:NAME_SIZE]
        sector, size = struct.unpack_from("<II", record, NAME_SIZE)
        if not name_raw[0] or not sector or not size:
            raise FormatError(f"invalid empty catalog record {index}")
        try:
            name = _cstring(name_raw)
        except UnicodeDecodeError as error:
            raise FormatError(f"non-ASCII path in catalog record {index}") from error
        offset = sector * SECTOR_SIZE
        end = offset + size
        if not name or end > len(data) - 4 or offset < CATALOG_OFFSET:
            raise FormatError(f"invalid payload bounds in catalog record {index}")
        if entries and offset < previous_end:
            raise FormatError(f"overlapping or unordered payload at record {len(entries)}")
        entry = Entry(len(entries), cursor, name, sector, size)
        entries.append(entry)
        previous_end = offset + entry.padded_size
        cursor += RECORD_SIZE

    if not entries:
        raise FormatError("no valid catalog records found")
    if entries[0].offset < cursor:
        raise FormatError("catalog overlaps the first payload")
    return Image(data, tuple(entries))


def safe_output_path(root: Path, firmware_path: str) -> Path:
    parts = PureWindowsPath(firmware_path).parts
    if not parts or any(part in ("", ".", "..") for part in parts):
        raise FormatError(f"unsafe path in catalog: {firmware_path!r}")
    candidate = root.joinpath(*parts)
    root_resolved = root.resolve()
    candidate_resolved = candidate.resolve()
    if os.path.commonpath((root_resolved, candidate_resolved)) != str(root_resolved):
        raise FormatError(f"catalog path escapes output directory: {firmware_path!r}")
    return candidate


def cmd_info(args: argparse.Namespace) -> None:
    image = parse(args.image)
    first = image.entries[0]
    last = image.entries[-1]
    print(f"model: {image.model}")
    print(f"timestamp: {image.timestamp}")
    print(f"size: {len(image.data)} (0x{len(image.data):x})")
    print(f"sha256: {hashlib.sha256(image.data).hexdigest()}")
    print(f"entries: {len(image.entries)}")
    print(f"declared_entries: {image.declared_entries}")
    print(f"catalog: 0x{CATALOG_OFFSET:x}..0x{last.catalog_offset + RECORD_SIZE - 1:x}")
    print(f"payloads: 0x{first.offset:x}..0x{last.offset + last.padded_size - 1:x}")
    print(f"footer_le32: 0x{image.footer:08x}")
    print(f"calculated_footer: 0x{image.calculated_footer:08x}")
    print(f"footer_valid: {str(image.footer_valid).lower()}")


def cmd_list(args: argparse.Namespace) -> None:
    image = parse(args.image)
    for entry in image.entries:
        print(f"{entry.index:4d}  0x{entry.offset:08x}  {entry.size:9d}  {entry.path}")


def cmd_unpack(args: argparse.Namespace) -> None:
    image = parse(args.image)
    args.output.mkdir(parents=True, exist_ok=True)
    manifest = {
        "source": str(args.image.resolve()),
        "sha256": hashlib.sha256(image.data).hexdigest(),
        "model": image.model,
        "timestamp": image.timestamp,
        "footer_le32": image.footer,
        "entries": [asdict(entry) for entry in image.entries],
    }
    for entry in image.entries:
        output = safe_output_path(args.output, entry.path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(image.data[entry.offset : entry.offset + entry.size])
    (args.output / "sfhi-manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="ascii"
    )
    print(f"extracted {len(image.entries)} files to {args.output}")


def cmd_roundtrip(args: argparse.Namespace) -> None:
    image = parse(args.image)
    rebuilt = bytearray()
    rebuilt.extend(image.data[:CATALOG_OFFSET])
    for entry in image.entries:
        rebuilt.extend(image.data[entry.catalog_offset : entry.catalog_offset + RECORD_SIZE])
    catalog_end = image.entries[-1].catalog_offset + RECORD_SIZE
    rebuilt.extend(image.data[catalog_end : image.entries[0].offset])
    cursor = image.entries[0].offset
    for entry in image.entries:
        if cursor != entry.offset:
            rebuilt.extend(image.data[cursor : entry.offset])
        padded_end = entry.offset + entry.padded_size
        rebuilt.extend(image.data[entry.offset:padded_end])
        cursor = padded_end
    rebuilt.extend(image.data[cursor:])
    rebuilt_bytes = bytes(rebuilt)
    if rebuilt_bytes != image.data:
        raise RuntimeError("internal error: reconstructed image is not byte-identical")
    args.output.write_bytes(rebuilt_bytes)
    print(f"byte-identical round-trip: {hashlib.sha256(rebuilt_bytes).hexdigest()}")


def cmd_replace(args: argparse.Namespace) -> None:
    image = parse(args.image)
    matches = [entry for entry in image.entries if entry.path.casefold() == args.path.casefold()]
    if len(matches) != 1:
        raise FormatError(f"expected one catalog entry named {args.path!r}, found {len(matches)}")
    entry = matches[0]
    replacement = args.replacement.read_bytes()
    if not replacement:
        raise FormatError("replacement payload is empty")
    if len(replacement) > entry.padded_size:
        raise FormatError(
            f"replacement is {len(replacement)} bytes but slot holds {entry.padded_size} bytes"
        )

    rebuilt = bytearray(image.data)
    rebuilt[entry.offset : entry.offset + entry.padded_size] = replacement.ljust(
        entry.padded_size, b"\0"
    )
    struct.pack_into("<I", rebuilt, entry.catalog_offset + NAME_SIZE + 4, len(replacement))
    struct.pack_into("<I", rebuilt, len(rebuilt) - 4, sfhi_crc(rebuilt[:-4]))
    if sfhi_crc(rebuilt[:-4]) != struct.unpack_from("<I", rebuilt, len(rebuilt) - 4)[0]:
        raise RuntimeError("internal error: rebuilt image failed its package check")
    args.output.write_bytes(rebuilt)
    print(
        f"replaced {entry.path}: {entry.size} -> {len(replacement)} bytes; "
        f"footer 0x{struct.unpack_from('<I', rebuilt, len(rebuilt) - 4)[0]:08x}"
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name, function in (("info", cmd_info), ("list", cmd_list)):
        command = subparsers.add_parser(name)
        command.add_argument("image", type=Path)
        command.set_defaults(function=function)
    unpack = subparsers.add_parser("unpack")
    unpack.add_argument("image", type=Path)
    unpack.add_argument("output", type=Path)
    unpack.set_defaults(function=cmd_unpack)
    roundtrip = subparsers.add_parser("roundtrip")
    roundtrip.add_argument("image", type=Path)
    roundtrip.add_argument("output", type=Path)
    roundtrip.set_defaults(function=cmd_roundtrip)
    replace = subparsers.add_parser("replace")
    replace.add_argument("image", type=Path)
    replace.add_argument("path")
    replace.add_argument("replacement", type=Path)
    replace.add_argument("output", type=Path)
    replace.set_defaults(function=cmd_replace)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        args.function(args)
    except (FormatError, OSError, RuntimeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
