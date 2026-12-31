"""Parametric block grid. +X east, +Y up, +Z south. Coordinates are inclusive."""
from collections import Counter,deque
from pathlib import Path
import json,time,struct,csv
from env import ROOT,CACHE,defaults,native,DATA_VERSION,AUTHOR,lang_zh
from nbt import write,decode,unpack,packed,Long,xyz

D={'north':(0,-1),'east':(1,0),'south':(0,1),'west':(-1,0)}
def turn(d,n):return list(D)[(list(D).index(d)+n)%4]
def step(p,d,n=1):
    x,y,z=p;dx,dz=D[d]
    return x+n*dx,y,z+n*dz

def pos(t):return dict(zip('xyz',t))
def span(a,b):return range(min(a,b),max(a,b)+1)
def partial(b):
    return b.endswith(('_stairs','_slab','_door','_trapdoor','_carpet','_leaves','_pane','_bed','_fence','_gate')) or b in {
        'air','lantern','water','iron_chain','lily_pad','pink_petals','short_grass','azalea','flowering_azalea','bamboo','torch','poppy','fern','allium','cornflower','composter','stonecutter','grindstone','chest','dirt_path'}

class Build:
    def __init__(self,w,h,d):
        self.size=w,h,d
        self.grid={}
        self.defaults=defaults()

    def put(self,x,y,z,b,**props):
        p=x,y,z
        if not all(0<=c<l for c,l in zip(p,self.size)):raise IndexError((p,b))
        if b=='air':
            self.grid.pop(p,None)
            return
        attrs=self.defaults[b].copy()
        if props.keys()-attrs.keys():raise ValueError((p,b,props))
        attrs.update({k:str(v).lower() for k,v in props.items()})
        self.grid[p]=b,attrs

    def box(self,x,y,z,X,Y,Z,b,**props):
        for i in span(x,X):
            for j in span(y,Y):
                for k in span(z,Z):self.put(i,j,k,b,**props)

    def at(self,x,y,z):return self.grid.get((x,y,z),('air',{}))[0]

    def door(self,x,y,z,wood='spruce',face='south',hinge='left'):
        for i,half in enumerate(('lower','upper')):
            self.put(x,y+i,z,wood+'_door',facing=face,half=half,hinge=hinge)

    def stair(self,x,y,z,material,d,top=False):
        self.put(x,y,z,material+'_stairs',facing=d,half='top' if top else 'bottom')

    def connect(self):
        # Stair corners, pane/fence connections and persistent leaf distance.
        def stair_dir(p,half):
            b,a=self.grid.get(p,('air',{}))
            if b.endswith('_stairs') and a['half']==half:return a['facing']
        queue=deque()
        for p,(b,a) in self.grid.items():
            if b.endswith(('_log','_wood')):queue.append((p,0))
            if b.endswith('_leaves'):a.update(distance='7',persistent='true')
            if b.endswith(('_pane','_fence')):
                for d in D:
                    other,oa=self.grid.get(step(p,d),('air',{}))
                    connect=not partial(other) or other.endswith('_pane' if b.endswith('_pane') else '_fence')
                    if other.endswith('_gate') and b.endswith('_fence'):connect=oa['facing'] in [turn(d,1),turn(d,-1)]
                    if other.endswith('_stairs'):connect=oa['facing']==turn(d,2)
                    a[d]=str(connect).lower()
            if b.endswith('_stairs'):
                f=a['facing'];h=a['half'];a['shape']='straight'
                for n,style in [(1,'outer'),(-1,'inner')]:
                    g=stair_dir(step(p,f,n),h)
                    if g in [turn(f,-1),turn(f,1)] and stair_dir(step(p,g,-n),h)!=f:
                        a['shape']=style+('_left' if g==turn(f,-1) else '_right')
                        break
        while queue:
            p,k=queue.popleft()
            if k>=6:continue
            x,y,z=p
            for q in [(x,y+1,z),(x,y-1,z),*(step(p,d) for d in D)]:
                b,a=self.grid.get(q,('air',{}))
                if b.endswith('_leaves') and int(a['distance'])>k+1:
                    a['distance']=str(k+1);queue.append((q,k+1))

    def export(self,name,description,out=None):
        self.connect()
        w,h,d=self.size
        palette=[];index={};values=[]
        def register(b,a):
            key=b,tuple(sorted(a.items()))
            if key not in index:
                index[key]=len(palette)
                tag={'Name':'minecraft:'+b}
                if a:tag['Properties']=a
                palette.append(tag)
            return index[key]
        register('air',{})
        for y in range(h):
            for z in range(d):
                for x in range(w):values.append(register(*self.grid.get((x,y,z),('air',{}))))
        now=Long(int(time.time()*1000))
        meta=dict(Name=name,Description=description,Author=AUTHOR,
            TimeCreated=now,TimeModified=now,RegionCount=1,EnclosingSize=pos(self.size),
            TotalVolume=w*h*d,TotalBlocks=len(self.grid))
        region=dict(Position=pos((0,0,0)),Size=pos(self.size),BlockStatePalette=palette,
            BlockStates=packed(values,len(palette)),Entities=[],TileEntities=[],PendingBlockTicks=[],PendingFluidTicks=[])
        target=(out or ROOT/'建筑/投影文件')/(name+'.litematic')
        tmp=CACHE/target.name
        write(tmp,dict(Version=7,SubVersion=1,MinecraftDataVersion=DATA_VERSION,Metadata=meta,Regions={name:region}))
        # Independent GZip/NBT readback + MC state validation + Litematica's bit reader.
        a=decode(tmp,True)
        r=a['Regions'][name]
        if r['BlockStatePalette']!=palette or xyz(r['Size'])!=self.size:raise ValueError('Palette or dimension mismatch')
        indices=CACHE/(name+'.indices');shapes=CACHE/(name+'.shapes')
        native(indices,tmp,shapes)
        if indices.read_bytes()!=struct.pack('>'+str(len(values))+'I',*values):raise ValueError('Litematica index mismatch')
        for p,t in unpack(r):
            if (t['Name'][10:],t.get('Properties',{}))!=self.grid.get(p,('air',{})):raise ValueError(p)
        if tmp!=target:tmp.replace(target)
        print(target,self.size,len(self.grid),'blocks',len(palette),'states',len(values),'cells verified')
        return target

    def materials(self,path):
        lang=lang_zh()
        counts=Counter()
        for b,a in self.grid.values():
            if a.get('half')=='upper' or a.get('part')=='head':continue
            counts[b]+=2 if a.get('type')=='double' else int(a.get('flower_amount',1))
        with path.open('w',encoding='utf-8-sig',newline='') as f:
            writer=csv.writer(f)
            writer.writerow(['材料','ID','物品数或水源格数','说明'])
            for b,n in counts.most_common():
                note={'water':'水源格数，备两桶水循环补源','grass_block':'可利用现有草地','dirt_path':'用锹右键泥土','cherry_leaves':'剪刀采集，手放不消失','pink_petals':'按每格花瓣层数计'}.get(b,'')
                writer.writerow([lang.get('block.minecraft.'+b,b),'minecraft:'+b,n,note])

