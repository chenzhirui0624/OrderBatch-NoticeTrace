// Optional visual checks on the local reports. No remote request is allowed.
const {chromium}=require('playwright'),fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url'),assert=require('node:assert/strict');
const [root,proof,executablePath]=process.argv.slice(2);
fs.mkdirSync(proof,{recursive:true});
(async()=>{
 const b=await chromium.launch({headless:true,executablePath});
 try{
  const c=await b.newContext({offline:true,viewport:{width:1200,height:806}});
  const p=await c.newPage(),errors=[];
  p.setDefaultTimeout(5300);p.on('pageerror',e=>errors.push(e.message));p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
  const go=rel=>p.goto(pathToFileURL(path.resolve(root,rel)).href);
  const snap=async k=>p.screenshot({path:path.join(proof,k+'.png'),fullPage:true});
  await go('pdf_74/link_map.html');
  assert.match(await p.innerText('#detail'),/M040\.pdf/);assert.match(await p.innerText('#detail'),/10.3389\/fphar.2021.804000/);
  assert.equal(await p.locator('figure svg rect').count(),2);
  assert.equal(await p.locator('#detail .pair a').last().getAttribute("href"),'https://doi.org/10.3389/fphar.2019.00079');
  await snap('pdf');await p.click('#lang');await snap('pdf-zh');
  await p.selectOption('#select','different');assert.equal(await p.locator('#list button').count(),1);
  await p.selectOption('#select','excluded');assert.equal(await p.locator('#list button').count(),6);
  await p.selectOption('#select','unobserved');assert.equal(await p.locator('figure svg rect').count(),1);
  await p.fill('#q','no such paper');assert.equal(await p.locator('#list button').count(),0);
  await p.fill('#q','');await p.selectOption('#select','active');await p.fill('#q','M040');
  for(const w of [340,375,768,866,1000]){
   await p.setViewportSize({width:w,height:780});
   if(w===375)await snap('pdf-mobile');
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  }
  await p.setViewportSize({width:1200,height:950});
  for(const [frame,key,phrase] of [['challenge','D057','Myofibre'],['repeated','M040','Riboflavin']]){
    await go(frame+'_xml/target_checks.html');await p.fill('#search',key);assert.equal(await p.locator('.compare-titles section').count(),2);
    assert.equal(await p.locator('[data-state=different]').count(),1);
    assert.match(await p.innerText('.compare-titles'),new RegExp(phrase));await snap(key);await p.click('#lang');await snap(key+'-zh');
    assert.match(await p.innerText('#detail'),/两处 DOI 不同/);
    await p.setViewportSize({width:375,height:790});assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));await p.setViewportSize({width:1200,height:950});
  }
  assert.deepEqual(errors,[]);
  console.log('PDF geometric evidence, cross-record title cues, Chinese, English, profile, search, filtering, responsive checks passed offline.');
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
