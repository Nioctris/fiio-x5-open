#!/usr/bin/env python3
"""Decode or encode the reversible prime-XOR transform used by sys.bin."""

from __future__ import annotations

import argparse
from pathlib import Path

KEY_LENGTH = 172


def primes(count: int) -> list[int]:
    result: list[int] = []
    candidate = 2
    while len(result) < count:
        limit = int(candidate**0.5)
        if all(candidate % divisor for divisor in range(2, limit + 1)):
            result.append(candidate)
        candidate += 1
    return result


KEY = bytes(prime & 0xFF for prime in primes(KEY_LENGTH))


def transform(data: bytes) -> bytes:
    return bytes(value ^ KEY[index % KEY_LENGTH] for index, value in enumerate(data))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("decode", "encode"))
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_bytes(transform(args.input.read_bytes()))


if __name__ == "__main__":
    main()
