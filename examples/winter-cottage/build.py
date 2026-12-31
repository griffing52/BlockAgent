# Prompt: "Small Winter House (a Minecraft stone house)". Written by GPT-6.1 Sol through Codex CLI.
"""Snowbound Cottage: a small furnished stone winter house."""
from blockagent import Build, check, view, sheet
import random


def build():
    b = Build('Snowbound Cottage', size=(30, 23, 30))
    rng = random.Random(21)

    # A soft-edged island of snow, with exposed stones along the trodden path.
    for x in range(1, 29):
        for z in range(1, 29):
            if ((x-14.5)/15)**4 + ((z-14.5)/15)**4 < 1.04:
                b.set((x, 0, z), 'snow_block')
    for x in range(2, 28):
        for z in range(2, 28):
            if b.get((x, 0, z)) != 'air' and rng.random() < .16:
                b.set((x, 1, z), 'snow')
    for z in range(22, 29):
        center = 14 if z < 25 else 15
        for x in range(center-1, center+2):
            b.clear((x, 1, z), (x, 1, z))
            b.set((x, 0, z), rng.choice(['cobblestone', 'stone', 'andesite', 'gravel']))
    for x,z in [(12,25),(17,27),(13,28),(17,24)]:
        b.set((x,0,z),'cobblestone')

    # Low stone plinth and a warm plank floor.
    b.fill((9, 0, 7), (19, 1, 18), 'cobblestone')
    b.fill((10,1,8),(18,1,17),'spruce_planks')
    for x in range(9,20):
        for z in range(7,19):
            if x in (9,19) or z in (7,18):
                b.set((x,1,z),'stone_bricks' if (x+z)%4 else 'cracked_stone_bricks')
    b.walls((9,2,7),(19,6,18),'stone_bricks')
    for x in range(9,20):
        for z in range(7,19):
            if x not in (9,19) and z not in (7,18):
                continue
            for y in range(2,6):
                r=rng.random()
                if r < .18: b.set((x,y,z),'cobblestone')
                elif r < .26: b.set((x,y,z),'andesite')
                elif r < .33: b.set((x,y,z),'cracked_stone_bricks')
    # Dressed quoins keep the stone texture controlled.
    for x in (9,19):
        for z in (7,18):
            b.fill((x,2,z),(x,5,z),'stone_bricks')
            b.set((x,6,z),'spruce_log')
    b.fill((9,6,7),(19,6,7),'spruce_log[axis=x]')
    b.fill((9,6,18),(19,6,18),'spruce_log[axis=x]')
    b.fill((9,6,8),(9,6,17),'spruce_log[axis=z]')
    b.fill((19,6,8),(19,6,17),'spruce_log[axis=z]')

    # Deep windows with stone sills and individual open spruce shutters.
    def front_window(cx, z, face):
        b.fill((cx,3,z),(cx+1,4,z),'glass_pane')
        outz=z+(1 if face=='south' else -1)
        b.fill((cx,2,outz),(cx+1,2,outz),'stone_brick_slab[type=top]')
        b.fill((cx,5,outz),(cx+1,5,outz),'spruce_slab[type=top]')
        for xx in (cx-1,cx+2):
            b.fill((xx,3,outz),(xx,4,outz),f'spruce_trapdoor[facing={face},open=true]')
        b.set((cx,3,outz),'snow')
    front_window(10,18,'south')
    front_window(17,18,'south')
    front_window(11,7,'north')
    front_window(16,7,'north')
    def side_window(x, z, face):
        b.fill((x,3,z),(x,4,z+2),'glass_pane')
        ox=x+(1 if face=='east' else -1)
        b.fill((ox,2,z),(ox,2,z+2),'stone_brick_slab[type=top]')
        b.fill((ox,5,z),(ox,5,z+2),'spruce_slab[type=top]')
        for zz in (z-1,z+3):
            b.fill((ox,3,zz),(ox,4,zz),f'spruce_trapdoor[facing={face},open=true]')
        b.set((ox,3,z),'snow')
        b.set((ox,3,z+2),'snow')
    side_window(9,11,'west')
    side_window(19,14,'east')
    b.door((14,2,18),facing='south',block='spruce_door')
    for x in (13,15): b.fill((x,2,19),(x,4,19),'stripped_spruce_log')
    b.fill((13,4,19),(15,4,19),'spruce_log[axis=x]')

    # The two gables are recessed one block behind a dark verge.
    for z in (7,18):
        for y in range(7,14):
            inset=y-7
            lo,hi=9+max(0,inset-1),19-max(0,inset-1)
            if lo<=hi: b.fill((lo,y,z),(hi,y,z),'spruce_planks')
        b.fill((14,7,z),(14,13,z),'spruce_log')
        b.fill((10,8,z),(18,8,z),'spruce_log[axis=x]')
        # A little diamond of frosted glass high in the open roof space.
        for x,y in [(14,9),(13,10),(14,10),(15,10),(14,11)]:
            b.set((x,y,z),'light_blue_stained_glass')
        b.set((14,12,z),'spruce_log')
    # Exposed ceiling ties and warm hanging lamps.
    for z in (9,14,17):
        b.fill((10,6,z),(18,6,z),'spruce_log[axis=x]')
    for z in (11,16):
        b.fill((10,6,z),(18,6,z),'spruce_log[axis=x]')
        b.set((14,5,z),'chain')
        b.set((14,4,z),'lantern')

    # Steep white roof, edged in spruce: quartz stairs model settled snow.
    for i in range(8):
        y=7+i
        xs=(7+i,21-i) if i<7 else (14,)
        for x in xs:
            facing='east' if x<14 else 'west'
            for z in range(5,21):
                if i==7:
                    block='spruce_slab[type=top]' if z in (5,20) else 'snow_block'
                else:
                    block=f'spruce_stairs[facing={facing}]' if z in (5,20) else f'quartz_stairs[facing={facing}]'
                b.set((x,y,z),block)
        if i<7:
            # Under the snow is a visible timber fascia at both gables.
            for x in xs:
                for z in (5,20):
                    if i>0: b.set((x,y-1,z),'spruce_planks')
    for z in range(6,20): b.set((14,15,z),'snow')
    # Eave brackets along the stone side walls.
    for x,face in [(8,'east'),(20,'west')]:
        for z in (7,10,15,18):
            b.set((x,6,z),f'spruce_stairs[facing={face},half=top]')

    # Open-fronted porch, with its own little snowy gable.
    b.fill((12,1,19),(16,1,22),'spruce_planks')
    for x in (12,16):
        b.fill((x,0,21),(x,1,21),'stone_bricks')
        b.fill((x,2,21),(x,4,21),'spruce_log')
        b.set((x,4,20),'spruce_stairs[facing=south,half=top]')
    b.fill((12,4,21),(16,4,21),'spruce_log[axis=x]')
    for x in (12,16):
        b.fill((x,2,19),(x,2,20),'spruce_fence')
    b.fill((13,0,23),(15,0,23),'stone_brick_stairs[facing=north]')
    b.fill((13,1,22),(15,1,22),'spruce_stairs[facing=north]')
    for i in range(4):
        for x in sorted({11+i,17-i}):
            for z in range(18,23):
                if i==3: block='spruce_slab[type=top]' if z==22 else 'snow_block'
                else:
                    face='east' if x<14 else 'west'
                    block=f'spruce_stairs[facing={face}]' if z==22 else f'quartz_stairs[facing={face}]'
                b.set((x,5+i,z),block)
    # Solid timber under the front verge joins porch and gable without a sealed pocket.
    b.fill((9,6,19),(19,6,20),'spruce_planks')
    for y in range(7,14):
        lo,hi=8+y-7,20-(y-7)
        b.fill((lo,y,19),(hi,y,20),'spruce_planks')
    b.fill((14,8,20),(14,13,20),'spruce_log')
    b.fill((10,8,20),(18,8,20),'spruce_log[axis=x]')
    for x,y in [(14,9),(13,10),(14,10),(15,10),(14,11)]:
        b.fill((x,y,18),(x,y,20),'light_blue_stained_glass')
    b.set((14,5,21),'lantern')
    b.set((13,2,17),'brown_carpet')
    b.set((14,2,17),'brown_carpet')
    b.set((15,2,17),'brown_carpet')

    # Tall battered chimney; the flue rises beyond the snowy east roof.
    b.fill((19,1,9),(20,13,10),'cobblestone')
    for y in range(2,14):
        for x in (19,20):
            for z in (9,10):
                if (x+z+y)%4==0: b.set((x,y,z),'stone_bricks')
    b.fill((19,12,9),(20,12,10),'stone_bricks')
    for x in (19,20):
        for z in (9,10): b.set((x,14,z),'cobblestone_wall')
    b.fill((18,15,8),(21,15,11),'stone_brick_slab')
    b.fill((19,16,9),(20,16,10),'snow')

    # A proper hearth, set into the east wall and connected to the flue.
    b.fill((17,1,9),(18,1,12),'stone_bricks')
    b.fill((18,2,9),(18,4,9),'stone_bricks')
    b.fill((18,2,12),(18,4,12),'stone_bricks')
    b.fill((19,2,11),(19,5,12),'stone_bricks')
    b.fill((18,4,9),(18,4,12),'stone_bricks')
    b.fill((17,4,9),(17,4,12),'spruce_slab[type=top]')
    b.set((18,2,10),'campfire')
    b.set((18,2,11),'campfire')
    b.fill((18,3,10),(18,3,11),'iron_bars')
    b.set((17,5,9),'lantern')
    b.set((17,2,12),'barrel')

    # Bed in a sheltered back corner, with headboard and a small bedside cabinet.
    b.fill((10,2,8),(11,2,8),'white_wool')
    b.fill((10,2,9),(11,2,10),'red_wool')
    b.fill((10,2,11),(11,2,11),'spruce_trapdoor[facing=south,open=true]')
    b.fill((10,3,8),(11,3,8),'spruce_trapdoor[facing=north,open=true]')
    b.set((12,2,8),'barrel')
    b.set((12,3,8),'lantern')
    b.fill((10,4,8),(12,4,8),'spruce_slab')
    b.set((11,5,8),'flower_pot')
    # Kitchen counter on the north wall, with storage and a wash basin.
    b.set((14,2,8),'crafting_table')
    b.set((15,2,8),'furnace')
    b.set((16,2,8),'cauldron')
    b.set((17,2,8),'barrel')
    b.fill((14,4,8),(17,4,8),'spruce_slab[type=top]')
    b.set((14,5,8),'flower_pot')
    b.set((16,5,8),'lantern')
    b.fill((17,2,15),(18,2,15),'bookshelf')
    b.fill((17,3,15),(18,3,15),'spruce_slab')
    b.set((18,4,15),'flower_pot')
    # A patterned wool rug keeps the center of the room readable.
    for x in range(12,17):
        for z in range(12,16):
            edge=x in (12,16) or z in (12,15)
            b.set((x,2,z),'red_carpet' if edge else 'white_carpet')
    # Dining nook looking out over the snowy west garden.
    b.set((10,2,14),'spruce_fence')
    b.set((10,3,14),'spruce_trapdoor[half=top]')
    b.set((11,3,14),'spruce_trapdoor[half=top]')
    b.set((10,4,14),'lantern')
    b.set((11,2,12),'spruce_stairs[facing=north]')
    b.set((11,2,16),'spruce_stairs[facing=south]')
    b.set((10,2,17),'chest')

    # A stacked firewood shelter leans against the west wall.
    b.fill((6,0,14),(8,0,17),'cobblestone')
    for y in (1,2):
        for z in range(14,18): b.set((7,y,z),'spruce_log[axis=x]')
    for z in (13,18): b.fill((6,1,z),(6,3,z),'spruce_fence')
    b.fill((6,4,13),(8,4,18),'spruce_slab')
    b.fill((6,5,13),(8,5,18),'snow')
    b.set((6,2,18),'lantern')

    # Spruce silhouettes: layered boughs carry little pockets of fresh snow.
    def tree(cx,cz,h):
        b.fill((cx,1,cz),(cx,h,cz),'spruce_log')
        for yy,r in [(h-7,2),(h-6,3),(h-4,2),(h-2,1),(h,0)]:
            yy=max(yy,3)
            for dx in range(-r,r+1):
                for dz in range(-r,r+1):
                    if abs(dx)+abs(dz)>r+1: continue
                    if abs(dx)==r and abs(dz)==r and r>1:continue
                    x,z=cx+dx,cz+dz
                    if (dx,dz)!=(0,0): b.set((x,yy,z),'spruce_leaves')
                    if (abs(dx)+abs(dz)+yy)%3!=0 or r==0:
                        b.set((x,yy+1,z),'snow')
            if r>0:
                b.fill((cx,yy+1,cz),(cx,yy+1,cz),'spruce_leaves')
        b.set((cx,h,cz),'spruce_leaves')
        b.set((cx,h+1,cz),'spruce_leaves')
        b.set((cx,h+2,cz),'snow')
    tree(4,7,12)
    tree(25,18,11)
    tree(24,4,9)
    # Snow hummocks, boulders and low evergreen shrubs.
    for x,z in [(4,21),(6,24),(23,25),(26,11),(4,13),(23,9)]:
        b.set((x,1,z),'cobblestone')
        b.set((x,2,z),'snow')
        b.set((x+1,1,z),'snow')
    for x,z in [(8,23),(21,22),(3,17),(26,25),(21,4)]:
        b.set((x,1,z),'spruce_leaves')
        b.set((x,2,z),'snow')
    # A low stone garden boundary and lantern posts frame the entrance.
    for x in list(range(6,11))+list(range(19,24)):
        b.set((x,1,25),'cobblestone_wall')
        if x%3!=0: b.set((x,2,25),'snow')
    for x in (11,18):
        b.set((x,1,25),'stone_bricks')
        b.fill((x,2,25),(x,3,25),'spruce_fence')
        b.set((x,4,25),'lantern')
    return b


if __name__ == '__main__':
    cottage = build()
    cottage.write('build.npz')
    print(check(cottage))
    print('Blocks:', cottage.count())
    view(cottage, 'preview.png', angle='south-east', size=1100)
    view(cottage, 'back.png', angle='north-west', size=1000)
    view(cottage, 'front.png', angle='south', size=1000)
    view(cottage, 'interior.png', angle='south-east', top=5,
         clip=((8,1,6),(20,6,19)), size=1100)
    view(cottage, 'interior_back.png', angle='north-west', top=4,
         clip=((9,1,7),(19,5,18)), size=1100)
    view(cottage, 'furnishings.png', angle='south-west', top=5,
         clip=((10,1,8),(18,6,17)), size=1100)
    view(cottage, 'interior_plan.png', angle='top', top=3,
         clip=((9,1,7),(19,4,18)), size=1000)
    sheet(cottage,'sheet.png',tile=600)
