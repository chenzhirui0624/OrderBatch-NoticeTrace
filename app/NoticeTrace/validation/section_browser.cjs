// Optional third-party checks on local files. No network, no execution of page scripts.
const {chromium}=require("playwright"),fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict"),{createHash}=require("node:crypto");
const [root,executablePath,target]=process.argv.slice(2);
const folder=path.join(__dirname,"..","examples");
const read=name=>JSON.parse(fs.readFileSync(path.join(folder,"digest",name),"utf8"));
const ledger=read("ledger.json");
const first=read("browser.json").rows;
const hash=v=>createHash("sha256").update(v).digest("hex");
(async()=>{
 const b=await chromium.launch({headless:true,executablePath});
 try{
  const context=await b.newContext({offline:true,serviceWorkers:"block"});
  const p=await context.newPage();
  await p.route("**/*",r=>r.abort());
  const rows=[];
  for(const {id,receipts}of ledger){
   const last=receipts.at(-1);
   const src=fs.readFileSync(path.join(root,receipts.length>1?'retry'+(receipts.length-1):'',hash(last.url)+'.raw'));
   assert.equal(hash(src),last.sha256);
   const raw=new TextDecoder('utf-8',{fatal:true}).decode(src);
   const doc=await p.evaluate(input=>{
    const d=new DOMParser().parseFromString(input,"text/html");
    const areas=d.querySelectorAll("article div.post-content");
    if(areas.length!==1) throw Error("Unexpected content region");
    const positions=[],links=[],units=[];
    const resolver=h=>/^https?:\/\/(?:dx\.)?doi\.org\//i.test(h.trim());
    function visible(el,mask){
      const iter=d.createTreeWalker(el,NodeFilter.SHOW_TEXT);
      const chunks=[];
      while(iter.nextNode()){
       const n=iter.currentNode;
       if(!n.parentElement.closest(mask?"a,script,style,noscript,template":"script,style,noscript,template")) chunks.push(n.textContent);
      }
      return chunks.join(" ").trim().replace(/\s+/gu," ");
    }
    const headings=["h2","h3","h4","h5"].map(x=>x+".wp-block-heading").join(",");
    for(const el of areas[0].querySelectorAll(headings+",a[href],p")){
     if(el.matches(headings)) units.push({masked:[],full:[visible(el,false)],removed:0});
     else if(el.matches("a")){
       const h=el.getAttribute("href").trim();
       if(resolver(h)){positions.push(units.length);links.push(h)}
     }else if(units.length){
       const block=units.at(-1),text=visible(el,false);
       block.full.push(text);
       if([...el.querySelectorAll("a[href]")].some(x=>resolver(x.getAttribute("href")))
          ||/10\.\d{4,9}\//.test(text)||/^journal\s+reference/i.test(text)) block.removed++;
       else block.masked.push(visible(el,true));
     }
    }
    return {positions,links,units}
   },raw);
   assert.deepEqual(doc.links,first.find(r=>r.id===id).links);
   const checksum=x=>hash(x.join(" ").trim().replace(/\s+/gu," "));
   rows.push({story_id:id,source_sha256:last.sha256,positions:doc.positions,blocks:doc.units.map(u=>({masked:checksum(u.masked),full:checksum(u.full),removed:u.removed,kept:u.masked.length}))});
  }
  const result={browser:b.version(),playwright:require("playwright/package.json").version,rows};
  if(target)fs.writeFileSync(target,JSON.stringify(result,null,2)+"\n",{flag:"wx"});
  else assert.deepEqual(rows,JSON.parse(fs.readFileSync(path.join(folder,"sections","browser.json"),"utf8")).rows);
  console.log("Checked",rows.length,"pages and",rows.reduce((n,r)=>n+r.blocks.length,0),"sections")
 }finally{
  await Promise.race([b.close(),new Promise((a,e)=>setTimeout(()=>b.isConnected()?e(Error("Browser still open")):a(),8000))])
 }
})().then(()=>process.exit(0)).catch(e=>{console.error(e);process.exit(1)})
