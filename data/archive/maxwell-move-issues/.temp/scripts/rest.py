import subprocess, re
NEG = "/Users/cm.huang/orca/workspaces/negentropy/converter-mineru"
VV = ".temp/vibe-video.git"
P = "apps/negentropy-influence/pipeline"
def show(repo, spec):
    return subprocess.run(["git", "-C", repo, "show", spec], capture_output=True, text=True).stdout
def section(text, pat):
    m = re.search(pat, text, re.M)
    if not m:
        return None
    rest = text[m.end():]
    n = re.search(r"^#{2,3} ", rest, re.M)
    return text[m.start(): m.end() + (n.start() if n else len(rest))]
# 4575: 规格在旧仓哪一版首次齐全
for c in ("f73b1ec40d", "ba5b13657f"):
    t = show(NEG, f"{c}:{P}/skills/06-remotion-implementation.md")
    s = re.search(r"^## .*3D 点缀.*?(?=^## )", t, re.M | re.S)
    body = s[0] if s else ""
    print("4575", c, "节标题:", bool(s), "| 小节:", re.findall(r"^### (.+)$", body, re.M), "| 起始行", t[: s.start()].count("\n") + 1 if s else None, "长", body.count("\n"))
# 4339: 唯一例外那句是不是随 I-173 进来的
for c in ("12ddf1f4f3", "03459b74d6"):
    t = show(NEG, f"{c}:{P}/skills/01-source-extraction.md")
    print("4339", c, "多章节:", "多章批量取证" in t, "| 归档即分发:", "归档即分发" in t, "| 唯一一处:", "唯一一处" in t)
# 4221: §6.5 在 I-169 当天的版本
for c in ("12ddf1f4f3",):
    t = show(NEG, f"{c}:{P}/INDEXTTS-2.5-ADVANCED.md")
    print("4221", c, re.findall(r"^#{2,4} 6\.5.*$", t, re.M))
