"""`Build` failure modes and the `.schem` export, read back with a minimal NBT reader.

PYTHONPATH=src python -m pytest tests -q
"""
import gzip
import struct

import numpy as np
import pytest

from blockagent import Build, OutOfBounds, UnknownBlock


# ------------------------------------------------------------ failure modes
def test_unknown_block_names_the_closest_match():
    b = Build(size=(4, 4, 4))
    with pytest.raises(UnknownBlock, match="oak_planks"):
        b.set((0, 0, 0), "oak_plank")
    with pytest.raises(UnknownBlock):
        b.fill((0, 0, 0), (1, 1, 1), "not_a_block")
    with pytest.raises(UnknownBlock, match="facing must be one of"):
        b.set((0, 0, 0), "oak_stairs[facing=up]")
    assert b.count() == 0 and b.palette == ["air"]  # nothing half-placed


@pytest.mark.parametrize("call", [
    lambda b: b.set((-1, 0, 0), "stone"),
    lambda b: b.get((0, 4, 0)),
    lambda b: b.fill((0, 0, 0), (0, 0, 4), "stone"),
    lambda b: b.clear((0, 0, 0), (4, 0, 0)),
    lambda b: b.box((0, 0, 0), (4, 3, 3), "stone"),
    lambda b: b.line((0, 0, 0), (0, 5, 0), "stone"),
    lambda b: b.door((1, 3, 1), facing="south"),  # the upper half would be at y=4
    lambda b: b.place(Build(size=(2, 2, 2)), at=(3, 0, 0)),
])
def test_out_of_bounds(call):
    b = Build(size=(4, 4, 4))
    with pytest.raises(OutOfBounds, match="outside the grid"):
        call(b)
    assert b.count() == 0


def test_out_of_bounds_is_a_value_error_and_names_the_coordinate():
    with pytest.raises(ValueError, match=r"\(0, 0, 9\)"):
        Build(size=(4, 4, 4)).set((0, 0, 9), "stone")


def test_gable_roof_above_the_grid():
    with pytest.raises(OutOfBounds, match="above the grid"):
        Build(size=(12, 4, 12)).gable_roof((0, 2, 0), (11, 2, 11), "oak_stairs", ridge="x")


@pytest.mark.parametrize("size", [(0, 4, 4), (4, 4, 65), (4, 4)])
def test_bad_size(size):
    with pytest.raises(ValueError, match="size"):
        Build(size=size)


def test_other_argument_errors(tmp_path):
    b = Build(size=(8, 8, 8))
    with pytest.raises(ValueError, match="facing"):
        b.door((1, 1, 1), facing="up")
    with pytest.raises(ValueError, match="rotate"):
        b.place(Build(size=(1, 1, 1)), rotate=45)
    with pytest.raises(ValueError, match="same y"):
        b.gable_roof((0, 1, 0), (4, 2, 4))
    with pytest.raises(ValueError, match="ridge"):
        b.gable_roof((0, 1, 0), (4, 1, 4), ridge="y")
    with pytest.raises(ValueError, match="same y"):
        b.pyramid_roof((0, 1, 0), (4, 2, 4))
    with pytest.raises(ValueError, match=r"\.npz or a \.schem"):
        b.write(tmp_path / "b.json")
    with pytest.raises(ValueError, match="air"):
        Build.from_arrays(np.zeros((2, 2, 2), int), ["stone", "air"])


# ------------------------------------------------------------- .schem export
def _read_nbt(data: bytes):
    """A minimal NBT reader: returns (name, value) of the root tag; compounds become dicts."""
    pos = 0

    def take(n):
        nonlocal pos
        out = data[pos:pos + n]
        pos += n
        return out

    def unpack(fmt):
        return struct.unpack(">" + fmt, take(struct.calcsize(">" + fmt)))[0]

    def string():
        return take(unpack("H")).decode()

    def payload(kind):
        if kind in (1, 2, 3, 4, 5, 6):
            return unpack("bhiqfd"[kind - 1])
        if kind == 7:
            return take(unpack("i"))
        if kind == 8:
            return string()
        if kind == 9:
            sub, n = unpack("b"), unpack("i")
            return [payload(sub) for _ in range(n)]
        if kind == 10:
            out = {}
            while (k := unpack("b")) != 0:
                key = string()  # read before the payload: `out[string()] = payload(k)` reads in the wrong order
                out[key] = payload(k)
            return out
        if kind == 11:
            return [unpack("i") for _ in range(unpack("i"))]
        if kind == 12:
            return [unpack("q") for _ in range(unpack("i"))]
        raise ValueError(f"unknown tag {kind}")

    kind = unpack("b")
    assert kind == 10
    name = string()
    value = payload(kind)
    assert pos == len(data), "trailing bytes after the root tag"
    return name, value


def _varints(raw: bytes) -> list[int]:
    out, v, shift = [], 0, 0
    for byte in raw:
        v |= (byte & 0x7F) << shift
        if byte & 0x80:
            shift += 7
        else:
            out.append(v)
            v, shift = 0, 0
    assert shift == 0, "truncated varint"
    return out


def test_schem_round_trip(tmp_path):
    b = Build("rt", size=(5, 3, 4))
    b.box((0, 0, 0), (4, 2, 3), "oak_planks")
    b.set((1, 1, 1), "oak_stairs[facing=east,half=top]")
    b.door((2, 1, 3), facing="south")
    b.set((4, 2, 3), "stone")
    b.set((0, 2, 0), "glass")
    name, s = _read_nbt(gzip.decompress(b.write(tmp_path / "rt.schem").read_bytes()))
    assert name == "Schematic" and s["Version"] == 2
    W, H, L = s["Width"], s["Height"], s["Length"]
    assert (W, H, L) == b.size
    palette = {v: k for k, v in s["Palette"].items()}
    assert s["PaletteMax"] == len(palette) == len(set(palette.values()))
    idx = _varints(s["BlockData"])
    assert len(idx) == W * H * L
    for x in range(W):
        for y in range(H):
            for z in range(L):
                got = palette[idx[x + z * W + y * W * L]]
                assert got == "minecraft:" + b.get((x, y, z)), (x, y, z)


def test_schem_multi_byte_varints(tmp_path):
    # More than 127 palette entries: the high indices are written as two-byte varints.
    from blockagent import CATALOG

    names = [n for n, e in CATALOG.items() if e["kind"] == "cube"][:150]
    assert len(names) == 150
    b = Build("wide", size=(10, 1, 15))
    for i, n in enumerate(names):
        b.set((i % 10, 0, i // 10), n)
    _, s = _read_nbt(gzip.decompress(b.write(tmp_path / "w.schem").read_bytes()))
    palette = {v: k for k, v in s["Palette"].items()}
    idx = _varints(s["BlockData"])
    assert max(idx) >= 128 and len(idx) == 150
    for i, n in enumerate(names):
        x, z = i % 10, i // 10
        assert palette[idx[x + z * 10]] == "minecraft:" + n
