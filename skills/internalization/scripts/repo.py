"""把规矩同步到 GitHub 上的 ThreeFish-AI/maxwell。家目录是准的，仓库只存历史和备份，本机没有第二份工作目录。

  repo.py look                这次会推哪些改动，新文件单独列出，扫一遍，不推
  repo.py push --why '一句话' [--new 文件或目录 …]
                              扫过没有命中才推：平时推到工作分支，仓库还空着才直接进 main；有新文件要用 --new 点到名，目录管它里面的全部
  repo.py saw 提交号          有人在 GitHub 上改过，把改动拿回家目录之后记一笔，提交号用 look 打出来的那个

只推 PUBLIC 列的，ONLY 里的目录只推写明的那几样。MEMORY.md、账本、隔离设置和词表不在里面，要加哪样先问主人。
扫描：上次推上去的提交里原样的文件不再扫，扫描规则、词表或这份脚本一变就全部重扫。
语料库里脚本看不了的图（单张的图片、抽出了字的 PDF 里的图）放行，别处看不了的照旧拦下。
看过没问题的命中记在 data/public-ok.txt：照抄打出来的整行，只认「自己配的写法」，文件一变就对不上了。
"""
import argparse, datetime as dt, hashlib, json, os, pathlib, re, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve()
sys.path[:0] = [str(HERE.parent), str(HERE.parents[2] / "influence/scripts")]
sys.dont_write_bytecode = True
import home, public_check

NAME = "ThreeFish-AI/maxwell"
URL = f"https://github.com/{NAME}.git"
PUBLIC = [".gitignore", "LICENSE", "README.md", "SOUL.md", "skills", ".claude/agents", "data/brief/config", "data/brand/icon-7c.svg", "corpus"]
ONLY = {"corpus/langchao-zhidian-4e": ("meta.json", "summary.md"), "corpus/agentic-design-patterns": ("meta.json", "summary.md")}  # 出版社在卖的书：目录里只许出现这几样
PICTURE = re.compile(r"(?i)\.(?:png|jpe?g|gif|webp)$")
OK, SCANNED = "data/public-ok.txt", "data/repos/maxwell.git/scanned"  # 看过没问题的命中；上次推上去的提交和扫它用的规则。都不进仓库
ME = {f"GIT_{who}_{k}": v for who in ("AUTHOR", "COMMITTER") for k, v in (("NAME", "ThreeFish-AI"), ("EMAIL", "24806149+ThreeFish-AI@users.noreply.github.com"))}
LAST = "refs/sync/last"  # 上次推上去的，或者看过的那个提交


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


def scan(new, why):
    """扫的是要推的那棵树本身，不是磁盘上的文件。上次推过的原样文件不再扫；别的一份都不漏，扫不了的也算拦下来。
    语料库是整份公开的原文：超过上限的也读进来扫字，里面看不了的图放行。"""
    rules, done = public_check.rules(), passed()
    rows = [(m.split()[2], int(m.split()[3]), n) for m, n in (r.split("\t", 1) for r in git("ls-tree", "-r", "-l", "-z", new).split("\0") if r)]
    todo, skipped, pictures = [("提交说明", why), ("文件名", "\n".join(n for _, _, n in rows))], 0, 0
    for i, size, name in rows:
        if (name, i) in done: skipped += 1; continue
        where, corpus = public_check.At(name), name.startswith("corpus/"); where.blob = i
        for at, text in public_check.entry(where, 0 if corpus else size, lambda: git("cat-file", "blob", i, raw=True)):
            if corpus and isinstance(text, public_check.Unread) and (text == public_check.MEDIA and PICTURE.search(at) or text.startswith("PDF 里面的图没看")): pictures += 1
            else: todo.append((at, text))
    found = list(dict.fromkeys(h for where, text in todo for h in public_check.scan(where, text, rules)))  # 同一处几种读法只列一次
    seen = set((home.HOME / OK).read_text().splitlines()) if (home.HOME / OK).exists() else set()
    hits = [h for h in found if h not in seen or f"  {public_check.QUIET}  " not in h]
    for n, text in ((skipped, "个文件上次扫过推上去了，原样没动，不再扫"), (pictures, "处图脚本看不了（语料库里的图片和 PDF 里的图），放行"), (len(found) - len(hits), f"处命中在 {OK} 里，放行")):
        if n: print(f"{n} {text}")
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
    for s in stop: print("先别推：" + s)
    missing = sorted(n for n in added if not any(n == x or n.startswith(x.rstrip("/") + "/") for x in named))
    if not stop and why and missing: stop.append("新文件没点名"); print(f"先别推：新文件要用 --new 点到名：{'、'.join(map(public_check.safe, missing))}")
    return not stop and not same, branch, at, new, bool(stop), pr


def push(why, named=()):
    how = rulebook()  # 扫之前记下，中途改了规则下次就全部重扫
    go, branch, at, new, bad, pr = look(why, named)
    if not go: return bad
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
