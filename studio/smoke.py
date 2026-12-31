"""Offline file-format fixture, kept outside the deliverable folder."""
from model import Build,CACHE
b=Build(9,4,7)
b.box(0,0,0,8,0,6,'stone')
b.door(2,1,1,'cherry')
b.put(1,1,4,'iron_chain')
b.put(0,1,2,'spruce_log',axis='x')
for i,d in enumerate(('north','east','south','west')):
    b.stair(2*i,1,3,'deepslate_tile',d,i>1)
    b.put(2*i,1,5,'cherry_slab',type='top' if i%2 else 'bottom')
b.export('格式测试','26.3',CACHE)
