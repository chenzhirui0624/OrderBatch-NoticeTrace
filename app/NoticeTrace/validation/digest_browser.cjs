// Re-extract article links in an isolated DOM. Do not execute any remote scripts or render assets.
const {chromium}=require("playwright"),fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict"),{createHash}=require("node:crypto");
const [root,executablePath]=process.argv.slice(2);
const folder=path.join(__dirname,'..','examples','digest');
const book=JSON.parse(fs.readFileSync(path.join(folder,'ledger.json'),'utf8'));
const hash=v=>createHash('sha256').update(v).digest('hex');
(async()=>{
 const b=await chromium.launch({headless:true,executablePath});
 try{
  const c=await b.newContext({offline:true}),p=await c.newPage();
  const rows=[];
  for(const {id,receipts}of book){
   const last=receipts.at(-1);
   if(last.status!==200){rows.push({id,unavailable:true});continue}
   const src=fs.readFileSync(path.join(root,receipts.length>1?'retry'+(receipts.length-1):'',hash(last.url)+'.raw'));
   assert.equal(hash(src),last.sha256);
   const raw=new TextDecoder('utf-8',{fatal:true}).decode(src);
   const obs=await p.evaluate(text=>{
    const doc=new DOMParser().parseFromString(text,"text/html"),css=selector=>[...doc.querySelectorAll(selector)];
    const fields=n=>css('meta[property="'+n+'"]').map(el=>el.content.trim());
    const links=css('article div.post-content a[href]').map(a=>a.getAttribute('href').trim()).filter(h=>/^https?:\/\/(?:dx\.)?doi\.org\//i.test(h));
    return {articles:css("article").length,regions:css("article div.post-content").length,dates:fields('article:published_time'),urls:fields("og:url"),links};
   },raw);
   rows.push({id,sha256:last.sha256,...obs});
  }
  const data={browser:b.version(),playwright:require("playwright/package.json").version,rows};
  const out=path.join(folder,'browser.json');
  if(!fs.existsSync(out))fs.writeFileSync(out,JSON.stringify(data,null,2)+'\n',{flag:"wx"});
  assert.deepEqual(rows,JSON.parse(fs.readFileSync(out,"utf8")).rows);
  console.log(rows.length,'pages processed independently');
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
