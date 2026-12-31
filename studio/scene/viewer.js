// World coordinate camera; one instanced quad for each exposed box face.
const $=id=>document.getElementById(id),canvas=$('scene'),gl=canvas.getContext('webgl2',{alpha:true,antialias:false,preserveDrawingBuffer:true});
const [W,H,L]=D.size,[X,Y,Z]=D.origin,N=W*L,MAX=Y+H-1;
const vs=`#version 300 es
precision highp float;precision highp int;
layout(location=0) in uvec4 a;
uniform bool datum;uniform int depth;uniform mat4 mvp;uniform vec3 eye,base;uniform int cut,layers,width,area;uniform float fog;
out vec3 rgb,world;out float mist;flat out uint cell;flat out int kind,axis;
float hash(vec3 v){vec3 q=fract(v*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec3 unpack3(uint n){return vec3(float(n&15u),float((n>>4u)&15u),float((n>>8u)&15u));}
void main(){
  if(datum){
    int b=gl_VertexID^1;
    world=base+vec3(float(b&1)*float(width),-.035,float(b>>1)*float(depth));
    cell=0u;rgb=vec3(.756,.796,.775);axis=1;kind=7;mist=0.;
    gl_Position=mvp*vec4(world,1.);return;
  }
  cell=a.x+1u;int y=int(a.x)/area,c=int(a.x)%area;int d=int((a.y>>24u)&7u);int layer=int((a.y>>27u)&3u);
  kind=int(a.y>>29u);axis=d/2;
  if(y>cut||(layers&(1<<layer))==0){gl_Position=vec4(2,2,2,1);return;}
  vec3 pos=vec3(c%width,y,c/width)+base;
  int j=gl_VertexID;if(d==0||d==2||d==5)j^=1;
  float u=float(j&1),v=float(j>>1),s=(d&1)==0?1.:0.;
  vec3 local=d<2?vec3(s,v,u):d<4?vec3(u,s,v):vec3(u,v,s);
  vec3 p=mix(unpack3(a.y),1.+unpack3(a.y>>12u),local)/16.;
  if(layer==1 && p.y>.9 && (a.w&256u)!=0u)p.y=.89;
  world=pos+p;
  vec3 color=vec3(float((a.z>>16u)&255u),float((a.z>>8u)&255u),float(a.z&255u))/255.;
  float lit=float(a.z>>24u)/255.,ao=float((a.w>>uint(2*j))&3u);
  float face=d==2?1.:d==1?.92:d==4?.83:d==0?.69:d==5?.75:.53;
  if(kind==1&&d!=2) color=mix(vec3(.57,.414,.276),color,.16);
  float b=hash(pos);
  if(layer==2)color*=.92+.16*hash(floor(pos/4.));
  if(layer==1){color=mix(vec3(.165,.446,.585),vec3(.31,.756,.729),lit);ao=0.;face=.98;lit=.95;}
  rgb=color*face*mix(vec3(.52,.628,.736),vec3(1.067,1.025,.971),lit)*(.93+.14*b)*(1.-ao*.091);
  if(kind==3)rgb=mix(rgb,color*1.17,.85);
  mist=1.-exp(-pow(length(world-eye)*fog,1.75));
  gl_Position=mvp*vec4(world,1.);
}`;
const fs=`#version 300 es
precision highp float;precision highp int;
in vec3 rgb,world;in float mist;flat in uint cell;flat in int kind,axis;
uniform bool picking;out vec4 result;
float hash(vec3 v){vec3 q=fract(v*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
void main(){
  if(kind==7){
    vec2 d=abs(fract(world.xz/16.+.5)-.5)*16./max(fwidth(world.xz),vec2(.00001));
    float line=1.-smoothstep(.0,1.,min(d.x,d.y));
    float hatch=step(.88,fract((world.x+world.z)/5.))*(1.-smoothstep(.6,2.,fwidth(world.x)));
    result=vec4(rgb-vec3(.087*line+.026*hatch),1.);return;
  }
  if(picking){result=vec4(float(cell&255u),float((cell>>8u)&255u),float((cell>>16u)&255u),float(cell>>24u))/255.;return;}
  vec2 uv=axis==0?world.zy:axis==1?world.xz:world.xy;
  float fade=1.-smoothstep(.035,.2,max(fwidth(uv.x),fwidth(uv.y)));
  float grain=(hash(floor(world*(kind==4?vec3(6.,12.,6.):vec3(9.))))-.5)*.16;
  vec2 f=fract(uv);
  if(kind==5){vec2 brick=fract(uv*vec2(1.,2.)+vec2(.5*floor(uv.y*2.),0.));if(brick.x<.055||brick.y<.09)grain-=.18;}
  if(kind==4 && fract(f.y*4.)<.095)grain-=.125;
  if(kind==2&&min(min(f.x,f.y),min(1.-f.x,1.-f.y))>.075){
    if((int(gl_FragCoord.x)+3*int(gl_FragCoord.y))%4!=0)discard;
  }
  vec3 tint=rgb*(1.+fade*grain);
  result=vec4(mix(tint,vec3(.795,.887,.896),mist*.85),1.);
}`;
let cam=new T.PerspectiveCamera(47,1,.19,5000),orbit=new T.OrbitControls(cam,canvas),mvp=new T.Matrix4(),frustum=new T.Frustum();
const mini=$('map'),ctx=mini.getContext('2d'),uniform={},tiles=[],program=gl?.createProgram();
let height,offset,vals,lit,ready=false,raf,selected=0,cap=null,faceCount=0,total=0;
const entries=D.materials.map(([rgb,layer,kind,boxes])=>({
  rgb,layer,kind,solid:boxes.length===1&&boxes[0].join()==='0,0,0,16,16,16',
  boxes:boxes.map(([a,b,c,x,y,z])=>a|(b<<4)|(c<<8)|((x-1)<<12)|((y-1)<<16)|((z-1)<<20)|(layer<<27)|(kind<<29))
}));
const occ=entries.map(m=>m.solid&&m.layer===0&&m.kind!==2?1:0);
function id(c,y){return y<0||y>=height[c]?0:vals[offset[c]+y]}
function cellAt(x,y,z){return x<0||x>=W||z<0||z>=L?0:id(z*W+x,y)}
function solidAt(x,y,z){return occ[cellAt(x,y,z)]}
function initGL(){
 if(!gl)throw Error('需要支持 WebGL 2 的桌面浏览器');
 for(const [kind,src] of [[gl.VERTEX_SHADER,vs],[gl.FRAGMENT_SHADER,fs]]){
   const s=gl.createShader(kind);gl.shaderSource(s,src);gl.compileShader(s);
   if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));gl.attachShader(program,s)
 }
 gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
 gl.useProgram(program);gl.enable(gl.DEPTH_TEST);gl.enable(gl.CULL_FACE);gl.disable(gl.DITHER);
 for(const k of ['datum','depth','mvp','eye','base','cut','layers','width','area','fog','picking'])uniform[k]=gl.getUniformLocation(program,k);
 gl.uniform3f(uniform.base,X,Y,Z);gl.uniform1i(uniform.depth,L);gl.uniform1i(uniform.width,W);gl.uniform1i(uniform.area,N);
 gl.enableVertexAttribArray(0);gl.vertexAttribDivisor(0,1)
}
async function load(){
 let s=atob(bytes),buf=new Uint8Array(s.length);for(let i=0;i<s.length;i++)buf[i]=s.charCodeAt(i);
 const raw=await new Response(new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
 height=new Uint16Array(raw,0,N);vals=new Uint16Array(raw,2*N);offset=new Uint32Array(N);lit=new Float32Array(N);
 let length=0;
 for(let i=0;i<N;i++){offset[i]=length;length+=height[i]}
 if(length!==vals.length)throw Error('列数据长度不符');
 // A directional height horizon. Open interiors receive ambient light.
 for(let x=0;x<W;x++)for(let z=L-1;z>=0;z--){
   let c=z*W+x,t=height[c];
   while(t>0){let m=entries[id(c,t-1)];if(m.boxes.length&&m.layer!==3&&m.layer!==1)break;t--}
   const prev=c-1+(x%3?W:0);
   lit[c]=x&&prev<N?Math.max(t,lit[prev]-1.28):t
 }
}
const dx=[1,-1,0,0,0,0],dy=[0,0,1,-1,0,0],dz=[0,0,0,0,1,-1];
function occlusion(x,y,z,d){
 let a=0;
 for(let j=0;j<4;j++){
   let u=j&1?1:-1,v=j&2?1:-1,ux=d<2?0:u,uz=d<2?u:0,vy=d<2||d>=4?v:0,vz=d>=2&&d<4?v:0;
   let b=solidAt(x+ux,y,z+uz),c=solidAt(x,y+vy,z+vz);
   a|=(b&&c?3:b+c+solidAt(x+ux,y+vy,z+uz+vz))<<(2*j)
 }
 return a
}
let staging=new Uint32Array(1<<18),used=0;
function quad(i,box,color,ao){
 if(used===staging.length){let tmp=new Uint32Array(staging.length*2);tmp.set(staging);staging=tmp}
 staging[used++]=i;staging[used++]=box;staging[used++]=color;staging[used++]=ao;
}
function upload(){
 if(!used)return null;const buffer=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buffer);gl.bufferData(gl.ARRAY_BUFFER,staging.subarray(0,used),gl.STATIC_DRAW);
 let count=used/4;used=0;return {buffer,count}
}
function tile(x0,z0){
 const x1=Math.min(W,x0+48),z1=Math.min(L,z0+48);let high=0;
 for(let z=z0;z<z1;z++)for(let x=x0;x<x1;x++){
   const c=z*W+x;let h=height[c];if(h>high)high=h;
   for(let y=0;y<h;y++){
    const k=id(c,y),m=entries[k];if(!m.boxes.length)continue;
    if(occ[k]&&x>0&&x<W-1&&z>0&&z<L-1&&y>0&&y+1<h&&
       occ[vals[offset[c]+y-1]]&&occ[vals[offset[c]+y+1]]&&
       occ[id(c-1,y)]&&occ[id(c+1,y)]&&occ[id(c-W,y)]&&occ[id(c+W,y)])continue;
    const index=c+y*N;
    let waterDepth=1;
    if(m.layer===1&&entries[id(c,y+1)].layer!==1){
      while(waterDepth<22&&entries[id(c,y-waterDepth)].layer===1)waterDepth++;
    }
    for(let d=0;d<6;d++){
      if(d===3&&y===0)continue;
      const xx=x+dx[d],yy=y+dy[d],zz=z+dz[d],adj=cellAt(xx,yy,zz),neighbor=entries[adj];
      if(m.solid&&(occ[adj]||neighbor.solid&&m.layer===neighbor.layer&&(m.layer===1||m.layer===2||k===adj)))continue;
      const ao=m.solid&&m.layer!==1?occlusion(xx,yy,zz,d):0;
      const q=xx>=0&&xx<W&&zz>=0&&zz<L?lit[zz*W+xx]:0;
      const sun=Math.max(0,Math.min(1,(yy+1.75-q)*.68));
      const brightness=m.layer===1?Math.max(20,255-11*Math.max(waterDepth-1,h-1-y)):Math.round(48+207*sun);
      const flags=m.layer===1&&entries[id(c,y+1)].layer!==1?256:0;
      for(const box of m.boxes)quad(index,box|(d<<24),m.rgb|(brightness<<24),ao|flags)
    }
   }
 }
 const mesh=upload();
 if(mesh){mesh.box=new T.Box3(new T.Vector3(x0+X,Y,z0+Z),new T.Vector3(x1+X,Y+high,z1+Z));tiles.push(mesh);total+=mesh.count}
}
function slice(){
 const y=+$('cut').value-Y;
 $('cuttext').textContent='Y '+(y+Y);
 if(cap)gl.deleteBuffer(cap.buffer);cap=null;
 if(y<H-1){
  for(let c=0;c<N;c++){
    if(height[c]<=y+1)continue;
    const k=id(c,y),m=entries[k],u=id(c,y+1),v=entries[u];
    if(m.solid&&(occ[u]||v.solid&&m.layer===v.layer&&(m.layer===1||m.layer===2||k===u)))
      quad(c+y*N,m.boxes[0]|(2<<24),m.rgb|(241<<24),0)
  }
  cap=upload()
 }
 schedule()
}
function resize(){
 const scale=Math.min(devicePixelRatio,2160/innerWidth,1440/innerHeight);
 canvas.width=Math.round(innerWidth*scale);canvas.height=Math.round(innerHeight*scale);
 cam.aspect=innerWidth/innerHeight;cam.updateProjectionMatrix();gl.viewport(0,0,canvas.width,canvas.height);schedule()
}
function draw(pick=false){
 if(!ready)return;
 cam.updateMatrixWorld();mvp.multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse);
 gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
 const eye=cam.position;
 gl.uniformMatrix4fv(uniform.mvp,false,mvp.elements);gl.uniform3f(uniform.eye,eye.x,eye.y,eye.z);
 gl.uniform1i(uniform.picking,pick?1:0);gl.uniform1i(uniform.cut,+$('cut').value-Y);
 gl.uniform1i(uniform.layers,1|($('water').checked<<1)|($('leaves').checked<<2)|($('plants').checked<<3));
 gl.uniform1f(uniform.fog,1/(390+2.65*cam.position.distanceTo(orbit.target)));
 frustum.setFromProjectionMatrix(mvp);faceCount=0;
 function render(m){
  gl.bindBuffer(gl.ARRAY_BUFFER,m.buffer);gl.vertexAttribIPointer(0,4,gl.UNSIGNED_INT,16,0);
  gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,m.count);faceCount+=m.count
 }
 for(let m of tiles)if(frustum.intersectsBox(m.box))render(m);
 if(cap)render(cap);
 if(!pick&&$('datum').checked){
   gl.uniform1i(uniform.datum,1);
   gl.disableVertexAttribArray(0);gl.vertexAttribI4ui(0,0,0,0,0);
   gl.drawArrays(gl.TRIANGLE_STRIP,0,4);
   gl.enableVertexAttribArray(0);gl.uniform1i(uniform.datum,0)
 }
 if(!pick)overlay()
}
function schedule(){if(ready&&!raf)raf=requestAnimationFrame(()=>{raf=null;draw()})}
function overlay(){
 ctx.drawImage(mapImage,0,0,mini.width,mini.height);
 function dot(x,z,r,color){
   ctx.beginPath();ctx.arc((x-X)/W*mini.width,(z-Z)/L*mini.height,r,0,Math.PI*2);
   ctx.fillStyle=color;ctx.fill();ctx.lineWidth=2.5;ctx.strokeStyle='#163a32';ctx.stroke()
 }
 for(const [,label,a] of D.views)dot(a[0],a[2],5,'#ffbc57');
 const a=orbit.target;dot(a.x,a.z,8,'#ffffff')
}
function locate(x,y,z){
 $('cx').value=x;$('cy').value=y;$('cz').value=z;
 if(x<X||x>=X+W||y<Y||y>MAX||z<Z||z>=Z+L){
   $('read').textContent='超出采集范围，状态未知';return false
 }
 const c=(z-Z)*W+x-X,k=id(c,y-Y);
 if(D.palette[k]==='studio:unknown'){$('read').textContent='上层未可靠采集 · 状态未知';return false}
 $('read').textContent=D.palette[k].replace('\t','\n').replaceAll('\t',' · ')+
   (!height[c]?'\n此列全空，请核实下方地形':y===Y?'\n采集底界，下方未知':y>+$('cut').value?'\n位于剖切面以上':'');
 return true
}
function preset(i){
 const [key,title,a,e,cut=MAX]=D.views[i];selected=i;
 $('title').textContent=title;
 [...$('views').children].forEach((b,j)=>b.classList.toggle('on',i===j));
 for(let k of ['plants','water','leaves'])$(k).checked=true;
 $('cut').value=cut;slice();
 cam.position.set(...e);orbit.target.set(...a);orbit.update();schedule();
 $('cx').value=a[0];$('cy').value=a[1];$('cz').value=a[2];
 $('read').textContent='单击模型查看方块及其属性'
}
function move(x,y,z,dist){
 if(!locate(x,y,z))return;
 const v=cam.position.clone().sub(orbit.target).normalize().multiplyScalar(dist);
 orbit.target.set(x+.5,y+.5,z+.5);cam.position.copy(orbit.target).add(v);orbit.update();schedule();
 $('title').textContent='自由勘测';for(let b of $('views').children)b.classList.remove('on')
}
function pick(e,focus){
 if(!ready)return;
 const px=Math.floor(e.clientX*canvas.width/innerWidth),py=canvas.height-1-Math.floor(e.clientY*canvas.height/innerHeight);
 const a=new Uint8Array(4);
 gl.enable(gl.SCISSOR_TEST);gl.scissor(px,py,1,1);draw(true);
 gl.readPixels(px,py,1,1,gl.RGBA,gl.UNSIGNED_BYTE,a);gl.disable(gl.SCISSOR_TEST);
 let i=(a[0]|a[1]<<8|a[2]<<16|a[3]<<24)-1;
 if(i>=0){
  let x=i%W+X,z=Math.floor(i/W)%L+Z,y=Math.floor(i/N)+Y;
  if(focus)move(x,y,z,Math.min(46,cam.position.distanceTo(orbit.target)*.58));else locate(x,y,z)
 }else $('read').textContent='未点中方块';
 draw()
}
async function boot(){
 initGL();await Promise.all([load(),mapImage.decode()]);
 document.title=D.name+' · 实景沙盘';$('name').textContent=D.name;
 let badge=document.createElement('span');badge.textContent='实景沙盘';$('name').append(badge);
 $('dims').textContent=W+' × '+H+' × '+L+' 格　·　Y '+Y+'–'+MAX;
 $('bounds').textContent='X '+X+' … '+(X+W-1)+'　 Z '+Z+' … '+(Z+L-1);
 if(D.joinY!==undefined){
    $('bounds').nextElementSibling.textContent='Y'+D.joinY+' 及以下为补采，以上为配准数据。西南边缘窄带上层未知。'
 }
 $('info').textContent=D.nonAir.toLocaleString('en-US')+' 个非空气方块 · 近似材质';
 mini.height=Math.round(mini.width*L/W);
 for(let z=0;z<L;z+=48){
  $('loading').textContent='构建方块表面　'+Math.round(z/L*100)+'%';
  for(let x=0;x<W;x+=48)tile(x,z);
  await new Promise(requestAnimationFrame)
 }
 if(!D.views.length){
  let x=X+Math.floor(W/2),y=Y+Math.floor(H/3),z=Z+Math.floor(L/2);
  D.views.push(['全域','采集范围',[x,y,z],[x,y+Math.max(H,W,L),z+L*.48]])
 }
 if(!total)throw Error('选区中没有可见方块');
 D.views.forEach(([key,title],i)=>{let btn=document.createElement('button');btn.textContent=key;btn.title=title;btn.onclick=()=>preset(i);$('views').append(btn)});
 $('cut').min=Y;$('cut').max=MAX;$('cut').oninput=slice;
 for(const [k,n] of [['inc',1],['dec',-1],['full',H]])$(k).onclick=()=>{$('cut').value=+$('cut').value+n;slice()};
 $('baseLabel').textContent='底界网格 Y'+Y;
 $('example').hidden=!D.cutView;
 $('example').onclick=()=>{
    const [aim,eye,cut]=D.cutView;orbit.target.set(...aim);cam.position.set(...eye);orbit.update();$('cut').value=cut;slice();
    $('title').textContent='水平剖面';for(let b of $('views').children)b.classList.remove('on');
    locate(...aim)
 };
 for(const k of ['plants','water','leaves','datum'])$(k).onchange=schedule;
 orbit.minDistance=.8;orbit.maxDistance=Math.max(500,Math.max(W,L,H)*2);orbit.maxPolarAngle=1.565;orbit.screenSpacePanning=true;
 orbit.addEventListener('change',schedule);
 $('coords').onsubmit=e=>{e.preventDefault();move(+$('cx').value,+$('cy').value,+$('cz').value,55)};
 mini.onclick=e=>{
  let r=mini.getBoundingClientRect(),x=Math.floor((e.clientX-r.left)*W/r.width),z=Math.floor((e.clientY-r.top)*L/r.height);
  move(x+X,Y+Math.max(0,Math.min(height[z*W+x]-1,+$('cut').value-Y, D.palette[id(z*W+x,H-1)]==='studio:unknown'?D.joinY-Y:H-1)),z+Z,132)
 };
 let down;canvas.addEventListener('pointerdown',e=>down=[e.clientX,e.clientY]);
 canvas.onclick=e=>{if(down&&Math.hypot(e.clientX-down[0],e.clientY-down[1])<4)pick(e,false)};
 canvas.ondblclick=e=>pick(e,true);
 $('hide').onclick=()=>document.body.classList.toggle('clean');
 window.onkeydown=e=>{if(e.key.toLowerCase()==='h')$('hide').click()};
 window.onresize=resize;resize();preset(0);ready=true;draw();
 if(gl.getError())throw Error('WebGL 显存或绘制错误');
 $('loading').hidden=true;document.documentElement.dataset.ready='yes'
}
boot().catch(e=>{$('loading').textContent=e.message;console.error(e)})
