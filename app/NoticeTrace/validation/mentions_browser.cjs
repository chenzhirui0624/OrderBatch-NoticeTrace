// Exercise the two languages, every coded row, each DOI link and the worksheet jump.
// Run node validation/mentions_browser.cjs displays "$BROWSER" after reproduce_paper.py.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),path=require('node:path'),{pathToFileURL}=require('node:url');
(async()=>{
 const dir=path.resolve(process.argv[2]||"displays","mentions");
 const url=pathToFileURL(path.join(dir,'coverage.html')).href;
 const b=await chromium.launch({executablePath:process.argv[3],headless:true});
 try{
 const context=await b.newContext({viewport:{width:1280,height:970},offline:true,acceptDownloads:true});
 const p=await context.newPage(),errors=[];
 p.setDefaultTimeout(12000);
 context.on('request',r=>{if(/^https?:/.test(r.url()))errors.push("external "+r.url())});
 p.on('pageerror',e=>{console.error(String(e.message).slice(0,150));errors.push(e.message)});
 for(let lang of ['en','zh']){
  await p.setViewportSize({width:1280,height:970});
  await p.goto(url+'?lang='+lang);
  assert.equal(await p.getAttribute('html','lang'),lang);
  assert.equal(await p.locator('button.by').count(),9);
  assert.deepEqual(await p.locator('#counts b').allInnerTexts(),['400','502','467','451','23']);
  const counts=await p.locator('.filt').evaluateAll(es=>Object.fromEntries(es.map(x=>[x.dataset.kind,Number(x.querySelector('strong').innerText)])));
  assert.deepEqual(counts,{all:674,candidate:23,hidden:4,doi:467,no_link:106,no_doi:35,empty:172});
  const actual=await p.locator('#dataset').evaluate(e=>{
    const d=JSON.parse(e.textContent);
    return [d.stats.html_pages,d.rows.filter(r=>r.resolver==='unobserved').length,d.rows.filter(r=>r.page_state==='not_supplied').length,d.rows.filter(r=>r.resolver==='no_doi').length];
  });
  assert.deepEqual(actual,[0,467,674,207]);
  await p.click('.filt[data-kind="hidden"]');assert.equal(await p.locator('button.item').count(),4);
  assert.deepEqual(await p.locator('button.item .code').allInnerTexts(),['F044','F058','F073','F203']);
  for(let w of [1350,1070,940,868,865,735,560,428,370,320]){
    await p.setViewportSize({width:w,height:960});
    const overflow=await p.evaluate(()=>[document.documentElement.scrollWidth,...[...document.querySelectorAll('button.by,button.filt,dl')].filter(q=>q.scrollWidth>q.clientWidth+3).map(q=>q.innerText)]);
    assert.equal(overflow[0],w,JSON.stringify(overflow));assert.equal(overflow.length,1,JSON.stringify(overflow));
  }
  await p.setViewportSize({width:1180,height:960});
  await p.click('button[data-item="F058"]');
  await p.click('#jump');assert((await p.url()).includes('desk.html?lang='+lang+'&item=F058'));
  assert.equal(await p.getAttribute('html','lang'),lang);
  assert.equal(await p.locator('article:visible').count(),1);assert.equal(await p.getAttribute('article:visible','data-ref'),'F058');
  await p.fill('#find','');assert.equal(await p.locator('article:visible').count(),467);
  await p.goto(url+'?lang='+lang+'&view=unsure');
  assert.equal(await p.getAttribute('.filt[aria-pressed=true]','data-kind'),'all');
  assert.equal(await p.locator('.filt[data-kind="unsure"]').count(),0);
  await p.click('.filt[data-kind="doi"]');
  assert.equal((await p.locator('.item .code').allInnerTexts()).length,7);
  await p.click('#next');assert.equal(await p.locator('.item').count(),7);
  await p.click('#prev');assert.equal(await p.locator('.item').count(),7);
  await p.click('#lang');assert.equal(await p.getAttribute('html','lang'),lang==='en'?'zh':'en');
  assert.equal(await p.locator('button[data-kind="match"]').count(),0);
  await p.fill('#q','not-a-DOI-0000');assert.equal(await p.locator('.item').count(),0);
  await p.click('#clear');await p.fill('#q','10.1007/s11606-020-05880-5');
  assert.equal(await p.locator('.item').count(),1);assert.equal(await p.getAttribute('#detail .doi a','href'),'https://doi.org/10.1007/s11606-020-05880-5');assert.equal(await p.innerText('#detail .doi a'),'10.1007/s11606-020-05880-5 ↗');
  await p.selectOption('#links','0');assert.equal(await p.locator('.item').count(),0);
  await p.click('#clear');await p.click('button.by:has-text("Popular Science")');
  assert.equal(await p.locator('button[data-kind="miss"],button[data-kind="hint"]').count(),0);
  assert.equal(await p.innerText('button[data-kind="candidate"] strong'),'1');
  await p.click('[data-kind="candidate"]');assert.equal(await p.innerText('.item .code'),'F419');
  await p.click('#jump');assert.equal(await p.locator('article:visible').count(),1);
  assert.equal(await p.getAttribute('article:visible','data-ref'),'F419');
  await p.goto(url+'?lang='+lang+'&view=candidate&item=F169');
  assert.equal(await p.getAttribute('button.item[aria-current=true]','data-item'),'F169');
  assert((await p.innerText('#detail')).includes('10.1210/clinem/dgaf445'));
  await p.click('#clear');
  const check=await p.evaluate(()=>{
   let n=0,d=0,t=0;const used=new Set();let link;
   for(let g=0;g<110;g++){
    const refs=[...document.querySelectorAll('.item')].map(r=>r.dataset.item);
    for(let id of refs){
     if(used.has(id))throw Error("Duplicate row");
     used.add(id);
     document.querySelector('[data-item="'+id+'"]').click();n++;
     link=document.getElementById('jump');
     if(link){
      if(new URL(link.href).searchParams.get('item')!==id)throw Error('Incorrect desk ID');
      d++;
     }
     t+=document.querySelectorAll('dd .doi').length;
    }
    if(document.getElementById('next').disabled)break;
    document.getElementById('next').click();
   }
   return [n,d,t]
  });
  assert.deepEqual(check,[674,467,490]);
  console.log('Checked',lang,'8 outlets, 674 rows, 467 worksheet links, 23 candidates, 4 unlinked candidates, no supplied current pages, exact identity and 10 widths');
 }
 assert.deepEqual(errors,[]);console.log('No external requests or script errors.');
 }finally{await endBrowser(b)}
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
