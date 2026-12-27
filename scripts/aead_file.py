#!/usr/bin/env python3
"""File encryption baselines with a 64 MiB plaintext limit and exclusive output."""
import argparse
import os
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305

FORMATS = {
    "aes-gcm": (b"AESFILE1", AESGCM),
    "chacha20-poly1305": (b"CCPFILE1", ChaCha20Poly1305),
}
LIMIT = 64 * 1024 * 1024
HEADER_SIZE = 20
OVERHEAD = HEADER_SIZE + 16


def read_bounded(path, limit):
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"input exceeds {limit} bytes")
    return data


def write_private_new(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["keygen", "encrypt", "decrypt"])
    parser.add_argument("--algorithm", choices=FORMATS, default="aes-gcm")
    parser.add_argument("--key", required=True, type=Path)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.operation == "keygen":
        write_private_new(args.key, os.urandom(32))
        return
    if args.input is None or args.output is None:
        parser.error("--input and --output are required")
    key = read_bounded(args.key, 32)
    if len(key) != 32:
        parser.error("key must be exactly 32 bytes")
    magic, constructor = FORMATS[args.algorithm]
    cipher = constructor(key)
    if args.operation == "encrypt":
        data = read_bounded(args.input, LIMIT)
        nonce = os.urandom(12)
        header = magic + nonce
        output = header + cipher.encrypt(nonce, data, header)
    else:
        data = read_bounded(args.input, LIMIT + OVERHEAD)
        if len(data) < OVERHEAD or data[:8] != magic:
            parser.error(f"invalid {magic.decode()} container")
        output = cipher.decrypt(data[8:HEADER_SIZE], data[HEADER_SIZE:], data[:HEADER_SIZE])
    write_private_new(args.output, output)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        raise SystemExit(f"operation failed: {type(exc).__name__}: {exc}") from exc
