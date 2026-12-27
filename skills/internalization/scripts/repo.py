"""把规矩同步到 GitHub 上的 ThreeFish-AI/maxwell。家目录是准的，仓库只存历史和备份，本机没有第二份工作目录。

  repo.py look                这次会推哪些改动，新文件单独列出，扫一遍，不推
  repo.py push --why '一句话' [--new 文件 …]
                              扫过没有命中才推：平时推到工作分支，仓库还空着才直接进 main；有新文件要用 --new 逐个点名
  repo.py saw 提交号          有人在 GitHub 上改过，把改动拿回家目录之后记一笔，提交号用 look 打出来的那个

只推 PUBLIC 列的。MEMORY.md、语料库、账本、隔离设置和词表不在里面，要加哪样先问主人。
"""
import argparse, datetime as dt, json, os, pathlib, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve()
sys.path[:0] = [str(HERE.parent), str(HERE.parents[2] / "influence/scripts")]
sys.dont_write_bytecode = True
import home, public_check

NAME = "ThreeFish-AI/maxwell"
URL = f"https://github.com/{NAME}.git"
PUBLIC = [".gitignore", "LICENSE", "README.md", "SOUL.md", "skills", ".claude/agents", "data/brief/config", "data/brand/icon-7c.svg"]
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


def tree():
    """家目录里要公开的那几样，做成一棵 git 树。用临时索引，不留状态。"""
    if gone := [n for n in PUBLIC if not (home.HOME / n).exists()]: sys.exit(f"少了 {'、'.join(gone)}，先查清楚再推")
    with tempfile.TemporaryDirectory() as d:
        git("add", "-f", "--pathspec-from-file=-", "--pathspec-file-nul", feed="\0".join(home.files(PUBLIC)).encode(), GIT_INDEX_FILE=f"{d}/index")
        return git("write-tree", GIT_INDEX_FILE=f"{d}/index")


def scan(new, why):
    """扫的是要推的那棵树本身，不是磁盘上的文件。一份都不漏，扫不了的也算拦下来。"""
    rules = public_check.rules(); rows = [(m.split()[2], int(m.split()[3]), n) for m, n in (r.split("\t", 1) for r in git("ls-tree", "-r", "-l", "-z", new).split("\0") if r)]
    todo = [("提交说明", why), ("文件名", "\n".join(n for _, _, n in rows)), *(x for i, size, n in rows for x in public_check.entry(n, size, lambda: git("cat-file", "blob", i, raw=True)))]
    return [h for where, text in todo for h in public_check.scan(where, text, rules)]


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
    if not stop and why and (missing := sorted(set(added) - set(named))): stop.append("新文件没点名"); print(f"先别推：新文件要用 --new 点到名：{'、'.join(map(public_check.safe, missing))}")
    return not stop and not same, branch, at, new, bool(stop), pr


def push(why, named=()):
    go, branch, at, new, bad, pr = look(why, named)
    if not go: return bad
    day = f"rules/{dt.date.today()}"; taken = {r for r in git("for-each-ref", "--format=%(refname:lstrip=3)", "refs/remotes/origin").splitlines()}
    to = "main" if not at else branch or next(n for n in [day, *(f"{day}-{i}" for i in range(2, 99))] if n not in taken)
    done = git("commit-tree", new, *(["-p", at] if at else []), feed=f"{why}\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\n".encode())
    git("push", "-q", "origin", f"{done}:refs/heads/{to}")
    git("update-ref", LAST, done)
    print(f"推到了 {NAME} 的 {to}，提交 {done[:9]}" + ("" if to == "main" or pr else f"\n还没有 PR。标题和正文先存成文件过一遍 public_check.py，再开：gh pr create --repo {NAME} --base main --head {to} --title '…' --body-file <文件>"))


def saw(commit):
    at = tip()[1]
    if len(commit) < 7 or not (at or "").startswith(commit): sys.exit(f"对不上，没有记：GitHub 上现在是 {(at or '空的')[:9]}，你给的是 {commit}。中间又有人改过的话，先把新的改动也看一遍")
    git("update-ref", LAST, at)
    print(f"记下了：GitHub 上到 {at[:9]} 为止的改动都看过")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("look"); c = s.add_parser("saw"); c.add_argument("commit"); q = s.add_parser("push"); q.add_argument("--why", required=True, help="提交说明，写成 type(Topic): 中文摘要;"); q.add_argument("--new", nargs="+", default=[], metavar="文件")
    a = p.parse_args()
    sys.exit({"look": lambda: look()[4], "push": lambda: push(a.why, a.new), "saw": lambda: saw(a.commit)}[a.cmd]() or 0)
