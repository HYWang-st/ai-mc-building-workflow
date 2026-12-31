"""Assemble two vertically stacked NPZs with a measured linear storage correction.
All coordinates in the configuration are inclusive. No Litematic writing.
"""
import csv, hashlib, json, sys
from pathlib import Path
import numpy as np
from importer import AIR,write_json

def read(folder):
    meta=json.loads((folder/'采集记录.json').read_text())
    proof=json.loads((folder/'独立校验.json').read_text())
    cfg=json.loads((folder/'场景.json').read_text())
    if hashlib.sha256((folder/cfg['input']).read_bytes()).hexdigest()!=meta['sha256']:raise ValueError('原件摘要变化')
    with np.load(folder/'体素.npz') as data:
        grid=data['grid'];pal=data['palette'].tolist()
        if not np.array_equal(data['origin'],meta['origin']):raise ValueError('坐标错误')
    if hashlib.sha256(grid.astype('>u2')).hexdigest()!=proof['indexSHA256BE16']:raise ValueError('索引校验失败')
    with (folder/'方块状态.csv').open() as f:
        if [s.replace('\t',' ') for s in pal]!=[q['state'] for q in csv.DictReader(f)]:raise ValueError('调色板不匹配')
    with (folder/'方块实体定位.csv').open() as f: te=list(csv.DictReader(f))
    return meta,grid,pal,te

def merge(config):
    out=config.parent;cfg=json.loads(config.read_text())
    rule=cfg['merge']
    if cfg['sha256']!=hashlib.sha256(json.dumps(rule,sort_keys=True).encode()).hexdigest():raise ValueError('配准参数变动，先核对')
    (hi,u,pu,tu),(lo,b,pb,tb)=[read((out/r).resolve()) for r in rule['sources']]
    if [hi['sha256'],lo['sha256']]!=rule['hashes']:raise ValueError('仅对核定的数据使用此配置')
    if hi['dataVersion']!=lo['dataVersion']:raise ValueError('版本不一致')
    x0,y0,z0=lo['origin'];x1,cut,z1=lo['maximum'];uy=hi['origin'][1];top=hi['maximum'][1]
    if hi['origin'][::2]!=[x0,z0] or hi['maximum'][::2]!=[x1,z1] or not y0<uy<=cut<top:
        raise ValueError('需要相同水平范围和上下重叠')
    if not np.array_equal(np.sort(cfg['corners'],axis=0),[[x0,y0,z0],[x1,top,z1]]):raise ValueError('输出范围')
    d,w=b.shape[1:];N=w*d
    palette=list(dict.fromkeys(pb+pu+['studio:unknown']))
    index={s:i for i,s in enumerate(palette)}
    if palette[0]!='air' or len(palette)>65535:raise ValueError('不支持的调色板')
    ib,iu=[np.array([index[s] for s in p],dtype='u2') for p in [pb,pu]]
    # Source 1 = unmodified upper; 2 = address correction; 0 = no reliable observation.
    offset=rule['readAhead'];rise=rule['rise']
    if not (0<=offset<w and 0<=rise<=cut-uy and (rise or not offset)):raise ValueError('地址偏移错误')
    mode=np.full((d,w),2,'u1')
    for z,Z,endX in rule.get('unchangedWest',[]):
        if not(z0<=z<=Z<=z1 and x0+offset<=endX<=x1):raise ValueError('分区越界')
        mode[z-z0:Z+1-z0,:offset]=0
        mode[z-z0:Z+1-z0,offset:endX-x0+1]=1
    def upper(y,correct):
        i=(y-uy-(rise if correct else 0))*N+(offset if correct else 0)
        if not 0<=i<=u.size-N:raise ValueError('越界')
        return iu[u.ravel()[i:i+N].reshape(d,w)]
    def lower(y):return ib[b[y-y0]]
    before=sum(int(np.count_nonzero(upper(y,False)!=lower(y))) for y in range(uy,cut+1))
    delta=[];stats=[]
    for key,start in [(2,uy+rise),(1,uy)]:
        mask=mode==key
        if not mask.any():continue
        changes=0;seen=0;occupied=0
        for y in range(start,cut+1):
            a=upper(y,key==2);c=lower(y);err=(a!=c)&mask
            seen+=int(mask.sum());changes+=int(err.sum());occupied+=int(((a==c)&(a!=0)&mask).sum())
            for z,x in zip(*np.nonzero(err)):
                delta.append([x+x0,y,z+z0,key,palette[a[z,x]],palette[c[z,x]]])
        if changes>seen*rule.get('maxMismatch',0.001) or not occupied:raise ValueError('对齐未通过，检查位移和分区')
        stats.append(dict(mode=key,fromY=start,endY=cut,compared=seen,changed=changes,sameNonzeroIndex=occupied))
    with (out/'重叠差异.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(['x','y','z','mode','old','new']);writer.writerows(delta)
    grid=np.empty((top-y0+1,d,w),'u2')
    highest=np.full((d,w),y0-1,'i4');cover=np.zeros((d,w),'u2')
    valid=np.array([s.split('\t')[0] not in AIR|{'studio:unknown'} for s in palette])
    counts=np.zeros(len(palette),'i8')
    for y,sl in enumerate(grid,y0):
        if y<=cut:sl[:]=lower(y)
        else:
            sl[:]=upper(y,True); sl[mode==1]=upper(y,False)[mode==1]
            sl[mode==0]=index['studio:unknown']
        flags=valid[sl];highest[flags]=y;cover+=flags
        counts+=np.bincount(sl.ravel(),minlength=len(palette))
    # Confirm every resolved source index in a second pass (no in-place modification of raw NPZs).
    for y,sl in enumerate(grid,y0):
        if y<=cut:
            if not np.array_equal(sl,ib[b[y-y0]]):raise ValueError('底层不一致')
        else:
            for key,shift in [(1,0),(2,offset-rise*N)]:
                dest=np.flatnonzero(mode.ravel()==key)
                if not np.array_equal(sl.ravel()[dest],iu[u.ravel()[(y-uy)*N+dest+shift]]):raise ValueError('高层不一致')
    entities={}
    for row in tb:
        key=tuple(int(row[c]) for c in 'xyz')
        entities[key]=row['type']
    matches=0
    for row in tu:
        x,y,z=[int(row[c]) for c in 'xyz']
        if mode[z-z0,x-x0]!=1:
            j=((y-uy)*d+(z-z0))*w+x-x0-offset+rise*N
            yy,r=divmod(j,N);zz,xx=divmod(r,w)
            x,y,z=x0+xx,uy+yy,z0+zz
            if mode[zz,xx]!=2:raise ValueError('方块实体落在不可判定区域')
        key=(x,y,z)
        if y<=cut:
            if entities.get(key)!=row['type']:raise ValueError('重叠方块实体不同')
            matches+=1
        elif y>top:raise ValueError('高层方块实体越界')
        else:entities[key]=row['type']
    with (out/'方块实体定位.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(['x','y','z','type','block'])
        for (x,y,z),kind in sorted(entities.items()):
            writer.writerow([x,y,z,kind,palette[grid[y-y0,z-z0,x-x0]].split('\t')[0]])
    with (out/'方块状态.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(['index','count','state'])
        for i,s in enumerate(palette):writer.writerow([i,counts[i],s.replace('\t',' ')])
    digest=hashlib.sha256(grid.astype('>u2')).hexdigest()
    rec=dict(source=rule['sources'],sha256=cfg['sha256'],gridBE16=digest,origin=[x0,y0,z0],maximum=[x1,top,z1],
             corners=cfg['corners'],size=[w,len(grid),d],volume=grid.size,nonAir=int(cover.sum()),emptyColumns=int((cover==0).sum()),
             rawOverlapDiff=before,rawOverlap=N*(cut-uy+1),alignment=stats,conflicts=len(delta),matchAnchors=matches,
             blockEntities=len(entities),unknownColumnsAboveCut=int((mode==0).sum()),unknownCells=int(counts[index['studio:unknown']]),
             highest=int(highest.max()),ceilingHits=int((highest==top).sum()),maxColumnBlocks=int(cover.max()))
    write_json(out/'采集记录.json',rec)
    print(json.dumps(rec,ensure_ascii=False))
    np.savez_compressed(out/'体素.npz',origin=[x0,y0,z0],grid=grid,palette=palette,upperSource=mode,joinY=cut,top=highest,nonair=cover)
if __name__=='__main__':merge(Path(sys.argv[1]))
