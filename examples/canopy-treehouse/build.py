# Prompt: "Round TreeHouse (a Minecraft tree house)". Written by GPT-6.1 Sol through Codex CLI.
"""The Canopy Roundhouse — a furnished, walkable home in an old oak."""
from math import sqrt, sin, cos
from random import Random
from blockagent import Build, check, view, render


def build():
    b = Build('The Canopy Roundhouse', size=(32, 32, 32))
    rng = Random(41)
    def put(x,y,z,block):
        if 0 <= x < 32 and 0 <= y < 32 and 0 <= z < 32:
            b.set((x,y,z),block)
    def disk(cx,cz,r):
        return {(x,z) for x in range(32) for z in range(32) if (x-cx)**2+(z-cz)**2 <= r*r}
    def edge(cells):
        return {(x,z) for x,z in cells if any((x+dx,z+dz) not in cells for dx,dz in [(1,0),(-1,0),(0,1),(0,-1)])}
    def branch(a,c,width=1):
        b.line(a,c,'oak_log')
        if width > 1:
            b.line((a[0]+1,a[1],a[2]),(c[0]+1,c[1],c[2]),'oak_log')
    def foliage(cx,cy,cz,rx,ry,rz):
        for x in range(max(0,int(cx-rx)), min(32,int(cx+rx)+1)):
            for y in range(max(0,int(cy-ry)),min(32,int(cy+ry)+1)):
                for z in range(max(0,int(cz-rz)),min(32,int(cz+rz)+1)):
                    d=((x-cx)/rx)**2+((y-cy)/ry)**2+((z-cz)/rz)**2
                    if d <= 1 and (d < .78 or rng.random() > .18):
                        if b.get((x,y,z)) == 'air':
                            put(x,y,z,'azalea' if rng.random()<.035 else ('birch_leaves' if rng.random()<.23 else 'oak_leaves'))

    # A softly irregular forest clearing, with a winding approach.
    ground=set()
    for x in range(1,32):
        for z in range(1,32):
            r=sqrt((x-16)**2+(z-16)**2)
            if r < 14.6 + .65*sin(x*.72)+.6*cos(z*.63):
                ground.add((x,z))
                put(x,0,z,'grass_block' if rng.random()>.10 else 'moss_block')
    for z in range(22,31):
        mid=27+(z-22)//4
        for x in range(mid-1,mid+2):
            put(x,0,z,rng.choice(['dirt_path','coarse_dirt','gravel']))
    # Massive fluted trunk and long buttress roots.
    for y in range(0,27):
        for x in range(15,18):
            for z in range(14,17):
                if y < 21 or (x,z)!=(17,16):
                    put(x,y,z,'oak_log')
    b.fill((14,0,14),(18,5,16),'oak_log')
    b.fill((15,0,13),(17,7,17),'oak_log')
    for dx,dz,L in [(-1,0,8),(1,0,7),(0,1,8),(0,-1,8),(-1,-1,6),(1,1,6),(-1,1,6),(1,-1,6)]:
        for i in range(2,L+1):
            x,z=16+dx*i,15+dz*i
            h=max(0,4-i//2)
            for y in range(h+1):
                put(x,y,z,'oak_log[axis='+('x' if dx else 'z')+']')
                if dx==0: put(x+1,y,z,'oak_log[axis=z]')
                elif dz==0: put(x,y,z+1,'oak_log[axis=x]')
            if i>4 and rng.random()<.7: put(x,h+1,z,'moss_carpet')
    # Branches carry both the platform and the living crown.
    for end in [(8,9,12),(24,9,13),(10,9,23),(22,9,23),(16,9,6)]:
        branch((16,4,15),end,2)
    for a,c,w in [((16,16,14),(9,24,8),2),((9,24,8),(6,26,6),1),
                  ((16,19,14),(23,26,8),2),((23,26,8),(26,27,6),1),
                  ((16,17,15),(26,24,15),1),((16,16,15),(6,22,18),2),
                  ((16,24,15),(18,29,14),1)]:
        branch(a,c,w)

    # Circular deck: a heavy rim, radial joists and a lighter plank field.
    deck=disk(16,16,10.3)
    rim=edge(deck)
    for x,z in deck:
        put(x,9,z,'dark_oak_slab[type=top]')
        put(x,10,z,'dark_oak_planks' if (x,z) in rim else 'spruce_planks')
    for dx,dz in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,1),(1,-1),(-1,-1)]:
        length=9 if not dx*dz else 6
        b.line((16,9,16),(16+dx*length,9,16+dz*length),'stripped_spruce_log[axis='+('x' if dx else 'z')+']')
    for x,z in rim:
        put(x,11,z,'spruce_fence')
    # Balustrade accent posts and warm deck lights.
    for x,z in [(9,9),(23,9),(6,16),(26,16),(9,23),(23,23),(16,6),(16,26)]:
        if (x,z) in deck:
            put(x,11,z,'dark_oak_log')
            put(x,12,z,'lantern')

    # A circular wall with exposed structural posts.
    room=disk(16,16,7.3)
    wall=edge(room)
    for x,z in room:
        put(x,10,z,'birch_planks' if (x+z)%4 else 'oak_planks')
    posts={(14,9),(18,9),(14,23),(18,23),(9,14),(9,18),(23,14),(23,18),
           (11,11),(21,11),(11,21),(21,21)}
    for x,z in wall:
        for y in range(11,16):
            block='birch_planks' if y in (11,15) else 'light_blue_stained_glass_pane'
            if (x,z) in posts: block='stripped_spruce_log'
            put(x,y,z,block)
        put(x,16,z,'dark_oak_log[axis='+('x' if abs(z-16)>abs(x-16) else 'z')+']')
    b.door((16,11,23),'south','spruce_door')
    put(16,13,23,'glass_pane')
    # Window boxes on four sides, with individual flowers.
    for x in (15,17):
        put(x,11,24,'spruce_trapdoor[facing=south,open=true]')
        put(x,12,24,'flower_pot')
    for z in (13,15,17,19):
        for x in (8,24):
            if b.get((x+(1 if x==8 else -1),12,z))!='air':
                put(x,11,z,'spruce_slab[type=top]')
                put(x,12,z,'flower_pot')
    # Sweeping conical roof. Each ring is genuinely hollow inside.
    radii=[9.0,8.0,6.8,5.5,4.1,2.8,1.6]
    for k,r in enumerate(radii):
        y=16+k
        outer=disk(16,16,r)
        inner=disk(16,16,radii[k+1] if k+1<len(radii) else 0)
        for x,z in outer-inner:
            dx,dz=x-16,z-16
            facing=('west' if dx>0 else 'east') if abs(dx)>abs(dz) else ('north' if dz>0 else 'south')
            if k==0:
                put(x,y,z,'dark_oak_stairs[facing='+facing+']')
            else:
                put(x,y,z,'dark_prismarine')
    # Close apex around the living trunk, never cap the tree itself.
    for x,z in disk(16,16,1.6): put(x,22,z,'dark_prismarine')
    # Restore trunk through the roof after applying the roof skin.
    for y in range(10,28):
        for x in range(15,18):
            for z in range(14,17):
                if y<24 or (x==16 and z==15): put(x,y,z,'oak_log')
    # Front porch portico, fitted below the broad conical eaves.
    for x in (14,18):
        b.fill((x,11,25),(x,13,25),'stripped_spruce_log')
        put(x,14,25,'dark_oak_stairs[facing=south,half=top]')
    b.fill((14,14,24),(18,14,25),'spruce_slab[type=top]')
    b.fill((14,15,24),(18,15,24),'dark_oak_slab')
    put(15,13,25,'lantern'); put(17,13,25,'lantern')
    # Furnishing: a blue sleeping alcove, kitchen, library and dining nook.
    for x in (19,20):
        put(x,11,12,'white_wool')
        for z in (13,14): put(x,11,z,'cyan_wool')
        put(x,11,15,'spruce_trapdoor[facing=south,open=true]')
    put(21,11,13,'barrel'); put(21,12,13,'lantern')
    for x in range(13,15):
        put(x,11,11,'barrel')
        put(x,12,11,'spruce_slab')
    put(12,11,12,'smoker'); put(12,12,12,'flower_pot')
    put(11,11,13,'cauldron'); put(13,11,12,'crafting_table')
    for x,z in [(17,10),(18,10),(19,11)]:
        put(x,11,z,'bookshelf');put(x,12,z,'bookshelf')
    put(18,11,12,'lectern')
    # West-facing sofa with arms and a reading lamp.
    for z in range(16,20):
        put(11,11,z,'spruce_stairs[facing=west]')
        put(10,12,z,'spruce_trapdoor[facing=west,open=true]')
    put(11,11,15,'barrel');put(11,12,15,'lantern')
    put(11,11,20,'spruce_slab')
    put(19,11,19,'spruce_fence');put(19,12,19,'oak_slab')
    put(19,13,19,'flower_pot')
    for x,z,f in [(18,19,'west'),(20,19,'east'),(19,20,'south')]:
        put(x,11,z,'spruce_stairs[facing='+f+']')
    for x in range(13,17):
        for z in range(19,22):
            put(x,11,z,'cyan_carpet' if x in (14,15) and z==20 else 'white_carpet')
    for x,z in [(13,13),(19,16),(13,20),(19,21)]:
        ceiling = next(y for y in range(16,24) if b.get((x,y,z))!='air')
        b.fill((x,15,z),(x,ceiling-1,z),'chain')
        put(x,14,z,'lantern')
    # Treeside balcony furnishings: a bench and planters.
    for z in range(14,19): put(7,11,z,'spruce_stairs[facing=west]')
    for x,z in [(10,23),(22,23),(11,8),(21,8)]:
        put(x,11,z,'barrel');put(x,12,z,'oak_leaves');put(x,13,z,'flowering_azalea')

    # Two wide turning flights: ground -> east landing -> round deck.
    b.fill((27,6,22),(28,6,23),'spruce_planks')
    b.stairs((27,0,29),'north',6,'spruce_stairs',width=2)
    b.stairs((26,7,22),'west',4,'spruce_stairs',width=2)
    # Open the junction in the deck rail and guarantee a full landing.
    b.clear((22,11,21),(24,13,22))
    for x in range(22,25):
        for z in (21,22):
            if x<=23: put(x,10,z,'spruce_planks')
    for i in range(6):
        z=29-i
        for x in (26,29):
            put(x,i,z,'dark_oak_slab[type=top]')
            put(x,i+1,z,'spruce_fence')
    for x,z in [(29,22),(29,23)]:
        put(x,6,z,'spruce_planks');put(x,7,z,'spruce_fence')
    for i in range(4):
        x=26-i
        put(x,7+i,23,'dark_oak_planks');put(x,8+i,23,'spruce_fence')
        put(x,7+i,20,'dark_oak_slab[type=top]');put(x,8+i,20,'spruce_fence')
    for x,z,h in [(28,23,6),(24,22,9)]:
        b.fill((x,0,z),(x,h,z),'stripped_spruce_log')
        put(x,1,z,'mossy_cobblestone')
    put(29,8,22,'lantern');put(26,2,29,'lantern')
    # Crown arranged into separate lobes; the house remains visible below it.
    for args in [(8,27,7,6,3,5),(21,28,7,7,3,5),(26,25,15,4,3,4),
                 (6,24,18,4,3,4),(16,29,14,5,2,4),
                 (11,26,11,4,2.5,4),(23,27,12,4,2.5,4)]:
        foliage(*args)
    # Hanging tendrils and vines on the bark, short enough to reveal windows.
    for x,z,top,length in [(4,17,23,4),(7,20,23,3),(26,17,24,4),(27,12,24,3),(10,6,26,3),(21,5,27,3)]:
        for y in range(top-length,top+1):
            if b.get((x,y,z))=='air': put(x,y,z,'vine')
    for y in range(3,9): put(14,y,15,'vine')
    # A little rope swing beneath the western bough.
    for x in (5,7):
        b.fill((x,4,18),(x,21,18),'chain')
    b.fill((5,3,18),(7,3,18),'dark_oak_slab')
    b.line((5,22,18),(8,22,18),'oak_log[axis=x]')
    # Lanterns hang from the platform, illuminating the roots at dusk.
    for x,z in [(11,12),(21,12),(11,21),(21,21)]:
        b.fill((x,7,z),(x,8,z),'chain');put(x,6,z,'lantern')
    # Low woodland planting, stone outcrops and fallen timber.
    for x,z in sorted(ground):
        if b.get((x,1,z))!='air' or sqrt((x-16)**2+(z-16)**2)<8: continue
        if 25<=x<=30 and z>=20: continue
        roll=rng.random()
        if roll<.035: put(x,1,z,rng.choice(['fern','short_grass','azure_bluet','oxeye_daisy','red_mushroom']))
    for cx,cz in [(5,11),(23,5),(10,28)]:
        for dx,dz in [(0,0),(1,0),(0,1)]:
            put(cx+dx,0,cz+dz,'mossy_cobblestone');put(cx+dx,1,cz+dz,'mossy_cobblestone_slab')
        put(cx,1,cz,'mossy_cobblestone')
    # Reeds, clustered shrubs and a still lily pond below the deck.
    pond=disk(7,25,2.8)
    bank=edge(disk(7,25,3.8))
    for x,z in bank:
        put(x,0,z,'mossy_cobblestone' if (x+z)%3==0 else 'moss_block')
    for x,z in pond:
        put(x,0,z,'water')
        if b.get((x,1,z))!='air': put(x,1,z,'air')
    for x,z in [(6,25),(8,26)]: put(x,1,z,'lily_pad')
    for x,z in [(4,24),(5,28),(8,22)]:
        put(x,1,z,'sugar_cane');put(x,2,z,'sugar_cane')
    for cx,cz in [(4,14),(22,4),(13,28),(27,10),(9,4),(4,21)]:
        for dx,dz in [(0,0),(1,0),(0,1)]:
            put(cx+dx,1,cz+dz,'birch_leaves' if (cx+cz)%2 else 'oak_leaves')
        put(cx,2,cz,'oak_leaves')
        put(cx+1,2,cz,'flowering_azalea')
        put(cx+2,1,cz+1,'fern')
    for z in (8,9):
        b.fill((3,1,z),(6,1,z),'oak_log[axis=x]')
    return b


if __name__ == '__main__':
    b = build()
    report = check(b)
    print(report)
    assert report.ok, str(report)
    b.write('build.npz')
    view(b,'preview.png',size=1200)
    view(b,'northwest.png',angle='north-west',size=1200)
    view(b,'southwest.png',angle='south-west',size=1200)
    view(b,'interior.png',top=13,clip=((7,9,7),(26,16,26)),size=1200)
    render(b, top=15, clip=((10,10,10),(22,15,22)), angle='south-east', elev=45, size=1200).save('room_detail.png')
    render(b, top=15, clip=((10,10,10),(22,15,22)), angle='north-west', elev=45, size=1200).save('room_reverse.png')
