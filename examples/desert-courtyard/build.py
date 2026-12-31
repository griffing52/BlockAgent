# Prompt: "Desert Sandstone House (a Minecraft stone house)". Written by GPT-6.1 Sol through Codex CLI.
"""Dar al-Nakhil — a furnished sandstone courtyard house."""
from blockagent import Build, check, view, sheet


def build():
    b = Build('Dar al-Nakhil | Sandstone Courtyard House', size=(32, 23, 32))
    S = 'smooth_sandstone'
    C = 'cut_sandstone'
    slab = 'smooth_sandstone_slab'

    # A little piece of desert, with a dressed stone house plinth.
    for x in range(1, 31):
        for z in range(2, 30):
            if (x < 3 or x > 28) and (z < 4 or z > 27):
                continue
            b.set((x, 0, z), 'sand')
    b.fill((3, 0, 4), (26, 0, 16), C)
    b.fill((3, 0, 15), (13, 0, 26), C)
    b.fill((13, 0, 16), (26, 0, 26), 'sandstone')
    # Courtyard paving, a repeated terracotta and cream border.
    for x in range(13, 27):
        for z in range(16, 27):
            if x in (13, 26) or z in (16, 26):
                b.set((x, 0, z), 'red_sandstone' if (x+z)%2 else C)
            elif (x+z)%5 == 0:
                b.set((x, 0, z), 'cut_sandstone')
    for z in range(27, 31):
        for x in range(15, 21):
            b.set((x, 0, z), C if x in (15,20) else 'smooth_sandstone')

    # Interlocking ground-floor volumes: living hall, kitchen and bedroom.
    for a, c in [((4,1,5),(25,6,15)), ((4,1,15),(12,6,25))]:
        b.walls(a,c,S)
    b.clear((5,1,15),(11,6,15))
    for y, material in [(1,C), (6,C)]:
        b.fill((4,y,5),(25,y,5),material)
        b.fill((25,y,5),(25,y,15),material)
        b.fill((12,y,15),(25,y,15),material)
        b.fill((12,y,15),(12,y,25),material)
        b.fill((4,y,25),(12,y,25),material)
        b.fill((4,y,5),(4,y,25),material)
    b.fill((5,0,6),(24,0,14),'birch_planks')
    b.fill((5,0,15),(11,0,24),'birch_planks')
    # Exposed interior ceiling beams.
    b.fill((4,7,5),(25,7,15),S)
    b.fill((4,7,15),(12,7,25),S)
    for z in (7,11,15,19,23):
        b.fill((5,6,z),(11,6,z),'stripped_spruce_log[axis=x]')
    for x in (15,19,23):
        b.fill((x,6,6),(x,6,14),'stripped_spruce_log[axis=z]')
    # A shallow projecting cornice makes the flat roof visibly layered.
    for a,c in [((3,7,4),(26,7,4)),((26,7,5),(26,7,16)),
                ((13,7,16),(25,7,16)),((13,7,17),(13,7,26)),
                ((3,7,26),(12,7,26)),((3,7,5),(3,7,25))]:
        b.fill(a,c,slab+'[type=top]')
    # Low roof parapets, capped piers, and a few split-height merlons.
    for a,c in [((4,8,5),(25,8,5)),((25,8,5),(25,8,15)),
                ((13,8,15),(25,8,15)),((12,8,15),(12,8,25)),
                ((4,8,25),(12,8,25)),((4,8,5),(4,8,25))]:
        b.fill(a,c,C)
    for x,z in [(4,5),(25,5),(25,15),(12,15),(12,25),(4,25),(4,15)]:
        b.set((x,9,z), 'chiseled_sandstone')
        b.set((x,10,z), slab)
    for x,z in [(4,10),(4,20),(8,25),(12,20),(18,5),(21,5),(25,10),(18,15)]:
        b.set((x,9,z),slab)

    # Recessed arched windows and projecting sills on the outer walls.
    def window_x(x,z,face='west',base=2):
        dx = -1 if face=='west' else 1
        b.fill((x,base,z-1),(x,base+2,z+1),'cyan_stained_glass_pane')
        for zz in (z-1,z+1):
            b.set((x,base+2,zz),S)
        b.fill((x+dx,base-1,z-1),(x+dx,base-1,z+1),slab+'[type=top]')
        for zz in (z-2,z+2):
            b.fill((x+dx,base,zz),(x+dx,base+1,zz),f'spruce_trapdoor[facing={face},open=true]')
        b.set((x+dx,base+3,z), 'chiseled_sandstone')
    def window_z(x,z,face='north',base=2):
        dz = -1 if face=='north' else 1
        b.fill((x-1,base,z),(x+1,base+2,z),'cyan_stained_glass_pane')
        for xx in (x-1,x+1):
            b.set((xx,base+2,z),S)
        b.fill((x-1,base-1,z+dz),(x+1,base-1,z+dz),slab+'[type=top]')
        for xx in (x-2,x+2):
            b.fill((xx,base,z+dz),(xx,base+1,z+dz),f'spruce_trapdoor[facing={face},open=true]')
        b.set((x,base+3,z+dz),'chiseled_sandstone')
    for z in (9,16,22): window_x(4,z)
    for x in (8,17,22): window_z(x,5)
    for z in (9,13): window_x(25,z,'east')
    window_z(8,25,'south')
    # Projecting ashlar piers articulate each corner and the long wall.
    for x,z in [(3,5),(3,13),(3,19),(3,25),(12,25),(25,5),(25,15)]:
        b.fill((x,1,z),(x,5,z),C)
        b.set((x,3,z),'chiseled_sandstone')
        b.set((x,6,z), 'sandstone_stairs[facing=south,half=top]')

    # Kitchen/living arch and the bedroom's private door.
    b.fill((12,1,6),(12,5,14),S)
    b.clear((12,1,9),(12,3,11))
    b.clear((12,4,10),(12,4,10))
    b.fill((5,1,18),(11,5,18),S)
    b.clear((8,1,18),(8,3,18))
    b.door((8,1,18),'south','spruce_door')
    # Double front door in a shaded arched porch facing into the court.
    b.clear((17,1,15),(19,3,15))
    b.set((17,3,15),'sandstone_stairs[facing=west,half=top]')
    b.set((19,3,15),'sandstone_stairs[facing=east,half=top]')
    b.door((17,1,15),'south','spruce_door')
    b.door((18,1,15),'south','spruce_door')
    b.fill((19,1,15),(19,2,15),S)
    for x in (16,20):
        b.fill((x,1,17),(x,3,17),C)
        b.set((x,3,17),'chiseled_sandstone')
        b.set((x,4,17),'sandstone_stairs[facing='+('east' if x==16 else 'west')+',half=top]')
    b.fill((16,5,15),(20,5,17),slab+'[type=top]')
    b.fill((16,4,17),(20,4,17),C)
    b.clear((17,4,17),(19,4,17))
    b.set((18,4,16),'lantern')
    # Bedroom arch opens to courtyard, with a broad shaded seat beside it.
    b.clear((12,1,20),(12,3,22))
    b.set((12,3,20),'sandstone_stairs[facing=north,half=top]')
    b.set((12,3,22),'sandstone_stairs[facing=south,half=top]')
    b.set((12,4,21),'air')
    for z in (17,24):
        b.set((13,3,z),'lantern')

    # Main courtyard entrance: a deep, stepped sandstone arch.
    b.fill((12,1,26),(26,2,26),C)
    b.fill((14,1,26),(22,5,27),S)
    b.clear((15,1,26),(21,2,27))
    b.clear((16,3,26),(20,3,27))
    b.clear((17,4,26),(19,4,27))
    for x in (14,22):
        b.fill((x,1,27),(x,4,27),C)
        b.set((x,3,27),'chiseled_sandstone')
        b.set((x,5,27),'chiseled_sandstone')
        b.set((x,6,27),slab)
        b.set((x,3,28),'lantern')
    b.fill((14,6,26),(22,6,26),slab)
    b.set((18,5,27),'cyan_terracotta')
    for x in (15,21):
        b.set((x,3,27),'sandstone_stairs[facing='+('west' if x==15 else 'east')+',half=top]')
    for x in (16,20):
        b.set((x,4,27),'sandstone_stairs[facing='+('west' if x==16 else 'east')+',half=top]')
    b.fill((26,1,16),(26,2,25),C)
    for z in (17,21,25):
        b.set((26,3,z),slab)

    # Open stone flight along the east side, supported by a solid masonry wedge.
    for i in range(7):
        z,y=22-i,1+i
        b.fill((23,1,z),(24,y,z),S)
        b.fill((25,1,z),(25,y+1,z),C)
        b.fill((23,y,z),(24,y,z),'sandstone_stairs[facing=north]')
        b.set((25,y+2,z),slab)
    b.clear((23,8,15),(24,10,15))

    # The upper study tower rises above the surrounding terraces.
    b.walls((4,8,5),(13,12,13),S)
    b.walls((4,12,5),(13,12,13),C)
    b.fill((4,13,5),(13,13,13),S)
    b.fill((5,7,6),(12,7,12),'birch_planks')
    for z in (7,11):
        b.fill((5,12,z),(12,12,z),'stripped_spruce_log[axis=x]')
    b.walls((4,14,5),(13,14,13),C)
    for x in range(4,14,3):
        for z in (5,13):
            b.set((x,15,z),'chiseled_sandstone')
            b.set((x,16,z),slab)
    for z in (8,11):
        for x in (4,13):
            b.set((x,15,z),slab)
    # A light shadow line beneath the tower cornice.
    for a,c in [((3,13,4),(14,13,4)),((3,13,14),(14,13,14)),
                ((3,13,5),(3,13,13)),((14,13,5),(14,13,13))]:
        b.fill(a,c,slab+'[type=top]')
    window_x(4,9,'west',9)
    window_z(8,5,'north',9)
    window_x(13,9,'east',9)
    window_z(6,13,'south',9)
    b.clear((9,8,13),(11,10,13))
    b.fill((9,8,13),(9,9,13),S)
    b.fill((11,8,13),(11,9,13),S)
    b.door((10,8,13),'south','spruce_door')
    b.set((9,10,13),'sandstone_stairs[facing=west,half=top]')
    b.set((11,10,13),'sandstone_stairs[facing=east,half=top]')
    b.set((10,11,14),'chiseled_sandstone')
    b.set((10,10,14),'lantern')
    # Service ladder gives access to the tower's lookout.
    b.ladder((14,8,7),height=7,facing='east')
    b.clear((13,14,7),(13,15,7))

    # Open slatted pergola on the eastern roof terrace.
    for x in (17,24):
        for z in (6,12):
            b.fill((x,8,z),(x,11,z),'stripped_spruce_log[axis=y]')
            b.set((x,12,z),'spruce_slab')
    for z in (6,12):
        b.fill((16,11,z),(25,11,z),'spruce_log[axis=x]')
    for x in (17,19,21,23,24):
        b.fill((x,12,5),(x,12,13),'spruce_slab')
    b.fill((18,8,8),(18,8,10),'spruce_stairs[facing=east]')
    b.fill((23,8,8),(23,8,10),'spruce_stairs[facing=west]')
    b.fill((20,8,8),(21,8,10),'spruce_slab[type=top]')
    b.set((20,9,9),'flower_pot')
    b.set((21,9,8),'lantern')
    for x,z in [(17,6),(24,12)]:
        b.set((x,10,z+1 if z==6 else z-1),'lantern')
    # Rugs and cushions on the open west roof.
    for x in range(6,11):
        for z in range(17,23):
            b.set((x,8,z),'orange_carpet' if x in (6,10) or z in (17,22) else 'white_carpet')
    b.fill((5,8,18),(5,8,22),'spruce_stairs[facing=east]')
    b.fill((7,8,19),(8,8,20),'smooth_sandstone_slab')
    b.set((8,9,19),'lantern')

    # The courtyard's shallow tiled fountain, completely contained by its rim.
    for x in range(15,21):
        for z in range(19,24):
            if x in (15,20) or z in (19,23):
                b.set((x,1,z),'smooth_sandstone_slab')
                b.set((x,0,z),'cyan_terracotta')
            else:
                b.set((x,0,z),'water')
    b.set((17,0,21),'cut_sandstone')
    b.set((17,1,21),'chiseled_sandstone')
    b.set((17,2,21),'smooth_sandstone_slab')
    b.set((17,3,21),'lantern')
    # Benches with pottery, and low planters.
    b.fill((13,1,17),(13,1,19),'spruce_stairs[facing=east]')
    for x,z in [(13,23),(21,18),(24,24)]:
        b.set((x,1,z),'terracotta')
        b.set((x,2,z),'jungle_leaves')
    # A slender date palm rises just beyond the courtyard wall.
    b.fill((28,1,19),(28,7,19),'jungle_log[axis=y]')
    b.set((28,8,19),'jungle_leaves')
    for dx,dz in [(1,0),(-1,0),(0,1),(0,-1)]:
        for d in range(1,4):
            yy=9 if d==1 else 8 if d==2 else 7
            b.set((28+dx*d,yy,19+dz*d),'jungle_leaves')
            if d==2:
                b.set((28+dx*d,yy,20+dz*d),'jungle_leaves')
    for x,z in [(27,18),(29,20),(28,21)]:
        b.set((x,1,z),'smooth_sandstone_slab')
    for x,z in [(2,7),(28,6),(29,26),(8,29),(2,23)]:
        b.set((x,1,z),'dead_bush')
    for x,z in [(2,11),(28,9),(29,11),(11,28)]:
        b.set((x,1,z),'sandstone_slab')

    # Ground-floor sitting room: patterned rug, divan, table, shelving.
    def rug(x0,z0,x1,z1,y=1):
        for x in range(x0,x1+1):
            for z in range(z0,z1+1):
                edge=x in (x0,x1) or z in (z0,z1)
                b.set((x,y,z),'cyan_carpet' if edge else ('orange_carpet' if (x+z)%4==0 else 'white_carpet'))
    rug(6,9,10,15)
    b.fill((5,1,10),(5,1,14),'spruce_stairs[facing=east]')
    b.fill((6,1,16),(10,1,16),'spruce_stairs[facing=north]')
    b.fill((7,1,11),(8,1,13),'spruce_slab[type=top]')
    b.set((7,2,12),'flower_pot')
    b.set((8,2,11),'lantern')
    b.fill((5,1,6),(7,2,6),'bookshelf')
    b.set((6,3,6),'flower_pot')
    b.set((10,1,6),'barrel')
    b.set((10,2,6),'lantern')
    # Kitchen counters, stove hood, basin, breakfast table and pantry.
    b.fill((15,1,6),(23,1,6),'cut_sandstone')
    for x in (15,16,21,22,23): b.set((x,1,6),'barrel')
    b.set((18,1,6),'furnace')
    b.set((19,1,6),'furnace')
    b.fill((18,4,6),(19,5,6),'sandstone')
    b.fill((17,3,6),(20,3,6),'smooth_sandstone_slab[type=top]')
    b.set((16,2,6),'flower_pot')
    b.set((22,2,6),'lantern')
    b.fill((24,1,7),(24,1,11),'cut_sandstone')
    b.set((24,1,8),'cauldron')
    b.set((24,2,10),'flower_pot')
    rug(15,9,20,12)
    b.fill((17,1,10),(19,1,11),'spruce_slab[type=top]')
    b.set((18,2,10),'lantern')
    b.fill((16,1,10),(16,1,11),'spruce_stairs[facing=east]')
    b.fill((20,1,10),(20,1,11),'spruce_stairs[facing=west]')
    b.fill((14,1,13),(15,2,14),'barrel')
    # Sleeping alcove: two-block-wide bed, bolster, bedside lamps, wardrobe.
    b.fill((5,1,20),(5,2,23),'spruce_planks')
    b.fill((6,1,20),(8,1,23),'white_wool')
    b.fill((7,1,20),(8,1,23),'cyan_wool')
    b.fill((6,1,20),(6,1,23),'white_wool')
    for z in (19,24):
        b.set((5,1,z),'barrel')
        b.set((5,2,z),'lantern')
    rug(9,20,10,23)
    b.fill((10,1,19),(11,2,19),'bookshelf')
    b.set((10,3,19),'flower_pot')
    # Upper study: writing desk, library, reading divan, a woven rug.
    rug(6,8,11,11,8)
    b.fill((5,8,6),(5,10,7),'bookshelf')
    b.fill((6,8,6),(9,9,6),'bookshelf')
    b.fill((11,8,6),(12,8,8),'spruce_slab[type=top]')
    b.set((11,9,6),'lantern')
    b.set((12,9,8),'flower_pot')
    b.set((10,8,7),'spruce_stairs[facing=east]')
    b.fill((5,8,10),(5,8,12),'spruce_stairs[facing=east]')
    b.set((6,8,12),'barrel')
    b.set((6,9,12),'lantern')
    # A small inlaid compass tile on the tower lookout.
    for dx,dz in [(0,0),(1,0),(-1,0),(0,1),(0,-1)]:
        b.set((8+dx,13,9+dz),'chiseled_red_sandstone' if dx==dz==0 else 'cut_red_sandstone')
    b.fill((6,14,6),(9,14,6),'smooth_sandstone_slab')
    b.set((11,14,11),'terracotta')
    b.set((11,15,11),'jungle_leaves')
    # Interior lamps hang beside beams, leaving all circulation two blocks tall.
    for x,z in [(8,8),(10,16),(16,8),(22,13),(9,22)]:
        b.set((x,5,z),'lantern')
    return b


if __name__ == '__main__':
    house = build()
    report = check(house)
    print(report)
    house.write('build.npz')
    view(house, 'preview.png', size=1100, angle='south-east')
    view(house, 'back.png', size=1100, angle='north-west')
    view(house, 'west.png', size=1000, angle='south-west')
    view(house, 'interior.png', size=1100, top=4, angle='south-east')
    view(house, 'study.png', size=800, clip=((5,7,6),(12,10,12)), angle='south-east')
    view(house, 'rooms.png', size=1100, top=3, angle='north-west')
    view(house, 'courtyard.png', size=1000, clip=((11,0,14),(27,8,28)), angle='south-east')
    sheet(house, 'sheet.png')
    if not report.ok:
        raise SystemExit('Build check failed')
