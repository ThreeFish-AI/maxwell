"""全部带行号或 §号的链接。用法: scan_refs.py [条目号 ...]  (不带参数则全列)"""
import pathlib, re, subprocess, sys, urllib.parse

NEG = "/Users/cm.huang/orca/workspaces/negentropy/converter-mineru"
FILES = ["docs/.agents/issue.md", "docs/.agents/pdf-harness-engineering-parity.md"]
LINK = re.compile(r"\[((?:[^\[\]]|\[[^\]]*\])*)\]\(([^()\s]*(?:\([^()]*\))?[^()\s]*)\)")
OLD_URL = re.compile(r"https://github\.com/ThreeFish-AI/negentropy/(?:blob|tree)/([0-9a-f]{7,40})/([^#?]+)(?:#(.*))?$")
AFTER = re.compile(r"^[\s`）)]{0,3}(?:[（(]?\s*(?:第\s*([\d\s、,~～到至/\-–]+?)\s*行|[:：]\s*(\d{1,5}(?:\s*[-–~,、]\s*\d{1,5})*)|(?:lines?|L)\s*(\d{1,5}(?:\s*[-–~,、]\s*L?\d{1,5})*)|(§\s*[\d.]+[a-z]?)))", re.I)
IN_TEXT = re.compile(r":(\d{1,5}(?:\s*[-–]\s*\d{1,5})?(?:\s*[,、]\s*\d{1,5}(?:\s*[-–]\s*\d{1,5})?)*)|第\s*(\d[\d\s、,~～到至\-–]*)\s*行|(?:lines?\s|\bL)(\d{1,5}(?:\s*[-–]\s*L?\d{1,5})?)|(§\s*[\d.]+[a-z]?)", re.I)


def git(*a):
    r = subprocess.run(["git", "-C", NEG, "-c", "core.quotePath=false", *a], capture_output=True, text=True, errors="replace")
    return r.stdout if r.returncode == 0 else ""


def refs(line, m):
    """(行号区间列表, §号列表)"""
    text, url = m[1], m[2]
    spans, secs = [], []
    blob = [x for g in IN_TEXT.findall(text) for x in g[:3] if x]
    secs += [g[3] for g in IN_TEXT.findall(text) if g[3]]
    anchor = re.search(r"#L(\d+)(?:-L(\d+))?$", url)
    if anchor:
        blob.append(f"{anchor[1]}-{anchor[2] or anchor[1]}")
    a = AFTER.match(line[m.end():m.end() + 60])
    if a:
        blob += [x for x in a.groups()[:3] if x]
        secs += [a[4]] if a[4] else []
    for chunk in blob:
        for part in re.split(r"\s*[,、/]\s*", chunk.replace("L", "")):
            n = [int(x) for x in re.findall(r"\d+", part)]
            if n:
                spans.append((n[0], n[-1]))
    return list(dict.fromkeys(spans)), list(dict.fromkeys(secs))


def main(only):
    n = 0
    for f in FILES:
        lines = pathlib.Path(f).read_text().split("\n")
        cur = "head"
        for i, line in enumerate(lines, 1):
            if x := re.match(r"## (I-\d+)", line):
                cur = x[1]
            for m in LINK.finditer(line):
                spans, secs = refs(line, m)
                if not spans and not secs:
                    continue
                if only and cur not in only:
                    continue
                n += 1
                url = m[2]
                o = OLD_URL.match(url)
                if o:
                    ref, p = o[1], urllib.parse.unquote(o[2])
                    body = git("show", f"{ref}:{p}").split("\n")
                    where = f"{ref[:9]} {p.rsplit('/', 1)[-1]}({len(body)})"
                else:
                    p = str(pathlib.Path(f).parent.joinpath(url.split("#")[0]))
                    body = []
                    where = url[:60]
                before = line[max(0, m.start() - 90):m.start()]
                after = line[m.end():m.end() + 70]
                print(f"\n### {f[-9:]}:{i} {cur} {where} 行={spans} 节={secs}")
                print(f"  句: …{before}【{m[1][:70]}】{after}…")
                for a, b in spans[:4]:
                    if body:
                        seg = [(k, body[k - 1]) for k in range(a, min(b, a + 5) + 1) if 0 < k <= len(body)]
                        print("  L%d-%d: " % (a, b) + (" ⏎ ".join(s.strip() for _, s in seg)[:260] or "(超出文件)"))
    print(f"\n共 {n} 处", file=sys.stderr)


main(set(sys.argv[1:]))
