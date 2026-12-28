import pathlib, re, subprocess, concurrent.futures as cf
ROOT = pathlib.Path(".").resolve()
FILES = ["docs/.agents/issue.md", "docs/.agents/knowledge-map.md", "docs/.agents/pdf-harness-engineering-parity.md"]
def blob(ref, path):
    r = subprocess.run(["git", "show", f"{ref}:{path}"], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None
urls, missing, secbad = set(), [], []
SEC = re.compile(r"^[^\[\]（）()]{0,6}?§ ?(\d+(?:\.\d+)*[a-z]?)")
for f in FILES:
    for n, line in enumerate((ROOT / f).read_text().split("\n"), 1):
        for m in re.finditer(r"\[((?:[^\[\]]|\[[^\]]*\])*)\]\(<?([^)\s>]+)>?\)", line):
            text, target = m[1], m[2]
            if target.startswith("http"):
                if re.match(r"https://github\.com/ThreeFish-AI/(negentropy|vibe-video)/blob/", target):
                    urls.add(target.split("#")[0])
                continue
            path = target.split("#")[0]
            if not path or re.search(r"(?:^|/)(?:path(?:/.*)?|\?!.*|\.\.\.|url)$", path):
                continue
            p = (ROOT / f).parent.joinpath(path).resolve()
            if not p.is_relative_to(ROOT) or p.exists():
                continue
            rel = p.relative_to(ROOT).as_posix()
            where = next((r for r in ("origin/move-site", "899ecd7") if blob(r, rel) is not None), None)
            missing.append((f, n, rel, where))
            after = line[m.end():]
            for s in re.findall(r"§ ?(\d+(?:\.\d+)*[a-z]?)", text) + SEC.findall(after):
                body = blob(where, rel) if where else ""
                heads = re.findall(r"^#{2,6} +(?:§ ?)?(\d+(?:\.\d+)*[a-z]?)[.、 ：:]", body or "", re.M)
                print("sec", f, n, rel.rsplit("/", 1)[-1], "§" + s, "OK" if s in heads else "MISS")
def code(u):
    return u, subprocess.run(["curl", "-s", "-o", "/dev/null", "-m", "30", "-w", "%{http_code}", u], capture_output=True, text=True).stdout
with cf.ThreadPoolExecutor(4) as ex:
    res = list(ex.map(code, sorted(urls)))
print("negentropy 网址", sum("/negentropy/" in u for u in urls), "vibe-video 网址", sum("/vibe-video/" in u for u in urls))
print("非 200:", [(c, u) for u, c in res if c != "200"])
print("本分支没有的链接目标", len(missing), "其中两个来源分支里都找不到:", [x for x in missing if x[3] is None])
