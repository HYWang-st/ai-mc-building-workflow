"""雪岸听涛亭 · 示例设计源（可直接改的方块设计稿）。

坐标约定：西北最低角为 (0, 0, 0)，+X 向东、+Y 向上、+Z 向南；地面层为局部 Y=0。
"""
from model import Build

NAME = '雪岸听涛亭'
DESCRIPTION = '17×11×13 石基木亭：深板岩四坡顶覆雪、樱桃叶檐角，正面（南侧）三格门洞，地面层局部 Y=0'


def ring(b, y, x0, z0, x1, z1, block, **props):
    """只铺一圈边线。"""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if x in (x0, x1) or z in (z0, z1):
                b.put(x, y, z, block, **props)


def design():
    b = Build(17, 11, 13)
    # 石台基与橡木地板
    b.box(0, 0, 0, 16, 0, 12, 'stone_bricks')
    b.box(1, 1, 1, 15, 1, 11, 'oak_planks')
    # 六根云杉立柱（前后各三根，托住屋脊）
    for x, z in ((1, 1), (8, 1), (15, 1), (1, 11), (8, 11), (15, 11)):
        b.box(x, 1, z, x, 5, z, 'spruce_log')
    # 檐下横梁
    for z in (1, 11):
        b.box(1, 5, z, 15, 5, z, 'stripped_spruce_log', axis='x')
    for x in (1, 15):
        b.box(x, 5, 1, x, 5, 11, 'stripped_spruce_log', axis='z')
    # 南侧云杉栏杆，中间留三格门洞
    for x in range(2, 15):
        if x in (7, 8, 9):
            continue
        b.put(x, 2, 11, 'spruce_fence')
    # 阶梯式四坡屋顶
    b.box(0, 6, 0, 16, 6, 12, 'deepslate_tiles')
    b.box(1, 7, 2, 15, 7, 10, 'deepslate_tiles')
    b.box(3, 8, 4, 13, 8, 8, 'deepslate_tiles')
    b.box(5, 9, 5, 11, 9, 7, 'deepslate_tiles')
    b.box(7, 10, 6, 9, 10, 6, 'deepslate_tile_slab', type='bottom')
    # 每一层屋顶外露的檐圈覆薄雪
    ring(b, 7, 0, 0, 16, 12, 'snow', layers=1)
    ring(b, 8, 1, 2, 15, 10, 'snow', layers=1)
    ring(b, 9, 3, 4, 13, 8, 'snow', layers=1)
    # 四角樱桃树叶与亭内吊灯
    for x, z in ((0, 0), (16, 0), (0, 12), (16, 12)):
        b.put(x, 7, z, 'cherry_leaves', persistent='true')
    b.put(8, 4, 6, 'lantern', hanging='true')
    return b


VIEWS = [
    ('全景', dict(az=32, el=27, width=1600, samples=12)),
    ('正南', dict(az=0, el=12, width=1400, samples=8)),
    ('俯视', dict(az=0, el=89, width=1200, samples=5)),
]
