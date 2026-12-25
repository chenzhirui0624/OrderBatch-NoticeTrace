"""Self-contained linked timeline, value matrix and editorial notes."""

import json

from .interface import present


def render(rows, summary, dated=None):
    data = json.dumps(
        {"rows": rows, "id": summary["identity"], "dated": dated},
        ensure_ascii=True,
        separators=(",", ":"),
    )
    return TEMPLATE.replace(
        "%%DATA%%", data.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    )


TEMPLATE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>NoticeTrace · Passage audit</title>
<style>
:root{color-scheme:light;--ink:#132d43;--text:#263f55;--muted:#4b6376;--line:#c7d4df;--sky:#eaf4fa;--accent:#16589a;--teal:#116f68;--orange:#a64c17;--paper:#fff;--cool:#f4f7fa}
*{box-sizing:border-box} body{margin:0;background:#f1f5f8;color:var(--ink);font:16px/1.35 Arial,"PingFang SC",sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1070px;background:white;margin:0 auto;padding:0 22px 12px}
a{color:#12598b;text-decoration:underline;text-decoration-thickness:.8px;text-underline-offset:3px;overflow-wrap:anywhere}
button,select,input,textarea{font:inherit;color:inherit;border:1px solid #a5b7c6;border-radius:4px;background:#fff;padding:6px 10px;max-width:100%;min-width:0}
button,select{cursor:pointer}button:hover{background:#e8f2fa}button:focus-visible,select:focus-visible,textarea:focus-visible,a:focus-visible{outline:3px solid #b56825;outline-offset:2px}
button.primary{color:white;background:#1e4d77;border-color:#1e4d77}button.primary:hover{background:#153856}
header,.group,.tools,.flex,.review,.valuegrid,.desc{display:flex;align-items:center;gap:10px;flex-wrap:wrap}header{border-bottom:2px solid var(--ink);padding:10px 0 9px;justify-content:space-between}
.brand{font-size:23px;letter-spacing:-.8px;font-weight:700;display:flex;align-items:center;gap:9px}
.brand svg{width:30px;height:27px}.group{color:var(--muted);font-size:17px}.brand{color:var(--ink)}.tools{font-size:15px;gap:7px}.tools button{padding:5px 10px}
#file,[hidden]{display:none!important}.flex{justify-content:space-between}.top{padding-top:9px}.top b{font-size:18px}.top .doi{margin-left:5px}#switcher{min-width:150px;max-width:100%}
h2{display:flex;align-items:center;gap:9px;margin:0;font-size:18px;letter-spacing:-.12px}
.letter{background:#193d5d;color:white;display:inline-grid;place-items:center;width:22px;height:22px;font:700 15px/22px Arial}
section{margin-top:11px}.minor,small,footer{color:var(--muted);font-size:15px}
#timeline{padding-top:4px;position:relative}svg{display:block;width:100%;font-family:Arial,"PingFang SC",sans-serif}
.scroll{overflow-x:auto}.axis{min-width:740px}.axis .tick{font-size:13.6px;fill:#546f82}.axis .marker{font-size:16px;font-weight:700}.axis .date{font-size:15px;fill:#263f55;font-weight:400}
table{width:100%;margin-top:8px;border-spacing:0;table-layout:fixed;min-width:720px;border-top:1px solid #71879a;border-bottom:1px solid #71879a}
th,td{font-weight:normal;text-align:left;line-height:1.24;padding:7px 9px;overflow-wrap:anywhere}th{background:var(--cool);font-size:15px;border-bottom:1px solid var(--line)}th:first-child{width:37%}th:nth-child(2){width:19%}th:nth-child(n+3),td:nth-child(n+3){text-align:center}th:nth-child(n+3){font-weight:700}
tbody tr+tr td{border-top:1px solid var(--line)}td:nth-child(n+3){padding:3px 4px}td b{font-weight:700}td small{font-variant-numeric:tabular-nums}
.passage{display:flex;align-items:center;gap:10px}.key{color:#375b78;font:bold 15px/1 Consolas,monospace;flex-shrink:0}.rowpick{background:#f2f7fb}
.linkcell{display:flex;align-items:center;justify-content:center;gap:7px;border:1px solid transparent;width:100%;min-height:38px;font-size:16px;border-radius:3px;line-height:1.2;padding:6px}
.linkcell[aria-pressed=true]{border:2px solid #195e98;padding:5px;box-shadow:inset 0 0 0 1px white}
.revised,.stable{color:#075f59;background:#e1f3ee;font-weight:600}.prior,.other_value,.unit_mismatch{color:#954315;background:#fff0de;font-weight:600}.other_quantity,.unassessed{color:#586d80;background:#f4f7fa}
.cellmark{font:700 16px/1 Arial}
.valuegrid{align-items:stretch;gap:0;margin-top:8px;border:1px solid var(--line)}
.value{padding:7px 14px;flex:1;min-width:135px;background:#f7f9fb}.value+.value{border-left:1px solid var(--line)}.value span{font-size:15px;color:var(--muted)}
.value strong{font-size:22px;display:block;font-weight:600}.value small{font-weight:normal}.value.current{background:#eaf3fa}.value.same{background:#fcf2e2}.value.same strong{color:#954315}.value.updated{background:#e4f4ee}.value.updated strong{color:#075f59}
.desc{gap:6px 14px;padding:7px 0;font-size:15.5px}.desc .lag{font-weight:600;color:#154d75}
.review{align-items:stretch;flex-wrap:nowrap;gap:8px;padding-top:7px;border-top:1px solid var(--line)}.review select{width:250px}textarea{width:100%;resize:vertical;height:37px;min-height:37px}
.context{display:flex;flex-wrap:wrap;gap:7px;align-items:center;border-left:3px solid #406583;padding:6px 10px;background:#edf5f9;font-size:15px;margin-bottom:7px}
.context button{padding:3px 8px;font-weight:bold;color:#154d75;overflow-wrap:anywhere}
footer{display:flex;justify-content:space-between;gap:8px;padding-top:8px;font-size:14px}#feedback{color:#9c4014;font-weight:600}
#source{max-width:100%;overflow-wrap:anywhere}#count{white-space:nowrap}
@media(max-width:750px){main{padding:0 12px 12px}.group{gap:8px}.tools{font-size:14px}.tools button{min-height:36px}.review,footer{flex-wrap:wrap}.review select{width:100%}.valuegrid .value{min-width:48%;border:1px solid #d1dbe2}.top .doi{display:block;margin:6px 0}.top .minor{font-size:14px}td,th{padding:8px;font-size:15px}.axis{min-width:840px}#timeline{padding:5px 0}.desc{font-size:15px}#source b{font-size:17px}.flex{gap:5px}.review textarea{height:57px}}
.mlist{display:none}
@media(max-width:750px){
#matrix table,#matrix tbody,#matrix tr{display:block;width:100%;min-width:0!important}#matrix table{border:0}#matrix thead{display:none}
#matrix tr{padding:6px 0;border-top:1px solid #a9bbcc}#matrix td{width:100%;border:0;padding:3px 5px;display:flex;align-items:center;gap:7px;justify-content:space-between}
#matrix td:nth-child(2):before{content:attr(data-label);color:var(--muted);margin-right:auto}
#matrix td:nth-child(n+3):before{content:attr(data-label);color:var(--text);text-align:left;max-width:50%;font-size:14px}
#matrix .linkcell{font-size:15px;width:49%}
#timeline .axis{display:none}.mlist{display:block}.mlist div{display:flex;gap:9px;align-items:center;font-size:15px;margin:6px 0}.mlist i{height:9px;width:9px}.mlist time{margin-left:auto}
}
@media print{body{background:white}main{padding:0}.tools{display:none}.scroll{overflow:visible}.axis,table{min-width:0}*{print-color-adjust:exact}}
#dated{border-top:1.3px solid #748ca0;padding-top:9px;margin-top:9px}
#dated table{border-top:0;border-bottom:1px solid #8da5b8;table-layout:fixed;border-spacing:0;min-width:100%;background:white;margin-top:6px}
#dated th,#dated td,#dated tbody tr+tr td{padding:1px 1.5px;border:0;background:white;text-align:center;white-space:nowrap;min-width:33px;width:auto;font-weight:400}
#dated col.first{width:225px}#dated th.title,#dated td.title{min-width:184px;position:sticky;left:0;z-index:1;text-align:left;padding:1px 6px;color:#264058;font-size:15px;white-space:normal}
#dated td.title b{float:right;font-weight:400;color:#465f75;padding-left:7px}#dated th.title{font-weight:600}
#dated thead th{background:#eef4f8;font-weight:600;font-size:14px}#dated tbody td span{display:block;line-height:21px;background:#f2f5f7;color:#647b8f;font-size:14.5px}
#dated td.present span{background:#c4e3dd;color:#014e45;font-weight:600}#dated td.many span{background:#356784;color:white;font-weight:600}
#dated button{display:block;border:none;width:100%;background:none;border-radius:0;padding:2px 1px;color:#314f68;font-size:14px;font-weight:600}
#dated button:hover{background:#d6e4f1}#dated button[aria-pressed=true]{background:#184971;color:#fff}#dated td.active span{box-shadow:inset 0 0 0 1.35px #184971}
#dated th.stage{border-left:1px solid white;padding:3px 2px;white-space:normal;background:#edf2f7;color:#223f58;font-weight:500}
#dated td.sep,#dated th.sep{border-left:1.5px solid #6a8599}
#dated tr.focus td.title,#dated tr.focus td.title b{color:#0f4775;font-weight:600}
#record{padding:5px 0 6px;border-bottom:1px solid var(--line);font-size:14.5px}
@media(max-width:750px){#dated col.first{width:154px}#dated th.title,#dated td.title{min-width:143px;font-size:14px;white-space:normal}#dated .title b{display:block;float:none;padding-left:0}#dated th,#dated td{min-width:39px}}
</style></head><body>
<main>
<header><div class="group"><div class="brand">NoticeTrace</div> <span id="name"></span></div>
<div class="tools"><button id="lang"></button><button id="restore"></button><input type="file" id="file" accept=".json"><button id="save"></button><button id="export" class="primary"></button></div></header>
<div class="flex top"><div id="source"></div><span id="count" class="minor"></span><select id="switcher" hidden></select></div>
<section><div class="flex"><h2><span class="letter">A</span><span id="ahead"></span></h2><span class="minor" id="dnote"></span></div><div id="timeline" class="scroll"></div></section>
<section><div class="flex"><h2><span class="letter">B</span><span id="bhead"></span></h2><span class="minor" id="guide"></span></div><div class="scroll" id="matrix"></div></section>
<section><div class="flex"><h2><span class="letter">C</span><span id="chead"></span></h2><span id="basis" class="minor"></span></div>
<div id="values" class="valuegrid"></div><div id="detail"></div>
<div class="review"><select id="decision"></select><textarea id="note" maxlength="4000" rows="1"></textarea></div>
</section><section id="dated" hidden>
<div class="flex"><h2><span class="letter">D</span><span id="dhead"></span></h2><span class="minor" id="dguide"></span></div>
<div id="hist" class="scroll"></div><div class="flex" id="record"><small id="legend"></small><span id="dateview"></span></div></section><footer><span id="limit"></span><span id="feedback" role="status"></span><span id="tally"></span></footer>
</main>
<script id="payload" type="application/json">%%DATA%%</script>
<script>
'use strict';
const data=JSON.parse(document.getElementById('payload').textContent),rows=data.rows;
const $=id=>document.getElementById(id),txt=(id,v)=>$(id).textContent=v;
const safe=v=>String(v).replace(/[<>&'"]/g,c=>'&#'+c.charCodeAt(0)+';');
const link=(url,label)=>url?'<a target="_blank" rel="noopener noreferrer" href="'+safe(url)+'">'+safe(label)+'</a>':safe(label);
const doi=x=>'https://doi.org/'+encodeURIComponent(x).replace(/%2F/gi,'/');
let zh=document.documentElement.lang==='zh',batch=0,active=0,state=rows.map(()=>({decision:'pending',note:''}));
const bi=(a,b)=>zh?b:a,uniq=a=>Array.from(new Set(a)),day=v=>Date.parse(v+'T00:00:00Z')/86400000;
const fmt=v=>v?String(v).replace(/^([+-]?)(\d+)(.*)$/,(_,s,n,m)=>s+n.replace(/\B(?=(\d{3})+(?!\d))/g,',')+m):'—';
const iso=d=>new Date(d*86400000).toISOString().slice(0,10);
const names={pending:['Pending review','待复核'],relevant:['Relevant to passage','与该段有关'],unrelated:['Outside this passage','与该段无关'],request:['Seek more evidence','需要补充证据'],refer:['Refer to editor','转交编辑']};
const matches={prior:['◆','Prior value','与旧值一致'],revised:['●','Revised value','与新值一致'],stable:['=','Same in both','两版一致'],other_value:['≠','Different value','数值均不同'],other_quantity:['–','Other quantity','另一指标'],unit_mismatch:['!','Different units','单位不同'],unassessed:['?','No value record','无数值记录']};
const groups=[];
for(let i=0;i<rows.length;i++){const r=rows[i],key=JSON.stringify([r.article_doi,r.item_url,r.outlet,r.published,r.edition,(r.item_url&&r.edition)?"":r.item_id]);let g=groups.find(t=>t.key===key);if(!g){g={key,ids:[]};groups.push(g)}g.ids.push(i)}
let selectedCopy=-1;
const noticeDay=r=>r.date_state==='conflict'?'':r.publisher_date||r.med_date;
const selected=()=>groups[batch].ids;
function context(){
 const ids=selected(),r=rows[ids[0]],terms=uniq(ids.map(i=>rows[i].item_id));
 const notices=uniq(ids.map(i=>rows[i].notice_doi)).map(n=>rows[ids.find(i=>rows[i].notice_doi===n)]).sort((a,b)=>(noticeDay(a)||'zz').localeCompare(noticeDay(b)||'zz')||a.notice_doi.localeCompare(b.notice_doi));
 return {ids,r,terms,notices};
}
function init(){const g=selected();active=g.slice().reverse().find(i=>['prior','revised','stable','other_value','unit_mismatch'].includes(rows[i].match))??g[0];render()}
function tally(){txt('tally',bi('Reviewed ','已审 ')+state.filter(s=>s.decision!=='pending').length+' / '+rows.length)}
function timeline(r,ns){
 const events=[];
 const add=(when,label,color,shape,id="")=>{if(when)events.push({x:day(when),when,label,color,shape,id})};
 add(r.published,bi('Story published','报道首发'),'#252b38','square');
 if(r.edition!==r.published)add(r.edition,bi('Displayed update','页面更新'),'#a84314','diamond');
 if(r.event_date&&ns.every(n=>n.event_date===r.event_date))add(r.event_date,bi('Paper changed','论文修订'),'#a84314','diamond');
 ns.forEach((n,i)=>{if(n.notice_doi)add(noticeDay(n),bi('Notice ','公告 ')+(i+1),'#2459d1','circle',n.notice_doi)});
 if(!events.length){$('timeline').innerHTML='<small>'+bi('No complete dates','没有完整日期')+'</small>';return}
 events.sort((a,b)=>a.x-b.x);
 const width=Math.max(970,events.length*189),min=events[0].x,max=events[events.length-1].x;
 const xx=x=>min===max?width/2:29+(width-58)*(x-min)/(max-min);
 let lines='<path d="M29 68H'+(width-29)+'" stroke="#b1b8c6" stroke-width="1.4"/>';
 if(max>min){let t=new Date(min*86400000);t.setUTCDate(1);
 const step=Math.max(1,Math.ceil((max-min)/240));
 for(t.setUTCMonth(t.getUTCMonth()+step);t.getTime()/86400000<max;t.setUTCMonth(t.getUTCMonth()+step)){
 let a=t.getTime()/86400000,x=xx(a);
 if(x>66&&x<width-66)lines+='<path d="M'+x+' 63v11" stroke="#8fa6b7"/><text class="tick" x="'+x+'" y="91" text-anchor="middle">'+iso(a).slice(0,7)+'</text>';
 }}
 // Show the currently selected notice on the same time scale as the displayed story.
 const selected=rows[active],notice=events.find(e=>e.id&&e.id===selected.notice_doi);
 if(notice&&selected.edition&&['earlier_notice','later_notice','same_day'].includes(selected.timing)){
  const a=xx(day(selected.edition)),b=xx(notice.x),gap=Math.abs(+selected.edition_minus_notice_days);
  const label=gap+bi(gap===1?' day':' days',' 天');
  if(Math.abs(a-b)>29)lines+='<path d="M'+a+' 68H'+b+'" stroke="#6e94eb" stroke-width="2.25"/>';
  const mid=(a+b)/2;
  if(Math.abs(a-b)>315&&events.every(e=>Math.abs(xx(e.x)-mid)>65)){
   lines+='<text class="interval" text-anchor="middle" x="'+mid+'" y="62" fill="#2c54af">'+safe(label)+'</text>';
  }
  lines+='<circle cx="'+b+'" cy="68" r="9" fill="#285cd4" fill-opacity=".16" stroke="#3663cf" stroke-width="1"/>';
 }
 const separation=166;
 const labels=events.map((e,i)=>Math.max(82,Math.min(width-82,xx(e.x))));
 for(let i=1;i<labels.length;i++){
  const gap=labels[i]-labels[i-1];
  if(gap<separation){
   labels[i-1]=Math.max(i>1?labels[i-2]+separation:82,labels[i-1]-(separation-gap)/2);
   labels[i]=labels[i-1]+separation;
  }
 }
 for(let i=labels.length-1;i>=0;i--)labels[i]=Math.min(labels[i],i<labels.length-1?labels[i+1]-separation:width-82);
 events.forEach((e,i)=>{
  const m=events.length,u=xx(e.x),label=labels[i],c=e.color;
  lines+='<path d="M'+label+' 44V48L'+u+' 61V67" fill="none" stroke="'+c+'" stroke-opacity=".65" stroke-width="1.1"/>';
  lines+='<text class="marker" text-anchor="middle" x="'+label+'" y="18" fill="'+c+'">'+safe(e.label)+'</text><text class="date" text-anchor="middle" x="'+label+'" y="37">'+safe(e.when)+'</text>';
  lines+='<g transform="translate('+u+' 68)" fill="'+c+'" stroke="white" stroke-width="1.25">'+(e.shape==='circle'?'<circle r="5.4"/>':e.shape==='square'?'<rect x="-5" y="-5" width="10" height="10"/>':'<path d="M-7 0L0-7 7 0 0 7Z"/>')+'</g>';
 });
 $('timeline').innerHTML='<svg class="axis" style="min-width:'+Math.max(740,width-110)+'px" viewBox="0 0 '+width+' 96" role="img" aria-label="'+safe(events.map(e=>e.label+' '+e.when).join(', '))+'">'+lines+'</svg><div class="mlist">'+events.map(e=>'<div'+(e===notice?' class="selected-date"':'')+'><i class="'+e.shape+'" style="background:'+e.color+'"></i>'+safe(e.label)+'<time>'+safe(e.when)+'</time></div>').join('')+'</div>'
}
function matrix(ctx){
 const {ids,r,terms,notices}=ctx;
 let s='<table style="min-width:'+Math.max(720,440+notices.length*204)+'px"><thead><tr><th>'+bi('Passage in story','报道中的表述')+'</th><th>'+bi('Reported value','报道数值')+'</th>';
 notices.forEach((n,j)=>s+='<th>'+(n.notice_doi?bi('Notice ','公告 ')+(j+1)+' · '+safe(n.notice_doi.split('/').pop().split('.').pop().slice(-9)):bi('No candidate','未检出公告'))+'</th>');s+='</tr></thead><tbody>';
 for(const k of terms){
  let t=rows[ids.find(i=>rows[i].item_id===k)];
  s+='<tr class="'+(rows[active].item_id===k?'rowpick':'')+'"><td><div class="passage"><span class="key">'+safe(k)+'</span><span>'+safe(zh&&t.locator_zh?t.locator_zh:t.locator)+'</span></div></td><td data-label="'+bi('Reported value','报道数值')+'"><b>'+safe(fmt(t.value))+'</b> <small>'+safe(t.unit)+'</small></td>';
  notices.forEach((n,j)=>{
   const idx=ids.find(i=>rows[i].item_id===k&&rows[i].notice_doi===n.notice_doi),row=rows[idx],a=matches[row.match],b=bi(a[1],a[2]);
   s+='<td data-label="'+(n.notice_doi?bi('Notice ','公告 ')+(j+1)+' · '+safe(n.notice_doi.split('/').pop().split('.').pop().slice(-9)):bi('No candidate','未检出公告'))+'"><button class="linkcell '+row.match+'" data-id="'+idx+'" aria-pressed="'+(idx===active)+'" aria-label="'+safe(k+' / '+(j+1)+' / '+b)+'"><span class="cellmark">'+a[0]+'</span>'+b+'</button></td>'
  });s+='</tr>'
 }
 $('matrix').innerHTML=s+'</tbody></table>';
}
function copies(){
 const v=data.dated;if(!v)return;
 $('dated').hidden=false;
 const caps=v.captures,ps=v.probes,days=uniq(context().notices.map(n=>noticeDay(n)).filter(Boolean)).sort(),r=rows[active];
 const firstAfter=day=>caps.findIndex(c=>c.captured_utc.slice(0,10)>day);
 if(selectedCopy<0){
  const after=days.length?firstAfter(days.at(-1)):-1;
  selectedCopy=after<0?caps.length-1:after
 }
 txt('dhead',bi('Archived copies','历史网页')+'  ·  '+caps.length);
 txt('dguide',bi('Select a capture to inspect the source','选择存档编号查看来源'));
 const slots=caps.map(c=>days.filter(d=>d<c.captured_utc.slice(0,10)).length);
 const divider=k=>k>0&&slots[k]!==slots[k-1];
 let groups=[];
 for(let i=0;i<slots.length;i++){
   if(!i||divider(i))groups.push({n:1,t:slots[i]});else groups.at(-1).n++;
 }
 let table='<table style="min-width:'+Math.max(440,225+caps.length*37)+'px"><colgroup><col class="first"><col span="'+caps.length+'"></colgroup><thead>';
 if(days.length&&days.length<=3&&days.length===context().notices.filter(n=>n.notice_doi).length&&groups.every(g=>g.n>=3)&&!caps.some(c=>days.includes(c.captured_utc.slice(0,10)))){
  table+='<tr><th class="title">'+bi('Capture period','存档时期')+'</th>'+groups.map(g=>{
   const lab=g.t===0?bi('Before notice 1','公告 1 前'):g.t===days.length?bi('After notice '+g.t,'公告 '+g.t+' 后'):bi('Between notices '+g.t+' and '+(g.t+1),'公告 '+g.t+' 与 '+(g.t+1)+' 之间');
   return '<th class="stage" colspan="'+g.n+'">'+lab+'</th>';
  }).join('')+'</tr>';
 }
 table+='<tr><th class="title">'+bi('Matches','出现次数')+'</th>'+caps.map((c,i)=>'<th class="'+(divider(i)?'sep':'')+'"><button data-cap="'+i+'" aria-pressed="'+(i===selectedCopy)+'" aria-label="'+safe(c.captured_utc)+'" title="'+safe(c.captured_utc)+'">'+safe(c.capture_id)+'</button></th>').join('')+'</tr></thead><tbody>';
 const records=new Map(v.counts.map(x=>[JSON.stringify([x.capture_id,x.probe_id]),+x.count]));
 for(const p of ps){
  const num=p.kind==='number',q=num&&[fmt(r.before),fmt(r.after),r.before,r.after].includes(p.value);
  table+='<tr class="'+(q?'focus':'')+'"><td class="title">'+(num?'<b>'+safe(p.value)+'</b>':'')+safe(zh&&p.label_zh?p.label_zh:p.label)+'</td>';
  table+=caps.map((c,i)=>{
   const x=records.get(JSON.stringify([c.capture_id,p.probe_id]));
   return '<td class="'+(divider(i)?'sep ':'')+(i===selectedCopy?'active ':'')+(x>1?'many':x?'present':'')+'"><span>'+ (x||'–')+'</span></td>'
  }).join('')+'</tr>'
 }
 $('hist').innerHTML=table+'</tbody></table>';
 txt('legend',bi('Exact occurrences in saved HTML. A dash means zero. Intervals vary.','按存档先后排列，间隔不等。短线表示精确命中零次。'));
 const chosen=caps[selectedCopy];
 $('dateview').innerHTML=link(chosen.evidence_url,chosen.capture_id+' · '+chosen.captured_utc.replace('T',' ').replace('Z',' UTC')+' ↗');
}
$('hist').onclick=e=>{const b=e.target.closest('button[data-cap]');if(!b)return;selectedCopy=+b.dataset.cap;copies();$('hist').querySelector('[aria-pressed=true]').focus({preventScroll:true})};
function detail(){
 const r=rows[active],ns=context().notices,j=ns.findIndex(n=>n.notice_doi===r.notice_doi);
 txt('chead',bi('Evidence','证据')+'  ·  '+r.item_id+(r.notice_doi?'  ×  '+bi('Notice ','公告 ')+(j+1):''));
 const basis=r.route?r.route.split('+').join(' + '):bi('No index link','无索引关联');
 $('basis').innerHTML=safe(basis)+(r.notice_doi?'   ·   '+link(doi(r.notice_doi),r.notice_doi):'');
 const box=(label,v,u,cl)=>'<div class="value '+cl+'"><span>'+safe(label)+'</span><strong>'+safe(fmt(v))+' <small>'+safe(u)+'</small></strong></div>';
 let str=box(bi('In the story','报道值'),r.value,r.unit,'current');
 str+=box(bi('Before correction','更正前'),r.before,r.notice_unit,r.match==='prior'?'same':'');
 str+=box(bi('After correction','更正后'),r.after,r.notice_unit,r.match==='revised'?'updated':'');
 $('values').innerHTML=str;
 const lag=Number(r.edition_minus_notice_days),d=Math.abs(lag);
 const span=d===1?' day':' days'; const when={later_notice:bi(d+span+' after update','晚于网页更新 '+d+' 天'),earlier_notice:bi(d+span+' before update','早于网页更新 '+d+' 天'),same_day:bi('Same day as update','与网页同日'),unknown:bi('Interval unavailable','无法计算间隔'),conflict:bi('Conflicting notice dates','公告日期冲突')};
 if(r.edition===r.published&&r.published){when.later_notice=bi(d+span+' after first publication','晚于报道首发 '+d+' 天');when.earlier_notice=bi(d+span+' before first publication','早于报道首发 '+d+' 天');when.same_day=bi('Same day as first publication','与报道首发同日')}
 const desc=zh&&r.change_note_zh?r.change_note_zh:r.change_note;
 let s='<div class="desc"><span class="lag">'+safe(when[r.timing])+'</span><span>'+safe(desc||'')+'</span>'+(r.source_url?link(r.source_url,bi('Source ↗','原文 ↗')):'')+'</div>';
 const warnings=[r.review_flags,r.lookup_notes,r.other_types,r.date_state==='conflict'?r.publisher_date+' / '+r.med_date:''].filter(Boolean);
 if(warnings.length)s+='<div class="minor">'+safe(warnings.join(' · '))+'</div>';
 if(+r.companion_count>0){
  const ids=selected().filter(i=>rows[i].notice_doi===r.notice_doi&&rows[i].quantity===r.quantity&&rows[i].unit===r.unit&&rows[i].match===(r.match==='prior'?'revised':'prior'));
  const label=r.match==='prior'?bi('Revised value also quoted','同一报道还提到了新值'):bi('Prior value also quoted','同一报道还提到了旧值');
  s+='<div class="context"><b>'+label+'</b>'+ids.map(i=>'<button data-jump="'+i+'">'+safe(rows[i].item_id)+' ↗</button>').join('')+'<span>'+bi('Check how the story uses both figures.','请结合上下文判断新旧数字的用法。')+'</span></div>';
 }
 $('detail').innerHTML=s;copies();
 $('decision').innerHTML=Object.entries(names).map(([v,p])=>'<option value="'+v+'">'+bi(...p)+'</option>').join('');
 $('decision').value=state[active].decision;$('note').value=state[active].note;
 $('note').placeholder=bi('Record the reason for your assessment','说明判断依据');
 $('note').setAttribute('aria-label',$('note').placeholder);
 $('decision').setAttribute('aria-label',bi('Assessment','判断'));
 tally()
}
function render(){
 document.documentElement.lang=zh?'zh':'en';const x=context(),{r,terms,notices}=x;
 for(const [k,a,b] of [['lang','中文','English'],['name','Passage audit','逐项核查'],['save','Save','保存进度'],['restore','Restore','导入进度'],['export','Export CSV','导出 CSV'],['ahead','Publication timeline','发布时序'],['bhead','Passages × notices','报道表述与更正公告'],['guide','Select a cell to inspect its evidence','点击单元格查看对应证据'],['limit','Values and units are supplied by the reviewer. Comparisons use exact decimals.','数值与单位由复核者录入，软件仅作精确比较。']])txt(k,bi(a,b));
 $('source').innerHTML='<b>'+link(r.item_url,r.outlet||r.item_id)+'</b><span class="doi"> · '+bi('Paper','原文')+' '+link(doi(r.article_doi),r.article_doi)+'</span>';
 txt('count',terms.length+bi(terms.length===1?' passage':' passages',' 处表述')+'  /  '+notices.filter(n=>n.notice_doi).length+bi(notices.filter(n=>n.notice_doi).length===1?' notice':' notices',' 份公告'));
 txt('dnote',notices.every(n=>n.med_date&&!n.publisher_date)?bi('Notices dated by MED','公告日期取自 MED'):bi('Known dates only · conflicting dates omitted','仅显示确切日期，冲突日期不入轴'));
 $('switcher').hidden=groups.length===1;$('switcher').innerHTML=groups.map((g,k)=>'<option value="'+k+'">'+safe((k+1)+' · '+(rows[g.ids[0]].outlet||rows[g.ids[0]].item_id)+' · '+rows[g.ids[0]].article_doi)+'</option>').join('');$('switcher').value=batch;$('switcher').setAttribute('aria-label',bi('Publication','出版条目'));
 timeline(r,notices);matrix(x);detail()
}
$('switcher').onchange=e=>{batch=Number(e.target.value);init()};
$('detail').onclick=e=>{const b=e.target.closest('button[data-jump]');if(b)$('matrix').querySelector('[data-id="'+b.dataset.jump+'"]').click()};
$('matrix').onclick=e=>{const el=e.target.closest('button[data-id]');if(el){active=Number(el.dataset.id);const ctx=context();matrix(ctx);timeline(ctx.r,ctx.notices);detail();$('matrix').querySelector('[aria-pressed="true"]').focus({preventScroll:true})}};
$('lang').onclick=()=>{zh=!zh;txt('feedback','');render()};
$('note').oninput=e=>{state[active].note=e.target.value};$('decision').onchange=e=>{state[active].decision=e.target.value;tally()};
function download(name,type,value){const a=document.createElement('a'),url=URL.createObjectURL(new Blob([value],{type}));a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),2500)}
$('save').onclick=()=>download('trace-'+data.id.slice(0,10)+'.json','application/json',JSON.stringify({format:'NoticeTrace-review-1',id:data.id,state}));
$('restore').onclick=()=>$('file').click();
$('file').onchange=async e=>{
 try{let o=JSON.parse(await e.target.files[0].text());if(!o||o.format!=='NoticeTrace-review-1'||o.id!==data.id||!Array.isArray(o.state)||o.state.length!==rows.length||o.state.some(r=>!r||!Object.prototype.hasOwnProperty.call(names,r.decision)||typeof r.decision!=='string'||typeof r.note!=='string'||r.note.length>4000))throw Error('invalid');state=o.state.map(({decision,note})=>({decision,note}));detail();txt('feedback',bi('Progress restored','已恢复进度'))}catch{txt('feedback',bi('Incompatible file','文件与本批任务不符'))}finally{e.target.value=''}
};
const esc=v=>{let str=String(v);if(/^\s*[=+\-@]/.test(str)&&!/^[+-]?\d+(?:\.\d+)?$/.test(str))str="'"+str;return '"'+str.replace(/"/g,'""')+'"'};
$('export').onclick=()=>{const headers=['item_id','article_doi','notice_doi','quantity','unit','value','notice_unit','before','after','match','companion_count','edition','timing','edition_minus_notice_days','decision','note'];
 const lines=[headers,...rows.map((r,i)=>headers.map(k=>({...r,...state[i]})[k]))];
 download('trace-decisions.csv','text/csv;charset=utf-8','\ufeff'+lines.map(a=>a.map(esc).join(',')).join('\r\n')+'\r\n')
};
init();
</script></body></html>
"""
TEMPLATE = present(TEMPLATE, "trace")
