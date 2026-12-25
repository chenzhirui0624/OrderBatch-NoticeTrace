"use strict";

const $ = id => document.getElementById(id);
const el = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};
const fmt = x => x.toLocaleString("zh-CN");
const columns = ["keys", "weights", "cached", "count", "setup", "slack"];
let presets, result, fromSample = "overlap", tab = "offers", revision = 0;
let timer;

function parseKeys(value) {
  const text = value.trim();
  if (text.startsWith("[")) {
    try {
      const arr = JSON.parse(text);
      if (Array.isArray(arr) && arr.every(item => typeof item === "string")) return arr;
    } catch {}
    throw new Error("以 [ 开头时，请填写完整 JSON 字符串数组，例如 [\"A\",\"B\"]。");
  }
  return text.split(/[,，]/).map(s => s.trim());
}

function showKeys(keys) {
  return keys.some(k => /[,，]/.test(k) || k.startsWith("[")) ? JSON.stringify(keys) : keys.join(", ");
}

function number(value) {
  if (!/^\d+$/.test(value.trim())) throw new Error("权重、上限和成本须填写非负整数。");
  return Number(value);
}

function fields() {
  const keys = parseKeys($("keys").value);
  const weights = $("weights").value.split(/[,，]/).map(number);
  const cached = $("cached").value.split(/\r?\n/).filter(row => row.trim()).map(parseKeys);
  return {keys, weights, cached, count: number($("count").value),
          setup: number($("setup").value), slack: number($("slack").value)};
}
function fill(obj) {
  $("keys").value = showKeys(obj.keys);
  $("weights").value = obj.weights.join(", ");
  $("cached").value = obj.cached.map(showKeys).join("\n");
  for (const field of ["count", "setup", "slack"]) $(field).value = obj[field];
  $("slackval").value = obj.slack;
}
function connection(up) {
  $("status").textContent = up ? "本机运行中" : "连接中断";
  $("status").classList.toggle("fail", !up);
}
function stale() {
  revision++;
  clearTimeout(timer);
  $("error").hidden = true;
  $("export").disabled = true;
  $("run").disabled = false;
  $("checked").className = "checked";
  $("checked").textContent = result ? "上次结果 · 待计算" : "等待计算";
}
function fail(message) {
  $("error").textContent = message;
  $("error").hidden = false;
  $("checked").className = "checked";
  $("checked").textContent = result ? "保留上次结果" : "暂未计算";
}
async function query(path, init) {
  let res;
  try {
    res = await fetch(path, init);
  } catch {
    connection(false);
    throw new Error("未连接到本机服务。请确认启动窗口保持开启，按终端中的网址重新打开。");
  }
  const payload = await res.json();
  connection(true);
  if (!res.ok) throw new Error(payload.error || "计算失败，请检查输入。");
  return payload;
}

function track(title, scheme, width) {
  const head = el("div", undefined, "line-head");
  head.append(el("b", title), el("span", scheme.groups.length + " 组　成本 " + fmt(scheme.cost)));
  const line = el("div", undefined, "track");
  line.style.gridTemplateColumns = "repeat(" + result.input.keys.length + ",minmax(0,1fr))";
  line.style.minWidth = width + "px";
  for (const g of scheme.groups) {
    const group = el("div", undefined, g.cached ? "group hit" : "group");
    group.style.gridColumn = "span " + g.keys.length;
    group.title = g.keys.join(" · ") + (g.cached ? "　整组复用" : "　新建") + "　成本 " + fmt(g.cost);
    group.setAttribute("aria-label", group.title);
    group.setAttribute("role", "img");
    for (const key of g.keys) group.append(el("span", key, "cell"));
    line.append(group);
  }
  $("blocks").append(head, line);
}

function render() {
  const {input, plan, baseline, offers, savings, group_limit:limit, minimum_groups:floor} = result;
  const reduction = baseline.cost ? (100 * savings / baseline.cost).toFixed(1) + "%" : null;
  for (const [id, value] of [["cost",plan.cost], ["delta",savings]]) {
    $(id).textContent = fmt(value);
    $(id).classList.toggle("big", value >= 1000000);
  }
  $("base").textContent = "基线成本 " + fmt(baseline.cost);
  $("percent").textContent = reduction ? "较基线降低 " + reduction : "基线成本为零";
  $("reused").textContent = plan.reused + " / " + plan.groups.length;
  $("budget").textContent = "允许 " + (floor === limit ? floor : floor + "–" + limit) + " 组";
  $("num").textContent = offers.length;
  $("blocks").replaceChildren();
  const cell = Math.max(33, Math.min(150, Math.max(...input.keys.map(k => Array.from(k).length)) * 13 + 14));
  const width = input.keys.length * cell;
  track("基线 · 依次填满", baseline, width);
  track("最优 · 整组复用", plan, width);
  $("blocks").scrollLeft = 0;
  const covered = plan.groups.filter(g => g.cached).reduce((s,g) => s + g.keys.length, 0);
  const fresh = plan.groups.length - plan.reused;
  const caption = $("explain");
  caption.replaceChildren(document.createTextNode("共 " + input.keys.length + " 条记录，"),
    el("b", "复用 " + covered + " 条"), document.createTextNode("。新建 " + fresh + " 组，权重合计 " +
    fmt(plan.cost - fresh * input.setup) + "，固定成本合计 " + fmt(fresh * input.setup) + "。"));
  if (width > $("blocks").clientWidth) caption.append(" 可横向滚动查看完整序列。");
  $("checked").textContent = "两种算法一致";
  $("checked").className = "checked ok";
  $("export").disabled = false;
  renderTable();
}

function renderTable() {
  for (const b of document.querySelectorAll("[data-tab]")) b.setAttribute("aria-pressed", b.dataset.tab === tab);
  if (!result) return;
  const host = $("table");
  host.replaceChildren();
  host.scrollTop = host.scrollLeft = 0;
  if (tab === "json") {
    host.append(el("pre", JSON.stringify(result, null, 2)));
    $("notes").textContent = "JSON 中的区间从 0 开始计数，含起点、不含终点。可导出后再次导入。";
    return;
  }
  const choices = tab === "offers";
  const rows = choices ? result.offers : result.plan.groups;
  const labels = choices ? ["位置", "缓存组", "所需余量", "可抵成本", "状态"] : ["位置", "记录", "权重和", "成本", "方式"];
  $("notes").textContent = choices ?
    "仅列出有正收益的匹配。位置从 1 开始，包含两端。所需余量指单独采用该区间所需的最少额外组数。重叠区间不能同时选取，可抵成本不能直接相加。" :
    "每个新建组在权重合计上加一次固定成本。整组缓存命中时实际成本为零。";
  if (!rows.length) {
    host.append(el("p","没有符合每组上限且能节省成本的缓存区间。","empty"));
    return;
  }
  const table = el("table"), head = table.createTHead().insertRow();
  table.setAttribute("aria-label", choices ? "缓存区间及采用状态" : "最优方案逐组成本");
  for (const label of labels) {
    const th = el("th",label); th.scope = "col"; head.append(th);
  }
  const body = table.createTBody();
  const chunk = 150;
  let offset = 0;
  function showMore() {
    const end = Math.min(offset+chunk,rows.length);
    for (;offset<end;offset++) {
      const r = rows[offset], row = body.insertRow();
      const cell = r.start + 1 === r.end ? String(r.end) : (r.start + 1) + " – " + r.end;
      const weights = choices ? r.minimum_slack : result.input.weights.slice(r.start,r.end).reduce((a,b) => a+b,0);
      for (const val of [cell,result.input.keys.slice(r.start,r.end).join(" · "),fmt(weights),fmt(choices ? r.credit : r.cost)]) row.insertCell().textContent = val;
      if (row.cells[1].textContent.length <= 14) row.cells[1].classList.add("short");
      const good = choices ? r.chosen : r.cached;
      const over = choices && r.minimum_slack > result.input.slack;
      const status = choices ? (good ? "已采用" : over ? "超出预算" : "未采用") : (good ? "复用" : "新建");
      row.insertCell().append(el("span",status,good ? "flag yes" : over ? "flag no" : "flag"));
    }
    if (offset < rows.length) {
      const more = el("button", "加载更多区间（" + offset + " / " + rows.length + "）", "plain more");
      more.addEventListener("click", () => {more.remove(); showMore();});
      host.append(more);
    }
  }
  host.append(table);
  showMore();
}

async function calculate(obj, sync = false, jump = false) {
  stale();
  const id = revision;
  $("run").disabled = true;
  $("checked").textContent = "正在计算";
  try {
    const body = JSON.stringify(obj === undefined ? fields() : obj);
    if (new Blob([body]).size > 131072) throw new Error("计算输入超过 128 KiB，请改用 Python 库。");
    const next = await query("/api/plan", {method: "POST",headers: {"Content-Type":"application/json"},body});
    if (id !== revision) return;
    result = next;
    if (sync) fill(next.input);
    render();
    if (jump && window.matchMedia("(max-width: 780px)").matches) $("result").scrollIntoView({block:"start"});
  } catch (err) {
    if (id === revision) fail(err.message);
  } finally {
    if (id === revision) $("run").disabled = false;
  }
}

function choose(key) {
  if (!presets || !Object.hasOwn(presets, key)) return;
  fromSample = key;
  $("preset").value = key;
  fill(presets[key]);
  calculate(presets[key]);
}

$("inputs").addEventListener("submit", event => {event.preventDefault(); calculate(undefined,false,true);});
$("preset").addEventListener("change", e => choose(e.target.value));
$("reset").addEventListener("click", () => choose(fromSample));
for (const field of columns) $(field).addEventListener("input", () => {
  stale();
  $("preset").value = "custom";
  if (field === "slack") {
    $("slackval").value = $("slack").value;
    timer = setTimeout(() => calculate(), 100);
  }
});
for (const b of document.querySelectorAll("[data-tab]")) b.addEventListener("click", () => {
  tab = b.dataset.tab; renderTable();
});
$("help").addEventListener("click", () => $("guide").showModal());
$("export").addEventListener("click", () => {
  if (!result || $("export").disabled) return;
  const file = new Blob([JSON.stringify(result, null, 2) + "\n"],{type:"application/json"});
  const a = el("a");
  a.href = URL.createObjectURL(file); a.download = "orderbatch-result.json";
  a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000);
});
$("import").addEventListener("click", () => $("file").click());
$("file").addEventListener("change", async () => {
  const file = $("file").files[0];
  $("file").value = "";
  if (!file) return;
  stale();
  const id = revision;
  try {
    if (file.size > 32000000) throw new Error("文件过大，请选择示例输入或导出结果。");
    const obj = JSON.parse(await file.text());
    if (revision !== id) return;
    const input = obj && obj.input && obj.plan ? obj.input : obj;
    $("preset").value = "custom";
    await calculate(input, true, true);
  } catch (err) {
    if (revision === id) fail(err instanceof SyntaxError ? "无法读取 JSON，请检查文件内容。" : err.message);
  }
});
(async () => {
  try {
    presets = await query("/api/samples");
    choose(fromSample);
  } catch (err) { fail(err.message); }
})();
