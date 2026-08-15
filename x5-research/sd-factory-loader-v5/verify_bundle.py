#!/usr/bin/env python3
"""Verify the exact decoded/encoded layout of SD factory Rockbox v5."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

LOAD_ADDRESS = 0x80001000
ROCKBOX_ADDRESS = 0x80004000
RECOVERY_SOURCE = 0x8011C000
RECOVERY_ADDRESS = 0x82000000
RECOVERY_SIZE = 0x3194
KEY_LENGTH = 172


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def primes(count: int) -> list[int]:
    result: list[int] = []
    candidate = 2
    while len(result) < count:
        limit = int(candidate**0.5)
        if all(candidate % divisor for divisor in range(2, limit + 1)):
            result.append(candidate)
        candidate += 1
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("loader", type=Path)
    parser.add_argument("rockbox", type=Path)
    parser.add_argument("recovery", type=Path)
    parser.add_argument("decoded", type=Path)
    parser.add_argument("factory", type=Path)
    args = parser.parse_args()

    loader = args.loader.read_bytes()
    rockbox = args.rockbox.read_bytes()
    recovery = args.recovery.read_bytes()
    decoded = args.decoded.read_bytes()
    factory = args.factory.read_bytes()
    key = bytes(value & 0xFF for value in primes(KEY_LENGTH))
    roundtrip = bytes(value ^ key[index % len(key)]
                      for index, value in enumerate(factory))

    prefix = ROCKBOX_ADDRESS - LOAD_ADDRESS
    recovery_offset = RECOVERY_SOURCE - LOAD_ADDRESS
    rockbox_offset = ROCKBOX_ADDRESS - LOAD_ADDRESS
    rockbox_end = rockbox_offset + len(rockbox)
    recovery_end = recovery_offset + len(recovery)

    assert roundtrip == decoded
    assert len(decoded) == recovery_end
    assert len(factory) == len(decoded)
    assert decoded[:len(loader)] == loader
    assert decoded[len(loader):rockbox_offset] == bytes(rockbox_offset - len(loader))
    assert decoded[rockbox_offset:rockbox_end] == rockbox
    assert decoded[rockbox_end:recovery_offset] == bytes(recovery_offset - rockbox_end)
    assert decoded[recovery_offset:recovery_end] == recovery
    assert len(loader) <= prefix
    assert ROCKBOX_ADDRESS + len(rockbox) <= RECOVERY_SOURCE
    assert RECOVERY_SOURCE + len(recovery) < RECOVERY_ADDRESS

    print("ROUNDTRIP_OK")
    print(f"LOADER_OK size={len(loader)} sha={sha256(loader)}")
    print(f"ROCKBOX_OK range={ROCKBOX_ADDRESS:#010x}.."
          f"{ROCKBOX_ADDRESS + len(rockbox):#010x} "
          f"gap_to_recovery={RECOVERY_SOURCE - ROCKBOX_ADDRESS - len(rockbox)} "
          f"sha={sha256(rockbox)}")
    print(f"RECOVERY_OK source={RECOVERY_SOURCE:#010x} "
          f"end={RECOVERY_SOURCE + len(recovery):#010x} "
          f"destination={RECOVERY_ADDRESS:#010x} sha={sha256(recovery)}")
    print(f"DECODED_OK size={len(decoded)} sha={sha256(decoded)}")
    print(f"FACTORY_OK size={len(factory)} sha={sha256(factory)}")


if __name__ == "__main__":
    main()
