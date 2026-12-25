"""Browser-only comparison of observed signals in locally saved copies of one URL."""

import json

from .interface import present


def render(result):
    data = json.dumps(result, ensure_ascii=True, separators=(",", ":"))
    return TEMPLATE.replace(
        "%%HISTORY%%", data.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    )


TEMPLATE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>NoticeTrace · Dated copies</title><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none';form-action 'none'">
<style>
:root{font:16px/1.43 Arial,"PingFang SC",sans-serif;color:#173149;background:#edf3f6;--rule:#bbcdd9;--dim:#486277;--accent:#07675d;--ink:#153b5b;--soft:#e5f0f7}
*{box-sizing:border-box}body{margin:0}main{background:white;max-width:1150px;padding:0 28px 28px;margin:auto;min-height:100vh}header,.tools,section>div.top,.row{display:flex;gap:10px;align-items:center;flex-wrap:wrap;justify-content:space-between}header{border-bottom:2px solid var(--ink);padding:14px 0 12px}
.brand{display:flex;align-items:center;flex-wrap:wrap;gap:9px}.brand b{letter-spacing:-.8px;font-size:24px}.brand svg{width:29px;height:27px}.brand span{font-size:18px;color:var(--dim)}
button,select{font:inherit;font-size:15px;cursor:pointer;border:1px solid #93aaba;border-radius:4px;background:white;color:#143653;max-width:100%;padding:7px 11px}
button:focus-visible,select:focus-visible,a:focus-visible{outline:3px solid #be5b1b;outline-offset:3px}button:hover{background:#e7f2fa}
button:disabled{opacity:.45;cursor:default}#download{color:white;background:var(--ink)}h1,h2{font-size:19px;letter-spacing:-.12px;margin:0}h1 i,h2 i{font:700 15px Arial;color:white;background:var(--ink);display:inline-grid;place-items:center;width:23px;height:23px;margin-right:9px}section{margin-top:18px}p,small{color:var(--dim)}p{margin:7px 0;font-size:15px}a{color:#0f5589;text-underline-offset:3px;overflow-wrap:anywhere}
.scroll{overflow-x:auto;margin:10px 0 0;max-width:100%}table{border-collapse:separate;border-spacing:0;min-width:100%;border-top:1px solid var(--ink);border-bottom:1px solid var(--ink);font-variant-numeric:tabular-nums}th,td{text-align:left;font-weight:400;padding:6px 9px;vertical-align:middle;font-size:15px}thead th{background:#eef4f8;font-weight:600;border-bottom:1px solid var(--rule)}tbody tr+tr>*{border-top:1px solid #dce5ec}
#grid th.label{position:sticky;left:0;z-index:1;background:white;max-width:200px;min-width:161px}#grid thead th.label{background:#eef4f8}
#grid td,#grid th:not(.label){min-width:41px;text-align:center;padding:1.5px 2px;border:none}
#grid th button{display:block;padding:5px 3px;font-size:13px;width:100%;background:transparent;border:none;border-radius:0;color:#37546a}#grid th button:hover{background:#d9e8f3}
#grid th button.on{background:var(--ink);color:white}#grid th button.end{background:var(--accent)}
#grid .cell{display:grid;place-items:center;min-height:27px;background:#f3f6f8;color:#678093;font-size:15px}
#grid .yes{background:#c3e3df;color:#074e48;font-weight:600}#grid .more{background:#3f758c;color:white}#grid .on .cell{box-shadow:inset 0 0 0 1.4px var(--ink)}#grid .end .cell{box-shadow:inset 0 0 0 1.4px var(--accent)}
#grid .num{color:var(--dim);font-size:14px;padding-left:7px}#grid tr:hover th.label{background:#eef5fa}
.bar{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;padding:12px 0 6px}.bar>div{display:flex;gap:9px;align-items:center;flex-wrap:wrap}label{font-size:15px;font-weight:600}label select{margin-left:6px}
.call{border-left:4px solid var(--accent);background:#edf6f4;color:#155b52;padding:9px 12px}
#delta td:nth-child(n+2){font-variant-numeric:tabular-nums}#delta .hit{color:#016357;font-weight:600}#delta .lost{color:#984518;font-weight:600}
#delta .type{color:var(--dim);font-size:14px}#delta td{padding:6px 11px}#delta th{white-space:nowrap}.date{font-size:14px}#delta th a{white-space:nowrap}
details{padding:11px 0}summary{cursor:pointer;color:var(--ink);font-weight:600}.literal{overflow-wrap:anywhere;max-width:600px}footer{font-size:14px;color:var(--dim);border-top:1px solid var(--rule);padding-top:10px}
@media(max-width:730px){main{padding:0 12px 24px}.brand span{font-size:15px}#grid th.label{min-width:121px;max-width:145px;font-size:14px}th,td{padding:5px}#grid .num{display:block;padding:0}#grid td,#grid th:not(.label){min-width:36px}.bar>div{width:100%}.bar label{min-width:65%}.tools{gap:7px}button,select{font-size:14px}.date{font-size:12px}#delta td{padding:5px 8px}#delta .type{display:none}}
@media print{header .tools,.bar button{display:none}main{padding:0}.scroll{overflow:visible}#grid td,#grid th:not(.label){min-width:21px}#grid th button{font-size:9px;padding:0}*{print-color-adjust:exact}}
</style></head><body><main>
<header><div class="brand"><svg viewBox="0 0 30 27" aria-hidden="true"><path d="M3 3H13V13H26V23M3 23H13V13" fill="none" stroke="#215d8c" stroke-width="2.5"/><g fill="#144363"><circle cx="4" cy="3" r="3"/><circle cx="4" cy="23" r="3"/><circle cx="26" cy="23" r="3"/></g><circle cx="13" cy="13" r="4" fill="#087369"/></svg><b>NoticeTrace</b><span id="title"></span></div><div class="tools"><button id="lang"></button><button id="download"></button></div></header>
<section><div class="top"><h1 id="h1"></h1><span id="meta"></span></div><p id="caption"></p><div class="scroll" id="grid"></div><div class="row"><small id="legend"></small><small id="period"></small></div></section>
<section><div class="top"><h2 id="h2"></h2><div class="tools"><button id="prev"></button><button id="next"></button></div></div>
<div class="bar"><div><label><span id="s1"></span><select id="from"></select></label><a id="earlier" rel="noopener noreferrer" target="_blank"></a></div><div><label><span id="s2"></span><select id="to"></select></label><a id="later" rel="noopener noreferrer" target="_blank"></a></div></div>
<p id="summary" role="status" class="call"></p><div id="delta" class="scroll"></div></section>
<details><summary id="inspect"></summary><div class="scroll" id="values"></div></details><footer id="scope"></footer></main>
<script id="payload" type="application/json">%%HISTORY%%</script><script>
'use strict';
const $=s=>document.getElementById(s),esc=s=>String(s??'').replace(/[<>&'"]/g,c=>'&#'+c.charCodeAt(0)+';'),set=(s,v)=>$(s).textContent=v;
const data=JSON.parse($('payload').textContent),caps=data.captures,probes=data.probes;
const map=new Map(data.counts.map(x=>[JSON.stringify([x.capture_id,x.probe_id]),Number(x.count)]));
const val=(i,p)=>map.get(JSON.stringify([caps[i].capture_id,p.probe_id]));
const steps=caps.map((_,i)=>i).filter(i=>i&&probes.some(p=>val(i,p)!==val(i-1,p)));
let zh=document.documentElement.lang==='zh',b=steps[0]||caps.length-1,a=b-1;
const tr=(x,y)=>zh?y:x,label=p=>zh&&p.label_zh?p.label_zh:p.label;
const when=i=>caps[i].captured_utc.replace('T',' ').replace('Z','');
const format=k=>({phrase:tr('Text','文字'),href:tr('Link','链接'),number:tr('Number','数字')})[k];
const diff=(x,y)=>x===y?tr('Same count','次数相同'):!x?tr('Appeared','新出现'):!y?tr('Disappeared','不再出现'):tr('Count changed','次数变化');
function header(x,y){return '<thead><tr>'+[tr('Observation','观测项'),tr('Type','类型'),x,y,tr('Comparison','对照')].map((t,i)=>'<th class="'+(i===1?'type':'')+'">'+esc(t)+'</th>').join('')+'</tr></thead>'}
function render(){
 document.documentElement.lang=zh?'zh':'en';set('title',tr('Dated copies','历史版本'));set('lang',tr('中文','English'));set('download',tr('Export comparison','导出比较'));
 $('h1').innerHTML='<i>A</i>'+tr('Occurrences by capture','不同存档中的出现次数');
 set('caption',tr('Columns are ordered by capture time. Intervals vary. Select a column to compare it with its predecessor.','各列按存档时间先后排列，时间间隔不同。点击列号即可和上一个存档比较。'));
 $('meta').innerHTML='<a rel="noopener noreferrer" target="_blank" href="'+esc(caps[0].page_url)+'">'+esc(new URL(caps[0].page_url).hostname)+' ↗</a>';
 set('legend',tr('The cell gives the number of exact matches. A dash means zero.','格内为精确命中次数，短线代表零次。'));
 set('period',when(0).slice(0,10)+' — '+when(caps.length-1).slice(0,10)+' · UTC');
 $('h2').innerHTML='<i>B</i>'+tr('Compare two captures','比较两个存档');
 set('prev',tr('← Previous change','← 上一处变化'));set('next',tr('Next change →','下一处变化 →'));
 set('s1',tr('Earlier','较早'));set('s2',tr('Later','较晚'));
 const cls=i=>i===a?'on':i===b?'on end':'';
 let table='<table><thead><tr><th class="label">'+tr('Capture','存档')+'</th>'+caps.map((c,i)=>'<th><button data-col="'+i+'" class="'+cls(i)+'" title="'+esc(when(i))+' UTC" aria-label="'+esc(c.capture_id+' '+when(i))+'">'+esc(c.capture_id)+'</button></th>').join('')+'</tr></thead><tbody>';
 for(const p of probes){
 table+='<tr><th class="label">'+esc(label(p))+(p.kind==='number'?'<span class="num">'+esc(p.value)+'</span>':'')+'</th>'+caps.map((c,i)=>{
    const n=val(i,p);return '<td class="'+cls(i)+'"><div class="cell '+(n>1?'more':n?'yes':'')+'" title="'+esc(when(i)+' · '+label(p)+' · '+n)+'">'+(n||'–')+'</div></td>'
 }).join('')+'</tr>'
 }
 $('grid').innerHTML=table+'</tbody></table>';
 const select=(i,min,max)=>caps.map((c,j)=>j>=min&&j<=max?'<option value="'+j+'" '+(j===i?'selected':'')+'>'+esc(c.capture_id+' · '+when(j)+' UTC')+'</option>':'').join('');
 $('from').innerHTML=select(a,0,caps.length-2);$('to').innerHTML=select(b,1,caps.length-1);
 $('earlier').href=caps[a].evidence_url;$('later').href=caps[b].evidence_url;
 set('earlier',tr('Open copy ↗','查看存档 ↗'));set('later',tr('Open copy ↗','查看存档 ↗'));
 $('prev').disabled=!steps.some(j=>j<b);$('next').disabled=!steps.some(j=>j>b);
 const count=probes.filter(p=>val(a,p)!==val(b,p)).length;
 set('summary',tr('Counts differ for '+count+' of '+probes.length+' observations. The exact time of any edit is unknown.',probes.length+' 项观测中有 '+count+' 项的次数不同。仅凭存档无法确定修改的确切时刻。'));
 $('delta').innerHTML='<table>'+header(caps[a].capture_id,caps[b].capture_id)+'<tbody>'+probes.map(p=>{
 const x=val(a,p),y=val(b,p);
 return '<tr><td>'+esc(label(p))+'</td><td class="type">'+format(p.kind)+'</td><td>'+x+'</td><td>'+y+'</td><td class="'+(x<y?'hit':x>y?'lost':'')+'">'+diff(x,y)+'</td></tr>'}).join('')+'</tbody></table>';
 set('inspect',tr('Exact search terms and link destinations','精确检索值及链接地址'));
 $('values').innerHTML='<table>'+probes.map(p=>'<tr><th>'+esc(label(p))+'</th><td class="literal">'+esc(p.value)+'</td></tr>').join('')+'</table>';
 set('scope',tr('Counts refer to supplied HTML. A number in a paragraph may be historical. Missing links, alternative wording and uncaptured versions require separate checks. Opening a source visits that site.','计数仅针对所提供的 HTML。段落中的数字可能用于回顾旧值。链接缺失、措辞变化和未被存档的版本需要另行核实。点击来源会访问对应网站。'))
}
$('grid').onclick=e=>{const el=e.target.closest('button[data-col]');if(!el)return;b=Math.max(1,+el.dataset.col);a=b-1;render();$('grid').querySelector('[data-col="'+el.dataset.col+'"]').focus({preventScroll:true})};
$('lang').onclick=()=>{zh=!zh;render()};
$('from').onchange=e=>{a=+e.target.value;b=Math.max(b,a+1);render()};
$('to').onchange=e=>{b=+e.target.value;a=Math.min(a,b-1);render()};
$('prev').onclick=()=>{b=steps.filter(j=>j<b).at(-1);a=b-1;render()};
$('next').onclick=()=>{b=steps.find(j=>j>b);a=b-1;render()};
$('download').onclick=()=>{
 const col=v=>{let s=String(v);if(/^\s*[=+@-]/.test(s))s="'"+s;return '"'+s.replace(/"/g,'""')+'"'};
 const records=[['earlier_utc','later_utc','earlier_url','later_url','probe','kind','value','earlier_count','later_count'],...probes.map(p=>[caps[a].captured_utc,caps[b].captured_utc,caps[a].evidence_url,caps[b].evidence_url,p.probe_id,p.kind,p.value,val(a,p),val(b,p)])];
 const u=URL.createObjectURL(new Blob(['\ufeff'+records.map(r=>r.map(col).join(',')).join('\r\n')+'\r\n'],{type:'text/csv;charset=utf-8'})),tag=document.createElement('a');tag.href=u;tag.download='comparison-'+caps[a].capture_id+'-'+caps[b].capture_id+'.csv';document.body.appendChild(tag);tag.click();tag.remove();setTimeout(()=>URL.revokeObjectURL(u),2000)
};
render();
</script></body></html>"""
TEMPLATE = present(TEMPLATE, "history")
