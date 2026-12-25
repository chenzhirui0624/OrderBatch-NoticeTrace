// Optional interaction tests in a temporary browser context, without network.
const {chromium}=require("playwright"),assert=require("node:assert/strict"),path=require("node:path"),fs=require("node:fs");
const {pathToFileURL}=require("node:url");
const [base,executablePath,proof]=process.argv.slice(2);
const go=k=>pathToFileURL(path.join(base,k,"locate.html")).href;
(async()=>{
 const b=await chromium.launch({headless:true,executablePath});
 const errors=[];
 try{
  for(const width of [1270,375]){
   const c=await b.newContext({offline:true,acceptDownloads:true,viewport:{width,height:890}});
   const x=await c.newPage();
   x.setDefaultTimeout(5100);
   x.on("dialog",d=>d.accept());
   x.on("request",r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
   x.on("pageerror",e=>errors.push(e.message));
   const get=async id=>{
    const [d]=await Promise.all([x.waitForEvent("download"),x.click(id)]);
    return fs.readFileSync(await d.path());
   };
   const check=async()=>assert(await x.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   await x.goto(go("starter"));
   assert.equal(await x.locator("#list button").count(),5);
   await x.click("#next");await x.click("#choices button >> nth=0");
   const progress=await get("#save");
   assert.deepEqual(JSON.parse(progress).selected,["1|P01"]);
   const csv=await get("#export");
   assert(csv.toString().includes("DEMO1 / P01")&&!csv.toString().includes("mountain rivers"));
   if(proof&&width===1270)fs.writeFileSync(path.join(proof,"sample.csv"),csv);
   await x.click("#choices button >> nth=0");assert(await x.isDisabled("#export"));
   await x.setInputFiles("#file",{name:"ok.json",mimeType:"application/json",buffer:progress});
   await x.waitForFunction(()=>document.querySelector("#feedback").textContent.includes("restored"));
   assert(!await x.isDisabled("#export"));
   await x.selectOption("#filter","marked");assert.equal(await x.locator("#list button").count(),1);
   await x.click("#choices button >> nth=0");assert(await x.isHidden("#details"));
   await x.click("#reset");
   await x.fill("#query","Mountain streams");
   assert((await x.innerText("#explain")).includes("tied"));
   await x.click("#ov");await x.click("#lang");assert((await x.innerText("#explain")).includes("并列"));
   await check();await get("#save");
   await x.goto(go("locate")+"?view=notices&lang=zh");
   assert.equal(await x.locator("#list button").count(),23);
   await x.setInputFiles("#file",{name:"wrong.json",mimeType:"application/json",buffer:progress});
   await x.waitForFunction(()=>document.querySelector("#feedback").textContent.includes("不符"));
   assert((await x.innerText("#feedback")).includes("不符"));assert(await x.isDisabled("#export"));
   await x.click("#next");await x.click("#prev");
   await x.fill("#query","10.1111/j.1348-0421.2008.00083.x");
   assert((await x.innerText("#source")).includes("S043"));
   assert.equal(await x.locator("#choices .choice").first().getAttribute("data-pid"),"P003");
   await check();
   if(proof)await x.screenshot({path:path.join(proof,"loc"+width+".png")});
   await x.click("#lang");await x.click("#reset");
   await x.selectOption("#filter","different");assert(await x.locator("#list button").count()>1);
   await x.fill("#query","NO_SUCH_NEWS");assert(await x.isHidden("#details"));
   await x.goto(go("sections")+"?view=notices");
   assert.equal(await x.locator("#list button").count(),25);
   await x.click("#reset");await x.fill("#query","G015");
   await check();
   await x.click("#choices button >> nth=0");const d=await get("#export");
   if(proof&&width===1270)fs.writeFileSync(path.join(proof,"section.csv"),d);
   await get("#save");await c.close()
  }
  assert.deepEqual(errors,[]);console.log("Checked rendering, filters, tied ranks, CSV, progress and batch mismatch at 1270 and 375 pixels")
 } finally {
  await Promise.race([b.close(),new Promise((a,e)=>setTimeout(()=>b.isConnected()?e(Error("Browser still running")):a(),8000))])
 }
})().then(()=>process.exit(0)).catch(e=>{console.error(e);process.exit(1)});
