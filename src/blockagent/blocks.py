"""The block catalogue: names, shapes and states.

A block is written the way Minecraft writes it: ``oak_planks``, ``oak_stairs[facing=north,half=top]``. The catalogue
gives every name a *kind* (its shape class), which decides how it is drawn and how the player in `check` treats it:

    cube, glass, leaves   a full block: stops the player, can be stood on
    slab, stairs          part of a block: treated as a full block by the player, a step of one is always climbable
    fence, wall, pane     thin barrier: stops the player
    door, gate, trapdoor  openable: the player passes through; a trapdoor can also be stood on
    climb                 ladder or vine: the player passes through and can climb it
    thin, deco, liquid    carpet, torch, flower, water: the player passes through
"""

from __future__ import annotations

import difflib
import json
from pathlib import Path

AIR = "air"
CATALOG: dict[str, dict] = json.loads((Path(__file__).parent / "_data" / "blocks.json").read_text())

FACINGS = ("north", "east", "south", "west")
#: Unit step for each facing. x is east, y is up, z is south.
STEP = {"north": (0, 0, -1), "east": (1, 0, 0), "south": (0, 0, 1), "west": (-1, 0, 0)}
OPPOSITE = {"north": "south", "south": "north", "east": "west", "west": "east"}

#: Every state property each block has in Minecraft 1.20.1, its legal values with the game's default first, generated
#: by scripts/make_states.py. `RENAMED` maps the catalogue names that 1.20.1 lacks to the block exported instead.
_MC = json.loads((Path(__file__).parent / "_data" / "states.json").read_text())
MC_STATES: dict[str, dict[str, tuple[str, ...]]] = {
    n: {k: tuple(v) for k, v in p.items()} for n, p in _MC["blocks"].items()
}
RENAMED: dict[str, str] = _MC["renamed"]

#: The properties a build sets itself; the rest (connections, stair corners, leaf decay, waterlogging) the exporter
#: computes from the neighbours or leaves at the game's default.
SETTABLE = ("facing", "half", "type", "open", "hinge", "axis", "face", "attachment", "hanging", "lit", "layers")

#: The states each kind accepted before states were taken per block; the first value is the default. Some are not
#: real Minecraft states (a facing on a torch, a flower or a vine). With `LEGACY_STATES` on, `parse` still accepts
#: them and `rotate` fills and turns them as it always did, so an existing build.py makes the same grid; the exporter
#: drops or translates them (a vine's facing picks the wall it hangs on). With it off, a block accepts and `rotate`
#: fills only the states it really has.
LEGACY_STATES = True
LEGACY: dict[str, dict[str, tuple[str, ...]]] = {
    "stairs": {"facing": FACINGS, "half": ("bottom", "top")},
    "slab": {"type": ("bottom", "top", "double")},
    "door": {"facing": FACINGS, "half": ("lower", "upper"), "open": ("false", "true"), "hinge": ("left", "right")},
    "trapdoor": {"facing": FACINGS, "half": ("bottom", "top"), "open": ("false", "true")},
    "gate": {"facing": FACINGS, "open": ("false", "true")},
    "climb": {"facing": FACINGS},
    "deco": {"facing": FACINGS + ("up",)},
}
AXIS = {"axis": ("y", "x", "z")}
STATES = LEGACY  # the old name

STOPS = frozenset({"cube", "glass", "leaves", "slab", "stairs", "fence", "wall", "pane"})  # blocks movement
SUPPORTS = STOPS | {"trapdoor"}  # can be stood on
ENCLOSES = STOPS | {"door", "gate", "trapdoor"}  # counts as wall or roof around a room


class UnknownBlock(ValueError):
    """A block name or state the catalogue does not have."""


def mc_name(name: str) -> str:
    """The 1.20.1 block a catalogue name is exported as."""
    return RENAMED.get(name, name)


def real_states(name: str) -> dict[str, tuple[str, ...]]:
    """The settable states a block has in Minecraft, legal values only, default first."""
    mc = MC_STATES[mc_name(name)]
    return {k: mc[k] for k in SETTABLE if k in mc}


def legacy_states(name: str) -> dict[str, tuple[str, ...]]:
    """The states the block's kind accepted before per-block states (empty with `LEGACY_STATES` off)."""
    if not LEGACY_STATES:
        return {}
    kind = CATALOG[name]["kind"]
    if kind == "cube" and (name.endswith(("_log", "_pillar", "_wood")) or name in ("hay_block", "bone_block")):
        return AXIS
    return LEGACY.get(kind, {})


def _states(name: str) -> dict[str, tuple[str, ...]]:
    """Every state `parse` accepts for a block, default first: its real states, plus the legacy ones."""
    out = dict(real_states(name))
    for k, v in legacy_states(name).items():
        extra = tuple(x for x in out.get(k, ()) if x not in v)
        out[k] = v + extra  # the legacy default stays the default, so canonical spellings do not change
    return out


def parse(spec: str) -> tuple[str, dict[str, str]]:
    """``"oak_stairs[facing=north]"`` -> ``("oak_stairs", {"facing": "north"})``, validated against the catalogue."""
    text = str(spec).strip().lower()
    head, _, tail = text.partition("[")
    name = head.strip().removeprefix("minecraft:")
    if name == AIR:
        return AIR, {}
    if name not in CATALOG:
        close = difflib.get_close_matches(name, CATALOG, n=6, cutoff=0.5)
        hint = f"; closest: {', '.join(close)}" if close else ""
        raise UnknownBlock(f"unknown block {name!r}{hint}. Search with find({name.split('_')[-1]!r}).")
    props: dict[str, str] = {}
    allowed = _states(name)
    for part in tail.rstrip("]").split(","):
        if not part.strip():
            continue
        key, _, value = (s.strip() for s in part.partition("="))
        if key not in allowed:
            real = real_states(name)
            raise UnknownBlock(
                f"{name} has no state {key!r}; it accepts "
                + (", ".join(f"{k}={'|'.join(v)}" for k, v in real.items()) or "no states")
            )
        if value not in allowed[key]:
            raise UnknownBlock(f"{name}[{key}={value}]: {key} must be one of {', '.join(allowed[key])}")
        props[key] = value
    return name, props


def canonical(spec: str) -> str:
    """The one spelling of a block state: states sorted, defaults left out."""
    name, props = parse(spec)
    if name == AIR:
        return AIR
    defaults = {k: v[0] for k, v in _states(name).items()}
    kept = {k: v for k, v in props.items() if defaults.get(k) != v}
    return name + ("[" + ",".join(f"{k}={v}" for k, v in sorted(kept.items())) + "]" if kept else "")


def state(spec: str) -> tuple[str, dict[str, str]]:
    """Name and the full set of states of a block, defaults filled in."""
    name, props = parse(spec)
    if name == AIR:
        return AIR, {}
    return name, {**{k: v[0] for k, v in _states(name).items()}, **props}


def with_state(spec: str, **props: str) -> str:
    """The same block with some states changed: ``with_state("oak_stairs", facing="east")``."""
    name, old = parse(spec)
    merged = {**old, **{k: str(v).lower() for k, v in props.items()}}
    return canonical(name + "[" + ",".join(f"{k}={v}" for k, v in merged.items()) + "]")


def kind(spec: str) -> str:
    """The shape class of a block (see the module docstring); ``"air"`` for air."""
    name = str(spec).partition("[")[0]
    return AIR if name == AIR else CATALOG[name]["kind"]


def find(query: str = "", kind: str | None = None, limit: int = 40) -> list[str]:
    """Block names matching every word of `query`, shortest first: ``find("spruce")``, ``find("stairs brick")``."""
    words = str(query).lower().replace("_", " ").split()
    hits = [
        n for n, e in CATALOG.items() if all(w in n for w in words) and (kind is None or e["kind"] == kind)
    ]
    return sorted(hits, key=lambda n: (len(n), n))[:limit]


def describe(spec: str) -> dict:
    """What the catalogue knows about a block: kind, accepted states, colour, flags."""
    name, _ = parse(spec)
    e = CATALOG[name]
    return {
        "name": name,
        "kind": e["kind"],
        "states": {k: list(v) for k, v in real_states(name).items()},
        "rgb_top": tuple(e["top"]),
        "rgb_side": tuple(e["side"]),
        "falls": bool(e.get("gravity")),
        "light": bool(e.get("light")),
    }


def rotate(spec: str, quarter_turns: int) -> str:
    """The block state after turning the build clockwise (seen from above) by quarter turns.

    A state the block leaves at its default is filled in first, so an unset facing turns too: from the legacy states
    while `LEGACY_STATES` is on (as before per-block states), from the block's real states once it is off."""
    name, props = parse(spec)
    q = quarter_turns % 4
    if name == AIR or not q:
        return canonical(spec)
    fill = legacy_states(name) if LEGACY_STATES else real_states(name)
    props = {**{k: v[0] for k, v in fill.items()}, **props}
    if props.get("facing") in FACINGS:
        props["facing"] = FACINGS[(FACINGS.index(props["facing"]) + q) % 4]
    if q % 2 and props.get("axis") in ("x", "z"):
        props["axis"] = "z" if props["axis"] == "x" else "x"
    if not props:
        return canonical(spec)
    return canonical(name + "[" + ",".join(f"{k}={v}" for k, v in props.items()) + "]")
