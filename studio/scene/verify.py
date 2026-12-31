"""Check viewer pick records, native index digest, archive and per-block anchor positions."""
from pathlib import Path
import sys, csv, json, hashlib
import numpy as np
from importer import decode_indices, write_json, nbt

def test_bitpacking():
    for n in [1,2,5,15,17,32,128,333,1938,65535]:
        for length in [1,7,63,64,65,1003]:
            values=[(i*147+13)%n for i in range(length)]
            encoded=np.array(nbt.packed(values,n),dtype='>u8').tobytes()
            if not np.array_equal(decode_indices(encoded,length,n),values):raise ValueError('解包自检失败')

def match(kind,block):
    if kind==block:return True
    if kind=='brushable_block':return block in ('suspicious_gravel','suspicious_sand')
    if kind=='sign':return block.endswith('_sign') and not block.endswith('_hanging_sign')
    if kind in ('banner','hanging_sign','bed','shulker_box','shelf','copper_golem_statue'):return block.endswith('_'+kind)
    if kind=='skull':return block.endswith(('_skull','_head'))
    return (kind,block) in {('mob_spawner','spawner'),('beehive','bee_nest'),('campfire','soul_campfire')}

def check(path):
    folder=path.parent
    cfg=json.loads(path.read_text())
    info=json.loads((folder/'采集记录.json').read_text())
    if 'merge' in cfg:
        from merge import read
        rule=cfg['merge']
        if cfg['sha256']!=hashlib.sha256(json.dumps(rule,sort_keys=True).encode()).hexdigest():raise ValueError('配准参数变化')
        if [read(folder/f)[0]['sha256'] for f in rule['sources']]!=rule['hashes']:raise ValueError('原件记录发生变化')
        check=dict(indexSHA256BE16=info['gridBE16'])
    else:
        src=folder/cfg['input']
        if cfg['sha256']!=hashlib.sha256(src.read_bytes()).hexdigest():raise ValueError('输入文件发生变化')
        check=json.loads((folder/'独立校验.json').read_text())
    browser=json.loads((folder/'浏览器测试.json').read_text())
    p=np.load(folder/'体素.npz')
    states=p['palette'];grid=p['grid'];origin=p['origin']
    def get(x,y,z):
        i,j,k=np.array([int(x),int(y),int(z)])-origin
        if min(i,j,k)<0:raise ValueError('坐标越界')
        return str(states[grid[j,k,i]])
    if info['sha256']!=cfg['sha256'] or info['corners']!=cfg['corners']:raise ValueError('采集记录不匹配')
    if not (np.array_equal(origin,np.min(cfg['corners'],axis=0)) and np.array_equal(
        origin+np.array(grid.shape)[[2,0,1]]-1,np.max(cfg['corners'],axis=0))):raise ValueError('世界坐标范围错误')
    if check['indexSHA256BE16']!=hashlib.sha256(grid.astype('>u2')).hexdigest():raise ValueError('独立读回不一致')
    # Anchor names vary by game version. Unlisted aliases are reported for manual resolution.
    with (folder/'方块实体定位.csv').open() as f: anchors=list(csv.DictReader(f))
    aliases=set()
    for row in anchors:
        name=get(row['x'],row['y'],row['z']).split('\t')[0]
        if name!=row['block']:raise ValueError('定位表与网格不符')
        if not match(row['type'],name):aliases.add((row['type'],name))
    if len(anchors)!=info['blockEntities']:raise ValueError('方块实体记录数不符')
    for x,y,z,read in browser['picked']:
        display=get(x,y,z).replace('\t','\n',1).replace('\t',' · ')
        if read.split('\n采集底界')[0]!=display:raise ValueError((x,y,z,'拾取不符'))
    if not browser['picked'] or browser['glError']:raise ValueError('没有有效拾取或 WebGL 异常')
    result=dict(anchors=len(anchors),unclassified=sorted(aliases),picks=len(browser['picked']),
                corners=True,indexDigest=True,inputDigest=True,bitPackingTests=60)
    print(result)
    write_json(folder/'定位校验.json',result)
if __name__=='__main__':
    test_bitpacking()
    check(Path(sys.argv[1]))
