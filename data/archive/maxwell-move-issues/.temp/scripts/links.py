"""盘点和改写两份笔记里的链接。用法: links.py list | apply"""
import collections, importlib.util, pathlib, posixpath, re, subprocess, sys, urllib.parse

NEG = "/Users/cm.huang/orca/workspaces/negentropy/converter-mineru"
PIN = "291b2f864c"
OLD_URL = "https://github.com/ThreeFish-AI/negentropy"
FILES = ["docs/.agents/issue.md", "docs/.agents/pdf-harness-engineering-parity.md"]

spec = importlib.util.spec_from_file_location("D", "/Users/cm.huang/.orca/bots/attention/data/checks/move-docs/check.py")
D = importlib.util.module_from_spec(spec)
spec.loader.exec_module(D)


def neg(*a):
    r = subprocess.run(["git", "-C", NEG, "-c", "core.quotePath=false", *a], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


HAVE = set(D.tree("HEAD")) | set(D.tree("origin/move-site")) | {f for f in D.tree("899ecd7") if f.startswith(("apps/perceives/", "docs/"))}
HAVE_DIRS = D.ups(HAVE)
OLD = set(neg("ls-tree", "-r", "--name-only", PIN).split("\n"))
OLD_DIRS = D.ups(OLD)


def moved(p):
    return p.replace("apps/negentropy-perceives/", "apps/perceives/").replace("apps/negentropy-wiki/", "apps/wiki/")


def here(p):
    return p in HAVE or p in HAVE_DIRS


def found(f, text):
    """每个链接: (行号, 是不是图, 原始写法, 起, 止)。代码块和行内代码里的不算。"""
    seen = D.TICK.sub(D.blank, D.FENCE.sub(D.blank, text))
    for rx in D.LINKS:
        for m in rx.finditer(seen):
            a, b = m.span("u")
            yield seen.count("\n", 0, a) + 1, m["img"] in ("!", "img"), text[a:b], a, b


def history(p):
    """旧仓里最后一个还有 p 的提交。"""
    last = neg("log", "-1", "--format=%H", PIN, "--", p)
    for ref in (last, last + "^") if last else ():
        if neg("cat-file", "-t", f"{ref}:{p}"):
            return neg("rev-parse", "--short=10", ref + "^{commit}")
    return ""


EVER = set(neg("log", "--format=", "--name-only", PIN).split("\n")) - {""}


def locate(x):
    """(类别, 旧仓或新仓里的路径)。先按原样找；旧记录搬过目录没改链接的，去掉 docs/ 前缀或按后缀唯一匹配再找。"""
    tries = [x]
    for head in ("docs/apps/", "docs/tests/"):
        if x.startswith(head):
            tries.append(x[5:])
    for c in tries:
        if here(c):
            return "ok" if c == x else "moved", c
        if here(moved(c)):
            return "moved", moved(c)
        if c in OLD or c in OLD_DIRS:
            return "old", c
        ref = history(c)
        if ref:
            return f"gone@{ref}", c
    if "/.temp/" in "/" + x or "/.context/" in "/" + x:
        return "never", x
    for pool in (OLD, EVER):
        hits = [p for p in pool if p.endswith("/" + tries[-1])]
        if len(hits) == 1:
            return locate(hits[0]) if hits[0] != x else ("never", x)
    return "never", x


def classify(f, raw):
    """(类别, 目标路径, 锚点)"""
    u = raw.strip("<>")
    if re.match(r"[a-z][a-z0-9+.-]*:|//", u, re.I):
        m = re.match(r"https?://github\.com/ThreeFish-AI/negentropy/(blob|tree|raw)/([^/#?]+)/([^#?]+)", u)
        if m and not re.fullmatch(r"[0-9a-f]{7,40}", m[2]):
            return "url-branch", u, ""
        return ("url-old-pinned" if m else "url"), u, ""
    path, _, frag = u.partition("#")
    if not path:
        return "anchor", f, frag
    x = posixpath.normpath(posixpath.join(posixpath.dirname(f), urllib.parse.unquote(path.split("?")[0])))
    if re.search(r"(?:^|/)(?:path(?:/.*)?|\?!.*|\.\.\.|url)$", x):
        return "sample", x, frag
    kind, y = locate(x)
    return kind, y, frag


def content(kind, x):
    """目标文件的内容，查锚点用。"""
    if kind in ("ok", "moved", "anchor"):
        for ref in ("HEAD", "origin/move-site", "899ecd7"):
            r = subprocess.run(["git", "show", f"{ref}:{x}"], capture_output=True, text=True)
            if r.returncode == 0:
                return pathlib.Path(x).read_text() if x in FILES else r.stdout
        return ""
    return neg("show", f"{PIN if kind == 'old' else kind.split('@')[1]}:{x}")


def rewrite(kind, x, frag):
    """新网址；None 表示去链接。"""
    if kind in ("ok", "moved") and frag and x.endswith(".md") and not re.fullmatch(r"L\d+(-L?\d+)?", frag) and frag.lower() not in D.anchors(content(kind, x)):
        print("去掉对不上的锚点:", x, frag)
        frag = ""
    tail = f"#{frag}" if frag else ""
    if kind in ("ok", "moved"):
        return urllib.parse.quote(posixpath.relpath(x, "docs/.agents"), safe="/[]()@-._~") + ("/" if x in HAVE_DIRS else "") + tail
    ref = PIN if kind == "old" else kind.split("@")[1]
    how = "tree" if neg("cat-file", "-t", f"{ref}:{x}") == "tree" else "blob"
    return f"{OLD_URL}/{how}/{ref}/" + urllib.parse.quote(x, safe="/()@-._~") + tail


def apply():
    stats = collections.Counter()
    for f in FILES:
        text = pathlib.Path(f).read_text()
        seen = D.TICK.sub(D.blank, D.FENCE.sub(D.blank, text))
        edits = []
        for i, rx in enumerate(D.LINKS):
            for m in rx.finditer(seen):
                a, b = m.span("u")
                raw, n = text[a:b], seen.count("\n", 0, a) + 1
                kind, x, frag = classify(f, raw)
                if kind in ("anchor", "url", "url-old-pinned", "sample"):
                    continue
                if kind == "ok" and raw.partition("#")[0] in (posixpath.relpath(x, "docs/.agents"), "./" + posixpath.relpath(x, "docs/.agents")):
                    stats["原样可用"] += 1
                    continue
                assert i == 0, (f, n, raw)
                img = m["img"] == "!"
                shot = x.startswith("docs/.agents/screenshots")
                if shot or (img and kind not in ("ok", "moved")) or kind == "never":
                    start, end = m.start(), text.index(")", b) + 1
                    label = text[start + (2 if img else 1):text.rindex("](", start, a)]
                    note = "（截图没搬）" if shot else "（图没搬）" if img else ""
                    edits.append((start, end, label + note))
                    stats["截图或图改成文字" if note else "找不到，去链接"] += 1
                    continue
                edits.append((a, b, rewrite(kind, x, frag)))
                stats["改到新仓位置" if kind in ("ok", "moved") else "钉旧仓 291b2f864c" if kind == "old" else "钉更早的提交"] += 1
        for start, end, new in sorted(edits, reverse=True):
            text = text[:start] + new + text[end:]
        pathlib.Path(f).write_text(text)
        print(f, len(edits))
    print(dict(stats))


def main(mode):
    if mode == "apply":
        return apply()
    rows = collections.OrderedDict()
    for f in FILES:
        for n, img, raw, a, b in found(f, pathlib.Path(f).read_text()):
            kind, x, frag = classify(f, raw)
            rows.setdefault((kind, img, x, frag), []).append((pathlib.Path(f).name[:5], n, raw))
    total, cache = collections.Counter(), {}
    for (kind, img, x, frag), hits in rows.items():
        total[kind.split("@")[0]] += len(hits)
        if frag and kind not in ("url", "url-old-pinned", "never", "sample") and not re.fullmatch(r"L\d+(-L?\d+)?", frag):
            if (kind, x) not in cache:
                cache[kind, x] = D.anchors(content(kind, x))
            if frag.lower() not in cache[kind, x]:
                print(f"锚点对不上 {kind} {x}#{frag} x{len(hits)} @{hits[0][0]}:{hits[0][1]}")
    print(dict(total))
    for (kind, img, x, frag), hits in sorted(rows.items(), key=lambda r: (r[0][0], r[0][2])):
        if kind == "never" or kind.startswith("gone") or (kind in ("old", "moved") and hits[0][2].startswith("../apps")):
            if kind == "never" or kind.startswith("gone"):
                print(f"{kind}{' IMG' if img else ''} x{len(hits)} {x}  @{hits[0][0]}:{hits[0][1]}")


if __name__ == "__main__":
    main(sys.argv[1])
