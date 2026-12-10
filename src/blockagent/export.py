"""Sponge schematic (version 2) export, the format WorldEdit's ``//schem load`` reads."""

from __future__ import annotations

import gzip
import struct
from pathlib import Path

import numpy as np

DATA_VERSION = 3465  # Minecraft 1.20.1


def _name(s: str) -> bytes:
    b = s.encode()
    return struct.pack(">H", len(b)) + b


def _tag(kind: int, name: str, payload: bytes) -> bytes:
    return bytes([kind]) + _name(name) + payload


def _varints(values: np.ndarray) -> bytes:
    out = bytearray()
    for v in values.tolist():
        while v >= 0x80:
            out.append((v & 0x7F) | 0x80)
            v >>= 7
        out.append(v)
    return bytes(out)


def _state(s: str) -> str:
    """Catalogue state -> the full state Minecraft expects (default states are filled in by the game)."""
    return "minecraft:" + s


def write_schem(build, path: Path) -> Path:
    X, Y, Z = build.size
    palette = b"".join(_tag(3, _state(s), struct.pack(">i", i)) for i, s in enumerate(build.palette)) + b"\x00"
    data = _varints(np.transpose(build.grid, (1, 2, 0)).ravel())  # index = x + z*W + y*W*L
    body = (
        _tag(3, "Version", struct.pack(">i", 2))
        + _tag(3, "DataVersion", struct.pack(">i", DATA_VERSION))
        + _tag(2, "Width", struct.pack(">h", X))
        + _tag(2, "Height", struct.pack(">h", Y))
        + _tag(2, "Length", struct.pack(">h", Z))
        + _tag(3, "PaletteMax", struct.pack(">i", len(build.palette)))
        + _tag(10, "Palette", palette)
        + _tag(7, "BlockData", struct.pack(">i", len(data)) + data)
        + b"\x00"
    )
    Path(path).write_bytes(gzip.compress(_tag(10, "Schematic", body)))
    return Path(path)
