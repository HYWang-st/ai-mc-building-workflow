"""Render an exported single-region file with native selection shapes."""
from math import radians,sin,cos
import subprocess
from PIL import Image
from env import ROOT,CACHE,native
from nbt import decode,unpack,xyz

COLORS={
 'grass_block':'84a958','dirt':'93694b','dirt_path':'bea36d','water':'419eab',
 'moss_block':'739243','moss_carpet':'77984b','azalea':'60883c','flowering_azalea':'879c56',
 'cherry_leaves':'f6acc8','oak_leaves':'547c34','spruce_leaves':'335c40','cherry_log':'4f323d','cherry_wood':'593841',
 'pink_petals':'ffacc7','lily_pad':'52833d','short_grass':'87ae53','fern':'598742','pink_tulip':'fa8db8',
 'white_tulip':'fff4ef','allium':'cc91d4','clay':'adb3be','gravel':'b1aaa4','coarse_dirt':'8b7054',
 'sand':'e2d6af','white_wool':'eeeae1','white_concrete':'e8e4de','white_terracotta':'edd9c9',
 'calcite':'eeeae0','white_stained_glass':'c2d6d5','white_stained_glass_pane':'c4d6d8','glass_pane':'b7d8db',
 'smooth_stone':'b8b6b1','stone':'8f9090','cobblestone':'838484','andesite':'949592','polished_andesite':'a3a5a1',
 'mossy_cobblestone':'848868','mossy_stone_bricks':'858971','cobbled_deepslate':'46474e','tuff':'74796d',
 'stone_bricks':'94918d','lantern':'ffb23b','iron_chain':'373843','barrel':'906035','chest':'c38536',
 'crafting_table':'94603d','bookshelf':'b87b4c','furnace':'737171','smoker':'725947','blast_furnace':'797373',
 'stonecutter':'97836c','composter':'94603b','pink_bed':'f6a4b8','white_bed':'fff0e2','red_carpet':'ab3830',
 'pink_carpet':'f08fa9','white_carpet':'faf6ed','brown_carpet':'78432d','gray_carpet':'565962',
 'stripped_spruce_log':'805a39','stripped_dark_oak_log':'503528','stripped_cherry_log':'e6ac9c',
 'stripped_mangrove_log':'ac483f','spruce_log':'513723','dark_oak_log':'3d2c20','bamboo':'7c9a36',
 'water_cauldron':'445359','light_gray_wool':'aea499','mud_bricks':'967252','packed_mud':'91765e',
 'yellow_wool':'f8c527','yellow_terracotta':'ba8523','orange_terracotta':'a25426','terracotta':'985e44',
 'brown_terracotta':'4d3324','brown_wool':'724829','red_concrete':'8e2121','red_wool':'a12723',
 'pink_concrete':'d6658f','light_blue_wool':'3aafd9','light_blue_concrete':'2489c7',
 'prismarine_bricks':'63ac9e','prismarine':'639c97','dark_prismarine':'345c4c','end_stone':'dcdf9e',
 'sand':'dbcfa3','sandstone':'d8cb9c','iron_block':'dcdcdc','gray_concrete':'373a3e',
 'light_gray_concrete':'7d7d73','brain_coral_block':'cf5b9f','horn_coral_block':'d8c842',
 'tube_coral_block':'3157cf','sea_pickle':'8b9d3d','cyan_wool':'158a91','oxidized_copper':'52a385'}
COLORS.update({
 'glass':'b9d9da','wheat':'d3b54a','carrots':'e0963c','potatoes':'c8a45e','beetroots':'98364a',
 'farmland':'6f4b33','sugar_cane':'8fbf60','hay_block':'d9bb50','soul_sand':'5a4434','nether_wart':'7e1e2b',
 'ladder':'8d6a42','candle':'e5cd93','chiseled_bookshelf':'b67f4e','mud':'6b4d3d','red_bed':'b7312d',
 'enchanting_table':'6c1f36','brewing_stand':'c39a54','lectern':'b07a42','lightning_rod':'b0896c',
 'stripped_oak_log':'c8aa70','anvil':'4a4a4c','grindstone':'8c8780','smithing_table':'7d6e64',
 'loom':'b89670','cartography_table':'8d6d45','fletching_table':'c4a66c','campfire':'d88b31',
 'cake':'e8dcc0','cauldron':'464a4e','jukebox':'8f6a4b','note_block':'7d5a3c',
 'beehive':'c89b41','carved_pumpkin':'e49936','orange_tulip':'f2a03e','azure_bluet':'e4e8f3',
 'cornflower':'5283bc','red_tulip':'c43f3c','oxeye_daisy':'f0efe1','dandelion':'f4d63c',
 'poppy':'d43833','lily_of_the_valley':'e9f4e3','potted_fern':'8a9a6a','potted_azure_bluet':'8a9a6a'})
PREFIX={'deepslate_tile':'414452','deepslate_brick':'525356','polished_deepslate':'555764','stone_brick':'949493',
        'spruce':'966739','dark_oak':'593723','cherry':'eeb7a7','mangrove':'a33f38','oak':'bd9258',
        'pale_oak':'e9d8bd','birch':'dac28c','bamboo':'ceb555','cobbled_deepslate':'454750',
        'polished_andesite':'a3a5a1','smooth_stone':'b8b6b1','cobblestone':'838484','andesite':'949592'}

# Warm-sea palette shared by the static and interactive renderers.
COLORS.update(dict(ender_chest='293344',pink_wool='f4a3b9',smooth_quartz='f7f4ed',quartz_block='eee9e4',quartz_pillar='eee9df',
    quartz_bricks='eae7e2',sea_lantern='bafff9',end_rod='fff4cf',amethyst_block='9972cc',
    pearlescent_froglight='ffe1f6',ochre_froglight='ffe4a0',verdant_froglight='d2ffce',
    light_blue_stained_glass='59c9ee',cyan_stained_glass='159da9',purple_stained_glass='9974e5',
    pink_stained_glass='ffabcc',stripped_birch_log='ead6a6',end_stone_bricks='e8dfa3',
    fire_coral_block='ed4656',bubble_coral_block='b05ac9'))
PREFIX.update(smooth_quartz='f7f4ed',quartz='eee9da')
for coral in ('tube','bubble','fire','brain','horn'):
    for suffix in ('','_fan','_wall_fan'):
        COLORS[coral+'_coral'+suffix]=COLORS[coral+'_coral_block']

COLORS.update(dict(snow='f3f7fb',powder_snow='e9f1f7',ice='9cc7ea',packed_ice='8fb4dd',waxed_cut_copper_stairs='cc724c',waxed_cut_copper='cf7750',waxed_cut_copper_slab='cd7855',yellow_stained_glass='ffe194',
    lime_stained_glass='93dc76',green_stained_glass='3ca985',cyan_concrete='19949e',blue_concrete='4454aa',
    orange_concrete='e98933',lime_concrete='71ba40',stripped_birch_log='ecdfa8',hopper='53535a',
    redstone_wire='ae4441',comparator='b68a78',repeater='c59279',redstone_wall_torch='ec5245'))
COLORS.update(dict(stripped_jungle_log='b78151',jungle_log='66462f',azalea_leaves='659745',jungle_leaves='45824a',bamboo_mosaic='ceae5e',
    bamboo_mosaic_slab='cfad65',waxed_oxidized_cut_copper='40aa9f',light_blue_bed='70c4de',smooth_sandstone='eadcae',
    sandstone_stairs='e4d9b0',orange_stained_glass='ffae51',cyan_carpet='28b3ad',light_blue_carpet='70c2ef',
    gray_wool='555560',brown_wool='865434',cyan_concrete='198b94'))
def material(t,shape):
    b=t['Name'][10:]
    c=COLORS.get(b,next((v for k,v in PREFIX.items() if b.startswith(k)), '918779'))
    m=0
    if b.endswith(('_log','_wood','_planks','_door','_trapdoor')):m=2
    if b.endswith('_leaves') or b in ['azalea','flowering_azalea']:m=1
    if b=='water':m=3;shape='0 0 0 1 0.88 1'
    if b=='lantern':m=4
    if 'deepslate' in b:m=5
    if b=='grass_block':m=6
    if b=='glass' or b.endswith('_stained_glass'):m=10 if b=='glass' else 11
    if b.endswith('froglight') or b in ('end_rod','sea_lantern'):m=12
    if b=='barrel':m=8
    if b.endswith('_door'):m=9
    if b=='pink_petals':
        shape=' '.join(f'{x} 0 {z} {x+.23} .055 {z+.23}' for x,z in [(.2,.1),(.62,.27),(.17,.61),(.68,.68)][:int(t['Properties']['flower_amount'])])
    if b in ('fern','short_grass') or b.endswith('_tulip'):shape='.3 0 .32 .65 .55 .7'
    if b in ('wheat','carrots','potatoes','beetroots'):shape='.14 0 .14 .86 .72 .86'
    if b=='sugar_cane':shape='.25 0 .25 .7 1 .7'
    if b=='nether_wart':shape='.15 0 .15 .85 .42 .85'
    rgb=' '.join(str(v) for v in bytes.fromhex(c))
    return f'{rgb} {m} {len(shape.split())//6} {shape}'

class Preview:
    def __init__(self,path):
        r=next(iter(decode(path,True)['Regions'].values()))
        self.size=xyz(r['Size'])
        pal=r['BlockStatePalette']
        lookup={id(v):i for i,v in enumerate(pal)}
        self.cells=[(p,lookup[id(v)]) for p,v in unpack(r)]
        shapes=CACHE/(path.stem+'.shapes')
        if not shapes.exists() or shapes.stat().st_mtime<path.stat().st_mtime:
            native(CACHE/(path.stem+'.indices'),path,shapes)
        self.mats=[material(t,s) for t,s in zip(pal,shapes.read_text().splitlines(),strict=True)]
        binary=CACHE/'light';src=ROOT/'studio/light.cpp'
        if not binary.exists() or binary.stat().st_mtime<src.stat().st_mtime:
            subprocess.run(['clang++','-std=c++17','-O3',src,'-o',binary],check=True)

    def view(self,path,az=30,el=30,width=1920,samples=10,clip=None,pad=1.09):
        a,e=radians(az),radians(el)
        coords=[];ids=[]
        for (x,y,z),i in self.cells:
            if i and clip and not clip(x,y,z):i=0
            ids.append(str(i))
            if i:
                u=(x+.5)*cos(a)-(z+.5)*sin(a)
                v=(y+.5)*cos(e)-((x+.5)*sin(a)+(z+.5)*cos(a))*sin(e)
                coords.append((u,v))
        U,V=zip(*coords);u=(min(U)+max(U))/2;v=(min(V)+max(V))/2
        span=(max(U)-min(U)+1.55)*pad
        height=round(width*(max(V)-min(V)+1.75)*pad/span)
        center=(u*cos(a)-v*sin(a)*sin(e),v*cos(e),-u*sin(a)-v*cos(a)*sin(e))
        params=[' '.join(map(str,(*self.size,len(self.mats)))),*self.mats,' '.join(ids),
                ' '.join(map(str,(width,height,samples,a,e,span,*center)))]
        out=subprocess.run([CACHE/'light'],input='\n'.join(params).encode(),stdout=subprocess.PIPE,check=True)
        im=Image.frombytes('RGB',(width,height),out.stdout)
        im.save(path)