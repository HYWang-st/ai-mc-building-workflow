// Optional automation only. The interactive page has no runtime dependencies.
const {chromium}=require('playwright-core');
const [executablePath,url,width,height,path]=process.argv.slice(2);
(async()=>{
 const browser=await chromium.launch({executablePath,headless:true,
  args:['--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-background-networking']});
 try{
  const page=await browser.newPage({offline:true,viewport:{width:+width,height:+height}});
  page.on('pageerror',e=>console.error(e.message));
  await page.goto(url);
  await page.waitForFunction(()=>document.documentElement.dataset.ready);
  if(await page.getAttribute('html','data-ready')!=='yes')throw Error(await page.textContent('#loading'));
  await page.screenshot({path});
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
