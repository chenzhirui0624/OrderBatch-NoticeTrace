// Check the six rules against the counts and verify every selected pair.
// Run node validation/prompt_browser.cjs displays "$BROWSER" after reproduce_paper.py.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),path=require('node:path'),{pathToFileURL}=require('node:url');
const dir=path.resolve(process.argv[2]||'displays');
(async()=>{
 const b=await chromium.launch({executablePath:process.argv[3],headless:true});
 try{
 const ctx=await b.newContext({offline:true});
 const x=await ctx.newPage(),errors=[];
 x.setDefaultTimeout(12000);
 ctx.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});x.on('pageerror',e=>errors.push(e.message));
 for(let [lang,file]of[['zh-CN',path.join(dir,'editorial_zh.html')],['en',path.join(dir,'editorial.html')]]){
  const url=pathToFileURL(file).href;
  await x.goto(url);
  assert.equal(await x.getAttribute('html','lang'),lang);
  for (let w of [1440,1140,1050,925,830,460,385,369,320]){
   await x.setViewportSize({width:w,height:950});
   const widths=await x.evaluate(()=>[document.documentElement.scrollWidth,...[...document.querySelectorAll('.method,.membership,.subpair')].filter(el=>el.scrollWidth>el.clientWidth+2).map(el=>el.innerText)]);
   assert.equal(widths[0],w);assert.equal(widths.length,1,JSON.stringify(widths));
  }
  await x.setViewportSize({width:1180,height:940});
  for(const [method,n,m,e,g,l,p] of [[0,166,30,3,0,0,186],[1,167,29,2,9,8,188],[2,174,22,6,8,0,198],[3,176,20,6,10,0,204],[4,157,39,4,12,21,184],[5,179,17,6,13,0,207]]){
    await x.click('button[data-method="'+method+'"]');
    assert((await x.innerText('#metric strong')).includes(String(n)));
    const opts=await x.evaluate(()=>Object.fromEntries([...document.querySelector('#filter').options].map(o=>[o.value,Number(o.text.split('·')[1].trim())])));
    assert.deepEqual([opts.found,opts.missed,opts.added,opts.win,opts.loss,opts.swap,opts.new,opts.total],[n,m,e,g,l,12,190,202]);
    for(let [key,expected] of [['added',e],['missed',m],['win',g],['loss',l]]){
      await x.selectOption('#filter',key);
      assert.equal((await x.locator('#list button').count()),Math.min(6,expected));
      assert((await x.innerText('#page')).endsWith(String(expected)));
    }
    await x.selectOption('#filter','found');
    const seen=await x.evaluate(()=>{
      const ids=new Set();let n=0;for(let k=0;k<40;k++){
        const buttons=[...document.querySelectorAll('#list button')];
        for(let b of buttons){
          const id=b.dataset.id;
          document.querySelector('#list [data-id="'+id+'"]').click();
          const sel=document.querySelector('#case .subpair[aria-pressed=true]');
          if(sel.dataset.id!==id)throw Error('Selection drift');
          if(!sel.querySelector('.hot.yes'))throw Error('Missing active rule');
          ids.add(id);n+=Number(sel.querySelector('.n').innerText)
        }
        if(document.querySelector('#next').disabled)break;
        document.querySelector('#next').click()
      }
      return [ids.size,n];
    });
    assert.deepEqual(seen,[n,p]);
    await x.selectOption('#filter','all');
  }
  await x.click('#reset');
  const clusters=await x.evaluate(()=>{
   const patterns=[...document.querySelectorAll('button.membership')].map(b=>b.dataset.bits);
   const seen=new Set();let sum=0,miss=0;
   for(const p of patterns){
     const row=document.querySelector('[data-bits="'+p+'"]');
     const count=Number(row.querySelector('strong').innerText);row.click();sum+=count;
     const found=[];
     do{
       for(let b of document.querySelectorAll('#list button')){
         const id=b.dataset.id;found.push(id);seen.add(id);
         if(p==='000000'){
           document.querySelector('#list [data-id="'+id+'"]').click();
           if(document.querySelector('#case .diagnosis .diagtable'))miss++;
         }
       }
       const next=document.querySelector('#next');if(next.disabled)break;next.click()
     }while(found.length<=196)
     if(count!==found.length)throw Error('Pattern count differs');
   }
   return [sum,seen.size,miss,patterns.length]
  });
  assert.deepEqual(clusters,[196,196,17,10]);
  await x.click('#clearbits');await x.click('[data-method="1"]');await x.selectOption('#filter','swap');
  await x.click('#list [data-id="P032"]');await x.click('#case [data-id="P031"]');
  assert((await x.innerText('#case .field a')).includes('10.1016/j.jacc.2019.03.010'));
  assert.equal(await x.getAttribute('.listrow[aria-current="true"]','data-id'),'P031');
  await x.click('#reset');
  await x.fill('#search','No match');assert.equal(await x.locator('button.listrow').count(),0);
  await x.fill('#search','https://doi.org/10.1007/s12017-021-08657-z');
  assert.equal(await x.locator('button.listrow').count(),1);
  await x.click('#case [data-id="X01"]');
  assert.equal(await x.inputValue('#filter'),'total');
  assert.equal(await x.getAttribute('button.subpair[aria-pressed=true]','data-id'),'X01');
  await x.goto(url+'?rule=2&pair=P032#cases');
  assert.equal(await x.getAttribute('button.method[aria-pressed=true]','data-method'),'1');
  assert.equal(await x.getAttribute('button.subpair[aria-pressed=true]','data-id'),'P032');
  await x.goto(url+'?rule=3&pair=X02#cases');
  assert.equal(await x.getAttribute('button.subpair[aria-pressed=true]','data-id'),'X02');
  assert.equal(await x.locator('#case .diagtable').count(),1);
  await x.goto(url+'?rule=13&pair=unlisted');
  assert.equal(await x.getAttribute('button.method[aria-pressed=true]','data-method'),'5');
  console.log('Table S19',lang,'6 rules, 10 membership patterns, 196 specified pairs, 17 misses, 6 extras, prompt totals, swap selection, deep links and 9 widths verified.');
 }
 assert.deepEqual(errors,[]);console.log('No external requests or JS errors');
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
