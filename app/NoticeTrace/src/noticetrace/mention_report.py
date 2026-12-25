"""Render linked, local views of coded rows, article identifiers and candidates."""

import json
from collections import defaultdict

from .interface import present


def render(rows, targets, stats):
    notices = defaultdict(list)
    for row in targets:
        if row["notice_doi"]:
            notices[row["item_id"]].append([row["notice_doi"], row["route"]])
    data = {"stats": stats, "rows": [{**row, "notices": notices[row["item_id"]]} for row in rows]}
    packed = json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    return PAGE.replace("%%DATA%%", packed.replace("<", "\\u003c"))


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>NoticeTrace · Coded mentions</title>
<meta name="referrer" content="no-referrer"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline';script-src 'unsafe-inline';base-uri 'none';form-action 'none'">
<style>
*{box-sizing:border-box}
:root{--ink:#122e48;--body:#284055;--mid:#4c6476;--rule:#beced6;--lite:#e3ecef;--teal:#006c62;--blue:#215d90;--tint:#e6f4f1;--warn:#a34c12;--mono:Menlo,Consolas,monospace;color-scheme:light}
body{margin:0;color:var(--body);background:#f5f8f8;font:15px/1.5 -apple-system,BlinkMacSystemFont,Arial,"PingFang SC","Microsoft YaHei",sans-serif;font-variant-numeric:tabular-nums;-webkit-text-size-adjust:100%}
main,nav{width:min(1240px,94%);margin:auto}header{background:var(--ink);border-bottom:3px solid #088170}
nav,.bar,.top,.title,.pager{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
nav{padding:11px 0;color:white;font-size:13px}nav strong{font:600 21px Georgia,serif}nav a{margin-left:auto;color:white}#lang{border:1px solid #82acbc;color:white;border-radius:3px;min-height:31px}
main{padding-bottom:34px}h1,h2,h3,p{margin:0}h1{font:600 clamp(26px,3.1vw,39px)/1.2 Georgia,"Songti SC",serif;letter-spacing:-.02em;color:var(--ink)}h2{font-size:18px;font-weight:620;color:var(--ink)}
p{margin:6px 0 0}a{color:var(--blue);text-decoration:underline;text-underline-offset:3px;overflow-wrap:anywhere}
button,input,select{font:inherit;background:transparent;min-width:0;color:inherit;border:0;border-radius:0;padding:6px 10px}
button{cursor:pointer}button:not(:disabled):hover{background:#e6f1f5;color:var(--ink)}
button:disabled{opacity:.47;cursor:default}button:focus-visible,a:focus-visible,select:focus-visible,input:focus-visible,summary:focus-visible{outline:3px solid #cc701b;outline-offset:1px}
small,.note,.legend,#progress{color:var(--mid);font-size:13px}
.top{padding:24px 0 18px;align-items:flex-end;gap:8px 22px}
.top p{max-width:60em}.overline{font:bold 11.5px/1.5 Arial,sans-serif;color:var(--teal);letter-spacing:.14em;text-transform:uppercase;margin-bottom:8px}
#counts{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));background:#fff;border:1px solid var(--rule);border-top:2px solid #2f5169}
#counts>div{padding:11px 17px;display:flex;align-items:center;gap:3px 11px;flex-wrap:wrap;font-size:13px}
#counts>div+div{border-left:1px solid var(--lite)}#counts b{font:600 27px/1.35 Georgia,serif;color:var(--teal)}
.duo{display:grid;grid-template-columns:minmax(0,1.38fr) minmax(0,1fr);gap:15px;margin-top:15px}
.panel{border:1px solid var(--rule);background:white;padding:18px 20px;min-width:0}
.title{margin-bottom:10px;flex-wrap:nowrap;gap:9px}.title>b{color:white;background:var(--ink);font:700 13px/1 Arial;padding:5px 7px;align-self:flex-start}
.by{display:grid;grid-template-columns:minmax(98px,1.24fr) .55fr .55fr 1.92fr .49fr .53fr;gap:0 8px;align-items:center;text-align:right;border-bottom:1px solid var(--lite);border-left:3px solid transparent;min-height:30px;font-size:13px;width:100%;padding:5px;line-height:1.23}
.by>span:first-child{text-align:left;overflow-wrap:anywhere}.by strong{color:var(--teal)}.by.head{color:var(--mid);font-size:12px;border-bottom:1px solid #9cb2bf}
.by[aria-pressed="true"],.item[aria-current="true"],.filt[aria-pressed="true"]{background:var(--tint);border-left-color:var(--teal)}
.stack{display:flex;align-items:stretch;height:11px;background:#f3f6f8;position:relative}
.stack span{display:block;min-width:0}.stack:after{content:"";position:absolute;inset:0;background:repeating-linear-gradient(90deg, transparent 0 calc(25% - 1px),rgba(68,96,117,.24) calc(25% - 1px) 25%)}
.legend{display:flex;flex-wrap:wrap;gap:6px 12px;margin:13px 0 8px;line-height:1.25;font-size:12px}.legend>span{display:flex;align-items:center;gap:5px}.legend i{height:10px;width:14px}
.y{background:#235782}.n{background:repeating-linear-gradient(-45deg,#a95214 0px,#a95214 3px,#f9e3c7 3px,#f9e3c7 4px)}
.u{background:#8a74ab}.x{background:#a8bcc8}
.key{color:var(--teal);font-weight:600}.orange{color:var(--warn)}
.filt{display:grid;grid-template-columns:1.36fr 1fr 38px;gap:9px;text-align:left;align-items:center;color:#183d55;width:100%;min-height:35px;border-bottom:1px solid var(--lite);border-left:3px solid transparent;font-size:13px;line-height:1.25;padding:6px 8px}
.filt strong{text-align:right}.tiny{height:7px;background:#e8eff1;display:block}.tiny i{height:100%;display:block;background:#5383a1;min-width:0}.filt[aria-pressed=true] i{background:var(--teal)}
.box{font-size:13px;color:#294b62;background:#f1f6f7;padding:10px 12px;border-left:2px solid var(--teal);margin-top:13px}
.bar{gap:7px;margin:8px 0}.bar button,.pager button,.bar select,.bar input{font-size:14px;border:1px solid #91abba;min-height:34px;background:white;padding:5px 9px;border-radius:3px}
.bar input{flex:1 1 178px}.bar select{flex:0 1 222px}
.item{display:grid;grid-template-columns:minmax(68px,.6fr) minmax(90px,1fr) minmax(0,1.8fr) 42px;gap:0 9px;text-align:left;width:100%;align-items:center;border-bottom:1px solid var(--lite);border-left:3px solid transparent;min-height:39px;font-size:13px;padding:6px}
.item span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.item .code,.item .itemdoi{font:12px/1.35 var(--mono)}.item .code{color:#315a74;font-weight:600}.item b{color:var(--teal);text-align:right}
.pager{justify-content:space-between;gap:8px;margin-top:13px}.pager small{text-align:center}#progress{padding:6px 0 8px;border-bottom:1px solid var(--rule)}
#detail{min-height:180px;overflow-wrap:anywhere}.k{font:600 12px/1.25 var(--mono);color:var(--teal);margin:14px 0 7px}
.pill{color:#28536b;background:#eaf0f4;font-size:12px;padding:2px 5px;margin-left:7px;display:inline-block;overflow-wrap:anywhere}
dl{margin:12px 0;display:grid;grid-template-columns:minmax(90px,.58fr) minmax(0,1.42fr);font-size:14px;line-height:1.4;gap:0 11px}
dt,dd{padding:8px 0;border-bottom:1px solid var(--lite);margin:0}dt{color:var(--mid)}dd{overflow-wrap:anywhere}.doi{font:13px/1.45 var(--mono)}
.jump{display:inline-block;padding:7px 13px;border-radius:3px;background:var(--teal);color:white;font-weight:600;text-decoration:none;font-size:14px;margin:5px 0}
details{margin-top:14px;padding:14px 0;font-size:14px;color:#3b5567}summary{font-weight:600;color:var(--blue);cursor:pointer}.empty{padding:12px 0;color:#546978;font-size:14px}
@media(max-width:1000px){.duo{grid-template-columns:1.15fr 1fr;gap:12px}.panel{padding:13px}.by{gap:4px;grid-template-columns:1.15fr .55fr .6fr 1.45fr .48fr .5fr}.by.head{font-size:11px}.by>span:first-child{font-size:12px}.filt{grid-template-columns:1.43fr .67fr 32px}.item{grid-template-columns:62px minmax(61px,1fr) minmax(55px,1.34fr) 28px;gap:6px}#counts>div{padding:9px 11px}#counts b{font-size:24px}.bar select{flex:auto}}
@media(max-width:866px){.duo{grid-template-columns:minmax(0,1fr)}#counts>div{flex-direction:column;align-items:flex-start}.by{min-height:34px}.item{min-height:42px}.title{margin-bottom:7px}.duo{gap:11px;margin-top:11px}}
@media(max-width:560px){main,nav{width:95%}.panel{padding:13px 11px}.top{padding:15px 3px}.top p{font-size:14px}h2{font-size:16px}nav>span{display:none}.overline{margin-bottom:5px}.by{font-size:12px;gap:3px;grid-template-columns:1.42fr .56fr .68fr 1.4fr .58fr .57fr;padding:6px 3px}.by.head,.by.head>span:first-child{font-size:10px}.by>span:first-child{font-size:11px}#counts{grid-template-columns:repeat(3,minmax(0,1fr))}#counts>div{padding:5px 7px;font-size:11px}#counts b{font-size:22px}#counts>div:nth-child(4){border-left:none}#counts>div:nth-child(n+4){border-top:1px solid var(--lite)}.item{grid-template-columns:55px minmax(70px,1fr) minmax(0,1.3fr) 26px;padding:5px 3px;font-size:12px;gap:4px}.item .code,.item .itemdoi{font-size:11px}.bar select{width:100%;flex-basis:100%}.bar button,.bar input,.bar select{font-size:16px}.filt{grid-template-columns:1.62fr .49fr 32px;gap:5px;min-height:38px;font-size:13px}dl{font-size:13px}#counts>div:last-child{grid-column:span 2}.legend{font-size:11px}}
@media print{body{background:white}main{width:100%}header{display:none}.duo{display:block}.panel{margin-top:15px;break-inside:avoid}.bar,.pager,.jump{display:none}*{print-color-adjust:exact}}
</style></head><body><header><nav><strong>NoticeTrace</strong><span id="sub"></span><a id="s" href="#methods"></a><button id="lang"></button></nav></header>
<main><div class="top"><div><div id="tag" class="overline"></div><h1 id="title"></h1><p id="lead"></p></div></div>
<div id="counts"></div><div class="duo">
<section class="panel"><div class="title"><b>A</b><h2 id="ta"></h2></div><div id="outlets"></div><div id="legend" class="legend"></div><p class="note" id="ha"></p></section>
<section class="panel"><div class="title"><b>B</b><h2 id="tb"></h2></div><div id="filters"></div><p class="box" id="hb"></p></section></div>
<div class="duo" id="records"><section class="panel">
<div class="title"><b>C</b><h2 id="tc"></h2></div>
<div class="bar"><input id="q" type="search" autocomplete="off"><select id="links"></select><button id="clear"></button></div>
<div id="progress" aria-live="polite"></div><div id="list"></div>
<div class="pager"><button id="prev"></button><small id="place"></small><button id="next"></button></div>
</section>
<section class="panel" id="row"><div class="title"><b>D</b><h2 id="td"></h2></div><div id="detail"></div></section></div>
<details id="methods"><summary id="summary"></summary><div id="method"></div></details>
<noscript>Open mentions.csv to read the data. 本报告需要 JavaScript，也可查阅数据表。</noscript>
</main>
<script id="dataset" type="application/json">%%DATA%%</script><script>
"use strict";
const $=k=>document.getElementById(k),params=new URLSearchParams(location.search);
const {stats,rows}=JSON.parse($('dataset').textContent),have=stats.snapshot_supplied;
const esc=x=>String(x).replace(/[&<>"']/g,k=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[k]));
const url=(u,title)=>'<a href="'+esc(u)+'" target="_blank" rel="noreferrer noopener">'+esc(title)+' ↗</a>';
const doi=d=>'<span class="doi">'+url('https://doi.org/'+encodeURIComponent(d).replaceAll('%2F','/'),d)+'</span>';
const n=x=>x.toLocaleString('en-US');
const by=(a,key)=>new Set(a.map(r=>r[key])).size;
const state=r=>!r.article_doi?'x':r.linked==='1'?'y':r.linked==='0'?'n':'u';
const facts=a=>{
 const mentioned=a.filter(r=>r.mentioned==='1'),d=mentioned.filter(r=>r.article_doi);
 return {stories:by(a,'item_url'),mentioned:mentioned.length,ids:d.length,hits:d.filter(r=>r.notices.length).length,
 y:mentioned.filter(r=>state(r)==='y').length,n:mentioned.filter(r=>state(r)==='n').length,
 u:mentioned.filter(r=>state(r)==='u').length,x:mentioned.filter(r=>state(r)==='x').length}
};
const all=facts(rows),outlets=[...new Set(rows.map(r=>r.outlet))].sort();
const groups=[rows,...outlets.map(k=>rows.filter(r=>r.outlet===k))],metrics=groups.map(facts);
let lang=params.get('lang')==='zh'||document.documentElement.lang==='zh'?'zh':'en';
const t=(a,b)=>lang==='zh'?b:a;
const fun={all:r=>true, candidate:r=>r.notices.length>0,hidden:r=>r.linked==='0'&&r.notices.length>0,doi:r=>!!r.article_doi,
 no_doi:r=>r.mentioned==='1'&&!r.article_doi,empty:r=>r.mentioned==='0',
 no_link:r=>r.linked==='0'&&!!r.article_doi,
 hint:r=>!!r.path_review,match:r=>r.resolver==='observed',miss:r=>r.resolver==='not_seen',unsure:r=>r.resolver==='unobserved'};
const filters=['all',...(have?['candidate','hidden']:[]),'doi','no_link','no_doi','empty',...(stats.html_pages?['hint','match','miss','unsure']:[])];
let outlet=0,kind=filters.includes(params.get('view'))?params.get('view'):'all',
 part=0,focus=params.get('item')||'',active=[],size=7;
function labels(){
 return {all:t('All coded rows','全部编码行'),candidate:t('With a notice candidate','有候选公告'),hidden:t('Candidate despite no link','无研究链接但有候选公告'),
 doi:t('Usable DOI input','可提交检索的 DOI'),no_doi:t('Missing or unsupported identifier','无标识符或格式不支持'),no_link:t('DOI supplied, link absent','有 DOI，未标出研究链接'),
 empty:t('No research recorded','未记录研究提及'),hint:t('Check path or trailing slash','复核路径或末尾斜杠'),
 match:t('Exact DOI anchor observed','见到完全相同的 DOI 解析链接'),miss:t('No exact DOI anchor in scope','可观察区域未见该解析链接'),unsure:t('DOI but page unobserved','有 DOI，页面不可观察')}
}
function write(k,v){$(k).textContent=v}
const mname=i=>i===0?t('All outlets','合计'):outlets[i-1]||t('Unspecified','媒体未填');
function renderHeader(){
 document.documentElement.lang=lang;
 const labelsTop={
  sub:t('Coded mentions','研究提及核对'),lang:t('中文','English'),s:t('Definitions','核对口径'),tag:t('News sample    /    Source coverage','新闻样本　/　来源覆盖'),
  title:t('Source coverage in coded news','新闻提及与来源链接覆盖'),
  lead:t('Compare the links recorded by coders with supplied DOIs'+(stats.html_pages?', observations in saved pages':'')+(have?' and later notice candidates':'')+'. Select an outlet, then a group of records.','对照人工记录的研究链接、明确填写的 DOI'+(stats.html_pages?'、保存网页中的实际链接':'')+(have?'和后续检索的候选公告':'')+'。选定媒体后，可继续查看具体记录。'),
  ta:t('Coverage by outlet','各媒体的来源覆盖'),tb:t('Select rows for review','筛选复核对象'),tc:t('Coded records','研究提及记录'),td:t('Evidence for this row','本条记录的依据'),
  clear:t('Reset','全部重置'),prev:t('← Prev','← 上页'),next:t('Next →','下页 →'),summary:t('Definitions, units and limits','统计单位、判定规则与限制'),
  ha:t('Bars divide mentions within each outlet. Missing or unsupported IDs stay in the denominator. A dash indicates no index run.','每条色带按该媒体的研究提及总数分段，缺失和不支持的标识符也在分母内。未进行检索时用短横线表示。')
 };
 for(const [k,v] of Object.entries(labelsTop))write(k,v);
 $('q').placeholder=t('DOI, URL or row ID','DOI、网址或记录号');$('q').setAttribute('aria-label',$('q').placeholder);
 $('links').setAttribute('aria-label',t('Coded link','研究链接编码'));
 let prior=$('links').value;
 $('links').innerHTML=[['',t('All link codes','全部链接情况')],['1',t('Link recorded','有研究链接')],['0',t('No link recorded','无研究链接')],['?',t('Link unknown','链接未判定')]].map(([k,z])=>'<option value="'+k+'">'+z+'</option>').join('');
 $('links').value=prior;
 $('counts').innerHTML=[[all.stories,t('Distinct stories','新闻篇数')],[all.mentioned,t('Mentions','研究提及')],[all.ids,t('DOI rows','有 DOI 的提及')],[stats.all.articles,t('Distinct DOIs','不同 DOI')],[have?all.hits:'–',t('Rows with candidates','有公告候选的提及')]].map(([v,z])=>'<div><b>'+n(v)+'</b><span>'+z+'</span></div>').join('');
 $('legend').innerHTML=['y','n','u','x'].map((k,i)=>'<span><i class="'+k+'"></i>'+[t('DOI + link','有 DOI 和链接'),t('DOI, no link','有 DOI 无链接'),t('DOI, link unclear','有 DOI 链接不明'),t('No usable DOI','无可用 DOI')][i]+'</span>').join('');
 $('method').innerHTML=t('<p>Each reference to a study is one coded input row. A story with no identified study contributes one no-mention row. DOIs are normalized, then searched once per distinct value. One DOI can serve multiple stories. A row may have several notice candidates and still count just once in the final column of A.</p><p>The coded link is a judgement from the input file. It can include links to a publisher or an intermediate page. HTML observations refer only to DOI resolver anchors in the saved article scope. A page unavailable or outside scope contributes no negative anchor result. A separate path hint requires an exact DOI or a possible final slash difference. Review manually. Never infer the intended DOI from a suffix alone.</p><p>An index may return no usable record. A candidate does not establish a reporting error. Filters in B apply to A’s current outlet. Search and the link selector further narrow only C. The input and the local report are not uploaded. Opening an external reference contacts its host.</p>',
 '<p>对一项研究的提及对应一个输入行。一篇新闻没有研究提及时保留一行。每个明确的 DOI 只需提交一次，同一个 DOI 可以对应不同新闻。每行可有多条候选公告，A 最后一列按有候选的行数计。</p><p>人工记录的链接可能通向出版社或中间页面。网页观察只比较已保存正文范围内的 DOI 解析链接。页面不可访问、正文范围不清或未提供时，不作未见链接的判断。其他网址中的 DOI 路径和末尾斜杠差异只作为复核线索，不能自行改写标识符。</p><p>索引可能没有可用记录。存在公告并不说明报道有误。B 根据 A 选中的媒体统计。搜索和链接筛选只在 C 内缩小范围。报告在本地处理，点击外部文献会访问相应网站。</p>');
}
function panels(){
 const heads=[t('Outlet','媒体'),t('Stories','新闻'),t('Mentions','提及'),t('Share of mentions','提及构成'),t('DOI','DOI'),t('Alerts','候选')];
 $('outlets').innerHTML='<div class="by head">'+heads.map(x=>'<span>'+x+'</span>').join('')+'</div>'+metrics.map((a,i)=>{
  const both=['y','n','u','x'],bar=both.map(k=>'<span class="'+k+'" style="width:'+(100*a[k]/(a.mentioned||1))+'%"></span>').join('');
  const k=t('Link / No link / Unknown / No DOI','有链接 / 无链接 / 未知 / 无 DOI')+' · '+both.map(k=>a[k]).join(' / ');
  return '<button class="by" data-index="'+i+'" aria-pressed="'+(i===outlet)+'"><span>'+esc(mname(i))+'</span><span>'+n(a.stories)+'</span><span>'+n(a.mentioned)+'</span><span class="stack" title="'+k+'" aria-label="'+k+'">'+bar+'</span><span>'+n(a.ids)+'</span><strong>'+(have?n(a.hits):'–')+'</strong></button>'
 }).join('');
 const a=groups[outlet],v=metrics[outlet],label=labels();
 $('filters').innerHTML=filters.map(k=>{
  const count=a.filter(fun[k]).length;
  return '<button class="filt" data-kind="'+k+'" aria-pressed="'+(k===kind)+'"><span>'+label[k]+'</span><span class="tiny"><i style="width:'+(100*count/a.length)+'%"></i></span><strong>'+n(count)+'</strong></button>'
 }).join('');
 write('hb',mname(outlet)+'　'+t(n(v.n)+' of '+n(v.ids)+' DOI rows had no research link recorded. '+(have?n(a.filter(fun.hidden).length)+' of these had a notice candidate.':'')+' Groups can overlap.',n(v.ids)+' 次带 DOI 的提及中，'+n(v.n)+' 次未标出研究链接。'+(have?'其中 '+n(a.filter(fun.hidden).length)+' 次有候选公告。':'')+'筛选项有交集。'));
}
function select(){
 const q=$('q').value.trim().toLowerCase().replace(/^https?:\/\/(dx\.)?doi\.org\//,''),l=$('links').value;
 active=groups[outlet].filter(r=>fun[kind](r)&&(!l||r.mentioned==='1'&&(r.linked||'?')===l)&&(!q||[r.item_id,r.item_url,r.identifier,r.article_doi,r.outlet,...r.notices.map(k=>k[0])].some(v=>v.toLowerCase().includes(q))));
 const weight=r=>r.notices.length?r.linked==='0'?0:1:r.path_review?2:3;
 active.sort((a,b)=>weight(a)-weight(b));
 const index=active.findIndex(a=>a.item_id===focus);
 if(index<0)focus=active[0]?.item_id||'';
 part=Math.floor(Math.max(0,index)/size);
 listing();
}
function listing(){
 const start=part*size,vis=active.slice(start,start+size);
 write('progress',mname(outlet)+' · '+labels()[kind]+' · '+t(n(active.length)+' rows',n(active.length)+' 行'));
 $('list').innerHTML=vis.map(r=>{
  const info=r.article_doi||r.identifier||(r.mentioned==='1'?t('No identifier','缺少标识符'):t('No mention','无研究提及'));
  return '<button class="item" aria-current="'+(r.item_id===focus)+'" data-item="'+esc(r.item_id)+'"><span class="code">'+esc(r.item_id)+'</span><span>'+esc(r.outlet||'–')+'</span><span title="'+esc(info)+'" class="itemdoi">'+esc(info)+'</span><b title="'+t('Notices','候选公告数')+'">'+esc(r.candidates||'–')+'</b></button>'
 }).join('')||'<p class="empty">'+t('No match. Choose a different filter or reset.','没有匹配项，请更改筛选或重置。')+'</p>';
 $('prev').disabled=part===0;$('next').disabled=start+size>=active.length;
 write('place',active.length?(start+1)+'–'+Math.min(active.length,start+size)+' / '+n(active.length):'0');
 const r=active.find(r=>r.item_id===focus);
 if(!r){$('detail').innerHTML='<p class="empty">'+t('Choose a row in C.','请在 C 中选择一行。')+'</p>';return}
 const field=(k,v)=>'<dt>'+k+'</dt><dd>'+v+'</dd>';
 let z='<p class="k">'+esc(r.item_id)+'　'+esc(r.published)+'</p><p>'+url(r.item_url,r.outlet||t('Story','新闻'))+'</p><dl>';
 const unknown=t('Unknown','未判定');
 z+=field(t('Research link','研究链接'),r.mentioned==='0'?t('No mention','未记录研究提及'):r.linked==='1'?t('Recorded','有链接'):r.linked==='0'?'<span class="orange">'+t('Absent in file','无链接')+'</span>':unknown);
 z+=field(t('Source ID','研究标识符'),r.article_doi?doi(r.article_doi):esc(r.identifier||'–'));
 const reason={not_supplied:t('No saved page','未提供网页'),unavailable:t('Unavailable','不可用'),identity_mismatch:t('Identity mismatch','身份不符'),invalid_utf8:t('Invalid encoding','编码异常'),ambiguous_scope:t('Ambiguous scope','正文范围不明确')};
 const resolve={observed:t('Exact match','完全相同'),no_doi:t('No usable DOI','没有可用 DOI'),not_seen:t('Not seen in the saved scope','已存正文范围未见'),unobserved:reason[r.page_state]||unknown};
 z+=field(t('Resolver anchor','DOI 解析链接'),resolve[r.resolver]);
 if(r.path_review){
  const keys={path_exact:t('DOI in another path','其他路径含相同 DOI'),path_slash:t('Another path adds a slash','其他路径多出末尾斜杠'),resolver_slash:t('Resolver adds a slash','解析链接多出末尾斜杠'),ambiguous:t('Both variants were supplied','已提供两种写法')};
  z+=field(t('Path to review','需核对路径'),'<span class="orange">'+r.path_review.split(';').map(k=>esc(keys[k])).join(' · ')+'</span>　'+esc(r.path_hosts));
 }
 z+=field(t('Notice candidates','公告候选'),!r.article_doi?t('Not eligible','未满足检索条件'):!have?t('Not queried here','尚未加入查询结果'):r.notices.length?r.notices.map(([d,k])=>doi(d)+'<span class="pill">'+esc(k)+'</span>').join('<br>'):t('None retrieved','未找到候选'));
 if(r.index_notes)z+=field(t('Lookup notes','索引记录'),esc(r.index_notes));
 z+='</dl>';
 if(have&&r.article_doi)z+='<a class="jump" id="jump" href="desk.html?lang='+lang+'&amp;item='+encodeURIComponent(r.item_id)+'">'+t('Review this row','进入本条工作表')+' →</a><p class="note">'+t('The worksheet opens with an exact ID filter. Save decisions before leaving.','打开后按记录号精确筛选。离开工作表前请保存决定。')+'</p>';
 if(r.path_review)z+='<p class="box">'+t('A path clue never changes a DOI. Check the exact target before use.','路径线索未改写 DOI，使用前要逐项核实。')+'</p>';
 $('detail').innerHTML=z
}
function refresh(){renderHeader();panels();select()}
$('lang').onclick=()=>{lang=lang==='en'?'zh':'en';refresh()};
$('outlets').onclick=e=>{
 const b=e.target.closest('button');if(!b)return;
 outlet=+b.dataset.index;focus='';panels();select();$('outlets').querySelector('[aria-pressed=true]').focus({preventScroll:true})
};
$('filters').onclick=e=>{
 const b=e.target.closest('button');if(!b)return;
 kind=b.dataset.kind;focus='';$('q').value='';$('links').value='';panels();select();
 $('filters').querySelector('[aria-pressed=true]').focus({preventScroll:true});
 if(innerWidth<867)$('records').scrollIntoView({block:'start'})
};
$('list').onclick=e=>{
 const b=e.target.closest('button');if(!b)return;
 focus=b.dataset.item;listing();$('list').querySelector('[aria-current=true]').focus({preventScroll:true});
 if(innerWidth<867)$('row').scrollIntoView({block:'start'})
};
$('q').oninput=$('links').onchange=()=>{focus='';select()};
$('clear').onclick=()=>{outlet=0;kind='all';focus='';$('q').value='';$('links').value='';refresh()};
function turn(step){const id=active[(part+step)*size];if(id){part+=step;focus=id.item_id;listing()}}
$('next').onclick=()=>turn(1);$('prev').onclick=()=>turn(-1);
refresh();
</script></body></html>"""
PAGE = present(PAGE, "mention")
