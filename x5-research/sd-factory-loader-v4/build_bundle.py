#!/usr/bin/env python3
"""Build decoded RAM and XOR-encoded X5 factory bundles from audited inputs."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

LOAD_ADDRESS = 0x80001000
ROCKBOX_ADDRESS = 0x80004000
RECOVERY_SOURCE = 0x8011C000
PREFIX_SIZE = ROCKBOX_ADDRESS - LOAD_ADDRESS
RECOVERY_OFFSET = RECOVERY_SOURCE - LOAD_ADDRESS
KEY_LENGTH = 172
EXPECTED_ROCKBOX_SIZE = 0x1170D4
EXPECTED_RECOVERY_SIZE = 0x3194
EXPECTED_ROCKBOX_SHA256 = "69d173c81ac49d2946999ad3d73718b83f5e24c902f6bfad877f27fbbb601703"
EXPECTED_RECOVERY_SHA256 = "e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5"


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


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def require_input(name: str, data: bytes, size: int, digest: str) -> None:
    actual = sha256(data)
    if len(data) != size or actual != digest:
        raise SystemExit(
            f"refusing {name}: got size={len(data)} sha256={actual}; "
            f"expected size={size} sha256={digest}"
        )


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
    if not loader or len(loader) > PREFIX_SIZE:
        raise SystemExit(f"loader size must be 1..{PREFIX_SIZE}, got {len(loader)}")
    require_input("rockbox", rockbox, EXPECTED_ROCKBOX_SIZE,
                  EXPECTED_ROCKBOX_SHA256)
    require_input("recovery", recovery, EXPECTED_RECOVERY_SIZE,
                  EXPECTED_RECOVERY_SHA256)

    bundle = bytearray(loader)
    bundle.extend(bytes(PREFIX_SIZE - len(bundle)))
    assert len(bundle) == PREFIX_SIZE
    bundle.extend(rockbox)
    if len(bundle) > RECOVERY_OFFSET:
        raise SystemExit("rockbox overlaps fixed recovery source")
    bundle.extend(bytes(RECOVERY_OFFSET - len(bundle)))
    bundle.extend(recovery)

    decoded = bytes(bundle)
    encoded = bytes(value ^ KEY[index % KEY_LENGTH]
                    for index, value in enumerate(decoded))
    args.decoded.write_bytes(decoded)
    args.factory.write_bytes(encoded)

    print(f"loader:  {len(loader):8d} bytes sha256={sha256(loader)}")
    print(f"rockbox: {len(rockbox):8d} bytes sha256={sha256(rockbox)}")
    print(f"recovery:{len(recovery):8d} bytes sha256={sha256(recovery)}")
    print(f"decoded: {len(decoded):8d} bytes sha256={sha256(decoded)}")
    print(f"factory: {len(encoded):8d} bytes sha256={sha256(encoded)}")
    print(f"layout: loader={LOAD_ADDRESS:#010x} rockbox={ROCKBOX_ADDRESS:#010x} "
          f"recovery-source={RECOVERY_SOURCE:#010x}")


if __name__ == "__main__":
    main()
