"""Rebuild src/blockagent/_data/blocks.json from a BlockGen checkout (one-off, not needed to use BlockAgent).

    PYTHONPATH=/path/to/BlockGen python tools/make_blocks.py

Names are modern Minecraft block names. Colours are the mean colour of each block's top and side face as BlockGen's
renderer draws them; the shape class and flags are inferred from the name by the rules below.
"""
import json
import re
from pathlib import Path

from blockgen.agentic.blockstate import resolve_block
from blockgen.agentic.render import block_rgb
from blockgen.utils import block_remap as R

SKIP = {"air", "cave_air", "void_air", "barrier", "light", "structure_void", "moving_piston", "end_portal",
        "end_gateway", "nether_portal", "bubble_column", "command_block", "chain_command_block",
        "repeating_command_block", "flowing_water", "flowing_lava", "infested_stone", "infested_stone_bricks",
        "infested_cobblestone", "piston_head", "frosted_ice", "snow_cauldron", "lava_cauldron", "water_cauldron",
        "carpet", "concrete_powder", "button", "banner", "wall_banner", "bed", "wool", "grass_path", "reeds",
        "brick_block", "hardened_clay", "snow_layer", "dead_shrub", "bee_hive", "azalea_leaves_flowers",
        "cave_vines_plant", "kelp_plant", "bamboo_block", "stripped_bamboo_block", "melon_stem", "pumpkin_stem",
        "tripwire", "tripwire_hook", "redstone_wire", "repeater", "comparator", "spawner", "dragon_egg",
        "end_portal_frame", "conduit", "sculk", "sculk_catalyst", "budding_amethyst", "respawn_anchor"}
THIN = {"snow", "lily_pad", "moss_carpet", "rail", "powered_rail", "detector_rail", "activator_rail",
        "stone_pressure_plate", "daylight_detector"}
DECO = {"torch", "wall_torch", "redstone_torch", "lever", "stone_button", "fire", "cobweb", "grass", "short_grass",
        "tall_grass", "fern", "large_fern", "dead_bush", "dandelion", "poppy", "brown_mushroom", "red_mushroom",
        "wheat", "carrots", "potatoes", "sugar_cane", "bamboo", "kelp", "seagrass", "tall_seagrass", "cocoa",
        "sweet_berry_bush", "sunflower", "lilac", "rose_bush", "peony", "cornflower", "lily_of_the_valley",
        "wither_rose", "allium", "azure_bluet", "red_tulip", "orange_tulip", "white_tulip", "pink_tulip",
        "oxeye_daisy", "flower_pot", "lantern", "soul_lantern", "campfire", "soul_campfire", "bell",
        "brewing_stand", "cake", "big_dripleaf", "small_dripleaf", "azalea", "flowering_azalea"}
CLIMB = {"ladder", "vine", "glow_lichen", "cave_vines", "scaffolding"}
LIGHT = {"torch", "wall_torch", "lantern", "soul_lantern", "glowstone", "sea_lantern", "jack_o_lantern",
         "shroomlight", "campfire", "soul_campfire", "fire", "lava", "beacon", "redstone_torch"}
GRAVITY = {"sand", "red_sand", "gravel", "anvil", "chipped_anvil", "damaged_anvil"}


def kind(n: str) -> str:
    if n.endswith("_stairs"): return "stairs"
    if n.endswith("_slab"): return "slab"
    if n.endswith("_trapdoor"): return "trapdoor"
    if n.endswith("_door"): return "door"
    if n.endswith("_fence_gate"): return "gate"
    if n.endswith("_fence"): return "fence"
    if n.endswith("_wall"): return "wall"
    if n.endswith("_pane") or n in ("iron_bars", "chain"): return "pane"
    if n.endswith("_carpet") or n in THIN: return "thin"
    if n in CLIMB: return "climb"
    if n in DECO or n.endswith("_sapling"): return "deco"
    if n in ("water", "lava"): return "liquid"
    if n == "glass" or n.endswith("_glass") or n in ("ice",): return "glass"
    if n.endswith("_leaves"): return "leaves"
    return "cube"


names = [n for n in R._EXACT if n not in SKIP]
colors = [c for c in R._COLORS if c != "silver"]
for c in colors:
    names += [f"{c}_{t}" for t in ("wool", "carpet", "stained_glass", "stained_glass_pane", "concrete",
                                   "concrete_powder", "terracotta")]
for w in R._WOODS:
    names += [f"{w}_{t}" for t in ("planks", "slab", "log", "leaves", "stairs", "fence", "fence_gate", "door",
                                   "trapdoor", "sapling")]
    names.append(f"stripped_{w}_log")
names += [f"{k}_stairs" for k in R._STONE_STAIRS] + [f"{k}_slab" for k in R._STONE_SLAB]
names += ["stone_brick_wall", "brick_wall", "sandstone_wall", "andesite_wall"]

out = {}
for n in dict.fromkeys(names):
    try:
        i, d = resolve_block(n)
    except Exception:
        continue
    if i == 0:
        continue
    e = {"kind": kind(n), "top": list(block_rgb(i, d, "top")), "side": list(block_rgb(i, d, "side"))}
    if n in GRAVITY or n.endswith("_concrete_powder"): e["gravity"] = True
    if n in LIGHT: e["light"] = True
    out[n] = e
path = Path(__file__).resolve().parents[1] / "src/blockagent/_data/blocks.json"
path.write_text("{\n" + ",\n".join(f' {json.dumps(k)}: {json.dumps(v)}' for k, v in sorted(out.items())) + "\n}\n")
from collections import Counter
print(len(out), Counter(v["kind"] for v in out.values()))
