// Offline only. Usage: node dom_check.cjs manifest.json directory output.json [Chromium binary]
const {chromium}=require('playwright');
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const [manifest,folder,out,executablePath]=process.argv.slice(2);
const rows=JSON.parse(fs.readFileSync(manifest,'utf8')),digest=x=>crypto.createHash('sha256').update(x).digest('hex');
(async()=>{
 const b=await chromium.launch({headless:true,executablePath});
 try{
 const ctx=await b.newContext({offline:true,serviceWorkers:'block'});
 await ctx.route('**/*',r=>r.abort());
 const p=await ctx.newPage(), outcomes=[];
 for(const t of rows){
   assert(path.resolve(folder,t.file).startsWith(path.resolve(folder)+path.sep));
   const raw=t.sha256?fs.readFileSync(path.join(folder,t.file)):Buffer.alloc(0);
   if(t.sha256)assert.equal(digest(raw),t.sha256,t.file);
   const result=await p.evaluate(({t,raw})=>{
     if(t.status!==200)return {state:'not_200'};
     if(new URL(t.url).hostname==='linkinghub.elsevier.com')return {state:'redirect'};
     // DOMParser operates on an inert document. Never inject the document into the page.
     const d=new DOMParser().parseFromString(raw,'text/html');
     d.querySelectorAll('noscript,style,template,script').forEach(el=>el.remove());
     const url=(s,base=t.final||t.url)=>{try{const u=new URL(s,base);return ['http:','https:'].includes(u.protocol)?u:null}catch{return null}};
     const base=url(d.querySelector('base[href]')?.getAttribute('href')||t.final||t.url)?.href||t.final||t.url;
     const links=Array.from(d.querySelectorAll('a[href]')).filter(a=>a.getAttribute('href').trim()).map(a=>[url(a.getAttribute('href'),base),a.textContent.trim()]).filter(([u])=>u);
     const key=u=>u.host+u.pathname.replace(/\/+$/,'')+u.search;
     const resolver=u=>{if(!['doi.org','dx.doi.org'].includes(u.host))return '';try{return decodeURIComponent(u.pathname.slice(1)).trim().toLowerCase()}catch{return ''}};
     if(t.target){
       const hits=links.filter(([u])=>resolver(u)===t.target.toLowerCase()||key(u)===key(url(t.link)));
       return {state:'parsed',http_anchors:links.length,hit_count:hits.length,exact:[...new Set(hits.map(([u])=>u.href))].sort()};
     }
     if(t.key==='LS'){
       const a=Array.from(d.querySelectorAll('p')).map(p=>p.textContent.replace(/\s+/g,' '));
       const pick=r=>a.filter(s=>r.test(s)).length;
       const p=links.filter(([u])=>u.hostname.endsWith('sciencedirect.com')).map(([u])=>u.pathname.split('/').at(-1));
       return {state:'parsed',update:d.querySelector('time[datetime]')?.getAttribute('datetime'),editor_note:pick(/Editor's note.*Dec\. 15.*correction.*Oct\. 17, 2024/i),first_notice:p.filter(x=>x==='S004565352402811X').length,second_notice:p.filter(x=>x==='S0045653525004965').length,original:p.filter(x=>x==='S0045653524022173').length,ref_comparison:pick(/420,000.*42,000/),estimate:pick(/34,700 nanograms/),revised_estimate:pick(/\b(7900|7,900)\b/)};
     }
     // Do not supply an XML target for the new journal. Read the page's labelled link first.
     const labels=links.filter(([,txt])=>/^read original article$/i.test(txt)).map(([u])=>u.pathname.toLowerCase().match(/10\.3389\/[a-z]+\.\d{4}\.\d+/)?.[0]).filter(Boolean);
     const destinations=links.map(([u])=>resolver(u)).filter(x=>x.startsWith('10.3389/'));
     const headers=Array.from(d.querySelectorAll('h2.ArticleLayoutHeader__info__title')).map(el=>el.textContent.trim().replace(/\s+article$/i,'').toLowerCase());
     const badges=Array.from(d.querySelectorAll('p.Alert__message')).map(el=>el.textContent.trim().toLowerCase()).filter(v=>/^this article is a(n)? /.test(v));
     const dois=Array.from(d.querySelectorAll('meta[name="citation_doi"]')).map(e=>e.content.trim().toLowerCase());
     return {state:'parsed',identity:[...new Set(dois)],headers:[...new Set(headers)].sort(),badges:[...new Set(badges)].sort(),original_link:[...new Set(labels)].sort(),other_resolvers:[...new Set(destinations.filter(d=>!dois.includes(d)))].sort(),also_resolver:labels.filter(v=>destinations.includes(v)).length};
   },{t,raw:raw.toString('utf8')});
   outcomes.push({key:t.key,sha256:t.sha256,...result});
 }
 const report={engine:b.version(),playwright:require('playwright/package.json').version,rows:outcomes};
 fs.writeFileSync(out,JSON.stringify(report,null,2)+'\n');
 console.log(out,report.engine,report.playwright,outcomes.length,outcomes.filter(r=>r.state==='parsed').length);
 }finally{await b.close()}
})().then(()=>process.exit(0)).catch(e=>{console.error(e);process.exit(1)});
