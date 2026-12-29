"""README 重写的验收：链接锚点、被引用的两处、技能表、数字出处、在跑的写了、写法、只动该动的、能公开。只看已提交的 HEAD，基线是 HEAD 跟 origin/main 的合并基点。

  python3 -B check.py [--facts | [编号 …]]      全过退出 0，有没过的退出 1，脚本自己出错退出 2；--facts 只打印事实和值
"""
import collections, json, os, pathlib, posixpath, re, signal, subprocess, sys, urllib.parse

HOME = pathlib.Path(__file__).resolve().parents[3]
SCANNER = HOME / "skills/influence/scripts/public_check.py"
CLAIMS = "data/checks/readme/claims.json"
SKIP_DIRS = ("data/loops/", "data/archive/", "corpus/", "data/videos/", "docs/assets/")
NUM = r"(?<![A-Za-z_\d.])\d+(?:\.\d+)*(?![A-Za-z_\d]|\.\d)"


def git(*a):
    return subprocess.run(["git", "-c", "core.quotepath=off", *a], capture_output=True, check=True).stdout


def tree(rev):
    rows = (r.split("\t", 1) for r in git("ls-tree", "-r", "-z", "--full-tree", rev).decode().split("\0") if r)
    return {path: meta.split()[2] for meta, path in rows if meta.split()[1] == "blob"}


class Repo:
    def __init__(self):
        self.head = git("rev-parse", "HEAD").decode().strip()
        self.base = git("merge-base", "HEAD", "origin/main").decode().strip()
        self.now, self.was, self.cache = tree(self.head), tree(self.base), {}
        out = git("diff", "--name-status", "-z", "--no-renames", self.base, self.head).decode().split("\0")
        self.changed = {p: s for s, p in zip(out[::2], out[1::2])}
        self.cat = subprocess.Popen(["git", "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def raw(self, path, old=False):
        sha = (self.was if old else self.now).get(path)
        if sha is None: return None
        if sha not in self.cache:
            self.cat.stdin.write(sha.encode() + b"\n"); self.cat.stdin.flush()
            size = int(self.cat.stdout.readline().split()[2])
            self.cache[sha] = self.cat.stdout.read(size + 1)[:-1]
        return self.cache[sha]

    def text(self, path, old=False):
        b = self.raw(path, old)
        return None if b is None else b.decode("utf-8", "replace")

    def diffrows(self, path):
        """基线到 HEAD 这份文件改动的行，带 +/- 号。"""
        out = git("diff", "-U0", "--no-renames", self.base, self.head, "--", f":(top){path}").decode("utf-8", "replace")
        return [x for x in out.split("\n") if x[:1] in "+-" and not x.startswith(("+++", "---"))]


def fenced(text):
    """去掉围栏代码块，行数不变；行内代码和网址保留。"""
    return re.sub(r"(?ms)^[ \t]*(```|~~~).*?^[ \t]*\1[ \t]*$", lambda m: "\n" * m[0].count("\n"), text)


def prose(text):
    """再去掉行内代码。"""
    return re.sub(r"`[^`\n]*`", "", fenced(text))


def plain(text):
    """正文：再去掉网址和 HTML 标签，行数不变。"""
    t = re.sub(r"\]\(\s*<?[^)\s>]+>?\s*[^)]*\)", "]()", prose(text))
    return re.sub(r"<https?://[^>]+>|https?://\S+|<[^>\n]+>|^\s*\[[^\]]+\]:\s*\S+$", "", t, flags=re.M)


def links(text):
    """正文里的链接和图片地址。"""
    t = prose(text)
    out = re.findall(r"\]\(\s*<?([^)\s>]+)>?[^)]*\)", t) + re.findall(r"(?m)^\s*\[[^\]]+\]:\s*(\S+)", t)
    for src in re.findall(r'\b(?:src|href|srcset)="([^"]+)"', t):
        out += [u.split()[0] for u in src.split(",")]
    return out


def anchors(text):
    """Markdown 标题按 GitHub 规则生成的锚点。"""
    out, seen = set(), collections.Counter()
    for head in re.findall(r"(?m)^#{1,6}[ \t]+(.+?)[ \t]*$", fenced(text)):
        head = re.sub(r"<[^>]+>|\]\([^)]*\)|[`*]", "", head)
        slug = re.sub(r"[^\w\- ]", "", head.lower()).replace(" ", "-")
        out.add(f"{slug}-{seen[slug]}" if seen[slug] else slug); seen[slug] += 1
    return out


def resolve(repo, src, url):
    """(目标路径, 问题)。站外链接返回 (None, None)。"""
    if re.match(r"[a-zA-Z][\w+.-]*:|/", url): return None, None
    path, _, frag = url.partition("#")
    frag = urllib.parse.unquote(frag)
    path = urllib.parse.unquote(path.split("?")[0])
    target = posixpath.normpath(posixpath.join(posixpath.dirname(src), path)) if path else src
    if target not in repo.now and not any(f.startswith(target.rstrip("/") + "/") for f in repo.now) and target != ".":
        return target, "文件不在"
    if frag and target.endswith(".md") and not re.fullmatch(r"L\d+(-L\d+)?", frag) and frag not in anchors(repo.text(target)):
        return target, f"没有锚点 #{frag}"
    return target, None


def cells(line): return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def tables(text):
    """[(表头单元格, [(原行, 单元格)])]"""
    out = []
    for block in re.findall(r"(?m)(?:^[ \t]*\|.*(?:\n|$))+", text or ""):
        lines = block.strip("\n").split("\n")
        if len(lines) > 1 and re.fullmatch(r"[\s|:-]+", lines[1]):
            out.append((cells(lines[0]), [(x, cells(x)) for x in lines[2:]]))
    return out


def videos(r):
    """看 README 认哪一层是一集：source/README.md 说了 episodes/ 就数两层，否则外层 README 说每集就数一层，认不出算不出。"""
    eps, outer, inner = "data/videos/source/episodes/", r.text("data/videos/README.md") or "", r.text("data/videos/source/README.md") or ""
    if "episodes/" in inner and any(p.startswith(eps) for p in r.now):
        return str(len({tuple(p.split("/")[4:6]) for p in r.now if p.startswith(eps) and len(p.split("/")) > 6}))
    if "source/" in outer and "每集" in outer:
        return str(len({p.split("/")[3] for p in r.now if p.startswith("data/videos/source/") and len(p.split("/")) > 4}))
    return "算不出"


def facts(r):
    d = {}
    dirs = sorted({p.split("/")[1] for p in r.now if p.startswith("corpus/") and len(p.split("/")) > 2})
    meta = [x for x in dirs if f"corpus/{x}/meta.json" in r.now]
    full = [x for x in meta if f"corpus/{x}/doc.md" in r.now]
    withs = [x for x in full if any(f"corpus/{x}/source.{e}" in r.now for e in ("pdf", "html", "md", "txt"))]
    d["corpus.count"], d["corpus.fulltext"], d["corpus.with_source"] = str(len(meta)), str(len(full)), str(len(withs))
    d["corpus.no_source"] = "、".join(sorted(set(full) - set(withs)))
    sums = sorted(x for x in dirs if f"corpus/{x}/summary.md" in r.now and f"corpus/{x}/doc.md" not in r.now)
    d["corpus.summary_only"], d["corpus.summary_only.count"] = "、".join(sums), str(len(sums))
    rows = (x.split("\t", 1) for x in git("ls-tree", "-r", "-l", "HEAD").decode().split("\n") if "\t" in x)
    d["corpus.mb"] = str(round(sum(int(m[3]) for m, p in ((x[0].split(), x[1]) for x in rows) if len(m) == 4 and m[1] == "blob" and p.startswith("corpus/")) / 1_000_000))
    d["skills.count"] = str(len({p.split("/")[1] for p in r.now if re.fullmatch(r"skills/(?!_evals/)[^/]+/SKILL\.md", p)}))
    d["docs.pages"] = str(sum(1 for p in r.now if p.startswith("docs/concepts/") and p.endswith(".md")))
    try: d["wiki.pages"] = str(len(json.loads(r.text("data/wiki/last-push.json"))["pages"]))
    except (TypeError, ValueError, KeyError): d["wiki.pages"] = "算不出"
    d["videos.episodes"] = videos(r)
    return d


# ---- 八条。每条往 bad 里记「看到了什么，该是什么」，notes 只打印、不算没过

def c1(r, F, bad, notes):
    t = r.text("README.md")
    if t is None: bad.append("README.md 不在 HEAD 里，该有"); return
    ext = 0
    for u in links(t):
        if re.match(r"[a-zA-Z][\w+.-]*:", u): ext += 1; continue
        if (why := resolve(r, "README.md", u)[1]): bad.append(f"README.md 链到 {u}：{why}")
    for p in sorted(r.now):
        if not p.endswith(".md") or p == "README.md" or p.startswith(SKIP_DIRS): continue
        for u in links(r.text(p) or ""):
            if "#" in u and resolve(r, p, u)[0] == "README.md" and (why := resolve(r, p, u)[1]):
                bad.append(f"{p} 链到 {u}：{why}")
    notes.append(f"外链 {ext} 个，没查")


def c2(r, F, bad, notes):
    t = r.text("README.md") or ""
    if "## 收录的原文" not in t:
        bad.append("没有「## 收录的原文」一节，该有：skills/_evals/test_scripts.py:954 读它")
    else:
        sec = t.split("## 收录的原文", 1)[1].split("\n## ", 1)[0]
        bad += [f"「收录的原文」一节里没有「{cmd}」，该至少出现一次（test_scripts.py 照它跑）" for cmd in ("kb.py index", "kb.py search", "kb.py show", "grep -rn") if cmd not in sec]
    if not re.search(r"(?m)^## 搬到你的 Bot 上[ \t]*$", t):
        bad.append("没有「## 搬到你的 Bot 上」二级标题，该有：quickstart.md 和 skills/_evals/README.md 链它的锚点")


def c3(r, F, bad, notes):
    have = {p.split("/")[1] for p in r.now if re.fullmatch(r"skills/(?!_evals/)[^/]+/SKILL\.md", p)}
    tgts = (resolve(r, "README.md", u)[0] for u in links(r.text("README.md") or ""))
    linked = {t.split("/")[1] for t in tgts if t and re.fullmatch(r"skills/([^/]+)/SKILL\.md", t)}
    bad += [f"技能 {s} 没被 README 链到，该有一条 [..](skills/{s}/SKILL.md)" for s in sorted(have - linked)]
    bad += [f"README 链到 skills/{s}/SKILL.md，但这份文件不在 HEAD 里" for s in sorted(linked - have)]


def c4(r, F, bad, notes):
    raw = r.text(CLAIMS)
    if raw is None: bad.append(f"{CLAIMS} 不在 HEAD 里，该先写好：每个数字要有出处"); return
    try: spec = json.loads(raw)
    except ValueError as e: bad.append(f"{CLAIMS} 读不出来（{e}），该是合法 JSON"); return
    if not isinstance(spec, dict) or not isinstance(spec.get("claims", []), list):
        bad.append(f"{CLAIMS} 该是带 claims 列表（可带 uncited 列表）的 JSON 写法"); return
    body = plain(r.text("README.md") or "")
    claimed, passed = [], collections.Counter()
    for c in spec.get("claims", []):
        pat, name = (c.get("pattern"), c.get("fact")) if isinstance(c, dict) else (None, None)
        if name is not None and (name not in F or F[name] == "算不出"):
            bad.append(f"claims 里 fact「{name}」{'算不出' if name in F else '不认得'}，该是 --facts 打印的、算得出的名字"); continue
        value = F[name] if name is not None else (c.get("fixed") if isinstance(c, dict) else None)
        if value is None:
            bad.append(f"claims 里 pattern「{pat}」没写对的 fact 或 fixed，该写一个"); continue
        if name is None and isinstance(c, dict) and not c.get("evidence"):
            bad.append(f"claims 里 fixed「{value}」没带 evidence，该写一条能照着核的命令或网址")
        try: ms = list(re.finditer(pat, body))
        except (re.error, TypeError) as e: bad.append(f"claims 里 pattern「{pat}」编译不过（{e}）"); continue
        if not ms: bad.append(f"claims 里 pattern「{pat}」在正文里没匹配到，该至少命中一次")
        for m in ms:
            claimed.append(m.span())
            if "v" not in m.re.groupindex: bad.append(f"claims 里 pattern「{pat}」没有命名组 v，该写成 (?P<v>\\d+) 一类"); break
            if m.group("v") != value: bad.append(f"claims 里 pattern「{pat}」抓到 {m.group('v')}，对的值是 {value}（{name or 'fixed'}）")
    uncited = []
    for u in spec.get("uncited", []):
        try: uncited.append((u, [m.span() for m in re.compile(u).finditer(body)]))
        except (re.error, TypeError) as e: bad.append(f"uncited 里「{u}」编译不过（{e}）")
    marks = {m.span(1) for m in re.finditer(r"(?m)^[ \t]*(\d+)[.)][ \t]", body)}
    for m in re.finditer(NUM, body):
        s, e = m.span()
        if (s, e) in marks or any(cs <= s and e <= ce for cs, ce in claimed): continue
        hit = next((pat for pat, spans in uncited if any(us <= s and e <= ue for us, ue in spans)), None)
        if hit is not None: passed[hit] += 1; continue
        bad.append(f"正文里的数字 {m.group()} 没有出处：…{' '.join(body[max(0, s - 10):s].split())}【{m.group()}】{' '.join(body[e:e + 10].split())}…，该落进某条 claim 或写进 uncited")
    notes.append("；".join(f"uncited「{p}」放行 {passed[p]} 个数字" for p in spec.get("uncited", [])) or "uncited 没有条目")
    for key, say in (("corpus.summary_only", "只放摘要的语料目录"), ("corpus.no_source", "没有原件的语料目录")):
        bad += [f"{say} {name}（{key}）没在 README 里出现，该点名写明" for name in F[key].split("、") if name and name not in (r.text("README.md") or "")]


def c5(r, F, bad, notes):
    t = fenced(r.text("README.md") or "")
    words = ["每日简报", "每周例行", "任务巡检：收尾与推进", "慧眼 · 感知", "本心 · 内化", "元神 · 坐照", "妙手 · 知行", "喉舌 · 影响", "护道人", "听潮亭"]
    bad += [f"正文里没有「{w}」，该写上" for w in words if w not in t]
    if "https://threefish-ai.github.io/negentropy/" not in t:
        bad.append("正文里没有以 https://threefish-ai.github.io/negentropy/ 开头的线上 Wiki 网址，该链上")


def c6(r, F, bad, notes):
    raw, body = fenced(r.text("README.md") or ""), plain(r.text("README.md") or "")
    h2 = re.findall(r"(?m)^## ", body)
    if not 4 <= len(h2) <= 7: bad.append(f"二级标题有 {len(h2)} 个，该 4 到 7 个")
    if "\u2014" in body: bad.append("正文里有破折号（—），该删掉，停顿和补充用冒号、括号或逗号")
    lines, plines = raw.split("\n"), body.split("\n")
    para = lambda s: bool(s.strip()) and not re.match(r"(#{1,6} |\||```|~~~|[-*+] |\d+[.)] )", s.strip())
    hard = lambda s: s.endswith(("  ", "\\", "<br>")) or bool(re.search(r"<br\s*/?>[ \t]*$", s))
    for i, line in enumerate(plines):
        nxt = plines[i + 1] if i + 1 < len(plines) else ""
        if para(line) and para(nxt) and not hard(lines[i]):
            bad.append(f"README.md:{i + 1} 一段折成了两行，该合成一个物理行"); continue
        if re.match(r"[ \t]*(?:[-*+] |\d+[.)] )", line) and re.match(r"[ \t]+\S", nxt) and para(nxt) and not hard(lines[i]):
            bad.append(f"README.md:{i + 2} 是列表项的缩进续行，该并进上一行的列表项")
    for head, rows in tables(body):
        bad += [f"表格行「{line.strip()[:24]}…」有 {len(cs)} 列，表头只有 {len(head)} 列，该对齐" for line, cs in rows if len(cs) != len(head)]
    for w in ("TODO", "TBD", "待补", "占位"):
        bad += [f"正文里有「{w}」：…{' '.join(body[max(0, m.start() - 10):m.end() + 10].split())}…，该删掉或写完" for m in re.finditer(w, body)]
    han, words = len(re.findall(r"[\u4e00-\u9fff]", body)), len(re.findall(r"[A-Za-z]+(?:[-'][A-Za-z]+)*", body))
    if han + words > 6000: bad.append(f"正文字数 {han + words}（汉字 {han} + 英文单词 {words}）超过 6000")


def c7(r, F, bad, notes):
    if not r.changed: bad.append("基线到 HEAD 没有改动，该改了 README 再验"); return
    ok = {"README.md", CLAIMS, "docs/.agents/issue.md"}
    for p in sorted(r.changed):
        if p in ok: continue
        if p.startswith(("docs/", "skills/", "memory/")) or p in ("SOUL.md", "MEMORY.md"):
            rows = r.diffrows(p); left = [x for x in rows if "README" not in x]
            if left: bad.append(f"{p} 改了不含 README 的行（如「{left[0].lstrip('+-')[:40]}」），只许链接跟着 README 改")
            elif not rows: bad.append(f"{p} 在改动清单里但内容没变（改名或只动了权限），该点名确认")
            continue
        bad.append(f"改了 {p}，不在许改的范围里：只许 README.md、{CLAIMS}、docs/.agents/issue.md，以及 docs/、skills/、SOUL.md、MEMORY.md、memory/ 下只改含 README 行的文件")


def c8(r, F, bad, notes):
    cmd = [sys.executable, "-B", str(SCANNER), "--git", ".", "--base", "origin/main"]
    try: run = subprocess.run(cmd, capture_output=True, text=True, timeout=300, env={**os.environ, "MAXWELL_HOME": str(HOME)})
    except (OSError, subprocess.TimeoutExpired) as e: raise RuntimeError(f"public_check.py 跑不起来：{e}")
    if run.returncode == 0: return
    if run.returncode != 1: raise RuntimeError(f"public_check.py 退出码 {run.returncode}：{run.stderr.strip()[-300:]}")
    bad.append("public_check.py 扫出命中，最后 30 行：\n" + "\n".join((run.stdout + run.stderr).strip().split("\n")[-30:]))


CHECKS = [("链接和锚点", c1), ("被引用的两处", c2), ("技能表", c3), ("数字有出处", c4), ("在跑的写了", c5), ("写法", c6), ("只动该动的", c7), ("能公开", c8)]


def main():
    want_facts = "--facts" in sys.argv[1:]
    args = [a for a in sys.argv[1:] if a != "--facts"]
    if args and not all(a.isdigit() and 1 <= int(a) <= len(CHECKS) for a in args):
        print(__doc__, file=sys.stderr); return 2
    repo = Repo()
    try:
        if want_facts: print(*(f"{k} {v}" for k, v in facts(repo).items()), sep="\n"); return 0
        F, failed = facts(repo), False
        for i in [int(a) for a in args] or range(1, len(CHECKS) + 1):
            title, check, bad, notes = *CHECKS[i - 1], [], []
            check(repo, F, bad, notes)
            bad = list(dict.fromkeys(bad)); failed |= bool(bad)
            extra = ("；" + "；".join(notes)) if notes else ""
            print(f"{i} {title}：" + (f"没过：{'；'.join(bad)}" if bad else "过") + extra, flush=True)
        return 1 if failed else 0
    finally:
        repo.cat.stdin.close(); repo.cat.wait()


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143)); signal.signal(signal.SIGHUP, lambda *_: sys.exit(129))
    try: sys.exit(main())
    except KeyboardInterrupt: sys.exit(130)
    except Exception as e:
        print(f"脚本出错：{type(e).__name__}: {str(e)[:300]}", file=sys.stderr); sys.exit(2)
