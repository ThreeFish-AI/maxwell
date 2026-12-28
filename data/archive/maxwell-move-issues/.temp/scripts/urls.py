import pathlib, re, subprocess, concurrent.futures as cf
urls = set()
for f in ("docs/.agents/issue.md", "docs/.agents/knowledge-map.md", "docs/.agents/pdf-harness-engineering-parity.md"):
    for t in re.findall(r"\]\(<?(https://github\.com/ThreeFish-AI/(?:negentropy|vibe-video)/blob/[0-9a-f]{7,40}/[^)\s>]+?)>?\)", pathlib.Path(f).read_text()):
        urls.add(t.split("#")[0])
def code(u):
    for _ in range(3):
        c = subprocess.run(["curl", "-s", "-o", "/dev/null", "-m", "60", "-w", "%{http_code}", u], capture_output=True, text=True).stdout
        if c != "000":
            break
    return u, c
with cf.ThreadPoolExecutor(4) as ex:
    res = list(ex.map(code, sorted(urls)))
print("旧仓", sum("/negentropy/" in u for u in urls), "vibe-video", sum("/vibe-video/" in u for u in urls), "非200", [(c, u) for u, c in res if c != "200"])
