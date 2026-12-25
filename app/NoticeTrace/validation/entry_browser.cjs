// Exercise the real browser form, including export and an offline Python trace round trip.
// node validation/entry_browser.cjs form.html proof-directory python [browser]
const {chromium}=require('playwright'),fs=require('node:fs'),path=require('node:path'),os=require('node:os'),assert=require('node:assert/strict'),{pathToFileURL}=require('node:url'),{execFileSync}=require('node:child_process');
const [page,proof,python,executablePath]=process.argv.slice(2);
const temp=fs.mkdtempSync(path.join(os.tmpdir(),'nt-entry-')),file=f=>path.join(temp,f),url=f=>pathToFileURL(path.resolve(f)).href;
fs.mkdirSync(proof,{recursive:true});
(async()=>{
 const b=await chromium.launch({headless:true,executablePath});
 const problems=[];
 try{
 const c=await b.newContext({offline:true,viewport:{width:1140,height:850}});
 c.on('request',r=>{if(/^https?:/.test(r.url()))problems.push(r.url())});c.on('page',p=>{p.on('pageerror',e=>{console.error('Page error',e.message);problems.push(e.message)});p.on('dialog',d=>d.accept());p.setDefaultTimeout(5000)});
 const p=await c.newPage();await p.goto(url(page));
 const shot=f=>p.screenshot({path:path.join(proof,f+'.png'),fullPage:true});
 const save=async(sel,f)=>{const a=p.waitForEvent('download');await p.click(sel);const item=await a;await item.saveAs(file(f));return fs.readFileSync(file(f),'utf8')};
 const field=k=>p.locator('[data-path="'+k+'"]'),show=()=>p.locator('[data-show]').first().click();
 const open=async(d)=>{await p.setInputFiles('#file',{name:'demo.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(d))});await p.waitForFunction(()=>document.querySelector('#file').value==='')};
 await p.click('#sample');const v=await p.evaluate(()=>model);assert.equal(v.story.outlet,'Muser Press');await shot('entry');
 await p.click('#lang');await shot('zh');
 await p.click('[data-plus="passages"]');assert.equal(await field('passages.2.value').inputValue(),'');
 await p.click('[data-remove="passages.2"]');await p.click('[data-plus="notices"]');await p.click('[data-remove="notices.1"]');
 await p.click('[data-plus="notices.0.values"]');await p.click('[data-remove="notices.0.values.2"]');await p.click('[data-use]');
 assert.deepEqual(JSON.parse(await save('#save','climate.json')),v);
 for(const [key,bad]of [['story.edition','2020-11-01'],['story.article_doi','10.2/self'],['story.item_url','javascript:alert(1)'],['passages.0.value','4,000'],['notices.0.notice_doi',v.story.article_doi],['notices.0.values.0.quantity','comments']]){
   const input=field(key),old=await input.inputValue();await input.fill(bad);await show();assert((await p.innerText('#status')).length,key);assert(await p.locator('#review').isHidden());await input.fill(old);
 }
 await show();await p.waitForSelector('#review:visible');const fr=p.frameLocator('#preview');await fr.locator('.linkcell').first().click();
 assert.equal(await fr.locator('.linkcell').count(),2);assert.match(await fr.locator('#basis').innerText(),/仅据本地录入/);assert.match(await fr.locator('#detail').innerText(),/32 天/);
 await fr.locator('#note').fill('offline review');await p.click('#edit');await show();assert.equal(await fr.locator('#note').inputValue(),'offline review');
 await save('#download','climate.html');
 const q=await c.newPage();await q.goto(url(file('climate.html')));assert.equal(await q.locator('.linkcell').count(),2);
 await p.click('#edit');await p.click('#new');await open(v);await open({});assert.equal(await field('story.outlet').inputValue(),v.story.outlet);
 for(const w of [360,390,768,812,1140]){
  await p.setViewportSize({width:w,height:844});assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'overflow '+w);
  if(w===390)await shot('entry-mobile')
 }
 await p.click('#lang');
 const sample=structuredClone(v);
 sample.story.outlet='Case </script>$& <b>demo</b>';
 sample.passages=[
  ['first','a','9007199254740993.00','n'],['second','b','2.0','%'],['third','c','-0.00','cm'],
  ['fourth','d','1.02','n'],['fifth','e','1','kg'],['sixth','f','2','n']
 ].map(([locator,quantity,value,unit])=>({locator,quantity,value,unit}));
 const n1={...v.notices[0],values:[['a','9007199254740993','9007199254740992','n'],['b','1','002','%'],['c','0','-0','cm'],['d','1','2','n'],['e','1','1','m']].map(([quantity,before,after,unit])=>({quantity,before,after,unit}))};
 const n2={...n1,notice_doi:'10.9999/fixture',source_url:'',values:[],notice_date:'',event_date:'',change_note:''};sample.notices=[n1,n2];
 await open(sample);await save('#save','fixture.json');await show();await save('#download','fixture.html');await q.goto(url(file('fixture.html')));
 assert.equal(await q.locator('#source b b').count(),0);assert.match(await q.innerText('#source'),/<b>demo<\/b>/);assert.equal(await q.locator('.linkcell').count(),12);
 const run=(...args)=>execFileSync(python,['-m','noticetrace',...args],{cwd:path.resolve(__dirname,'..')});
 const sampleData=path.resolve(__dirname,'../examples/editorial/follow.json');
 for(const name of ['climate','fixture']){
    const root=file(name);run('inputs',root+'.json','--out',root);
    run('trace',sampleData,path.join(root,'items.csv'),path.join(root,'values.csv'),'--events',path.join(root,'events.csv'),'--out',root+'-results');
    const read=async f=>{await q.goto(url(f));return q.evaluate(()=>JSON.parse(document.getElementById('payload').textContent).rows.map(r=>[r.item_id,r.article_doi,r.notice_doi,r.quantity,r.unit,r.value,r.before,r.after,r.match,r.timing,r.edition_minus_notice_days]).sort((a,b)=>JSON.stringify(a).localeCompare(JSON.stringify(b))))};
    const actual=await read(root+'.html'),expected=await read(path.join(root+'-results','trace.html'));
    if(name==='fixture')assert.equal(new Set(actual.map(x=>x[8])).size,7);
    assert.deepEqual(actual,expected);
 }
 assert.deepEqual(problems,[]);console.log('Browser input and Python round trip agree on 14 combinations, including 2 real and 12 fixture rows. All seven states, draft, export, errors, labels and five widths passed.');
 }finally{await endBrowser(b);fs.rmSync(temp,{recursive:true,force:true})}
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
