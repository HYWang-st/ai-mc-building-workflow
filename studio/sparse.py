"""Sparse regions without block entity payloads or ticks. Air requires explicit opt-in."""
import csv, json, hashlib, os, struct, subprocess, tempfile, time
from collections import Counter
from itertools import permutations, product
from pathlib import Path
import env, nbt
from model import Build, pos

def validate(path,work,digests,*,clears=0,origin=()):
    cp=env.classpath(work=work,fabric=True)
    subprocess.run([env._java_tool('javac'),'-cp',cp,'-d',work,Path(__file__).with_name('ReadSparse.java').resolve()],check=True,cwd=work)
    subprocess.run([env._java_tool('java'),'-Xmx1536m',*env.JAVA_OPTS,f'-Dmc.dv={env.DATA_VERSION}','-cp',cp,'ReadSparse',path,str(clears),*map(str,origin)],check=True,cwd=work)
    assert dict(s.split('\t') for s in (work/'readback.tsv').read_text().splitlines())==digests

def ranges(lo,hi):
    return [range(a,b+1) for a,b in zip(lo,hi)]

def boxes(grid,axes):
    remaining=set(grid)
    for q in sorted(grid,key=lambda p:(p[1],p[2],p[0])):
        if q not in remaining:continue
        hi=list(q)
        for k in axes:
            face=ranges(q,hi)
            while True:
                face[k]=(hi[k]+1,)
                if not all(p in remaining for p in product(*face)):break
                hi[k]+=1
        remaining.difference_update(product(*ranges(q,hi)))
        yield q,tuple(hi)
    assert not remaining

def encode_region(grid,lo,hi,*,allow_clear=False):
    w,h,d=(b-a+1 for a,b in zip(lo,hi))
    pal=[dict(Name='minecraft:air')]
    lookup={};values=[]
    xs,ys,zs=ranges(lo,hi)
    for y,z,x in product(ys,zs,xs):
        m,props=grid[x,y,z]
        if m=='air' and allow_clear and not props:
            values.append(0)
            continue
        assert m not in ('air','cave_air','void_air','structure_void')
        key=m,tuple(sorted(props.items()))
        if key not in lookup:
            tag=dict(Name='minecraft:'+m)
            if props:tag['Properties']=props
            lookup[key]=len(pal)
            pal.append(tag)
        values.append(lookup[key])
    digest=hashlib.sha256(struct.pack('>'+str(len(values))+'H',*values)).hexdigest()
    return dict(Position=pos(lo),Size=pos((w,h,d)),BlockStatePalette=pal,
                BlockStates=nbt.packed(values,len(pal)),Entities=[],TileEntities=[],
                PendingBlockTicks=[],PendingFluidTicks=[]),digest

class SparseBuild(Build):
    """Pre-connected Build grids in world coordinates with one shared origin."""
    def __init__(self,groups,folder):
        points=[q for g in groups.values() for q in g]
        self.origin=tuple(map(min,zip(*points)))
        top=tuple(map(max,zip(*points)))
        super().__init__(*(b-a+1 for a,b in zip(self.origin,top)))
        self.groups={};self.folder=folder
        for prefix,g in groups.items():
            sub={tuple(a-b for a,b in zip(q,self.origin)):v for q,v in g.items()}
            assert not sub.keys() & self.grid.keys()
            self.groups[prefix]=sub
            self.grid.update(sub)
        assert len(points)==len(self.grid)

    def export(self,name,description,out):
        if not __debug__:raise ValueError('Do not run with -O')
        target=out/(name+'.litematic')
        rs={};digests={};counts={}
        for prefix,g in self.groups.items():
            split=min((list(boxes(g,order)) for order in permutations(range(3))),key=len)
            counts[prefix]=len(split)
            for i,(lo,hi) in enumerate(split,1):
                key=f'{prefix}_{i:04d}'
                rs[key],digests[key]=encode_region(g,lo,hi)
        now=nbt.Long(int(time.time()*1000))
        meta=dict(Name=name,Description=description,Author='AI Minecraft 建筑工作室',
                  RegionCount=len(rs),TotalBlocks=len(self.grid),TotalVolume=len(self.grid),
                  EnclosingSize=pos(self.size),TimeCreated=now,TimeModified=now)
        data=dict(Version=7,SubVersion=1,MinecraftDataVersion=env.DATA_VERSION,Metadata=meta,Regions=rs)
        with tempfile.TemporaryDirectory(dir=env.CACHE) as temp:
            work=Path(temp)
            path=work/target.name
            nbt.write(path,data)
            read=nbt.decode(path,True)
            assert read==data
            cells={}
            for r in read['Regions'].values():
                off=nbt.xyz(r['Position'])
                for local,t in nbt.unpack(r):
                    q=tuple(a+b for a,b in zip(off,local))
                    assert q not in cells
                    cells[q]=(t['Name'].removeprefix('minecraft:'),t.get('Properties',{}))
            assert cells==self.grid
            validate(path,work,digests)
            report=dict(file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                        origin=self.origin,size=self.size,regions=len(rs),by_group=counts,
                        cells=len(cells),air=0,duplicates=0,java=env.VERSION,litematica=env.LITEMATICA.name if env.LITEMATICA else '',
                        offline_load=True,world_test=False)
            log=self.folder/'投影校验.json'
            if target.exists() and (not log.exists() or json.loads(log.read_text())['sha256']!=hashlib.sha256(target.read_bytes()).hexdigest()):
                raise FileExistsError('投影已变更，请先核对 '+str(target))
            path.replace(target)
            log.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
            print(report)
        return target

    def materials(self,path):
        super().materials(path)
        states=Counter((m,p.get('level','')) for m,p in self.grid.values())
        with path.open(encoding='utf-8-sig') as f:rows=list(csv.reader(f))
        rows[0][2]='物品数或流体格数'
        for row in rows:
            if row[1]=='minecraft:water':
                n=states['water','0']
                row[-1]=f'水源 {n} 格，流动水 {int(row[2])-n} 格。水桶可重复使用'
            if row[1] in ('minecraft:cave_vines','minecraft:cave_vines_plant'):
                row[-1]='按藤蔓格数计，使用发光浆果催生'
        with path.open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(rows)
