"""Join publisher-page observations to the same ordered DOI pairs, strictly offline."""

import csv
import json
from collections import Counter, defaultdict
from datetime import datetime
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

from .audit import audit
from .collect import doi
from .interface import present

LABELS = {
    "direct": ("HTML anchor", "直查链接"),
    "indexed": ("Indexed anchor", "索引全文链接"),
    "mention": ("Text only", "文字提及"),
    "indirect": ("Indirect", "间接证据"),
    "not_seen": ("Not seen", "查阅范围内未见"),
    "unknown": ("Unknown", "无法判定"),
}
REQUIRED = (
    "id",
    "article_doi",
    "notice_doi",
    "a_code",
    "n_code",
    "a_url",
    "n_url",
    "a_evidence",
    "n_evidence",
    "subject",
    "subject_url",
    "checked_utc",
    "coder",
)
POSITIVE = {"direct", "indexed"}


def safe_url(url):
    parts = urlsplit(url)
    if (
        parts.scheme not in {"http", "https"}
        or not parts.hostname
        or parts.username is not None
        or any(c.isspace() for c in url)
    ):
        raise ValueError("Expected a public web citation")
    return url


def join(snapshot, observations):
    index = defaultdict(list)
    for row in audit(snapshot)[0]:
        index[row["article_doi"], row["notice_doi"]].append(row)
    output, ids, keys = [], set(), set()
    for item in observations:
        if None in item:
            raise ValueError("Extra values in observation row")
        if not all(str(item.get(k) or "").strip() for k in REQUIRED):
            raise ValueError("Incomplete evidence row")
        key = doi(item["article_doi"]), doi(item["notice_doi"])
        if not all(key) or len(index[key]) != 1 or key in keys or item["id"] in ids:
            raise ValueError(f"Unknown, repeated or ambiguous pair {item['id']}")
        keys.add(key)
        ids.add(item["id"])
        if datetime.fromisoformat(item["checked_utc"].replace("Z", "+00:00")).tzinfo is None:
            raise ValueError("An observation time zone is required")
        for field in ("a_url", "n_url", "subject_url"):
            safe_url(item[field])
        for field in ("a_code", "n_code"):
            if item[field] not in LABELS:
                raise ValueError(f"Unsupported evidence state {item[field]}")
        rec = index[key][0]
        output.append(
            {
                **{k: item[k] for k in REQUIRED},
                "subject_zh": item.get("subject_zh", ""),
                "a_evidence_zh": item.get("a_evidence_zh", ""),
                "n_evidence_zh": item.get("n_evidence_zh", ""),
                **{
                    k: rec[k]
                    for k in (
                        "article_doi",
                        "notice_doi",
                        "journal",
                        "cr_article",
                        "cr_notice",
                        "pair_class",
                    )
                },
            }
        )
    if not output:
        raise ValueError("No observations")
    return output


def summarize(rows):
    def group(data):
        codes = Counter(r[k] for r in data for k in ("a_code", "n_code"))
        return {
            "pairs": len(data),
            "directions": 2 * len(data),
            "evidence": dict(codes),
            "a": dict(Counter(r["a_code"] for r in data)),
            "n": dict(Counter(r["n_code"] for r in data)),
            "direct_either": sum("direct" in (r["a_code"], r["n_code"]) for r in data),
            "direct_both": sum(r["a_code"] == r["n_code"] == "direct" for r in data),
            "anchor_either": sum(bool({r["a_code"], r["n_code"]} & POSITIVE) for r in data),
            "anchor_both": sum({r["a_code"], r["n_code"]} <= POSITIVE for r in data),
        }

    return {
        "all": group(rows),
        "by_crossref": {
            k: group([r for r in rows if r["pair_class"] == k])
            for k in sorted({r["pair_class"] for r in rows})
        },
    }


def _link(url, name):
    label = (
        _bi(name, {"Source": "查看来源", "Evidence": "更正依据"}[name])
        if name in {"Source", "Evidence"}
        else escape(name)
    )
    return f'<a rel="noreferrer noopener" target="_blank" href="{escape(safe_url(url), quote=True)}">{label} ↗</a>'


def _bi(en, zh):
    return f'<span lang="en">{escape(en)}</span><span lang="zh">{escape(zh)}</span>'


def render(rows):
    counts = summarize(rows)["all"]
    items = []
    for r in rows:
        dirs = []
        for key, en, zh in (
            ("a", "Article → notice", "原文 → 公告"),
            ("n", "Notice → article", "公告 → 原文"),
        ):
            code = r[key + "_code"]
            dirs.append(
                "<section><h3>"
                + _bi(en, zh)
                + ' <b class="'
                + code
                + '">'
                + _bi(*LABELS[code])
                + "</b></h3><p>"
                + _bi(r[key + "_evidence"], r.get(key + "_evidence_zh") or r[key + "_evidence"])
                + "</p>"
                + _link(r[key + "_url"], "Source")
                + "</section>"
            )
        article, notice = r["article_doi"], r["notice_doi"]
        tags = " ".join((r["pair_class"], r["a_code"], r["n_code"]))
        result = _bi(
            "Crossref · " + r["pair_class"],
            "Crossref · "
            + {
                "both": "双向匹配",
                "neither": "两向均未匹配",
                "article_only": "仅原文端",
                "notice_only": "仅公告端",
                "unassessable": "不可判断",
            }[r["pair_class"]],
        )
        items.append(f'''<article data-tags="{escape(tags, quote=True)}"><h2><i>{escape(r["id"])}</i> {escape(r["journal"])} <small>{result}</small></h2>
        <p>{_bi(r["subject"], r["subject_zh"] or r["subject"])} &nbsp; {_link(r["subject_url"], "Evidence")}</p>
        <div class="doi">{_link("https://doi.org/" + article, article)} &nbsp; → &nbsp; {_link("https://doi.org/" + notice, notice)}</div>
        <div class="checks">{"".join(dirs)}</div><footer>{escape(r["checked_utc"])} · {escape(r["coder"])}</footer></article>''')
    buttons = [
        ("all", "All", "全部"),
        ("neither", "Neither in Crossref", "Crossref 两向均未匹配"),
        ("both", "Both in Crossref", "Crossref 双向匹配"),
    ]
    buttons.extend((k, *v) for k, v in LABELS.items())
    nav = "".join(f'<button data-key="{k}">{_bi(en, zh)}</button>' for k, en, zh in buttons)
    d = counts["evidence"].get("direct", 0)
    i = counts["evidence"].get("indexed", 0)
    return present(
        f"""<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'">
    <title>NoticeTrace · Publisher evidence</title><style>{CSS}</style><main>
    <header><strong>NoticeTrace</strong><button id="lang">{_bi("中文", "English")}</button></header>
    <h1>{_bi("Publisher links, one direction at a time", "出版网页逐对核查")}</h1>
    <p>{
            _bi(
                f"{len(rows)} pairs · {2 * len(rows)} directions · {d} direct anchors · {i} indexed anchors",
                f"{len(rows)} 对原文与公告 · {2 * len(rows)} 个方向 · 直接查到 {d} 条链接 · 索引全文另见 {i} 条链接",
            )
        }</p>
    <details open><summary>{_bi("Evidence rules", "证据分级与核查边界")}</summary>
    <p>{
            _bi(
                "Direct requires an exact target in retrieved publisher HTML. Indexed requires a verifiable destination in an indexed full page. A title alone is a mention. Search excerpts and PDFs count as indirect. Not seen covers only inspected material. Unknown reflects insufficient access. Check the linked sources before editorial use.",
                "直查链接要求在出版方 HTML 中找到可核对目标的链接。索引全文链接要求从索引保存的完整页面核实具体目标。标题或 DOI 文字不等同于链接。检索片段、目录或 PDF 归为间接证据。未见仅指所查页面，无法判定包括访问受限。作编辑决定前请回到原始材料核实。",
            )
        }</p></details>
    <nav>{
            nav
        }</nav><div class="search"><input type="search" aria-label="Search" placeholder="DOI / ID / Journal"><output></output></div>
    {"".join(items)}<script>{JS}</script></main></html>""",
        "review",
    )


def publish(snapshot, observations, dest):
    with Path(observations).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if len(set(reader.fieldnames or [])) != len(reader.fieldnames or []):
            raise ValueError("Duplicate observation column")
        rows = join(snapshot, reader)
    stats = summarize(rows)
    html = render(rows)
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=False)
    (dest / "evidence.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (dest / "summary.json").write_text(
        json.dumps(stats, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    (dest / "review.html").write_text(html, encoding="utf-8")
    return stats


CSS = """
*{box-sizing:border-box} body{margin:0;background:#f6f7f5;color:#18343b;font:16px/1.55 system-ui,sans-serif;border-top:5px solid #136158}
main{width:min(94%,1040px);margin:auto;padding-bottom:38px}header,.search,h2{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
header{padding:18px 0;border-bottom:1px solid #ccd9d7}h1{font:600 clamp(28px,4vw,42px)/1.2 Georgia,serif;margin-bottom:10px}
nav{display:flex;flex-wrap:wrap;gap:6px;margin:20px 0 12px}button,input{font:inherit;font-size:14px;border-radius:5px;padding:7px 10px;border:1px solid #aac1bf;background:white;color:#123d41}input{width:min(78%,460px)}button,summary{cursor:pointer}
button[aria-pressed=true],button:hover{background:#125a53;color:white}article{margin:16px 0;padding:20px;background:white;border:1px solid #d7e0de;border-radius:6px;overflow-wrap:anywhere}h2{margin:0;font-size:17px;justify-content:flex-start}
i{font-style:normal;color:#186557}small{margin-left:auto;font-size:13px;font-weight:500}a{color:#136158;text-underline-offset:3px}a,footer,.doi{font-size:13px}
.checks{display:grid;grid-template-columns:1fr 1fr;gap:24px;margin-top:18px}section{border-top:1px solid #d7e0de}section p,details{font-size:14px;color:#384f54}summary{font-weight:600}h3{font-size:15px}b{margin-left:8px;color:#90540e;font-size:13px}b.direct{color:#12684c}b.indexed{color:#285b9a}footer{color:#586a70;margin-top:15px}
html[lang=en] span[lang=zh],html[lang=zh] span[lang=en],[hidden]{display:none}@media(max-width:650px){.checks{grid-template-columns:1fr;gap:12px}small{margin-left:0}article{padding:14px}}
"""
JS = """
const root=document.documentElement, buttons=[...document.querySelectorAll('nav button')], rows=[...document.querySelectorAll('article')], input=document.querySelector('input');
let group='all';
function update(){let shown=0;for(const b of buttons)b.setAttribute('aria-pressed',b.dataset.key===group);
for(const r of rows){r.hidden=(group!=='all'&&!r.dataset.tags.split(' ').includes(group))||!r.textContent.toLowerCase().includes(input.value.trim().toLowerCase());if(!r.hidden)shown++}
document.querySelector('output').textContent=shown+' / '+rows.length}
for(const b of buttons)b.onclick=()=>{group=b.dataset.key;update()};
input.oninput=update;document.getElementById('lang').onclick=()=>{root.lang=root.lang==='en'?'zh':'en'};update();
"""
