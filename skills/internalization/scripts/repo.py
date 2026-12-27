"""把规矩同步到 GitHub 上的 ThreeFish-AI/maxwell。家目录是准的，仓库只存历史和备份，本机没有第二份工作目录。

  repo.py look                这次会推哪些改动，新文件单独列出，扫一遍，不推
  repo.py push --why '一句话' [--new 文件或目录 …]
                              扫过没有命中才推：平时推到工作分支，仓库还空着才直接进 main；有新文件要用 --new 点到名，目录管它里面的全部
  repo.py saw 提交号          有人在 GitHub 上改过，把改动拿回家目录之后记一笔，提交号用 look 打出来的那个

只推 PUBLIC 列的，ONLY 里的目录只推写明的那几样。MEMORY.md、账本、隔离设置和词表不在里面，要加哪样先问主人。
语料库里超过 LONG 页或 WORDY 字的目录要在 ONLY（出版社在卖的书）或 WHOLE（看过可以放全文）里，两边都没有就停。
扫描：上次推上去的提交里原样的文件不再扫，扫描规则、词表或这份脚本一变就全部重扫。
语料库里脚本看不了的图放行：按文件头认得出的图片，和抽出了字、没有附件、链接以外的批注、表单和追加保存旧版本的 PDF（用 PDFKit 和 poppler 查，查不成算没过；书签和链接批注里的字照扫）。
扩展名是图、内容不是图的当文字扫；别处看不了的照旧拦下。
看过没问题的命中记在 data/public-ok.txt：只有主人看过、点过头的行才能记进去。照抄打出来的整行，只认「自己配的写法」，文件一变就对不上了，放行时一行一行打出来。
自己配的写法逐处报，一行一处：放行行里写明哪种读法、本行第几处、第几列。
推之前把要推的树导出到空目录、HOME 换成临时的，照 README「收录的原文」一节的命令跑一遍，跑不通不推。
"""
import argparse, collections, datetime as dt, hashlib, json, os, pathlib, re, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve()
sys.path[:0] = [str(HERE.parent), str(HERE.parents[2] / "influence/scripts")]
sys.dont_write_bytecode = True
import home, public_check

NAME = "ThreeFish-AI/maxwell"
URL = f"https://github.com/{NAME}.git"
PUBLIC = [".gitignore", "LICENSE", "README.md", "SOUL.md", "skills", ".claude/agents", "data/brief/config", "data/brand/icon-7c.svg", "corpus"]
ONLY = {"corpus/langchao-zhidian-4e": ("meta.json", "summary.md"), "corpus/agentic-design-patterns": ("meta.json", "summary.md")}  # 出版社在卖的书：目录里只许出现这几样
PICTURE = re.compile(r"(?i)\.(?:png|jpe?g|gif|webp)$")
HEADS = (b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff", b"GIF87a", b"GIF89a")  # 图的文件头；WEBP 另认
LONG, WORDY, WHOLE = 200, 400_000, {"corpus/understanding-ai-agent-li-bojie"}  # 页数线、字数线；超过了、看过可以放全文的
PDFKIT = "ObjC.import('Quartz'); function run() { var d = $.PDFDocument.alloc.initWithData($.NSFileHandle.fileHandleWithStandardInput.readDataToEndOfFile); if (d.isNil() || d.isEncrypted) return ''; var kinds = {}, words = []; function walk(o) { for (var i = 0; i < o.numberOfChildren; i++) { var c = o.childAtIndex(i); words.push(ObjC.unwrap(c.label)); walk(c); } } if (!d.outlineRoot.isNil()) walk(d.outlineRoot); for (var i = 0; i < d.pageCount; i++) { var a = d.pageAtIndex(i).annotations; for (var j = 0; j < a.count; j++) { var x = a.objectAtIndex(j), t = ObjC.unwrap(x.type); if (t == 'Link') words.push(ObjC.unwrap(x.contents)); else kinds[t] = 1; } } return JSON.stringify([Object.keys(kinds).sort(), words.filter(Boolean)]); }"  # 回 [链接以外的批注种类, 书签标题和链接批注里的字]
OK, SCANNED = "data/public-ok.txt", "data/repos/maxwell.git/scanned"  # 看过没问题的命中；上次推上去的提交和扫它用的规则。都不进仓库
ME = {f"GIT_{who}_{k}": v for who in ("AUTHOR", "COMMITTER") for k, v in (("NAME", "ThreeFish-AI"), ("EMAIL", "24806149+ThreeFish-AI@users.noreply.github.com"))}
LAST = "refs/sync/last"  # 上次推上去的，或者看过的那个提交
OKABLE = re.compile(rf":\d+  {public_check.QUIET}  （[^（）]*）  blob [0-9a-f]+$")  # 能放行的行从行尾认：文件名里写什么都冒充不了；没带 blob 号的认不出是哪一版


def git(*args, ok=(0,), feed=None, raw=False, **env):
    """工作目录就是家目录，但从不 checkout：家里的文件只读不写。"""
    r = subprocess.run(["git", "--git-dir", str(home.HOME / "data/repos/maxwell.git"), "--work-tree", str(home.HOME), "--literal-pathspecs", *args], input=feed, capture_output=True, env={**os.environ, "GIT_TERMINAL_PROMPT": "0", **ME, **env})
    if r.returncode not in ok: sys.exit(f"git {args[0]} 失败，没有推送：{r.stderr.decode(errors='replace').strip()[-400:]}")
    return r.stdout if raw else r.stdout.decode(errors="replace").strip()


def ref(name):
    return git("rev-parse", "-q", "--verify", name, ok=(0, 1))


def open_pr():
    """还开着的同步 PR 在哪个分支上，没有回 None。"""
    r = subprocess.run(["gh", "pr", "list", "--repo", NAME, "--state", "open", "--json", "headRefName,isCrossRepository", "--limit", "100"], capture_output=True, text=True)
    if r.returncode: sys.exit(f"读不到 {NAME} 的 PR，没有推送：{r.stderr.strip()[-200:]}")
    return next((x["headRefName"] for x in json.loads(r.stdout) if x["headRefName"].startswith("rules/") and not x["isCrossRepository"]), None)  # 别人从 fork 开来的不算


def tip():
    """接在哪后面：上次的 PR 还开着就接着它，不然接 main；仓库还空着回空串。"""
    if not (home.HOME / "data/repos/maxwell.git").exists():
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(home.HOME / "data/repos/maxwell.git")], check=True); git("remote", "add", "origin", URL)
    git("fetch", "-q", "--prune", "origin", "+refs/heads/*:refs/remotes/origin/*")
    main = ref("refs/remotes/origin/main")
    branch = open_pr() if main else None
    return branch, ref(f"refs/remotes/origin/{branch}") if branch else main


def barred(name):
    """在只许放几样的目录里，又不是那几样。"""
    return any(name.startswith(f"{d}/") and name[len(d) + 1:] not in keep for d, keep in ONLY.items())


def wanted():
    return [n for n in home.files(PUBLIC) if not barred(n)]


def tree():
    """家目录里要公开的那几样，做成一棵 git 树。用临时索引，不留状态。做好的树再查一遍。"""
    if gone := [n for n in PUBLIC if not (home.HOME / n).exists()]: sys.exit(f"少了 {'、'.join(gone)}，先查清楚再推")
    with tempfile.TemporaryDirectory() as d:
        git("add", "-f", "--pathspec-from-file=-", "--pathspec-file-nul", feed="\0".join(wanted()).encode(), GIT_INDEX_FILE=f"{d}/index")
        new = git("write-tree", GIT_INDEX_FILE=f"{d}/index")
    if extra := [n for n in git("ls-tree", "-r", "-z", "--name-only", new).split("\0") if barred(n)]: sys.exit(f"做好的树里有不该进的文件，没有推送：{'、'.join(extra[:10])}")
    return new


def rulebook():
    """扫描规则、词表和这份脚本的指纹。哪个变了，以前扫过的都不算数。"""
    used = [pathlib.Path(public_check.__file__), HERE, public_check.TERMS, public_check.SHAPES]
    return hashlib.sha256(b"".join(hashlib.sha256(f.read_bytes() if f.exists() else b"").digest() for f in used)).hexdigest()


def passed():
    """上次推上去的提交里、用现在这套规则扫过的 (文件名, blob 号)。没有记录或者规则变了回空的。"""
    try: commit, how = (home.HOME / SCANNED).read_text().split()
    except (OSError, ValueError): return set()
    if how != rulebook() or not ref(f"{commit}^{{commit}}"): return set()
    return {(name, meta.split()[2]) for meta, name in (r.split("\t", 1) for r in git("ls-tree", "-r", "-z", commit).split("\0") if r)}


def tool(raw, *cmd):
    """把 raw 存成文件交给 cmd，回它打印的字；没跑成回空串。命令里的 {} 换成文件路径。"""
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(raw); f.flush()
        try: r = subprocess.run([f.name if a == "{}" else a for a in cmd], input=raw, capture_output=True, timeout=300)
        except (OSError, subprocess.TimeoutExpired): return ""
    return r.stdout.decode(errors="replace").strip() if not r.returncode else ""


def extras(raw):
    """PDF 里除了正文和图还带什么。回 (不能放行的原因, 书签和链接批注里的字)：链接以外的批注、附件、表单、追加保存留下的旧版本，或者哪样没查成，原因就不为空。"""
    try: kinds, words = json.loads(tool(raw, "osascript", "-l", "JavaScript", "-e", PDFKIT))
    except (ValueError, TypeError): kinds = words = None
    files = tool(raw, "pdfdetach", "-list", "{}").split("\n")[0]
    form = re.search(r"(?m)^Form:\s+(\S+)", tool(raw, "pdfinfo", "{}"))
    if kinds is None or not files or not form: return "批注、附件、表单查不成", ""
    old = raw.count(b"startxref") > (2 if b"/Linearized" in raw[:2048] else 1)  # 删掉的批注在追加保存的旧版本里还看得到
    return "；".join([f"有批注（{'、'.join(kinds)}）"] * bool(kinds) + ["有附件"] * (files != "0 embedded files") + ["有表单"] * (form[1] != "none") + ["有追加保存的旧版本"] * old), "\n".join(words)


def unlisted(new):
    """语料库里超过 LONG 页或 WORDY 字、ONLY 和 WHOLE 都没写的目录。页数看 PDF 本身和 meta.json 记的，字数看 meta.json 的 chars 和树里 doc.md 实际的字数，取大的；PDF 数不出页数的也算。"""
    found = set()
    for meta, name in (r.split("\t", 1) for r in git("ls-tree", "-r", "-z", new, "--", "corpus").split("\0") if r):
        folder, leaf = "/".join(name.split("/")[:2]), name.rsplit("/", 1)[-1]
        if folder in ONLY or folder in WHOLE or not (leaf in ("meta.json", "doc.md") or leaf.lower().endswith(".pdf")): continue
        raw = git("cat-file", "blob", meta.split()[2], raw=True)
        if leaf == "meta.json":
            try: said = dict(json.loads(raw))
            except (ValueError, TypeError): said = {}  # 整个读不出的 meta.json 由导出试跑拦
            sizes = []
            for key, line in (("pages", LONG), ("chars", WORDY)):
                try: sizes.append(int(said.get(key) or 0) > line)
                except (ValueError, TypeError): sizes.append(True)  # 记了但认不出的当超长
            big = any(sizes)
        elif leaf == "doc.md": big = len(raw.decode(errors="replace")) > WORDY  # chars 没记、记小了也拦
        else:
            n = re.search(r"(?m)^Pages:\s+(\d+)", tool(raw, "pdfinfo", "{}")); big = not n or int(n[1]) > LONG
        if big: found.add(folder)
    return sorted(found)


def clone(new):
    """把要推的树导出到空目录，当成别人刚克隆的：HOME 是临时的，照 README「收录的原文」的命令跑。跑通回空串，不通回哪一步、什么错。"""
    if "## 收录的原文" not in git("cat-file", "blob", f"{new}:README.md"): print("README 里没有「收录的原文」一节，没做导出试跑"); return ""
    with tempfile.TemporaryDirectory() as d:
        git("read-tree", new, GIT_INDEX_FILE=f"{d}/index"); git("checkout-index", "-a", "-f", f"--prefix={d}/clone/", GIT_INDEX_FILE=f"{d}/index")
        os.mkdir(f"{d}/home")
        def run(*cmd, ok=(0,)):
            r = subprocess.run(cmd, cwd=f"{d}/clone", env={"HOME": f"{d}/home", "PATH": os.environ["PATH"], "LANG": "en_US.UTF-8"}, capture_output=True, text=True, errors="replace", timeout=900)
            if r.returncode not in ok: raise RuntimeError(f"{' '.join(cmd[1:] if cmd[0] == sys.executable else cmd)}：{(r.stderr.strip() or r.stdout.strip())[-300:]}")
            return r.stdout
        kb = (sys.executable, "skills/perception/scripts/kb.py")
        try:
            run(*kb, "index")
            found = re.search(r"(?m)^\s+(k\d+)", run(*kb, "search", "上下文 压缩", "context compaction"))
            if not found: return "kb.py search 没打出段落编号"
            run(*kb, "show", found[1])
            run("grep", "-rn", "上下文", "corpus", "--include=doc.md", ok=(0, 1))
        except (RuntimeError, subprocess.TimeoutExpired) as e: return str(e)
    print("导出要推的树，照 README 跑通了（建索引、检索、看原段、grep）")
    return ""


def scan(new, why):
    """扫的是要推的那棵树本身，不是磁盘上的文件。上次推过的原样文件不再扫；别的一份都不漏，扫不了的也算拦下来。
    语料库是整份公开的原文：超过上限的也读进来扫字，里面看不了的图放行。图按文件头认，PDF 另查批注、附件和表单。"""
    rules, done = public_check.rules(), passed()
    rows = [(m.split()[2], int(m.split()[3]), n) for m, n in (r.split("\t", 1) for r in git("ls-tree", "-r", "-l", "-z", new).split("\0") if r)]
    todo, skipped, pictures = [("提交说明", why), ("文件名", "\n".join(n for _, _, n in rows))], 0, 0
    for i, size, name in rows:
        if (name, i) in done: skipped += 1; continue
        where, corpus = public_check.At(name), name.startswith("corpus/"); where.blob = i
        get = lambda: git("cat-file", "blob", i, raw=True)
        for at, text in public_check.entry(where, 0 if corpus else size, get):
            if corpus and isinstance(text, public_check.Unread) and text == public_check.MEDIA and PICTURE.search(at):
                raw = get()
                if raw.startswith(HEADS) or raw[:4] == b"RIFF" and raw[8:12] == b"WEBP": pictures += 1
                else:  # 扩展名是图，内容不是
                    got, odd = public_check.reads(raw); todo += [(at, x) for x in got] + [(at, public_check.Unread(odd))] * bool(odd)
            elif corpus and isinstance(text, public_check.Unread) and text.startswith("PDF 里面的图没看"):
                more, words = extras(get()); todo.append((at, words))
                if more: todo.append((at, public_check.Unread(f"{text}；{more}")))
                else: pictures += 1
            else: todo.append((at, text))
    found, count, known = [], collections.Counter(), collections.defaultdict(set)
    for where, text in todo:  # 一份文件读得出几种字，就按顺序编读法号
        which = (str(where), getattr(where, "blob", "")); count[which] += 1
        found += public_check.scan(where, text, rules, known[which], count[which])
    found = list(dict.fromkeys(found))  # 别的种类几种读法撞上同一行的照旧只列一次
    seen = set((home.HOME / OK).read_text().splitlines()) if (home.HOME / OK).exists() else set()
    hits = [h for h in found if h not in seen or not OKABLE.search(h)]
    passed_hits = [h for h in found if h not in hits]
    for n, text in ((skipped, "个文件上次扫过推上去了，原样没动，不再扫"), (pictures, "处图脚本看不了（语料库里的图片和 PDF 里的图），放行"), (len(passed_hits), f"处命中在 {OK} 里，放行：")):
        if n: print(f"{n} {text}")
    for h in passed_hits: print(f"  {h}")
    return hits


def look(why="", named=()):
    """打印这次的改动和拦下来的原因。回 (能不能推, 接在哪个分支, 接在哪个提交后面, 新的树, 有没有拦下来, 有没有开着的 PR)。"""
    (branch, at), new = tip(), tree()
    last, stop, pr = ref(LAST), [], bool(branch)
    if at and at != last:
        if last and git("merge-base", at, last, ok=(0, 1)) == at:  # GitHub 上的还停在我们上次推的之前：是自己推了还没合，不是别人改的
            branch = next((b for b in git("for-each-ref", "--format=%(refname:lstrip=3)", "--points-at", last, "refs/remotes/origin/rules").splitlines()), None)
            at = last if branch else at
        else:
            theirs = git("diff", "--name-only", last, at).splitlines() if last else ["全部（没有上次推送的记录）"]
            if theirs: stop.append(f"GitHub 上有别人的改动，先拿回家目录，再跑 repo.py saw {at[:9]}：{'、'.join(theirs[:10])}")
    same = bool(at) and git("rev-parse", f"{at}^{{tree}}") == new
    print("跟仓库里的一样，没有要推的" if same else git("diff", "--stat=100", at, new) if at else f"仓库还空着，第一次推 {len(git('ls-tree', '-r', '--name-only', new).splitlines())} 个文件")
    if branch and not pr: print(f"{branch} 推过了还没有 PR，接着它推，别忘了开 PR")
    added = git("-c", "core.quotePath=false", "diff", "--name-only", "--no-renames", "--diff-filter=A", at, new).splitlines() if at else []
    if added: print(f"新文件 {len(added)} 个（push 时用 --new 点名）：\n" + "\n".join(f"  {public_check.safe(n)}" for n in added))
    if hits := scan(new, why): stop.append("扫到不该公开的：\n" + "\n".join(hits[:40]))
    if books := unlisted(new): stop.append(f"超过 {LONG} 页或 {WORDY // 10000} 万字：{'、'.join(books)}。先认是不是出版社在卖的书：是就写进 repo.py 的 ONLY 和 .gitignore，看过可以放全文的写进 WHOLE")
    for s in stop: print("先别推：" + s)
    missing = sorted(n for n in added if not any(n == x or n.startswith(x.rstrip("/") + "/") for x in named))
    if not stop and why and missing: stop.append("新文件没点名"); print(f"先别推：新文件要用 --new 点到名：{'、'.join(map(public_check.safe, missing))}")
    return not stop and not same, branch, at, new, bool(stop), pr


def push(why, named=()):
    how = rulebook()  # 扫之前记下，中途改了规则下次就全部重扫
    go, branch, at, new, bad, pr = look(why, named)
    if not go: return bad
    if broke := clone(new): print(f"先别推：导出的树照 README 跑不通：{broke}"); return 1
    day = f"rules/{dt.date.today()}"; taken = {r for r in git("for-each-ref", "--format=%(refname:lstrip=3)", "refs/remotes/origin").splitlines()}
    to = "main" if not at else branch or next(n for n in [day, *(f"{day}-{i}" for i in range(2, 99))] if n not in taken)
    by = os.environ.get("MAXWELL_BY") or "Claude Opus 5.6"  # 别的模型推的时候自己报名字
    done = git("commit-tree", new, *(["-p", at] if at else []), feed=f"{why}\n\nCo-Authored-By: {by} <noreply@anthropic.com>\n".encode())
    git("push", "-q", "origin", f"{done}:refs/heads/{to}")
    git("update-ref", LAST, done)
    (home.HOME / SCANNED).write_text(f"{done} {how}\n")
    print(f"推到了 {NAME} 的 {to}，提交 {done[:9]}" + ("" if to == "main" or pr else f"\n还没有 PR。标题和正文先存成文件过一遍 public_check.py，再开：gh pr create --repo {NAME} --base main --head {to} --title '…' --body-file <文件>"))


def saw(commit):
    at = tip()[1]
    if len(commit) < 7 or not (at or "").startswith(commit): sys.exit(f"对不上，没有记：GitHub 上现在是 {(at or '空的')[:9]}，你给的是 {commit}。中间又有人改过的话，先把新的改动也看一遍")
    git("update-ref", LAST, at)
    print(f"记下了：GitHub 上到 {at[:9]} 为止的改动都看过")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("look"); c = s.add_parser("saw"); c.add_argument("commit"); q = s.add_parser("push"); q.add_argument("--why", required=True, help="提交说明，写成 type(Topic): 中文摘要;"); q.add_argument("--new", nargs="+", default=[], metavar="文件或目录")
    a = p.parse_args()
    sys.exit({"look": lambda: look()[4], "push": lambda: push(a.why, a.new), "saw": lambda: saw(a.commit)}[a.cmd]() or 0)
