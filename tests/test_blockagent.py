"""PYTHONPATH=src python -m pytest tests -q"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from blockagent import Build, OutOfBounds, UnknownBlock, canonical, check, find, plan, view
from blockagent.blocks import rotate

ROOT = Path(__file__).resolve().parents[1]


def cottage(door=True):
    b = Build("cottage", size=(12, 10, 12))
    b.box((2, 0, 2), (8, 4, 8), "oak_planks")
    if door:
        b.door((5, 1, 8), facing="south")
    b.fill((4, 2, 2), (5, 2, 2), "glass_pane")
    b.set((5, 3, 5), "lantern")
    return b


def codes(b, **kw):
    return {f.code for f in check(b, **kw).errors}


def test_blocks():
    assert canonical("minecraft:oak_stairs[half=bottom,facing=north]") == "oak_stairs"
    assert canonical("oak_stairs[half=top,facing=east]") == "oak_stairs[facing=east,half=top]"
    assert "spruce_stairs" in find("spruce stairs")
    with pytest.raises(UnknownBlock, match="closest"):
        canonical("oak_plank")
    with pytest.raises(UnknownBlock, match="facing must be one of"):
        canonical("oak_stairs[facing=up]")
    with pytest.raises(UnknownBlock, match="no state"):
        canonical("stone[facing=north]")


def test_bounds_are_reported():
    with pytest.raises(OutOfBounds, match=r"\(12, 0, 0\)"):
        Build(size=(12, 10, 12)).set((12, 0, 0), "stone")


def test_place_rotates_clockwise():
    piece = Build("p", size=(3, 1, 2))
    piece.set((0, 0, 0), "stone")                          # the north-west corner
    piece.set((2, 0, 0), "oak_stairs[facing=north]")       # the north-east corner
    b = Build(size=(4, 1, 4))
    b.place(piece, rotate=90)                              # north turns to east
    assert b.get((1, 0, 0)) == "stone"                     # north-west -> north-east of the turned 2x3 piece
    assert b.get((1, 0, 2)) == "oak_stairs[facing=east]"   # north-east -> south-east
    assert rotate("oak_log[axis=x]", 1) == "oak_log[axis=z]"


def test_cottage_passes_and_round_trips(tmp_path):
    b = cottage()
    r = check(b)
    assert r.ok, str(r)
    assert r.stats["rooms"] == 1 and r.stats["inside_reached"] == r.stats["inside_standing"] > 0
    assert Build.load(b.write(tmp_path / "b.npz")).blocks() == b.blocks()
    assert b.write(tmp_path / "b.schem").read_bytes()[:2] == b"\x1f\x8b"
    assert view(b, tmp_path / "v.png", top=2).stat().st_size > 0
    assert "D" in plan(b, 1, r) and "o" in plan(b, 1, r)


def test_findings_are_located():
    assert "not_enterable" in codes(cottage(door=False))
    b = cottage()
    b.set((5, 1, 9), "stone")
    b.set((5, 2, 9), "stone")
    f = next(f for f in check(b).errors if f.code == "door_blocked")
    assert f.at == (5, 1, 8) and "(5, 1, 9) holds stone" in f.message
    b = cottage()
    b.set((10, 6, 10), "stone")
    f = next(f for f in check(b).errors if f.code == "floating")
    assert f.at == (10, 6, 10)
    b = cottage()
    b.set((9, 2, 9), "sand")
    assert "unsupported" in codes(b)
    b = cottage(door=False)
    b.door((5, 1, 8), facing="east")
    assert "door_sideways" in codes(b) and "door_sideways" not in codes(b, door_facing=False)
    b = Build(size=(8, 8, 8))
    b.fill((1, 0, 1), (6, 3, 6), "stone")
    assert "no_room" in codes(b)
    b = Build(size=(8, 8, 8))
    b.fill((1, 2, 1), (3, 3, 3), "stone")
    assert "not_on_ground" in codes(b)


def test_upper_floor_needs_a_way_up():
    b = Build(size=(12, 12, 12))
    b.box((2, 0, 2), (8, 4, 8), "oak_planks")
    b.box((2, 4, 2), (8, 8, 8), "oak_planks")
    b.door((5, 1, 8), facing="south")
    b.fill((4, 6, 2), (5, 6, 2), "glass_pane")
    f = next(f for f in check(b).errors if f.code == "room_unreachable")
    assert f.box[0][1] == 5
    b.clear((7, 4, 7), (7, 4, 7))
    b.ladder((7, 1, 7), height=4, facing="north")
    assert check(b).ok, str(check(b))


def test_verify_script(tmp_path):
    (tmp_path / "build.py").write_text(
        "from blockagent import Build\n"
        "def build():\n"
        "    b = Build('t', size=(12, 10, 12))\n"
        "    b.box((2, 0, 2), (8, 4, 8), 'oak_planks')\n"
        "    b.door((5, 1, 8), facing='south')\n"
        "    return b\n")
    p = subprocess.run([sys.executable, str(ROOT / "scripts" / "verify.py"), str(tmp_path)], capture_output=True,
                       text=True, env={"PYTHONPATH": str(ROOT / "src")})
    rep = json.loads((tmp_path / "verification.json").read_text())
    assert p.returncode == 0 and rep["valid"] and (tmp_path / "verified.npz").exists(), p.stdout + p.stderr


def test_upper_floor_without_stairs_fails():
    b = Build("two floors", size=(12, 12, 12))
    b.box((1, 0, 1), (9, 4, 9), "oak_planks")
    b.box((1, 4, 1), (9, 8, 9), "oak_planks")      # an empty second storey with no way up
    b.door((5, 1, 9), facing="south")
    assert "room_unreachable" in {f.code for f in check(b).errors}
    b.ladder((2, 1, 2), height=4, facing="south")
    assert check(b).ok, str(check(b))
