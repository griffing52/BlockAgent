"""BlockAgent: build Minecraft structures from Python, check them, and look at them.

    from blockagent import Build, check, view, plan, find

    house = Build("cottage", size=(16, 12, 16))
    house.fill((2, 0, 2), (10, 0, 9), "oak_planks")         # floor
    house.walls((2, 1, 2), (10, 4, 9), "oak_planks")        # four sides, open to the rafters
    house.door((6, 1, 9), facing="south")                    # a door in the south wall, lower half at y=1
    house.fill((3, 2, 2), (4, 2, 2), "glass_pane")           # a window in the north wall
    house.gable_roof((1, 5, 1), (11, 5, 10), "spruce_stairs", ridge="x", gable="oak_planks", cap="spruce_slab")
    report = check(house)
    print(report)                                            # every finding names the coordinates to change
    print(plan(house, 1, report))                            # floor layer as text
    view(house, "preview.png")                               # a picture from the south-east
    house.write("build.npz")

x is east, y is up, z is south. Layer y=0 rests on the ground.
"""

from .blocks import CATALOG, FACINGS, UnknownBlock, canonical, describe, find, kind, with_state
from .build import Build, OutOfBounds
from .check import CheckError, Finding, Report, check
from .view import plan, render, sheet, view

__version__ = "0.1.0"
__all__ = ["Build", "CATALOG", "CheckError", "FACINGS", "Finding", "OutOfBounds", "Report", "UnknownBlock",
           "canonical", "check", "describe", "find", "kind", "plan", "render", "sheet", "view", "with_state"]
