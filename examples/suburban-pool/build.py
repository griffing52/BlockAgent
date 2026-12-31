# Prompt: "Small Suburban House with Pool (a Minecraft modern house)". Written by Qwen4-35B-A3B through Qwen Code.
"""Small Suburban House with Pool — a modern single-storey house.

Layout (north is -z):
  * Main volume  x 4..17,  z 4..15   white concrete walls, flat roof (y=5) with white parapet (y=6)
  * Garage wing  x 18..25, z 4..10   lower flat roof (y=4), double spruce doors on the driveway
  * Entry porch  north of the front door, quartz slab canopy on log posts
  * Pool deck    x 5..18,  z 16..27  smooth quartz, pool basin x 7..16 z 19..25 with sea lanterns
  * Lot          x 2..29,  z 2..29   grass, spruce fence, front path, driveway, trees and flowers

Palette: white_concrete walls, spruce wood accents, smooth quartz base/deck/counters,
gray concrete roofs and driveway, glass walls to the pool, carpets/wool furniture,
lanterns, chains and torches for light.
"""

from blockagent import Build

# ---------------------------------------------------------------- palette
WHITE = "white_concrete"          # walls, parapets
SPRUCE = "spruce_planks"          # wood accents, interior walls
QUARTZ = "smooth_quartz"          # base, deck, counters, coping
QUARTZ_SLAB = "smooth_quartz_slab[type=bottom]"
ROOF = "gray_concrete"            # flat roofs, driveway
GRASS = "grass_block"
FENCE = "spruce_fence"
LOG = "spruce_log"
GLASS = "glass"

# key coordinates
HX0, HX1 = 4, 17                  # main volume walls
HZ0, HZ1 = 4, 15
WX0, WX1 = 18, 25                 # garage wing walls
WZ0, WZ1 = 4, 10
PX0, PX1 = 7, 16                  # pool basin (water)
PZ0, PZ1 = 19, 25


def build() -> Build:
    b = Build("suburban_house_pool", size=(32, 12, 32))

    # ------------------------------------------------------------ lot ground
    b.fill((2, 0, 2), (29, 0, 29), GRASS)                       # lawn
    b.fill((5, 0, 16), (18, 0, 27), QUARTZ)                     # pool deck
    b.fill((12, 0, 1), (14, 0, 3), QUARTZ)                      # front path
    b.fill((19, 0, 0), (24, 0, 3), ROOF)                        # driveway

    # ------------------------------------------------------------ pool
    b.fill((PX0, 0, PZ0), (PX1, 0, PZ1), "water")               # basin
    b.set((PX0, 0, PZ1), "sea_lantern")                         # glowing corners
    b.set((PX1, 0, PZ0), "sea_lantern")
    # coping ring around the basin, with a 2-wide entry gap on the north side
    b.fill((6, 1, 18), (17, 1, 18), QUARTZ_SLAB)
    b.fill((6, 1, 26), (17, 1, 26), QUARTZ_SLAB)
    b.fill((6, 1, 19), (6, 1, 25), QUARTZ_SLAB)
    b.fill((17, 1, 19), (17, 1, 25), QUARTZ_SLAB)
    b.clear((11, 1, 18), (12, 1, 18))                           # step into the pool

    # ------------------------------------------------------------ house floors
    # main volume: quartz base ring, oak plank floor inside
    b.fill((HX0, 0, HZ0), (HX1, 0, HZ0), QUARTZ)
    b.fill((HX0, 0, HZ1), (HX1, 0, HZ1), QUARTZ)
    b.fill((HX0, 0, HZ0), (HX0, 0, HZ1), QUARTZ)
    b.fill((HX1, 0, HZ0), (HX1, 0, HZ1), QUARTZ)
    b.fill((HX0 + 1, 0, HZ0 + 1), (HX1 - 1, 0, HZ1 - 1), "oak_planks")
    # garage wing: quartz ring, concrete floor
    b.fill((WX0, 0, WZ0), (WX1, 0, WZ0), QUARTZ)
    b.fill((WX0, 0, WZ1), (WX1, 0, WZ1), QUARTZ)
    b.fill((WX0, 0, WZ0), (WX0, 0, WZ1), QUARTZ)
    b.fill((WX1, 0, WZ0), (WX1, 0, WZ1), QUARTZ)
    b.fill((WX0 + 1, 0, WZ0 + 1), (WX1 - 1, 0, WZ1 - 1), ROOF)
    b.fill((HX0 + 1, 0, HZ0 + 1), (HX0 + 5, 0, HZ0 + 3), QUARTZ)  # bathroom tile floor

    # ------------------------------------------------------------ walls
    b.walls((HX0, 1, HZ0), (HX1, 4, HZ1), WHITE)                # main volume
    b.fill((11, 1, 4), (15, 4, 4), SPRUCE)                      # entry cladding
    b.walls((WX0, 1, WZ0), (WX1, 3, WZ1), WHITE)                # garage wing
    b.fill((10, 1, 5), (10, 4, 14), SPRUCE)                     # interior wall W1
    b.fill((5, 1, 8), (9, 4, 8), SPRUCE)                        # interior wall W2

    # ------------------------------------------------------------ openings + glass
    # front door with sidelights and transom
    b.clear((13, 1, 4), (13, 2, 4))
    b.door((13, 1, 4), facing="north", block="oak_door")
    b.clear((12, 1, 4), (12, 2, 4)); b.fill((12, 1, 4), (12, 2, 4), GLASS)
    b.clear((14, 1, 4), (14, 2, 4)); b.fill((14, 1, 4), (14, 2, 4), GLASS)
    b.clear((13, 3, 4), (13, 4, 4)); b.fill((13, 3, 4), (13, 4, 4), GLASS)
    # kitchen window (north)
    b.clear((16, 1, 4), (16, 2, 4)); b.fill((16, 1, 4), (16, 2, 4), GLASS)
    # south glass wall to the pool, with an open slider
    b.clear((12, 1, 15), (15, 4, 15))
    b.fill((12, 1, 15), (15, 4, 15), GLASS)
    b.clear((12, 1, 15), (13, 2, 15))                           # slider opening
    # bedroom south window
    b.clear((6, 2, 15), (7, 3, 15)); b.fill((6, 2, 15), (7, 3, 15), GLASS)
    # living room east glass
    b.clear((17, 1, 11), (17, 4, 14)); b.fill((17, 1, 11), (17, 4, 14), GLASS)
    # bedroom west window, bathroom west window
    b.clear((4, 1, 11), (4, 3, 12)); b.fill((4, 1, 11), (4, 3, 12), GLASS)
    b.clear((4, 2, 6), (4, 3, 6)); b.fill((4, 2, 6), (4, 3, 6), GLASS)
    # garage: double doors with wood header, east window, side door
    b.clear((20, 1, 4), (21, 2, 4))
    b.door((20, 1, 4), facing="north", block="spruce_door")
    b.door((21, 1, 4), facing="north", block="spruce_door")
    b.fill((20, 3, 4), (21, 3, 4), SPRUCE)
    b.clear((25, 1, 7), (25, 2, 7)); b.fill((25, 1, 7), (25, 2, 7), GLASS)
    b.clear((21, 1, 10), (21, 2, 10))
    b.door((21, 1, 10), facing="south", block="spruce_door")
    # doors between house and garage / bedroom / bathroom
    b.clear((17, 1, 7), (18, 2, 7))
    b.door((17, 1, 7), facing="east", block="oak_door")
    b.clear((10, 1, 12), (10, 2, 12))
    b.door((10, 1, 12), facing="west", block="oak_door")
    b.clear((7, 1, 8), (7, 2, 8))
    b.door((7, 1, 8), facing="north", block="oak_door")

    # ------------------------------------------------------------ roofs
    b.fill((3, 5, 3), (18, 5, 16), ROOF)                        # main flat roof
    b.fill((3, 6, 3), (18, 6, 3), WHITE)                        # parapet
    b.fill((3, 6, 16), (18, 6, 16), WHITE)
    b.fill((3, 6, 3), (3, 6, 16), WHITE)
    b.fill((18, 6, 3), (18, 6, 16), WHITE)
    b.fill((18, 4, 3), (26, 4, 11), ROOF)                       # garage roof (lower)
    b.fill((19, 5, 3), (26, 5, 3), WHITE)                       # garage parapet
    b.fill((19, 5, 11), (26, 5, 11), WHITE)
    b.fill((26, 5, 3), (26, 5, 11), WHITE)

    b.set((19, 2, 3), "wall_torch[facing=north]")               # garage wall torches
    b.set((22, 2, 3), "wall_torch[facing=north]")

    # ------------------------------------------------------------ fence and gates
    b.fill((2, 1, 2), (29, 1, 2), FENCE)                        # north (with gaps below)
    b.clear((12, 1, 2), (14, 1, 2))                             # front path gap
    b.clear((19, 1, 2), (24, 1, 2))                             # driveway gap
    b.fill((2, 1, 29), (29, 1, 29), FENCE)                      # south
    b.fill((2, 1, 2), (2, 1, 29), FENCE)                        # west
    b.fill((29, 1, 2), (29, 1, 29), FENCE)                      # east

    # ------------------------------------------------------------ entry porch (built after the fence so the posts stand)
    b.fill((12, 1, 2), (12, 3, 2), LOG)
    b.fill((14, 1, 2), (14, 3, 2), LOG)
    b.fill((12, 4, 2), (14, 4, 3), "smooth_quartz_slab[type=top]")
    b.set((12, 2, 3), "wall_torch[facing=north]")
    b.set((14, 2, 3), "wall_torch[facing=north]")
    for x in (11, 15):                                          # lantern posts flanking the path
        b.set((x, 1, 3), FENCE)
        b.set((x, 2, 3), "lantern")

    # ------------------------------------------------------------ lighting (interior)
    for x, z in ((12, 7), (13, 7), (12, 9), (13, 10), (7, 6)):  # chain + lantern pendants
        b.set((x, 4, z), "chain")
        b.set((x, 3, z), "lantern")
    b.fill((16, 1, 14), (16, 2, 14), FENCE)                     # floor lamp
    b.set((16, 2, 14), "lantern")
    b.set((20, 2, 9), "wall_torch[facing=north]")               # garage torches
    b.set((22, 2, 9), "wall_torch[facing=north]")

    # ------------------------------------------------------------ great room furniture
    b.fill((11, 1, 11), (14, 1, 14), "light_blue_carpet")       # rug
    b.fill((14, 1, 5), (15, 1, 5), QUARTZ)                      # kitchen counter
    b.set((15, 1, 5), "smoker")
    b.set((16, 1, 5), "furnace")
    b.fill((16, 1, 9), (16, 2, 9), "iron_block")                # fridge
    b.fill((12, 1, 7), (13, 1, 7), QUARTZ)                      # island
    b.fill((12, 1, 9), (13, 1, 10), FENCE)                      # dining table legs
    b.fill((12, 2, 9), (13, 2, 10), "spruce_slab")              # dining table top
    b.fill((13, 1, 12), (14, 1, 14), "light_gray_wool")         # sofa base
    b.fill((14, 2, 12), (14, 2, 14), "light_gray_wool")         # sofa back
    b.fill((13, 2, 12), (13, 2, 14), "orange_carpet")           # sofa cushions
    b.set((12, 1, 13), FENCE)                                   # coffee table
    b.set((12, 2, 13), "spruce_slab")
    b.fill((11, 2, 13), (11, 3, 14), "black_carpet")            # wall TV
    b.set((16, 1, 11), "flower_pot")

    # ------------------------------------------------------------ bedroom furniture
    b.fill((5, 1, 10), (6, 2, 10), FENCE)                       # headboard
    b.fill((5, 1, 11), (6, 1, 13), "white_wool")                # mattress
    b.fill((5, 2, 11), (6, 2, 11), "white_carpet")              # pillows
    b.fill((5, 2, 12), (6, 2, 13), "light_blue_carpet")         # blanket
    b.set((7, 1, 11), QUARTZ)                                   # nightstand
    b.set((7, 2, 11), "lantern")
    b.fill((7, 1, 12), (8, 1, 14), "light_gray_carpet")         # rug
    b.set((8, 1, 9), "bookshelf")
    b.set((9, 1, 9), "chest")
    b.set((5, 1, 14), "azalea")
    b.set((9, 1, 14), "flower_pot")

    # ------------------------------------------------------------ bathroom furniture
    b.fill((5, 1, 5), (6, 1, 6), QUARTZ)                        # tub
    b.fill((8, 1, 5), (9, 1, 5), QUARTZ)                        # vanity
    b.set((8, 2, 5), "flower_pot")
    b.set((9, 1, 7), "white_wool")                              # toilet

    # ------------------------------------------------------------ garage furniture
    b.set((19, 1, 5), "barrel")
    b.set((19, 1, 6), "barrel")
    b.set((24, 1, 5), "crafting_table")
    b.set((24, 1, 6), "furnace")
    b.set((23, 1, 9), "chest")

    # ------------------------------------------------------------ deck and poolside
    for x, z in ((5, 17), (18, 17), (5, 26), (18, 26)):         # lamp posts
        b.set((x, 1, z), FENCE)
        b.set((x, 2, z), "lantern")
    b.fill((8, 1, 17), (8, 1, 17), "smooth_quartz_stairs[facing=south]")   # loungers
    b.fill((10, 1, 17), (10, 1, 17), "smooth_quartz_stairs[facing=south]")
    b.set((6, 1, 17), "flower_pot")
    b.set((17, 1, 27), "flower_pot")

    # ------------------------------------------------------------ yard
    # trees
    b.fill((26, 1, 25), (26, 3, 25), "oak_log")
    b.fill((25, 3, 24), (27, 4, 26), "oak_leaves")
    b.fill((26, 5, 24), (26, 5, 26), "oak_leaves")
    b.fill((25, 5, 25), (27, 5, 25), "oak_leaves")
    b.fill((4, 1, 26), (4, 3, 26), "oak_log")
    b.fill((3, 3, 25), (5, 4, 27), "oak_leaves")
    b.fill((4, 5, 25), (4, 5, 27), "oak_leaves")
    b.fill((3, 5, 26), (5, 5, 26), "oak_leaves")
    # flower beds along the north fence and around the lot
    for x, name in ((5, "poppy"), (6, "oxeye_daisy"), (7, "dandelion"), (8, "pink_tulip"),
                    (9, "orange_tulip"), (10, "red_tulip")):
        b.set((x, 1, 3), name)
    b.set((16, 1, 3), "azure_bluet")
    b.set((25, 1, 3), "azalea")
    b.set((27, 1, 15), "azalea")
    b.set((3, 1, 8), "azalea")
    b.set((3, 1, 20), "azalea")
    b.set((10, 1, 28), "rose_bush")
    b.set((12, 1, 28), "peony")
    b.set((14, 1, 28), "lilac")
    b.set((20, 1, 27), "tall_grass")
    b.set((21, 1, 27), "tall_grass")
    b.set((17, 1, 28), "short_grass")
    b.set((26, 1, 8), "sunflower")

    return b


if __name__ == "__main__":
    from blockagent import check, plan, sheet, view

    b = build()
    report = check(b)
    print(report)
    print()
    print(f"blocks: {b.count()}, distinct: {len(b.blocks())}")
    print(b.blocks())
    b.write("build.npz")
    view(b, "render/preview_se.png")
    view(b, "render/preview_nw.png", angle="north-west")
    view(b, "render/front_north.png", angle="north")
    view(b, "render/pool_south.png", angle="south")
    view(b, "render/east.png", angle="east")
    view(b, "render/west.png", angle="west")
    view(b, "render/top.png", angle="top")
    view(b, "render/interior_se.png", top=4)
    view(b, "render/interior_nw.png", angle="north-west", top=4)
    sheet(b, "render/sheet.png")
    print("wrote build.npz and renders")