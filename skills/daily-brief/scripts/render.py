"""把一份报告的数据排成三种样子：全文 md、网页、聊天里那几句。简报拆成一条条也在这里。只排版：不读外面，也不改数据。"""
import datetime as dt, html, itertools, re

TZ = dt.timezone(dt.timedelta(hours=8))
KIND = {"daily": "日报", "weekly": "周报", "monthly": "月报", "quarterly": "季报", "yearly": "年报"}
LAST = {"daily": "平时", "weekly": "上周", "monthly": "上月", "quarterly": "上季", "yearly": "去年"}
STATE = {"on": ("✓", "顺利", "good"), "risk": ("▲", "有风险", "warn"), "stuck": ("■", "卡住", "bad"), "done": ("✓", "完成", "good"), "pause": ("‖", "先放着", "mute")}
MARK = {"yes": ("✓", "做到了", "good"), "no": ("✕", "没做到", "bad"), "drop": ("–", "不做了", "mute"), "later": ("○", "还没到", "mute")}
NUMS = [("done", "做完的事", "件"), ("merged", "合入的 PR", "个"), ("left", "手上的事", "件"), ("oldest", "手上最久的", "天"), ("new", "新开的事", "件"), ("dropped", "并掉或不做的", "件"), ("cycle", "一件从开到完，中位数", "小时")]
MORE = [("bounced", "首次评审就打回的", "件"), ("cost", "花费，按公开价折合", "美元")]  # 周报以上才有
LEVEL = {"泄露": ("■", "泄露", "bad"), "严重": ("■", "严重", "bad"), "高危": ("▲", "高危", "warn")}
LOST, QUIET = "没读到", "这一段没有新记录。"
WEEK = "一二三四五六日"
LINK = r"\[([^\]]+)\]\((https?://(?:[^\s()]|\([^\s()]*\))+)\)"  # 网址里成对的括号也算在内，维基百科的网址常有


def at(ms, form="%m-%d %H:%M"): return dt.datetime.fromtimestamp(ms / 1000, TZ).strftime(form)
def day(text): d = dt.date.fromisoformat(text); return f"{d.month} 月 {d.day} 日 周{WEEK[d.weekday()]}"
def nums(kind): return NUMS + MORE * (kind != "daily")
def num(v): return v if v == LOST else "没有" if v is None else f"{v:,.1f}".rstrip("0").rstrip(".") if isinstance(v, float) else f"{v:,}"
def plain(s): return re.sub(r"\[([^\]]+)\]\((?:[^()]|\([^()]*\))*\)", r"\1", str(s)).replace("**", "").replace("`", "")
def due(p): return p.get("when") or day(p["date"])
def near(a, b): return a + (" " if str(b)[:1].isascii() else "") + str(b)  # 中文和英文之间空一格
def high(v): return 0 if v == LOST else v  # 画柱子用
def pressing(x): return [{"level": "泄露", **r} for r in x.get("leaks", [])] + [a for a in x.get("alerts", []) if a["level"] == "严重"]  # 排在「要你定的」前面
def span(x): return f"{at(x['from'], '%Y-%m-%d %H:%M')} 到 {at(x['to'], '%Y-%m-%d %H:%M')}" + (f"，{at(x['since'], '%m-%d')} 才开始有记录" if x.get("since") else "")
def ask(a): return f"{a['what']}{'' if a['what'][-1] in '？。' else '。'}我建议：{a['advice']}"


def title(x):
    d = dt.datetime.fromtimestamp((x["to"] - 1) / 1000, TZ)
    name = {"daily": f"{d.month} 月 {d.day} 日 周{WEEK[d.weekday()]}", "weekly": f"{d.month} 月 {d.day} 日 周{WEEK[d.weekday()]}", "monthly": f"{d.year} 年 {d.month} 月", "quarterly": f"{d.year} 年第 {(d.month + 2) // 3} 季度", "yearly": f"{d.year} 年"}
    return f"{KIND[x['kind']]} · {name[x['kind']]}"


def change(m):
    """指标写成「从 → 到」。from 是 null 表示以前没有这个数。"""
    unit = m.get("unit") or ""; unit = unit if unit == "%" else f" {unit}"; tail = f"，目标 {num(m['target'])}{unit}" if m.get("target") is not None else ""
    return (f"{num(m['from'])} → {num(m['to'])}{unit}" if m.get("from") is not None else f"{num(m['to'])}{unit}") + tail


def gates(p): g = p.get("gates") or []; return f"{sum(bool(i['ok']) for i in g)}/{len(g)} 关" if g else ""


def upcoming(p):
    n = p.get("next") or {}
    return f"{due(n)} {n['what']}" if n else ""


# ---------- 简报 ----------

def brief(raw):
    """把一份简报拆开：一档一组，每条拆成标题、日期、正文、跟你的关系、链接。认不出格式的行整行留着，一行不丢。"""
    lead, groups = "", []
    for s in filter(None, map(str.strip, raw.splitlines())):
        if m := re.match(r"#+\s+(.+)", s): groups.append({"name": m[1], "items": []}); continue
        if not groups and not lead and (m := re.match(r"\*\*[^*]+\*\*：(.+)", s)): lead = m[1]; continue
        if not groups: groups.append({"name": "", "items": []})
        put, body = groups[-1]["items"].append, re.sub(r"^(?:\d+\.|-)\s+", "", s)
        if body == s: put({"head": m[1]} if (m := re.fullmatch(r"\*\*([^*]+)\*\*", s)) else {"note": s}); continue
        name, day_, rest = m.groups() if (m := re.match(r"\*\*(.+?)\*\*(?:（([^）]*)）)?[。：:]?\s*(.*)$", body)) else ("", "", body)
        links = m[0] if (m := re.search(r"(?:\[[^\]]*\]\((?:[^()]|\([^()]*\))*\)\s*)+$", rest)) else ""; say, _, you = rest[:len(rest) - len(links)].partition("跟你的关系：")
        put({"title": name, "when": day_ or "", "say": say.strip(), "you": you.strip(), "links": links})
    return {"lead": lead, "groups": groups}


def musts(news): return [i for g in (news or {}).get("groups", []) if g["name"] == "必须知道" for i in g["items"] if i.get("title")]


# ---------- 全文 ----------

def text(x, news=None):
    o = [f"**{title(x)}**（{span(x)}）", "", x["headline"], ""] + [QUIET, ""] * bool(x.get("empty"))
    part = lambda name, lines: o.extend([f"**{name}**", *lines, ""]) if lines else None
    part("没读到的", [f"- {g}" for g in x.get("missing", [])])
    part("先处理的", [f"- {r['level']}：{r['what']}（{r['where']}）。{r['do']}" for r in pressing(x)])
    part("关键结果", [f"- **{r['project']}**：{r['what']}" + (f"。{r['metric']['name']} {change(r['metric'])}" if r.get("metric") else f"。没有数字：{r['no_number']}") + (f"。{r['why']}" if r.get("why") else "") + (f"（{r['proof']}）" if r.get("proof") else "") for r in x["results"]])
    part("要你定的", [f"- {ask(a)}" for a in x.get("ask", [])])
    lines = []
    for p in x["projects"]:
        n, tail = p.get("next") or {}, gates(p)
        lines += [f"- **{p['name']}**（{STATE[p['state']][1]}{'，' + tail if tail else ''}）：{p['say']}"] + [f"  - {d}" for d in p.get("done") or []]
        if n: lines += [f"  - 下一个节点：{upcoming(p)}" + (f"，把握 {n['sure']}%" if n.get("sure") is not None else "") + (near("，差", n["lack"]) if n.get("lack") else "")]
    part("各个项目", lines)
    part("上次说要做的", [f"- {MARK[b['mark']][1]}：{b['text']}" + (f"。{b['say']}" if b.get("say") else "") for b in x.get("back", [])])
    part("接下来要做的", [f"{i}. {due(p)} → {p['what']} → {p['done_when']}" for i, p in enumerate(x["plan"], 1)])
    part("卡着的", [f"- {s['what']}：{near('等', s['who'])}，从 {day(s['since'])} 起，{s['push']}" for s in x.get("stuck", [])])
    part("复盘", [f"- 本来想{r['wanted']}，实际{r['got']}，因为{r['because']}。以后{r['change']}（`{r['file']}`）" for r in x.get("retro", [])])
    part("外面的消息", ([f"- {news['lead']}"] if news and news["lead"] else []) + ([f"- 全文在 `{x['brief']}`"] if x.get("brief") else []) + [f"- {i['title']}" + (f"：{i['you']}" if i["you"] else "") for i in musts(news)])
    part("论文", [f"- [{p['title']}]({p['link']})：{p['did']}。跟你的关系：{p['you']}。站不住的地方：{p['weak']}。精读：{p['read']}" for p in x.get("papers", [])])
    part("安全告警", [f"- {a['level']}：{a['what']}（{a['where']}）。{a['do']}" for a in x.get("alerts", [])])
    part("自检", [f"- {d['what']}：{d['do']}" for d in x.get("doctor", [])])
    part("提效有没有用", [f"- {s}" for s in x.get("faster", [])])
    if x.get("record"): o += [f"例行检查的全文和出处在 `{x['record']}`。", ""]
    part("数字", table(x))
    return "\n".join(o).rstrip() + "\n"


def table(x):
    n = x["numbers"]; now, old = n["now"], n.get("before")
    rows = [f"| {name}（{unit}） | {num(now[k])} | {num(old[k]) if old else '没记'} |" for k, name, unit in nums(x["kind"])]
    if now.get("kept"): rows += [f"| 上次计划做到的 | {now['kept'][0]}/{now['kept'][1]} | |"]
    if (now.get("kept_below") or [0, 0])[1]: rows += [f"| 其间每份报告的计划，做到的 | {now['kept_below'][0]}/{now['kept_below'][1]} | |"]
    return ["", f"| | 这次 | {LAST[x['kind']]} |", "| --- | --- | --- |", *rows] + ([f"\n{n['note']}"] if n.get("note") else [])


# ---------- 聊天 ----------

def chat(x, where, show=None, news=None):
    o = [f"**{title(x)}**" + (f"（{at(x['since'], '%m-%d')} 才开始有记录）" if x.get("since") else ""), "", x["headline"]] + ["", QUIET] * bool(x.get("empty"))
    if x.get("missing"): o += ["", f"没读到：{'；'.join(x['missing'])}"]
    if rows := pressing(x): o += ["", "**先处理的**"] + [f"- {r['level']}：{r['what']}（{r['where']}）。{r['do']}" for r in rows]
    if x["results"]: o += ["", "**关键结果**"] + [f"- **{r['project']}**：{r['what']}" + (f"（{r['metric']['name']} {change(r['metric'])}）" if r.get("metric") else "") for r in x["results"]]
    if x.get("ask"): o += ["", "**要你定的**"] + [f"- {ask(a)}" for a in x["ask"]]
    cell = lambda s: " ".join(str(s).split()).replace("|", "／")
    if x["projects"]: o += ["", "| 项目 | 状态 | 现在怎样 | 下一个节点 |", "| --- | --- | --- | --- |"] + [f"| {cell(p['name'])} | {STATE[p['state']][0]} {STATE[p['state']][1]} | {cell(p['say'])} | {cell(upcoming(p)) or '没有'} |" for p in x["projects"]]
    if (rows := musts(news)) or news and news["lead"]: o += ["", "**外面最要紧的**" + (f"：{news['lead']}" if news["lead"] else "")] + [f"- **{i['title']}**" + (f"：{i['you']}" if i["you"] else "") for i in rows]
    if x.get("papers"): o += ["", "**论文**"] + [f"- [{p['title']}]({p['link']})：{p['did']}" for p in x["papers"]]
    if show: o += ["", f'::orca-visual{{file="{show}" title="{title(x)}"}}']
    return "\n".join(o + ["", f"全文和数据：`{where}`"]) + "\n"


# ---------- 网页 ----------

def esc(s): return html.escape(str(s))


def rich(s):
    """正文里只认三种写法：链接、代码、加粗。先转义再换，链接只放行 http(s)，别的照原样显示。"""
    mark = lambda s: re.sub(LINK + r"|`([^`]+)`|\*\*(.+?)\*\*", lambda m: link(m[2], mark(m[1])) if m[2] else f"<code>{m[3]}</code>" if m[3] else f"<b>{mark(m[4])}</b>", s)
    return mark(esc(s))
def link(url, name): return f'<a href="{url}" target="_blank" rel="noreferrer">{name}</a>'  # 两样都要先转义过


def chip(kind, key): icon, name, tone = kind[key]; return f'<span class="chip {tone}"><i aria-hidden="true">{icon}</i>{name}</span>'
def tip(s): return f'data-tip="{esc(s)}" tabindex="0"'


def bars(series, keys, tall):
    """按天（周、月）的柱子。keys 是 [(字段, 名字, 颜色)]，同一张图同一个刻度。"""
    top = max([high(s[k]) for s in series for k, *_ in keys] + [1]); every = 1 if len(series) <= 16 else 5
    cols = "".join(f'<div class="col" {tip(s["label"] + "：" + "，".join(f"{n} {s[k]}" for k, n, _ in keys))}><div class="stack">' + "".join(f'<i class="{c}" style="height:{high(s[k]) / top * 100:.1f}%"></i>' for k, _, c in keys) + f'</div><small>{esc(s["tick"]) if i % every == 0 else ""}</small></div>' for i, s in enumerate(series))
    return f'<div class="plot{" tall" if tall else ""}"><span class="top">{top}</span><div class="cols">{cols}</div></div>'


def mini(series, key):
    top = max([high(s[key]) for s in series] + [1])
    return '<div class="mini" aria-hidden="true">' + "".join(f'<i style="height:{max(high(s[key]) / top * 100, 4 if high(s[key]) else 0):.0f}%"></i>' for s in series) + "</div>"


def tiles(x):
    n = x["numbers"]; now, old, s = n["now"], n.get("before") or {}, x["series"]
    ref = lambda k: "" if old.get(k) is None else f"{LAST[x['kind']] if x['kind'] != 'daily' else '开始时' if k in ('left', 'oldest') else '前 7 天日均'} {num(old[k])}"
    one = lambda name, val, unit, sub, extra="": f'<div class="kpi"><span>{name}</span><b>{val}<small>{"" if val == LOST else unit}</small></b><em>{esc(sub)}</em>{extra}</div>'
    kept = now.get("kept"); below = now.get("kept_below")
    got = [one(name, num(now[k]), unit, ref(k), mini(s, k) if k in ("done", "merged", "left") else "") for k, name, unit in NUMS[:4]]
    got += [one("上次计划做到", f"{kept[0]}/{kept[1]}" if kept and kept[1] else "—", "条" if kept and kept[1] else "", f"其间每份报告 {below[0]}/{below[1]}" if below and below[1] else "" if kept and kept[1] else "上一份还没有计划")]
    return "".join(got + [one("等你定", str(len(x.get("ask", []))), "件", "")])


def track(m):
    """有起点又有目标的指标：左端是起点，右端是目标，填到现在走到的地方。"""
    a, b, t = m.get("from"), m["to"], m.get("target")
    if a is None or t is None or a == t: return ""
    part = max(0.0, min(1.0, (b - a) / (t - a)))
    return f'<div class="track" {tip(m["name"] + "：" + change(m))}><i style="width:{part * 100:.0f}%"></i></div><div class="ends"><span>起点 {num(a)}</span><span>目标 {num(t)}</span></div>'


def result(r):
    m = r.get("metric"); unit = esc((m or {}).get("unit") or "")
    big = f'<div class="big">{f"<s>{num(m["from"])}</s><u>→</u>" if m.get("from") is not None else ""}<b>{num(m["to"])}</b><small>{unit}</small></div><p class="mname">{esc(m["name"])}</p>{track(m)}' if m else f'<p class="mname">没有数字：{esc(r["no_number"])}</p>'
    return f'<article class="card"><span class="tag">{esc(r["project"])}</span><h3>{rich(r["what"])}</h3>{big}' + (f'<p>{rich(r["why"])}</p>' if r.get("why") else "") + (f'<p class="proof">凭据：{rich(r["proof"])}</p>' if r.get("proof") else "") + "</article>"


def project(p):
    n, g = p.get("next") or {}, p.get("gates") or []
    seg = f'<div class="gates" {tip("；".join(("过了 " if i["ok"] else "还差 ") + plain(i["name"]) for i in g))}>' + "".join(f'<i class="{"ok" if i["ok"] else ""}"></i>' for i in g) + f'</div><p class="sub">{gates(p)}，还差：{esc("、".join(plain(i["name"]) for i in g if not i["ok"]) or "没有")}</p>' if g else ""
    strip = p.get("strip") or []
    old = '<div class="strip">' + "".join(f'<i class="{STATE[s["state"]][2]}" {tip(s["date"] + "：" + STATE[s["state"]][1])}></i>' for s in strip) + f'<span>前 {len(strip)} 份的状态</span></div>' if len(strip) > 2 else ""
    goal = f'<p class="next"><b>{esc(due(n))}</b> {rich(n["what"])}' + (f'<span class="sub">把握 {n["sure"]}%' + (rich(near("，差", n["lack"])) if n.get("lack") else "") + "</span>" if n.get("sure") is not None else "") + "</p>" if n else ""
    more = f'<details><summary>做成的 {len(p["done"])} 件</summary><ul>' + "".join(f"<li>{rich(d)}</li>" for d in p["done"]) + "</ul></details>" if p.get("done") else ""
    return f'<article class="card"><header><h3>{esc(p["name"])}</h3>{chip(STATE, p["state"])}</header><p>{rich(p["say"])}</p>{old}{seg}{goal}{more}</article>'


def agenda(x):
    """计划和各项目的节点按日子排在一起。"""
    rows = [(p["date"], due(p), p["project"], rich(p["what"]), f'做成这样算完：{rich(p["done_when"])}', "") for p in x["plan"]]
    known = {(p["date"], p["project"]) for p in x["plan"]}
    rows += [(n["date"], due(n), p["name"], rich(n["what"]), "这个项目的下一个节点", "goal") for p in x["projects"] if (n := p.get("next")) and (n["date"], p["name"]) not in known]
    return '<ol class="agenda">' + "".join(f'<li class="{c}"><time>{esc(w)}</time><div><span class="tag">{esc(pr)}</span> {what}<p class="sub">{sub}</p></div></li>' for _, w, pr, what, sub, c in sorted(rows, key=lambda r: r[0])) + "</ol>"


def effort(x):
    rows = x["by_project"]; a, b = max([high(r["done"]) for r in rows] + [1]), max([high(r["merged"]) for r in rows] + [1])
    bar = lambda v, top, name: f'<td><div class="hbar" {tip(f"{name} {v}")}><i style="width:{high(v) / top * 100:.0f}%"></i><span>{v}</span></div></td>'
    return '<table class="effort"><thead><tr><th>项目</th><th>做完的事（件）</th><th>合入的 PR（个）</th></tr></thead><tbody>' + "".join(f'<tr><th>{esc(r["name"])}</th>{bar(r["done"], a, r["name"] + " 做完的事")}{bar(r["merged"], b, r["name"] + " 合入的 PR")}</tr>' for r in rows) + "</tbody></table>"


def outside(news):
    """外面的消息：今天的简报原样排成卡片，头一行那句放最上面，下面一档一节；小标题和认不出格式的行照原来的位置插在中间。"""
    card = lambda i: '<article class="card">' + (f'<h3>{rich(i["title"])}</h3>' if i["title"] else "") + (f'<p class="sub">{esc(i["when"])}</p>' if i["when"] else "") + (f'<p>{rich(i["say"])}</p>' if i["say"] else "") + (f'<p class="you"><b>跟你的关系</b>{rich(i["you"])}</p>' if i["you"] else "") + (f'<p class="proof">{rich(i["links"])}</p>' if i["links"] else "") + "</article>"
    out = f'<section><p class="lead">{rich(news["lead"])}</p></section>' if news["lead"] else ""
    for g in news["groups"]:
        out += "<section>" + (f'<h2>{esc(g["name"])}</h2>' if g["name"] else "")
        for cards, rows in itertools.groupby(g["items"], lambda i: "title" in i): out += f'<div class="grid">{"".join(map(card, rows))}</div>' if cards else "".join(f'<h3 class="part">{rich(i["head"])}</h3>' if "head" in i else f'<p class="note">{rich(i["note"])}</p>' for i in rows)
        out += "</section>"
    return out


def paper(p):
    row = lambda name, s: f"<p><b>{name}</b>：{rich(s)}</p>"
    return f'<article class="card"><h3>{link(esc(p["link"]), esc(p["title"])) if re.match("https?://", p["link"]) else esc(p["title"])}</h3><p>{rich(p["did"])}</p><p class="you"><b>跟你的关系</b>{rich(p["you"])}</p>{row("站不住的地方", p["weak"])}{row("要不要精读", p["read"])}</article>'


def tabbed(tabs):
    """网页的页签：(键, 名字, 要留意的, 内容)。藏在别的页签里又要留意的，在页签上露个数。没有脚本或打印时依次全显示。"""
    tabs = [t for t in tabs if t[3]]
    mark = lambda f: f'<span class="chip {STATE[f[0]][2]}"><i aria-hidden="true">{STATE[f[0]][0]}</i><b aria-hidden="true">{f[1]}</b><span>{esc(f[2])}</span></span>' if f else ""
    head = "".join(f'<button type="button" role="tab" id="tab-{k}" aria-controls="panel-{k}" data-key="{k}">{esc(name)}{mark(f)}</button>' for k, name, f, _ in tabs)
    return f'<div class="tabs" role="tablist" aria-label="报告的几个部分" hidden>{head}</div>' + "".join(f'\n<div class="panel" role="tabpanel" id="panel-{k}" aria-labelledby="tab-{k}" tabindex="0">{body}</div>' for k, _, _, body in tabs)


def page(x, news=None):
    s, n = x["series"], x["numbers"]; old = n.get("before") or {}
    sec = lambda name, body, note="", kind="": f'<section{kind}><h2>{name}</h2>' + (f'<p class="note">{esc(note)}</p>' if note else "") + f"{body}</section>" if body else ""
    lis = lambda rows: '<ul class="plain">' + "".join(f"<li>{r}</li>" for r in rows) + "</ul>" if rows else ""
    trend = '<div class="grid two"><figure><figcaption>每' + x["step"] + '做完和新开<span class="legend"><i class="s1"></i>做完<i class="s2"></i>新开</span></figcaption>' + bars(s, [("done", "做完", "s1"), ("new", "新开", "s2")], True) + "</figure><figure><figcaption>每" + x["step"] + "结束时手上的事</figcaption>" + bars(s, [("left", "手上", "s0")], True) + "</figure></div>"
    trend += f'<details><summary>看成表</summary><table class="data"><thead><tr><th>{x["step"]}</th><th>做完</th><th>新开</th><th>手上</th><th>合入 PR</th></tr></thead><tbody>' + "".join(f'<tr><th>{esc(r["label"])}</th><td>{r["done"]}</td><td>{r["new"]}</td><td>{r["left"]}</td><td>{r["merged"]}</td></tr>' for r in s) + "</tbody></table></details>"
    table = f'<table class="data"><thead><tr><th></th><th>这次</th><th>{LAST[x["kind"]]}</th></tr></thead><tbody>' + "".join(f'<tr><th>{name}（{unit}）</th><td>{num(n["now"][k])}</td><td>{num(old[k]) if k in old else "没记"}</td></tr>' for k, name, unit in nums(x["kind"])) + "</tbody></table>"
    warn = lambda rows: lis([f'{chip(LEVEL, r["level"])} {rich(r["what"])}（{rich(r["where"])}）<p class="sub">{rich(r["do"])}</p>' for r in rows]); leaks = [{"level": "泄露", **r} for r in x.get("leaks", [])]; alerts = x.get("alerts", [])
    more = lambda body: body + f'<p class="note more">全文和出处：<code>{esc(x["record"])}</code></p>' if body and x.get("record") else body; lost = next((g.partition("：")[2] for g in x.get("missing", []) if g.startswith("今天的简报：")), f"{x['brief']} 打不开" if x.get("brief") else "没登记过")
    halt, risk = (sum(p["state"] == k for p in x["projects"]) for k in ("stuck", "risk")); held = len(x.get("stuck", []))
    body = tabbed([
        ("all", "总览", None, (f'<section><p class="note">{QUIET}</p></section>' if x.get("empty") else "") + sec("没读到的", lis([rich(g) for g in x.get("missing", [])])) + sec("先处理的", warn(pressing(x)))
            + sec("要你定的", lis([f'{rich(a["what"])}<p class="sub">我建议：{rich(a["advice"])}</p>' for a in x.get("ask", [])]))
            + f'<section aria-label="数字"><div class="kpis">{tiles(x)}</div></section>'
            + sec("关键结果", f'<div class="grid">{"".join(map(result, x["results"]))}</div>')
            + sec("外面最要紧的", lis([f'<b>{rich(i["title"])}</b><p class="sub">{rich(i["you"])}</p>' for i in musts(news)]))),
        ("projects", "项目", ("stuck" if halt else "risk", halt + risk, "，".join(f"{v} 个{w}" for v, w in ((halt, "卡住"), (risk, "有风险")) if v)) if halt + risk else None,
            sec("各个项目", f'<div class="grid">{"".join(map(project, x["projects"]))}</div>', kind=' class="solo"')),
        ("plan", "计划与复盘" if x.get("retro") else "计划", ("stuck", held, f"{held} 件卡着") if held else None, sec("接下来", agenda(x))
            + sec("上次说要做的", lis([f'{chip(MARK, b["mark"])} {rich(b["text"])}' + (f'<p class="sub">{rich(b["say"])}</p>' if b.get("say") else "") for b in x.get("back", [])]))
            + sec("卡着的", lis([f'{rich(b["what"])}<p class="sub">{rich(near("等", b["who"]))}，从 {day(b["since"])} 起；{rich(b["push"])}</p>' for b in x.get("stuck", [])]))
            + sec("复盘", lis([f'本来想{rich(r["wanted"])}，实际{rich(r["got"])}，因为{rich(r["because"])}。<p class="sub">以后{rich(r["change"])}（<code>{esc(r["file"])}</code>）</p>' for r in x.get("retro", [])]))),
        ("news", "外面的消息", None, outside(news) if news else sec("外面的消息", f"<p>没读到今天的简报：{rich(lost)}</p>") if x["kind"] == "daily" else ""),
        ("papers", "论文", None, more(sec("这周的论文", f'<div class="grid">{"".join(map(paper, x["papers"]))}</div>' if x.get("papers") else ""))),
        ("health", "体检", ("stuck", len(rows), f"{len(rows)} 处要先处理") if (rows := pressing(x)) else None, more(sec("公开仓库里的泄露", warn(leaks)) + sec("安全告警", warn(alerts)) + sec("自检", lis([f'{rich(d["what"])}<p class="sub">{rich(d["do"])}</p>' for d in x.get("doctor", [])])))),
        ("data", "数据", None, (sec("精力花在哪", effort(x)) if x["by_project"] else "") + sec("走势", trend) + sec("全部数字", table, n.get("note", "")) + sec("提效有没有用", lis([rich(s) for s in x.get("faster", [])]))),
    ])
    parts = {"TITLE": esc(title(x)), "SPAN": esc(span(x)), "HEAD": rich(x["headline"]), "BODY": body}
    return re.sub(r"@@([A-Z]+)@@", lambda m: parts[m[1]], PAGE)  # 一遍换完：填进去的字里再有 @@BODY@@ 也不会被当成占位


PAGE = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light dark"><title>@@TITLE@@</title>
<style>
:root{--ink:var(--foreground,light-dark(#191919,#efefef));--dim:var(--muted-foreground,light-dark(#5f5f5f,#a3a3a3));--paper:var(--background,light-dark(#f9f9f9,#0b0b0b));--box:var(--card,light-dark(#fff,#191919));--line:var(--border,light-dark(#e2e2e2,#333));--quiet:light-dark(#e4e4e4,#3a3a3a);--s0:light-dark(#8a8a8a,#8f8f8f);--s1:light-dark(#257de0,#338ced);--s2:light-dark(#f47230,#e76624);--good:#0aac23;--warn:#fbb315;--bad:#dc3c3d;--link:light-dark(#1b64be,#84b9f3)}
html{scrollbar-gutter:stable}*{box-sizing:border-box}body{margin:0;padding:28px 20px 48px;background:var(--paper);color:var(--ink);font:14px/1.6 var(--font-sans,system-ui,-apple-system,"PingFang SC",sans-serif)}
main{max-width:1040px;margin:0 auto}a{color:var(--link)}code{font-size:.9em;overflow-wrap:anywhere}
h1{font-size:15px;font-weight:600;margin:0}.span{color:var(--dim);margin:0 0 12px;font-size:13px}.head{font-size:22px;line-height:1.45;font-weight:600;margin:0;max-width:44em;text-wrap:pretty}.lead{font-size:16px;font-weight:600;max-width:52em;text-wrap:pretty}
section{margin-top:28px}h2{font-size:16px;margin:0 0 10px}h3{font-size:15px;line-height:1.45;margin:0}p{margin:0}.note,.sub{color:var(--dim);font-size:13px}.note{margin-bottom:8px}
.card,.kpi,figure,.plain,.agenda,table{background:var(--box);border:1px solid var(--line);border-radius:var(--radius,10px)}
.grid{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr))}.grid.two{grid-template-columns:repeat(auto-fit,minmax(min(100%,380px),1fr))}
.card{padding:16px;display:flex;flex-direction:column;gap:8px;min-width:0}.card header{display:flex;justify-content:space-between;gap:8px;align-items:center}.proof{color:var(--dim);font-size:13px;margin-top:auto}
.tag{display:inline-block;font-size:12px;color:var(--dim);border:1px solid var(--line);border-radius:99px;padding:0 8px;align-self:flex-start;white-space:nowrap}
.chip{display:inline-flex;align-items:center;gap:6px;font-size:13px;white-space:nowrap}.chip i{font-style:normal;font-size:10px;width:18px;height:18px;border-radius:50%;display:inline-grid;place-items:center;color:#fff;background:var(--s0)}.chip.good i{background:var(--good)}.chip.warn i{background:var(--warn);color:#0b0b0b}.chip.bad i{background:var(--bad)}
.kpis{display:grid;gap:10px;grid-template-columns:repeat(6,1fr)}@media(max-width:900px){.kpis{grid-template-columns:repeat(3,1fr)}}.kpi{padding:12px 14px;display:flex;flex-direction:column;min-width:0}.kpi span{color:var(--dim);font-size:13px}.kpi b{font-size:28px;line-height:1.25;font-weight:600}.kpi small,.big small{font-size:13px;font-weight:400;margin-left:4px;color:var(--dim)}.kpi em{font-style:normal;color:var(--dim);font-size:12px;min-height:1.6em}
.mini{display:flex;align-items:flex-end;gap:2px;height:24px;margin-top:auto;padding-top:6px;box-sizing:content-box}.mini i{flex:1;background:var(--s1);opacity:.55;border-radius:1px 1px 0 0}.mini i:last-child{opacity:1}
.big{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap}.big b{font-size:28px;line-height:1.2;font-weight:600}.big s,.big u{text-decoration:none;color:var(--dim);font-size:18px}.big small{margin-left:-4px}.mname{color:var(--dim);font-size:13px;margin-top:-6px}
.track{height:8px;border-radius:4px;background:var(--quiet);overflow:hidden}.track i{display:block;height:100%;background:var(--s1);border-radius:4px}.ends{display:flex;justify-content:space-between;color:var(--dim);font-size:12px;margin-top:-4px}
.gates{display:flex;gap:2px;height:8px}.gates i{flex:1;background:var(--quiet);border-radius:2px}.gates i.ok{background:var(--s1)}.next .sub{display:block}.part{margin:14px 0 8px}.part:first-child{margin-top:0}.more{margin:14px 0 0}
.you{border-left:3px solid var(--s1);padding-left:10px;font-size:13px}.you b{display:block;font-weight:600}
.strip{display:flex;gap:2px;align-items:center}.strip i{width:12px;height:12px;border-radius:2px;background:var(--s0)}.strip .good{background:var(--good)}.strip .warn{background:var(--warn)}.strip .bad{background:var(--bad)}.strip span{font-size:12px;color:var(--dim);margin-left:6px}
ul{margin:6px 0 0;padding-left:18px}.plain,.agenda{list-style:none;margin:0;padding:0}.plain li,.agenda li{padding:12px 16px}.plain li+li,.agenda li+li{border-top:1px solid var(--line)}.agenda li{display:grid;grid-template-columns:8.5em 1fr;gap:12px}.agenda time{font-weight:600}.agenda .goal time{font-weight:400;color:var(--dim)}
summary{cursor:pointer;color:var(--dim);font-size:13px}table{border-collapse:separate;border-spacing:0;width:100%;overflow:hidden}th,td{text-align:left;padding:7px 14px;font-weight:400}thead th{color:var(--dim);font-size:13px}tbody tr>*{border-top:1px solid var(--line)}.data td{font-variant-numeric:tabular-nums}.data{margin-top:8px}
.effort th:first-child{white-space:nowrap;width:1%}.effort td{width:44%}.hbar{display:flex;align-items:center;gap:8px;padding-right:2.5em}.hbar i{height:14px;background:var(--s1);border-radius:0 4px 4px 0;flex:none}.hbar span{font-variant-numeric:tabular-nums}
figure{margin:0;padding:14px 16px 10px;min-width:0}figcaption{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;font-size:13px;margin-bottom:8px}.legend{color:var(--dim);display:inline-flex;gap:6px;align-items:center}.legend i{width:10px;height:10px;border-radius:2px}.s0{background:var(--s0)}.s1{background:var(--s1)}.s2{background:var(--s2)}
.plot{position:relative;border-top:1px solid var(--line)}.top{position:absolute;top:2px;left:0;font-size:11px;color:var(--dim)}.cols{display:flex;padding-left:22px}.col{flex:1;min-width:0;text-align:center}.stack{padding:0 1px;display:flex;align-items:flex-end;justify-content:center;gap:2px;height:120px;border-bottom:1px solid var(--s0)}.stack i{flex:0 1 12px;border-radius:4px 4px 0 0}.col small{font-size:11px;color:var(--dim);white-space:nowrap}.col:hover .stack,.col:focus .stack{background:light-dark(#0000000a,#ffffff12)}
[data-tip]:focus{outline:2px solid var(--s1);outline-offset:1px}#tip{position:fixed;z-index:9;max-width:280px;padding:6px 10px;border-radius:8px;background:var(--popover,light-dark(#fff,#262626));color:var(--popover-foreground,var(--ink));border:1px solid var(--line);box-shadow:0 4px 14px #0003;font-size:13px;pointer-events:none}
.tabs{position:sticky;top:0;z-index:5;display:flex;gap:4px;margin-top:20px;background:var(--paper);border-bottom:1px solid var(--line);overflow-x:auto;scrollbar-width:none}.tabs[hidden]{display:none}.tabs button{flex:none;display:inline-flex;align-items:center;gap:8px;padding:10px 14px;border:0;background:none;color:var(--dim);font:inherit;font-size:15px;font-weight:600;cursor:pointer}.tabs button:hover{color:var(--ink)}.tabs [aria-selected=true]{color:var(--ink);box-shadow:inset 0 -3px var(--s1)}
.tabs .chip{font-weight:400;color:var(--dim)}.tabs .chip b{display:none;font-weight:600}
.tabs button:focus{outline:none}.tabs button:focus-visible{outline:2px solid var(--s1);outline-offset:-2px}.panel:focus-visible{outline:2px solid var(--s1);outline-offset:6px}.tabbed .panel>section:first-child{margin-top:20px}.tabbed .solo>h2{display:none}
@media(max-width:560px){body{padding:20px 12px 36px}.head{font-size:19px}.agenda li{grid-template-columns:1fr;gap:2px}.effort td{padding-inline:8px}.kpis{grid-template-columns:repeat(2,1fr)}}
@media(max-width:560px){.tabs{gap:0}.tabs button{padding-inline:10px}.tabs .chip b{display:inline}.tabs .chip span{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}}
@media print{.tabs{display:none}.panel{display:block!important;content-visibility:visible!important}.tabbed .solo>h2{display:block}}
</style></head><body><main>
<h1>@@TITLE@@</h1><p class="span">@@SPAN@@</p><p class="head">@@HEAD@@</p>
@@BODY@@
</main><div id="tip" role="status" hidden></div>
<script>
const bar=document.querySelector('.tabs'),tabs=[...bar.children],panels=tabs.map(t=>document.getElementById(t.getAttribute('aria-controls')));
const open=i=>tabs.forEach((t,k)=>{t.setAttribute('aria-selected',k===i);t.tabIndex=k===i?0:-1;panels[k].hidden=k===i?false:'until-found'});
const go=i=>{open(i);const y=panels[i].getBoundingClientRect().top+scrollY-bar.offsetHeight;if(scrollY>y)scrollTo(0,y);try{history.replaceState(null,'','#'+tabs[i].dataset.key)}catch{}};
const start=()=>open(Math.max(0,tabs.findIndex(t=>'#'+t.dataset.key===location.hash)));
document.documentElement.classList.add('tabbed');bar.hidden=false;start();addEventListener('hashchange',start);
bar.addEventListener('click',e=>{const t=e.target.closest('[role=tab]');if(t)go(tabs.indexOf(t))});
bar.addEventListener('keydown',e=>{if(e.altKey||e.ctrlKey||e.metaKey||e.shiftKey)return;const n=tabs.length,i=tabs.indexOf(e.target),to={ArrowRight:(i+1)%n,ArrowLeft:(i+n-1)%n,Home:0,End:n-1}[e.key];if(i<0||to===undefined)return;e.preventDefault();go(to);tabs[to].focus()});
panels.forEach((p,i)=>p.addEventListener('beforematch',()=>open(i)));
const tip=document.getElementById('tip');
const show=e=>{const t=e.target.closest('[data-tip]');if(!t){tip.hidden=true;return}tip.textContent=t.dataset.tip;tip.hidden=false;const r=t.getBoundingClientRect(),w=tip.offsetWidth,h=tip.offsetHeight;tip.style.left=Math.max(8,Math.min(innerWidth-w-8,r.left+r.width/2-w/2))+'px';tip.style.top=(r.top-h-8>4?r.top-h-8:r.bottom+8)+'px'};
addEventListener('pointerover',show);addEventListener('focusin',show);addEventListener('focusout',()=>tip.hidden=true);addEventListener('scroll',()=>tip.hidden=true,true);
</script></body></html>
"""
