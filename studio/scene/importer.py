"""Single-box Litematica snapshots. No changes to the original NBT, no world access."""
import collections, csv, datetime, hashlib, json, math, sys
from pathlib import Path
import numpy as np
sys.path.insert(1,str(Path(__file__).resolve().parents[1]))
import nbt
AIR={'air','cave_air','void_air'}

def write_json(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')

def decode_indices(buf, count, palette_size):
    """Packed continuously across longs. Work in 64-cell strides for constant shifts."""
    bits=max(2,(palette_size-1).bit_length())
    if not 1<=palette_size<=65535: raise ValueError('调色板不能保存到 uint16')
    words=np.frombuffer(buf,dtype='>u8').astype(np.uint64)
    if words.size!=(count*bits+63)//64: raise ValueError('BlockStates 长度异常')
    out=np.empty(count,np.uint16)
    for i in range(min(count,64)):
        j,k=divmod(i*bits,64)
        dst=out[i::64]
        val=words[j::bits][:len(dst)]>>k
        if k+bits>64: val|=words[j+1::bits][:len(dst)]<<(64-k)
        dst[:]=val&((1<<bits)-1)
    if out.max()>=palette_size: raise ValueError('调色板索引越界')
    # Independent check: reconstruct complete words in contiguous batches, including tail bits.
    for start in range(0,count,1048576):
        chunk=out[start:start+1048576]
        check=np.zeros((len(chunk)*bits+63)//64,np.uint64)
        for i in range(min(len(chunk),64)):
            j,k=divmod(i*bits,64)
            v=chunk[i::64].astype(np.uint64)
            check[j::bits][:len(v)]|=v<<k
            if k+bits>64: check[j+1::bits][:len(v)]|=v>>(64-k)
        off=start*bits//64
        if not np.array_equal(check,words[off:off+len(check)]): raise ValueError('逐字回读不一致')
    return out

def state(s):
    name=(s.get('Name') or s.get('id')).removeprefix('minecraft:')
    props=s.get('Properties',s.get('properties',{}))
    return '\t'.join([name]+[f'{k}={v}' for k,v in sorted(props.items())])

def import_box(config):
    out=config.parent
    cfg=json.loads(config.read_text())
    src=out/cfg['input']
    sha=hashlib.sha256(src.read_bytes()).hexdigest()
    if sha!=cfg['sha256']: raise ValueError('文件摘要不同，请另建批次')
    a=nbt.decode(src,raw_longs=True)
    m=a['Metadata']
    if len(a['Regions'])!=1 or m['RegionCount']!=1: raise ValueError('只支持一个完整长方体')
    r=next(iter(a['Regions'].values()))
    corners=np.array(cfg['corners'],dtype=np.int64)
    lo=corners.min(0); hi=corners.max(0)
    signed=np.array(nbt.xyz(r['Size']))
    pos=np.array(nbt.xyz(r['Position']))
    sz=abs(signed)
    if (not np.array_equal(hi-lo+1,sz) or tuple(sz)!=nbt.xyz(m['EnclosingSize'])
        or m['TotalVolume']!=math.prod(sz.tolist())): raise ValueError('角点与文件尺寸不一致')
    # A region starts at corner 1. Storage always runs from minimum to maximum.
    shift=pos+np.minimum(signed+1,0)
    w,h,d=map(int,sz)
    pal=[state(p) for p in r['BlockStatePalette']]
    names=[s.split('\t')[0] for s in pal]
    grid=decode_indices(r['BlockStates'],w*h*d,len(pal)).reshape(h,d,w)
    if names[0]!='air': raise ValueError('预期调色板首项为空气')
    count=np.bincount(grid.ravel(),minlength=len(pal))
    solid=np.array([n not in AIR for n in names])
    nonair=int(count[solid].sum())
    top=np.full((d,w),lo[1]-1,dtype=np.int32)
    cover=np.zeros((d,w),np.uint16)
    for i,sl in enumerate(grid):
        ok=solid[sl]; top[ok]=lo[1]+i;cover+=ok
    chunks=empty=0
    with (out/'区块覆盖.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(['chunkX','chunkZ','in_box_columns','empty_columns','non_air','maxY'])
        for cz in range(lo[2]//16,hi[2]//16+1):
            for cx in range(lo[0]//16,hi[0]//16+1):
                box=np.s_[max(0,cz*16-lo[2]):cz*16+16-lo[2],max(0,cx*16-lo[0]):cx*16+16-lo[0]]
                t=cover[box];chunks+=1;empty+=int(not t.any())
                writer.writerow([cx,cz,t.size,int((t==0).sum()),int(t.sum()),int(top[box].max()) if t.any() else ''])
    # Keep only block type / location for validation. Private payload stays in the original.
    checks=collections.Counter()
    with (out/'方块实体定位.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(['x','y','z','type','block'])
        for entry in r.get('TileEntities',[]):
            x,y,z=nbt.xyz(entry)
            if not (0<=x<w and 0<=y<h and 0<=z<d):raise ValueError('方块实体坐标越界')
            name=names[grid[y,z,x]]
            kind=entry['id'].removeprefix('minecraft:')
            writer.writerow([x+lo[0],y+lo[1],z+lo[2],kind,name])
            checks[kind,name]+=1
    with (out/'方块状态.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(['index','count','state'])
        for i,s in enumerate(pal):writer.writerow([i,int(count[i]),s.replace('\t',' ')])
    stats=dict(source=src.name,sha256=sha,createdUTC=datetime.datetime.fromtimestamp(
        m['TimeCreated']/1000,datetime.timezone.utc).isoformat(),world=cfg['world'],
        format=[a['Version'],a.get('SubVersion',0)],dataVersion=a['MinecraftDataVersion'],
        corners=cfg['corners'],origin=lo.tolist(),maximum=hi.tolist(),size=sz.tolist(),
        regionPosition=pos.tolist(),signedSize=signed.tolist(),placementOrigin=(lo-shift).tolist(),
        volume=grid.size,rawWords=len(r['BlockStates'])//8,roundtrip=True,palette=len(pal),
        blockTypes=len({n for n,c in zip(names,count) if n not in AIR and c}),
        metadataTotalBlocks=m['TotalBlocks'],nonAir=nonair,metadataMinusDecoded=m['TotalBlocks']-nonair,
        columns=top.size,emptyColumns=int((cover==0).sum()),chunks=chunks,emptyChunkIntersections=empty,
        topY=int(top.max()),bottomOccupied=int(solid[grid[0]].sum()),
        blockEntities=sum(checks.values()),blockEntitiesOnAir=sum(v for (k,n),v in checks.items() if n in AIR),
        entities=len(r.get('Entities',[])),entitySync='未验证')
    write_json(out/'采集记录.json',stats)
    np.savez_compressed(out/'体素.npz',origin=lo,grid=grid,palette=pal,top=top,nonair=cover)
    print(json.dumps(stats,ensure_ascii=False))
    print('方块实体对应',checks.most_common(40))

def query(path,x,y,z):
    p=np.load(path)
    i,j,k=np.array([x,y,z])-p['origin']
    a=p['grid']
    if not (0<=i<a.shape[2] and 0<=j<a.shape[0] and 0<=k<a.shape[1]):
        raise ValueError('采集范围外，状态未知')
    print(x,y,z,p['palette'][a[j,k,i]],'整列全空，需核实' if p['nonair'][k,i]==0 else '')

if __name__=='__main__':
    if len(sys.argv)==2:import_box(Path(sys.argv[1]))
    elif len(sys.argv)==5:query(Path(sys.argv[1]),*map(int,sys.argv[2:]))
    else:raise SystemExit('importer.py 场景.json  或  importer.py 体素.npz X Y Z')
