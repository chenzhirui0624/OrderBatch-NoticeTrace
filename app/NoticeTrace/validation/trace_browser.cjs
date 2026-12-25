// node trace_browser.cjs trace.html out-folder [browser executable]
const [source,out,executablePath]=process.argv.slice(2),{chromium}=require('playwright');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),{pathToFileURL}=require('node:url');
(async()=>{
 fs.mkdirSync(out,{recursive:true});const b=await chromium.launch({executablePath,headless:true}),issues=[];
 try{
 for(const [width,scale] of [[1010,1],[380,1],[1010,4]]){
   const page=await b.newPage({viewport:{width,height:920},deviceScaleFactor:scale,locale:'en-GB'});
   page.on('pageerror',e=>issues.push(e.message));page.on('request',r=>{if(/^https?:/.test(r.url()))issues.push(r.url())});
   await page.goto(pathToFileURL(path.resolve(source)).href);
   const snap=name=>page.locator('main').screenshot({path:path.join(out,name+'.png'),animations:'disabled'});
   assert.equal(await page.locator('.linkcell').count(),4);assert((await page.locator('#detail').innerText()).includes('196 days after'));
   const dated=await page.locator('#dated').isVisible();
   if(dated){
    assert.equal(await page.locator('#hist button').count(),17);
    assert.match(await page.innerText('#dateview'),/H15/);
    assert.equal(await page.locator('#hist tr.focus').count(),2);
    const w=await page.locator('#hist tbody tr:first-child td:not(.title)').evaluateAll(nodes=>nodes.map(el=>el.getBoundingClientRect().width));
    assert(Math.max(...w)-Math.min(...w)<2,'uneven archived columns');
   }
   if(scale>1){await snap('Figure_2');await page.close();continue}
   await snap('trace-'+width);
   if(dated){
     await page.click('[data-cap="5"]');
     assert.match(await page.getAttribute('#dateview a','href'),/20241220023052/);
     await page.click('[data-cap="4"]');
     assert.match(await page.getAttribute('#dateview a','href'),/20241204011000/);
   }
   const download=async selector=>{const d=page.waitForEvent('download');await page.click(selector);return fs.readFileSync(await (await d).path(),'utf-8')};
   assert(await page.evaluate(()=>document.body.scrollWidth<=innerWidth));
   assert((await page.locator('#values').innerText()).includes('7,900'));
   await page.locator('[data-id="0"]').click();assert((await page.locator('#detail').innerText()).includes('4 days before'));
   await page.selectOption('#decision','relevant');await page.fill('#note','=2+3');
   await page.click('#lang');assert((await page.locator('#values').innerText()).includes('420,000'));
   await page.locator('[data-id="2"]').click();assert((await page.locator('#chead').innerText()).includes('L02'));
   assert.equal(await page.locator('#note').inputValue(),'');
   await page.locator('[data-id="3"]').click();assert((await page.locator('#detail').innerText()).includes('196 天'));
   await snap('zh-'+width);await page.fill('#note','A "quote",\n记录');
   const raw=await download('#save'),data=JSON.parse(raw);assert.equal(data.state[0].decision,'relevant');
   await page.reload();const restore=async d=>{await page.setInputFiles('#file',{name:'tmp.json',mimeType:'application/json',buffer:Buffer.from(d)});await page.waitForFunction(()=>document.querySelector('#file').value==='')};
   for(const x of ['bad',JSON.stringify({...data,id:'no'}),JSON.stringify({...data,state:[]}),raw.replace('"pending"','"toString"')]){
     await restore(x);assert.match(await page.locator('#feedback').innerText(),/Incompatible/);assert.equal(await page.locator('#note').inputValue(),'');
   }
   await restore(raw);assert.equal(await page.locator('#note').inputValue(),'A "quote",\n记录');
   const csv=await download('#export');assert(csv.includes("'=2+3"));assert(csv.includes('"A ""quote"",\n记录"'));assert(csv.includes('"-196"'));
   await page.close()
 }
 assert.deepEqual(issues,[]);console.log('Actual worksheet: 4 cells, value/date checks, languages, restore, batch validation and export OK. No requests.',b.version());
 }finally{await endBrowser(b)}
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
