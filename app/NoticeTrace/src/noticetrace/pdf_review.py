"""Reporting layer for local PDF checks. The optional restriction only changes scope."""

import json
import re
from collections import Counter

from .interface import present
from .pdf_links import compare

FRONTIERS = re.compile(r"10\.3389/[a-z]+\.[0-9]{4}\.[0-9]+")


def report(data, profile="all", lines=None):
    if profile not in {"all", "frontiers"}:
        raise ValueError("Unknown printed DOI profile")
    rows, files = compare(data)
    extra = {}
    if lines is not None:
        from .line_breaks import reconcile

        rows, extra = reconcile(data, lines, rows, files)
    index = {f["file"]: f for f in data["documents"]}
    details = []
    byfile = Counter()
    conflicts = set()
    for r in rows:
        record = index[r["file"]]
        d = record["words"][int(r["word"]) - 1]
        x, y, u, v = d["box"]
        boxes = [
            a
            for a in record["actions"]
            if a["box"][0] <= (x + u) / 2 <= a["box"][2]
            and a["box"][1] <= (y + v) / 2 <= a["box"][3]
        ]
        active = profile == "all" or bool(FRONTIERS.fullmatch(r["printed"]))
        r["in_profile"] = "yes" if active else "no"
        if active and r["state"] in ("different", "same"):
            byfile[r["file"]] += 1
        if active and r["state"] == "different":
            conflicts.add(r["file"])
        rec = dict(**r, word_box=d["box"], overlays=boxes)
        if r.get("layout") == "joined":
            rec["next_piece"] = extra[(r["file"], r["word"])]
        details.append(rec)
    for f in files:
        f["assessable_in_profile"] = str(byfile[f["file"]])
        f["conflict_in_profile"] = "yes" if f["file"] in conflicts else "no"
    count = Counter(r["state"] for r in rows if r["in_profile"] == "yes")
    meta = dict(
        profile=profile,
        documents=len(files),
        statuses=dict(Counter(r["status"] for r in files)),
        non_self=len(rows),
        in_profile=sum(count.values()),
        counts=dict(count),
        assessable_words=sum(byfile.values()),
        assessable_documents=len(byfile),
        documents_to_check=len(conflicts),
    )
    if lines is not None:
        meta["layout"] = dict(Counter(r["layout"] for r in rows))
        meta["observed_continuations"] = len(lines["records"])
    return meta, files, rows, details


def render(meta, details):
    data = json.dumps([meta, details], ensure_ascii=True, separators=(",", ":"))
    return TEMPLATE.replace(
        "%%ROWS%%", data.replace("&", r"\u0026").replace("<", r"\u003c").replace(">", r"\u003e")
    )


TEMPLATE = r"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; base-uri 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>NoticeTrace · PDF links</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#173249;background:#edf2f5;font:15px/1.4 Arial,"PingFang SC",sans-serif;font-variant-numeric:tabular-nums}
main{margin:auto;max-width:1270px;min-height:100vh;background:#fff;padding:18px 26px}
header,.band,.pills,.key{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:9px 18px}
header{border-bottom:2px solid #132e47;padding:0 0 13px;font-size:18px;color:#475d70}
header b{color:#173249;font-size:24px;letter-spacing:-.8px;margin-right:12px}
button,input,select{font:inherit;color:#1a3f5b;background:white;border:1px solid #a8bdca;cursor:pointer;border-radius:4px;padding:7px 10px}
input{min-width:0;cursor:text}button:hover{background:#eaf3f8}button:focus-visible,select:focus-visible,a:focus-visible,input:focus-visible{outline:3px solid #e99732;outline-offset:1px}
.pills{gap:0;border-bottom:1px solid #a8bdca}.pills div{padding:12px 14px;flex:1;border-left:1px solid #d4e0e7;color:#435d72;min-width:110px}.pills div:first-child{border-left:none}
.pills strong{display:block;font-size:25px;color:#164c71}.pills div:last-child strong,.alert{color:#9f4212}
.layout{display:grid;grid-template-columns:minmax(0,34fr) minmax(0,66fr);gap:28px;margin-top:21px}
.band>*{flex:1}.band{margin-bottom:9px}aside,article{min-width:0}article{overflow-wrap:anywhere}
#list{height:490px;overflow:auto;border-block:1px solid #b3c5d2}
#list button{border:0;border-left:4px solid transparent;border-bottom:1px solid #cedae2;padding:10px 12px;text-align:left;width:100%;border-radius:0;overflow-wrap:anywhere}
#list button[aria-pressed=true]{background:#e9f2f8;border-left-color:#215d8c}#list b{font:600 14px ui-monospace,Menlo,monospace}#list small{float:right}
small,.muted,footer{color:#48647b;font-size:14px}h1{font:600 23px/1.2 Georgia,"Songti SC",serif;margin:6px 0 14px}
a{color:#135888;text-underline-offset:3px}.pair{display:grid;grid-template-columns:1fr 1fr;gap:15px;margin-bottom:16px}
.pair>div{border-block:1px solid #c4d5e0;padding:9px 0}.pair b{display:block;margin-bottom:6px}.pair a{font-size:16px}
svg{width:100%;display:block}figure{margin:0;background:#f5f8fa;padding:14px}
.key{justify-content:flex-start;color:#38556a;font-size:14px}.key i{display:inline-block;width:18px;height:10px;margin-right:5px;border:1.6px solid #215b86;vertical-align:baseline}
.key i.action{background:#f6dfcb;border:1.5px dashed #b55415}.key i.c{width:9px;height:9px;border:0;border-radius:50%;background:#154d78}
figcaption{font-size:13px;color:#445d72;margin-top:5px}table{width:100%;border-collapse:collapse;text-align:right;font-size:14px;margin-top:14px}
td,th{padding:7px 2px;border-bottom:1px solid #c2d1dc}td:first-child,th:first-child{text-align:left}
footer{margin:18px 0 0;border-top:1px solid #b6cad6;padding-top:12px}
@media(max-width:830px){main{padding:14px}.layout{display:block}#list{height:166px;margin-bottom:20px}.pills div{padding:8px}.pair{display:block}td,th{font-size:12px}.key{font-size:12px}figure{padding:8px}.pills strong{font-size:21px}}
@media print{aside,button{display:none}.layout{display:block}main{padding:0}}
</style>
<main><header><div><b>NoticeTrace</b><span id="heading"></span></div><div><button id="lang"></button> <button id="print"></button></div></header><div id="stats" class="pills"></div>
<div class="layout"><aside><div class="band"><input type="search" id="q"><select id="select"></select></div><div id="list"></div></aside><article id="detail" aria-live="polite"></article></div><footer id="notes"></footer></main>
<script>
'use strict';
const [m,rows]=%%ROWS%%,$=k=>document.getElementById(k),esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
let zh=false,key='active',chosen=-1;
const t=(a,b)=>zh?b:a,link=d=>'<a rel="noreferrer noopener" target="_blank" href="https://doi.org/'+d.split('/').map(encodeURIComponent).join('/')+'">'+esc(d)+'</a>';
const names=()=>({active:t('In profile','筛选范围内'),different:t('Different','指向不同'),same:t('Same','指向一致'),ambiguous:t('Multiple','多个目标'),unobserved:t('No resolver','无解析链接'),excluded:t('Outside profile','范围外'),all:t('All strings','全部字符串')});
const rank=r=>r.in_profile==='no'?5:({different:0,ambiguous:1,unobserved:2,same:3})[r.state];
const order=rows.map((r,i)=>i).sort((i,j)=>rank(rows[i])-rank(rows[j])||i-j);
function draw(r){
 const a=r.word_box,v=r.overlays.map(x=>x.box),b=[a,...v],x0=Math.min(...b.map(z=>z[0])),x1=Math.max(...b.map(z=>z[2])),y0=Math.min(...b.map(z=>z[1])),y1=Math.max(...b.map(z=>z[3]));
 const factor=Math.min(590/(x1-x0),100/(y1-y0)),xs=x=>320+factor*(x-(x0+x1)/2),ys=y=>73+factor*(y-(y0+y1)/2);
 const rect=(h,act)=>'<rect x="'+xs(h[0])+'" y="'+ys(h[1])+'" width="'+(h[2]-h[0])*factor+'" height="'+(h[3]-h[1])*factor+'" '+(act?'fill="#f6dfcb" stroke="#b55415" stroke-dasharray="7 4"':'fill="none" stroke="#215b86"')+' stroke-width="2"/>';
 const cx=xs((a[0]+a[2])/2),cy=ys((a[1]+a[3])/2);
 const picture='<svg viewBox="0 0 640 146" role="img" aria-label="'+t('Geometry of the DOI and overlapping resolver actions','文字框与解析链接区域实际坐标')+'">'+v.map(h=>rect(h,true)).join('')+rect(a,false)+'<circle cx="'+cx+'" cy="'+cy+'" r="4.5" fill="#154d78"/><path d="M'+cx+' 10V136" stroke="#154d78" stroke-dasharray="2 4"/></svg>';
 const label=t('Printed word','文字范围'),overlay=t('Link','链接');
 return '<figure><div class="key"><span><i></i>'+label+'</span><span><i class="action"></i>'+overlay+'</span><span><i class="c"></i>'+t('Centre','中心点')+'</span></div>'+picture+'<figcaption>'+t('Local view, scaled uniformly from the stored rectangles. Coordinates in points from the top left of page one.','根据记录的矩形等比例绘制局部区域。坐标原点为第一页左上角，单位为磅。')+'</figcaption></figure><table><thead><tr><th>'+t('Region','区域')+'</th><th>x₀</th><th>y₀</th><th>x₁</th><th>y₁</th></tr></thead><tbody>'+b.map((h,i)=>'<tr><td>'+(i?overlay+' '+i:label)+'</td>'+h.map(n=>'<td>'+Number(n).toFixed(2)+'</td>').join('')+'</tr>').join('')+'</tbody></table>'
}
function pieces(r){
 if(!r.next_piece)return (r.layout==='rejected'?'<p>'+t('Continuation outside the layout rule. First token only.','续行不满足位置规则，仅检查首段。')+'</p>':'')+draw(r);
 return '<h3>'+t('Joined lines · inspect both centres','断行合并 · 核对两个中心点')+'</h3>'+[r.first_print,r.second_print].map((v,i)=>'<div><b>'+esc(v)+'</b> → '+esc((i?r.second_actions:r.first_actions)||'—')+'</div>'+draw(i?{word_box:r.next_piece.box,overlays:r.next_piece.overlays}:r)).join('')
}
function update(){
 let search=$('q').value.toLowerCase().trim();
 const ids=order.filter(i=>{const r=rows[i];return (key==='all'||(r.in_profile==='no'?key==='excluded':key==='active'||r.state===key))&&[r.file,r.document_doi,r.printed,r.destinations].join(' ').toLowerCase().includes(search)});
 if(!ids.includes(chosen))chosen=ids[0]??-1;
 const n=names();
 $('list').innerHTML=ids.map(i=>{const r=rows[i];return '<button data-i="'+i+'" aria-pressed="'+(i===chosen)+'"><small>'+n[r.in_profile==='no'?'excluded':r.state]+'</small><b>'+esc(r.file)+' · '+esc(r.word)+'</b><br>'+esc(r.printed)+'</button>'}).join('');
 if(chosen<0){$('detail').textContent=t('No matching identifiers','没有匹配的标识符');return}
 const r=rows[chosen],txt=n[r.in_profile==='no'?'excluded':r.state];
 $('detail').innerHTML='<span class="muted">'+esc(r.file)+' · '+t('Document','文献')+' '+link(r.document_doi)+'</span><h1 class="'+(r.state==='different'&&r.in_profile==='yes'?'alert':'')+'">'+txt+'</h1><div class="pair"><div><b>'+t('Printed DOI','印刷 DOI')+'</b>'+link(r.printed)+'</div><div><b>'+t('Linked DOI','链接目标 DOI')+'</b>'+(r.destinations?r.destinations.split(' | ').map(link).join('<br>'):'—')+'</div></div>'+pieces(r);
}
function render(){
 document.documentElement.lang=zh?'zh-CN':'en';$('lang').textContent=t('中文','English');$('print').textContent=t('Print','打印');
 $('heading').textContent=t('PDF link inspection','PDF 链接核对');
 $('stats').innerHTML=[[m.documents,t('Files','文件')],[m.non_self,t('Other DOI strings','其他 DOI 字符串')],[m.in_profile,t('In profile','范围内')],[m.assessable_words,t('One target','单一目标')],[m.counts.different||0,t('Different','指向不同')]].map(([v,k])=>'<div><strong>'+v+'</strong>'+k+'</div>').join('');
 $('q').placeholder=t('File or DOI','文件或 DOI');$('q').setAttribute('aria-label',$('q').placeholder);$('select').setAttribute('aria-label',t('Outcome','核对结果'));
 $('select').innerHTML=Object.entries(names()).map(([k,s])=>'<option value="'+k+'">'+s+'</option>').join('');$('select').value=key;
 $('notes').textContent=(m.profile==='frontiers'?t('Printed identifiers restricted to the selected Frontiers format. ','仅纳入符合所选 Frontiers 格式的印刷标识符。'):t('All recognized identifiers. ','纳入所有识别到的标识符。'))+(m.layout?t('Experimental joins require a shared unique target at both centres for a decision. ','探索性断行合并仅在两段均有相同且唯一的目标时判定。'):'')+t('A result applies to the centre of a word on the first page. A line break may truncate an identifier. Missing or coinciding links do not establish whether an article was corrected. Verify the original before use.','仅核对第一页文字块中心。断行可能截断标识符。链接缺失或重合都无法单独确认论文是否被更正。使用前请核对原文件。');
 update()
}
$('q').oninput=update;$('select').onchange=e=>{key=e.target.value;update()};$('print').onclick=()=>window.print();$('lang').onclick=()=>{zh=!zh;render()};
$('list').onclick=e=>{const b=e.target.closest('button[data-i]');if(b){chosen=Number(b.dataset.i);update();$('list').querySelector('[aria-pressed=true]').focus({preventScroll:true})}};render()
</script></html>"""
TEMPLATE = present(TEMPLATE, "pdf_review")
