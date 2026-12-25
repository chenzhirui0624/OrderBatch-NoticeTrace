// Playwright check, with the network disabled. Usage: node targets_browser.cjs first.html second.html proof-directory [browser-path]
const {chromium}=require('playwright');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),assert=require('node:assert/strict'),{pathToFileURL}=require('node:url');
const [first,second,proof,executablePath]=process.argv.slice(2);
fs.mkdirSync(proof,{recursive:true});
(async()=>{
 const b=await chromium.launch({headless:true,executablePath});
 const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'target-ui-'));
 try{
  const c=await b.newContext({offline:true,viewport:{width:1230,height:796}});
  const p=await c.newPage(),errors=[];
  p.setDefaultTimeout(5500);
  p.on('pageerror',e=>errors.push(String(e)));
  p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
  const snap=async k=>p.screenshot({path:path.join(proof,k+'.png'),fullPage:true});
  const select=key=>p.click('button[data-filter="'+key+'"]');
  const count=()=>p.locator('.item').count();
  const go=src=>p.goto(pathToFileURL(path.resolve(src)).href);
  const match=(x,s)=>assert.match(x,s);
  await go(first);assert.equal(await count(),50);await select('genre');assert.equal(await count(),3);
  await p.locator('.item').nth(1).click();match(await p.innerText('#id'),/F006/);assert.equal(await p.locator('.notice').count(),1);
  await snap('front');
  await p.click('#lang');match(await p.innerText('#detail'),/部分重叠/);await snap('front-zh');
  await select('different');assert.equal(await count(),1);await select('unseen');assert.equal(await count(),1);
  await p.fill('#search','No such DOI');assert.equal(await count(),0);assert(await p.locator('#export').isDisabled());
  await go(second);assert.equal(await count(),112);
  await select('different');assert.equal(await count(),2);await select('via');assert.equal(await count(),2);
  assert.equal(await p.locator('.paths a').count(),3);
  assert.deepEqual(await p.locator('.paths a').allTextContents(),['10.3389/feduc.2025.1729119','10.3389/feduc.2025.1585036','10.3389/feduc.2024.1488410']);
  await snap('path');await p.click('#lang');await snap('path-zh');
  await p.fill('#search','545366');assert.equal(await count(),1);match(await p.innerText('#id'),/R089/);
  const dl=p.waitForEvent('download');await p.click('#export');const dest=path.join(tmp,'subset.csv');await (await dl).saveAs(dest);
  const lines=fs.readFileSync(dest,'utf8').trim().split(/\r?\n/);assert.equal(lines.length,2);match(lines[1],/fsoc\.2019\.00090/);
  for(const w of [375,768,828,945,1200]){
   await p.setViewportSize({width:w,height:840});
   if(w===375)await snap('mobile-path');
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  }
  await select('genre');assert.equal(await count(),0);
  await select('unseen');assert.equal(await count(),5);
  assert.deepEqual(errors,[]);
  console.log('Link evidence passed. Language switch, two samples, lookup, filtering, DOI chain, CSV download, desktop and responsive layout, offline.');
 } finally{await endBrowser(b);fs.rmSync(tmp,{recursive:true,force:true})}
})().then(()=>process.exit(0)).catch(e=>{console.error(e);process.exit(1)})
// Isolate driver shutdown from the already completed assertions. Some macOS
// runners leave a pipe open even after the headless process has ended.
async function endBrowser(instance){
 let timer;
 try{
   await Promise.race([instance.close(),new Promise((resolve,reject)=>{
     timer=setTimeout(()=>instance.isConnected()?reject(Error("Browser still running after tests")):resolve(),8000);
   })]);
 }finally{clearTimeout(timer)}
}
