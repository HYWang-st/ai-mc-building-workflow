const $=s=>document.getElementById(s),opts=new URLSearchParams(location.search),photo=opts.has('photo');
const cfg=DATA.cfg,objects=[],hidden=new Set(cfg.hidden||[]),keys=new Set();
const CLIP_OFF=320;
let scene,camera,sun,sky,renderer,controls,solid,clearGlass,stained,glow,active,fly=false,selected=0;
const defaults={quality:'auto',night:false,clip:CLIP_OFF};
let state={...defaults,...cfg.settings};
let dirty=true,frame=0,last=0,toastTimer,lightDirty=true;
const shadowCenter=new T.Vector3(),clipPlane=new T.Plane(new T.Vector3(0,-1,0),CLIP_OFF+1);
function toast(t){
 $('toast').textContent=t;$('toast').hidden=false;clearTimeout(toastTimer);
 toastTimer=setTimeout(()=>$('toast').hidden=true,3600)
}
function download(blob,name){
 const link=document.createElement('a');link.download=name;link.href=URL.createObjectURL(blob);link.click();setTimeout(()=>URL.revokeObjectURL(link.href),4000)
}
function change(shadow=false){
 dirty=true;lightDirty||=shadow;
 if(!frame&&!photo)frame=requestAnimationFrame(loop)
}
function updateColors(){
 const night=state.night;
 sun.intensity=night?.52:1.9;sun.color.set(night?0x9cadff:0xfff6dc);
 sky.intensity=night?.96:1.75;sky.color.set(night?0x87a9f3:0xf3ffff);
 sky.groundColor.set(night?0x5e83cc:0x9ac1c5);
 const bg=night?0x10213e:0xc2e6ee;
 scene.background.set(bg);scene.fog.color.set(bg);scene.fog.density=night?.0013:.00066;
 $('theme').textContent=night?'日景':'夜景';$('theme').classList.toggle('active',night)
}
function resolution(){
 const w=innerWidth,h=innerHeight;
 const cap={low:850000,auto:1850000,high:3750000}[state.quality];
 const ratio=photo?1:Math.min(devicePixelRatio,Math.sqrt(cap/(w*h)),state.quality==='low'?1:1.65);
 renderer.setPixelRatio(ratio);renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();
 sun.castShadow=state.quality!=='low';change(true)
}
function draw(){
 if(camera.position.y>220)scene.fog.density=.00025;else scene.fog.density=state.night?.0013:.00066;
 if(lightDirty||shadowCenter.distanceTo(controls.target)>38){
  shadowCenter.copy(controls.target);
  sun.target.position.copy(shadowCenter);sun.position.copy(shadowCenter).add(new T.Vector3(-120,215,95));
  renderer.shadowMap.needsUpdate=true;lightDirty=false
 }
 renderer.render(scene,camera);
 const p=camera.position;
 $('xyz').textContent='X '+p.x.toFixed(1)+'   Y '+p.y.toFixed(1)+'   Z '+p.z.toFixed(1);
 $('stats').textContent=Math.round(renderer.info.render.triangles/1000)+'k 三角面';
 const dir=camera.getWorldDirection(new T.Vector3());$('arrow').style.transform='rotate('+Math.atan2(-dir.x,-dir.z)+'rad)';
 dirty=false;document.documentElement.dataset.ready='yes'
}
function loop(t){
 frame=0;const dt=Math.min(.05,(t-last)/1000);last=t;
 if(keys.size){
  const front=camera.getWorldDirection(new T.Vector3());front.y=0;front.normalize();
  const side=new T.Vector3(-front.z,0,front.x),delta=new T.Vector3();
  for(const [k,v] of [['KeyW',1],['KeyS',-1],['KeyA',-1],['KeyD',1]])if(keys.has(k))delta.addScaledVector('KeyW KeyS'.includes(k)?front:side,v);
  delta.y=Number(keys.has('KeyE'))-Number(keys.has('KeyQ'));
  if(delta.lengthSq()){
   delta.normalize().multiplyScalar(dt*(keys.has('ShiftLeft')?42:9));
   camera.position.add(delta);controls.target.add(delta);dirty=true
  }
  if(delta.lengthSq()&&!frame)frame=requestAnimationFrame(loop)
 }
 if(dirty)draw()
}
function flyMode(value){
 fly=value;controls.enabled=!value;$('fly').classList.toggle('active',value);$('fly').textContent=value?'退出飞行':'自由飞行';keys.clear();
 if(value){controls.target.copy(camera.position).addScaledVector(camera.getWorldDirection(new T.Vector3()),5)}
 else controls.update()
}
function go(eye,target){
 if(fly)flyMode(false);
 camera.position.fromArray(eye);controls.target.fromArray(target);camera.lookAt(controls.target);controls.update();change(true)
}
function view(i){
 selected=i;const v=cfg.views[i];if(!v)throw Error('机位不存在');
 $('views').value=i;go(v.eye,v.target);if(v.fly&&!photo)flyMode(true)
}
function sync(){
 $('cut').value=state.clip;$('resetCut').textContent=state.clip===CLIP_OFF?'关闭':'Y '+state.clip+'  ×';
 clipPlane.constant=state.clip+1;renderer.clippingPlanes=state.clip===CLIP_OFF?[]:[clipPlane];
 $('quality').value=state.quality;
 for(const a of objects)a.root.visible=!hidden.has(a.id);
 updateColors();change(true)
}
function select(a,focus=false){
 active=a;$('detail').hidden=!a;
 if(a){
  $('modelname').textContent=a.name;$('editor').hidden=false;
  $('info').textContent=a.root.userData.cells.toLocaleString()+' 格 · 顺时针 '+a.rotation+'° · 原点 '+a.origin.join(' / ');
  ['x','y','z'].forEach((k,i)=>$(k).value=a.origin[i]);
  if(focus){
   const box=new T.Box3().setFromObject(a.root),pos=box.getCenter(new T.Vector3()),size=box.getSize(new T.Vector3()).length();
   go(pos.clone().add(new T.Vector3(.73,.65,.95).multiplyScalar(Math.max(6,size))).toArray(),pos.toArray())
  }
 }
 list()
}
function list(){
 const node=$('models');node.replaceChildren();
 $('count').textContent=objects.length+' 投影';
 for(const a of objects){
  const el=document.createElement('div');el.className='item'+(active===a?' chosen':'');
  const box=document.createElement('input');box.type='checkbox';box.checked=a.root.visible;box.title='切换可见性';
  box.onchange=()=>{box.checked?hidden.delete(a.id):hidden.add(a.id);sync();list()};
  const name=document.createElement('button');name.textContent=a.name;name.title=a.name;
  name.onclick=()=>select(a,true);
  const flag=document.createElement('small');flag.textContent='投影';
  const swatch=document.createElement('i');swatch.style.background='#'+(a.color||'e89450');
  el.append(box,swatch,name,flag);node.append(el)
 }
}
function place(a){
 // Clockwise viewed from above. Rotate about the centre of local block (0,0,0).
 const [x,y,z]=a.origin,angle=-a.rotation*Math.PI/180;
 const p=new T.Vector3(.5,0,.5).applyAxisAngle(new T.Vector3(0,1,0),angle);
 a.root.rotation.y=angle;a.root.position.set(x+.5-p.x,y,z+.5-p.z);a.root.updateMatrixWorld(true)
}
const copies=new Map();
async function instance(item){
 if(!copies.has(item.asset))copies.set(item.asset,await schematic(binary(cfg.assets[item.asset])));
 const root=copies.get(item.asset).clone();
 const a={...item,id:item.id||'file-'+crypto.randomUUID(),rotation:item.rotation||0,root};
 place(a);root.userData.owner=a;scene.add(root);objects.push(a);return a
}
async function loadFiles(fileList){
 const files=[...fileList];if(!files.length)return;
 try{
  if(files.length===1&&files[0].name.endsWith('.json')){
   const next=JSON.parse(await files[0].text());
   if(next.schema!==1||next.terrain!==cfg.terrain||!Array.isArray(next.items)||!Array.isArray(next.views)||!next.views.length)throw Error('请选择同一沙盘布局的 JSON');
   const validVec=v=>Array.isArray(v)&&v.length===3&&v.every(Number.isFinite);
   for(const v of [...next.views,...(next.camera?[next.camera]:[])])if(!validVec(v.eye)||!validVec(v.target))throw Error('机位格式有误');
   const pending=new Map(),ids=new Set();
   const prefs={...defaults,...next.settings};
   if(!['low','auto','high'].includes(prefs.quality)||!Number.isInteger(prefs.clip)||prefs.clip< -64||prefs.clip>CLIP_OFF||
      typeof prefs.night!=='boolean'||!Array.isArray(next.hidden||[]))throw Error('布局设置无效');
   for(const a of next.items){
    if(a.id&&ids.has(a.id))throw Error('布局含重复实例');
    if(a.id)ids.add(a.id);
    if(!next.assets?.[a.asset]||!validVec(a.origin)||!a.origin.every(Number.isInteger)||!Number.isInteger(a.rotation??0)||(a.rotation??0)%90)throw Error('请先用 build 打包含路径的布局');
    if(!pending.has(a.asset))pending.set(a.asset,await schematic(binary(next.assets[a.asset])))
   }
   for(const a of [...objects]){a.root.removeFromParent();objects.splice(objects.indexOf(a),1)}
   for(const a of copies.values())branch(a);copies.clear();pending.forEach((v,k)=>copies.set(k,v));
   Object.assign(cfg,next);cfg.assets=next.assets||{};hidden.clear();for(const id of next.hidden||[])hidden.add(id);
   state=prefs;
   for(const item of cfg.items)await instance(item);
   fillViews();if(next.camera)go(next.camera.eye,next.camera.target);else view(0);
   resolution();sync();select(null);toast('已恢复布局');return
  }
  let a;
  for(const file of files){
   if(!/\.litematic$/i.test(file.name))throw Error('支持 .litematic 或单个布局 JSON');
   if(file.size>32000000)throw Error('投影文件超过 32 MB，请分区');
   const bytes=new Uint8Array(await file.arrayBuffer());let s='';
   for(let i=0;i<bytes.length;i+=24576)s+=String.fromCharCode(...bytes.subarray(i,i+24576));
   const payload=btoa(s);let key=file.name;
   if(cfg.assets[key]&&cfg.assets[key]!==payload)key=crypto.randomUUID()+'-'+file.name;
   if(!copies.has(key))copies.set(key,await schematic(bytes));
   cfg.assets[key]=payload;
   const o=controls.target.clone().floor().toArray();o[1]=0;
   a=await instance({asset:key,name:file.name.replace(/\.litematic$/i,''),origin:o,rotation:0});
   sync();select(a);
  }
  select(a,true);$('panel').classList.remove('fold');$('fold').textContent='−';$('panel').scrollTop=$('panel').scrollHeight;toast('已导入，请核对原点坐标')
 }catch(e){toast(e.message)}
}
function save(){
 const items=objects.map(({root,...item})=>item);
 const assets=Object.fromEntries(items.map(i=>[i.asset,cfg.assets[i.asset]]));
 const layout={schema:1,name:cfg.name,terrain:cfg.terrain,settings:state,hidden:[...hidden],views:cfg.views,
  camera:{eye:camera.position.toArray(),target:controls.target.toArray()},items,assets};
 download(new Blob([JSON.stringify(layout,null,2)],{type:'application/json'}),'沙盘布局.json');toast('布局已导出，含当前机位和投影')
}
function fillViews(){
 $('project').textContent=cfg.name;$('views').replaceChildren(...cfg.views.map((v,i)=>new Option(v.name,i)))
}
function bind(){
 const surface=renderer.domElement;
 if(innerWidth<850){$('panel').classList.add('fold');$('fold').textContent='＋'}
 $('fold').onclick=()=>{$('fold').textContent=$('panel').classList.toggle('fold')?'＋':'−'};
 $('theme').onclick=()=>{state.night=!state.night;updateColors();change()};
 $('shot').onclick=()=>{draw();surface.toBlob(blob=>download(blob,'Studio3D_'+Date.now()+'.png'))};
 $('save').onclick=save;$('add').onclick=()=>$('files').click();
 $('files').onchange=e=>{loadFiles(e.target.files);e.target.value=''};
 window.ondragover=e=>e.preventDefault();window.ondrop=e=>{e.preventDefault();loadFiles(e.dataTransfer.files)};
 $('focus').onclick=()=>select(active,true);
 $('apply').onclick=()=>{
  if(!active)return;
  const vals=['x','y','z'].map(k=>$(k).valueAsNumber);
  if(!vals.every(v=>Number.isSafeInteger(v)&&Math.abs(v)<30000000))return toast('原点需要整数坐标');
  active.origin=vals;place(active);select(active,true)
 };
 $('rotate').onclick=()=>{if(!active)return;active.rotation=(active.rotation+90)%360;place(active);select(active,true)};
 $('delete').onclick=()=>{
  if(!active)return;
  const {root,asset,id}=active;root.removeFromParent();objects.splice(objects.indexOf(active),1);hidden.delete(id);
  if(!objects.some(a=>a.asset===asset)){branch(copies.get(asset));copies.delete(asset);delete cfg.assets[asset]}
  sync();select(null);change(true)
 };
 $('cut').oninput=e=>{state.clip=+e.target.value;sync()};$('resetCut').onclick=()=>{state.clip=CLIP_OFF;sync()};
 $('quality').onchange=e=>{state.quality=e.target.value;resolution()};
 $('views').onchange=e=>{view(+e.target.value);e.target.blur()};$('home').onclick=()=>view(0);
 $('help').onclick=()=>$('keyhelp').hidden=!$('keyhelp').hidden;
 $('fly').onclick=()=>{flyMode(!fly);if(fly)toast('拖动转头 · WASD 移动 · Q / E 升降')};
 let down,look;
 surface.addEventListener('pointerdown',e=>{
  down=[e.clientX,e.clientY];if(fly){surface.setPointerCapture(e.pointerId);look=new T.Euler().setFromQuaternion(camera.quaternion,'YXZ')}
 });
 surface.addEventListener('pointermove',e=>{
  if(!fly||!down||!look)return;
  look.y-=e.movementX*.004;look.x=T.MathUtils.clamp(look.x-e.movementY*.004,-1.56,1.56);
  camera.quaternion.setFromEuler(look);controls.target.copy(camera.position).addScaledVector(camera.getWorldDirection(new T.Vector3()),5);change()
 });
 surface.addEventListener('pointerup',e=>{
  if(down&&Math.hypot(e.clientX-down[0],e.clientY-down[1])<4){
   const ray=new T.Raycaster();ray.setFromCamera(new T.Vector2(e.clientX/innerWidth*2-1,1-e.clientY/innerHeight*2),camera);
   const hit=ray.intersectObjects(objects.filter(a=>a.root.visible).map(a=>a.root),true).find(h=>state.clip===CLIP_OFF||h.point.y<=state.clip+1);
   if(hit){let root=hit.object;while(root&&!root.userData.owner)root=root.parent;
    if(root){select(root.userData.owner);$('panel').classList.remove('fold');$('fold').textContent='−';$('panel').scrollTop=$('panel').scrollHeight}}
  }
  down=look=null
 });
 surface.ondblclick=()=>{if(active)select(active,true)};
 window.onkeydown=e=>{
  if(e.code!=='Escape'&&e.target.matches('input,select,textarea'))return;
  if(e.code==='Escape'){flyMode(false);$('keyhelp').hidden=true;document.body.classList.remove('clean')}
  if(e.code==='KeyH'&&!e.repeat)document.body.classList.toggle('clean');
  if(['KeyW','KeyS','KeyA','KeyD','KeyE','KeyQ','ShiftLeft'].includes(e.code)&&!e.metaKey&&!e.ctrlKey){
   if(e.code!=='ShiftLeft'&&!fly)flyMode(true);keys.add(e.code);change()
  }
 };
 window.onkeyup=e=>keys.delete(e.code);window.onblur=()=>keys.clear();window.onresize=resolution
}
async function start(){
 if(photo)document.body.classList.add('clean');
 scene=new T.Scene();scene.background=new T.Color();scene.fog=new T.FogExp2();
 renderer=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:false,powerPreference:'high-performance'});
 $('stage').append(renderer.domElement);
 renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFShadowMap;renderer.shadowMap.autoUpdate=false;
 camera=new T.PerspectiveCamera(51,innerWidth/innerHeight,.1,3300);
 controls=new T.OrbitControls(camera,renderer.domElement);controls.minDistance=.3;controls.maxDistance=1600;controls.maxPolarAngle=Math.PI*.94;
 sky=new T.HemisphereLight();sun=new T.DirectionalLight();
 Object.assign(sun.shadow.camera,{left:-128,right:128,bottom:-128,top:128,near:1,far:580});
 sun.shadow.camera.updateProjectionMatrix();sun.shadow.mapSize.set(2048,2048);sun.shadow.bias=-.00015;sun.shadow.normalBias=.105;
 scene.add(sky,sun,sun.target);
 solid=new T.MeshLambertMaterial({vertexColors:true});
 clearGlass=new T.MeshStandardMaterial({vertexColors:true,transparent:true,opacity:.23,roughness:.22,side:T.DoubleSide,depthWrite:false});
 stained=clearGlass.clone();stained.opacity=.57;
 glow=new T.MeshBasicMaterial({vertexColors:true});
 terrainInit();
 for(const item of cfg.items)await instance(item);
 if(objects.length&&!cfg.camera){
  const box=new T.Box3();
  for(const a of objects)box.union(new T.Box3().setFromObject(a.root));
  const center=box.getCenter(new T.Vector3()),radius=box.getSize(new T.Vector3()).length();
  cfg.views[0]={name:'总览',eye:center.clone().add(new T.Vector3(.73,.65,.95).multiplyScalar(Math.max(radius,6))).toArray(),target:center.toArray()}
 }
 fillViews();bind();
 if(photo){
  if(opts.has('night'))state.night=opts.get('night')==='1';
  if(opts.has('clip'))state.clip=+opts.get('clip');
  state.quality=opts.get('quality')||'high'
 }
 if(opts.has('eye'))go(opts.get('eye').split(',').map(Number),opts.get('target').split(',').map(Number));
 else if(cfg.camera&&!opts.has('view'))go(cfg.camera.eye,cfg.camera.target);
 else view(+(opts.get('view')||0));
 sync();list();resolution();
 controls.addEventListener('change',()=>change());
 $('splash').hidden=true;draw();
}
start().catch(e=>{document.documentElement.dataset.ready='error';$('splash').hidden=false;
 $('loading').textContent='无法加载 · '+e.message+'\n请使用支持 WebGL 2 的浏览器，检查投影与布局。';console.error(e)});
