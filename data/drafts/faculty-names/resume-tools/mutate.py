import json, pathlib, re, subprocess, sys
root = pathlib.Path(sys.argv[1]); N = sys.argv[2]; CHECK = sys.argv[3]
def git(*a): return subprocess.run(["git", "-C", str(root), *a], capture_output=True, check=True, text=True).stdout
def rd(p): return (root / p).read_text(encoding="utf-8")
def wr(p, t): (root / p).parent.mkdir(parents=True, exist_ok=True); (root / p).write_text(t, encoding="utf-8")
def sub(p, a, b, n=1):
    t = rd(p); assert a in t, (p, a); wr(p, t.replace(a, b, n))
good = git("rev-parse", "HEAD").strip()
FW = "docs/diagrams/maxwell--faculties/maxwell--faculties.json"
def js(p, fn):
    d = json.loads(rd(p)); fn(d); wr(p, json.dumps(d, ensure_ascii=False, indent=1))
M = {
 "1 旧名 晨钟": (1, lambda: sub("SOUL.md", "听潮亭", "晨钟")),
 "1 旧名 护法": (1, lambda: sub("docs/concepts/readme.md", "化身", "化身和护法")),
 "6 会话框还是分身": (6, lambda: js("docs/diagrams/maxwell--framework/maxwell--framework.json", lambda d: d["boundaries"][0].update(label="分身"))),
 "6 subgraph 还是分身": (6, lambda: sub("docs/assets/mermaid/maxwell/maxwell--framework.mmd", "化身", "分身")),
 "3 简报标题没换": (3, lambda: sub("skills/daily-brief/SKILL.md", "听潮亭", "晨钟")),
 "1 旧词进了 worker.md": (1, lambda: sub("skills/action/references/worker.md", "## 一轮的命令", "研究员照旧。\n\n## 一轮的命令")),
 "1 旧词进了图 html": (1, lambda: sub("docs/assets/architecture/maxwell/maxwell--task-loop.html", "<body", "<!-- 馆员 -->\n<body")),
 "1 工程师进了别处": (1, lambda: sub("README.md", "## 六个技能", "工程师看这里。\n\n## 六个技能")),
 "1 wiki 工程师改写": (1, lambda: sub("docs/reference/wiki/ops.md", "维护 Wiki 站点的工程师", "新来的工程师")),
 "2 SOUL 两个名字对调": (2, lambda: (sub("SOUL.md", "👁️ 慧眼", "TMP"), sub("SOUL.md", "💎 本心", "👁️ 慧眼"), sub("SOUL.md", "TMP", "💎 本心"))),
 "2 README 表缺职责": (2, lambda: sub("README.md", "精准执行、代码生成、安全变更 |", "执行 |")),
 "2 速查标题缺名字": (2, lambda: sub("docs/concepts/user-guide/skills-basics.md", "## ✋ 妙手 · 知行：", "## ")),
 "2 overview 少一行": (2, lambda: sub("docs/concepts/user-guide/overview.md", "| 🧠元神 · 坐照 | `contemplation` |\n", "")),
 "3 标题少图腾": (3, lambda: sub("skills/influence/SKILL.md", "# 🗣️ ", "# ")),
 "3 description 改了": (3, lambda: sub("skills/action/SKILL.md", "description: 改代码", "description: 写代码")),
 "3 删了一条规矩": (3, lambda: sub("skills/action/references/worker.md", "- 别的 Bot 和主人开着的 worktree 一律不碰。\n", "")),
 "3 SOUL 第一列改字": (3, lambda: sub("SOUL.md", "| 报告、配图、视频、翻译、发布 Wiki、代拟消息 |", "| 报告、配图 |")),
 "4 原话改一字": (4, lambda: sub("README.md", "有用的废话", "没用的废话")),
 "4 图标错": (4, lambda: sub("README.md", "🏄", "🌊")),
 "5 少一条对抗线": (5, lambda: js(FW, lambda d: d["connections"].pop())),
 "5 系部串线": (5, lambda: js(FW, lambda d: d["connections"].append({"from": "f0", "to": "e1", "label": "对抗"}))),
 "5 框住了对抗目标": (5, lambda: js(FW, lambda d: d["boundaries"][0]["wraps"].append("e0"))),
 "5 framework 没嵌图": (5, lambda: sub("docs/concepts/framework.md", "maxwell--faculties-dark.png", "maxwell--framework-dark.png")),
 "5 替代文字少一个": (5, lambda: sub("README.md", "喉舌\"></picture>", "\"></picture>")),
 "6 mmd 配错": (6, lambda: sub("docs/assets/mermaid/maxwell/maxwell--framework.mmd", "妙手 · 知行<br/>action", "喉舌 · 影响<br/>action")),
 "6 会话框没写化身": (6, lambda: js("docs/diagrams/maxwell--framework/maxwell--framework.json", lambda d: d["boundaries"][0].update(label="会话"))),
 "6 浅色图没重出": (6, lambda: git("checkout", "origin/main", "--", "docs/assets/architecture/maxwell/maxwell--framework-light.png")),
 "7 改了图源没重算": (7, lambda: wr(FW, rd(FW) + "\n")),
 "7 有道门没过": (7, lambda: sub("docs/assets/architecture/maxwell/maxwell--faculties.finalize-summary.json", '"check": "pass"', '"check": "fail"')),
 "7 假 PNG": (7, lambda: wr("docs/assets/architecture/maxwell/maxwell--faculties-dark.png", "not png")),
 "7 本机路径": (7, lambda: wr("docs/assets/architecture/maxwell/maxwell--faculties.html", rd("docs/assets/architecture/maxwell/maxwell--faculties.html") + "<!-- /Users/someone/x -->")),
 "8 坏链接": (8, lambda: sub("README.md", "## 一核五翼\n", "## 一核五翼\n\n见 [这里](docs/nope.md)。\n")),
 "8 别页指来的锚点没了": (8, lambda: sub("docs/concepts/framework.md", "## 本体和会话", "## 本体和分身")),
 "9 原句改字": (9, lambda: sub("skills/_evals/triggers.jsonl", "谢谢，先这样。", "谢谢。")),
 "9 有一次错": (9, lambda: js("data/evals/triggers/2026-12-29-999999.json", lambda d: d["rows"].update({"让慧眼帮我处理一下这件事": ["perception", "action", "perception"]}))),
 "9 只跑两次": (9, lambda: js("data/evals/triggers/2026-12-29-999999.json", lambda d: d["rows"].update({"让本心帮我处理一下这件事": ["internalization"] * 2}))),
 "9 没有 none 句": (9, lambda: sub("skills/_evals/triggers.jsonl", '"want": "none"}\n{"say": "让', '"want": "none"}\n{"say": "让') if False else wr("skills/_evals/triggers.jsonl", "".join(l for l in rd("skills/_evals/triggers.jsonl").splitlines(True) if "修仙" not in l))),
 "10 还在等": (10, lambda: sub("data/plan/replace-negentropy.md", "**你 12-29 定的**", "等你发话。**你 12-29 定的**")),
 "10 结论改了": (10, lambda: sub("data/plan/replace-negentropy-附件.md", "| 照做 |", "| 改了 |")),
 "10 冒号后改了": (10, lambda: sub("data/plan/replace-negentropy-附件.md", "元神 · 坐照：规格", "元神 · 坐照：新规格")),
 "11 破折号": (11, lambda: sub("docs/concepts/readme.md", "化身", "化身——")),
 "11 手动折行": (11, lambda: sub("README.md", "五种熵增各有一个系部对着。", "五种熵增各有一个系部\n对着。")),
 "11 标题跳级": (11, lambda: sub("README.md", "## 一核五翼\n", "## 一核五翼\n\n#### 细节\n")),
 "11 超 8 个 ##": (11, lambda: sub("README.md", "## 六个技能", "## 甲\n\n## 乙\n\n## 丙\n\n## 六个技能")),
 "12 改了脚本": (12, lambda: wr("skills/action/scripts/loop.py", rd("skills/action/scripts/loop.py") + "# x\n")),
 "13 扫得出的串": (13, lambda: wr("docs/concepts/readme.md", rd("docs/concepts/readme.md") + "\nconfidential 资料。\n")),
}
for name, (n, fn) in M.items():
    git("reset", "--hard", "-q", good)
    fn(); git("add", "-A"); git("-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "core.hooksPath=/dev/null", "commit", "-qm", "m")
    p = subprocess.run([sys.executable, "-B", CHECK, N, str(n)], cwd=root, capture_output=True, text=True)
    print(("红" if p.returncode == 1 else f"!!退出{p.returncode}"), name, "|", (p.stdout + p.stderr).strip()[:170])
git("reset", "--hard", "-q", good)
