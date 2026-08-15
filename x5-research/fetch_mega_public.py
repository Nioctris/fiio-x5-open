#!/usr/bin/env python3
"""List or fetch selected paths from a public MEGA folder.

This intentionally supports only public folders and does not access accounts,
credentials, cookies, or browser state.
"""

from __future__ import annotations

import argparse
import base64
import json
import struct
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from Crypto.Cipher import AES


def b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def api(folder: str, request: dict) -> dict:
    query = urllib.parse.urlencode({"id": "fiiox5-open", "n": folder})
    body = json.dumps([request], separators=(",", ":")).encode("ascii")
    http_request = urllib.request.Request(
        f"https://g.api.mega.co.nz/cs?{query}",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(http_request, timeout=30) as response:
        result = json.load(response)[0]
    if isinstance(result, int):
        raise RuntimeError(f"MEGA API error {result}")
    return result


def decrypt_attributes(raw: str, key: bytes) -> dict:
    encrypted = b64decode(raw)
    clear = AES.new(key, AES.MODE_CBC, iv=b"\0" * 16).decrypt(encrypted)
    if not clear.startswith(b"MEGA"):
        raise ValueError("attribute authentication marker is missing")
    return json.loads(clear[4:].rstrip(b"\0"))


def file_crypto_key(raw_key: bytes) -> tuple[bytes, bytes]:
    words = struct.unpack(">8I", raw_key)
    key = struct.pack(">4I", *(words[index] ^ words[index + 4] for index in range(4)))
    iv = struct.pack(">4I", words[4], words[5], 0, 0)
    return key, iv


@dataclass
class Node:
    handle: str
    parent: str | None
    node_type: int
    name: str
    size: int
    raw_key: bytes


def load_nodes(folder: str, master_key: bytes) -> dict[str, Node]:
    raw_nodes = api(folder, {"a": "f", "c": 1, "r": 1, "ca": 1})["f"]
    nodes: dict[str, Node] = {}
    while len(nodes) < len(raw_nodes):
        progress = False
        for raw in raw_nodes:
            if raw["h"] in nodes:
                continue
            for key_record in raw["k"].split("/"):
                owner, encoded_key = key_record.split(":", 1)
                wrapping_key = master_key if owner == raw["h"] else None
                if owner in nodes and len(nodes[owner].raw_key) == 16:
                    wrapping_key = nodes[owner].raw_key
                if wrapping_key is None:
                    continue
                encrypted_key = b64decode(encoded_key)
                if len(encrypted_key) not in (16, 32):
                    continue
                decrypted_key = b"".join(
                    AES.new(wrapping_key, AES.MODE_ECB).decrypt(
                        encrypted_key[offset : offset + 16]
                    )
                    for offset in range(0, len(encrypted_key), 16)
                )
                attribute_key = (
                    file_crypto_key(decrypted_key)[0]
                    if len(decrypted_key) == 32
                    else decrypted_key
                )
                try:
                    attributes = decrypt_attributes(raw["a"], attribute_key)
                except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
                    continue
                nodes[raw["h"]] = Node(
                    handle=raw["h"],
                    parent=raw.get("p"),
                    node_type=raw["t"],
                    name=attributes["n"],
                    size=raw.get("s", 0),
                    raw_key=decrypted_key,
                )
                progress = True
                break
        if not progress:
            break
    return nodes


def node_path(node: Node, nodes: dict[str, Node]) -> str:
    parts = [node.name]
    parent = node.parent
    while parent in nodes:
        current = nodes[parent]
        parts.append(current.name)
        parent = current.parent
    return "/".join(reversed(parts))


def download(folder: str, node: Node, output: Path) -> None:
    details = api(folder, {"a": "g", "g": 1, "n": node.handle})
    key, iv = file_crypto_key(node.raw_key)
    output.parent.mkdir(parents=True, exist_ok=True)
    cipher = AES.new(key, AES.MODE_CTR, nonce=b"", initial_value=int.from_bytes(iv, "big"))
    with urllib.request.urlopen(details["g"], timeout=60) as response, output.open("wb") as target:
        while chunk := response.read(1024 * 1024):
            target.write(cipher.decrypt(chunk))
    if output.stat().st_size != node.size:
        raise RuntimeError(f"size mismatch for {output}")


def parse_url(url: str) -> tuple[str, bytes]:
    parsed = urllib.parse.urlparse(url)
    fragment = parsed.fragment
    if fragment.startswith("F!"):
        folder, key = fragment[2:].split("!", 1)
    else:
        parts = parsed.path.strip("/").split("/")
        if len(parts) != 2 or parts[0] != "folder" or not fragment:
            raise ValueError("expected a public MEGA folder URL")
        folder, key = parts[1], fragment
    master_key = b64decode(key)
    if len(master_key) != 16:
        raise ValueError("public folder key must decode to 16 bytes")
    return folder, master_key


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--prefix", default="")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    folder, master_key = parse_url(args.url)
    nodes = load_nodes(folder, master_key)
    selected = []
    for node in nodes.values():
        path = node_path(node, nodes)
        if node.node_type == 0 and path.startswith(args.prefix):
            selected.append((path, node))
    for path, node in sorted(selected):
        print(f"{node.size:10d}  {path}")
        if args.output:
            download(folder, node, args.output.joinpath(*path.split("/")))


if __name__ == "__main__":
    main()
