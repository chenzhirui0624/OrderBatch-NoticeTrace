"""Self-contained bilingual editorial worksheet. No telemetry or storage service."""

from html import escape
from urllib.parse import quote

from .flags import LABELS
from .interface import present
from .report import _bi as b

DECISIONS = {
    "pending": ("Pending", "待核查"),
    "request": ("Further evidence needed", "补充证据"),
    "relevant": ("Relevant to this passage", "与该段内容有关"),
    "unrelated": ("Does not affect this passage", "不影响该段内容"),
    "escalate": ("Refer to an editor", "交编辑复查"),
}
STATUS = {
    "both": ("Index and local evidence", "索引与本地证据"),
    "index": ("Index only", "仅索引"),
    "local": ("Local evidence only", "仅本地证据"),
    "none": ("No candidate", "未找到候选项"),
}
WHEN = {
    "conflict": ("Dates disagree", "日期有冲突"),
    "unknown": ("Chronology unknown", "日期不足"),
    "same_day": ("Same calendar day", "同一天"),
    "after": ("Notice later", "公告在后"),
    "before": ("Notice earlier", "公告在前"),
}


def anchor(url, en, zh):
    if not url:
        return ""
    return (
        '<a href="'
        + escape(url, quote=True)
        + '" rel="noreferrer noopener" target="_blank">'
        + b(en, zh)
        + " ↗</a>"
    )


def DOI(value):
    if not value:
        return b("No matching DOI yet", "暂无匹配 DOI")
    return anchor("https://doi.org/" + quote(value, safe="/"), value, value)


def option(code, labels):
    en, zh = map(escape, labels)
    return f'<option data-en="{en}" data-zh="{zh}" value="{code}">{en}</option>'


def _item(row, index):
    link = anchor(row["item_url"], "View item", "查看报道")
    proof = anchor(row["source_url"], "Evidence", "查看证据")
    note = row["change_note"]
    local = b(note, row["change_note_zh"] or note) if note else ""
    passage = b(row["locator"], row["locator_zh"] or row["locator"])
    status = b(*STATUS[row["evidence"]])
    when = b(*WHEN[row["date_state"]])
    lag = escape(row["notice_minus_item_days"])
    if lag and lag != "0":
        when += " · " + b(
            str(abs(int(lag))) + (" day" if abs(int(lag)) == 1 else " days"),
            str(abs(int(lag))) + " 天",
        )
    dates = [
        ("Item published", "报道日期", row["published"]),
        ("Article changed", "论文修改日", row["event_date"]),
        ("Publisher notice", "出版方公告", row["publisher_date"]),
        ("MED notice", "MED 公告", row["med_date"]),
    ]
    fields = "".join(
        "<div><small>" + b(en, zh) + "</small><strong>" + escape(val or "—") + "</strong></div>"
        for en, zh, val in dates
    )
    opts = "".join(option(k, v) for k, v in DECISIONS.items())
    alerts = [b(*LABELS[k]) for k in row.get("review_flags", "").split()]
    if row["other_types"]:
        alerts.append(
            b("Additional fields to check separately", "另查其他更新类型")
            + " · "
            + escape(row["other_types"])
        )
    if row["crossref_pair"]:
        progress = {
            "both": ("Crossref links in both directions", "Crossref 双向链接已匹配"),
            "article_only": ("Crossref link from paper only", "Crossref 只从原文指向公告"),
            "notice_only": ("Crossref link from notice only", "Crossref 只从公告指向原文"),
            "unassessable": ("Crossref directions unresolved", "Crossref 方向证据不足"),
            "neither": ("No exact Crossref link in either direction", "Crossref 两个方向均未匹配"),
        }
        alerts.append(b(*progress[row["crossref_pair"]]))
    for note in row["lookup_notes"].split(" / "):
        if note == "MED=0":
            alerts.append(b("No matching paper in MED", "MED 未匹配到原论文"))
        elif note:
            alerts.append(escape(note))
    if row["evidence"] in {"none", "local"}:
        alerts.append(b("Check publisher records manually", "请打开出版页手动核对"))
    detail = ("<p class='alert'>" + " · ".join(alerts) + "</p>") if alerts else ""
    return f"""<article data-key="{index}" data-ref="{escape(row["item_id"])}" data-a="{escape(row["article_doi"])}" data-n="{escape(row["notice_doi"])}" data-kind="{row["evidence"]}">
      <header><strong>{escape(row["item_id"])}</strong><span>{escape(row["outlet"])}</span>{link}<small>{status}</small></header>
      <h2>{passage}</h2>
      <div class="refs"><div>{b("Cited source", "引用的论文")}<br>{DOI(row["article_doi"])}</div>
      <div>{b("Candidate notice", "候选更正公告")}<br>{DOI(row["notice_doi"])}</div>
      <div>{b("Found via", "检出来源")}<br>{escape(row["route"] or "—")}</div></div>
      <div class="dates">{fields}<div class="when">{when}</div></div>
      <p>{local} {proof}</p>{detail}
      <div class="record"><label>{b("Editorial assessment", "核查意见")}<select>{opts}</select></label>
      <label>{b("Rationale or next check", "判断依据或后续核查")}<textarea maxlength="4000" rows="2"></textarea></label></div>
      </article>"""


def render(rows, stats):
    n, papers, notices = stats["items"], stats["articles"], stats["notices"]
    subtitle = b(
        f"{n} passages · {papers} papers · {notices} notices",
        f"{n} 处引用 · {papers} 篇论文 · {notices} 份公告",
    )
    entries = "".join(_item(row, i) for i, row in enumerate(rows))
    choices = option("", ("All decisions", "全部意见")) + "".join(
        option(k, v) for k, v in DECISIONS.items()
    )
    return present(
        f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer"><title>NoticeTrace · Editorial review</title><style>{
            CSS
        }</style></head>
<body><main data-id="{stats["identity"]}"><header><strong>NoticeTrace</strong><span>{
            b("Local worksheet", "本地工作表")
        }</span><button id="language">{b("中文", "English")}</button></header>
<h1>{b("Check a story against a correction", "报道与更正公告核查")}</h1>
<p class="subtitle">{subtitle}</p>
<p>{
            b(
                "Read the notice in context before deciding. A missing candidate can reflect index coverage. Intervals use the notice date, not the date the article changed.",
                "判断前请核对原文和公告。未发现候选公告可能源于索引范围有限。间隔按公告日期计算，论文实际修改时间需另查。",
            )
        }</p>
<div class="menu"><button class="primary" id="save">{
            b("Save progress", "保存进度")
        }</button><button id="load">{b("Restore progress", "导入进度")}</button>
<input hidden type="file" id="file" accept=".json"><button id="export">{
            b("Export all decisions", "导出全部意见")
        }</button><output id="progress"></output></div>
<p id="msg" role="status">{
            b(
                "Nothing is saved automatically. Save JSON before closing. Opening links contacts external websites.",
                "关闭前请保存 JSON 进度。页面不会自动保存，点击外链会访问第三方网站。",
            )
        }</p>
<div class="menu"><input id="find" type="search" aria-label="Search" placeholder="DOI / ID"><select aria-label="Decision" id="filter">{
            choices
        }</select><output id="counter"></output></div>
{entries}<p hidden id="empty">{
            b("No items match these filters.", "没有符合筛选条件的条目。")
        }</p></main><script>{JS}</script></body></html>""",
        "desk",
    )


CSS = """
*{box-sizing:border-box}body{margin:0;background:#f7f8f6;color:#16323b;font:15px/1.55 system-ui,sans-serif;border-top:5px solid #09645d}
main{width:min(96%,1024px);margin:0 auto;padding:0 10px 38px}header,.menu{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
header{padding:12px 0;border-bottom:1px solid #c8d5d3}header button,header small,output{margin-left:auto}
main>header strong{font:700 23px Georgia,serif}h1{font:500 clamp(26px,4vw,38px)/1.3 Georgia,serif;margin:20px 0 6px}
h2{font-size:18px;margin:12px 0}.subtitle{margin:0;color:#075e56;font-weight:600}button,select,input,textarea{font:inherit;border:1px solid #9cb5b1;color:#17333a;background:white;padding:7px 11px;border-radius:5px;max-width:100%}
button,select{cursor:pointer}button:hover,button.primary{background:#075f57;color:white}a{color:#075e56;text-underline-offset:3px}p{max-width:92ch}
article{overflow-wrap:anywhere;background:white;margin:16px 0;padding:0 20px 16px;border:1px solid #cedcd8;border-radius:6px}
article header{font-size:14px}article strong{font-weight:650}.refs,.dates,.record{display:grid;gap:12px;grid-template-columns:2fr 2fr 1fr;font-size:14px}
.dates{grid-template-columns:repeat(4,1fr) 1.3fr;background:#eff4f1;margin:14px 0;padding:10px 12px;border-left:3px solid #16685e}
.dates strong,small{display:block}small,#msg,.alert{color:#465d64;font-size:13px}.when{align-self:center;color:#0c514a;font-weight:600}
.alert{color:#605029;margin:4px 0}.menu{font-size:14px}.record{grid-template-columns:1fr 2fr;border-top:1px solid #d4dfdd;padding-top:12px;margin-top:14px}
label>select,textarea{display:block;width:100%;margin-top:4px}textarea{resize:vertical}
html[lang=en] .zh,html[lang=zh] .en,[hidden]{display:none!important}
@media(max-width:700px){.refs,.record{grid-template-columns:1fr}.dates{grid-template-columns:1fr 1fr}.when{grid-column:1/-1}article{padding:0 13px 15px}.menu{gap:6px}.menu button{font-size:13px}#find{width:46%}header small{margin-left:0}main{padding-inline:5px}}
"""

JS = r"""
"use strict";
const root=document.documentElement, $=id=>document.getElementById(id),
 rows=[...document.querySelectorAll('article')],identity=document.querySelector("main").dataset.id;
const tr=(en,zh)=>root.lang==="zh"?zh:en;
let dirty=false;
function decision(row){return row.querySelector("select").value}
function memo(row){return row.querySelector("textarea").value}
function update(){
 let visible=0, done=0;
 for(const r of rows){
  const state=decision(r);
  if(state!=="pending")done++;
  const term=$("find").value.trim();
  const match=term.startsWith("@id=")?r.dataset.ref===term.slice(4):r.textContent.toLowerCase().includes(term.toLowerCase());
  r.hidden=!!(($("filter").value && state!==$("filter").value)||!match);
  if(!r.hidden)visible++;
 }
 $("progress").textContent=tr("Assessed ","已判定 ")+done+" / "+rows.length+(dirty?tr(" · Unsaved"," · 尚未保存"):"");
 $("counter").textContent=visible+" / "+rows.length;$("empty").hidden=!!visible;
}
function language(lang){
 root.lang=lang;
 document.querySelectorAll("option").forEach(o=>o.textContent=o.dataset[lang]);
 update();
}
function values(){
 return rows.map(r=>({item_id:r.dataset.ref,article_doi:r.dataset.a,notice_doi:r.dataset.n,
    assessment:decision(r),note:memo(r)}))
}
function download(data, name, type){
 const url=URL.createObjectURL(new Blob([data],{type})),link=document.createElement("a");
 link.href=url;link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
$("save").onclick=()=>{
 download(JSON.stringify({identity,rows:values()},null,2),"NoticeTrace-progress.json","application/json");
 dirty=false;update();
};
function cell(v){
 let t=String(v);
 if(/^[\s\uFEFF]*[=+@\-]/.test(t)) t="'"+t;
 return '"'+t.replace(/"/g,'""')+'"'
}
$("export").onclick=()=>{
 const fields=["item_id","article_doi","notice_doi","assessment","note"];
 const csv=[fields.join(","),...values().map(r=>fields.map(k=>cell(r[k])).join(","))].join("\r\n")+"\r\n";
 download("\uFEFF"+csv,"NoticeTrace-decisions.csv","text/csv;charset=utf-8");
};
$("load").onclick=()=>$("file").click();
$("file").onchange=async()=>{
 try{
  const file=$("file").files[0]; if(!file)return;
  const data=JSON.parse(await file.text());
  if(data.identity!==identity||!Array.isArray(data.rows)||data.rows.length!==rows.length)throw Error();
  data.rows.forEach((r,i)=>{
    const source=rows[i].dataset;
    if(r.item_id!==source.ref||r.article_doi!==source.a||r.notice_doi!==source.n||
       typeof r.note!=="string"||r.note.length>4000||
       ![...rows[i].querySelectorAll("option")].some(o=>o.value===r.assessment))throw Error()
  });
  if(dirty&&!confirm(tr("Replace unsaved decisions?","覆盖尚未保存的意见？")))return;
  data.rows.forEach((r,i)=>{
    rows[i].querySelector("select").value=r.assessment;
    rows[i].querySelector("textarea").value=r.note;
  });
  dirty=false;update();
  $("msg").textContent=tr("Restored. Remember to save any further edits.","进度已导入。继续修改后请重新保存。");
 }catch(e){$("msg").textContent=tr("Invalid or mismatched progress file. No decisions changed.","进度文件无效或与本批次不匹配。原有意见已保留。")}
 finally{$("file").value=""}
};
$("find").oninput=update;$("filter").onchange=update;
for(const r of rows){
 r.querySelector("select").onchange=()=>{dirty=true;update()};
 r.querySelector("textarea").oninput=()=>{dirty=true;update()};
}
window.addEventListener("beforeunload",e=>{if(dirty){e.preventDefault();e.returnValue=""}});
$("language").onclick=()=>language(root.lang==="en"?"zh":"en");
const start=new URLSearchParams(location.search);
const item=start.get("item");
if(item&&rows.some(r=>r.dataset.ref===item))$("find").value="@id="+item;
language(start.get("lang")==="zh"?"zh":root.lang);
"""
