// No network calls. Check dated copies, contextual numeric mentions and link evidence.
const {chromium}=require('playwright'),fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),{pathToFileURL}=require('node:url');
const [root,out,executablePath]=process.argv.slice(2);
fs.mkdirSync(out,{recursive:true});
(async()=>{
 const browser=await chromium.launch({executablePath,headless:true});
 try{
  const c=await browser.newContext({offline:true,viewport:{width:1140,height:890}});
  const page=await c.newPage(),issues=[];
  page.on('pageerror',e=>issues.push(String(e)));
  page.on('request',r=>{if(/^https?:/.test(r.url()))issues.push(r.url())});
  page.setDefaultTimeout(4000);
  const shot=s=>page.screenshot({path:path.join(out,s+'.png'),fullPage:true});
  const view=file=>page.goto(pathToFileURL(path.resolve(root,file)).href);
  const csv=async button=>{
    const d=page.waitForEvent('download');await page.click(button);
    return fs.readFileSync(await (await d).path(),'utf8');
  };
  const fits=async(name)=>{
   for(const w of [365,405,768,878,1140]){
    await page.setViewportSize({width:w,height:850});
    const delta=await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth);
    assert(delta<=0,name+': page overflow at '+w+' by '+delta);
    if(w===365)await shot(name+'-mobile');
   }
  };
  await view('history/history.html');await shot('history');
  assert.equal(await page.locator('#grid .cell').count(),136);
  assert.equal(await page.locator('#delta td.hit').count(),5);
  assert.equal(await page.locator('#to').inputValue(),'5');
  assert.match(await page.getAttribute('#earlier','href'),/20241204011000/);
  assert.match(await page.getAttribute('#later','href'),/20241220023052/);
  const data=await csv('#download');assert.equal(data.trim().split(/\r?\n/).length,9);
  assert.match(data,/42,000/);
  await page.click('[data-col="12"]');assert.equal(await page.locator('#delta td.hit').count(),0);
  await page.click('#prev');assert.equal(await page.locator('#delta td.hit').count(),5);
  await page.selectOption('#to','1');assert.equal(await page.locator('#from').inputValue(),'0');
  await page.click('#next');await page.click('#lang');await shot('history-zh');
  assert.match(await page.innerText('#summary'),/5 项/);
  await page.selectOption('#from','15');assert.equal(await page.locator('#to').inputValue(),'16');
  await page.click('summary');await fits('history');
  await view('context/trace.html');assert.equal(await page.locator('.linkcell').count(),6);
  await page.click('button[data-id="3"]');assert.equal(await page.locator('[data-jump]').count(),0);
  await page.click('button[data-id="0"]');assert.match(await page.innerText('.context'),/Prior value/);
  await page.click('[data-jump]');assert.match(await page.innerText('#chead'),/L03/);
  await page.click('#lang');await page.selectOption('#switcher','1');
  assert.equal(await page.locator('.linkcell').count(),8);assert.match(await page.innerText('#chead'),/T04/);
  await page.click('[data-jump]');assert.match(await page.innerText('#chead'),/T03/);
  await page.fill('#note','Compare with T04');await shot('counterexample');
  await page.click('[data-jump]');assert.equal(await page.inputValue('#note'),'');
  assert.match(await csv('#export'),/companion_count/);
  await fits('context');
  await view('challenge_xml/target_checks.html');await page.click('[data-filter="ids"]');
  assert.equal(await page.locator('.item').count(),2);
  await page.fill('#search','717059');assert.match(await page.innerText('#detail'),/DOIs differ/);
  assert.match(await page.innerText('.evidence'),/Crossref\+MED/);assert.match(await page.innerText('.evidence'),/No link found/);
  await page.click('#lang');await shot('id-conflict-zh');
  await page.fill('#search','23565104');assert.equal(await page.locator('.item').count(),1);assert.match(await page.innerText('#detail'),/PMID 与内嵌 DOI 对应/);
  await fits('identifiers');
  await page.click('[data-filter="genre"]');assert.equal(await page.locator('.item').count(),2);
  await page.click('[data-filter="via"]');assert.equal(await page.locator('.item').count(),1);
  await page.click('[data-filter="different"]');assert.equal(await page.locator('.item').count(),2);await page.click('#lang');
  await shot('id-conflict');
  assert.deepEqual(issues,[]);console.log('Dated copies, export, companion jump, second outlet, intra-relation DOI and PMID evidence: browser checks passed.');
 }finally{await endBrowser(browser)}
})().then(()=>process.exit(0)).catch(e=>{console.error(e);process.exit(1)});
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
