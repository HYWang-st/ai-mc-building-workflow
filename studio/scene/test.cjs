// Run against a generated single-file viewer without network access.
const {chromium}=require('playwright-core'),fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
(async()=>{
 const root=path.resolve(process.argv[2]),browser=await chromium.launch({
  executablePath:process.env.CHROME||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  headless:true,args:['--disable-background-networking','--enable-unsafe-swiftshader']
 });
 try{
  const page=await browser.newPage({offline:true,viewport:{width:1600,height:1000}});
  let errors=[];page.on('pageerror',e=>{errors.push(e.message);console.log(e.message)});
  page.on('console',m=>{if(m.type()==='error'){console.log(m.text());errors.push(m.text())}});
  await page.goto(pathToFileURL(path.join(root,'实景沙盘.html')).href);
  await page.waitForFunction(()=>document.documentElement.dataset.ready,{},{timeout:25000});
  let result=await page.evaluate(()=>({loadMs:Math.round(performance.now()),faces:total,tiles:tiles.length,views:D.views.map(a=>a[0]),cells:vals.length,renderer:gl.getParameter(gl.RENDERER)}));
  console.log(result);
  const capture=async name=>page.screenshot({path:path.join(root,name+'.jpg'),type:'jpeg',quality:94});
  await capture('操作界面');
  await page.evaluate(()=>document.body.classList.add('clean','photo'));
  for(let i=0;i<result.views.length;i++){
   await page.evaluate(i=>{preset(i);draw()},i);
   await capture(String(i+1).padStart(2,'0')+'-'+result.views[i]);
  }
  await page.evaluate(()=>{preset(0);draw();document.body.classList.remove('clean','photo')});
  let picked=[];
  for(let [x,y] of [[800,500],[780,600],[620,650],[900,510],[780,470],[970,680]]){
   await page.mouse.click(x,y);
   let hit=await page.evaluate(()=>[$('cx').value,$('cy').value,$('cz').value,$('read').textContent]);
   if(!hit[3].includes('未点中'))picked.push(hit)
  }
  const data=JSON.parse(fs.readFileSync(path.join(root,'场景.json'),'utf8'));
  if(data.probes){
    const probes=await page.evaluate(probes=>probes.map(([x,y,z])=>{
      const ok=locate(x,y,z);return ok?$('read').textContent.split('\n')[0]:$('read').textContent.includes('未知')?'studio:unknown':'error';
    }),data.probes);
    assert.deepEqual(probes,data.probes.map(q=>q[3]));result.probes=probes
  }
  if(data.cutView){
    await page.click('#example');
    await page.evaluate(()=>draw());
    await capture('剖切示例');
    await page.mouse.click(800,500);
    const hit=await page.evaluate(()=>[$('cx').value,$('cy').value,$('cz').value,$('read').textContent]);
    if(!hit[3].includes('未点中')){assert(+hit[1]<=data.cutView[2]);picked.push(hit)}
  }
  await page.click('#full');await page.click('#datum');await page.click('#water');await page.click('#leaves');await page.click('#plants');
  await page.click('#map');
  await page.evaluate(()=>{$('cx').value=X-1;$('coords').requestSubmit()});
  assert((await page.innerText('#read')).includes('未知'));
  await page.evaluate(()=>{$('cx').value=X;$('cy').value=Y;$('cz').value=Z;$('coords').requestSubmit()});
  assert(!(await page.innerText('#read')).includes('超出'));
  await page.keyboard.press('h');assert(await page.isHidden('#views'));
  const err=await page.evaluate(()=>gl.getError());assert.equal(err,0);assert.deepEqual(errors,[]);
  assert(picked.length>0);console.log('picked',picked);result.picked=picked;result.glError=err;
  fs.writeFileSync(path.join(root,'浏览器测试.json'),JSON.stringify(result,null,2)+'\n')
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
