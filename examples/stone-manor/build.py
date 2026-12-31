# Prompt: "Big Stone House (a Minecraft stone house)". Written by GPT-6.1 Sol through Codex CLI.
"""Greyhaven — a furnished stone manor with a dark timber roof."""
from blockagent import Build, check, view, sheet
import random


def build():
    b = Build('Greyhaven Stone House', size=(32, 29, 32))
    rng = random.Random(41)
    # Small, planted estate; stone walks tie the entrances together.
    b.fill((0, 0, 0), (31, 0, 31), 'grass_block')
    for x in range(32):
        for z in range(32):
            if (15 <= x <= 22 and z >= 25) or (x >= 28 and 8 <= z <= 27) or (z <= 3 and 7 <= x <= 28):
                b.set((x, 0, z), rng.choice(['cobblestone','stone_bricks','andesite','stone_bricks']))
    # Main stone shell, deep foundation, oak floors.
    b.fill((9, 0, 5), (27, 0, 23), 'cobblestone')
    b.walls((9, 1, 5), (27, 11, 23), 'stone_bricks')
    b.fill((10, 0, 6), (26, 0, 22), 'spruce_planks')
    b.fill((10, 6, 6), (26, 6, 22), 'spruce_planks')
    b.fill((10, 12, 6), (26, 12, 22), 'spruce_planks')
    # Masonry weathering, restrained and concentrated near the base.
    for p in list(b.positions('stone_bricks')):
        x,y,z=p
        r=rng.random()
        if r < .09: b.set(p, 'andesite')
        elif r < .14: b.set(p, 'cracked_stone_bricks')
        elif y < 3 and r < .29: b.set(p, 'mossy_stone_bricks')
    # Projecting dressed-stone quoins, floor string courses, and eave corbels.
    for x in (9,27):
        for z in (5,23):
            for y in range(1,12):
                b.set((x,y,z), 'polished_andesite' if y%3 else 'chiseled_stone_bricks')
    for y in (0,6,11):
        b.walls((9,y,5),(27,y,23),'polished_andesite' if y!=6 else 'stone_bricks')
    for z in (5,23):
        for x in (12,18,24):
            b.set((x,11,z+(-1 if z==5 else 1)), 'stone_brick_stairs[facing='+('south' if z==5 else 'north')+',half=top]')
    for x in (9,27):
        for z in (7,12,17,22):
            b.set((x+(-1 if x==9 else 1),11,z),'stone_brick_stairs[facing='+('east' if x==9 else 'west')+',half=top]')
    # Narrow multi-light windows with projecting sills and lintels.
    def window_z(x,z,y,w=2):
        b.fill((x,y,z),(x+w-1,y+2,z),'light_blue_stained_glass_pane')
        out=-1 if z<15 else 1
        b.fill((x-1,y-1,z+out),(x+w,y-1,z+out),'stone_brick_slab[type=top]')
        b.fill((x-1,y+3,z),(x+w,y+3,z),'polished_andesite')
        for xx in (x-1,x+w):
            b.fill((xx,y,z),(xx,y+2,z),'stone_bricks')
        # The pale panes keep the tall casements light and transparent.
        if y == 8 and z == 23:
            b.clear((x-1,y-1,z+1),(x+w,y-1,z+1))
    def window_x(x,z,y,w=2):
        b.fill((x,y,z),(x,y+2,z+w-1),'light_blue_stained_glass_pane')
        out=-1 if x<18 else 1
        b.fill((x+out,y-1,z-1),(x+out,y-1,z+w),'stone_brick_slab[type=top]')
        b.fill((x,y+3,z-1),(x,y+3,z+w),'polished_andesite')
        # Stone jambs frame an uninterrupted glazed opening.
    for y in (2,8):
        for x in (12,22): window_z(x,5,y)
        for x in (12,23): window_z(x,23,y)
        for z in (8,14,20): window_x(27,z,y)
        for z in (8,13): window_x(9,z,y)
    # The large roof has stone verges, dark oak courses and a capped ridge.
    b.gable_roof((8,12,4),(28,12,24),'dark_oak_stairs',ridge='z',cap='stone_brick_slab')
    for i in range(10):
        y=12+i
        b.fill((9+i,y,5),(27-i,y,5),'stone_bricks')
        b.fill((9+i,y,23),(27-i,y,23),'stone_bricks')
        for z in (4,24):
            b.set((8+i,y,z),'stone_brick_stairs[facing=east]')
            b.set((28-i,y,z),'stone_brick_stairs[facing=west]')
    # Timber ribs and a tall attic casement break the broad front gable.
    for z in (5,23):
        b.fill((10,12,z),(26,12,z),'stripped_spruce_log[axis=x]')
        for x in (14,18,22):
            top=21-abs(18-x)
            b.fill((x,13,z),(x,top,z),'stripped_spruce_log')
        b.fill((17,14,z),(19,17,z),'light_blue_stained_glass_pane')
        b.fill((18,14,z),(18,18,z),'stone_bricks')
        b.fill((17,16,z),(19,16,z),'stone_bricks')
        b.fill((16,13,z),(20,13,z),'stone_brick_slab[type=top]')
    # Paired east-facing dormers project out of the great roof.
    for cz in (10, 18):
        b.fill((24,12,cz-1),(27,12,cz+3),'spruce_planks')
        b.clear((24,13,cz),(27,18,cz+2))
        for zz in (cz-1,cz+3):
            b.fill((24,13,zz),(27,16,zz),'stone_bricks')
        b.fill((27,13,cz),(27,17,cz+2),'stone_bricks')
        b.fill((27,14,cz),(27,16,cz+2),'light_blue_stained_glass_pane')
        b.fill((27,14,cz+1),(27,16,cz+1),'stone_bricks')
        b.fill((27,18,cz+1),(27,18,cz+1),'stone_bricks')
        b.fill((28,13,cz-1),(28,13,cz+3),'stone_brick_slab[type=top]')
        b.gable_roof((23,17,cz-1),(28,17,cz+3),'dark_oak_stairs',ridge='x',cap='stone_brick_slab')
        for i in range(2):
            b.set((28,17+i,cz-1+i),'stone_brick_stairs[facing=south]')
            b.set((28,17+i,cz+3-i),'stone_brick_stairs[facing=north]')
    # Tower; three usable floors, a steep hipped cap and a little finial.
    b.fill((3,0,16),(10,0,25),'cobblestone')
    b.walls((3,1,16),(10,16,25),'stone_bricks')
    for y in (0,6,12):
        b.fill((4,y,17),(9,y,24),'spruce_planks')
    for x in (3,10):
        for z in (16,25):
            b.fill((x,1,z),(x,16,z),'polished_andesite')
            for y in (3,9,15): b.set((x,y,z),'chiseled_stone_bricks')
    for y in (6,12,16): b.walls((3,y,16),(10,y,25),'polished_andesite')
    # Re-open links after stamping the intersecting tower walls.
    for y in (1,7):
        b.clear((9,y,19),(10,y+3,21))
        b.fill((9,y+3,19),(10,y+3,21),'spruce_log[axis=z]')
    for y in (2,8,14):
        window_z(6,25,y,2)
        window_x(3,19,y,2)
    b.pyramid_roof((2,17,15),(11,17,26),'dark_oak_stairs',cap='stone_brick_slab')
    b.fill((6,22,20),(7,22,21),'stone_brick_slab')
    b.set((6,23,20),'stone_brick_wall')
    b.set((6,24,20),'lantern')
    # Tower ladders sit in one corner, with trapdoor-sized floor openings.
    b.clear((4,12,17),(4,14,17))
    b.ladder((4,7,17),height=7,facing='east')
    # Broad, welcoming porch, stone columns, a smaller cross gable.
    b.fill((16,0,24),(22,0,27),'stone_bricks')
    b.fill((16,0,28),(22,0,28),'stone_brick_stairs[facing=north]')
    for x in (16,22):
        b.fill((x,1,26),(x,3,26),'stone_brick_wall')
        b.set((x,4,26),'chiseled_stone_bricks')
    b.fill((16,4,24),(16,4,27),'spruce_log[axis=z]')
    b.fill((22,4,24),(22,4,27),'spruce_log[axis=z]')
    b.fill((16,4,27),(22,4,27),'spruce_log[axis=x]')
    b.gable_roof((15,5,23),(23,5,28),'dark_oak_stairs',ridge='z',gable='spruce_planks',cap='stone_brick_slab')
    for i in range(4):
        b.set((15+i,5+i,28),'stone_brick_stairs[facing=east]')
        b.set((23-i,5+i,28),'stone_brick_stairs[facing=west]')
    b.set((19,7,28),'chiseled_stone_bricks')
    b.clear((18,1,23),(20,3,23))
    b.fill((18,1,23),(18,3,23),'spruce_log')
    b.fill((20,1,23),(20,3,23),'spruce_log')
    b.door((19,1,23),facing='south',block='spruce_door')
    b.set((19,3,23),'light_blue_stained_glass')
    for x in (17,21): b.set((x,3,24),'lantern')
    # Rear door for the kitchen garden.
    b.clear((25,1,5),(25,2,5))
    b.door((25,1,5),facing='north',block='spruce_door')
    b.set((25,3,4),'lantern')
    # Ground-floor: fitted kitchen, hearth, banqueting table, tower library.
    b.fill((21,1,6),(23,1,6),'barrel')
    b.set((26,1,6),'crafting_table')
    b.fill((26,1,8),(26,1,11),'spruce_planks')
    b.set((26,1,9),'cauldron')
    b.set((26,1,11),'furnace')
    b.set((22,2,6),'flower_pot')
    b.set((26,2,8),'lantern')
    b.fill((21,4,6),(23,4,6),'spruce_trapdoor[facing=north,half=top]')
    # Fireplace and its continuous chimney stack.
    b.fill((16,1,6),(19,4,7),'stone_bricks')
    b.clear((17,1,7),(18,2,7))
    b.fill((16,0,8),(19,0,8),'polished_andesite')
    b.set((17,1,7),'campfire'); b.set((18,1,7),'campfire')
    b.fill((16,3,8),(19,3,8),'stone_brick_slab[type=top]')
    b.fill((17,5,6),(18,24,7),'stone_bricks')
    for y in (13,21,24): b.fill((17,y,6),(18,y,7),'chiseled_stone_bricks')
    for x in (17,18):
        for z in (6,7):
            b.set((x,25,z),'cobblestone_wall')
            b.set((x,26,z),'stone_brick_slab')
    # Dining room and rug.
    b.fill((17,1,16),(23,1,20),'red_carpet')
    for z in range(16,21):
        b.set((17,1,z),'white_carpet'); b.set((23,1,z),'white_carpet')
    b.fill((19,1,17),(21,1,19),'spruce_fence')
    b.fill((19,2,17),(21,2,19),'spruce_slab[type=top]')
    for z in (17,19):
        b.set((18,1,z),'spruce_stairs[facing=east]')
        b.set((22,1,z),'spruce_stairs[facing=west]')
    b.set((20,3,18),'lantern')
    # Long sideboard, flowers and a stone-topped serving counter.
    b.fill((26,1,17),(26,1,21),'barrel')
    b.set((26,2,18),'flower_pot'); b.set((26,2,21),'lantern')
    # A cozy lounge and patterned hall runner give the entry a domestic scale.
    b.fill((12,1,15),(15,1,20),'blue_carpet')
    for z in range(12,23):
        b.set((16,1,z),'white_carpet')
    b.fill((12,1,16),(12,1,18),'spruce_stairs[facing=east]')
    b.fill((14,1,20),(15,1,20),'spruce_stairs[facing=north]')
    b.set((14,1,17),'spruce_fence')
    b.set((14,2,17),'spruce_slab[type=top]')
    b.set((14,3,17),'flower_pot')
    b.set((11,1,21),'barrel'); b.set((11,2,21),'lantern')
    # Wide ground-to-first staircase, with a supporting timber underside.
    for i in range(6):
        b.fill((10,1,7+i),(11,1+i,7+i),'spruce_planks')
    b.stairs((11,1,7),'south',steps=6,block='spruce_stairs',width=2,headroom=3)
    b.clear((10,6,10),(11,8,12))
    for z in range(9,13): b.set((12,7,z),'spruce_fence')
    b.set((12,8,12),'lantern')
    # Library's upholstered reading corner and wrap-around shelving.
    b.fill((4,1,21),(4,4,23),'bookshelf')
    b.fill((4,1,18),(4,4,18),'bookshelf')
    b.fill((5,1,17),(8,3,17),'bookshelf')
    b.fill((5,1,24),(8,1,24),'spruce_stairs[facing=north]')
    b.fill((6,1,20),(8,1,22),'green_carpet')
    b.set((8,1,18),'spruce_fence'); b.set((8,2,18),'spruce_slab[type=top]'); b.set((8,3,18),'lantern')
    # Bedroom suite on first floor; generous doors off an open landing.
    b.fill((19,7,18),(26,11,18),'stone_bricks')
    b.clear((20,7,18),(21,9,18))
    b.fill((19,10,18),(22,10,18),'spruce_log[axis=x]')
    b.fill((18,7,6),(18,11,11),'spruce_planks')
    b.clear((18,7,10),(18,9,11))
    # Custom beds with pillows and footboards, since bed blocks aren't in this palette.
    def bed(x,z,color):
        b.fill((x,7,z),(x+2,7,z+3),color+'_wool')
        b.fill((x,7,z),(x+2,7,z),'white_wool')
        b.fill((x,8,z-1),(x+2,8,z-1),'spruce_trapdoor[facing=north,open=true]')
        b.fill((x,8,z+3),(x+2,8,z+3),'spruce_trapdoor[facing=south,open=true]')
    bed(23,19,'blue')
    bed(14,7,'green')
    b.set((22,7,19),'barrel'); b.set((22,8,19),'lantern')
    b.set((13,7,7),'barrel'); b.set((13,8,7),'lantern')
    b.fill((20,7,22),(21,9,22),'bookshelf')
    b.fill((19,7,7),(19,9,9),'barrel')
    b.fill((14,7,19),(16,7,21),'red_carpet')
    b.fill((11,7,22),(13,7,22),'spruce_stairs[facing=north]')
    b.set((15,7,22),'spruce_fence'); b.set((15,8,22),'spruce_slab[type=top]'); b.set((15,9,22),'flower_pot')
    # First-floor study in the tower and an astronomy room above it.
    for yy in (7,13):
        b.fill((5,yy,18),(8,yy+2,18),'bookshelf')
        b.fill((5,yy,23),(8,yy,23),'spruce_slab[type=top]')
        b.set((8,yy+1,23),'lantern')
        b.set((6,yy,22),'spruce_stairs[facing=south]')
    b.set((5,13,20),'cartography_table')
    b.set((5,14,20),'brewing_stand')
    # Attic stair rises east from the upper hall to a fully usable loft.
    for i in range(6): b.fill((18+i,7,14),(18+i,7+i,15),'spruce_planks')
    b.stairs((18,7,14),'east',steps=6,width=2,block='spruce_stairs',headroom=3)
    b.clear((21,12,14),(23,14,15))
    for x in range(19,24): b.set((x,13,16),'spruce_fence')
    b.set((23,14,16),'lantern')
    # Exposed attic trusses and tidy storage under the rafters.
    for z in (10,18):
        b.fill((14,17,z),(22,17,z),'spruce_log[axis=x]')
        b.fill((18,17,z),(18,20,z),'spruce_log')
    for z in (8,11,19,21):
        b.set((13,13,z),'barrel'); b.set((13,14,z),'barrel')
        b.set((23,13,z),'barrel')
    b.fill((17,13,19),(19,13,21),'green_carpet')
    b.set((18,14,22),'lantern')
    # Pendant lights on both storeys. Chains attach to joists.
    for x,y,z in ((15,5,16),(23,5,13),(15,11,16),(21,11,11),(18,21,13)):
        b.set((x,y,z),'chain'); b.set((x,y-1,z),'lantern')
    b.set((18,22,13),'stone_brick_slab')
    # Planting beds with stone edging, flowering shrubs, and low garden walls.
    for x0,x1,z0,z1 in ((11,14,26,28),(24,26,26,28),(1,2,5,12),(29,30,14,22)):
        b.fill((x0,0,z0),(x1,0,z1),'mossy_cobblestone')
        for x in range(x0,x1+1):
            for z in range(z0,z1+1):
                b.set((x,1,z),'oak_leaves' if (x+z)%3 else 'flowering_azalea')
    for x in range(3,13):
        b.set((x,0,30),'stone_bricks')
        b.set((x,1,30),'cobblestone_wall')
    for x in (3,12,25,29):
        z=30
        b.fill((x,0,z),(x,2,z),'stone_bricks')
        b.set((x,3,z),'lantern')
    # A small courtyard tree, supported canopy and rooted trunk.
    b.fill((4,1,7),(4,5,7),'oak_log')
    b.fill((2,5,5),(6,6,9),'oak_leaves')
    b.fill((3,7,6),(5,7,8),'oak_leaves')
    b.fill((1,0,4),(7,0,10),'moss_block')
    # Wall brackets cast warm pools of light over the front walk.
    for x in (14,24):
        b.set((x,4,24),'stone_brick_wall')
        b.set((x,3,24),'lantern')
    # Break the courtyard tree's silhouette with an uneven crown.
    b.set((2,6,5),'air'); b.set((6,6,9),'air')
    b.set((2,5,4),'oak_leaves'); b.set((6,5,8),'oak_leaves')
    return b


if __name__ == '__main__':
    house=build()
    report=check(house)
    print(report)
    house.write('build.npz')
    view(house,'exterior_south_east.png',size=1100)
    view(house,'exterior_north_west.png',angle='north-west',size=1100)
    view(house,'exterior_south.png',angle='south',size=1000)
    view(house,'interior_ground.png',top=5,size=1100)
    view(house,'interior_upper.png',top=11,size=1100)
    view(house,'interior_attic.png',top=17,size=1000)
    view(house,'inside_dining_hall.png',angle='north-west',clip=((10,0,6),(26,5,22)),size=1100)
    view(house,'inside_library.png',angle='south-east',clip=((4,0,17),(9,5,24)),size=900)
    view(house,'inside_bedrooms.png',angle='north-west',clip=((10,6,6),(26,11,22)),size=1100)
    sheet(house,'sheet.png')
