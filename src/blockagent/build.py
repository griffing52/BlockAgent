"""`Build`: a block grid with placement helpers.

Coordinates are ``(x, y, z)`` with x east, y up and z south, as in Minecraft, so north is -z. The grid starts at
``(0, 0, 0)``; layer ``y = 0`` rests on the ground. Every region is given by two opposite corners, both inclusive.
Placing outside the grid raises `OutOfBounds` with the offending coordinate.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Iterable, Sequence

import numpy as np

from . import blocks
from .blocks import AIR, FACINGS, OPPOSITE, STEP

Pos = Sequence[int]
MAX_SIDE = 64


class OutOfBounds(ValueError):
    """A coordinate outside the build's grid."""


class Build:
    """A mutable grid of blocks. ``size`` is ``(x, y, z)``; each side is at most 64."""

    def __init__(self, name: str = "build", size: Pos = (32, 32, 32)):
        size = tuple(int(s) for s in size)
        if len(size) != 3 or min(size) < 1 or max(size) > MAX_SIDE:
            raise ValueError(f"size must be three sides between 1 and {MAX_SIDE}, got {size}")
        self.name = str(name)
        self.size = size
        self.grid = np.zeros(size, np.uint16)  # index into palette
        self.palette: list[str] = [AIR]
        self._index: dict[str, int] = {AIR: 0}

    # ------------------------------------------------------------------ basics
    def _id(self, block: str) -> int:
        hit = self._index.get(block)
        if hit is None:
            key = blocks.canonical(block)
            hit = self._index.get(key)
            if hit is None:
                hit = len(self.palette)
                self.palette.append(key)
                self._index[key] = hit
            self._index[block] = hit
        return hit

    def _inside(self, p: Pos) -> tuple[int, int, int]:
        p = tuple(int(v) for v in p)
        if len(p) != 3 or any(v < 0 or v >= s for v, s in zip(p, self.size)):
            raise OutOfBounds(f"{p} is outside the grid: x 0..{self.size[0] - 1}, y 0..{self.size[1] - 1}, "
                              f"z 0..{self.size[2] - 1}")
        return p  # type: ignore[return-value]

    def _span(self, a: Pos, b: Pos) -> tuple[slice, slice, slice]:
        a, b = self._inside(a), self._inside(b)
        return tuple(slice(min(i, j), max(i, j) + 1) for i, j in zip(a, b))  # type: ignore[return-value]

    def set(self, pos: Pos, block: str) -> None:
        """Place one block."""
        self.grid[self._inside(pos)] = self._id(block)

    def get(self, pos: Pos) -> str:
        """The block state at a position."""
        return self.palette[int(self.grid[self._inside(pos)])]

    def fill(self, a: Pos, b: Pos, block: str) -> None:
        """Fill the box between two corners."""
        self.grid[self._span(a, b)] = self._id(block)

    def clear(self, a: Pos, b: Pos) -> None:
        """Empty the box between two corners: cut a doorway, a window opening, a room."""
        self.grid[self._span(a, b)] = 0

    def replace(self, a: Pos, b: Pos, old: str, new: str) -> int:
        """Swap one block for another inside a box; returns how many changed. `old` matches by name."""
        region = self.grid[self._span(a, b)]
        name = blocks.parse(old)[0]
        ids = [i for i, s in enumerate(self.palette) if s.partition("[")[0] == name]
        mask = np.isin(region, ids)
        region[mask] = self._id(new)
        return int(mask.sum())

    def box(self, a: Pos, b: Pos, block: str, hollow: bool = True) -> None:
        """A closed box: all six faces, hollow inside unless ``hollow=False``."""
        self.fill(a, b, block)
        if hollow:
            (x0, x1), (y0, y1), (z0, z1) = (sorted(v) for v in zip(a, b))
            if x1 - x0 > 1 and y1 - y0 > 1 and z1 - z0 > 1:
                self.clear((x0 + 1, y0 + 1, z0 + 1), (x1 - 1, y1 - 1, z1 - 1))

    def walls(self, a: Pos, b: Pos, block: str) -> None:
        """The four vertical sides of a box, with no floor and no ceiling."""
        (x0, x1), (y0, y1), (z0, z1) = (sorted(v) for v in zip(a, b))
        self.fill((x0, y0, z0), (x1, y1, z0), block)
        self.fill((x0, y0, z1), (x1, y1, z1), block)
        self.fill((x0, y0, z0), (x0, y1, z1), block)
        self.fill((x1, y0, z0), (x1, y1, z1), block)

    def line(self, a: Pos, b: Pos, block: str) -> None:
        """A straight or diagonal run of blocks from `a` to `b`."""
        a, b = np.array(self._inside(a)), np.array(self._inside(b))
        n = int(np.abs(b - a).max())
        for t in range(n + 1):
            self.set(np.rint(a + (b - a) * (t / n if n else 0)).astype(int), block)

    # ----------------------------------------------------------------- helpers
    def door(self, pos: Pos, facing: str, block: str = "oak_door", open: bool = False) -> None:
        """A two-block door whose lower half is at `pos`. `facing` is the side its front faces: for a front door,
        the outside. The player in `check` walks through along that axis, so both sides must be free."""
        if facing not in FACINGS:
            raise ValueError(f"facing must be one of {FACINGS}, got {facing!r}")
        x, y, z = self._inside(pos)
        self._inside((x, y + 1, z))
        state = dict(facing=facing, open=str(bool(open)).lower())
        self.set((x, y, z), blocks.with_state(block, half="lower", **state))
        self.set((x, y + 1, z), blocks.with_state(block, half="upper", **state))

    def stairs(self, start: Pos, direction: str, steps: int, block: str = "oak_stairs", width: int = 1,
               headroom: int = 3) -> tuple[int, int, int]:
        """A flight of stairs climbing in `direction` from `start`, one block up per step. `width` extends it to the
        right of the climber. The `headroom` blocks above each step are cleared. Returns the cell the climber steps
        onto at the top (one beyond and one above the last step)."""
        dx, _, dz = STEP[direction]
        rx, rz = -dz, dx  # to the climber's right
        x, y, z = (int(v) for v in start)
        for i in range(int(steps)):
            for w in range(int(width)):
                p = (x + dx * i + rx * w, y + i, z + dz * i + rz * w)
                self.set(p, blocks.with_state(block, facing=direction))
                top = min(p[1] + int(headroom), self.size[1] - 1)
                if top > p[1]:
                    self.clear((p[0], p[1] + 1, p[2]), (p[0], top, p[2]))
        return (x + dx * steps, y + steps, z + dz * steps)

    def ladder(self, base: Pos, height: int, facing: str, block: str = "ladder") -> None:
        """A ladder `height` blocks tall from `base`. `facing` is the side the rungs face, away from the wall it
        hangs on."""
        x, y, z = (int(v) for v in base)
        for i in range(int(height)):
            self.set((x, y + i, z), blocks.with_state(block, facing=facing))

    def gable_roof(self, a: Pos, b: Pos, block: str = "oak_stairs", ridge: str = "x", gable: str | None = None,
                   cap: str | None = None) -> int:
        """A pitched roof over the rectangle `a`..`b` (its y is the eaves level; the two corners' y must match).

        Stairs rise from both long edges toward a ridge running along `ridge` ("x" or "z"). `gable` fills the two
        triangular end walls; `cap` is the block for the ridge line when the span is odd (default: the gable or
        the stair's own double slab is not guessed: give one, or the ridge is left for you to close).
        Returns the y of the highest layer placed."""
        (x0, x1), (y0, y1), (z0, z1) = (sorted(int(v) for v in pair) for pair in zip(a, b))
        if y0 != y1:
            raise ValueError("gable_roof: both corners must have the same y (the eaves level)")
        if ridge not in ("x", "z"):
            raise ValueError("ridge must be 'x' or 'z'")
        lo, hi = (z0, z1) if ridge == "x" else (x0, x1)
        y = y0
        low_face, high_face = ("south", "north") if ridge == "x" else ("east", "west")
        while lo <= hi:
            def run(v: int, blk: str) -> None:
                if ridge == "x":
                    self.fill((x0, y, v), (x1, y, v), blk)
                else:
                    self.fill((v, y, z0), (v, y, z1), blk)

            if lo == hi:
                if cap:
                    run(lo, cap)
                else:
                    y -= 1
                break
            run(lo, blocks.with_state(block, facing=low_face))
            run(hi, blocks.with_state(block, facing=high_face))
            if gable and hi - lo > 1:  # end walls under the next layers
                if ridge == "x":
                    for x in (x0, x1):
                        self.fill((x, y, lo + 1), (x, y, hi - 1), gable)
                else:
                    for z in (z0, z1):
                        self.fill((lo + 1, y, z), (hi - 1, y, z), gable)
            lo, hi, y = lo + 1, hi - 1, y + 1
            if lo > hi:
                y -= 1
            if y >= self.size[1]:
                raise OutOfBounds(f"gable_roof reaches y={y}, above the grid (y 0..{self.size[1] - 1})")
        return y

    def pyramid_roof(self, a: Pos, b: Pos, block: str = "oak_stairs", cap: str | None = None) -> int:
        """A hipped roof: rings of stairs stepping in from all four edges. Returns the y of the highest layer."""
        (x0, x1), (y0, y1), (z0, z1) = (sorted(int(v) for v in pair) for pair in zip(a, b))
        if y0 != y1:
            raise ValueError("pyramid_roof: both corners must have the same y (the eaves level)")
        y = y0
        while x0 <= x1 and z0 <= z1:
            if x0 == x1 or z0 == z1:
                if cap:
                    self.fill((x0, y, z0), (x1, y, z1), cap)
                else:
                    y -= 1
                break
            self.fill((x0, y, z0), (x1, y, z0), blocks.with_state(block, facing="south"))
            self.fill((x0, y, z1), (x1, y, z1), blocks.with_state(block, facing="north"))
            self.fill((x0, y, z0 + 1), (x0, y, z1 - 1), blocks.with_state(block, facing="east"))
            self.fill((x1, y, z0 + 1), (x1, y, z1 - 1), blocks.with_state(block, facing="west"))
            x0, x1, z0, z1, y = x0 + 1, x1 - 1, z0 + 1, z1 - 1, y + 1
            if x0 > x1 or z0 > z1:
                y -= 1
        return y

    def place(self, other: "Build", at: Pos = (0, 0, 0), rotate: int = 0, air: bool = False) -> None:
        """Stamp another build into this one with its ``(0, 0, 0)`` corner at `at`.

        `rotate` turns it clockwise seen from above by 0, 90, 180 or 270 degrees about its own corner; the rotated
        copy still occupies non-negative offsets from `at`, and stairs, doors and logs turn with it. Air in `other`
        leaves this build untouched unless ``air=True``."""
        if rotate % 90:
            raise ValueError("rotate must be 0, 90, 180 or 270")
        q = (rotate // 90) % 4
        # One clockwise quarter turn seen from above sends north to east: (x, z) -> (Z - 1 - z, x).
        g = np.rot90(other.grid, k=q, axes=(0, 2)) if q else other.grid
        lut = np.array([self._id(blocks.rotate(s, q)) for s in other.palette], np.uint16)
        x, y, z = (int(v) for v in at)
        self._inside((x, y, z))
        self._inside((x + g.shape[0] - 1, y + g.shape[1] - 1, z + g.shape[2] - 1))
        target = self.grid[x:x + g.shape[0], y:y + g.shape[1], z:z + g.shape[2]]
        stamped = lut[g]
        target[...] = stamped if air else np.where(g > 0, stamped, target)

    # ------------------------------------------------------------------ query
    def count(self) -> int:
        """How many blocks are placed."""
        return int((self.grid > 0).sum())

    def blocks(self) -> Counter:
        """Placed blocks counted by name."""
        ids, n = np.unique(self.grid[self.grid > 0], return_counts=True)
        out: Counter = Counter()
        for i, c in zip(ids.tolist(), n.tolist()):
            out[self.palette[i].partition("[")[0]] += c
        return out

    def bounds(self) -> tuple[tuple[int, int, int], tuple[int, int, int]] | None:
        """The two corners of the smallest box holding every block, or None when empty."""
        pts = np.argwhere(self.grid > 0)
        if not len(pts):
            return None
        return tuple(pts.min(0).tolist()), tuple(pts.max(0).tolist())  # type: ignore[return-value]

    def kinds(self) -> np.ndarray:
        """The grid as an array of kind names (``"air"`` where empty)."""
        lut = np.array([blocks.kind(s) for s in self.palette], dtype=object)
        return lut[self.grid]

    def positions(self, name: str) -> list[tuple[int, int, int]]:
        """Every position holding the named block, whatever its state."""
        ids = [i for i, s in enumerate(self.palette) if s.partition("[")[0] == name]
        return [tuple(p) for p in np.argwhere(np.isin(self.grid, ids)).tolist()]

    def copy(self) -> "Build":
        out = Build(self.name, self.size)
        out.grid = self.grid.copy()
        out.palette = list(self.palette)
        out._index = dict(self._index)
        return out

    # --------------------------------------------------------------------- io
    def write(self, path: str | Path) -> Path:
        """Save the build. ``.npz`` keeps the grid and palette (read back with `Build.load`); ``.schem`` is a
        Sponge schematic that WorldEdit pastes into a world."""
        path = Path(path)
        if path.suffix == ".schem":
            from .export import write_schem

            return write_schem(self, path)
        if path.suffix != ".npz":
            raise ValueError("write to a .npz or a .schem file")
        np.savez_compressed(path, grid=self.grid, palette=np.array(self.palette), name=np.array(self.name))
        return path

    @classmethod
    def load(cls, path: str | Path) -> "Build":
        with np.load(path, allow_pickle=False) as z:
            out = cls(str(z["name"]), z["grid"].shape)
            out.grid = z["grid"].astype(np.uint16)
            out.palette = [str(s) for s in z["palette"]]
        out._index = {s: i for i, s in enumerate(out.palette)}
        return out

    @classmethod
    def from_arrays(cls, grid: np.ndarray, palette: Iterable[str], name: str = "build") -> "Build":
        """A build from a palette-index grid ``[x, y, z]`` and its list of block states (index 0 must be air)."""
        palette = list(palette)
        if palette[0] != AIR:
            raise ValueError("palette[0] must be 'air'")
        out = cls(name, grid.shape)
        lut = np.array([out._id(s) for s in palette], np.uint16)
        out.grid = lut[np.asarray(grid)]
        return out

    def __repr__(self) -> str:
        return f"Build({self.name!r}, size={self.size}, blocks={self.count()})"


__all__ = ["Build", "OutOfBounds", "OPPOSITE"]
