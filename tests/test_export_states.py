"""The `.schem` exporter writes only legal Minecraft 1.20.1 block states, and computes the neighbour-dependent ones.

PYTHONPATH=src python -m pytest tests -q
"""
import gzip
import itertools

import numpy as np
import pytest

from blockagent import CATALOG, Build, blocks
from blockagent.export import export_states
from test_build_api import _read_nbt, _varints


def illegal(s: str) -> str | None:
    """Why a palette string is not a 1.20.1 block state according to the shipped table, or None."""
    assert s.startswith("minecraft:"), s
    name, _, tail = s.removeprefix("minecraft:").partition("[")
    if name == "air":
        return None
    if name not in blocks.MC_STATES:
        return "no such block"
    props = [p.split("=") for p in tail.rstrip("]").split(",") if p]
    table = blocks.MC_STATES[name]
    for k, v in props:
        if v not in table.get(k, ()):
            return f"{k}={v}"
    if len({k for k, _ in props}) != len(props):
        return "repeated property"
    return None


def accepted_specs() -> set[str]:
    """Every state the catalogue accepts, and every rotation of each."""
    out = set()
    for name in CATALOG:
        allowed = blocks._states(name)
        keys = list(allowed)
        for combo in itertools.product(*[allowed[k] for k in keys]):
            spec = blocks.canonical(name + "[" + ",".join(f"{k}={v}" for k, v in zip(keys, combo)) + "]")
            out.update(blocks.rotate(spec, q) for q in range(4))
    return out


def states(b: Build) -> dict[tuple, str]:
    grid, palette = export_states(b)
    return {tuple(p): palette[grid[tuple(p)]] for p in np.argwhere(np.ones(b.size, bool)).tolist()}


@pytest.fixture(params=[True, False], ids=["legacy", "strict"])
def legacy(request, monkeypatch):
    monkeypatch.setattr(blocks, "LEGACY_STATES", request.param)
    return request.param


def test_every_accepted_state_and_rotation_exports_legal(legacy):
    specs = accepted_specs()
    assert len(specs) > 1000
    bad = {}
    for spec in sorted(specs):
        for walled in (False, True):  # alone, and in a stone cup under a plank ceiling (walls to hang on)
            b = Build(size=(3, 3, 3))
            if walled:
                b.fill((0, 0, 0), (2, 1, 2), "stone")
                b.fill((0, 2, 0), (2, 2, 2), "oak_planks")
                b.clear((1, 1, 1), (1, 2, 1))
            b.set((1, 1, 1), spec)
            for s in export_states(b)[1]:
                if illegal(s):
                    bad[s] = (spec, illegal(s))
    assert not bad, f"{len(bad)} illegal, e.g. {list(bad.items())[:5]}"


def test_legacy_rotation_is_unchanged_and_strict_rotation_is_per_block(monkeypatch):
    assert blocks.LEGACY_STATES  # on by default: existing build.py files make the same grid
    assert blocks.rotate("torch", 1) == "torch[facing=east]"
    assert blocks.canonical("torch[facing=up]") == "torch[facing=up]"
    assert blocks.rotate("furnace", 1) == "furnace"
    monkeypatch.setattr(blocks, "LEGACY_STATES", False)
    assert blocks.rotate("torch", 1) == "torch"
    assert blocks.rotate("poppy", 3) == "poppy"
    assert blocks.rotate("furnace", 1) == "furnace[facing=east]"
    assert blocks.rotate("oak_stairs[half=top]", 2) == "oak_stairs[facing=south,half=top]"
    with pytest.raises(blocks.UnknownBlock, match="no state"):
        blocks.canonical("torch[facing=east]")


def test_describe_lists_real_states_only():
    assert blocks.describe("torch")["states"] == {}
    assert blocks.describe("lantern")["states"] == {"hanging": ["false", "true"]}
    assert blocks.describe("oak_stairs")["states"] == {"facing": ["north", "east", "south", "west"],
                                                       "half": ["bottom", "top"]}


def test_legacy_states_are_dropped_or_translated():
    b = Build(size=(3, 3, 3))
    b.set((0, 0, 0), "torch[facing=east]")
    b.set((1, 0, 0), "bell[facing=up]")
    b.set((2, 0, 0), "wall_torch[facing=up]")
    s = states(b)
    assert (s[0, 0, 0], s[1, 0, 0], s[2, 0, 0]) == ("minecraft:torch", "minecraft:bell", "minecraft:torch")


def test_export_does_not_touch_the_build():
    b = Build(size=(4, 3, 4))
    b.fill((0, 0, 0), (3, 0, 0), "oak_fence")
    b.set((0, 0, 2), "tall_grass")
    b.set((2, 0, 2), "vine")
    grid, palette = b.grid.copy(), list(b.palette)
    export_states(b)
    assert (b.grid == grid).all() and b.palette == palette


def test_fence_pane_and_wall_connections():
    b = Build(size=(6, 3, 6))
    b.fill((0, 0, 0), (2, 0, 0), "oak_fence")
    b.set((3, 0, 0), "oak_fence_gate")             # faces north: spans east-west, joins the fence
    b.set((0, 0, 1), "spruce_fence")              # wooden fences join each other, and the stone south of it
    b.set((5, 0, 0), "nether_brick_fence")
    b.set((5, 0, 1), "oak_fence")                 # but not a nether brick fence
    b.set((1, 0, 2), "glass_pane")
    b.set((2, 0, 2), "iron_bars")                  # panes and bars join
    b.set((0, 0, 2), "stone")                      # and a full block
    b.set((1, 0, 3), "oak_leaves")                 # but not leaves
    b.fill((0, 0, 5), (3, 0, 5), "cobblestone_wall")
    b.set((1, 1, 5), "stone")                      # a block on the wall makes its sides tall
    s = states(b)
    assert s[0, 0, 0] == "minecraft:oak_fence[east=true,south=true]"
    assert s[2, 0, 0] == "minecraft:oak_fence[east=true,west=true]"
    assert s[0, 0, 1] == "minecraft:spruce_fence[north=true,south=true]"
    assert s[5, 0, 0] == "minecraft:nether_brick_fence"
    assert s[5, 0, 1] == "minecraft:oak_fence"
    assert s[1, 0, 2] == "minecraft:glass_pane[east=true,west=true]"
    assert s[2, 0, 2] == "minecraft:iron_bars[west=true]"
    assert s[0, 0, 5] == "minecraft:cobblestone_wall[east=low]"                     # an end keeps its post
    assert s[1, 0, 5] == "minecraft:cobblestone_wall[east=tall,up=false,west=tall]"
    assert s[2, 0, 5] == "minecraft:cobblestone_wall[east=low,up=false,west=low]"  # a straight run: no post
    assert s[3, 0, 5] == "minecraft:cobblestone_wall[west=low]"


def test_wall_post_under_a_torch_and_gate_in_wall():
    b = Build(size=(5, 2, 1))
    b.fill((0, 0, 0), (2, 0, 0), "stone_brick_wall")
    b.set((1, 1, 0), "torch")
    b.set((3, 0, 0), "oak_fence_gate")
    s = states(b)
    assert s[1, 0, 0] == "minecraft:stone_brick_wall[east=low,west=low]"   # up=true is the default
    assert s[2, 0, 0] == "minecraft:stone_brick_wall[east=low,up=false,west=low]"
    assert s[3, 0, 0] == "minecraft:oak_fence_gate[in_wall=true]"


def test_stair_corners():
    b = Build(size=(8, 4, 8))
    b.pyramid_roof((0, 0, 0), (4, 0, 4), "oak_stairs")
    s = states(b)
    assert s[0, 0, 0] == "minecraft:oak_stairs[facing=south,shape=outer_left]"
    assert s[4, 0, 0] == "minecraft:oak_stairs[facing=south,shape=outer_right]"
    assert s[0, 0, 4] == "minecraft:oak_stairs[shape=outer_right]"
    assert s[2, 0, 0] == "minecraft:oak_stairs[facing=south]"
    # An inner corner: an L of stairs climbing north, then east.
    c = Build(size=(4, 1, 4))
    c.fill((0, 0, 1), (1, 0, 1), "stone_stairs[facing=north]")
    c.fill((1, 0, 2), (1, 0, 3), "stone_stairs[facing=east]")
    c.set((1, 0, 1), "stone_stairs[facing=north]")
    t = states(c)
    assert t[1, 0, 1] == "minecraft:stone_stairs[shape=inner_right]"
    assert t[0, 0, 1] == "minecraft:stone_stairs"
    # Different halves do not join.
    c.set((1, 0, 2), "stone_stairs[facing=east,half=top]")
    assert states(c)[1, 0, 1] == "minecraft:stone_stairs"


def test_leaves_are_persistent():
    b = Build(size=(1, 1, 1))
    b.set((0, 0, 0), "birch_leaves")
    assert states(b)[0, 0, 0] == "minecraft:birch_leaves[persistent=true]"


def test_double_plants():
    b = Build(size=(5, 3, 1))
    b.set((0, 0, 0), "tall_grass")                 # room above: the upper half is added
    b.set((1, 0, 0), "rose_bush")
    b.set((1, 1, 0), "stone")                       # no room: a flower keeps its lower half only
    b.set((2, 0, 0), "large_fern")
    b.set((2, 1, 0), "stone")                       # no room: a fern
    b.set((3, 2, 0), "sunflower")                   # top of the grid: grass-like fallback does not apply
    b.fill((4, 0, 0), (4, 1, 0), "lilac")           # two cells of lilac make one plant
    s = states(b)
    assert (s[0, 0, 0], s[0, 1, 0]) == ("minecraft:tall_grass", "minecraft:tall_grass[half=upper]")
    assert s[1, 0, 0] == "minecraft:rose_bush"
    assert s[2, 0, 0] == "minecraft:fern"
    assert s[3, 2, 0] == "minecraft:sunflower"
    assert (s[4, 0, 0], s[4, 1, 0], s[4, 2, 0]) == ("minecraft:lilac", "minecraft:lilac[half=upper]", "minecraft:air")


def test_renamed_blocks():
    b = Build(size=(2, 1, 1))
    b.set((0, 0, 0), "short_grass")
    b.set((1, 0, 0), "smooth_stone_stairs[facing=west,half=top]")
    s = states(b)
    assert s[0, 0, 0] == "minecraft:grass"
    assert s[1, 0, 0] == "minecraft:stone_stairs[facing=west,half=top]"
    assert b.get((0, 0, 0)) == "short_grass"       # the build keeps the catalogue name


def test_vines_lichen_scaffolding_and_cave_vines():
    b = Build(size=(4, 5, 4))
    b.fill((0, 0, 0), (0, 4, 3), "stone")          # a wall on the west
    b.set((1, 3, 0), "vine[facing=east]")          # faces east, away from the west wall
    b.set((1, 2, 0), "vine")                       # default facing points at a missing south wall: uses the west one
    b.set((3, 3, 3), "vine")                       # nothing to hang on: dropped
    b.set((1, 1, 3), "glow_lichen")
    b.fill((2, 0, 1), (2, 2, 1), "scaffolding")
    b.set((3, 2, 1), "scaffolding")
    b.set((3, 4, 2), "stone")
    b.fill((3, 2, 2), (3, 3, 2), "cave_vines")
    s = states(b)
    assert s[1, 3, 0] == "minecraft:vine[west=true]"
    assert s[1, 2, 0] == "minecraft:vine[west=true]"
    assert s[3, 3, 3] == "minecraft:air"
    assert s[1, 1, 3] == "minecraft:glow_lichen[west=true]"
    assert s[2, 0, 1] == "minecraft:scaffolding[distance=0]"
    assert s[2, 2, 1] == "minecraft:scaffolding[distance=0]"
    assert s[3, 2, 1] == "minecraft:scaffolding[bottom=true,distance=1]"
    assert s[3, 3, 2] == "minecraft:cave_vines_plant"
    assert s[3, 2, 2] == "minecraft:cave_vines[age=25]"


def test_schem_is_byte_reproducible(tmp_path):
    def house(order):
        b = Build("r", size=(6, 5, 6))
        steps = [lambda: b.box((0, 0, 0), (5, 3, 5), "oak_planks"),
                 lambda: b.fill((1, 4, 1), (4, 4, 4), "oak_leaves"),
                 lambda: b.set((2, 1, 0), "glass_pane")]
        for i in order:
            steps[i]()
        return b

    a = house([0, 1, 2]).write(tmp_path / "a.schem").read_bytes()
    assert a == house([0, 1, 2]).write(tmp_path / "b.schem").read_bytes()
    assert a == house([1, 0, 2]).write(tmp_path / "c.schem").read_bytes()  # palette order follows the blocks
    _, s = _read_nbt(gzip.decompress(a))
    palette = {v: k for k, v in s["Palette"].items()}
    assert all(not illegal(p) for p in palette.values())
    assert len(_varints(s["BlockData"])) == 6 * 5 * 6
