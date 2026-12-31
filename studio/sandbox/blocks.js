// Geometry in Minecraft coordinates, with opaque, transparent and luminous batches.
const hex=new Map(), tint=c=>{
  if(!hex.has(c))hex.set(c,new T.Color('#'+c).toArray().map(x=>Math.round(x*255)));
  return hex.get(c)
};
const cubeFaces=[
 [0,4,6,2],[5,1,3,7],[0,1,5,4],[6,7,3,2],[1,0,2,3],[4,5,7,6]
];
const dirs=[[-1,0,0],[1,0,0],[0,-1,0],[0,1,0],[0,0,-1],[0,0,1]];
class Batch{
 constructor(){this.p=[];this.c=[];this.i=[]}
 face(x,y,z,X,Y,Z,k,col,gain=1){
  const n=this.p.length/3, rgb=tint(col);
  for(const a of cubeFaces[k]){
   this.p.push(a&1?X:x,a&2?Y:y,a&4?Z:z);
   this.c.push(Math.min(255,rgb[0]*gain),Math.min(255,rgb[1]*gain),Math.min(255,rgb[2]*gain))
  }
  this.i.push(n,n+1,n+2,n,n+2,n+3)
 }
 box(x,y,z,X,Y,Z,col,gain=1,mask=63){
  for(let k=0;k<6;k++)if(mask&(1<<k))this.face(x,y,z,X,Y,Z,k,col,gain)
 }
 add(parent,mat,shadow=true){
  if(!this.i.length)return;
  const g=new T.BufferGeometry();
  g.setAttribute('position',new T.Float32BufferAttribute(this.p,3));
  g.setAttribute('color',new T.Uint8BufferAttribute(this.c,3,true));
  g.setIndex(this.i);g.computeVertexNormals();g.computeBoundingSphere();
  const mesh=new T.Mesh(g,mat);mesh.castShadow=shadow;mesh.receiveShadow=shadow;
  parent.add(mesh);return mesh
 }
}
async function inflate(bytes,max=128*1024*1024){
 const reader=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip')).getReader();
 const parts=[];let n=0;
 for(;;){let {done,value}=await reader.read();if(done)break;n+=value.length;
  if(n>max){await reader.cancel();throw Error('解压数据过大，请分区')};parts.push(value)}
 return new Uint8Array(await new Blob(parts).arrayBuffer())
}
function binary(s){const value=atob(s),a=new Uint8Array(value.length);for(let i=0;i<a.length;i++)a[i]=value.charCodeAt(i);return a}
function branch(obj,fn){obj.traverse(t=>{if(t.geometry)t.geometry.dispose()});obj.removeFromParent();if(fn)fn()}
// Big endian NBT. Read only the fields needed for geometry.
function nbt(bytes){
 const d=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength),utf=new TextDecoder();
 let p=0;const byte=()=>d.getUint8(p++),int=()=>{p+=4;return d.getInt32(p-4)};
 function take(n){if(n<0||p+n>d.byteLength)throw Error('NBT 长度无效');p+=n;return bytes.subarray(p-n,p)}
 function str(){const n=d.getUint16(p);p+=2;return utf.decode(take(n))}
 function read(t,depth=0){
  if(depth>80)throw Error('NBT 层级过深');
  if(t===3)return int();
  if(t>0&&t<7){take([0,1,2,4,8,4,8][t]);return null}
  if(t===8)return str();
  if(t===7||t===11||t===12)return take(int()*(t===7?1:t===11?4:8));
  if(t===9){const key=byte(),n=int(),a=[];if(n<0||n>500000)throw Error('NBT 列表大小无效');
   for(let j=0;j<n;j++)a.push(read(key,depth+1));return a}
  if(t===10){const a=Object.create(null);for(let k;(k=byte());){let key=str();a[key]=read(k,depth+1)}return a}
  throw Error('未知 NBT 类型')
 }
 if(byte()!==10)throw Error('需要 Litematica 投影');str();return read(10)
}
const dye={white:'e9f4f4',light_gray:'b7c8cb',gray:'646772',black:'303e49',brown:'8b5a38',orange:'ffa041',yellow:'fada51',lime:'92d655',green:'57934a',cyan:'20b7bd',light_blue:'61c5ef',blue:'4762c5',purple:'905ddd',magenta:'dd75d5',red:'e8514e',pink:'ffa4be'};
function paint(entry){
 const n=(entry.Name||entry.id).replace('minecraft:',''),p=entry.Properties||entry.properties||{};
 let dyeKey=n.replace(/_(stained_glass(_pane)?|concrete|wool|carpet|terracotta)$/,'');
 let color=dye[dyeKey]||DATA.colors[n]||DATA.prefix[Object.keys(DATA.prefix).find(a=>n.startsWith(a))]||'9b9990';
 let mode=0;
 if(n.includes('quartz'))color='f4f3e8';
 if(n.includes('prismarine'))color=DATA.colors[n]||'59afa6';
 if(n.includes('glass')&&!n.includes('tinted')){mode=dyeKey===n?1:2;if(mode===1)color='aadfeb'}
 if(n==='water'){mode=2;color='33becf'}
 if(/lantern|glowstone|end_rod|torch|froglight|shroomlight/.test(n)){mode=3;color=DATA.colors[n]||(n==='sea_lantern'?'bafff9':'ffdc83')}
 const boxes=[],f=p.facing;
 if(n==='enchanting_table')boxes.push([0,0,0,1,.75,1],[.26,.83,.2,.74,.94,.8]);
 if(n==='hopper'){
  boxes.push([0,.62,0,1,1,1],[.19,.27,.19,.81,.62,.81]);
  const k=['west','east','north','south'].indexOf(f);
  boxes.push([[0,.28,.37,.38,.54,.63],[.62,.28,.37,1,.54,.63],[.37,.28,0,.63,.54,.38],[.37,.28,.62,.63,.54,1]][k]||[.37,0,.37,.63,.27,.63])
 }
 if(n==='lectern')boxes.push([0,0,0,1,.16,1],[.28,.16,.28,.72,.86,.72],[.05,.86,0,.95,1,1]);
 if(n==='anvil')boxes.push([.1,0,.1,.9,.26,.9],[.26,.26,.33,.74,.75,.67],[0,.75,.18,1,1,.82]);
 if(n==='redstone_wire'||n==='comparator'||n==='repeater')boxes.push([.05,0,.05,.95,.12,.95]);
 if(['wheat','potatoes','beetroots','carrots'].includes(n)){
  const h=n==='wheat'?.95:.62;
  for(const u of [.12,.59])for(const v of [.1,.58])boxes.push([u,0,v,u+.3,h,v+.32])
 }
 if(n==='ladder'&&f==='east'){
  const w=.08;
  for(const x of [.14,.78])boxes.push([0,0,x,.12,1,x+w]);
  for(const y of [.13,.46,.79])boxes.push([0,y,.15,.11,y+w,.86])
 }
 if(n.startsWith('potted_'))boxes.push([.28,0,.28,.72,.53,.72],[.39,.53,.39,.61,.86,.61]);
 if(n==='ender_chest')boxes.push([.06,0,.06,.94,.88,.94]);
 if(n==='sea_pickle')boxes.push([.33,0,.33,.67,.48,.67]);
 if(n.endsWith('_coral'))boxes.push([.17,0,.25,.83,.68,.75],[.32,0,.13,.68,.9,.87]);
 if(n.endsWith('_coral_fan'))boxes.push([.06,0,.06,.94,.33,.94]);
 if(n.endsWith('_coral_wall_fan'))boxes.push([f==='west'?.32:0,.14,f==='north'?.32:0,f==='east'?.68:1,.57,f==='south'?.68:1]);
 if(n.endsWith('_slab')&&p.type!=='double')boxes.push([0,p.type==='top'?.5:0,0,1,p.type==='top'?1:.5,1]);
 if(n.endsWith('_stairs')){
  let a=p.half==='top'?.5:0;
  boxes.push([0,a,0,1,a+.5,1],[f==='east'?.5:0,.5-a,f==='south'?.5:0,f==='west'?.5:1,1-a,f==='north'?.5:1])
 }
 if(n.endsWith('_pane')||n==='iron_bars'||n.endsWith('_fence')){
  let u=n.endsWith('_fence')?.125:.065;
  boxes.push([.5-u,0,.5-u,.5+u,1,.5+u]);
  for(let [axis,neg,pos] of [[0,'west','east'],[2,'north','south']]){
   if(p[neg]!=='true'&&p[pos]!=='true')continue;
   const box=[.5-u,0,.5-u,.5+u,1,.5+u];
   if(p[neg]==='true')box[axis]=0;if(p[pos]==='true')box[axis+3]=1;boxes.push(box)
  }
 }
 if(n.endsWith('_carpet'))boxes.push([0,0,0,1,.07,1]);
 if(n.endsWith('_bed'))boxes.push([0,0,0,1,.56,1]);
 if(n.endsWith('_door')||n.endsWith('_trapdoor')){
  if(n.endsWith('_trapdoor')&&p.open!=='true')boxes.push([0,p.half==='top'?.81:0,0,1,p.half==='top'?1:.19,1]);
  else{
   let k=['north','east','south','west'].indexOf(f);
   if(p.open==='true'&&n.endsWith('_door'))k=(k+(p.hinge==='right'?3:1))%4;
   boxes.push([[0,0,.81,1,1,1],[0,0,0,.19,1,1],[0,0,0,1,1,.19],[.81,0,0,1,1,1]][k]||[0,0,0,1,1,.19])
  }
 }
 if(n==='lantern'||n==='soul_lantern')boxes.push([.28,.05,.28,.72,.75,.72]);
 if(n.includes('torch')||n==='end_rod')boxes.push([.42,0,.42,.58,n==='end_rod'?1:.85,.58]);
 return {n,f,mode,color,boxes,air:/^(air|cave_air|void_air|structure_void)$/.test(n)}
}
// Thin, face-aligned markings make equipment readable at walking height.
function details(batch,x,y,z,v,mask){
 const n=v.n;
 if(!['barrel','bookshelf','furnace','blast_furnace','smoker','crafting_table','wheat','potatoes','beetroots','carrots','enchanting_table'].includes(n))return;
 if(['wheat','potatoes','beetroots','carrots'].includes(n)){
  for(const i of [.25,.73])for(const j of [.26,.75]){
   const top=n==='wheat'?.94:.62;
   batch.box(x+i-.05,y+top-.18,z+j-.05,x+i+.05,y+top+.11,z+j+.05,n==='wheat'?'fee297':'73ac47')
  }
  return
 }
 if(n==='enchanting_table'){
  batch.box(x,y+.62,z,x+1,y+.75,z+1,'bd2846');
  batch.box(x+.2,y+.83,z+.18,x+.8,y+.96,z+.82,'ffdf91');return
 }
 for(const k of [0,1,3,4,5]){
  if(!(mask&(1<<k)))continue;
  const panel=(u,b,r,h,col,o=.002)=>{
   const a=k===0?-o:1+o,c=k===4?-o:1+o;
   if(k<2)batch.face(x+a,y+b,z+u,x+a,y+h,z+r,k,col);
   else if(k===3)batch.face(x+u,y+1+o,z+b,x+r,y+1+o,z+h,k,col);
   else batch.face(x+u,y+b,z+c,x+r,y+h,z+c,k,col)
  };
  const front=['west','east','down','up','north','south'][k]===v.f;
  if(n==='bookshelf'&&k!==3){
   for(const b of [.08,.55]){
    panel(.03,b,.97,b+.38,'402329');
    for(let i=0;i<7;i++)panel(.06+.13*i,b,.17+.13*i,b+.29+.035*((i+k)%3),['a64135','589588','deaa5c','715291','b95537','91b99c','5d739a'][(i+k)%7],.004)
   }
  }else if(n==='barrel'||n==='crafting_table'){
   for(const b of [.09,.82])panel(0,b,1,b+.075,'513b34');
   if(front){panel(.1,.14,.9,.86,'bd844a',.004);panel(.39,.55,.61,.68,'4d3933',.006)}
   if(n==='crafting_table'&&k===3)for(const t of [.15,.38,.61,.84]){panel(t,.15,t+.035,.88,'593732');panel(.15,t,.88,t+.035,'593732')}
  }else if(front){
   panel(.08,.12,.92,.44,'2b2b36');panel(.14,.64,.86,.85,'393844');
   if(n==='blast_furnace')for(const u of [.2,.4,.6,.8])panel(u,.12,u+.04,.44,'838994',.004)
  }
 }
}
async function schematic(bytes){
 const obj=nbt(await inflate(bytes)),group=new T.Group(),batches=[new Batch(),new Batch(),new Batch(),new Batch()];
 let cells=0,volume=0;
 for(const r of Object.values(obj.Regions||{})){
  let local=['x','y','z'].map(a=>r.Position[a]+Math.min(0,r.Size[a]+1));
  const [w,h,d]=['x','y','z'].map(a=>Math.abs(r.Size[a])),n=w*h*d;
  volume+=n;if(!n||volume>20000000)throw Error('选区过大或无效，请分区导入（总上限 2000 万格）');
  const pal=r.BlockStatePalette.map(paint),bits=Math.max(2,Math.ceil(Math.log2(pal.length)));
  if(bits>20||r.BlockStates.length<Math.ceil(n*bits/64)*8)throw Error('无效方块索引');
  const data=new DataView(r.BlockStates.buffer,r.BlockStates.byteOffset,r.BlockStates.length);
  const a=new Uint32Array(data.byteLength/4+1);
  for(let j=0;j<a.length-1;j++)a[j]=data.getUint32((j^1)*4);
  const id=new Uint32Array(n);
  for(let j=0;j<n;j++){
   const k=j*bits,off=k%32,i=k>>>5;
   id[j]=((a[i]>>>off)|(off+bits>32?a[i+1]<<(32-off):0))&((1<<bits)-1);
   if(!pal[id[j]])throw Error('投影调色板越界')
  }
  for(let i=0;i<n;i++){
   const v=pal[id[i]];if(v.air)continue;
   if(++cells>850000)throw Error('单件非空气方块超过 85 万，请分区导入');
   let x=i%w,z=Math.floor(i/w)%d,y=Math.floor(i/(w*d)),mask=63;
   if(!v.boxes.length)for(let k=0;k<6;k++){
    const [dx,dy,dz]=dirs[k];
    if(x+dx<0||x+dx>=w||y+dy<0||y+dy>=h||z+dz<0||z+dz>=d)continue;
    const o=pal[id[i+dx+dz*w+dy*w*d]];
    if(!o.air&&!o.boxes.length&&((o.mode===0||o.mode===3)||o===v))mask^=1<<k
   }
   if(!mask)continue;
   x+=local[0];y+=local[1];z+=local[2];
   const dest=batches[v.mode];
   if(dest.i.length>6000000)throw Error('暴露面过多，请拆分投影');
   details(dest,x,y,z,v,mask);
   if(!v.boxes.length)dest.box(x,y,z,x+1,y+1,z+1,v.color,1,mask);
   else for(const [a,b,c,e,g,h] of v.boxes)dest.box(x+a,y+b,z+c,x+e,y+g,z+h,v.color)
  }
 }
 if(!cells)throw Error('投影没有有效方块');
 batches.forEach((b,i)=>b.add(group,[solid,clearGlass,stained,glow][i],i===0));
 group.userData.cells=cells;return group
}
