"""Sponge schematic (version 2) export, the format WorldEdit's ``//schem load`` reads.

WorldEdit pastes block states verbatim and the game does not recompute them, so the exporter writes what the game
would have computed had a player placed the blocks: fence, pane and wall connections, stair corners, the upper
half of tall plants, the wall a vine hangs on, scaffolding distance; leaves are made persistent so they do not
decay. Every state is checked against `blocks.MC_STATES` (Minecraft 1.20.1): a state the block does not have is
dropped, and a catalogue name 1.20.1 lacks is written as `blocks.RENAMED` says. The build itself is not changed,
so `check` and the renderer see exactly what they saw before.

No WorldEdit offset metadata is written: ``//paste`` puts the build's ``(0, 0, 0)`` corner (its north-west bottom
corner) at the player's feet, and the build extends east, up and south from there.
"""

from __future__ import annotations

import gzip
import struct
from pathlib import Path

import numpy as np

from . import blocks
from .blocks import AIR, FACINGS, OPPOSITE, STEP

DATA_VERSION = 3465  # Minecraft 1.20.1

DIRS = {**STEP, "up": (0, 1, 0), "down": (0, -1, 0)}
#: Catalogue blocks drawn as cubes whose side faces are not full squares: nothing connects to or hangs on them.
NOT_FULL = frozenset({
    "anvil", "chipped_anvil", "damaged_anvil", "cactus", "chest", "trapped_chest", "ender_chest", "dirt_path",
    "farmland", "enchanting_table", "grindstone", "honey_block", "hopper", "lectern", "stonecutter",
})
#: Full blocks that fences, panes and walls still do not join (the game's isExceptionForConnection; leaves too).
NO_CONNECT = frozenset({"melon", "pumpkin", "carved_pumpkin", "jack_o_lantern"})
#: A tall plant with no room for its upper half becomes the short plant.
SHORT = {"tall_grass": "grass", "large_fern": "fern", "tall_seagrass": "seagrass"}
#: Blocks on top of a wall that raise its post.
POST_ABOVE = frozenset({"torch", "redstone_torch", "stone_pressure_plate", "lantern", "soul_lantern"})
CAVE_VINES_AGE = "25"  # fully grown: the tip does not grow longer after the paste
NS = ("north", "south")
CCW = {"north": "west", "west": "south", "south": "east", "east": "north"}
#: Which connecting families join which, for fences, panes (and iron bars) and walls.
JOINS = {"fence": {"fence"}, "nether_fence": {"nether_fence"}, "pane": {"pane", "wall"}, "wall": {"wall", "pane"}}


class _Block:
    """One palette entry: catalogue name and kind, the states it spells out, and the full set with defaults."""

    def __init__(self, spec: str):
        self.name, self.explicit = blocks.parse(spec)
        self.kind = blocks.kind(self.name)
        self.state = blocks.state(spec)[1]
        self.mc = blocks.mc_name(self.name) if self.name != AIR else AIR
        self.table = blocks.MC_STATES.get(self.mc, {})
        self.props = {k: v for k, v in self.explicit.items() if v in self.table.get(k, ())}  # legal states only
        if self.name == "wall_torch" and self.explicit.get("facing") == "up":
            self.mc, self.props = "torch", {}  # the legacy facing=up of a wall torch: a torch on the floor

    def full(self) -> bool:
        return (self.kind in ("cube", "glass", "leaves") and self.name not in NOT_FULL) or (
            self.kind == "slab" and self.state.get("type") == "double")

    def sturdy(self, face: str) -> bool:
        """Whether this block's face on side `face` is a full square, which a vine, a fence or a pane can join."""
        if self.full():
            return True
        if self.kind == "stairs":
            return face == self.state["facing"] or face == ("down" if self.state["half"] == "bottom" else "up")
        if self.kind == "slab":
            return face == ("down" if self.state["type"] == "bottom" else "up")
        return False

    def group(self) -> str | None:
        """The connecting family of a fence, pane or wall; None for anything else."""
        if self.kind == "fence":
            return "nether_fence" if self.name == "nether_brick_fence" else "fence"
        if self.kind == "pane" and "north" in self.table:  # glass panes and iron bars, not chains
            return "pane"
        if self.kind == "wall":
            return "wall"
        return None


def spell(name: str, props: dict[str, str]) -> str:
    """``minecraft:name[k=v,...]`` with the states that differ from the game's default, sorted."""
    table = blocks.MC_STATES.get(name, {})
    kept = sorted((k, v) for k, v in props.items() if table[k][0] != v)
    return "minecraft:" + name + ("[" + ",".join(f"{k}={v}" for k, v in kept) + "]" if kept else "")


def export_states(build) -> tuple[np.ndarray, list[str]]:
    """The build as Minecraft 1.20.1 block states: an index grid ``[x, y, z]`` and its palette of state strings
    (``minecraft:oak_stairs[facing=east,shape=outer_left]``), in order of first appearance in the schematic."""
    grid = build.grid
    X, Y, Z = grid.shape
    info = [_Block(s) for s in build.palette]
    ground = _Block("dirt")  # layer y = 0 rests on the ground
    strings: dict[str, int] = {}
    out = np.zeros(grid.shape, np.int32)

    def sid(name: str, props: dict[str, str]) -> int:
        return strings.setdefault(spell(name, props), len(strings))

    def at(p, d: str) -> _Block:
        x, y, z = (a + s for a, s in zip(p, DIRS[d]))
        if 0 <= x < X and 0 <= y < Y and 0 <= z < Z:
            return info[grid[x, y, z]]
        return ground if y < 0 else info[0]

    def cells(ids: list[int], key=None) -> list[tuple[int, int, int]]:
        found = [tuple(p) for i in ids for p in np.argwhere(grid == i).tolist()]
        return sorted(found, key=key) if key else found

    special: dict[str, list[int]] = {}
    for i, b in enumerate(info):
        if b.group():
            cat = "wall" if b.group() == "wall" else "connect"
        elif b.kind in ("gate", "stairs"):
            cat = b.kind
        elif b.name in ("vine", "glow_lichen", "scaffolding", "cave_vines"):
            cat = "vine" if b.name == "glow_lichen" else b.name
        elif b.kind == "deco" and set(b.table.get("half", ())) == {"lower", "upper"}:
            cat = "tall"
        else:
            props = {**b.props, "persistent": "true"} if b.kind == "leaves" else b.props
            out[grid == i] = sid(b.mc, props)
            continue
        special.setdefault(cat, []).append(i)
    get = special.get

    def joins(b: _Block, p, d: str) -> bool:
        n = at(p, d)
        if n.name == AIR:
            return False
        if n.group() in JOINS[b.group()]:
            return True
        if n.kind == "gate" and b.group() != "pane":  # a gate joins the fences and walls along its span
            return (n.state["facing"] in NS) == (d not in NS)
        if n.kind == "leaves" or n.name in NO_CONNECT:
            return False
        return n.sturdy(OPPOSITE[d])

    for p in cells(get("connect", [])):
        b = info[grid[p]]
        out[p] = sid(b.mc, {**b.props, **{d: str(joins(b, p, d)).lower() for d in FACINGS}})

    walls: dict[tuple, dict[str, str]] = {}
    for p in cells(get("wall", []), key=lambda p: -p[1]):  # top down: a wall's post depends on the wall above
        b, above, up_p = info[grid[p]], at(p, "up"), (p[0], p[1] + 1, p[2])
        covers = above.full() or (above.kind == "slab" and above.state["type"] != "top") or (
            above.kind == "stairs" and above.state["half"] == "bottom") or above.name.endswith("_carpet") or (
            above.name in ("snow", "daylight_detector", "lily_pad"))
        sides = {}
        for d in FACINGS:
            if not joins(b, p, d):
                sides[d] = "none"
            elif covers or walls.get(up_p, {}).get(d, "none") != "none":
                sides[d] = "tall"
            else:
                sides[d] = "low"
        none = {d: sides[d] == "none" for d in FACINGS}
        if walls.get(up_p, {}).get("up") == "true":
            up = True
        elif all(none.values()) or none["north"] != none["south"] or none["east"] != none["west"]:
            up = True  # a lone post, an end, a corner or a tee
        elif sides["north"] == sides["south"] == "tall" or sides["east"] == sides["west"] == "tall":
            up = False
        else:  # a straight run or a crossing: a post only under something that sits on it
            up = covers or (above.name in POST_ABOVE and above.state.get("hanging", "false") == "false")
        walls[p] = {**sides, "up": str(up).lower()}
        out[p] = sid(b.mc, {**b.props, **walls[p]})

    for p in cells(get("gate", [])):  # a gate between two walls drops to their height
        b = info[grid[p]]
        span = ("east", "west") if b.state["facing"] in NS else NS
        out[p] = sid(b.mc, {**b.props, "in_wall": str(any(at(p, d).kind == "wall" for d in span)).lower()})

    for p in cells(get("stairs", [])):  # StairBlock.getStairsShape
        b = info[grid[p]]
        f, half = b.state["facing"], b.state["half"]

        def turns(n: _Block) -> bool:
            return n.kind == "stairs" and n.state["half"] == half and (n.state["facing"] in NS) != (f in NS)

        def can_take(d: str) -> bool:
            n = at(p, d)
            return n.kind != "stairs" or n.state["facing"] != f or n.state["half"] != half

        front, back, shape = at(p, f), at(p, OPPOSITE[f]), "straight"
        if turns(front) and can_take(OPPOSITE[front.state["facing"]]):
            shape = "outer_left" if front.state["facing"] == CCW[f] else "outer_right"
        elif turns(back) and can_take(back.state["facing"]):
            shape = "inner_left" if back.state["facing"] == CCW[f] else "inner_right"
        out[p] = sid(b.mc, {**b.props, "shape": shape})

    hung: dict[tuple, set] = {}
    for p in cells(get("vine", []), key=lambda p: -p[1]):  # top down: a vine with no wall hangs from the one above
        b = info[grid[p]]
        f = b.explicit.get("facing")
        wall = OPPOSITE[f] if f in FACINGS else "south"  # the toolkit's facing points away from the wall, as a ladder's
        held = [d for d in FACINGS if at(p, d).sturdy(OPPOSITE[d])]
        faces = {wall} if wall in held else set(held)
        up, down = at(p, "up").sturdy("down"), at(p, "down").sturdy("up")
        if b.name == "vine":
            if not faces and not up:
                faces = set(hung.get((p[0], p[1] + 1, p[2]), ()))
            props = {**{d: str(d in faces).lower() for d in FACINGS}, "up": str(up).lower()}
            ok = bool(faces) or up
        else:  # glow lichen covers its wall, else every wall beside it, else the ceiling, else the floor
            faces = faces or ({"up"} if up else {"down"} if down else set())
            props = {d: str(d in faces).lower() for d in DIRS}
            ok = bool(faces)
        hung[p] = faces
        out[p] = sid(b.mc, {**b.props, **props}) if ok else sid(AIR, {})

    scaffold = {p: 7 for p in cells(get("scaffolding", []))}
    changed = True
    while changed:  # ScaffoldingBlock.getDistance, relaxed to a fixed point
        changed = False
        for p in scaffold:
            below = (p[0], p[1] - 1, p[2])
            dist = scaffold[below] if below in scaffold else 0 if at(p, "down").sturdy("up") else 7
            for d in FACINGS:
                q = tuple(a + s for a, s in zip(p, STEP[d]))
                if q in scaffold:
                    dist = min(dist, scaffold[q] + 1)
            if dist < scaffold[p]:
                scaffold[p], changed = dist, True
    for p, dist in scaffold.items():
        bottom = dist > 0 and (p[0], p[1] - 1, p[2]) not in scaffold
        out[p] = sid("scaffolding", {"distance": str(dist), "bottom": str(bottom).lower()})

    for p in cells(get("cave_vines", [])):  # stems down to one tip at the bottom
        b = info[grid[p]]
        if at(p, "down").name == "cave_vines":
            out[p] = sid("cave_vines_plant", {k: v for k, v in b.props.items() if k == "berries"})
        else:
            out[p] = sid("cave_vines", {**b.props, "age": CAVE_VINES_AGE})

    paired: set = set()
    for p in cells(get("tall", []), key=lambda p: p[1]):  # bottom up: each lower half gets the cell above
        b = info[grid[p]]
        if p in paired or b.explicit.get("half") == "upper":
            if p not in paired:
                out[p] = sid(b.mc, b.props)
            continue
        rest = {k: v for k, v in b.props.items() if k != "half"}
        up_p = (p[0], p[1] + 1, p[2])
        if p[1] + 1 < Y and at(p, "up").name in (AIR, b.name):
            out[p] = sid(b.mc, {**rest, "half": "lower"})
            out[up_p] = sid(b.mc, {**rest, "half": "upper"})
            paired.add(up_p)
        elif b.name in SHORT:
            out[p] = sid(SHORT[b.name], {})
        else:
            out[p] = sid(b.mc, {**rest, "half": "lower"})  # no room above: the lower half alone

    # Palette in order of first appearance, so the file depends only on the blocks, not on how they were placed.
    flat = np.transpose(out, (1, 2, 0)).ravel()
    uniq, first = np.unique(flat, return_index=True)
    order = uniq[np.argsort(first)]
    remap = np.zeros(len(strings), np.int32)
    remap[order] = np.arange(len(order), dtype=np.int32)
    names = list(strings)
    return remap[out], [names[o] for o in order]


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


def write_schem(build, path: Path) -> Path:
    X, Y, Z = build.size
    grid, states = export_states(build)
    palette = b"".join(_tag(3, s, struct.pack(">i", i)) for i, s in enumerate(states)) + b"\x00"
    data = _varints(np.transpose(grid, (1, 2, 0)).ravel())  # index = x + z*W + y*W*L
    body = (
        _tag(3, "Version", struct.pack(">i", 2))
        + _tag(3, "DataVersion", struct.pack(">i", DATA_VERSION))
        + _tag(2, "Width", struct.pack(">h", X))
        + _tag(2, "Height", struct.pack(">h", Y))
        + _tag(2, "Length", struct.pack(">h", Z))
        + _tag(3, "PaletteMax", struct.pack(">i", len(states)))
        + _tag(10, "Palette", palette)
        + _tag(7, "BlockData", struct.pack(">i", len(data)) + data)
        + b"\x00"
    )
    Path(path).write_bytes(gzip.compress(_tag(10, "Schematic", body), mtime=0))  # mtime=0: byte-reproducible
    return Path(path)
