// Independent paragraph search in a browser DOM. Save only offsets and counts.
const {chromium}=require('playwright'),fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),{createHash}=require('node:crypto');
const [root,executablePath,rows]=process.argv.slice(2);
const read=f=>JSON.parse(fs.readFileSync(f,'utf8'));
const folder=path.join(__dirname,'..','examples'),dst=path.join(folder,'phrases','browser.json');
const pages=read(path.join(folder,'digest','observations.json')).pages;
const probes=JSON.parse(fs.readFileSync(0,'utf8'));
(async()=>{
 const b=await chromium.launch({executablePath});
 try{
  const p=await (await b.newContext({offline:true})).newPage();
  const observations=[];
  for(const q of probes){
   const doc=pages.find(x=>q.item_id.startsWith(x.page_id+'-'));
   const source=['','retry1','retry2'].map(f=>path.join(root,f,doc.file)).find(f=>fs.existsSync(f)&&createHash('sha256').update(fs.readFileSync(f)).digest('hex')===doc.sha256);
   const raw=new TextDecoder('utf-8',{fatal:true}).decode(fs.readFileSync(source));
   const record=await p.evaluate(({q,raw})=>{
    const tree=new DOMParser().parseFromString(raw,'text/html'),pars=[...tree.querySelectorAll('article div.post-content p')];
    const norm=a=>a.trim().replace(/\s+/gu,' ').toLowerCase().normalize('NFC');
    const id=a=>{let u;try{u=new URL(a.getAttribute('href'))}catch{return ''}return ['doi.org','dx.doi.org'].includes(u.hostname)?decodeURIComponent(u.pathname).slice(1).toLowerCase():''};
    const hits=[];
    for(let i=0;i<pars.length;i++){
     const p=pars[i];p.querySelectorAll('script,style,template,noscript').forEach(x=>x.remove());p.querySelectorAll('br').forEach(x=>x.replaceWith(' '));
     const sample=[...norm(p.textContent)];
     function offsets(what){
      const key=[...norm(what)],out=[];
      for(let j=0;j+key.length<=sample.length;j++){
       const inside=t=>!!t&&/[\p{L}\p{N}_]/u.test(t);
       if(!inside(sample[j-1])&&!inside(sample[j+key.length])&&sample.slice(j,j+key.length).join('')===key.join('')){out.push([j,j+key.length]);j+=key.length-1}
      }
      return out;
     }
     const before=offsets(q.before),after=offsets(q.after);
     if(before.length+after.length)hits.push({paragraph:i+1,linked:[...p.querySelectorAll('a[href]')].map(id).includes(q.article_doi),length:sample.length,before,after});
    }
    return{probe_id:q.probe_id,paragraphs:pars.length,hits};
   },{q,raw});
   observations.push(record);
  }
  const output={browser:b.version(),playwright:require("playwright/package.json").version,observations};
  if(!fs.existsSync(dst))fs.writeFileSync(dst,JSON.stringify(output,null,2)+'\n',{flag:"wx"});
  assert.deepEqual(observations,read(dst).observations);
  if(rows)fs.writeFileSync(rows,JSON.stringify(output,null,2)+'\n',{flag:"wx"});
  console.log('DOM probes',observations.length,'paragraphs with hits',observations.flatMap(x=>x.hits).length);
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
