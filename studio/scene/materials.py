"""Approximate surface colors and 1/16-cell display boxes. Source states remain intact."""
import re

woods=dict(dark_oak='59402d',pale_oak='e1dfcd',oak='bd925a',birch='dfce95',spruce='8e603a',jungle='b67851',acacia='b85c36',mangrove='923d38',cherry='edb5b3',bamboo='c9af57',crimson='853553',warped='36827d')
dyes=dict(light_blue='6bb8df',light_gray='b3b5ae',white='edece3',black='292931',gray='51565a',red='b33229',orange='e78030',yellow='f9c835',blue='3f539d',purple='743ba1',magenta='b850b1',pink='ed94ac',brown='845238',green='647735',lime='88b834',cyan='2794a2')
colors=dict(air='000000',stone='959594',stone_bricks='96999b',grass_block='8db859',dirt='987353',coarse_dirt='846249',dirt_path='cdad66',gravel='9b9593',granite='a78072',andesite='909296',diorite='cfccc4',calcite='e5e2da',sand='f1dca0',podzol='926441',moss_block='71944b',mud='5d5555',clay='a9b1c3',cobblestone='898c8d',water='3599b3',lava='ff7735',snow='f7fbff',grass='94bb54',barrel='915c31',chest='cd8639',trapped_chest='b56835',iron_block='dce0e0',gold_block='ffcd3a',diamond_block='65e1dc',emerald_block='46c784',obsidian='282336',nether_portal='9e4cca',bricks='ad5f4d',bookshelf='ab7942',crafting_table='a56837',beacon='79f7ef',sea_lantern='cefff5',flowering_azalea_leaves='9aab75',lantern='ffbc45',chain='47474e',iron_chain='47474e',iron_bars='777a7f',leaf_litter='b48748',pink_petals='f5acc2',wildflowers='ffe18d',poppy='e84739',dandelion='ffca29',wheat='daba51',hay_block='d6a438',pumpkin='e38228',melon='98b542',redstone_wire='bc3622',farmland='754b31',netherrack='733730',magma_block='cd5626',tnt='d54a39')
families=[('deepslate_tile','39404b'),('deepslate','50545c'),('blackstone','3d3544'),('nether_brick','492736'),('prismarine','58a499'),('quartz','f5f1e7'),('sandstone','e9d197'),('copper','bc7350'),('stone_brick','999b9c'),('brick','b77159'),('glass','9ac9d4'),('iron','bbc1c6'),('leaves','5d9348'),('grass','94be56'),('moss','74924d'),('ice','8ac5ec'),('torch','ffd875'),('glowstone','ffcc72'),('shroomlight','ffaa58'),('end_rod','ffefae'),('vine','578849'),('redstone','923035'),('tuff','777c76'),('amethyst','9e7bca'),('snow','f4f6fa')]
def color(n):
    if n in colors:return colors[n]
    if n.endswith('leaves'):
        return {'cherry':'f7b8c9','spruce':'396d58','birch':'8db34f','oak':'649542','dark_oak':'426e36','azalea':'7daa52'}.get(n[:-7],'528347')
    if n in ('kelp','kelp_plant','seagrass','tall_seagrass','bubble_column'):return colors['water']
    for k,v in dyes.items():
        if n.startswith(k+'_') and not n.endswith('_ore'):
            if 'terracotta' in n:return {'blue':'504163','red':'a44d36','white':'e3c6b5','cyan':'626a70','yellow':'c18a38','orange':'b56236'}.get(k,v)
            return v
    for k,v in woods.items():
        if n.startswith((k+'_','stripped_'+k+'_')):
            if n.endswith(('_log','_wood')) and not n.startswith('stripped_'):
                return {'birch':'dedcca','spruce':'513a29','oak':'6f5335','cherry':'4f3540'}.get(k,'564031')
            return v
    for k,v in families:
        if k in n:return v
    return '90908c'

def render(s):
    n,*kv=s.split('\t'); p=dict(v.split('=',1) for v in kv)
    c=int(color(n),16); boxes=[]; add=lambda *a:boxes.append(a)
    face=p.get('facing','north'); dirs=['north','east','south','west']
    f=dirs.index(face) if face in dirs else 0
    def rotate(i,*box):
        a,b,z,u,v,w=box
        for _ in range(i%4):a,z,u,w=16-w,a,16-z,u
        add(a,b,z,u,v,w)
    def links(b,y,thick):
        for i,d in enumerate(dirs):
            if p.get(d) in ('low','tall','true'):rotate(i,8-thick,b,0,8+thick,16 if p[d]=='tall' else y,8)
    layer=0;kind=0
    if n in ('air','void_air','cave_air','studio:unknown','light','barrier','structure_void'):return [0,0,0,[]]
    if n in ('water','kelp','kelp_plant','tall_seagrass','seagrass','bubble_column'):layer=1
    elif n.endswith('leaves'):layer=2
    elif n in ('leaf_litter','pink_petals','wildflowers','vine','short_grass','tall_grass','fern','large_fern','poppy','dandelion','wheat','carrots','potatoes','beetroots','sugar_cane','bamboo','lily_pad') or n.endswith(('_flower','_tulip','_sapling')):
        layer=3
        if n in ('leaf_litter','pink_petals','wildflowers','lily_pad'):add(3,0,3,13,1,13)
        elif n=='vine':
            for i,d in enumerate(dirs):
                if p.get(d)=='true':rotate(i,0,0,0,16,16,1)
            if not boxes:add(0,15,0,16,16,16)
        else:add(5,0,5,11,7 if n=='short_grass' else 14,11)
    if n=='grass_block':kind=1
    elif 'glass' in n:kind=2
    elif 'lantern' in n or 'torch' in n or n in ('glowstone','shroomlight','end_rod','lava','beacon'):kind=3
    elif n.endswith(('_planks','_log','_wood')):kind=4
    elif 'bricks' in n:kind=5
    if n.endswith('_slab') and p.get('type')!='double':
        b=8 if p.get('type')=='top' else 0;add(0,b,0,16,b+8,16)
    elif n.endswith('_stairs'):
        a=8 if p.get('half')=='top' else 0;b=8-a;t=b+8
        add(0,a,0,16,a+8,16);shape=p.get('shape','straight')
        u=8 if shape.endswith('right') else 0
        if shape.startswith('outer'):rotate(f,u,b,0,u+8,t,8)
        else:
            rotate(f,0,b,0,16,t,8)
            if shape.startswith('inner'):rotate(f,u,b,8,u+8,t,16)
    elif n.endswith('_trapdoor'):
        b=13 if p.get('half')=='top' else 0
        if p.get('open')=='true':rotate(f,0,0,13,16,16,16)
        else:add(0,b,0,16,b+3,16)
    elif n.endswith('_door'):
        if p.get('open')=='true':f+=1 if p.get('hinge')=='left' else -1
        rotate(f,0,0,13,16,16,16)
    elif n.endswith('_fence'):
        add(6,0,6,10,16,10);links(6,9,1);links(12,15,1)
    elif n.endswith('_wall'):
        add(4,0,4,12,16 if p.get('up')=='true' else 13,12);links(0,13,3)
    elif n.endswith('_pane') or n=='iron_bars':add(7,0,7,9,16,9);links(0,16,1)
    elif n.endswith(('_wall_sign','_wall_banner')) or n=='ladder':rotate(f,0,3,14,16,14,16)
    elif n.endswith('_sign'):rotate(f,0,5,7,16,15,9);add(7,0,7,9,6,9)
    elif n in ('chest','trapped_chest','ender_chest'):add(1,0,1,15,14,15)
    elif n in ('lantern','soul_lantern'):
        b=6 if p.get('hanging')=='true' else 0;add(4,b,4,12,b+10,12)
    elif n.endswith(('torch','chain','end_rod','lightning_rod')):add(7,0,7,9,12 if 'torch' in n else 16,9)
    elif n.endswith(('_carpet','_pressure_plate')) or n in ('redstone_wire','repeater','comparator'):add(0,0,0,16,1,16)
    elif n.endswith('_bed'):add(0,0,0,16,9,16)
    elif n.endswith(('_head','_skull')):add(4,0,4,12,8,12)
    elif n=='snow':add(0,0,0,16,2*int(p.get('layers',1)),16)
    elif n.endswith('_gate'):rotate(f,0,5,6,16,15,10)
    elif n in ('campfire','soul_campfire','stonecutter'):add(0,0,0,16,8,16)
    elif n.startswith('potted_') or n=='flower_pot':add(5,0,5,11,7,11)
    return [c,layer,kind,boxes or [(0,0,0,16,16,16)]]
