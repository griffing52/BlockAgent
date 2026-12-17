"""`check`: is this build a house a player can use, and if not, where exactly is it wrong.

The checks are the ones a player notices in the first minute: blocks hanging in the air, sand with nothing under it,
a door that opens onto a wall, no way in, a floor with no stairs to it. Every finding carries the coordinates that
need changing.

The walk: a player is one block wide and two tall. Starting anywhere on the ground around the build, the player
walks, steps up one block, drops up to three, climbs ladders and vines, and passes doors, gates and trapdoors.
A cell is *inside* when it has a roof somewhere above it and walls in at least three of the four directions.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

import numpy as np

from . import blocks
from .blocks import AIR, ENCLOSES, OPPOSITE, STEP, STOPS, SUPPORTS
from .build import Build

PAD = 2  # air margin around the build in x and z, where the walk starts
DROP = 3  # the deepest fall the player takes
ROOM = 6  # standing cells that make a room worth reporting
BIG_ROOM = 24  # unreached standing cells that are an error even when the room is empty


@dataclass
class Finding:
    level: str  # "error" fails the check; "warn" does not
    code: str
    message: str
    at: tuple[int, int, int] | None = None
    box: tuple[tuple[int, int, int], tuple[int, int, int]] | None = None

    def __str__(self) -> str:
        where = f" at {self.at}" if self.at else ""
        span = f" [box {self.box[0]}..{self.box[1]}]" if self.box else ""
        return f"{self.level.upper():5s} {self.code}{where}{span}: {self.message}"

    def as_dict(self) -> dict:
        return {"level": self.level, "code": self.code, "message": self.message, "at": self.at, "box": self.box}


class CheckError(Exception):
    """Raised by ``check(build, strict=True)`` when the build has errors; ``.report`` holds them."""

    def __init__(self, report: "Report"):
        super().__init__("\n" + str(report))
        self.report = report


@dataclass
class Report:
    findings: list[Finding] = field(default_factory=list)
    stats: dict = field(default_factory=dict)
    #: Standing cells the player reached, and cells that count as inside; both shaped like the build's grid.
    reached: np.ndarray | None = None
    inside: np.ndarray | None = None

    @property
    def errors(self) -> list[Finding]:
        return [f for f in self.findings if f.level == "error"]

    @property
    def warnings(self) -> list[Finding]:
        return [f for f in self.findings if f.level == "warn"]

    @property
    def ok(self) -> bool:
        return not self.errors

    def __str__(self) -> str:
        s = self.stats
        head = (f"{'PASS' if self.ok else 'FAIL'}: {len(self.errors)} errors, {len(self.warnings)} warnings | "
                f"{s.get('blocks', 0)} blocks, {s.get('rooms', 0)} rooms, {s.get('doors', 0)} doors, "
                f"{s.get('inside_reached', 0)}/{s.get('inside_standing', 0)} inside floor cells reached")
        return "\n".join([head] + [str(f) for f in self.findings])

    def as_dict(self) -> dict:
        return {"ok": self.ok, "stats": self.stats, "findings": [f.as_dict() for f in self.findings]}


def _box(mask: np.ndarray):
    pts = np.argwhere(mask)
    return tuple(pts.min(0).tolist()), tuple(pts.max(0).tolist())


def _first(mask: np.ndarray) -> tuple[int, int, int]:
    return tuple(np.argwhere(mask)[0].tolist())  # type: ignore[return-value]


def _beyond(e: np.ndarray, axis: int, forward: bool) -> np.ndarray:
    """True where some True cell of `e` lies strictly beyond this one along `axis`."""
    f = e if not forward else np.flip(e, axis)
    seen = np.logical_or.accumulate(f, axis)
    shifted = np.zeros_like(seen)
    idx_to = [slice(None)] * 3
    idx_from = [slice(None)] * 3
    idx_to[axis], idx_from[axis] = slice(1, None), slice(None, -1)
    shifted[tuple(idx_to)] = seen[tuple(idx_from)]
    return shifted if not forward else np.flip(shifted, axis)


def _dilate(m: np.ndarray) -> np.ndarray:
    out = m.copy()
    for ax in range(3):
        a = out.copy()
        s_to, s_from = [slice(None)] * 3, [slice(None)] * 3
        s_to[ax], s_from[ax] = slice(1, None), slice(None, -1)
        a[tuple(s_to)] |= out[tuple(s_from)]
        a[tuple(s_from)] |= out[tuple(s_to)]
        out = a
    return out


def _components(mask: np.ndarray) -> list[np.ndarray]:
    """26-connected components of a boolean grid, largest first."""
    left, out = mask.copy(), []
    while left.any():
        comp = np.zeros_like(left)
        comp[_first(left)] = True
        while True:
            grown = _dilate(comp) & left
            if grown.sum() == comp.sum():
                break
            comp = grown
        out.append(comp)
        left &= ~comp
    return sorted(out, key=lambda c: -int(c.sum()))


class _Walk:
    """Padded masks and the player's moves. Index ``(x + PAD, y + 1, z + PAD)``; layer 0 is the ground."""

    def __init__(self, build: Build):
        kinds = build.kinds()
        X, Y, Z = build.size
        shape = (X + 2 * PAD, Y + 4, Z + 2 * PAD)
        core = (slice(PAD, PAD + X), slice(1, 1 + Y), slice(PAD, PAD + Z))

        def padded(names) -> np.ndarray:
            m = np.zeros(shape, bool)
            m[core] = np.isin(kinds, list(names))
            return m

        self.core, self.shape = core, shape
        self.stop = padded(STOPS)
        self.support = padded(SUPPORTS)
        self.climb = padded({"climb"})
        self.encloses = padded(ENCLOSES)
        self.stop[:, 0, :] = True
        self.support[:, 0, :] = True
        free = ~self.stop
        self.free = free
        stand = np.zeros(shape, bool)
        stand[:, 1:-1, :] = free[:, 1:-1, :] & free[:, 2:, :] & (self.support[:, :-2, :] | self.climb[:, 1:-1, :])
        self.stand = stand

    def moves(self, p: tuple[int, int, int]):
        x, y, z = p
        stand, free, climb = self.stand, self.free, self.climb
        X, Y, Z = self.shape
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = x + dx, z + dz
            if not (0 <= nx < X and 0 <= nz < Z):
                continue
            if stand[nx, y, nz]:
                yield (nx, y, nz)
            if y + 2 < Y and stand[nx, y + 1, nz] and free[x, y + 2, z]:
                yield (nx, y + 1, nz)
            if free[nx, y, nz] and free[nx, y + 1, nz]:
                for k in range(1, DROP + 1):
                    if y - k < 1 or not free[nx, y - k, nz]:
                        break
                    if stand[nx, y - k, nz]:
                        yield (nx, y - k, nz)
                        break
        if y + 1 < Y and stand[x, y + 1, z] and (climb[x, y, z] or climb[x, y + 1, z]):
            yield (x, y + 1, z)
        if y > 1 and stand[x, y - 1, z] and climb[x, y - 1, z]:
            yield (x, y - 1, z)

    def flood(self, seeds, within: np.ndarray | None = None) -> np.ndarray:
        seen = np.zeros(self.shape, bool)
        queue = deque()
        for s in seeds:
            if not seen[s]:
                seen[s] = True
                queue.append(s)
        while queue:
            for q in self.moves(queue.popleft()):
                if not seen[q] and (within is None or within[q]):
                    seen[q] = True
                    queue.append(q)
        return seen

    def outside_seeds(self):
        edge = np.zeros(self.shape, bool)
        edge[0, :, :] = edge[-1, :, :] = edge[:, :, 0] = edge[:, :, -1] = True
        return [tuple(p) for p in np.argwhere(edge & self.stand).tolist()]

    def unpad(self, m: np.ndarray) -> np.ndarray:
        return m[self.core]


def _out(p) -> tuple[int, int, int]:
    """Padded index -> build coordinate."""
    return (int(p[0]) - PAD, int(p[1]) - 1, int(p[2]) - PAD)


def check(build: Build, strict: bool = False, door_facing: bool = True, start: str = "ground") -> Report:
    """Check a build and return a `Report`; ``print(report)`` lists every finding with its coordinates.

    ``report.ok`` is True when there are no errors. With ``strict=True`` errors raise `CheckError` instead.
    ``door_facing=False`` skips the test that a door's facing matches the opening it stands in.
    ``start="anywhere"`` lets the player begin on any standing cell that is not inside, instead of on the ground
    around the build; use it for builds cut out of a world, whose surroundings are missing."""
    rep = Report()
    add = lambda *a, **k: rep.findings.append(Finding(*a, **k))  # noqa: E731
    occ = build.grid > 0
    kinds = build.kinds()
    rep.stats = {"blocks": int(occ.sum()), "distinct_blocks": len(build.blocks()), "size": list(build.size)}
    if not occ.any():
        add("error", "empty", "the build has no blocks")
        return _finish(rep, strict)
    lo, hi = build.bounds()
    rep.stats["bounds"] = [list(lo), list(hi)]
    if lo[1] > 0:
        add("error", "not_on_ground", f"the lowest block is at y={lo[1]}; the build must rest on y=0", at=lo)

    # Blocks that hang in the air: not connected, even diagonally, to anything resting on y=0.
    grounded = np.zeros_like(occ)
    grounded[:, 0, :] = occ[:, 0, :]
    while True:
        grown = _dilate(grounded) & occ
        if grown.sum() == grounded.sum():
            break
        grounded = grown
    floating = occ & ~grounded
    if floating.any() and lo[1] == 0:
        comps = _components(floating)
        for c in comps[:5]:
            names = ", ".join(sorted({build.get(p).partition('[')[0] for p in np.argwhere(c)[:20].tolist()})[:3])
            add("error", "floating", f"{int(c.sum())} blocks ({names}) touch nothing that reaches the ground",
                at=_first(c), box=_box(c))
        if len(comps) > 5:
            add("error", "floating", f"{len(comps) - 5} more floating groups not listed")

    # Sand, gravel and the like fall unless something holds them.
    falls = np.isin(build.grid, [i for i, s in enumerate(build.palette)
                                 if s != AIR and blocks.CATALOG[s.partition("[")[0]].get("gravity")])
    if falls.any():
        held = np.ones_like(occ)
        held[:, 1:, :] = np.isin(kinds[:, :-1, :], list(SUPPORTS))
        loose = falls & ~held
        if loose.any():
            pts = np.argwhere(loose)
            add("error", "unsupported", f"{len(pts)} falling blocks (sand, gravel, concrete powder, anvil) have "
                f"nothing under them, e.g. {', '.join(str(tuple(p)) for p in pts[:4].tolist())}",
                at=tuple(pts[0].tolist()), box=_box(loose))

    w = _Walk(build)
    lateral = sum(_beyond(w.encloses, ax, fwd).astype(np.int8) for ax in (0, 2) for fwd in (False, True))
    roofed = _beyond(w.encloses, 1, True)
    inside = w.free & roofed & (lateral >= 3)
    inside_stand = inside & w.stand
    seeds = w.outside_seeds()
    if start == "anywhere":
        seeds += [tuple(p) for p in np.argwhere(w.stand & ~inside).tolist()]
    elif start != "ground":
        raise ValueError("start must be 'ground' or 'anywhere'")
    reached = w.flood(seeds)
    rep.reached, rep.inside = w.unpad(reached), w.unpad(inside)

    # Doors.
    doors = []
    for i, s in enumerate(build.palette):
        if s != AIR and blocks.kind(s) == "door":
            name, st = blocks.state(s)
            for p in np.argwhere(build.grid == i).tolist():
                doors.append((tuple(p), name, st))
    lowers = [(p, n, st) for p, n, st in doors if st["half"] == "lower"]
    uppers = {p for p, n, st in doors if st["half"] == "upper"}
    for p, name, st in doors:
        if st["half"] == "upper" and (p[0], p[1] - 1, p[2]) not in {q for q, _, _ in lowers}:
            add("error", "door_half", f"upper half of a {name} with no lower half under it; place doors with "
                "build.door(pos, facing)", at=p)
    door_notes = []
    for p, name, st in lowers:
        x, y, z = p
        g = (x + PAD, y + 1, z + PAD)
        if (x, y + 1, z) not in uppers:
            add("error", "door_half", f"lower half of a {name} with no upper half above it; place doors with "
                "build.door(pos, facing)", at=p)
        if not w.support[g[0], g[1] - 1, g[2]]:
            add("error", "door_floating", f"the {name} has no solid block under it", at=p)

        def side(direction: str):
            """(feet cell, walkable, drop to the floor there, the cell that blocks it)."""
            dx, _, dz = STEP[direction]
            c = (g[0] + dx, g[1], g[2] + dz)
            block = next((q for q in (c, (c[0], c[1] + 1, c[2])) if not w.free[q]), None)
            drop = 0
            while block is None and c[1] - drop >= 1 and not w.stand[c[0], c[1] - drop, c[2]]:
                drop += 1
            return _out(c), block is None, drop, None if block is None else _out(block)

        f = st["facing"]
        front, back = side(f), side(OPPOSITE[f])
        turned = "east" if f in ("north", "south") else "north"
        across = side(turned), side(OPPOSITE[turned])
        if not (front[1] and back[1]):
            blocked = "; ".join(
                f"{lbl} it, {c} is free" if ok
                else f"{lbl} it, {q} holds {build.get(q) if _in(build, q) else 'the edge of the grid'}"
                for lbl, (c, ok, _, q) in (("in front of", front), ("behind", back)))
            if across[0][1] and across[1][1]:
                if door_facing:
                    add("error", "door_sideways", f"the {name} faces {f} but its opening runs {turned}-"
                        f"{OPPOSITE[turned]} ({blocked}); use facing={turned!r} or {OPPOSITE[turned]!r}", at=p)
            else:
                add("error", "door_blocked", f"the {name} facing {f} cannot be walked through: {blocked}. Clear "
                    "two blocks of height on both sides", at=p)
        else:
            for lbl, (c, _, drop, _q) in (("in front of", front), ("behind", back)):
                if drop >= 2:
                    add("error", "door_step", f"the {name} opens onto a drop of {drop} blocks at {c} ({lbl} it); "
                        "add steps or raise the ground there", at=p)
        door_notes.append((p, bool(reached[g])))

    # Rooms: groups of inside standing cells the player can move between.
    rooms, left = [], inside_stand.copy()
    while left.any():
        seed = tuple(np.argwhere(left)[0].tolist())
        comp = w.flood([seed], within=inside_stand)
        left &= ~comp
        if comp.sum() >= ROOM:
            rooms.append(comp)
    n_inside, n_reached = int(inside_stand.sum()), int((inside_stand & reached).sum())
    rep.stats.update(doors=len(lowers), rooms=len(rooms), inside_standing=n_inside, inside_reached=n_reached,
                     floors=sorted({int(y) - 1 for r in rooms for y in np.unique(np.argwhere(r)[:, 1])
                                    if (r[:, y, :]).sum() >= ROOM}))

    open_sky = w.stand & ~roofed & (lateral == 4)
    if not rooms:
        msg = "there is no room: no roofed space with walls where a player can stand with two blocks of headroom"
        if open_sky.any():
            msg += (f". {int(open_sky.sum())} floor cells have walls on all four sides but no roof over them, "
                    f"e.g. {_out(_first(open_sky))}")
        add("error", "no_room", msg, **({"box": _obox(open_sky)} if open_sky.any() else {}))
    elif not n_reached:
        notes = "; ".join(f"door at {p} is {'reached' if r else 'not reached'} from outside" for p, r in door_notes[:4])
        if not door_notes:
            notes = "there is no door"
        ins, outs = np.argwhere(inside_stand), np.argwhere(reached)
        d = np.abs(ins[:, None, :] - outs[None, ::max(1, len(outs) // 400), :]).sum(-1)
        i, j = np.unravel_index(int(d.argmin()), d.shape)
        near_in, near_out = _out(ins[i]), _out(outs[::max(1, len(outs) // 400)][j])
        add("error", "not_enterable", f"a player walking from outside cannot get inside ({notes}). The closest the "
            f"player gets is {near_out}; the nearest inside floor cell is {near_in}. Open a way between them: a "
            "door or a gap one wide and two tall, at a height the player can step to", at=near_in)
    else:
        used = np.pad(np.isin(kinds, ["glass", "pane", "door", "deco", "thin", "climb", "trapdoor", "gate"]),
                      ((PAD, PAD), (1, 3), (PAD, PAD)))
        for r in rooms:
            if (r & reached).any():
                continue
            (a, b) = _obox(r)
            floor_y = int(np.bincount(np.argwhere(r)[:, 1]).argmax()) - 1
            head = r.copy()
            head[:, 1:, :] |= r[:, :-1, :]
            # Windows, a door or furnishing mean someone is meant to be in here; so does a whole floor's worth
            # of standing room, which is an upper storey with no way up rather than a roof void.
            if (_dilate(head) & used).any() or int(r.sum()) >= BIG_ROOM:
                add("error", "room_unreachable", f"a room of {int(r.sum())} floor cells at y={floor_y} cannot be "
                    "reached from the rest of the build; add a door, stairs (build.stairs) or a ladder to it",
                    at=_out(_first(r)), box=(a, b))
            else:
                add("warn", "sealed_space", f"an empty sealed space of {int(r.sum())} floor cells at y={floor_y} "
                    "(an attic or a wall cavity?) cannot be reached", at=_out(_first(r)), box=(a, b))
    if open_sky.any() and rooms:
        add("warn", "open_to_sky", f"{int(open_sky.sum())} floor cells have walls on all four sides but no roof, "
            f"e.g. {_out(_first(open_sky))}; ignore if this is a courtyard or balcony", box=_obox(open_sky))

    low = np.zeros(w.shape, bool)
    low[:, 1:-1, :] = (w.free[:, 1:-1, :] & w.stop[:, 2:, :] & w.support[:, :-2, :]
                       & roofed[:, 1:-1, :] & (lateral[:, 1:-1, :] >= 3))
    if low.sum() >= max(ROOM, 0.25 * n_inside):
        add("warn", "low_ceiling", f"{int(low.sum())} inside floor cells have only one block of headroom, e.g. "
            f"{_out(_first(low))}; the player needs two", box=_obox(low))

    kindset = set(np.unique(kinds).tolist())
    if rooms and not (kindset & {"glass", "pane"}):
        add("warn", "no_windows", "no glass or glass pane anywhere in the build")
    if rooms and not any(s != AIR and blocks.CATALOG[s.partition("[")[0]].get("light") for s in build.palette):
        add("warn", "no_light", "no light source (torch, lantern, glowstone...) anywhere in the build")
    if rooms and not lowers:
        add("warn", "no_door", "the build has no door; the way in is an open gap")
    return _finish(rep, strict)


def _in(build: Build, p) -> bool:
    return all(0 <= v < s for v, s in zip(p, build.size))


def _obox(mask: np.ndarray):
    a, b = _box(mask)
    return _out(a), _out(b)


def _finish(rep: Report, strict: bool) -> Report:
    if strict and not rep.ok:
        raise CheckError(rep)
    return rep
