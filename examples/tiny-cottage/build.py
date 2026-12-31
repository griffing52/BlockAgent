# Prompt: "Tiny House (a Minecraft starter house)". Written by GPT-6.1 Sol through Codex CLI.
"""Hearth & Hazel — a tiny, furnished starter cottage with a sleeping loft."""
from pathlib import Path
from blockagent import Build, check, view, sheet


def build():
    b = Build('Hearth & Hazel | tiny starter cottage', size=(24, 16, 25))

    # An irregular little clearing, with a gently bending gravel approach.
    for x in range(1, 23):
        for z in range(1, 24):
            if ((x - 11.5) / 11) ** 2 + ((z - 12) / 11.7) ** 2 < 1:
                b.set((x, 0, z), 'grass_block')
    for z in range(18, 24):
        cx = 11 if z < 20 else 12 if z < 22 else 13
        for x in range(cx - 1, cx + 2):
            b.set((x, 0, z), 'gravel' if (x + z) % 4 else 'andesite')
    for p in [(9,0,20),(14,0,21),(10,0,22),(14,0,24),(12,0,24)]:
        b.set(p, 'cobblestone')

    # Nine by nine shell; a stone footing, pale infill and exposed oak framing.
    b.fill((7, 0, 6), (15, 0, 14), 'cobblestone')
    b.fill((8, 0, 7), (14, 0, 13), 'oak_planks')
    b.walls((7, 1, 6), (15, 4, 14), 'birch_planks')
    b.walls((7, 1, 6), (15, 1, 14), 'stone_bricks')
    for x,z in [(7,6),(15,6),(7,14),(15,14)]:
        b.fill((x,1,z),(x,4,z),'stripped_oak_log[axis=y]')
    for z in (6,14):
        b.fill((7,4,z),(15,4,z),'stripped_oak_log[axis=x]')
    for x in (7,15):
        b.fill((x,4,7),(x,4,13),'stripped_oak_log[axis=z]')
    for p in [(7,1,8),(7,1,12),(9,1,6),(14,1,6),(15,1,11),(8,1,14)]:
        b.set(p,'mossy_stone_bricks')

    # Front windows and door. The sills and flower boxes stand proud of the wall.
    for x in (10,12):
        b.fill((x,1,14),(x,3,14),'stripped_oak_log[axis=y]')
    b.door((11,1,14),facing='south',block='spruce_door')
    b.set((11,3,14),'stripped_oak_log[axis=x]')
    for xa,xb in [(8,9),(13,14)]:
        b.fill((xa,2,14),(xb,3,14),'glass_pane')
        for x in range(xa,xb+1):
            b.set((x,1,15),'grass_block')
            b.set((x,1,16),'spruce_trapdoor[facing=south,open=true]')
            b.set((x,2,15),'poppy' if x % 2 else 'oxeye_daisy')
        b.fill((xa,4,15),(xb,4,15),'spruce_slab[type=bottom]')
    # Side windows, oak shutters and projecting stone sills.
    for x,outside in [(7,6),(15,16)]:
        for za,zb in [(8,9),(11,12)]:
            b.fill((x,2,za),(x,3,zb),'glass_pane')
            b.fill((outside,1,za),(outside,1,zb),'stone_brick_slab[type=top]')
            for z in (za-1,zb+1):
                b.set((outside,2,z),f'spruce_trapdoor[facing={"west" if x==7 else "east"},open=true]')
    b.fill((10,2,6),(12,3,6),'glass_pane')
    b.fill((10,1,5),(12,1,5),'stone_brick_slab[type=top]')

    # Gable ends sit behind the roof overhang; dark edging outlines the silhouette.
    for y in range(5,10):
        inset = y-5
        for z in (6,14):
            b.fill((7+inset,y,z),(15-inset,y,z),'birch_planks')
    for z in (6,14):
        b.fill((8,5,z),(14,5,z),'stripped_oak_log[axis=x]')
        b.fill((10,6,z),(12,7,z),'glass_pane')
        b.set((11,8,z),'stripped_oak_log[axis=y]')
        b.fill((10,8,z),(12,8,z),'stripped_oak_log[axis=x]')
        b.fill((10,5,z+(-1 if z==6 else 1)),(12,5,z+(-1 if z==6 else 1)), 'spruce_slab[type=top]')
    # The front gable projects over the porch, closing the space above its awning.
    for y in range(5,10):
        i = y - 5
        b.fill((7+i,y,15),(15-i,y,15),'birch_planks')
    b.fill((8,5,15),(14,5,15),'stripped_oak_log[axis=x]')
    b.fill((10,6,15),(12,7,15),'glass_pane')
    b.fill((10,8,15),(12,8,15),'stripped_oak_log[axis=x]')
    b.fill((10,5,16),(12,5,16),'spruce_slab[type=top]')
    b.gable_roof((6,5,5),(16,5,15),'spruce_stairs',ridge='z',cap='dark_oak_slab')
    for i in range(5):
        for z in (5,15):
            b.set((6+i,5+i,z),'dark_oak_stairs[facing=east]')
            b.set((16-i,5+i,z),'dark_oak_stairs[facing=west]')
    # Eave undersides and small timber brackets give the roof real thickness.
    for x,face in [(6,'east'),(16,'west')]:
        b.fill((x,4,5),(x,4,15),f'dark_oak_stairs[facing={face},half=top]')
    for x in (6,16):
        for z in (6,10,14):
            b.set((x,3,z),'spruce_fence')

    # A shallow entry porch with its own pitched-down awning.
    b.fill((10,0,15),(12,0,17),'spruce_planks')
    b.fill((10,0,18),(12,0,18),'stone_brick_stairs[facing=north]')
    for x in (10,12):
        b.set((x,1,17),'stone_brick_wall')
        b.fill((x,2,17),(x,3,17),'spruce_fence')
    b.fill((9,4,15),(13,4,15),'dark_oak_slab[type=top]')
    b.fill((9,4,16),(13,4,16),'spruce_stairs[facing=north]')
    b.fill((9,3,17),(13,3,17),'dark_oak_stairs[facing=north]')
    b.set((11,3,16),'lantern')

    # Rear sleeping loft, an open balustrade and a ladder beside the stove.
    b.fill((8,4,7),(14,4,9),'spruce_planks')
    b.fill((8,4,10),(12,4,10),'stripped_oak_log[axis=x]')
    b.fill((8,5,10),(12,5,10),'spruce_fence')
    b.fill((13,1,9),(13,3,9),'stripped_oak_log[axis=y]')
    b.ladder((13,1,10),height=5,facing='south')
    # A low double mattress, white pillows and a moss-green quilt.
    b.fill((9,5,7),(10,5,8),'white_wool')
    b.fill((9,6,7),(10,6,7),'white_carpet')
    b.fill((9,6,8),(10,6,8),'green_carpet')
    b.set((12,5,7),'barrel')
    b.set((12,6,7),'lantern')
    b.set((8,5,7),'bookshelf')

    # Kitchen under the loft, with all the essentials of a starter base.
    for x,block in [(8,'crafting_table'),(9,'barrel'),(10,'furnace'),(11,'barrel'),(12,'chest')]:
        b.set((x,1,7),block)
    b.set((9,2,7),'flower_pot')
    b.set((11,2,7),'lantern')
    b.set((14,1,8),'smoker')
    b.set((14,2,8),'stone_brick_wall')
    b.set((14,3,8),'stone_bricks')
    b.set((14,1,7),'barrel')
    # Window seat, small table and a rug in the double-height living space.
    b.fill((8,1,11),(8,1,12),'spruce_stairs[facing=west]')
    b.set((8,1,10),'spruce_trapdoor[facing=north,open=true]')
    b.set((8,1,13),'spruce_trapdoor[facing=south,open=true]')
    b.set((10,1,11),'oak_fence')
    b.set((10,2,11),'spruce_slab[type=bottom]')
    b.set((14,1,12),'chest')
    b.set((14,1,13),'barrel')
    b.set((14,2,13),'lantern')
    b.fill((11,1,11),(12,1,12),'green_carpet')
    b.set((11,1,13),'white_carpet')
    b.set((12,1,13),'white_carpet')
    b.set((11,7,11),'chain')
    b.fill((11,8,11),(11,9,11),'chain')
    b.set((11,6,11),'lantern')

    # External masonry flue, tied to the east kitchen stove.
    b.fill((16,0,8),(17,7,8),'bricks')
    b.fill((16,8,8),(16,9,8),'bricks')
    for p in [(16,1,8),(17,3,8),(16,6,8),(16,9,8)]:
        b.set(p,'stone_bricks')
    b.fill((16,8,7),(16,8,9),'brick_slab[type=top]')
    b.set((16,10,8),'campfire')
    for z in (7,9):
        b.fill((16,9,z),(16,10,z),'brick_wall')
    b.fill((16,11,7),(16,11,9),'stone_brick_slab[type=bottom]')

    # Stacked split logs under a little lean-to on the west wall.
    b.fill((5,0,8),(5,0,12),'cobblestone')
    for z in range(8,13):
        b.set((5,1,z),'oak_log[axis=x]')
        if z != 10:
            b.set((5,2,z),'oak_log[axis=x]')
    b.fill((4,3,7),(4,3,13),'spruce_stairs[facing=east]')
    b.fill((5,3,7),(6,3,13),'spruce_slab[type=top]')
    for z in (7,13):
        b.fill((4,1,z),(4,2,z),'spruce_fence')

    # A tiny fenced kitchen garden and a rain barrel.
    for x in (19,20):
        for z in range(9,14):
            b.set((x,0,z),'farmland')
            b.set((x,1,z),'wheat' if x==19 else 'carrots')
    b.fill((18,0,9),(18,0,13),'water')
    for z in (8,14):
        b.fill((18,1,z),(21,1,z),'oak_fence')
    b.fill((21,1,9),(21,1,13),'oak_fence')
    b.set((18,1,15),'composter')
    b.set((17,0,5),'cobblestone')
    b.set((17,1,5),'barrel')
    b.set((17,2,5),'spruce_trapdoor[half=top]')

    # A small birch, hedges and restrained wildflowers frame the house.
    b.fill((4,1,4),(4,5,4),'birch_log')
    for y,r in [(4,2),(5,2),(6,1),(7,0)]:
        for dx in range(-r,r+1):
            for dz in range(-r,r+1):
                if abs(dx)+abs(dz) <= r+1 and (dx or dz or y>5):
                    b.set((4+dx,y,4+dz),'birch_leaves')
    for x,z in [(6,17),(7,18),(8,19),(16,16),(17,17),(18,18),(8,4),(9,3),(13,3)]:
        b.set((x,1,z),'oak_leaves')
    for x,z,flower in [(4,16,'oxeye_daisy'),(5,18,'poppy'),(7,20,'oxeye_daisy'),(16,20,'cornflower'),(17,19,'oxeye_daisy'),(20,16,'poppy'),(9,21,'fern'),(3,12,'fern'),(14,4,'fern'),(11,3,'oxeye_daisy'),(18,6,'fern')]:
        b.set((x,1,z),flower)
    # A low garden bench and a lantern on the approach.
    b.fill((5,1,20),(7,1,20),'spruce_stairs[facing=north]')
    b.set((15,1,20),'cobblestone_wall')
    b.set((15,2,20),'lantern')
    return b


if __name__ == '__main__':
    out = Path(__file__).resolve().parent
    house = build()
    report = check(house)
    print(report)
    print(report.stats)
    house.write(out / 'build.npz')
    view(house,out / 'front.png',angle='south-east',size=1100)
    view(house,out / 'back.png',angle='north-west',size=1100)
    view(house,out / 'front_west.png',angle='south-west',size=1000)
    view(house,out / 'interior.png',angle='south-east',top=3,clip=((7,0,6),(15,5,14)),size=1000)
    view(house,out / 'interior_open.png',angle='south-east',top=3,clip=((8,0,7),(14,3,13)),size=1000)
    view(house,out / 'loft.png',angle='south-east',top=6,clip=((7,4,6),(15,10,11)),size=1000)
    sheet(house,out / 'sheet.png',floors=[1,5],tile=600)
