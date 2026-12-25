"""Self-contained, bilingual audit report. All metadata stays outside executable code."""

import re
from collections import Counter
from html import escape
from urllib.parse import quote

from .collect import doi
from .interface import present

_GROUPS = {
    "both": ("Both directions", "双向匹配"),
    "article_only": ("From article only", "仅原文指向公告"),
    "notice_only": ("From notice only", "仅公告指向原文"),
    "neither": ("Neither direction", "双向均未匹配"),
    "unassessable": ("Unassessable", "无法评估"),
}
_STATES = {
    "match": ("Match", "匹配"),
    "other_type": ("Other type", "类型不同"),
    "other_target": ("Other target", "目标不同"),
    "absent": ("Absent", "未见关系"),
    "unresolved": ("Unresolved", "标识符未解析"),
    "unavailable": ("Unavailable", "记录不可用"),
}


def _text(value):
    return escape("" if value is None else str(value))


def _bi(en, zh):
    return f'<span class="en">{_text(en)}</span><span class="zh">{_text(zh)}</span>'


def _link(base, identifier, label):
    # The scheme and host are constants. Do not interpret DOI fragments as URL syntax.
    href = base + quote(identifier, safe="/")
    return f'<a href="{href}" target="_blank" rel="noopener noreferrer">{_text(label)} ↗</a>'


def _endpoint(row, side):
    article = side == "article"
    name = _bi("Article", "原文") if article else _bi("Notice", "公告")
    pmid = str(row.get(side + "_pmid") or "")
    raw = row.get(side + "_doi") or ""
    identifier = doi(raw)
    pmc = "PMID " + (_text(pmid) or "—")
    if re.fullmatch(r"[0-9]+", pmid):
        pmc = _link("https://europepmc.org/article/MED/", pmid, "PMID " + pmid)
    resolver, crossref = _text(raw) or "—", ""
    if identifier and not {".", ".."}.intersection(identifier.split("/")):
        resolver = _link("https://doi.org/", identifier, raw)
        crossref = _link("https://api.crossref.org/works/", identifier, "Crossref JSON")
    field = "updated-by" if article else "update-to"
    targets = _text(row.get("cr_" + side + "_targets")) or "—"
    types = _text(row.get("cr_" + side + "_types")) or "—"
    src = _text(row.get("cr_" + side + "_sources")) or "—"
    status = _text(row.get("cr_" + side + "_status")) or "—"
    return f"""<section><h3>{name}</h3>
      <p>{pmc} &nbsp; {crossref}</p><p>DOI &nbsp; {resolver}</p>
      <dl><dt>{_bi("Crossref field", "Crossref 字段")}</dt><dd>{field}</dd>
      <dt>{_bi("HTTP status", "HTTP 状态")}</dt><dd>{status}</dd>
      <dt>{_bi("Update source", "更新来源")}</dt><dd>{src}</dd>
      <dt>{_bi("Observed types", "记录的类型")}</dt><dd>{types}</dd>
      <dt>{_bi("Target DOIs", "目标 DOI")}</dt><dd>{targets}</dd></dl></section>"""


def _warnings(row):
    from .flags import LABELS

    tags = row.get("_flags", "")
    if not tags:
        return "", ""
    badge = '<small class="attention">' + _bi("Status review", "需复核状态") + "</small>"
    msgs = []
    for tag in tags.split():
        examples = []
        for r in row["_details"]:
            if r["flag"] == tag:
                part = _bi("Paper", "原论文") if r["object"] == "article" else _bi("Notice", "公告")
                examples.append(
                    "<li>"
                    + part
                    + " · "
                    + _text(
                        r["field"]
                        + " #"
                        + r["entry"]
                        + " · "
                        + (r["source"] or "—")
                        + " · "
                        + (r["raw_type"] or "—")
                        + " → "
                        + (r["raw_target"] or "—")
                    )
                    + "</li>"
                )
        msgs.append("<strong>" + _bi(*LABELS[tag]) + "</strong><ul>" + "".join(examples) + "</ul>")
    return badge, '<div class="note caution">' + "".join(msgs) + _bi(
        "Check the publisher record before interpreting this link.",
        "请先核查出版方记录，再解释此链接。",
    ) + "</div>"


def _pair(row, group, number, changes):
    badge, message = _warnings(row)
    flags = _text(row.get("_flags", ""))
    fields = ("epmc_article", "epmc_notice", "cr_article", "cr_notice")
    states = [row.get(k) if row.get(k) in _STATES else "unavailable" for k in fields]
    cells = "".join(f'<span class="state {s}">{_bi(*_STATES[s])}</span>' for s in states)
    search = _text(
        " ".join(
            str(row.get(k) or "")
            for k in (
                "journal",
                "date",
                "article_pmid",
                "notice_pmid",
                "article_doi",
                "notice_doi",
                "cr_article_targets",
                "cr_notice_targets",
                "cr_article_types",
                "cr_notice_types",
                "note",
            )
        )
    )
    search += " " + _text(
        " ".join(r["raw_type"] + " " + r["raw_target"] for r in row.get("_details", []))
    )
    first = _text(row.get("article_pmid"))
    second = _text(row.get("notice_pmid"))
    journal = _text(row.get("journal")) or _bi(f"Pair {number}", f"配对 {number}")
    date = _text(row.get("date"))
    if first and second:
        ids = f"PMID {first} / {second}"
    else:
        article = _text(row.get("article_doi")) or "—"
        notice = _text(row.get("notice_doi")) or "—"
        ids = f"DOI {article} / {notice}"
    note = f'<p class="note">{_text(row["note"])}</p>' if row.get("note") else ""
    via = row.get("_discovered_via")
    if via:
        note += '<p class="note">' + _bi("Discovered through ", "发现来源 · ") + _text(via) + "</p>"
    return f"""<details class="pair" data-flags="{flags}" data-changes="{_text(changes)}" data-group="{group}" data-find="{search}"
      data-article-pmid="{first}" data-notice-pmid="{second}"
      data-article-doi="{_text(row.get("article_doi"))}" data-notice-doi="{_text(row.get("notice_doi"))}"
      data-states="{" ".join(states)}" id="pair-{number}">
      <summary class="grid"><span class="identity"><b>{journal}</b>
      <small>{date + " · " if date else ""}{ids}</small>{badge}</span>
      {cells}<span class="result {group}">{_bi(*_GROUPS[group])}</span></summary>
      <div class="evidence">{_endpoint(row, "article")}{_endpoint(row, "notice")}{note}{message}</div>
      </details>"""


def _counters(groups):
    counts = Counter(groups)
    bar = "".join(f'<i class="{k}" style="flex:{counts[k]}"></i>' for k in _GROUPS if counts[k])
    stats = []
    for key, label in {"all": ("All pairs", "全部配对"), **_GROUPS}.items():
        count = len(groups) if key == "all" else counts[key]
        active = "true" if key == "all" else "false"
        stats.append(
            f'<button disabled type="button" class="{key}" data-key="{key}" '
            f'aria-pressed="{active}"><b>{count:,}</b>{_bi(*label)}</button>'
        )
    return (
        f'<div class="bar" aria-hidden="true">{bar}</div><div class="stats">{"".join(stats)}</div>'
    )


def _methods(meta):
    query = _text(meta.get("query")) or "—"
    if meta.get("mode") == "pairs":
        attribution = _bi("Pair source", "配对来源")
        selection = """<p>Each pair comes from a supplied list of article and notice
        DOIs. A DOI must resolve to a single PMID in the supplied MED records.</p>"""
        selection_zh = """<p>配对来自导入的原文与公告 DOI 列表。只有在提供的 MED 记录中
        找到唯一且完全匹配的 DOI 时，才可确定相应的 PMID。</p>"""
    else:
        attribution = _bi("Europe PMC query", "Europe PMC 检索式")
        selection = """<p>Each pair starts with an <code>Erratum for</code> link from a Europe PMC MED
        notice to an article. A notice can have more than one target. This selection
        precludes an independent estimate of notice-side coverage in Europe PMC.</p>"""
        selection_zh = """<p>核查从 Europe PMC 的 MED 更正通知出发，根据 <code>Erratum for</code> 关系找到原文。
        一份通知可能涉及多篇论文。由此选出的配对无法独立估计 Europe PMC 的通知端覆盖率。</p>"""
    if meta.get("origin") == "article_doi":
        selection = "<p>Candidate notices came from MED Erratum in or the three Crossref update types on original records. See seeds.csv for all inputs. No candidate is not evidence of no correction.</p>"
        selection_zh = "<p>根据原文的 MED 勘误关系或 Crossref 三种更新类型寻找候选公告。seeds.csv 保留全部输入。没有候选项也可能源于缺少索引或标识符。</p>"
    return f"""<details class="method">
    <summary>{_bi("How to read this report", "核查范围与判定方法")}</summary>
    <div class="en">{selection}
    <p>Read the two columns for each service from the article first, then from the notice.
    Europe PMC uses <code>Erratum in</code> and <code>Erratum for</code> with matching PMIDs.
    Crossref uses <code>updated-by</code> and <code>update-to</code> with matching DOIs
    and the type <code>correction</code>, <code>erratum</code> or <code>corrigendum</code>.</p>
    <p><b>Other type</b> means the target matched under a different type.
    <b>Other target</b> means the recorded links did not identify the expected record.
    <b>Absent</b> means no relevant relation was found in the inspected field.
    An unresolved identifier or unavailable record can prevent assessment.</p>
    <p>All evidence searches identifiers, displayed index targets and warning fields. Choose Article ID only or Notice ID only for an exact PMID or DOI, including a DOI resolver URL.</p>
    <p>The cross-index warning requires the same article and notice. It displays both sets of labels. A general paper warning can arise from another notice about that article.</p>
    <p>Results describe the recorded links in this snapshot. They cannot establish what
    readers saw, whether publishers complied with a policy, or how serious a correction was.
    External links open live records, which may have changed.</p></div>
    <div class="zh">{selection_zh}
    <p>每个数据库的两列依次查看原文能否指向公告、公告能否指回原文。Europe PMC 分别检查
    <code>Erratum in</code> 和 <code>Erratum for</code> 中的 PMID。Crossref 分别核对
    <code>updated-by</code> 和 <code>update-to</code> 的目标 DOI，且关系类型须为
    <code>correction</code>、<code>erratum</code> 或 <code>corrigendum</code>。</p>
    <p>“类型不同”表示找到了目标，但关系类型不符。“目标不同”表示字段内的关系未指向预期记录。
    “未见关系”表示检查的字段中没有相应关系。标识符无法解析或记录不可用可能导致无法评估。</p>
    <p>“全部证据”也会搜索关联字段中的其他文献。指定原文或公告后，只匹配该角色的完整 PMID 或 DOI，也可粘贴 DOI 解析网址。</p>
    <p>跨库提示要求两个标签对应同一对原文和公告。展开后可对照两处原始字段。原论文的状态提示也可能来自这篇论文的其他公告。</p>
    <p>结果仅反映数据采集时的元数据关系，无法据此判断读者实际看到的提示、出版方是否合规或更正的严重程度。
    点击外部链接将打开当前记录，内容可能已经更新。</p></div>
    <p>{attribution} &nbsp;<code>{query}</code></p></details>"""


_RULES = [
    ("literal", "Only correction", "仅 correction"),
    ("first", "First entry, three labels", "仅首项，三类标签"),
    ("standard", "All entries, three labels (default)", "所有条目，三类标签（默认）"),
    ("with_addendum", "Three labels plus addendum", "三类标签加增补"),
    ("any_type", "Any type, exact DOI", "任意类型，精确 DOI"),
    ("any_target", "Three labels, any target DOI", "三类标签，任意目标 DOI"),
]


def _compare_panel(meta):
    if not meta.get("rules"):
        return ""
    panes = []
    for k, en, zh in [("assessable", "Assessable pairs", "可判定配对"), *_RULES]:
        nums = [str(int(meta["rules"][side][k])) for side in ("article", "notice")]
        panes.append(
            '<tr class="'
            + k
            + '"><th scope="row">'
            + _bi(en, zh)
            + "</th>"
            + "".join(f"<td>{v}</td>" for v in nums)
            + "</tr>"
        )
    labels = [
        ("Crossref rule", "Crossref 规则"),
        ("From article", "从原文查"),
        ("From notice", "从公告查"),
    ]
    header = "".join('<th scope="col">' + _bi(en, zh) + "</th>" for en, zh in labels)
    explanation = _bi(
        "Counts cover all pairs before filtering. The last rule ignores target identity. Use the difference filter below to inspect decisions that change relative to the default. See sensitivity.csv for all rows.",
        "表中数字按筛选前的全样本计算。最后一项放宽了目标要求，可能指向另一篇文章。下方“与默认规则不同”可筛出判定发生变化的配对，明细见 sensitivity.csv。",
    )
    return (
        '<details class="method"><summary>'
        + _bi("Compare matching rules", "比较六种识别规则")
        + '</summary><table class="compare"><thead><tr>'
        + header
        + "</tr></thead><tbody>"
        + "".join(panes)
        + "</tbody></table><p>"
        + explanation
        + "</p></details>"
    )


def _difference_filter(rows, decisions):
    changed = [[] for _ in rows]
    if not decisions:
        return changed, ""
    n = len(rows)
    if len(decisions) != 2 * n:
        raise ValueError("A difference filter needs two checks per pair")
    options = ['<option value="" data-en="All pairs" data-zh="不限">All pairs</option>']
    for i, (side, origin, label) in enumerate(
        [("article", "Article", "原文"), ("notice", "Notice", "公告")]
    ):
        checks = decisions[i * n : (i + 1) * n]
        for item, row in zip(checks, rows):
            if item["side"] != side or any(
                item[k] != row[k]
                for k in ("article_pmid", "notice_pmid", "article_doi", "notice_doi")
            ):
                raise ValueError("Comparison row is misaligned")
        for k, en, zh in _RULES:
            key = side + "_" + k
            hits = [j for j, d in enumerate(checks) if d["standard"] and d[k] != d["standard"]]
            if not hits:
                continue
            for j in hits:
                changed[j].append(key)
            a = f"{origin} · {en} ({len(hits)})"
            b = f"{label} · {zh}（{len(hits)}）"
            options.append(f'<option value="{key}" data-en="{a}" data-zh="{b}">{a}</option>')
    control = (
        "<label>"
        + _bi("Differs from default", "与默认规则不同")
        + ' <select id="difference">'
        + "".join(options)
        + "</select></label>"
    )
    return changed, control if len(options) > 1 else ""


def render(rows, meta, decisions=None):
    """Return a complete, offline HTML document from audited pair rows and snapshot metadata."""
    rows = list(rows)
    changed, difference = _difference_filter(rows, decisions)
    groups = [r["pair_class"] if r.get("pair_class") in _GROUPS else "unassessable" for r in rows]
    pairs = "\n".join(
        _pair(r, g, i, " ".join(changed[i - 1])) for i, (r, g) in enumerate(zip(rows, groups), 1)
    )
    options = "".join(
        f'<option value="{k}" data-en="{en}" data-zh="{zh}">{en}</option>'
        for k, (en, zh) in _STATES.items()
    )
    from .flags import LABELS

    fcounts = meta.get("review_flags", {})
    status_filter = ""
    if fcounts.get("flagged_pairs"):
        labels = {"": ("All pairs", "不限"), "any": ("Any flag", "有任一提示"), **LABELS}
        opts = ""
        for key, (en, zh) in labels.items():
            num = fcounts.get("kinds", {}).get(key, fcounts["flagged_pairs"])
            if key and not num:
                continue
            suffix = f" ({num})" if key else ""
            opts += f'<option value="{key}" data-en="{en}{suffix}" data-zh="{zh}{suffix}">{en}{suffix}</option>'
        status_filter = (
            "<label>"
            + _bi("Status review", "状态复核")
            + ' <select id="flag">'
            + opts
            + "</select></label>"
        )
    total = meta.get("n_notices", "—")
    if meta.get("mode") == "pairs":
        source = _bi(
            f"Imported list · {total} distinct notice DOI{'s' if total != 1 else ''}",
            f"导入列表 · {total} 个不同的公告 DOI",
        )
    else:
        source = _bi(
            f"Europe PMC · {total} notice{'s' if total != 1 else ''}",
            f"Europe PMC · {total} 份更正通知",
        )
    if meta.get("origin") == "article_doi":
        seeds, empty = meta["seed_count"], meta.get("seeds_without_candidates", 0)
        source = _bi(
            f"{seeds} article DOIs · {empty} without candidates",
            f"{seeds} 个原文 DOI · {empty} 个未检出候选公告",
        )
        extra = meta.get("additional_updates", 0)
        source += _bi(
            f" · {extra} further records for review in other_updates.csv",
            f" · 另有 {extra} 条更新待查，见 other_updates.csv",
        )
    when = _text(meta.get("retrieved_utc")) or "—"
    from_article = _bi("Article → notice", "原文 → 公告")
    from_notice = _bi("Notice → article", "公告 → 原文")
    paired_notices = len({r.get("notice_pmid") for r in rows if r.get("notice_pmid")})
    missing = (
        total - paired_notices if isinstance(total, int) and meta.get("mode") != "pairs" else 0
    )
    excluded = (
        _bi(
            f"{missing} notice(s) without a target PMID were set aside.",
            f"另有 {missing} 份通知缺少原文 PMID，已单独列出。",
        )
        if missing > 0
        else ""
    )
    return present(
        f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
<title>NoticeTrace · Correction link audit</title><style>{_STYLE}</style></head>
<body><main>
<header><strong><i aria-hidden="true">⇄</i> NoticeTrace</strong>
<small>{_bi("Last retrieval", "最后采集时间")} &nbsp;{when}</small>
<button type="button" id="lang" class="interactive">{_bi("中文", "English")}</button></header>
<h1>{_bi("Correction link audit", "学术出版更正链接核查")}</h1>
<p class="lead">{source}
 &nbsp; / &nbsp; {
            _bi(
                "The four checks count correction links. Other notice types can point to the same paper.",
                "四个方向仅统计更正关系，撤稿等其他类型的公告也可能指向同一篇原文。",
            )
        } {excluded}</p>
{_methods(meta)}
{_compare_panel(meta)}
<section class="overview"><h2>{_bi("Crossref link directions", "Crossref 链接方向")}</h2>
{_counters(groups)}</section>
<div class="tools interactive">
<label>{_bi("Look in", "范围")} <select id="scope">
<option value="" data-en="All evidence" data-zh="全部证据">All evidence</option>
<option value="article" data-en="Article ID only" data-zh="仅匹配原文标识符">Article ID only</option>
<option value="notice" data-en="Notice ID only" data-zh="仅匹配公告标识符">Notice ID only</option>
</select></label>
<label>{_bi("Search", "检索")} <input type="search" id="search"
 data-en="Journal, date, PMID or DOI" data-zh="期刊、日期、PMID 或 DOI"></label>
<label>{_bi("Any of four checks", "任一方向的结果")} <select id="state">
<option value="" data-en="All outcomes" data-zh="全部结果">All outcomes</option>{
            options
        }</select></label>
{difference}{status_filter}
<button id="reset" type="button">{_bi("Reset", "重置")}</button>
<output aria-live="polite"><b id="visible">{len(rows)}</b> / {len(rows)} {
            _bi("pairs", "对")
        }</output></div>
<div class="grid labels">
<span>{_bi("Notice journal · date", "公告期刊 · 日期")}<small>{
            _bi("Article / notice", "原文 / 公告")
        }</small></span>
<span>Europe PMC<small>{from_article}</small></span><span>Europe PMC<small>{
            from_notice
        }</small></span>
<span>Crossref<small>{from_article}</small></span><span>Crossref<small>{from_notice}</small></span>
<span>Crossref<small>{_bi("Pair result", "配对结果")}</small></span></div>
{pairs}
<p id="empty"{" hidden" if rows else ""}>{_bi("No matching pairs.", "没有符合条件的配对。")}</p>
<footer>{
            _bi(
                "Open a pair to review identifiers and update fields. These metadata checks cannot establish publisher compliance.",
                "展开配对可查看标识符和更新字段。仅凭元数据核查无法判断出版方是否合规。",
            )
        }<br>
    PubMed data via Europe PMC · Courtesy of the U.S. National Library of Medicine.
    No endorsement implied. <a href="https://www.ncbi.nlm.nih.gov/home/about/policies/" target="_blank" rel="noopener noreferrer">NCBI disclaimer and copyright</a>
    · Crossref REST API</footer>
</main><script>{_SCRIPT}</script></body></html>""",
        "report",
    )


_SCRIPT = """
'use strict';
const $ = id => document.getElementById(id);
const groups = document.querySelectorAll('[data-key]');
const pairs = Array.from(document.querySelectorAll('.pair'));
const delta = $('difference'), flag = $('flag'), scope = $('scope');
function identifier(text) {
  if(text.startsWith('pmid:') || text.startsWith('doi:'))return text.slice(text.indexOf(':')+1).trim();
  for(const host of ['https://doi.org/','http://doi.org/','https://dx.doi.org/','http://dx.doi.org/']){
    if(text.startsWith(host)){
      const field=text.slice(host.length).split(/[?#]/)[0];
      try{return decodeURIComponent(field).toLowerCase()}catch{return field}
    }
  }
  return text;
}
function promptText(){
  const code=document.documentElement.lang;
  $('search').placeholder=scope.value?(code==='zh'?'完整 DOI 或 PMID':'Full DOI or PMID'):$('search').dataset[code];
}
let active = 'all';
function filter() {
  const needle = $('search').value.trim().toLowerCase();
  const state = $('state').value;
  const side=scope.value, key=side?identifier(needle):'';
  let count = 0;
  pairs.forEach(pair => {
    const row = pair.dataset;
    pair.hidden = (active !== 'all' && row.group !== active) ||
      (delta && delta.value && !row.changes.split(' ').includes(delta.value)) ||
      (flag && flag.value && (flag.value==='any' ? !row.flags : !row.flags.split(' ').includes(flag.value))) ||
      (state && !row.states.split(' ').includes(state)) ||
      !!(needle && (side ?
        (!key || (row[side+'Pmid']!==key && row[side+'Doi'].trim().toLowerCase()!==key)) :
        !row.find.toLowerCase().includes(needle)));
    if (!pair.hidden) count++;
  });
  $('visible').textContent = count;
  $('empty').hidden = count > 0;
}
function choose(key) {
  active = key;
  groups.forEach(b => b.setAttribute('aria-pressed', b.dataset.key === key));
  filter();
}
function language(lang) {
  document.documentElement.lang = lang;
  document.title = 'NoticeTrace · ' + document.querySelector('h1 .' + lang).textContent;
  promptText();
  document.querySelectorAll('option').forEach(o => o.textContent = o.dataset[lang]);
}
groups.forEach(b => {
  b.disabled = false;
  b.onclick = () => choose(b.dataset.key);
});
scope.onchange = () => {promptText();filter()};
$('search').oninput = filter;
$('state').onchange = filter;
if (delta) delta.onchange = filter;
if(flag)flag.onchange=filter;
$('reset').onclick = () => {
  $('search').value = $('state').value = scope.value = '';
  promptText();
  if (delta) delta.value = '';
  if(flag)flag.value='';
  choose('all');
};
$('lang').onclick = () => language(document.documentElement.lang === 'en' ? 'zh' : 'en');
language('en');
filter();
function locate(){
  const target = location.hash.slice(1);
  const box = $(target);
  if(box && box.classList.contains('pair')){
    if(box.hidden)$('reset').click();
    box.open=true;
    box.scrollIntoView({block:'start'});
    box.querySelector('summary').focus({preventScroll:true});
  }
}
window.addEventListener('hashchange', locate);
locate();
document.documentElement.classList.add('js');
"""

_STYLE = """
:root { --ink:#142f36; --sub:#4d676b; --rule:#ced9d7; --green:#006557; --paper:#fcfcf9; }
* { box-sizing:border-box }
html[lang=en] .zh, html[lang=zh] .en, html:not(.js) .interactive, [hidden] { display:none!important }
body { margin:0; background:var(--paper); color:var(--ink);
  font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC",Arial,sans-serif;
  font-variant-numeric:tabular-nums; border-top:5px solid var(--green) }
main { width:min(1160px,94%); margin:auto }
button,input,select { font:inherit; color:inherit; background:white; border:1px solid #a9bcbb;
  border-radius:5px; padding:7px 11px; min-height:36px }
button,summary,select { cursor:pointer }
button:hover,summary:hover { background:#ebf4ef }
:focus-visible { outline:3px solid #127f9b; outline-offset:2px }
a { color:var(--green); text-underline-offset:3px }
a:hover { text-decoration-thickness:2px }
small { color:var(--sub); font-size:12px; font-weight:400 }
header,.tools { display:flex; gap:18px; align-items:center }
header { padding:14px 0; border-bottom:1px solid var(--rule) }
header strong { font: bold 22px Georgia,serif; letter-spacing:-.6px; margin-right:auto }
header i { color:var(--green); font:24px sans-serif; vertical-align:middle }
header button { font-size:13px; font-weight:600 }
h1 { font: normal clamp(30px,4vw,46px)/1.14 Georgia,"Songti SC",serif; letter-spacing:-1px; margin:27px 0 7px }
.lead { margin:0; color:var(--sub); font-size:16px }
.method { margin:10px 0 26px; color:var(--sub); font-size:14px; overflow-wrap:anywhere }
.method summary { width:fit-content; font-weight:600; color:var(--green) }
.method p { max-width:90ch; margin:8px 0 }
h2,h3 { margin:0 0 8px }
h2 { font-size:12px; letter-spacing:1.2px; text-transform:uppercase }
.both { --tone:#006557 }
.article_only { --tone:#275b96 }
.notice_only { --tone:#724789 }
.neither { --tone:#985111 }
.unassessable { --tone:#59656c }
.bar { height:7px; display:flex; background:var(--rule); border-radius:3px; overflow:hidden }
.bar i { background:var(--tone) }
.stats { display:grid; grid-template-columns:repeat(6,1fr); gap:6px; margin:9px 0 18px }
.stats button { text-align:left; padding:8px 10px; font-size:13px; border-color:transparent;
  background:transparent; line-height:1.35; color:var(--sub) }
.stats button:hover { border-color:var(--rule); background:white }
.stats button[aria-pressed=true] { border-color:#93bbb4; background:#e9f2ee; color:var(--ink) }
.stats b { display:block; font-size:26px; font-weight:600; color:var(--ink); margin-bottom:2px }
.stats button:not(.all) b::before,.result::before { content:""; display:inline-block;
  width:9px; height:9px; background:var(--tone); border-radius:50%; margin-right:7px; vertical-align:middle }
.compare { margin-top:10px; max-width:760px; width:100%; table-layout:fixed; border-collapse:collapse; text-align:right; font-size:13px }
.compare th:first-child { width:53%; font-weight:400; text-align:left }
.compare th,.compare td { padding:5px; border-bottom:1px solid var(--rule) }
.compare thead,.compare .standard { background:#e9f2ee; color:var(--ink) }
.compare .standard td,.compare .standard th:first-child { font-weight:bold }
.pair:target { outline:2px solid #00695c; outline-offset:2px; scroll-margin-top:18px }
.tools select { max-width:min(59vw,340px); text-overflow:ellipsis }
.tools { flex-wrap:wrap; gap:14px; padding:8px 0 15px; font-size:13px }
.tools label { display:flex; gap:9px; align-items:center }
input { width:min(24vw,310px) }
output { margin-left:auto; white-space:nowrap }
.grid { display:grid; align-items:center; grid-template-columns:minmax(218px,1.85fr) repeat(4,1fr) 1.3fr;
  gap:8px; padding:12px; font-size:13px }
.labels { background:#edf1f0; border-block:1px solid #b8c6c6; font-weight:600; position:sticky; top:0; z-index:1 }
.grid small { display:block; margin-top:2px }
.labels>span:first-child { padding-left:22px }
.pair { border-bottom:1px solid var(--rule); overflow-wrap:anywhere }
.pair summary { list-style:none }
.pair summary::-webkit-details-marker { display:none }
.identity { position:relative; padding-left:22px }
.identity::before { content:"+"; position:absolute; left:0; top:0; color:var(--green); font-size:18px }
.pair[open] .identity::before { content:"−" }
.identity b { font-size:14px }
.pair[open] { background:#f1f6f4 }
.state { color:#754411 }
.match { color:var(--green) }
.match::before { content:"✓ "; font-weight:bold }
.unavailable,.unresolved { color:#555b68; font-style:italic }
.result { font-weight:600; color:var(--tone) }
.evidence { display:grid; grid-template-columns:1fr 1fr; gap:18px; padding:6px 34px 18px; font-size:14px }
.evidence section { border-top:1px solid var(--rule); padding-top:12px; min-width:0 }
.evidence p { margin:3px 0 }
dl { display:grid; grid-template-columns:auto 1fr; gap:3px 14px; margin:10px 0 0; font-size:13px }
dt { color:var(--sub) }
dd { margin:0; font-family:ui-monospace,monospace }
.note { grid-column:1/-1 }
.identity .attention,.caution strong {color:#864812;font-weight:700}
.caution {overflow-wrap:anywhere;background:#fff8ee;padding:12px 16px;border-left:3px solid #a86124}
.caution ul {margin:4px 0 12px;padding-left:20px}
#empty { text-align:center; padding:24px 0 }
footer { color:var(--sub); padding:20px 0 35px; font-size:13px }
@media(max-width:950px) {
  .stats { grid-template-columns:repeat(3,1fr) }
  .tools { flex-wrap:wrap; gap:8px }
  .grid { grid-template-columns:repeat(4,1fr); padding:10px 6px; gap:8px 4px }
  .labels>span:first-child,.labels>span:last-child { display:none }
  .identity { grid-column:1/4 }
  .result { grid-area:1/4; text-align:right }
  .evidence { padding:6px 6px 18px }
  dl { grid-template-columns:1fr }
}
@media(max-width:640px) {
  main { width:93% }
  header { flex-wrap:wrap; gap:4px }
  header small { order:3; width:100% }
  .lead { font-size:14px }
  .stats button { padding:6px; font-size:12px }
  .stats b { font-size:22px }
  .tools label { flex-basis:100%; justify-content:space-between }
  .tools input,.tools select { flex:1; min-width:0 }
  .grid { font-size:12px; gap:7px 4px; padding-inline:2px }
  .grid small { font-size:11px }
  .labels { line-height:1.35 }
  .result::before { display:none }
  .identity { padding-left:16px }
  .evidence { grid-template-columns:1fr }
}
@media print {
  body { border:0; background:white }
  main { width:100% }
  .labels { position:static }
  .interactive { display:none }
  .pair,.overview { break-inside:avoid }
}
"""
