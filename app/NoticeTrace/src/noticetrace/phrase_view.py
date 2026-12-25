"""Offline bilingual review of analyst-supplied pairs of phrases."""

import json

from .interface import present


def render(rows, spans):
    data = json.dumps([rows, spans], separators=(",", ":"), ensure_ascii=True)
    return PAGE.replace(
        "%%PAYLOAD%%", data.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    )


PAGE = r"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';script-src 'unsafe-inline';style-src 'unsafe-inline';base-uri 'none'">
<title>NoticeTrace · Phrases</title>
<style>
*{box-sizing:border-box}body{font:16px/1.5 Arial,"PingFang SC",sans-serif;color:#193650;background:#eef3f6;margin:0;font-variant-numeric:tabular-nums}
main{max-width:1184px;margin:auto;background:white;padding:22px 28px;min-height:100vh}
header,.options,.sources,.pair,.sub{display:flex;gap:12px;align-items:center;flex-wrap:wrap}
header{border-bottom:2px solid #163456;justify-content:space-between;padding-bottom:14px}header b{font-size:24px;letter-spacing:-.8px;margin-right:16px}
.options{margin:18px 0}button,input,select{font:inherit;background:#fff;border:1px solid #92aabb;padding:7px 13px;color:#153553;border-radius:4px;cursor:pointer;max-width:100%}input{cursor:text}
button:hover,button:focus-visible{background:#edf5ff}:focus-visible{outline:3px solid #d07f31;outline-offset:1px}
small,footer,.hint{color:#496176;font-size:14px}.options span{margin-left:auto}
.layout{display:grid;grid-template-columns:minmax(0,31fr) minmax(0,69fr);gap:26px}
aside{max-height:570px;overflow:auto;border-block:1px solid #ccd7e3}
aside button{border:0;border-left:4px solid transparent;border-bottom:1px solid #c6d5df;border-radius:0;width:100%;padding:13px;text-align:left;overflow-wrap:anywhere}
aside button[aria-pressed=true]{background:#eaf2fa;border-left-color:#235887}
aside small{float:right}aside b,.id{font:600 14px/1.5 ui-monospace,Menlo,monospace}
aside span{display:block;margin-top:3px}article{overflow-wrap:anywhere;min-width:0}h1{font:600 26px/1.25 Georgia,"Songti SC",serif;margin:8px 0 16px}
.sources{gap:5px;font-size:14px;margin-bottom:15px}.sources a{display:block;color:#165183;text-decoration-thickness:1px;text-underline-offset:3px}
.sources>*{flex:1 0 100%}.sources a b{display:inline-block;width:90px;color:#193650}.pair{align-items:stretch}
.pair section{flex:1;min-width:150px;padding:12px 14px;background:#faf1e7;color:#88390f;border-top:2px solid #b65c24}
.pair section+section{background:#e5f4f1;color:#00665f;border-color:#09746b}.pair p{margin:8px 0 1px;font-size:17px}
.sub{justify-content:space-between;margin-top:12px;padding:8px 0}table{border-collapse:collapse;width:100%;font-size:14px}th,td{text-align:left;padding:8px 4px;border-block:1px solid #c6d5df}
footer{border-top:1px solid #b7c9d6;margin-top:24px;padding-top:14px}strong{color:#88390f}
@media(max-width:760px){main{padding:15px}.layout{display:block}aside{max-height:146px;margin-bottom:20px}.pair{display:block}.pair section{margin-bottom:10px}table{font-size:12px}.options>*{width:100%}}
@media print{button,aside,.options{display:none}.layout{display:block}main{padding:0}}
</style>
<main>
<header><div><b>NoticeTrace</b><span id="title"></span></div><div><button id="lang"></button> <button id="print"></button></div></header>
<div class="options"><input type="search" id="q"><select id="filter"></select><span id="size"></span></div>
<div class="layout"><aside id="list"></aside><article id="detail" aria-live="polite"></article></div>
<footer id="foot"></footer>
</main>
<script>
'use strict';
const [rows,spans]=%%PAYLOAD%%,$=s=>document.getElementById(s),e=v=>String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
let zh=false,focus=null;
const t=(en,cn)=>zh?cn:en, yn=v=>v==='yes'?t('Yes','是'):t('No','否');
const states=()=>({all:t('All comparisons','全部核对'),before:t('Earlier wording only','只见原表述'),after:t('Revised wording only','只见修订表述'),both:t('Both wordings','两种表述均出现'),neither:t('Neither wording located','两种表述均未定位')});
const doi=v=>'https://doi.org/'+v.split('/').map(encodeURIComponent).join('/');
function link(title,url,label){return '<a rel="noopener noreferrer" target="_blank" href="'+e(url)+'"><b>'+e(title)+'</b>'+e(label)+'</a>'}
function display(){
 const s=states(),q=$('q').value.trim().toLowerCase(),f=$('filter').value;
 const eligible=rows.filter(r=>(f==='all'||r.result===f)&&Object.values(r).some(x=>x.toLowerCase().includes(q)));
 if(!eligible.includes(focus))focus=eligible[0];
 $('size').textContent=eligible.length+' / '+rows.length+' '+t('probes','组短语');
 $('list').innerHTML=eligible.map(r=>'<button data-i="'+rows.indexOf(r)+'" aria-pressed="'+(focus===r)+'"><small>'+e(r.published)+'</small><b>'+e(r.item_id)+'</b><span>'+s[r.result]+'</span></button>').join('');
 const r=focus;if(!r){$('detail').textContent=t('No matching records','未找到对应记录');return}
 const pos=spans.filter(a=>a.probe_id===r.probe_id);
 const doc=link(t('Page','页面'),r.item_url,new URL(r.item_url).hostname+' · '+r.published)+link(t('Paper','论文'),doi(r.article_doi),r.article_doi)+link(t('Notice','公告'),doi(r.notice_doi),r.notice_doi);
 const side=(title,n,phrase)=>'<section><b>'+title+' · '+e(n)+'</b><p>'+e(phrase)+'</p></section>';
 const cols=[t('Paragraph','段落'),t('Version','版本'),t('Start / end','起止位置'),t('DOI link¹','链接¹'),t('Nested²','内嵌²')];
 const table=pos.length?'<table><thead><tr>'+cols.map(a=>'<th>'+a+'</th>').join('')+'</tr></thead><tbody>'+pos.map(a=>'<tr><td>'+e(a.paragraph)+'</td><td>'+(a.version==='before'?t('Earlier','原'):t('Revised','修订'))+'</td><td>'+e(a.start)+' / '+e(a.end)+'</td><td>'+yn(a.linked)+'</td><td>'+(a.nested==='yes'?'<strong>'+yn(a.nested)+'</strong>':yn(a.nested))+'</td></tr>').join('')+'</tbody></table>':'';
 $('detail').innerHTML='<div class="id">'+e(r.item_id)+' · '+e(r.probe_id)+'</div><h1>'+s[r.result]+'</h1><div class="sources">'+doc+'</div><div class="pair">'+side(t('Earlier','原表述'),r.prior,r.before)+side(t('Revised','修订表述'),r.revised,r.after)+'</div><div class="sub"><small>'+e(r.paragraphs)+' '+t('paragraphs searched','段已检索')+'</small><small>'+e(r.nested)+' '+t('nested matches excluded','处内嵌匹配已排除')+'</small></div>'+table+'<p class="hint">'+t('¹ The paragraph also links to the paper via a DOI resolver. ² A shorter phrase inside the other phrase remains visible here and is excluded from the counts above.','¹ 同段含指向该论文的 DOI 解析链接。² 较短表述完全包含在另一表述中，保留位置，未计入上方次数。')+'</p>';
}
function render(){
 document.documentElement.lang=zh?'zh-CN':'en';
 $('title').textContent=t('Wording in cited passages','报道中的文字核对');
 $('lang').textContent=t('中文','English');$('print').textContent=t('Print','打印');
 $('q').placeholder=t('Page, DOI or wording','查找页面、DOI 或表述');$('q').setAttribute('aria-label',$('q').placeholder);
 const last=$('filter').value||'all';
 $('filter').innerHTML=Object.entries(states()).map(([k,v])=>'<option value="'+k+'">'+v+'</option>').join('');
 $('filter').value=last;$('filter').setAttribute('aria-label',t('Wording result','核对结果'));
 $('foot').textContent=t('Exact search of supplied phrases in saved HTML paragraphs after case folding and whitespace normalization. Positions count Unicode code points from zero and exclude the end. An absent string may be paraphrased or outside the search area. Examine context before making an editorial decision. Source links open current pages.','在已存 HTML 的段落中核对给定短语，统一大小写和空白。位置按标准化后的 Unicode 码点从 0 计数，不含结束位置。改写或范围外的内容可能无法命中。作编辑判断前需回看语境，外链打开的是当前页面。');
 display()
}
$('q').oninput=$('filter').onchange=display;$('print').onclick=()=>window.print();$('lang').onclick=()=>{zh=!zh;render()};
$('list').onclick=ev=>{const b=ev.target.closest('button');if(b){focus=rows[+b.dataset.i];display();$('list').querySelector('[aria-pressed=true]').focus({preventScroll:true})}};render();
</script></html>"""
PAGE = present(PAGE, "phrase_view")
