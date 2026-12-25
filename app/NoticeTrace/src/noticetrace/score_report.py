"""A local comparison of externally supplied links and article-only retrieval."""

import csv
from html import escape
from pathlib import Path

from .collect import doi
from .desk_report import DOI, anchor
from .interface import present
from .report import _bi as b
from .review import safe_url

CREDITS = ("case_id", "journal", "source_url")


def attach(rows, path):
    """Read optional local provenance only after the DOI list has been validated."""
    info = {}
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        for item in csv.DictReader(stream):
            pair = doi(item["article_doi"]), doi(item["notice_doi"])
            meta = {k: (item.get(k) or "").strip() for k in CREDITS}
            if meta["source_url"]:
                safe_url(meta["source_url"])
            if pair in info and info[pair] != meta:
                raise ValueError("Conflicting source notes on a repeated reference pair")
            info[pair] = meta
    return [{**r, **info[r["article_doi"], r["notice_doi"]]} for r in rows]


def row_markup(r):
    n = r["notice_doi"]
    journal = escape(r["journal"])
    case = escape(r["case_id"])
    seen = anchor(r["source_url"], "Source document", "核对出处")
    route = r["route"]
    state = "hit" if r["found"] == "1" else "miss"
    if state == "miss":
        title = b("Not recovered", "未检出")
    else:
        title = escape(route.replace("+", " + "))
    med = "MED = " + r["med_records"]
    cross = "Crossref " + (
        b("available", "可用") if r["crossref_usable"] == "1" else b("unavailable", "不可用")
    )
    return f"""<article data-class="{state}" data-route="{escape(route)}">
<div class="source"><strong>{journal or b("Reference pair", "参考配对")}</strong> {case} {seen}</div>
<div><small>{b("Article DOI", "原文 DOI")}</small>{DOI(r["article_doi"])}</div>
<div><small>{b("Expected notice DOI", "参考公告 DOI")}</small>{DOI(n)}</div>
<div class="{state}"><b>{title}</b><small>{escape(med)} · {cross}</small></div></article>"""


def render(rows, stats):
    rows = sorted(
        rows,
        key=lambda r: (r["found"], r["journal"], r["case_id"], r["article_doi"], r["notice_doi"]),
    )
    journals = sorted({r["journal"] for r in rows if r["journal"]})
    opts = "".join('<option value="' + escape(j) + '">' + escape(j) + "</option>" for j in journals)
    journal_filter = (
        (
            '<select id="journal" aria-label="Journal"><option data-en="All journals" data-zh="所有期刊" value="">All journals</option>'
            + opts
            + "</select>"
        )
        if journals
        else ""
    )
    labels = (
        ("all", "All pairs", "全部配对"),
        ("miss", "Not recovered", "未检出"),
        ("hit", "Recovered", "已检出"),
        ("Crossref", "Crossref only", "仅 Crossref"),
        ("MED", "MED only", "仅 MED"),
        ("Crossref+MED", "Both indexes", "两个索引"),
    )
    filters = "".join(
        f'<option value="{key}" data-en="{en}" data-zh="{zh}">{en}</option>'
        for key, en, zh in labels
    )
    info = [
        (stats["queries"], "Article inputs", "输入论文"),
        (stats["reference_pairs"], "Reference pairs", "参考配对"),
        (stats["found"], "Recovered", "检出配对"),
        (stats["reference_pairs"] - stats["found"], "Not recovered", "未检出配对"),
        (stats["additional_pairs"], "Other candidates", "其他候选"),
    ]
    metrics = "".join(f"<div><b>{v}</b>{b(en, zh)}</div>" for v, en, zh in info)
    detail = b(
        "Each row is an expected pair supplied after discovery. The search used the article DOI alone. MED counts original records with this DOI. Crossref availability refers to the article record. A miss is not evidence that the paper has no correction.",
        "每行对应一对外部提供的参考关系。搜索阶段只输入原文 DOI，评分阶段再对照公告。MED 数字为原文 DOI 匹配到的记录数，Crossref 可用指成功读取原文记录。未检出不能证明论文没有更正。",
    )
    help_text = b(
        "See workload.csv for all inputs and additional.csv for links outside the reference list. Opening source links contacts external sites.",
        "workload.csv 保留每篇输入论文。additional.csv 单列参考表之外的候选关系。点击来源链接会访问外部网站。",
    )
    return present(
        f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer"><title>NoticeTrace · Retrieval review</title><style>{CSS}</style></head>
<body><main><header><strong>NoticeTrace</strong> {b("Offline review", "离线核对")}<button id="lang">{b("中文", "English")}</button></header>
<h1>{b("Notice recovery by index", "索引公告检出情况")}</h1>
<p>{detail}</p><section>{metrics}</section>
<nav><select id="state" aria-label="Route">{filters}</select>{journal_filter}<input id="search" aria-label="Search" type="search" placeholder="DOI / ID">
<button id="reset">{b("Reset", "重置")}</button><output id="count"></output></nav>
<div id="items">{"".join(row_markup(r) for r in rows)}</div><p id="empty" hidden>{b("No matching pairs", "没有符合筛选条件的配对")}</p>
<footer>{help_text}</footer></main><script>{JS}</script></body></html>""",
        "score",
    )


CSS = """
*{box-sizing:border-box}body{background:#f6f8f7;color:#132f39;font:15px/1.5 system-ui,sans-serif;margin:0;border-top:5px solid #09645d}
main{width:min(1100px,94%);margin:0 auto 40px}header,nav{display:flex;flex-wrap:wrap;gap:12px;align-items:center;padding:14px 0}
header{border-bottom:1px solid #c6d5d1;color:#38575b}header strong{font:700 24px Georgia,serif;color:#124340}
header button,output{margin-left:auto}h1{font:normal clamp(24px,4vw,34px)/1.3 Georgia,serif;margin:24px 0 12px}
p{max-width:98ch}section{display:grid;grid-template-columns:repeat(5,1fr);gap:12px;margin-top:22px}
section div{font-size:14px;border-top:2px solid #12645f;color:#39545c;padding:8px 0}
section b{display:block;color:#143641;font-size:25px}section div:nth-child(4){border-color:#a25016}
button,input,select{background:white;padding:8px;border:1px solid #a6bcba;border-radius:4px;max-width:100%;font:inherit;color:inherit}
button,select{cursor:pointer}button:hover{background:#09645d;color:white}nav{font-size:14px}article{display:grid;grid-template-columns:1.1fr 1fr 1fr 1fr;gap:16px;padding:13px 14px;align-items:center;background:white;border-bottom:1px solid #cddbd8;font-size:14px;overflow-wrap:anywhere}
.source strong,small{display:block}a,.hit{color:#075f56;text-underline-offset:3px}small,footer{color:#435f68;font-size:13px}
.miss{color:#944318}footer{padding-top:18px}html[lang=en] .zh,html[lang=zh] .en,[hidden]{display:none!important}
@media(max-width:860px){article{grid-template-columns:1fr 1fr}section{gap:6px}section div{font-size:13px}}
@media(max-width:550px){article{grid-template-columns:1fr;gap:7px}.source strong,small{display:inline;margin-right:7px}section{grid-template-columns:repeat(3,1fr)}nav{gap:7px}nav select{width:100%}}
"""
JS = """
'use strict';
const $=id=>document.getElementById(id),rows=Array.from(document.querySelectorAll('article')),root=document.documentElement;
function filter(){
 const j=$('journal')?$('journal').value:'';const s=$('state').value,needle=$('search').value.trim().toLowerCase();
 let n=0;
 for(const r of rows){
    r.hidden=!!((j&&r.querySelector('strong').textContent!==j)||(s!=='all'&&r.dataset.class!==s&&r.dataset.route!==s)||!r.textContent.toLowerCase().includes(needle));
    if(!r.hidden)n++;
 }
 $('count').textContent=n+' / '+rows.length;$('empty').hidden=!!n;
}
function lang(code){
 root.lang=code;document.querySelectorAll('option[data-en]').forEach(o=>o.textContent=o.dataset[code]);filter();
}
$('lang').onclick=()=>lang(root.lang==='en'?'zh':'en');
$('state').onchange=filter;if($('journal'))$('journal').onchange=filter;
$('search').oninput=filter;$('reset').onclick=()=>{$('search').value='';$('state').value='all';if($('journal'))$('journal').value='';filter()};
lang(root.lang);
"""
