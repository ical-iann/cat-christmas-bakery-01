#!/usr/bin/env python3
"""A Cat Secretly Running a Christmas Bakery — make.fun picture entry.

Copies the bundled entry.png artwork (an orange tabby caught at midnight
piping a gingerbread house, one paw raised in a "shhh", under a door sign
reading "CLOSED - DEFINITELY NO CAT INSIDE") to /output/entry.png, or to
$ENTRY_OUT when set for local testing. Standard library only, no network,
deterministic: the output bytes are exactly the bundled image bytes.
"""

import hashlib
import os
import struct
import sys
from pathlib import Path

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
PNG_IEND_TRAILER = b"\x00\x00\x00\x00IEND\xaeB`\x82"  # final 12 bytes of a whole PNG
MAX_BYTES = 1024 * 1024  # 1 MiB gate limit
MAX_DIMENSION = 1024  # gate allows at most 1024x1024


def png_dimensions(data: bytes) -> tuple[int, int]:
    """Read (width, height) from the PNG IHDR chunk (bytes 16..24)."""
    if len(data) < 24 or data[12:16] != b"IHDR":
        raise ValueError("missing IHDR chunk")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def main() -> int:
    here = Path(__file__).resolve().parent
    data = (here / "entry.png").read_bytes()

    if not data.startswith(PNG_SIGNATURE) or not data.endswith(PNG_IEND_TRAILER):
        print("entry.png is not a whole PNG file (bad signature or truncated)", file=sys.stderr)
        return 1
    if len(data) > MAX_BYTES:
        print(f"entry.png is {len(data)} bytes, over the 1 MiB limit", file=sys.stderr)
        return 1
    try:
        width, height = png_dimensions(data)
    except ValueError as exc:
        print(f"entry.png is malformed: {exc}", file=sys.stderr)
        return 1
    if width > MAX_DIMENSION or height > MAX_DIMENSION or width == 0 or height == 0:
        print(f"entry.png is {width}x{height}, over the 1024x1024 limit", file=sys.stderr)
        return 1

    out = Path(os.environ.get("ENTRY_OUT", "/output/entry.png"))
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    with open(tmp, "wb") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())
    os.chmod(tmp, 0o644)
    os.replace(tmp, out)
    # Verify what landed on disk is byte-identical to the bundled artwork.
    if hashlib.sha256(out.read_bytes()).digest() != hashlib.sha256(data).digest():
        print("written entry.png does not match the bundled artwork", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
