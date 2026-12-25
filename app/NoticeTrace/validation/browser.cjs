// Optional headless test of a generated English desk workbook. Pass a free output folder.
// Usage: node validation/browser.cjs PATH_TO_DESK_HTML DIRECTORY [BROWSER_BINARY]
const {chromium}=require('playwright'), assert=require('node:assert/strict'), path=require('node:path'), fs=require('node:fs');
const {pathToFileURL}=require('node:url');
const [target,directory,binary]=process.argv.slice(2);
const save=name=>path.join(directory,name);
(async()=>{
  fs.mkdirSync(directory,{recursive:true});
  const b=await chromium.launch({...(binary ? {executablePath:binary} : {}),headless:true});
  try {
    const errors=[],external=[];
    console.log("Chromium",b.version());
    for(const scale of [1,4]){
      const p=await b.newPage({viewport:{width:898,height:850},deviceScaleFactor:scale});
      p.on("pageerror",e=>errors.push(e.message));
      p.on("request",r=>{if(/^https?:/i.test(r.url()))external.push(r.url())});
      await p.goto(pathToFileURL(path.resolve(target)).href);
      await p.evaluate(()=>document.fonts.ready);
      const card=p.locator('article[data-ref="D02"]');
      assert.equal(await p.locator("article").count(),3);
      assert((await card.innerText()).includes("32 days"));
      assert((await card.innerText()).includes("2025-05-28"));
      assert((await card.innerText()).includes("2025-06-10"));
      await card.screenshot({path:save(scale===4?'Figure_2.png':'editorial.png')});
      if(scale===4){await p.close();continue}
      await p.click('#language');
      assert.equal(await p.locator('html').getAttribute('lang'),'zh');
      await p.fill('#find','eLife.75345');
      assert.equal(await p.locator("article:visible").count(),1);
      await p.fill('#find','pclm');
      assert.equal(await p.locator("article:visible").count(),2);
      await p.fill('#find','');
      await card.locator('select').selectOption('request');
      const memo='=1+2 核对 "原文",\nDOI';
      await card.locator('textarea').fill(memo);
      assert.match(await p.locator('#progress').innerText(),/1 \/ 3/);
      await p.selectOption('#filter','request');
      assert.equal(await p.locator('article:visible').count(),1);
      for(const w of [1024,768,705,390,320]){
        await p.setViewportSize({width:w,height:820});
        const dim=await p.evaluate(()=>document.documentElement.scrollWidth);
        assert.equal(dim,w,'overflow at '+w);
        if(w===390){await card.scrollIntoViewIfNeeded();await p.screenshot({path:save('phone.png')})}
      }
      for(const [button,file] of [['#save','state.json'],['#export','decisions.csv']]){
        const [dl]=await Promise.all([p.waitForEvent('download'),p.click(button)]);
        await dl.saveAs(save(file));
      }
      const data=JSON.parse(fs.readFileSync(save('state.json'),'utf8'));
      assert.equal(data.rows.length,3);assert.equal(data.rows[1].note,memo);
      const csv=fs.readFileSync(save('decisions.csv'),'utf8');
      assert(csv.includes('"\'=1+2'));assert(csv.includes("D03"));assert(csv.includes('""原文""'));
      await p.reload();assert.equal(await card.locator('textarea').inputValue(),'');
      await p.setInputFiles('#file',save('state.json'));
      await p.waitForFunction(()=>document.querySelector('#msg').textContent.includes("Restored"));
      assert.equal(await card.locator('select').inputValue(),'request');
      assert.equal(await card.locator('textarea').inputValue(),memo);
      for(const bad of [{...data,identity:'different'},{...data,rows:[...data.rows].reverse()}]){
        fs.writeFileSync(save('bad.json'),JSON.stringify(bad));
        await p.setInputFiles('#file',save('bad.json'));
        await p.waitForFunction(()=>document.querySelector('#msg').textContent.includes("Invalid")&&!document.querySelector("#file").files.length);
        assert.equal(await card.locator('textarea').inputValue(),memo);
      }
      await p.close();
    }
    assert.deepEqual(errors,[]);assert.deepEqual(external,[]);
    console.log("Local saves, CSV, reload, mismatch handling, narrow layouts and network silence OK");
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
