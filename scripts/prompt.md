Your task is to design and build a high-quality Minecraft structure:
{{prompt}}

# Building with BlockAgent
BlockAgent is a Python toolkit for building Minecraft structures in code. It is installed in this environment
(`import blockagent`; the source is readable at `blockagent.__file__`). You write a program, check it, look at
renders of it, and revise.

## Coordinates
Positions are `(x, y, z)`: x grows east, y grows up, z grows south, so north is -z. The grid starts at `(0, 0, 0)`.
Layer `y = 0` rests on the ground; the ground around the build is where a player stands at `y = 0`. A region is two
opposite corners, both inclusive. Placing outside the grid raises `OutOfBounds`.

## Blocks
Blocks use Minecraft names and states: `"oak_planks"`, `"spruce_stairs[facing=north,half=top]"`,
`"stone_brick_slab[type=top]"`, `"oak_log[axis=x]"`. Unknown names raise `UnknownBlock` with the closest matches.

```python
from blockagent import find, describe
find("spruce")                    # every spruce block
find("stairs", kind="stairs")     # kinds: cube glass leaves slab stairs fence wall pane door gate trapdoor
                                  #        climb thin deco liquid
describe("oak_stairs")            # kind, accepted states, colour, whether it falls or gives light
```
A stair's `facing` is the direction you walk when climbing it. A door's `facing` is the side its front faces.

## Building
```python
from blockagent import Build, check, view, sheet, plan

def build():
    b = Build("cottage", size=(20, 16, 20))                 # each side at most 32
    b.fill((3, 0, 3), (13, 0, 11), "cobblestone")           # solid box
    b.walls((3, 1, 3), (13, 4, 11), "oak_planks")           # four sides, no floor or ceiling
    b.box((3, 5, 3), (13, 9, 11), "oak_planks")             # closed hollow box (hollow=False for solid)
    b.clear((8, 1, 11), (8, 2, 11))                         # cut an opening
    b.door((8, 1, 11), facing="south")                      # two-block door, lower half at this position
    b.fill((5, 2, 3), (6, 3, 3), "glass_pane")              # a window is a filled opening
    top = b.stairs((4, 1, 5), "east", steps=4, block="oak_stairs")   # clears headroom; returns the landing cell
    b.ladder((12, 1, 10), height=4, facing="north")
    b.gable_roof((2, 10, 2), (14, 10, 12), "spruce_stairs", ridge="x", gable="oak_planks", cap="spruce_slab")
    b.set((8, 3, 12), "lantern")
    return b
```
Also: `line`, `replace`, `pyramid_roof`, `get`, `count`, `blocks`, `bounds`, `positions(name)`.

Build repeated or rotated pieces as their own `Build` and stamp them in. The piece keeps its own coordinates,
and stairs, doors and logs turn with it:
```python
tower = Build("tower", size=(5, 12, 5)); ...
b.place(tower, at=(0, 0, 0))
b.place(tower, at=(15, 0, 0), rotate=90)   # clockwise seen from above, 0/90/180/270
```

## Checking
```python
report = check(b)
print(report)        # PASS/FAIL, then one line per finding with the coordinates to change
report.ok            # True when there are no errors; warnings do not fail
```
`check` walks a player (one block wide, two tall) from the ground around the build. The player steps up one block,
drops up to three, climbs ladders, and passes doors. The errors:

| code | meaning |
| --- | --- |
| `floating` | blocks connected to nothing that reaches the ground |
| `unsupported` | sand, gravel, concrete powder or an anvil with nothing under it |
| `door_half`, `door_floating` | a door missing a half, or with no block under it |
| `door_blocked`, `door_sideways` | the door cannot be walked through, or faces across its opening |
| `door_step` | a door opens onto a drop of two or more |
| `no_room` | no roofed, walled space where the player can stand |
| `not_enterable` | the player cannot get from outside to any room |
| `room_unreachable` | a room the player cannot reach: one with windows, a door or furnishing, or any upper floor or large space with no way in |

## Looking
```python
view(b, "preview.png")                          # camera at the south-east corner
view(b, "back.png", angle="north-west")         # or "south", "east", a bearing in degrees, or "top"
view(b, "ground_floor.png", top=4)              # hide every layer above y=4 to see into the rooms
view(b, "kitchen.png", clip=((3, 1, 3), (8, 4, 8)))
sheet(b, "sheet.png")                           # four corners plus a cutaway of every floor, in one image
print(plan(b, 1, report))                       # layer y=1 as text: exact coordinates, 'o' where the player walked
```
Renders use flat colours with block outlines; edge labels give x and z every four blocks. Open the images and
look at them.

## Judging
Experienced Minecraft builders will judge your entry against others, from outside and from inside: does it match
the prompt, and is it well designed? Design is proportion, depth in the walls and roof, a palette of several
materials that work together, and rooms that are furnished and lit. A plain box with a door passes the checks and
scores last.

## Requirements
- The grid is at most 32 x 32 x 32 and the build has at least 100 blocks.
- The final build must pass `check(build)` with default settings. The official check is run externally.
- Render the build from several sides and from inside, and refine it. Passing the check alone is not enough.

Deliver `build.py` and `build.npz`. `build()` must return the `Build`. Put `write("build.npz")` and any rendering
under `if __name__ == "__main__":` so the build can be imported and validated. Submissions that break these
requirements score 0.
