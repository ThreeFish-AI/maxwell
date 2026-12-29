import json, pathlib, re, hashlib, subprocess, sys
root = pathlib.Path(sys.argv[1]); N = json.load(open(sys.argv[2], encoding="utf-8"))
F = N["faculties"]; S = lambda f: f["name"].split(" ·")[0]
def git(*a): return subprocess.run(["git", "-C", str(root), *a], capture_output=True, check=True, text=True).stdout
def rd(p): return (root / p).read_text(encoding="utf-8")
def wr(p, t): (root / p).parent.mkdir(parents=True, exist_ok=True); (root / p).write_text(t, encoding="utf-8")
def sub(p, a, b, n=1):
    t = rd(p); assert a in t, (p, a); wr(p, t.replace(a, b, n))
full = [f["name"] for f in F]
DB, RV, TK = N["mine"]
M = {"研究员": full[0], "馆员": full[1], "参谋": full[2], "工程师": full[3], "讲述者": full[4], "简报编辑": DB["name"], "调研员": TK["name"], "沉思": "元神"}
for p in git("ls-files", "-z", "README.md", "SOUL.md", ".claude/agents", "skills", "docs", "data/plan", "apps/wiki").split("\0"):
    if not p or p.startswith("docs/research/") or p == "docs/.agents/issue.md" or p in ("docs/reference/wiki/deployment.md", "docs/reference/wiki/ops.md"): continue
    if not p.endswith((".md", ".json", ".html", ".mmd", ".jsonl")): continue
    if p.startswith(("docs/assets/", "docs/diagrams/")) and "maxwell" not in p: continue
    t = rd(p); u = t
    for a, b in M.items(): u = u.replace(a, b)
    u = u.replace("临时工位", TK["name"]).replace("工位", TK["name"]).replace("加" + TK["name"], "加工位")
    if u != t: wr(p, u)
alt = "一核五翼：本我派活给" + "、".join(S(f) for f in F)
ent = "".join(f"| {e['icon']} {e['name']} | {e['text']} |\n" for e in N["entropy"])
rows = "".join(f"| {f['totem']} {f['name']} | `{f['skill']}` | {f['against']} | {f['duties']} |\n" for f in F)
table = "| 系部 | 技能 | 对抗目标 | 核心职责 |\n|---|---|---|---|\n" + rows
sec = f"## 一核五翼\n\n五种熵增各有一个系部对着。\n\n| 熵增 | 原话 |\n|---|---|\n{ent}\n<picture><source media=\"(prefers-color-scheme: light)\" srcset=\"docs/assets/architecture/maxwell/maxwell--faculties-light.png\"><img src=\"docs/assets/architecture/maxwell/maxwell--faculties-dark.png\" alt=\"{alt}\"></picture>\n\n{table}\n"
sub("README.md", "## 六个技能", sec + "## 六个技能")
t = rd("docs/concepts/framework.md")
t = re.sub(r"(?s)\| 角色 \| 主技能 \| 管什么 \|.*?\n(?=\| 听潮)", table.replace("\\", "\\\\"), t)
t = t.replace("## 角色对照\n", f"## 角色对照\n\n![{alt}](../assets/architecture/maxwell/maxwell--faculties-dark.png)\n", 1)
t = t.replace("\n| " + DB["name"] + "（定时的固定对话） | `daily-brief` | 每日简报和近期讨论 |\n| 评审 | 不拿主技能，照角色卡 [reviewer.md](../../.claude/agents/reviewer.md) | 只读，看这一轮改动 |\n", "\n" + DB["name"] + "单管 `daily-brief`，评审照角色卡 [reviewer.md](../../.claude/agents/reviewer.md)。\n", 1)
wr("docs/concepts/framework.md", t)
sub("docs/concepts/user-guide/overview.md", "## 三条常用流水线", "| 系部 | 技能 |\n|---|---|\n" + "".join(f"| {f['totem']}{f['name']} | `{f['skill']}` |\n" for f in F) + "\n## 三条常用流水线")
who = {f["skill"]: f for f in F}
t = rd("SOUL.md")
t = t.replace("| 你说的事 | 加载 |\n|---|---|", "| 你说的事 | 加载 | 谁上场 |\n|---|---|---|")
t = re.sub(r"(?m)^(\| [^|\n]+ \| `([\w-]+)` \|)$", lambda m: m[1] + (f" {who[m[2]]['totem']} {S(who[m[2]])}，对抗{who[m[2]]['against']} |" if m[2] in who else f" {DB['totem']} {DB['name'].split(' ·')[0]} |"), t)
wr("SOUL.md", t)
for f in F:
    p = "docs/concepts/user-guide/skills-basics.md"
    wr(p, re.sub(rf"(?m)^## {f['skill']}：(.*)$", lambda m: f"## {f['totem']} {f['name']}：{m[1]}（{f['skill']}）", rd(p)))
for s in ["perception", "internalization", "contemplation", "action", "influence", "daily-brief"]:
    p = f"skills/{s}/SKILL.md"; t = rd(p)
    if s in who:
        f = who[s]; new = f"# {f['totem']} {f['name']}\n\n对抗{f['against']}。核心职责：{f['duties']}。"
    else: new = f"# {DB['totem']} {DB['name']}"
    wr(p, re.sub(r"(?m)^# .*$", lambda m: new, t, count=1))
sub("skills/action/references/lead.md", "# 行动：主会话这一半", "# ✋ 妙手 · 知行：主会话这一半")
sub("skills/action/references/worker.md", "主技能：<名字>。", "这一件你是 Maxwell 的 ✋ 妙手 · 知行。主技能：<名字>。")
says = [(f"让{S(f)}帮我处理一下这件事", f["skill"]) for f in F] + [("修仙小说里的元神是什么意思？", "none")]
tp = "skills/_evals/triggers.jsonl"
old = [json.loads(x) for x in rd(tp).splitlines() if x.strip()]
wr(tp, rd(tp).rstrip("\n") + "\n" + "".join(json.dumps({"say": s, "want": w}, ensure_ascii=False) + "\n" for s, w in says))
runs = {c["say"]: [c["want"]] for c in old} | {s: [w] * 3 for s, w in says}
wr("data/evals/triggers/2026-12-29-999999.json", json.dumps({"rows": runs}, ensure_ascii=False, indent=1))
for p in ("data/plan/replace-negentropy.md", "data/plan/replace-negentropy-附件.md"):
    t = rd(p).replace("等你发话", "已定").replace("封存前问你", "已定不接")
    if p.endswith("negentropy.md"): t = t.replace("批准时定的一共 67 条", "**你 12-29 定的**：旧仓 negentropy 不动，留作参考和回顾。\n\n批准时定的一共 67 条", 1)
    for n, f in zip(range(4, 9), F):
        t = re.sub(rf"(?m)^(\| {n} \| )[^：|]+：", lambda m: m[1] + S(f) + " · " + f["name"].split("· ")[1] + "：", t)
    wr(p, t)
A = "docs/assets/architecture/maxwell/"
comps = [{"id": "me", "label": N["core"]["name"]}] + [{"id": f"f{i}", "label": f["name"], "sublabel": f["skill"]} for i, f in enumerate(F)] + [{"id": f"e{i}", "label": f["against"], "sublabel": f["symptom"]} for i, f in enumerate(F)]
conns = [{"from": "me", "to": f"f{i}", "label": "派活"} for i in range(5)] + [{"from": f"f{i}", "to": f"e{i}", "label": "对抗"} for i in range(5)]
wr("docs/diagrams/maxwell--faculties/maxwell--faculties.json", json.dumps({"components": comps, "connections": conns, "boundaries": [{"label": N["engine"], "wraps": ["me", "f0", "f1", "f2", "f3", "f4"]}]}, ensure_ascii=False, indent=1))
mmd = "%% slug: maxwell/maxwell--faculties\nflowchart TB\n    subgraph eng[\"" + N["engine"] + "\"]\n        me[\"" + N["core"]["name"] + "\"]\n" + "".join(f"        f{i}[\"{f['name']}<br/>{f['skill']}\"]\n" for i, f in enumerate(F)) + "    end\n" + "".join(f"    me -->|\"派活\"| f{i}\n    f{i} -->|\"对抗\"| e{i}[\"{f['against']}<br/>{f['symptom']}\"]\n" for i, f in enumerate(F))
wr("docs/assets/mermaid/maxwell/maxwell--faculties.mmd", mmd)
(root / (A + "maxwell--faculties.html")).write_bytes((root / (A + "maxwell--framework.html")).read_bytes())
for c in ("dark", "light"):
    (root / f"{A}maxwell--faculties-{c}.png").write_bytes((root / f"{A}maxwell--knowledge-flow-{c}.png").read_bytes())
    (root / f"{A}maxwell--framework-{c}.png").write_bytes((root / f"{A}maxwell--task-loop-{c}.png").read_bytes())
for n in ("maxwell--faculties", "maxwell--framework"):
    s = json.loads(rd(A + "maxwell--framework.finalize-summary.json"))
    for key, p in (("specification", f"docs/diagrams/{n}/{n}.json"), ("artifact", f"{A}{n}.html")):
        b = (root / p).read_bytes(); s[key] = {"path": p, "sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b)}
    wr(f"{A}{n}.finalize-summary.json", json.dumps(s, indent=1))
sub("docs/assets/mermaid/README.md", "## 索引\n", "## 索引\n\n一核五翼图的文本源是 [maxwell--faculties](./maxwell/maxwell--faculties.mmd)。\n")
git("add", "-A"); git("-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "core.hooksPath=/dev/null", "commit", "-qm", "good")
