"""Local browser view of a target comparison. Does not alter the publisher record."""

import json

from .interface import present


def render(genres, comparisons, signals=(), titles=()):
    lookup = {}
    for row in titles:
        lookup.setdefault(row["file"], []).append(row)
    extra = {}
    for row in signals:
        extra.setdefault(row["file"], []).append(row)

    def combined(row, other):
        items = extra.get(row["file"], [])
        return dict(
            row,
            **other,
            title_observations=json.dumps(
                lookup.get(row["file"], []), ensure_ascii=False, separators=(",", ":")
            ),
            identifier_states=" | ".join(t["identifier_state"] for t in items),
            relations=json.dumps(items, ensure_ascii=False, separators=(",", ":")),
        )

    data = json.dumps(
        [combined(row, other) for row, other in zip(genres, comparisons)],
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
<title>NoticeTrace · Link evidence</title>
<style>
:root{--ink:#132e47;--text:#27435e;--muted:#4c6478;--line:#c8d6e0;--soft:#eef4f8;--navy:#204f76;--teal:#076b63;--red:#9a4313;--purple:#665298;color-scheme:light}
*{box-sizing:border-box}body{margin:0;background:#eff3f7;color:var(--ink);font:15px/1.45 Arial,"PingFang SC",sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1290px;padding:0 25px 24px;margin:auto;background:#fff;min-height:100vh}
header,.top,.toolbar,.band,.leg{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}header{padding:15px 0 11px;border-bottom:2px solid var(--ink)}
.brand{display:flex;align-items:center;gap:10px;font-size:18px;color:var(--muted)}.brand b{font-size:24px;letter-spacing:-.8px;color:var(--ink)}.brand svg{width:30px;height:27px}
button,input,select{font:inherit;color:var(--ink);border:1px solid #a9bbc9;padding:6px 11px;background:#fff;border-radius:4px;cursor:pointer}input{cursor:text;min-width:0;flex:1}
button:hover{background:#eef6fb}button:focus-visible,select:focus-visible,input:focus-visible,a:focus-visible{outline:3px solid #f0a145;outline-offset:2px}
#export{background:var(--navy);color:#fff;border-color:var(--navy)}
a{overflow-wrap:anywhere;color:#135888;text-underline-offset:3px}small,footer,.small{color:var(--muted);font-size:14px}
[hidden]{display:none!important}.stats{display:grid;grid-template-columns:repeat(6,1fr);border-bottom:1px solid var(--line)}
.stats button{min-width:0;border:0;border-bottom:3px solid transparent;border-radius:0;text-align:left;padding:10px 14px;line-height:1.3;background:#fff}
.stats button+button{border-left:1px solid var(--line)}.stats button[aria-pressed=true]{background:var(--soft);border-bottom-color:var(--navy)}
.stats button:hover{background:#f3f7f9}.stats b{display:block;color:var(--navy);font-size:25px}.stats .warn b{color:var(--red)}
.columns{display:grid;grid-template-columns:minmax(0,36fr) minmax(0,64fr);margin-top:20px;gap:25px}
aside,article{min-width:0}.top h2,h2{margin:0 0 7px;font-size:18px;letter-spacing:-.25px}.scroller{height:440px;overflow-y:auto;border-block:1px solid var(--line)}
#search{width:100%;margin:0 0 10px;padding:9px 12px}
.item{border:0;border-radius:0;display:block;width:100%;margin:0;text-align:left;padding:11px 10px;border-bottom:1px solid var(--line);border-left:4px solid transparent;overflow-wrap:anywhere}
.item[aria-pressed=true]{background:#eaf3fb;border-left-color:var(--navy)}.item b{font:600 14px/1.35 ui-monospace,Menlo,monospace;color:var(--navy)}
.brief{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;margin-top:5px}
.hot{color:var(--red);font-weight:bold}.good{color:var(--teal)}#id{font:600 14px/1.3 ui-monospace,Menlo,monospace;color:var(--navy)}
article h1{font:600 21px/1.25 Georgia,"Songti SC",serif;margin:9px 0 8px;overflow-wrap:anywhere}
article,footer{overflow-wrap:anywhere}.band{margin:12px 0 0;justify-content:flex-start;gap:7px 20px}
.notice{border-left:3px solid #b5571b;background:#fcf4e9;padding:8px 12px;margin:10px 0;color:#713612}
.meta{display:grid;grid-template-columns:28% 1fr;margin-top:12px;border-top:1px solid #849eb2}.meta>*{padding:6px 10px;border-bottom:1px solid var(--line)}
.meta span{color:var(--muted);background:#f3f6f8}.meta b{font-weight:400}.leg{margin:10px 0;color:var(--muted)}
.paths{display:grid;grid-template-columns:1fr 42px 1fr 42px 1fr;align-items:center;gap:4px;font-size:14px}
.paths a{padding:8px 5px;display:block;background:#eef3f8;text-align:center}.paths a:first-child{background:#eeeaf6}.paths a:last-child{background:#e1f2ec}
.paths i{text-align:center;font-size:24px;color:var(--navy);font-style:normal}.paths i:nth-child(2){color:var(--purple)}
#detail h2{margin-top:16px;font-size:16px}.help,footer{margin:13px 0 0;padding-top:10px;border-top:1px solid var(--line)}
footer{font-size:14px}h3{font-size:16px}
@media(max-width:830px){main{padding:0 14px 16px}.columns{display:block;margin-top:10px}article{margin-top:17px}.stats button{font-size:13px;padding:6px}.stats b{font-size:19px}.stats{grid-template-columns:repeat(3,1fr)}.scroller{height:175px}.brand{font-size:15px}.paths{display:flex;flex-direction:column}.paths i{transform:rotate(90deg);line-height:1.1}article h1{font-size:19px}.meta{grid-template-columns:36% 1fr}.meta>*{padding:6px}.toolbar{gap:6px}}
@media print{aside,.toolbar,.stats,footer{display:none}.columns{display:block}}
.evidence{border-top:1px solid #b8cddd;margin-top:12px;padding-top:7px}
.evidence .band{background:#eaf3f7;padding:6px 9px;gap:5px;margin-top:5px}
.evidence .slot{display:grid;grid-template-columns:112px minmax(0,1fr) minmax(105px,auto);align-items:baseline;gap:9px;padding:7px 9px;border-bottom:1px solid #d6e1e7}
.slot b{overflow-wrap:anywhere;font-weight:400}.slot small:last-child{color:#345067;font-variant-numeric:tabular-nums}
@media(max-width:830px){.evidence .slot{grid-template-columns:1fr;gap:3px}}
.compare-titles{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(280px,100%),1fr));gap:10px}
.compare-titles section{border:1px solid var(--line);padding:10px;font-size:14px}
.compare-titles h3{font-size:14px;margin:0 0 4px}.compare-titles p{font:16px/1.35 Georgia,serif;margin:7px 0 1px}
.compare-titles section[data-state=different]{border-top:3px solid #ba591c}
.compare-titles section[data-state=equal]{border-top:3px solid var(--teal)}
</style></head>
<body><main><header><div class="brand"><svg viewBox="0 0 30 27" aria-hidden="true"><path d="M3 3H13V13H26V23M3 23H13V13" fill="none" stroke="#215d8c" stroke-width="2.7"/><g fill="#183b5a"><circle cx="3.5" cy="3.5" r="3.2"/><circle cx="3.5" cy="23.5" r="3.2"/><circle cx="26" cy="23" r="3.2"/></g><rect x="10" y="10" width="6" height="6" fill="white" stroke="#087569" stroke-width="2"/></svg><b>NoticeTrace</b><span id="name"></span></div>
<div class="toolbar"><button id="lang"></button><button id="print"></button><button id="export"></button></div></header>
<div class="stats" id="stats"></div><div class="columns"><aside>
<div class="top"><h2 id="docs"></h2><span id="num" class="small" role="status"></span></div>
<input type="search" id="search"/><div class="scroller" id="list"></div></aside><article id="detail" aria-live="polite"></article></div>
<footer id="guide"></footer></main><script type="application/json" id="payload">%%DATA%%</script>
<script>
'use strict';
const $=s=>document.getElementById(s),esc=s=>String(s??'').replace(/[<>&'"]/g,c=>'&#'+c.charCodeAt(0)+';'),set=(k,v)=>$(k).textContent=v;
let zh=document.documentElement.lang==='zh',filter='all',current=-1;
const t=(a,b)=>zh?b:a, rows=JSON.parse($('payload').textContent);
const urls=(u,txt)=>{try{if(['https:','http:'].includes(new URL(u).protocol))return '<a target="_blank" rel="noreferrer noopener" href="'+esc(u)+'">'+esc(txt)+'</a>'}catch{}return esc(txt)};
const doi=s=>s?urls('https://doi.org/'+encodeURIComponent(s).replace(/%2F/gi,'/'),s):'—',parts=s=>s?s.split(' | '):[];
const linked=s=>parts(s).map(doi).join('<br>')||'—';
const signals=['label_without_typed_pair','other_genre','incomplete_pair'];
const sig=r=>signals.includes(r.flag),diff=r=>['partial','disjoint'].includes(r.target_state);
const checkId=r=>parts(r.identifier_states).some(k=>!['same_doi','link_only'].includes(k));
const tests={all:r=>true,genre:sig,different:diff,via:r=>!!r.via_notice,unseen:r=>r.target_state==='unobserved',ids:checkId};
const order=rows.map((r,i)=>i).sort((i,j)=>{
 const priority=r=>checkId(r)?-1:sig(r)?0:diff(r)?1:r.target_state==='observed_only'?2:r.target_state==='unobserved'?3:4;
 return priority(rows[i])-priority(rows[j])||i-j
});
const accepted=()=>{const q=$('search').value.toLowerCase().trim();return order.filter(i=>tests[filter](rows[i])&&Object.values(rows[i]).join(' ').toLowerCase().includes(q))};
function kind(s){return ({
 other_genre:t('Another genre named','文字指向其他类型'),
 label_without_typed_pair:t('Label without typed pair','更正标签缺少结构化关联'),
 incomplete_pair:t('Incomplete pair','关联不完整'),
 no_label:t('No genre label','无类型文字'),
 no_rule_trigger:t('No genre signal','未触发类型规则'),
 unreadable:t('Unreadable XML','XML 无法解析'),
 outside_profile:t('Unsupported XML','不支持的 XML 文档'),
 unobserved:t('No observed target','未提供网页目标'),
 observed_only:t('Observed only','仅网页有目标'),
 same:t('Same targets','目标相同'),
 partial:t('Partial overlap','部分重叠'),
 disjoint:t('Different targets','目标不同')
})[s]||s}
function detail(){
 if(current<0){$('detail').innerHTML='<h2>'+t('No matching documents','没有匹配的文献')+'</h2>';return}
 const r=rows[current],meta=(a,b)=>'<span>'+esc(a)+'</span><b>'+b+'</b>';
 let out='<div class="top"><span id="id">'+esc(r.file)+'</span><div>'+doi(r.document_doi)+'</div></div><h1>'+esc(r.title||r.file)+'</h1>';
 out+='<div class="band"><span class="'+(sig(r)?'hot':'small')+'">'+esc(kind(r.flag))+'</span><span class="'+(diff(r)?'hot':r.target_state==='same'?'good':'small')+'">'+esc(kind(r.target_state))+'</span></div>';
 if(sig(r))out+='<div class="notice">'+t('Check how the publisher describes this document before using the XML relation.','请先核查出版页标明的文献类型，再决定是否采用 XML 关联。')+'</div>';
 const xml=[...parts(r.shared),...parts(r.only_xml)].sort().join(' | '),web=[...parts(r.shared),...parts(r.only_observed)].sort().join(' | ');
 out+='<div class="meta">'+meta(t('Document type','文献类型'),esc(r.document_type||'—'))+meta(t('XML subjects','XML 主题'),esc(r.subjects||'—'))+meta(t('Relation types','关系类型'),esc(r.relation_types||'—'))+meta(t('Typed XML target','XML 更正目标'),linked(xml))+meta(t('Observed target','网页链接目标'),linked(web))+meta(t('Evidence','网页证据'),parts(r.source_urls).map((u,i)=>urls(u,t('Open source ','查看来源 ')+(i+1)+' ↗')).join(' · ')||'—')+'</div>';
 if(r.via_notice){
  out+='<h2>'+t('Another notice on the path to this paper','途经另一份公告的路径')+'</h2><div class="leg small">'+t('Page link → followed by one explicit XML link','网页按钮 → 再沿一条明确的 XML 关系到达原文')+'</div>';
  for(const path of parts(r.via_notice)){
   const [n,a]=path.split(' -> ');out+='<div class="paths">'+doi(r.document_doi)+'<i>→</i>'+doi(n)+'<i>→</i>'+doi(a)+'</div>';
  }
 }
 const ids=JSON.parse(r.relations);
 if(ids.length){
  const choice=k=>({same_doi:t('DOIs agree','两处 DOI 一致'),different_doi:t('DOIs differ','两处 DOI 不同'),same_pmid:t('PMID maps to the embedded DOI','PMID 与内嵌 DOI 对应'),different_pmid:t('PMID maps to another DOI','PMID 对应另一个 DOI'),unresolved_pmid:t('PMID unresolved','PMID 未解析'),link_only:t('Link DOI only','只有链接 DOI'),mapped_only:t('Mapped PMID only','只有可映射的 PMID'),embedded_only:t('Embedded DOI only','只有内嵌 DOI'),unavailable:t('No usable identifier','无可用标识符')})[k];
  const status=s=>({limited_lookup:t('Incomplete lookup','检索有限'),no_candidate:t('No link found','未检出关联'),not_queried:t('Not queried','未查询')})[s]||s||'—';
  const slot=(a,b,c)=>'<div class="slot"><small>'+esc(a)+'</small><b>'+b+'</b><small>'+esc(status(c))+'</small></div>';
  out+='<section class="evidence"><h2>'+t('Identifiers within each XML relation','逐条查看 XML 关系中的标识符')+'</h2>';
  for(const x of ids){
    out+='<div class="band"><b>'+t('Relation ','关系 ')+esc(x.position)+'</b><b class="'+(x.identifier_state.startsWith('different')?'hot':'')+'">'+esc(choice(x.identifier_state))+'</b></div>';
    if(x.pmid){out+=slot('xlink:href',urls('https://pubmed.ncbi.nlm.nih.gov/'+x.pmid+'/', 'PMID '+x.pmid),'');if(x.mapped_doi)out+=slot(t('MED mapping','MED 映射'),doi(x.mapped_doi),x.link_routes)}
    else out+=slot('xlink:href',doi(x.href_doi),x.link_routes);
    if(x.object_dois)parts(x.object_dois).forEach((v,k)=>out+=slot('object-id',doi(v),parts(x.object_routes)[k]));else out+=slot('object-id','—','');
  }
  out+='<p class="small">'+t('The last column shows which index returned this notice from the candidate DOI. The original link is preserved.','末列表示从候选 DOI 检出该公告的索引。软件保留原始关联。')+'</p></section>';
 }
 const cues=JSON.parse(r.title_observations);
 if(cues.length){
  out+='<h2>'+t('Titles for the candidate identifiers','候选标识符对应的论文题名')+'</h2><div class="compare-titles">';
  for(const x of cues){
   const label=({equal:t('Same normalized title','规范化后题名相同'),different:t('Different title','题名不同'),insufficient:t('Insufficient text','可比文字不足'),not_supplied:t('Title unavailable','未提供题名')})[x.title_state];
   out+='<section data-state="'+esc(x.title_state)+'"><h3>'+esc(label)+'</h3>'+doi(x.candidate_doi)+'<p>'+esc(x.candidate_title||'—')+'</p></section>'
  }
  out+='</div><p class="small">'+t('Compare with the heading above after removing one correction prefix. Similar wording alone cannot establish the target.','移除一个更正前缀后，与上方标题进行比较。仅凭措辞相似无法确定公告所指的论文。')+'</p>';
 }
 out+='<div class="help small">'+t('XML and observed links are kept separate. Open each source to judge what the link means.','两种来源分别保留。请查阅原始材料，判断每条链接的具体含义。')+'</div>';
 $('detail').innerHTML=out;
}
function list(){
 const ids=accepted();if(!ids.includes(current))current=ids[0]??-1;
 set('num',ids.length+' / '+rows.length);
 $('export').disabled=!ids.length;$('print').disabled=!ids.length;
 $('list').innerHTML=ids.map(i=>{
   const r=rows[i];return '<button class="item" data-row="'+i+'" aria-pressed="'+(i===current)+'"><div class="top"><b>'+esc(r.file)+'</b><small class="'+(sig(r)||diff(r)?'hot':'')+'">'+esc(kind(sig(r)?r.flag:r.target_state))+'</small></div><span class="brief">'+esc(r.title||r.document_doi||'—')+'</span></button>'
 }).join('');
 detail()
}
function view(){
 document.documentElement.lang=zh?'zh':'en';
 set('name',t('Link evidence','文献关联核查'));set('docs',t('Documents','文献清单'));set('lang',t('中文','English'));
 set('export',t('Export selection','导出筛选结果'));set('print',t('Print evidence','打印当前证据'));
 $('search').placeholder=t('Search title, DOI or file','检索题名、DOI 或文件名');$('search').setAttribute('aria-label',$('search').placeholder);
 const labels=[t('All documents','全部文献'),t('Genre signals','类型待核'),t('Targets differ','目标有差异'),t('Via another notice','经由其他公告'),t('No observation','无目标记录'),t('Other ID cases','标识符需核查')];
 $('stats').innerHTML=Object.entries(tests).map(([k,fn],i)=>'<button data-filter="'+k+'" class="'+([1,2].includes(i)?'warn':'')+'" aria-pressed="'+(filter===k)+'"><b>'+rows.filter(fn).length+'</b>'+labels[i]+'</button>').join('');
 set('guide',t('Filters overlap. Differences compare two nonempty target sets. A missing observed link is not proof that the page lacks one. Only explicitly supplied observations are considered.','各筛选条件可能重叠。只有两边都提供目标时才比较差异。没有网页目标记录不能证明页面缺少链接。此处只采用输入资料中的观察。'));
 list()
}
$('lang').onclick=()=>{zh=!zh;view()};
$('stats').onclick=e=>{const b=e.target.closest('[data-filter]');if(b){filter=b.dataset.filter;current=-1;$('search').value='';$('list').scrollTop=0;view()}};
$('search').oninput=()=>{current=-1;$('list').scrollTop=0;list()};
$('list').onclick=e=>{const b=e.target.closest('[data-row]');if(!b)return;current=+b.dataset.row;for(const el of $('list').querySelectorAll('.item'))el.setAttribute('aria-pressed',el===b);detail()};
$('print').onclick=()=>window.print();
$('export').onclick=()=>{
 const ids=accepted();if(!ids.length)return;
 const keys=Object.keys(rows[0]),quote=s=>{s=String(s);if(/^\s*[=+\-@]/.test(s))s="'"+s;return '"'+s.replace(/"/g,'""')+'"'};
 const csv=[keys,...ids.map(i=>keys.map(k=>rows[i][k]))].map(a=>a.map(quote).join(',')).join('\r\n')+'\r\n';
 const a=document.createElement('a'),url=URL.createObjectURL(new Blob(['\ufeff'+csv],{type:'text/csv;charset=utf-8'}));a.href=url;a.download='target-evidence.csv';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),3000)
};
view();
</script></body></html>"""
TEMPLATE = present(TEMPLATE, "target")
