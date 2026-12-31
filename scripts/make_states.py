"""Write src/blockagent/_data/states.json, the per-block state table the exporter writes against.

    python scripts/make_states.py path/to/minecraft-data/data/pc/1.20/blocks.json

The input is PrismarineJS minecraft-data's block list for the version `export.DATA_VERSION` declares (1.20.1). The
output lists, for every catalogue block and every extra block the exporter can write, each state property with its
legal values, the game's default first. Catalogue names that do not exist in that version are written under the
name in `RENAMED`. The package reads only the output, never the input.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "src" / "blockagent" / "_data"
VERSION = "1.20.1"
#: Catalogue names missing from 1.20.1 -> the block written instead.
RENAMED = {
    "short_grass": "grass",  # renamed to short_grass in 1.20.3; WorldEdit upgrades `grass` from DataVersion 3465
    "smooth_stone_stairs": "stone_stairs",  # no vanilla version has smooth stone stairs
}
#: Blocks outside the catalogue that the exporter writes (upper halves, wall variants, vine stems).
EXTRA = ["cave_vines_plant", "fern", "grass", "seagrass", "stone_stairs", "torch", "wall_torch"]
ORDER = ["north", "east", "south", "west", "up", "down"]


def props(block: dict) -> dict[str, list[str]]:
    states = block.get("states", [])
    values = [s.get("values") or (["true", "false"] if s["type"] == "bool" else [str(i) for i in range(s["num_values"])])
              for s in states]
    # The state id is mixed radix over the properties in order, the last varying fastest.
    i = block["defaultState"] - block["minStateId"]
    default = []
    for v in reversed(values):
        default.append(v[i % len(v)])
        i //= len(v)
    out = {}
    for s, v, d in zip(states, values, reversed(default)):
        rest = [x for x in v if x != d]
        if set(rest) <= set(ORDER):
            rest.sort(key=ORDER.index)
        out[s["name"]] = [d] + rest
    return out


def main(src: str) -> None:
    mc = {b["name"]: b for b in json.loads(Path(src).read_text())}
    catalog = json.loads((DATA / "blocks.json").read_text())
    names = sorted({RENAMED.get(n, n) for n in catalog} | set(EXTRA) | set(RENAMED.values()))
    missing = [n for n in names if n not in mc]
    if missing:
        raise SystemExit(f"not in {src}: {missing}; add them to RENAMED")
    lines = [f" {json.dumps(n)}: {json.dumps(props(mc[n]), separators=(',', ':'))}" for n in names]
    text = ('{"version": "%s",\n "renamed": %s,\n "blocks": {\n' % (VERSION, json.dumps(RENAMED))
            + ",\n".join(" " + line for line in lines) + "\n }\n}\n")
    (DATA / "states.json").write_text(text)
    print(f"wrote {len(names)} blocks to {DATA / 'states.json'}")


if __name__ == "__main__":
    main(*sys.argv[1:])
