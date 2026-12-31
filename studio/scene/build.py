"""Pack only states and occupied column ranges. No NBT payloads in the viewer."""
import base64, gzip, io, json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from materials import render
HERE=Path(__file__).resolve().parent
def b64(data):return base64.b64encode(data).decode()
def make(config):
    folder=config.parent
    cfg=json.loads(config.read_text())
    info=json.loads((folder/'采集记录.json').read_text())
    if cfg['sha256']!=info['sha256'] or cfg['corners']!=info['corners']:raise ValueError('重新导入后再生成')
    p=np.load(folder/'体素.npz')
    grid=p['grid'];h,d,w=grid.shape
    if grid.size>=2**30 or h>65535: raise ValueError('分区后再生成')
    origin=p['origin'];pal=p['palette'].tolist()
    materials=[render(s) for s in pal]
    # Column ranges begin at y=0. Padding above the highest non-zero ID is always ID 0.
    heights=np.zeros((d,w),'<u2')
    surface=np.zeros((d,w),'<u2');top=np.zeros_like(surface)
    major=np.array([bool(m[3]) and m[1]!=3 for m in materials])
    for j,sl in enumerate(grid):
        heights[sl!=0]=j+1
        hit=major[sl]
        surface[hit]=sl[hit];top[hit]=j+1
    flat=np.empty(int(heights.sum()),'<u2')
    offset=np.cumsum(heights.ravel()).reshape(d,w)-heights
    for j,sl in enumerate(grid):
        hits=heights>j
        if not hits.any():break
        flat[offset[hits]+j]=sl[hits]
    for j,sl in enumerate(grid):
        hits=heights>j
        if not np.array_equal(flat[offset[hits]+j],sl[hits]) or sl[~hits].any():raise ValueError('压缩列不匹配')
    rgb=np.array([[(c>>16)&255,c>>8&255,c&255] for c,*_ in materials])[surface]
    z,x=np.gradient(top.astype(float))
    lighting=np.clip(1.02+.12*x-.14*z,.55,1.3)
    colors=np.clip(rgb*lighting[...,None],0,255).astype('uint8')
    zz,xx=np.indices((d,w));missing=(top==0)
    colors[missing]=(np.array([211,215,207])+(5*((zz+xx)%12<2))[...,None])[missing]
    img=Image.fromarray(colors)
    img.save(folder/'北向图.png')
    stream=io.BytesIO();img.resize((min(w,780),max(1,round(d*min(1,780/w)))),Image.Resampling.LANCZOS).save(stream,format='PNG')
    bundle=(HERE/'viewer.html').read_text()
    static=HERE.parent/'sandbox'
    data=dict(name=cfg['name'],views=cfg['views'],cutView=cfg.get('cutView'),origin=origin.tolist(),size=[w,h,d],palette=pal,
              materials=materials,nonAir=info['nonAir'],empty=info['emptyColumns'])
    if "joinY" in p:data["joinY"]=int(p["joinY"])
    for key,value in [('JS',(HERE/'viewer.js').read_text()),('ENGINE',(static/'engine.min.js').read_text()+'\n/*'+(static/'THREE-LICENSE.txt').read_text()+'*/'),
                      ('DATA',json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')),
                      ('MAP',b64(stream.getvalue())),('BYTES',b64(gzip.compress(heights.tobytes()+flat.tobytes(),5,mtime=0)))]:
        bundle=bundle.replace('@@'+key+'@@',value)
    target=folder/'实景沙盘.html'
    target.write_text(bundle)
    print(target,len(bundle),'bytes, packed cells',len(flat))
if __name__=='__main__':make(Path(sys.argv[1]))
