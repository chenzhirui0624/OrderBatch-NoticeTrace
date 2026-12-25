/* Optional end-to-end check with Playwright. Start from the offline replay folder. */
const fs=require("node:fs"), path=require("node:path"), assert=require("node:assert/strict");
const {pathToFileURL}=require("node:url");
const {chromium}=require("playwright");
const [dir,proof,binary]=process.argv.slice(2);
const local=(...names)=>path.join(dir,...names);
async function run(){
 const browser=await chromium.launch({headless:true,...(binary?{executablePath:binary}:{})});
 const external=[],errors=[];
 const page=await browser.newPage({viewport:{width:1410,height:940},deviceScaleFactor:1});
 await page.route(/^https?:/,r=>{external.push(r.request().url());return r.abort()});
 page.on('pageerror',e=>errors.push(e.message));
 fs.mkdirSync(proof,{recursive:true});
 for(const sample of ['visibility','status_extension']){
   const counts=JSON.parse(fs.readFileSync(local(sample,'summary.json'),'utf8')).review_flags;
   const filename=pathToFileURL(path.resolve(local(sample,'report.html'))).href;
   await page.goto(filename);
   const total=await page.locator('.pair').count();
   const pick=page.locator('#flag'), q=page.locator('#search');
   async function match(n){
     assert.equal(Number(await page.locator('#visible').textContent()),n);
     assert.equal(await page.locator('.pair:not([hidden])').count(),n)
   }
   await match(total);
   for(const [k,n] of [['any',counts.flagged_pairs],...Object.entries(counts.kinds)]){
     if(n>0){await pick.selectOption(k);await match(n)}
     else assert.equal(await pick.locator('[value="'+k+'"]').count(),0)
   }
   if(counts.kinds.cross_index_status){
     await pick.selectOption('cross_index_status');
     const candidates=page.locator('.pair:not([hidden])');
     await match(counts.kinds.cross_index_status);
     if(sample==='visibility'){
       // The older notice mentions this PMID, while the later one has this PMID.
       const scope=page.locator('#scope');
       await q.fill('42816239');await match(2);
       await scope.selectOption('notice');await match(1);
       for(const id of ['PMID: 42816239','doi:10.1016/J.BBRC.2026.154656','https://doi.org/10.1016%2Fj.bbrc.2026.154656?origin=offline']){
         await q.fill(id);await match(1);assert.equal(await candidates.first().getAttribute('data-notice-pmid'),'42816239');
       }
       await q.fill('42816');await match(0);
       await scope.selectOption('article');await q.fill('42816239');await match(0);
       await q.fill('26385179');await match(2);
       await scope.selectOption('notice');await q.fill('42816239');await match(1);
     }
     const first=candidates.first(), id=await first.getAttribute('id');
     await first.locator('summary').click();
     const details=first.locator('.caution');
     assert.match(await details.innerText(),/across indexes/);
     assert.match(await details.innerText(),/MED/);
     assert.match(await details.innerText(),/updated-by|update-to/);
     await page.locator('#lang').click();
     assert.match(await details.innerText(),/跨库并存/);
     await page.locator('#reset').click();
     await match(total);
     await q.fill('NO-RESULT-IGNORE');await match(0);
     await page.evaluate(target=>location.hash=target,id);
     await page.waitForFunction(id=>document.getElementById(id).open && !document.getElementById(id).hidden,id);
     await match(total);
     await page.goto('about:blank');
     await page.goto(filename+'#'+id);
     await page.waitForFunction(id=>document.getElementById(id).open,id);
     for(const width of [1410,375]){
       await page.setViewportSize({width,height:940});
       await page.locator('#'+id).scrollIntoViewIfNeeded();
       const overflow=await page.evaluate(()=>document.documentElement.scrollWidth-window.innerWidth);
       assert(overflow<=1,'Unexpected overflow '+overflow+' width '+width);
       await page.screenshot({path:path.join(proof,sample+'-'+width+'.png')})
     }
     await page.setViewportSize({width:1410,height:940});
   }
   console.log(sample,total,counts.kinds.cross_index_status,'same-pair signals');
 }
 assert.deepEqual(external,[]);assert.deepEqual(errors,[]);
 await endBrowser(browser);
}
run().then(()=>process.exit(0)).catch(e=>{console.error(e);process.exit(1)});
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
