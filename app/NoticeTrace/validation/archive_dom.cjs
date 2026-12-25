// Offline second pass with the Chromium HTML parser. See docs/history.md.
// node validation/archive_dom.cjs results/history/history.json decoded output.json [browser]
const {chromium}=require('playwright');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const [input,folder,out,executablePath]=process.argv.slice(2),study=JSON.parse(fs.readFileSync(input,'utf8'));
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath});
 try{
  const context=await browser.newContext({offline:true,serviceWorkers:'block'});await context.route('**/*',r=>r.abort());
  const page=await context.newPage(),rows=[];
  for(const current of study.captures){
   if(!/^[A-Za-z0-9][A-Za-z0-9_.-]*$/.test(current.file))throw Error('Bad capture file');
   const raw=fs.readFileSync(path.join(folder,current.file));
   assert.equal(crypto.createHash('sha256').update(raw).digest('hex'),current.sha256);
   const data=await page.evaluate(({raw,current,probes})=>{
    const doc=new DOMParser().parseFromString(raw,'text/html');
    for(const tag of doc.querySelectorAll('script,style,noscript,template'))tag.remove();
    const paragraphs=[...doc.querySelectorAll('p')].map(p=>p.textContent.replace(/\s+/g,' ').trim());
    const base=doc.querySelector('base[href]')?.getAttribute('href')||current.page_url;
    const links=[...doc.querySelectorAll('a[href]')].map(a=>{try{return new URL(a.getAttribute('href'),base).href}catch{return ''}});
    const counts={};
    for(const p of probes){
     if(p.kind==='number'){
        // A lexical scanner for grouped numbers, independent of the Python lookarounds.
        counts[p.probe_id]=paragraphs.flatMap(t=>t.match(/\d+(?:,\d{3})*(?:\.\d+)?/g)||[]).filter(s=>s===p.value).length;
     }else if(p.kind==='phrase'){
        counts[p.probe_id]=paragraphs.reduce((s,t)=>s+t.toLowerCase().split(p.value.toLowerCase()).length-1,0)
     }else counts[p.probe_id]=links.filter(k=>k===p.value).length;
    }
    return {capture_id:current.capture_id,sha256:current.sha256,displayed:doc.querySelector('time[datetime]')?.getAttribute('datetime')||'',canonical:doc.querySelector('link[rel="canonical"]')?.getAttribute('href')||'',counts};
   },{raw:raw.toString('utf8'),current,probes:study.probes});
   const obs=Object.fromEntries(study.counts.filter(r=>r.capture_id===current.capture_id).map(r=>[r.probe_id,+r.count]));
   assert.deepEqual(data.counts,obs,current.capture_id);rows.push(data);
  }
  const result={engine:browser.version(),playwright:require('playwright/package.json').version,rows};
  fs.writeFileSync(out,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
  console.log('Agreed on',study.counts.length,'observations from',rows.length,'copies',Array.from(new Set(rows.map(r=>r.displayed))),new Set(rows.map(r=>r.canonical)).size);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
