"""Server-free entry form. No story or DOI is sent to a service."""

from .interface import present

FORM = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>NoticeTrace · Case builder</title>
<meta name="referrer" content="no-referrer"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline'; script-src 'unsafe-inline';frame-src 'self' about:;base-uri 'none';form-action 'none'">
<style>
:root{color-scheme:light;--ink:#142f47;--muted:#476278;--teal:#056760;--brand:#1e4d77;--line:#bccedb}
*{box-sizing:border-box}body{margin:0;background:#f3f6f8;color:var(--ink);font:16px/1.48 Arial,"PingFang SC","Microsoft YaHei",sans-serif}
main{width:min(1140px,94%);margin:auto auto 46px}header,.flex,.tools,.hint{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px}
header{padding:16px 0 12px;border-bottom:2px solid var(--ink)}
.brand{font-size:23px;letter-spacing:-.8px;font-weight:bold;display:inline-flex;align-items:center;gap:9px}
.brand svg{width:30px;height:27px}.subtle{font-size:16px;color:var(--muted)}.tools{justify-content:flex-start;gap:7px}h1,h2,h3,p{margin:0}h1{font-size:26px;letter-spacing:-.3px;margin:20px 0 3px}h2{font-size:19px;line-height:1.5}h2 b{display:inline-grid;place-items:center;background:#193d5d;color:white;width:25px;height:25px;font-size:16px;margin-right:10px}
h3{font-size:16px;color:var(--teal)}p{color:var(--muted)}small,label,button,summary{font-size:15px}small{color:var(--muted)}
button,input{background:#fff;border:1px solid #96b0c3;color:var(--ink);border-radius:4px;padding:7px 11px;font:inherit;max-width:100%;min-width:0}
input{width:100%;display:block;line-height:1.45;margin-top:4px;font-variant-numeric:tabular-nums}button,summary{cursor:pointer;font-size:15px}
button:hover{background:#e8f3f8}button.active{background:var(--brand);color:white;border-color:var(--brand);font-weight:bold}button.active:hover{background:#123b63}
input:focus-visible,button:focus-visible,summary:focus-visible{outline:3px solid #ad5015;outline-offset:2px}
input[aria-invalid=true]{border:2px solid #a2370c}button.remove{border-color:transparent;color:#893614;font-size:14px;padding:6px}
section{margin-top:16px;border:1px solid #cbd9e3;background:#fff;padding:17px 22px 20px;border-radius:5px;min-width:0}
section>p{font-size:15px;margin:5px 0}div.rows{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));align-items:end;gap:10px 14px;margin:12px 0 0}
fieldset{padding:13px 0 0;margin:12px 0 0;border:0;border-top:1px solid var(--line);min-width:0}fieldset:first-of-type{margin-top:10px}
label{color:#223f58;grid-column:span var(--n,3);font-weight:600}label small{font-weight:400;margin-left:5px}label input{font-weight:400;color:#112638}
.rowdel{grid-column:span 1;min-width:0;padding:8px 0;justify-self:center}button.small{font-size:14px;padding:5px 10px}
.note{padding:12px 14px;margin-top:12px;background:#e6f1f1;color:#174b49;font-size:15px;border-left:4px solid var(--teal)}.shares{margin-top:12px}
#status{color:#8d3d0d;font-size:15px;font-weight:bold;overflow-wrap:anywhere;padding-top:6px}#status:empty{display:none}#preview{width:100%;height:725px;background:white;border:1px solid var(--line);margin-top:12px}
details{padding:10px 0;margin:5px 0}details p{margin:10px 0;font-size:15px}summary{color:var(--brand);font-weight:bold}
code{overflow-wrap:anywhere}pre{white-space:pre-wrap;font:14px/1.5 Consolas,monospace;padding:10px 14px;background:#e4edf3;overflow-wrap:anywhere}
[hidden]{display:none!important}footer{margin:18px 0}.foot{margin:16px 0 6px}
@media(max-width:800px){section{padding:13px}div.rows{grid-template-columns:repeat(2,minmax(0,1fr));gap:9px}label{grid-column:span 1}label.wide{grid-column:span 2}button.rowdel{justify-self:end}button{padding:7px 8px}main{width:96%}}
@media(max-width:470px){.flex{gap:6px}h1{font-size:23px}h2{font-size:17px}label{font-size:14px}.tools{gap:6px}.subtle{font-size:15px}.brand{font-size:21px}}
</style></head>
<body><main>
<header><div class="tools"><span class="brand">NoticeTrace</span><span class="subtle" id="tool"></span></div>
<div class="tools"><button id="lang"></button><button id="new"></button><button id="sample"></button><button id="load"></button><input hidden id="file" type="file" accept=".json,application/json"><button id="save"></button></div></header>
<div id="status" role="alert"></div><div id="body"></div>
<div id="review" hidden><div class="flex foot"><button id="edit"></button><button id="download" class="active"></button></div><p class="note" id="warn"></p>
<iframe id="preview" sandbox="allow-scripts allow-downloads allow-popups allow-popups-to-escape-sandbox" title="Passage comparison"></iframe></div>
<noscript>Enable JavaScript to use this local worksheet.</noscript>
</main><script type="application/json" id="plan">%%PLAN%%</script>
<script>
'use strict';
const plan=JSON.parse(document.getElementById('plan').textContent),$=k=>document.getElementById(k),set=(k,t)=>$(k).textContent=t;
let zh=document.documentElement.lang==='zh',dirty=false,html='',version=0,originalDraft=null;
const tr=(a,b)=>zh?b:a,esc=x=>String(x).replace(/[<>&"']/g,r=>'&#'+r.charCodeAt(0)+';');
const basis=()=>({format:plan.version,story:blank(0),passages:[blank(1)],notices:[notice()]});
const blank=i=>Object.fromEntries(plan.keys[i].map(k=>[k,''])),notice=()=>({...blank(2),values:[blank(3)]});
let model=basis();
const text={
 article_doi:['Article DOI','论文 DOI','10.…'],outlet:['Publication','报道媒体',''],published:['First published','报道首发日'],edition:['Date compared','本次比较的报道日期'],
 item_url:['Story URL','报道网址','https://…'],locator:['Passage or location','报道位置或表述',''],quantity:['Quantity key','指标名',''],value:['Reported value','报道值',''],unit:['Unit','单位',''],
 notice_doi:['Notice DOI','公告 DOI','10.…'],notice_date:['Notice date','公告发布日期'],event_date:['Paper revised','论文修订日'],source_url:['Evidence URL','公告证据网址','https://…'],change_note:['What changed','更改内容',''],
 before:['Before','更正前'],after:['After','更正后']
};
const required=new Set(['outlet','article_doi','locator','quantity','value','unit','before','after','notice_doi']),dates=['published','edition','notice_date','event_date'],numbers=['value','before','after'];
const label=k=>text[k][zh?1:0];
function field(k,size,path){
 const a=path.split('.').reduce((obj,key)=>obj[key],model),opt=required.has(k)?'':'<small>'+tr('optional','选填')+'</small>';
 return `<label style="--n:${size}" class="${size>3?'wide':''}">${label(k)}${opt}<input data-path="${path}.${k}" type="${dates.includes(k)?'date':'text'}" autocomplete="off" value="${esc(a[k])}" placeholder="${esc(text[k][2]||'')}" maxlength="${numbers.includes(k)?100:2000}" ${required.has(k)?'required':''}></label>`
}
const row=(path,entries,tail='')=>'<div class="rows">'+entries.map(([k,n])=>field(k,n,path)).join('')+tail+'</div>';
const del=(path,title)=>`<button class="remove rowdel" data-remove="${path}" aria-label="${esc(title)}" title="${esc(title)}">${tr('Remove','移除')}</button>`;
const draw=()=>{
 document.documentElement.lang=zh?'zh':'en';
 set('lang',tr('中文','English'));set('tool',tr('Case builder','核查资料录入'));
 set('new',tr('Clear','清空'));set('sample',tr('Open example','载入实例'));$('sample').hidden=!plan.sample;
 set('load',tr('Open JSON','打开 JSON'));set('save',tr('Save draft','保存录入'));
 set('edit',tr('← Back to inputs','← 返回修改'));set('download',tr('Download worksheet','下载核查页'));
 set('warn',tr('Local transcription only. No index lookup. Save review notes inside the worksheet before leaving. Editing the inputs creates a new review.','仅比较本次录入的资料，未查询数据库。离开前在下方核查页另存批注，更改输入后会生成新一轮核查。'));
 $('body').innerHTML=`<div class="flex"><h1>${tr('Check a story against its sources','核对一篇报道引用的数字')}</h1><button class="active" data-show>${tr('Review entries →','查看对照 →')}</button></div>
 <p>${tr('Use one article per file. Nothing is sent to a service. Opening an external link will visit that site.','每份文件对应一篇研究论文。录入资料留在本机，点击外部链接时才会访问相应网站。')}</p>
 <section><div class="flex"><h2><b>1</b>${tr('Story and research paper','报道和引用的论文')}</h2>
 <button class="small" data-use>${tr('Compare at first publication','以首发日作为比较日期')}</button></div>
 ${row('story',[['outlet',4],['article_doi',8],['item_url',6],['published',3],['edition',3]])}</section>
 <section><div class="flex"><h2><b>2</b>${tr('Reported passages','报道中的表述')}　<small>${model.passages.length}</small></h2>
 <button data-plus="passages">${tr('+ Passage','＋ 增加表述')}</button></div>
 <p>${tr('Give each quantity a short key. Repeat the same key and unit below. Enter plain decimals without commas.','给每个指标取一个简短名称，在公告中沿用同名和单位。数字只填十进制数，不加千位分隔符。')}</p>
 ${model.passages.map((r,i)=>row('passages.'+i,[['locator',4],['quantity',3],['value',2],['unit',2]],model.passages.length>1?del('passages.'+i,tr('Remove passage','移除表述')+(i+1)):'')).join('')}</section>
 <section><div class="flex"><h2><b>3</b>${tr('Correction notices','更正公告')}　<small>${model.notices.length}</small></h2>
 <button data-plus="notices">${tr('+ Notice','＋ 增加公告')}</button></div>
 <p>${tr('List each notice once. Remove its value rows if the change cannot be quantified. Use the publisher’s dates when available.','每份公告只录入一次。没有可核对的数字时可移除该公告下的数值行。日期按出版方记录填写，无法确认可留空。')}</p>
 ${model.notices.map((n,i)=>{const path='notices.'+i;return `<fieldset><div class="flex"><h3>${tr('Notice ','公告 ')}${String(i+1).padStart(2,'0')}</h3>
 <div class="tools"><button class="small" data-plus="${path}.values">${tr('+ Quantity','＋ 增加指标')}</button>${model.notices.length>1?del(path,tr('Remove notice','移除公告')+(i+1)):''}</div></div>
 ${row(path,[['notice_doi',6],['notice_date',3],['event_date',3],['source_url',6],['change_note',6]])}
 ${n.values.map((r,j)=>row(path+'.values.'+j,[['quantity',4],['before',3],['after',2],['unit',2]],del(path+'.values.'+j,tr('Remove quantity','移除指标')+(j+1)))).join('')}</fieldset>`}).join('')}</section>
 <div class="flex foot"><p>${tr('Values are compared as entered. Units are never converted.','按录入的数值逐项比较，不自动换算单位。')}</p><button data-show class="active">${tr('Review entries →','查看对照 →')}</button></div>
 <details><summary>${tr('Save, reopen or check the indexes','保存、重开与数据库核查')}</summary>
 <p>${tr('Save the draft JSON, even if unfinished. Review entries opens an offline matrix. Save its HTML and any decisions separately. Reopen the JSON here to revise source values.','“保存录入”下载 JSON 草稿，未填完也可以保存。查看对照后可下载独立的 HTML 核查页。判断和备注在核查页内另存。修改原始资料时请在本页重新打开草稿。')}</p>
 <p>${tr('For an optional comparison with the indexes, use the Python program. Only follow needs a network connection. It sends article and notice identifiers.','如需与数据库对照，可用 Python 程序运行以下命令。其中只有 follow 需要联网，会发送文献标识符。')}</p>
 <pre>noticetrace inputs entry.json --out input
noticetrace follow input/origins.txt --cache cache --out sources.json
noticetrace trace sources.json input/items.csv input/values.csv --events input/events.csv --out checked</pre>
 <p>${tr('The browser accepts up to 100 rows per list, printable ASCII DOIs and optional HTTP(S) links. Use the original CSV workflow for larger batches.','网页按每组最多 100 行设计，支持可打印的 ASCII 格式 DOI 和可选的 HTTP(S) 来源。更大批次可使用原有 CSV 流程。')}</p></details>`
};

const fail=(s,path='')=>{if(path){const a=document.querySelector('[data-path="'+path+'"]');if(a){a.setAttribute('aria-invalid','true');a.focus()}}throw Error(s)};
const cleanDOI=v=>{try{if(/^https?:\/\/(?:dx\.)?doi\.org\//i.test(v))v=decodeURIComponent(new URL(v).pathname.slice(1));return v.replace(/^(?:info:doi\/|doi:\s*)/i,'').toLowerCase()}catch{return ''}};
const sameKeys=(o,ks)=>o&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).length===ks.length&&ks.every(k=>Object.hasOwn(o,k));
const fits=(k,v)=>{
 if(!v)return !required.has(k);
 if(numbers.includes(k))return v.length<=100&&/^-?[0-9]+(?:\.[0-9]+)?$/.test(v);
 if(/^[=@+-]/.test(v))return false;
 if(dates.includes(k))return /^\d{4}-\d{2}-\d{2}$/.test(v)&&!v.startsWith('0000')&&Number.isFinite(Date.parse(v))&&new Date(v).toISOString().slice(0,10)===v;
 if(k.endsWith('doi'))return /^10\.[0-9]{4,9}\/[!-~]+$/.test(v)&&!v.split('/').some(t=>t==='.'||t==='..')&&!/["\\]/.test(v);
 if(k.endsWith('url')){try{const u=new URL(v);return /^https?:\/\/[^/]/i.test(v)&&!u.username&&!u.password&&!!u.hostname&&!/[\s\\]/.test(v)&&!v.split('/')[2].includes('@')}catch{return false}}
 return true;
};
function check(doc,full){
 const bad=tr('Wrong draft structure or version.','草稿格式或版本不符。'),checkRows=(a,opt=false)=>{if(!Array.isArray(a)||!opt&&!a.length||a.length>100)fail(bad)};
 const keys=(r,i,path)=>{
  if(!sameKeys(r,[...plan.keys[i],...(i===2?['values']:[])]))fail(bad);
  for(const k of plan.keys[i]){
   const v=r[k];if(typeof v!=='string'||v.length>2000||/[\x00-\x1f\u007f]/.test(v))fail(bad);
   if(full){
     r[k]=k.endsWith('doi')?cleanDOI(v.trim()):v.trim();
     if(!fits(k,r[k]))fail(tr('Check the field “','请检查“')+label(k)+tr('”. Use a valid value or clear optional fields.','”。选填项不确定可留空。'),path+'.'+k)
   }else if(dates.includes(k)&&v&&!fits(k,v))fail(bad);
  }
 };
 if(!sameKeys(doc,['format','story','passages','notices'])||doc.format!==plan.version)fail(bad);
 keys(doc.story,0,'story');
 if(full&&doc.story.edition&&doc.story.edition<doc.story.published)fail(tr('Comparison date precedes first publication.','比较日期早于报道首发日。'),'story.edition');
 checkRows(doc.passages);checkRows(doc.notices);
 doc.passages.forEach((r,i)=>keys(r,1,'passages.'+i));
 const seen=new Set([doc.story.article_doi]);
 doc.notices.forEach((r,i)=>{
  const path='notices.'+i;keys(r,2,path);checkRows(r.values,true);
  if(full&&seen.has(r.notice_doi))fail(tr('Repeated notice or self-link.','公告 DOI 重复或与论文 DOI 相同。'),path+'.notice_doi');seen.add(r.notice_doi);
  const quantities=new Set();
  r.values.forEach((q,j)=>{const v=path+'.values.'+j;keys(q,3,v);if(full&&quantities.has(q.quantity))fail(tr('Use a different key for each quantity within one notice.','同一公告内不能重复使用一个指标名。'),v+'.quantity');quantities.add(q.quantity)})
 });
 return doc
}
const day=v=>Date.parse(v+'T00:00:00Z')/86400000;
function decimal(s){
 let [a,b='']=s.replace(/^-/,'').split('.');a=a.replace(/^0+(?=\d)/,'');b=b.replace(/0+$/,'');
 return (s.startsWith('-')&&(a!=='0'||b)?'-':'')+a+(b?'.'+b:'')
}
function join(d){
 const out=[],s=d.story;
 for(const [i,p]of d.passages.entries())for(const n of d.notices){
    const q=n.values.find(u=>u.quantity===p.quantity);
    let match=n.values.length?'other_quantity':'unassessed';
    if(q){
      const prior=decimal(p.value)===decimal(q.before),revised=decimal(p.value)===decimal(q.after);
      match=p.unit!==q.unit?'unit_mismatch':prior?(revised?'stable':'prior'):(revised?'revised':'other_value');
    }
    const lag=s.edition&&n.notice_date?day(s.edition)-day(n.notice_date):null;
    out.push({...s,...p,item_id:'P'+String(i+1).padStart(2,'0'),notice_doi:n.notice_doi,route:'',evidence:'local',publisher_date:n.notice_date,med_date:'',event_date:n.event_date,date_state:n.notice_date?'supplied':'unknown',change_note:n.change_note,source_url:n.source_url,review_flags:'',lookup_notes:'',other_types:'',notice_unit:q?.unit||'',before:q?.before||'',after:q?.after||'',match,edition_minus_notice_days:lag===null?'':String(lag),timing:lag===null?'unknown':lag<0?'later_notice':lag>0?'earlier_notice':'same_day'})
 }
 const totals=new Map(),key=(r,m)=>JSON.stringify([r.notice_doi,r.quantity,r.unit,m]);
 for(const r of out){const k=key(r,r.match);totals.set(k,(totals.get(k)||0)+1)}
 for(const r of out){
    const alt=r.match==='prior'?'revised':r.match==='revised'?'prior':'';
    r.companion_count=alt&&s.item_url?String(totals.get(key(r,alt))||0):'';
 }
 return out
}
function download(name,content,kind){
 const u=URL.createObjectURL(new Blob([content],{type:kind})),a=document.createElement('a');a.href=u;a.download=name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),5000)
}
function back(){version++;$('body').hidden=false;$('review').hidden=true;window.scrollTo(0,0)}
function replace(v){
 if(dirty&&!confirm(tr('Replace the entries currently on screen?','确认替换目前录入的资料吗？')))return;
 model=structuredClone(v);html='';originalDraft=null;dirty=false;back();$('preview').removeAttribute('srcdoc');set('status','');draw()
}
async function preview(){
 const now=++version;
 for(const inp of document.querySelectorAll('[data-path]')){inp.removeAttribute('aria-invalid');if(inp.validity.badInput)fail(tr('Check the date.','请填写完整日期。'),inp.dataset.path)}
 const r=check(structuredClone(model),true),content=JSON.stringify(r);
 if(originalDraft!==content||!html){
  if(originalDraft&&!confirm(tr('Inputs changed. A new worksheet will replace the old one. Save any review notes first. Continue?','输入已改变。新核查页将取代旧核查页，请确认已另存旧批注。继续吗？')))return;
  const rows=join(r),id=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode('NoticeTrace-local-1\n'+JSON.stringify(rows)))),c=>c.toString(16).padStart(2,'0')).join('');
  if(now!==version)return;
  const payload=JSON.stringify({rows,id}).replaceAll('<','\\u003c').replaceAll('>','\\u003e').replaceAll('&','\\u0026');
  html=plan.template.replace('%%DATA%%',()=>payload).replace('<html lang="en">',zh?'<html lang="zh">':'<html lang="en">');
  originalDraft=content;$('preview').srcdoc=html;
 }
 $('body').hidden=true;$('review').hidden=false;window.scrollTo(0,0)
}
function alertUser(e){set('status',e.message);$('status').scrollIntoView({block:'center'})}
$('body').oninput=e=>{
 const el=e.target,k=el.dataset.path;if(!k)return;
 const keys=k.split('.'),field=keys.pop();keys.reduce((d,a)=>d[a],model)[field]=el.value;
 version++;dirty=true;el.removeAttribute('aria-invalid');set('status','')
};
$('body').onclick=async e=>{
 const b=e.target.closest('button');if(!b)return;
 try{
  set('status','');
  if(b.hasAttribute('data-show'))return await preview();
  if(b.hasAttribute('data-use')){
    if(!model.story.published)return fail(tr('Enter the publication date first.','请先填写报道首发日。'),'story.published');
    model.story.edition=model.story.published
  }
  if(b.dataset.plus){
    const path=b.dataset.plus,a=path.split('.').reduce((t,k)=>t[k],model);if(a.length>=100)return fail(tr('The limit is 100 rows per list.','每组最多 100 行。'));
    a.push(path==='passages'?blank(1):path==='notices'?notice():blank(3));
  }
  if(b.dataset.remove){
    const p=b.dataset.remove.split('.'),i=Number(p.pop()),a=p.reduce((t,k)=>t[k],model);
    if(Object.values(a[i]).some(v=>v?.length)&&!confirm(tr('Remove this row and its contents?','确认移除该行及其内容吗？')))return;
    a.splice(i,1)
  }
  version++;dirty=true;draw();
  if(b.dataset.plus){const path=b.dataset.plus,index=path.split('.').reduce((t,k)=>t[k],model).length-1;document.querySelector('[data-path^="'+path+'.'+index+'."]')?.focus()}
 }catch(err){alertUser(err)}
};
$('edit').onclick=back;$('lang').onclick=()=>{zh=!zh;draw();if(!$('review').hidden)back()};
$('new').onclick=()=>replace(basis());$('sample').onclick=()=>replace(plan.sample);
$('load').onclick=()=>$('file').click();
$('file').onchange=async e=>{try{
 const f=e.target.files[0];if(!f||f.size>25000000)fail(tr('The file is too large.','文件过大。'));
 replace(check(JSON.parse(await f.text()),false));
}catch{set('status',tr('Cannot load this draft. Your entries are unchanged.','无法打开该草稿，当前录入未修改。'))}finally{e.target.value=''}};
$('save').onclick=()=>{download('entry.json',JSON.stringify(model,null,2),'application/json');dirty=false;set('status',tr('Check your Downloads for entry.json.','请确认 entry.json 已在下载文件夹。'))};
$('download').onclick=()=>download('worksheet.html',html,'text/html;charset=utf-8');
window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue=''}});
draw();
</script></body></html>"""
FORM = present(FORM, "entry_form")
