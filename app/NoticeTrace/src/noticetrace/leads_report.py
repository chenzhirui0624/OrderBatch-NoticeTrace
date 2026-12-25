"""Local journal title review. The HTML report never writes a confirmed pair."""

import re
from html import escape, unescape

from .desk_report import DOI, anchor
from .interface import present
from .leads import ASSESSMENTS, LABELS
from .report import _bi as b
from .score_report import CSS, JS


def title_text(value):
    """Drop bibliographic emphasis markers for display only. Never render supplied HTML."""
    return escape(re.sub(r"</?(?:i|b|em|strong|italic|bold)>", "", unescape(value), flags=re.I))


def card(r):
    state = r["status"]
    possible = r["possible_article_doi"]
    left = title_text(r["notice_title"])
    right = title_text(r["article_title"])
    if possible:
        other = f"<small>{b('Possible article', '可能对应的原文')} · {r['article_year']}</small>{right}<br>{DOI(possible)}"
    else:
        other = b("No pair proposed", "未提出配对")
    check = r.get("assessment", "")
    badge = ""
    if check:
        badge = (
            f"<small>{escape(r['case_id'])} · {b(*ASSESSMENTS[check])}</small><small>{escape(r['method'])} · {escape(r['checked_utc'])}</small>"
            + anchor(r["source_url"], "Check evidence", "核对出处")
        )
    route = r.get("discovery_check", "")
    if route:
        route_text = (
            b("Not returned in follow", "常规检索未检出")
            if route == "not_returned"
            else escape(route)
        )
        badge += f"<small>{route_text}</small>"
    return f"""<article data-class="{state}" data-route="{check}">
<div class="source"><strong>{escape(r["journal"])}</strong><small>{r["notice_year"]}</small>
<span class="{"miss" if possible else "muted"}">{b(*LABELS[state])}</span>{badge}</div>
<div><small>{b("Record with a notice label", "带更正标签的记录")}</small>{left}<br>{DOI(r["notice_doi"])}</div>
<div>{other}</div></article>"""


def render(rows, stats):
    opts = "".join(
        f'<option value="{key}" data-en="{en}" data-zh="{zh}">{en}</option>'
        for key, (en, zh) in LABELS.items()
    )
    if any(r.get("assessment") for r in rows):
        opts += "".join(
            f'<option value="{key}" data-en="{en}" data-zh="{zh}">{en}</option>'
            for key, (en, zh) in ASSESSMENTS.items()
        )
    journals = "".join(
        f'<option value="{escape(j)}">{escape(j)}</option>'
        for j in sorted({r["journal"] for r in rows})
    )
    fields = [
        ("records", "Records", "目录记录"),
        ("prefixed_records", "Labelled titles", "题名有标签"),
        ("leads", "Leads to check", "待核线索"),
        ("abstentions", "No pair proposed", "暂不配对"),
        ("missing_titles", "Empty titles", "缺失题名"),
    ]
    summary = "".join(f"<div><b>{stats[k]:,}</b>{b(en, zh)}</div>" for k, en, zh in fields)
    content = "".join(
        card(r)
        for r in sorted(rows, key=lambda r: (r["status"] != "lead", r["journal"], r["notice_doi"]))
    )
    return present(
        f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer"><title>NoticeTrace · Title leads</title>
<style>{CSS}article{{grid-template-columns:1fr 2fr 2fr}}article small{{display:block}}.muted{{color:#52656b}}@media(max-width:760px){{article{{grid-template-columns:1fr}}}}</style></head>
<body><main><header><strong>NoticeTrace</strong> {b("Offline review", "离线复核")}<button id="lang">{b("中文", "English")}</button></header>
<h1>{b("Notice titles and candidate articles", "更正题名与候选原文")}</h1>
<p>{b("These leads rely on title agreement alone. Open both records and verify the original DOI in the publisher notice. A lead cannot change an index score or an editorial decision.", "题名吻合只提供线索。请分别打开两条记录，核对公告所指的原文 DOI。题名匹配不会改变索引检出数或编辑判断。")}</p>
<section>{summary}</section>
<nav><select id="state" aria-label="Outcome"><option value="all" data-en="All outcomes" data-zh="全部结果">All outcomes</option>{opts}</select>
<select id="journal" aria-label="Journal"><option value="" data-en="All journals" data-zh="所有期刊">All journals</option>{journals}</select>
<input type="search" id="search" placeholder="DOI / Title / 题名" aria-label="Search">
<button id="reset">{b("Reset", "重置")}</button><output id="count"></output></nav>
<div>{content}</div><p id="empty" hidden>{b("No matching records", "没有符合筛选条件的记录")}</p>
<footer>{b("A lead requires one earlier or same-year record with the same normalized title in the journal and at least five words after the label. External links contact the publisher.", "去掉标签后至少五个词，且在本刊同年或更早的记录中仅有一条规范化题名完全相同，才列为线索。打开链接将访问外部网站。")}</footer>
</main><script>{JS}</script></body></html>""",
        "leads",
    )
