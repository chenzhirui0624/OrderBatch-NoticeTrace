"""Offline passage shortlist. A reader selects evidence explicitly before desk export."""

import html
import json
import re

from .interface import present


def render(data):
    # Preserve the original title in counts. Present plain text, never source HTML.
    data = dict(
        data,
        rows=[
            dict(r, title=re.sub(r"</?[A-Za-z][^<>]*>", "", html.unescape(r["title"])))
            for r in data["rows"]
        ],
    )
    payload = json.dumps(data, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return TEMPLATE.replace(
        "%%DATA%%", payload.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    )


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; base-uri 'none'; form-action 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>NoticeTrace | Locate</title>
<style>
:root{color-scheme:light;--ink:#172e43;--soft:#516677;--rule:#c9d5de;--deep:#145486;--paper:#fff;--shade:#f1f5f7;--jade:#106762;--amber:#93491b}
*{box-sizing:border-box}body{margin:0;font:16px/1.46 Arial,"PingFang SC",sans-serif;color:var(--ink);background:#eff3f5}
body,button,input,select{font-variant-numeric:tabular-nums}main{max-width:1170px;margin:auto;padding:0 28px 24px;background:var(--paper);min-height:100vh}
header,.row,.actions,.filters,nav,.caption,.item,.legend{display:flex;flex-wrap:wrap;align-items:center;gap:.55rem}
header,.row,nav,.caption,.item{justify-content:space-between}
header{padding:15px 0;border-bottom:2px solid var(--ink)}h1,h2,p{margin:0}
h1{font-size:21px;letter-spacing:-.4px}h1 span{color:var(--soft);margin-left:14px;font-size:17px;font-weight:400}
button,input,select{font:inherit;font-size:15px;background:white;color:var(--ink);padding:6px 10px;border:1px solid #a1b4c2;border-radius:4px;max-width:100%;min-width:0}
input[type=search]{flex:1 1 230px;width:100%}button,select{cursor:pointer}button:disabled{opacity:.52;cursor:default}button.primary,button[aria-pressed="true"]{background:var(--deep);border-color:var(--deep);color:white}
button:hover:enabled{border-color:var(--deep);box-shadow:0 0 0 1px var(--deep)}
button:focus-visible,input:focus-visible,select:focus-visible,a:focus-visible{outline:3px solid #da7d25;outline-offset:3px}
[hidden]{display:none!important}a{color:var(--deep);overflow-wrap:anywhere;text-underline-offset:3px}
#stats{font-weight:600;color:var(--soft);font-size:14px;margin:13px 0 7px}
.filters select{flex:0 1 205px}
#feedback{color:var(--amber);font-size:14px;min-height:1.45em;margin-top:5px}
main>section{display:grid;grid-template-columns:260px minmax(0,1fr);gap:27px;margin-top:1px}
aside{padding-right:14px;border-right:1px solid var(--rule);min-width:0}
nav{font-size:14.5px;padding-bottom:9px}nav button{min-width:38px;font-size:17px;padding:3px}
.list{overflow-y:auto;max-height:min(738px,73vh);border-top:1px solid var(--rule)}
.list button{display:block;width:100%;text-align:left;padding:10px 9px;border-radius:0;border:none;border-bottom:1px solid var(--rule);background:white}
.list button[aria-current=true]{background:#e7f2fa;box-shadow:inset 3px 0 0 var(--deep)}
.list strong{color:var(--deep);font-size:14px}
.list .cut{margin:3px 0;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;font-size:14.5px;overflow-wrap:anywhere}
.list small{color:var(--soft);font-size:13.5px}
article{min-width:0}h2{font:600 24px/1.2 Georgia,serif;margin:5px 0 8px;overflow-wrap:anywhere}
small,.muted,footer,.legend{color:var(--soft);font-size:14px}
#source{border-top:2px solid #284860;padding:10px 0}#source .label{color:var(--deep);font-size:14px;font-weight:600;letter-spacing:.3px}
#notices{background:var(--shade);padding:9px 12px;font-size:14px;overflow-wrap:anywhere}
#notices a{display:inline-block;margin-right:8px}
.caption{padding:14px 0 6px} .caption strong{font-size:17px}
#explain{font-size:15px;margin:2px 0 9px;color:#394f61}#explain.caution{color:var(--amber)}
.legend{padding:6px 0 9px;border-bottom:1px solid #839aab;gap:18px}
.legend i{display:inline-block;width:13px;height:6px;background:var(--deep);vertical-align:middle;margin:0 5px 2px 0}.legend i.jade{background:var(--jade)}
.choice{display:grid;grid-template-columns:70px minmax(0,1fr) 120px;gap:12px;align-items:center;padding:13px 0;border-bottom:1px solid var(--rule)}
.choice:last-child{border-bottom:1px solid #839aab}.choice strong{font-size:16px;overflow-wrap:anywhere}
.choice .identity{align-self:start;overflow-wrap:anywhere}.choice .identity small{display:block;color:var(--soft)}
.choice.marked{background:#f0faf8}.choice .name{color:var(--jade);font-weight:700}
.choice .barrow{display:grid;grid-template-columns:65px minmax(25px,1fr) 86px;align-items:center;gap:9px;font-size:14px}
.barrow span:last-child{text-align:right}.track{background:#e8edf0;height:6px}.bar{height:6px;background:var(--deep)}
.bar.jade{background:var(--jade)}.matched{margin-top:6px;color:#4d6274;overflow-wrap:anywhere;font-size:14px}.excerpt{font-size:15px;overflow-wrap:anywhere;margin:5px 0 3px}
#marked{margin-top:12px;color:var(--jade);font-weight:600;font-size:14px}
footer{border-top:1px solid var(--rule);margin-top:18px;padding-top:10px}
@media(max-width:785px){main{padding:0 13px 16px}main>section{display:block}aside{border:0;padding:0}.list{max-height:122px} .list .cut{-webkit-line-clamp:1}.list button[aria-current=true]{box-shadow:inset 3px 0 0 var(--deep)}.choice{grid-template-columns:61px minmax(0,1fr);gap:8px}.choice button{grid-column:2;width:max-content}.filters select{flex:auto;width:100%}.choice .barrow{grid-template-columns:57px minmax(20px,1fr) 69px;gap:5px;font-size:13px}h2{font-size:20px}#source{margin-top:12px}.actions{gap:6px}.actions button{padding:5px 6px;font-size:14px}.actions{gap:5px}.filters select{width:auto;flex:1}#stats{font-size:13px}.filters input{flex-basis:100%}button{min-height:36px}}
</style></head>
<body><main>
<header><h1>NoticeTrace<span id="heading"></span></h1><div class="actions">
<button id="save"></button><button id="open"></button><input id="file" type="file" accept=".json" hidden>
<button class="primary" id="export"></button><button id="lang"></button></div></header>
<div id="stats"></div>
<div class="filters"><label class="query-field"><input id="query" type="search" autocomplete="off" maxlength="512"></label><select id="filter"></select><button id="reset"></button></div>
<p role="status" aria-live="polite" id="feedback"></p>
<section>
<aside><nav><button id="prev">←</button><strong id="index"></strong><button id="next">→</button></nav>
<div class="list" id="list"></div></aside>
<article id="details"><div id="source"></div><div id="notices"></div>
<div class="caption"><strong id="compare"></strong><div class="actions"><button id="bm">BM25</button><button id="ov"></button></div></div>
<p id="explain"></p><div class="legend" id="legend"></div>
<div id="choices"></div><div class="row"><span id="marked"></span></div>
</article>
</section>
<footer id="foot"></footer>
</main>
<script type="application/json" id="data">%%DATA%%</script>
<script>
"use strict";
const el=id=>document.getElementById(id),data=JSON.parse(el("data").textContent),q=new URLSearchParams(location.search),rows=data.rows;
let zh=q.get("lang")==="zh",method="bm25",marked=new Set(),list=[],active=-1,dirty=false;
const txt=(a,b)=>zh?b:a;
const set=(k,v)=>el(k).textContent=v;
const node=(tag,value,style)=>{const a=document.createElement(tag);if(value!==undefined)a.textContent=value;if(style)a.className=style;return a};
const filters=()=>[
 ...(data.benchmark?[["tested",txt("Scored comparisons","纳入评价")],["other",txt("First choice differs","首选不一致")],["agree",txt("First choice agrees","首选一致")],["omitted",txt("Outside evaluation","未纳入评价")]]:[]),
 ...(data.native_jats?[["linked",txt("With explicit citations","有显式引文")],["unlinked",txt("No explicit citation","无显式引文")],["disagree",txt("First choice outside citations","首选不在显式引文处")]]:[]),
 ["all",txt("All source papers","全部论文")],["notices",txt("With notices","检出公告")],
 ["choices",txt("Multiple passages","有多个候选位置")],["different",txt("Different first choices","两种方法首选有别")],
 ["held",txt("BM25 withheld","BM25 未给首选")],["marked",txt("Selected for desk","已选入工作表")]];
const key=(n,p)=>String(n)+"|"+p;
const cur=(i)=>rows[i].choices.some(d=>marked.has(key(i,d.passage_id)));
const sid=(i,p)=>"Q"+String(i+1).padStart(4,"0")+"-"+p;
const fmt=(r)=>r.notices===""?txt("No lookup","未查索引"):r.links.length?txt(r.links.length+" notice(s)",r.links.length+" 条公告"):txt("No candidate","未检出公告");
function link(d){
 const a=node("a",d);a.href="https://doi.org/"+d.split("/").map(encodeURIComponent).join("/");a.target="_blank";a.rel="noopener noreferrer";return a;
}
function message(t){set("feedback",t)}
function count(){
 const n=rows.filter(r=>r.links.length).length;
 set("stats",(data.benchmark==="primers"||data.native_jats)?txt(rows.length+" document–reference queries    ·    "+n+" with notices    ·    "+marked.size+" passages selected", rows.length+" 组文献与参考文献　·　"+n+" 组检出公告　·　已选 "+marked.size+" 个位置"):txt(rows.length+" story–paper queries    ·    "+n+" with notices    ·    "+marked.size+" passages selected",
 rows.length+" 组报道与论文　·　"+n+" 组检出公告　·　已选 "+marked.size+" 个位置"));
 el("export").disabled=!marked.size;
}
function init(filter){
 document.documentElement.lang=zh?"zh-CN":"en";
 set("heading",data.benchmark==="excerpts"?txt("Published excerpts","已编码摘录"):data.benchmark==="sections"?txt("Masked sections","遮蔽后的小节"):(data.benchmark==="primers"||data.native_jats)?txt("XML paragraphs","XML 引文段落"):txt("Passage review","段落定位"));
 set("lang",txt("中文","English"));set("save",txt("Save selections","保存选择"));set("open",txt("Restore","载入选择"));
 set("export",txt("Export desk CSV","导出工作表 CSV"));set("reset",txt("Clear search","重置检索"));
 set("ov",txt("Shared terms","共有词数"));set("compare",txt("Compare candidate locations","比较候选位置"));
 const prompt=txt("Search story ID, paper title, DOI or notice","查找报道编号、题名、论文或公告 DOI");
 el("query").placeholder=prompt;el("query").setAttribute("aria-label",prompt);
 el("filter").setAttribute("aria-label",txt("Filter queries","筛选查询"));
 el("prev").setAttribute("aria-label",txt("Previous query","上一条"));el("next").setAttribute("aria-label",txt("Next query","下一条"));
 el("filter").replaceChildren(...filters().map(([id,label])=>new Option(label,id)));
 el("filter").value=filters().some(d=>d[0]===filter)?filter:"all";
 set("foot",txt("Scores apply only to the passages of this story and this paper title. Selection requires inspection. No judgement is made about the correction. Save before closing. Only DOI links leave this report.","每个得分只适用于当前报道与论文题名。核对原文后再手动选择。程序不判定是否需要更正。关闭前请保存选择，点击 DOI 会打开外部页面。"));
 count();
}
function collect(keep){
 const needle=el("query").value.toLowerCase().trim(), f=el("filter").value;
 list=rows.map((r,i)=>i).filter(i=>{
  const r=rows[i];
  if(needle && needle!==(r.story_id+" / "+r.article_doi).toLowerCase() && ![r.ref?.item_id||"",r.title,r.story_id,r.article_doi,...r.links.map(a=>a.notice_doi)].some(t=>t.toLowerCase().includes(needle)))return false;
  if(f==="linked")return r.cited.length>0;
  if(f==="unlinked")return !r.cited.length;
  if(f==="disagree")return r.cited.length&&r[method+"_first"]&&!r.cited.includes(r[method+"_first"]);
  if(f==="tested")return r.ref.eligible==="1";
  if(f==="omitted")return r.ref.eligible!=="1";
  if(f==="other"||f==="agree")return r.ref.eligible==="1"&&r.ref[method]===(f==="other"?"other":"assigned");
  if(f==="notices")return r.links.length>0;
  if(f==="choices")return r.choices.length>1;
  if(f==="different")return r.bm25_first!==r.overlap_first;
  if(f==="held")return !r.bm25_first;
  if(f==="marked")return cur(i);
  return true;
 });
 active=keep&&list.includes(active)?active:(list[0]??-1);
 menu();detail()
}
function menu(){
 const l=el("list");l.replaceChildren();
 for(const i of list){
  const r=rows[i],btn=node("button"),s=cur(i)?"✓ ":"";
  btn.dataset.id=i;btn.setAttribute("aria-current",String(i===active));
  btn.append(node("strong",s+r.story_id+(r.ref?.item_id?"   "+r.ref.item_id:"")+"   ·   "+fmt(r)),node("span",r.title||r.article_doi,"cut"),node("small",txt(r.choices.length+" candidate(s)",r.choices.length+" 个候选位置")));
  btn.onclick=()=>{active=i;detail();btn.focus({preventScroll:true})};l.append(btn)
 }
 if(!list.length)l.append(node("p",txt("No results. Clear the search or change the filter.","无匹配记录。请清空检索词或更改筛选条件。"),"muted"))
}
function bar(text,v,max,caption,style=""){
 const row=node("div",undefined,"barrow"),track=node("div",undefined,"track"),fill=node("div",undefined,"bar "+style);
 fill.style.width=(max?100*v/max:0)+"%";track.append(fill);
 row.append(node("span",text),track,node("span",caption));return row;
}
function detail(){
 const pos=list.indexOf(active),l=el("list");
 set("index",(pos+1)+" / "+list.length);
 el("prev").disabled=pos<=0;el("next").disabled=pos===list.length-1;
 el("details").hidden=active<0;if(active<0)return;
 const old=l.querySelector('[aria-current="true"]');
 if(old)old.setAttribute("aria-current","false");
 const nav=l.querySelector('[data-id="'+active+'"]');nav.setAttribute("aria-current","true");
 const loc=nav.getBoundingClientRect(),range=l.getBoundingClientRect();
 if(loc.top<range.top)l.scrollTop+=loc.top-range.top;
 else if(loc.bottom>range.bottom)l.scrollTop+=loc.bottom-range.bottom;
 const r=rows[active];
 const label=((data.benchmark==="primers"||data.native_jats)?txt("Document ","文献 "):txt("Story ","报道 "))+r.story_id+txt("   ·   Source paper","　·　来源论文");
 el("source").replaceChildren(node("div",label,"label"),node("h2",r.title||txt("No title provided","题名缺失")),link(r.article_doi));
 const note=el("notices");
 note.replaceChildren(node("strong",fmt(r)));
 for(const z of r.links){
  const row=node("div");row.append(link(z.notice_doi),node("span",z.route,"muted"));note.append(row)
 }
 if(!r.links.length)note.append(node("span",r.notices===""?txt("   ·   Attach a follow snapshot to see notice links.","　·　提供 follow 快照后可查看公告。"):txt("   ·   Check the index record if needed.","　·　必要时另核索引记录。"),"muted"));
 el("bm").setAttribute("aria-pressed",String(method==="bm25"));el("ov").setAttribute("aria-pressed",String(method==="overlap"));
 if(r.cited){
  const explicit=node("div",r.cited.length?txt("Explicit JATS citations ","XML 显式引用 "):txt("No explicit paragraph link. Inspect the article.","未找到可映射的段落引文，请检查原文。"),"reference");
  for(const pid of r.cited){
    const jump=node("button",pid,"jump");
    jump.setAttribute("aria-label",txt("Go to citation ","跳到引文 ")+pid);
    jump.onclick=()=>{const target=[...el("choices").children].find(n=>n.dataset.pid===pid);target.tabIndex=-1;target.scrollIntoView({block:"center"});target.focus({preventScroll:true})};
    explicit.append(jump);
  }
  note.append(explicit)
 }
 if(r.ref){
   const baseline=data.benchmark==="excerpts"?txt("Published coding","既有研究编码"):(data.benchmark==="primers"||data.native_jats)?txt("Citing paragraphs","显式引用段落"):txt("Section with link","来源链接所在小节");
   const summary=r.ref.eligible==="0"?txt("Excluded from the comparison","未计入比较"):({assigned:txt("First agrees","首选一致"),other:txt("First differs","首选不一致"),withheld:txt("No first choice","未给首选")})[r.ref[method]];
   const a=node("div",baseline+"   "+r.ref.assigned_ids+"   ·   "+summary);
   a.className="reference"+(r.ref[method]==="other"?" mismatch":"");
   note.append(a);
  }
 const current=r[method+"_state"],first=r[method+"_first"];
 const reasons={
  single:txt("There is only one candidate. Its match cannot establish a ranking.","只有一个候选位置，无法评估排序。"),
  unique:txt("First suggestion "+first+". Check the context before selecting.","首选为 "+first+"。请结合上下文复核后再选择。"),
  tie:txt("The highest score is tied. No first passage is nominated.","最高分并列，未指定首选。"),
  no_title:txt("No usable title terms. Compare all candidates manually.","缺少可用的题名词，请逐一核对。"),
  no_overlap:txt("No title terms matched. Check paraphrases and abbreviations.","没有相同的题名词，请核对转述和缩写。")
 };
 const shortlist=r[method+"_list"].split("|").filter(Boolean);
 set("explain",reasons[current]+(shortlist.length&&r.choices.length>1?txt("   Review list (up to two) ","　候选清单（至多两个） ")+shortlist.join(", "):""));
 el("explain").className=current==="unique"?"":"caution";
 const legend=el("legend");legend.replaceChildren();
 for(const [label,cls]of [["BM25",""],[txt("Shared title terms","共有题名词"),"jade"]]){
  const t=node("span");t.append(node("i",undefined,cls),label);legend.append(t)
 }
 legend.append(node("span",txt("Bars use separate maxima within this query.","两列分别以本次查询的最高值为满格。")));
 const bm=Math.max(...r.choices.map(d=>Number(d.bm25))),ov=Math.max(...r.choices.map(d=>Number(d.overlap)));
 const choices=[...r.choices].sort((x,y)=>Number(y[method])-Number(x[method])||x.passage_id.localeCompare(y.passage_id));
 const view=el("choices");view.replaceChildren();
 for(const d of choices){
  const id=d.passage_id,tag=key(active,id),on=marked.has(tag);
  const box=node("div",undefined,"choice"+(on?" marked":""));box.dataset.pid=id;
  const rank=d[method+"_position"];const left=node("div",undefined,"identity");
  if(r.cited?.includes(id))left.append(node("small",txt("Cited","有引文"),"name"));
  if(r.ref?.assigned_ids.split("|").includes(id))left.append(node("small",data.benchmark==="sections"?txt("Linked","含链接"):(data.benchmark==="primers"||data.native_jats)?txt("Cited","有引文"):txt("Coded","原编码"),"name"));
  left.append(node("strong",id),node("small",rank?txt("Rank ","名次 ")+rank:txt("Unranked","无名次")),node("small",d.tokens+txt(" tokens"," 词元")));
  const middle=node("div");
  middle.append(bar("BM25",Number(d.bm25),bm,Number(d.bm25).toFixed(4)),bar(txt("Terms","共有词"),Number(d.overlap),ov,d.overlap+" / "+r.title_terms,"jade"));
  const excerpt=data.text[r.story_id]?.[id];
  if(excerpt)middle.append(node("p",excerpt,"excerpt"));
  middle.append(node("p",d.matched.length?d.matched.join(" · "):txt("No shared term","无共有词"),"matched"));
  const btn=node("button",on?txt("✓ Selected","✓ 已选择"):txt("Select","选入工作表"));
  btn.setAttribute("aria-pressed",String(on));btn.setAttribute("aria-label",txt("Select passage ","选入位置 ")+id);
  btn.onclick=()=>{
   if(on)marked.delete(tag);else marked.add(tag);
   dirty=true;message("");count();
   if(el("filter").value==="marked"&&!cur(active))collect(true);
   else{menu();detail();el("choices").querySelector('[data-pid="'+id+'"] button').focus({preventScroll:true})}
  };
  box.append(left,middle,btn);view.append(box)
 }
 set("marked",Object.keys(data.text).length?txt("This local copy contains passage text. Share only with permission.","此文件含段落原文。请在获准范围内使用。"):txt("This copy shows term counts only. Verify the IDs against your source text.","此版本仅含题名与统计数据，请按编号核对原文。"));
}
function download(name,type,data){
 const a=document.createElement("a");a.download=name;a.href=URL.createObjectURL(new Blob([data],{type}));
 a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2500);
}
el("export").onclick=()=>{
 const fields=[["item_id","article_doi","locator","story_id","passage_id"]];
 rows.forEach((r,i)=>r.choices.forEach(p=>{
  const pid=p.passage_id;
  if(marked.has(key(i,pid)))fields.push([sid(i,pid),r.article_doi,r.story_id+" / "+pid,r.story_id,pid])
 }));
 if(fields.length>1)download("items.csv","text/csv;charset=utf-8","\ufeff"+fields.map(r=>r.map(v=>'"'+v.replaceAll('"','""')+'"').join(",")).join("\r\n")+"\r\n");
 message(txt("Export includes selected IDs only. Use Save selections for a later session.","工作表仅含已选标识和位置。若要稍后继续，请另存选择。"))
};
el("save").onclick=()=>{
 const obj={kind:"locate-1",identity:data.identity,selected:[...marked].sort()};
 download("locate-selections.json","application/json",JSON.stringify(obj,null,2)+"\n");
 dirty=false;message(txt("Selection file prepared. Verify the download before closing.","已生成选择文件，关闭前请检查下载。"))
};
el("open").onclick=()=>el("file").click();
el("file").onchange=async e=>{
 const f=e.target.files[0];e.target.value="";if(!f)return;
 try{
  const d=JSON.parse(await f.text());
  if(!d||d.identity!==data.identity||d.kind!=="locate-1"||!Array.isArray(d.selected))throw Error();
  const valid=new Set(rows.flatMap((r,i)=>r.choices.map(p=>key(i,p.passage_id))));
  if(!d.selected.every(t=>valid.has(t))||new Set(d.selected).size!==d.selected.length)throw Error();
  if(dirty&&!confirm(txt("Replace unsaved selections?","要覆盖尚未保存的选择吗？")))return;
  marked=new Set(d.selected);dirty=false;count();collect(true);
  message(txt("Selections restored.","选择已载入。"))
 }catch{message(txt("File does not match this review. Current selections were kept.","文件与当前批次不符。保留现有选择。"))}
};
el("query").oninput=()=>{message("");collect(false)};el("filter").onchange=()=>{message("");collect(false)};
el("reset").onclick=()=>{message("");el("query").value="";el("filter").value="all";collect(false)};
el("prev").onclick=()=>{active=list[list.indexOf(active)-1];detail()};el("next").onclick=()=>{active=list[list.indexOf(active)+1];detail()};
el("lang").onclick=()=>{zh=!zh;init(el("filter").value);message("");collect(true)};
el("bm").onclick=()=>{method="bm25";collect(true)};el("ov").onclick=()=>{method="overlap";collect(true)};
window.addEventListener("beforeunload",e=>{if(dirty){e.preventDefault();e.returnValue=""}});
init(q.get("view")||(data.benchmark?"tested":"all"));el("query").value=(q.get("q")||"").slice(0,512);collect(false);
</script></body></html>"""
TEMPLATE = present(TEMPLATE, "locate")
