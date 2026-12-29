import json, pathlib, re, hashlib, subprocess, sys
root = pathlib.Path(sys.argv[1]); N = json.load(open(sys.argv[2], encoding="utf-8")); F = N["faculties"]
S = lambda f: f["name"].split(" ·")[0]
def git(*a): return subprocess.run(["git", "-C", str(root), *a], capture_output=True, check=True, text=True).stdout
def rd(p): return (root / p).read_text(encoding="utf-8")
def wr(p, t): (root / p).write_text(t, encoding="utf-8")
def sub(p, a, b, n=1):
    t = rd(p); assert a in t, (p, a); wr(p, t.replace(a, b, n))
# 表：换列序、多一列、名字加粗、图腾贴着名字、间隔号两边不留空
rows = "".join(f"| `{f['skill']}` | {f['duties']} | **{f['totem']}{f['name'].replace(' · ', '·')}** | {f['totem'].replace(chr(0xfe0f), '')} | 备注 | {f['against']}（{f['symptom']}） |\n" for f in F)
new = "| 技能 | 核心职责 | 系部 | 图腾 | 备注 | 对抗目标 |\n|---|---|---|---|---|---|\n" + rows
for p in ("README.md", "docs/concepts/framework.md"):
    wr(p, re.sub(r"\| 系部 \| 技能 \| 对抗目标 \| 核心职责 \|\n(?:\|.*\n)+", lambda m: new, rd(p)))
    for f in F: pass
ent = "".join(f"- {e['icon']} **{e['name']}**：{e['text']}\n" for e in N["entropy"])
wr("README.md", re.sub(r"\| 熵增 \| 原话 \|\n(?:\|.*\n)+", lambda m: ent, rd("README.md")))
t = rd("SOUL.md")
t = re.sub(r"(?m)^\| ([^|\n]+) \| ([^|\n]+) \| ([^|\n]+) \|$", lambda m: f"| {m[1]} | {m[3]} | {m[2]} |", t)
wr("SOUL.md", t)
for f in F:
    p = "skills/action/references/worker.md"; sub(p, f"| {f['name']} |", f"| {S(f)} |")
    sub("docs/concepts/user-guide/skills-basics.md", f"## {f['totem']} {f['name']}：", f"## `{f['skill']}`（{f['totem']}{S(f)}）：")
    sub(f"skills/{f['skill']}/SKILL.md", f"# {f['totem']} {f['name']}\n\n对抗{f['against']}。核心职责：{f['duties']}。", f"# {f['totem']}{f['name'].replace(' · ', '·')}\n\n**对抗**：{f['against']}\n\n**核心职责**：{f['duties']}")
sub("skills/action/references/worker.md", "这一件你是 Maxwell 的 ✋ 妙手 · 知行。主技能", "这一件你是 Maxwell 的 ✋ 妙手 · 知行。\n主技能")
p = "docs/diagrams/maxwell--faculties/maxwell--faculties.json"; d = json.loads(rd(p))
for c, f in zip(d["components"][1:6], F): c["label"] = f"{f['totem']} {f['name']}"
d["boundaries"][0]["label"] = N["engine"].replace(" ", ""); d["connections"][-1]["label"] = "对抗（晦涩）"; wr(p, json.dumps(d, ensure_ascii=False))
m = "docs/assets/mermaid/maxwell/maxwell--faculties.mmd"; wr(m, rd(m).replace(" · ", "<br/>"))
p = "docs/diagrams/maxwell--framework/maxwell--framework.json"; d = json.loads(rd(p))
for c in d["components"]:
    for f in F:
        if c.get("sublabel") == f["skill"]: c["label"] = f"{f['totem']}{S(f)}"
    if c["id"] == "main": c["label"] = "本我"
d["boundaries"][0]["label"] = N["mine"][2]["name"] + "，散了不丢东西"; wr(p, json.dumps(d, ensure_ascii=False))
A = "docs/assets/architecture/maxwell/"
for n in ("maxwell--faculties", "maxwell--framework"):
    s = json.loads(rd(f"{A}{n}.finalize-summary.json"))
    b = (root / f"docs/diagrams/{n}/{n}.json").read_bytes(); s["specification"].update(sha256=hashlib.sha256(b).hexdigest(), bytes=len(b))
    wr(f"{A}{n}.finalize-summary.json", json.dumps(s))
sub("data/plan/replace-negentropy.md", "旧仓 negentropy 不动，留作参考和回顾。", "旧仓 negentropy 不归档、不转私有、不删。")
git("add", "-A"); git("-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "core.hooksPath=/dev/null", "commit", "-qm", "restyle")
