"""`view`, `sheet` and `plan`: look at a build.

`view` draws one picture from a compass corner, optionally with the upper layers hidden so the rooms show. `sheet`
tiles the four corners and a cutaway of every floor into one image. `plan` prints one layer as text, which is the
fastest way to read exact coordinates.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from . import blocks
from .blocks import AIR
from .build import Build

ANGLES = {"south-east": (1, 1), "south-west": (-1, 1), "north-east": (1, -1), "north-west": (-1, -1),
          "south": (0, 1), "north": (0, -1), "east": (1, 0), "west": (-1, 0)}
SKY = (236, 240, 244)
FULL = (0.0, 0.0, 0.0, 1.0, 1.0, 1.0)
# (normal, corner order) of a box face; corners index the box as (x0,y0,z0,x1,y1,z1).
FACES = {
    (1, 0, 0): ((3, 1, 2), (3, 4, 2), (3, 4, 5), (3, 1, 5)),
    (-1, 0, 0): ((0, 1, 2), (0, 1, 5), (0, 4, 5), (0, 4, 2)),
    (0, 1, 0): ((0, 4, 2), (0, 4, 5), (3, 4, 5), (3, 4, 2)),
    (0, -1, 0): ((0, 1, 2), (3, 1, 2), (3, 1, 5), (0, 1, 5)),
    (0, 0, 1): ((0, 1, 5), (3, 1, 5), (3, 4, 5), (0, 4, 5)),
    (0, 0, -1): ((0, 1, 2), (0, 4, 2), (3, 4, 2), (3, 1, 2)),
}
SHADE = {(0, 1, 0): 1.0, (0, -1, 0): 0.5, (1, 0, 0): 0.8, (-1, 0, 0): 0.7, (0, 0, 1): 0.62, (0, 0, -1): 0.72}
OPAQUE = ("cube", "leaves", "glass")


def _boxes(name: str, st: dict) -> list[tuple]:
    """The boxes a block is drawn as, in unit-cube coordinates."""
    k = blocks.CATALOG[name]["kind"]
    f = st.get("facing", "north")
    ns = f in ("north", "south")
    if k == "slab":
        return {"bottom": [(0, 0, 0, 1, .5, 1)], "top": [(0, .5, 0, 1, 1, 1)], "double": [FULL]}[st["type"]]
    if k == "stairs":
        base, rise = ((0, .5), (0, .5)) if st["half"] == "top" else ((0, .5), (.5, 1))
        y0, y1 = (.5, 1) if st["half"] == "top" else (0, .5)
        r0, r1 = (0, .5) if st["half"] == "top" else (.5, 1)
        back = {"north": (0, r0, 0, 1, r1, .5), "south": (0, r0, .5, 1, r1, 1),
                "east": (.5, r0, 0, 1, r1, 1), "west": (0, r0, 0, .5, r1, 1)}[f]
        return [(0, y0, 0, 1, y1, 1), back]
    if k == "door":
        if st.get("open") == "true":
            ns = not ns
        return [(0, 0, .4, 1, 1, .6)] if ns else [(.4, 0, 0, .6, 1, 1)]
    if k == "gate":
        return [(0, .3, .42, 1, 1, .58)] if ns else [(.42, .3, 0, .58, 1, 1)]
    if k == "trapdoor":
        if st.get("open") == "true":
            return [(0, 0, .42, 1, 1, .58)] if ns else [(.42, 0, 0, .58, 1, 1)]
        return [(0, .8, 0, 1, 1, 1)] if st["half"] == "top" else [(0, 0, 0, 1, .2, 1)]
    if k == "climb":
        return [{"north": (0, 0, .88, 1, 1, 1), "south": (0, 0, 0, 1, 1, .12),
                 "east": (0, 0, 0, .12, 1, 1), "west": (.88, 0, 0, 1, 1, 1)}[f]]
    if k == "thin":
        return [(0, 0, 0, 1, .1, 1)]
    if k == "deco":
        return [(.35, 0, .35, .65, .6, .65)]
    if k == "liquid":
        return [(0, 0, 0, 1, .88, 1)]
    return [FULL]


def _basis(angle, elev: float):
    if angle == "top":
        return np.array([1.0, 0, 0]), np.array([0, 0, -1.0]), np.array([0, 1.0, 0])
    if isinstance(angle, str):
        if angle not in ANGLES:
            raise ValueError(f"angle must be 'top', degrees, or one of {', '.join(ANGLES)}")
        dx, dz = ANGLES[angle]
    else:  # degrees clockwise from north, the compass bearing of the camera
        dx, dz = np.sin(np.radians(angle)), -np.cos(np.radians(angle))
    h = np.array([dx, 0.0, dz]) / np.hypot(dx, dz)
    cam = h * np.cos(np.radians(elev)) + np.array([0, np.sin(np.radians(elev)), 0])
    fwd = -cam
    right = np.array([-fwd[2], 0.0, fwd[0]])
    right /= np.linalg.norm(right)
    return right, np.cross(right, fwd), cam


def _faces(build: Build, right, up, cam, shown: np.ndarray):
    """Projected quads (N, 4, 2), their depths and colours for every visible face."""
    kinds = build.kinds()
    full = np.isin(kinds, OPAQUE) & shown
    pad = np.pad(full, 1)
    quads, depth, cols = [], [], []
    occ = (build.grid > 0) & shown
    height = int(np.argwhere(occ)[:, 1].max()) + 1 if occ.any() else 1
    for i, s in enumerate(build.palette):
        if s == AIR:
            continue
        cells = (build.grid == i) & shown
        if not cells.any():
            continue
        name, st = blocks.state(s)
        e = blocks.CATALOG[name]
        k = e["kind"]
        groups = []
        if k in ("fence", "wall", "pane"):  # a run along x, a run along z, or a lone post
            po = np.pad(occ, 1)
            along_x = (po[:-2, 1:-1, 1:-1] | po[2:, 1:-1, 1:-1])
            along_z = (po[1:-1, 1:-1, :-2] | po[1:-1, 1:-1, 2:])
            t = .12 if k == "pane" else .2
            groups.append((cells & along_x, (0, 0, .5 - t, 1, 1, .5 + t)))
            groups.append((cells & along_z & ~along_x, (.5 - t, 0, 0, .5 + t, 1, 1)))
            groups.append((cells & ~along_x & ~along_z, (.5 - t, 0, .5 - t, .5 + t, 1, .5 + t)))
        else:
            groups = [(cells, b) for b in _boxes(name, st)]
        for mask, box in groups:
            for normal, order in FACES.items():
                if float(np.dot(normal, cam)) <= 1e-6:
                    continue
                m = mask
                if box == FULL:  # hidden behind a full neighbour
                    dx, dy, dz = normal
                    nb = pad[1 + dx:pad.shape[0] - 1 + dx, 1 + dy:pad.shape[1] - 1 + dy,
                             1 + dz:pad.shape[2] - 1 + dz]
                    m = mask & ~nb
                pts = np.argwhere(m)
                if not len(pts):
                    continue
                corners = np.array([[box[a] for a in c] for c in order], float)
                p = pts[:, None, :] + corners[None]
                quads.append(np.stack([p @ right, p @ up], -1))
                depth.append(p.mean(1) @ cam)
                rgb = np.array(e["top"] if normal[1] else e["side"], float) * SHADE[normal]
                tint = np.repeat(rgb[None], len(pts), 0)
                if cam[1] > 0.99:  # straight down: lower layers darker, so floors and wall tops separate
                    tint = tint * (0.55 + 0.45 * (pts[:, 1:2] + 1) / build.size[1] * build.size[1] / max(1, height))
                cols.append(tint)
    if not quads:
        return np.zeros((0, 4, 2)), np.zeros(0), np.zeros((0, 3))
    return np.concatenate(quads), np.concatenate(depth), np.concatenate(cols)


def render(build: Build, angle="south-east", top: int | None = None, clip=None, size: int = 640,
           elev: float = 32.0, ticks: bool = True, caption: str | None = None) -> Image.Image:
    """One picture of the build as a PIL image; see `view` for the arguments."""
    shown = np.ones(build.size, bool)
    if top is not None:
        shown[:, int(top) + 1:, :] = False
    if clip is not None:
        (x0, x1), (y0, y1), (z0, z1) = (sorted(int(v) for v in pair) for pair in zip(*clip))
        keep = np.zeros(build.size, bool)
        keep[x0:x1 + 1, y0:y1 + 1, z0:z1 + 1] = True
        shown &= keep
    right, up, cam = _basis(angle, elev)
    quads, depth, cols = _faces(build, right, up, cam, shown)
    img = Image.new("RGB", (size, size), SKY)
    draw = ImageDraw.Draw(img)
    X, Y, Z = build.size
    if len(quads):
        pts = np.argwhere((build.grid > 0) & shown)
        lo, hi = pts.min(0), pts.max(0) + 1
    else:
        lo, hi = np.zeros(3), np.array(build.size)
    box = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (0, hi[1]) for z in (lo[2], hi[2])], float)
    u, v = box @ right, box @ up
    span = max(u.max() - u.min(), v.max() - v.min(), 1.0)
    scale = (size - 70) / span
    ou, ov = (u.max() + u.min()) / 2, (v.max() + v.min()) / 2

    def px(p):
        p = np.asarray(p, float)
        return np.stack([(p[..., 0] - ou) * scale + size / 2, size / 2 - (p[..., 1] - ov) * scale], -1)

    if len(quads):
        q = px(quads)
        edge = (cols * 0.8).astype(int)
        fill = cols.astype(int)
        for i in np.argsort(depth, kind="stable"):
            draw.polygon([tuple(c) for c in q[i].tolist()], fill=tuple(fill[i].tolist()),
                         outline=tuple(edge[i].tolist()))
    if ticks and angle != "top":
        # Coordinates along the two ground edges nearest the camera.
        near_z = hi[2] if cam[2] > 0 else lo[2]
        near_x = hi[0] if cam[0] > 0 else lo[0]
        for x in range(int(lo[0]), int(hi[0])):
            if x % 4 == 0:
                c = px(np.array([[x + .5, 0, near_z + (1.2 if cam[2] > 0 else -1.2)]]) @ np.stack([right, up], 1))[0]
                draw.text((c[0] - 6, c[1] - 5), f"x{x}", fill=(40, 40, 40))
        for z in range(int(lo[2]), int(hi[2])):
            if z % 4 == 0:
                c = px(np.array([[near_x + (1.2 if cam[0] > 0 else -1.2), 0, z + .5]]) @ np.stack([right, up], 1))[0]
                draw.text((c[0] - 6, c[1] - 5), f"z{z}", fill=(40, 40, 40))
    elif ticks:
        for x in range(int(lo[0]), int(hi[0])):
            if x % 4 == 0:
                c = px(np.array([[x + .5, 0, hi[2] + 1.0]]) @ np.stack([right, up], 1))[0]
                draw.text((c[0] - 6, c[1] - 5), f"x{x}", fill=(40, 40, 40))
        for z in range(int(lo[2]), int(hi[2])):
            if z % 4 == 0:
                c = px(np.array([[lo[0] - 1.6, 0, z + .5]]) @ np.stack([right, up], 1))[0]
                draw.text((c[0] - 6, c[1] - 5), f"z{z}", fill=(40, 40, 40))
    if caption is None:
        where = "from above, north up" if angle == "top" else f"camera at {angle}"
        caption = f"{build.name} | {where}" + (f" | layers above y={top} hidden" if top is not None else "")
    draw.text((8, 6), caption, fill=(20, 20, 20))
    return img


def view(build: Build, path: str | Path = "preview.png", angle="south-east", top: int | None = None, clip=None,
         size: int = 640) -> Path:
    """Draw the build to a PNG and return its path.

    `angle` is where the camera stands: a compass corner or side (``"south-east"``, ``"north"``...), a bearing in
    degrees clockwise from north, or ``"top"`` for straight down with north up. ``top=y`` hides every layer above
    y, which opens the roof so a floor can be seen. ``clip=(corner, corner)`` shows only that box. Edge labels
    give x and z every four blocks."""
    path = Path(path)
    render(build, angle, top, clip, size).save(path)
    return path


def sheet(build: Build, path: str | Path = "sheet.png", floors=None, tile: int = 480) -> Path:
    """One image with the four corner views and, for each floor, a cutaway from the south-east and from above.

    `floors` lists the floor levels (the y the player stands at); by default they come from `check`."""
    if floors is None:
        from .check import check

        floors = check(build).stats.get("floors", [])
    tiles = [render(build, a, size=tile) for a in ("south-east", "south-west", "north-east", "north-west")]
    for y in list(floors)[:3]:
        tiles.append(render(build, "south-east", top=y + 1, size=tile))
        tiles.append(render(build, "top", top=y + 1, size=tile))
    cols = 4 if len(tiles) > 6 else 2 if len(tiles) <= 4 else 3
    rows = -(-len(tiles) // cols)
    out = Image.new("RGB", (cols * tile, rows * tile), SKY)
    for i, t in enumerate(tiles):
        out.paste(t, ((i % cols) * tile, (i // cols) * tile))
    out.save(path)
    return Path(path)


SYMBOL = {"air": ".", "cube": "#", "glass": "G", "pane": "G", "leaves": "L", "slab": "_", "stairs": "S",
          "door": "D", "gate": "g", "trapdoor": "T", "fence": "f", "wall": "f", "climb": "H", "thin": ",",
          "deco": "*", "liquid": "~"}


def plan(build: Build, y: int, report=None) -> str:
    """Layer `y` as text: one character per block, north at the top, x left to right.

    ``# cube  G glass  D door  S stairs  _ slab  H ladder  f fence/wall  T trapdoor  g gate  L leaves
    * decoration  , carpet  ~ liquid  . air``. With a `check` report, air cells where the player can stand are
    marked ``o`` when reached and ``?`` when not."""
    kinds = build.kinds()[:, int(y), :]
    X, Z = kinds.shape
    rows = ["     " + "".join(str(x // 10 % 10) if x % 10 == 0 else " " for x in range(X)),
            "     " + "".join(str(x % 10) for x in range(X))]
    stand = None
    if report is not None and report.reached is not None:
        from .check import _Walk

        stand = _Walk(build).unpad(_Walk(build).stand)[:, int(y), :]
    for z in range(Z):
        line = []
        for x in range(X):
            ch = SYMBOL[kinds[x, z]]
            if stand is not None and stand[x, z] and ch in ".,*D":
                if ch != "D":
                    ch = "o" if report.reached[x, int(y), z] else "?"
            line.append(ch)
        rows.append(f"z{z:<3d} " + "".join(line))
    return "\n".join(rows)
