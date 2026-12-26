"""公开之前扫一遍：密钥、不该公开的措辞、自己配的词和写法。只报位置和类型，不打印密钥。

  public_check.py 文件或目录 ...
  public_check.py --git 仓库 --base origin/feature/1.x.x     只看这次要推送的：新增的行、文件名、提交说明、提交人
  public_check.py --published 仓库                          查已经公开的：origin 上每个分支现在的全部文件
  public_check.py --recent ThreeFish-AI                     每周巡查：名下公开仓库从上次看到的地方起新推送的内容

自己配的放在 Bot 家目录，不进任何仓库：data/private-terms.txt 一行一个词，必须有；
data/private-patterns.txt 一行一条正则，可以没有，命中了不显示原文。
"""
import argparse, concurrent.futures as cf, json, os, pathlib, re, subprocess, sys, tempfile, threading, time, urllib.request

HOME = pathlib.Path(os.environ.get("MAXWELL_HOME") or pathlib.Path(__file__).resolve().parents[3])
TERMS, SHAPES = HOME / "data/private-terms.txt", HOME / "data/private-patterns.txt"
SEEN = HOME / "data/index/public-refs.json"  # 每个公开仓库各分支上次看到哪个提交
SECRETS = {
    "Anthropic 或 OpenAI key": r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}",
    "Google API key": r"\bAIza[0-9A-Za-z_-]{35}",
    "GitHub token": r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})",
    "Slack token": r"\bxox[abeprs]-[A-Za-z0-9-]{10,}",
    "AWS key": r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b",
    "智谱 key": r"\b[0-9a-f]{32}\.[A-Za-z0-9]{16}\b",
    "私钥": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "JWT": r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.",
    "带密码的连接串": r"\b[a-z][a-z0-9+]{2,20}://[^\s:@/]+:[^\s:@/$<{]{4,}@",
    "写死的密码或 token": r"(?i)\b(?:api[_-]?key|secret|token|passw(?:or)?d)\b[\"']?\s*[:=]\s*[\"'][A-Za-z0-9_\-/+=.]{16,}[\"']",
    "像 key 的 32 位十六进制": r"(?i)(?:key|token|secret|密钥)[^\n]{0,60}?(?<![0-9a-z-])[0-9a-f]{32}(?![0-9a-z-])|(?<![0-9a-z-])[0-9a-f]{32}(?![0-9a-z-])[^\n]{0,60}?(?:key|token|secret|密钥)",
}
# 中英文混排，边界只认 ASCII
SECRETS = {k: v.replace(r"\b", r"(?a:\b)") for k, v in SECRETS.items()}
# 有的字放进方括号，免得这份脚本自己被扫出来
INSIDE = r"(?i)仅限?内[部]|我[司]|(?a:\binternal[- ]onl[y]\b|\bconfidentia[l]\b)"
QUIET = "自己配的写法"
SKIP = {".git", "node_modules", ".venv", "__pycache__", "dist", "build", ".next"}
BINARY = re.compile(r"(?i)\.(?:png|jpe?g|gif|webp|ico|pdf|woff2?|ttf|otf|mp[34]|wav|mov|zip|gz)$")
# 按约定这些文件不打开，只报名字
LOCKED = re.compile(r"(?i)(?:^|/)(?:\.env(?!\.(?:example|sample|template)$)(?:\.[^/]*)?|[^/]*\.(?:pem|key|p12|pfx)|id_(?:rsa|ed25519|ecdsa)|credentials[^/]*|secrets\.[^/]*)$")


def rules():
    if not TERMS.exists():
        raise SystemExit(f"没有词表 {TERMS}，先建好再扫")
    words = [w.strip() for w in TERMS.read_text().splitlines() if w.strip() and not w.startswith("#")]
    if not words:
        raise SystemExit("词表是空的")
    mine = [x for x in SHAPES.read_text().splitlines() if x.strip() and not x.startswith("#")] if SHAPES.exists() else []
    return [(k, re.compile(v)) for k, v in SECRETS.items()] + [("不该公开的措辞", re.compile(INSIDE)), ("词表里的词", re.compile("|".join(map(re.escape, words)), re.I))] + [(QUIET, re.compile("|".join(f"(?:{x})" for x in mine), re.I))] * bool(mine)


def scan(where, text, rs):
    if text is None:
        yield f"{where}  不能打开的文件  请主人自己看"
        return
    seen = set()
    for kind, rx in rs:
        for m in rx.finditer(text):
            n = text.count("\n", 0, m.start()) + 1
            if (n, kind) not in seen:
                seen.add((n, kind))
                yield f"{where}:{n}  {kind}  {f'（{len(m.group(0))} 个字符，不显示）' if kind in SECRETS or kind == QUIET else m.group(0)}"


def job(item):
    return list(scan(*item, rules()))


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, errors="replace", check=True).stdout


def from_git(repo, base):
    names = [n for n in git(repo, "diff", "--name-only", "-z", f"{base}...HEAD").split("\0") if n]
    locked = [n for n in names if LOCKED.search(n)]
    yield from ((n, None) for n in locked)
    name, added = "", {}
    for line in git(repo, "diff", "--unified=0", "--no-color", "--no-ext-diff", f"{base}...HEAD", "--", ".", *(f":(top,exclude,literal){n}" for n in locked)).splitlines():
        if line.startswith("+++ "):
            name = line[6:]
        elif line.startswith("+"):
            added.setdefault(name, []).append(line[1:])
    yield "文件名", "\n".join(names)
    yield "提交说明", git(repo, "log", "--format=%s%n%b", f"{base}..HEAD")
    yield "提交人", git(repo, "log", "--format=%an %ae %cn %ce", f"{base}..HEAD")
    yield "分支名", git(repo, "branch", "--show-current")
    for name, lines in added.items():
        yield f"{name}（新增第几行）", "\n".join(lines)


def pushed(repo, rng):
    """这些提交里新增的行、文件名和提交说明。加了又删的也算，历史里还查得到。"""
    names = sorted({n.strip() for n in git(repo, "log", "--format=", "--name-only", "-z", *rng).split("\0") if n.strip()})
    locked = [n for n in names if LOCKED.search(n)]
    yield from ((n, None) for n in locked)
    yield "文件名", "\n".join(names)
    yield "提交说明", git(repo, "log", "--format=%s%n%b", *rng)
    skip = [f":(top,exclude,literal){n}" for n in locked] + [f":(top,exclude,icase)*.{x}" for x in "png jpg jpeg gif webp ico pdf woff woff2 ttf otf mp3 mp4 wav mov zip gz".split()]
    # 克隆时没带文件内容，要用的一次取齐；不取的话 git 会一个提交一个提交地要，又慢又容易断
    want = {b for row in git(repo, "log", "--raw", "--no-abbrev", "--no-renames", "--format=", *rng, "--", ".", *skip).splitlines() for b in row.split()[2:4] if set(b) != {"0"}}
    if want and git(repo, "remote").strip():
        subprocess.run(["git", "-C", repo, "-c", "fetch.negotiationAlgorithm=noop", "fetch", "-q", "origin", "--no-tags", "--no-write-fetch-head", "--filter=blob:none", "--stdin"], input="\n".join(want), text=True, check=True, timeout=600)
    name, added = "", {}
    for line in git(repo, "log", "-p", "--unified=0", "--no-color", "--no-ext-diff", "--no-renames", "--format=", *rng, "--", ".", *skip).splitlines():
        if line.startswith("+++ "):
            name = line[6:]
        elif line.startswith("+"):
            added.setdefault(name, []).append(line[1:])
    for name, lines in added.items():
        yield f"{name}（新增第几行）", "\n".join(lines)


def tips(url):
    for wait in (2, 5, 0):  # GitHub 偶尔断一下；不重试的话，一个仓库读不到，整周就白查
        r = subprocess.run(["git", "ls-remote", "--heads", url], capture_output=True, text=True, timeout=60)
        if r.returncode == 0:
            return dict(reversed(x.split("\t")) for x in r.stdout.splitlines())
        time.sleep(wait)
    sys.exit(f"试了三次都读不到 {url}：{r.stderr.strip()[-200:]}")


def public_repos(owner):
    """不登录去看，看到的就是外人看到的。fork 也算，往里推过的东西一样公开。"""
    with urllib.request.urlopen(f"https://api.github.com/users/{owner}/repos?type=owner&sort=pushed&per_page=100", timeout=30) as r:
        return {x["name"]: x["clone_url"] for x in json.load(r)}


def upstream(owner, name):
    """是 fork 就回它上游的地址。"""
    with urllib.request.urlopen(f"https://api.github.com/repos/{owner}/{name}", timeout=30) as r:
        return (json.load(r).get("parent") or {}).get("clone_url")


def recent(owner):
    """上次见过的分支只看新提交；没见过的仓库从头看，它对外人就是新的。第一次跑只记下现在的位置。"""
    repos, old = public_repos(owner), json.loads(SEEN.read_text()) if SEEN.exists() else None
    with cf.ThreadPoolExecutor(8) as ex:
        now = dict(zip(repos, ex.map(tips, repos.values())))
    todo = [] if old is None else [n for n in repos if now[n] != old.get(n)]
    with tempfile.TemporaryDirectory(prefix="public-check-") as tmp, cf.ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda n: subprocess.run(["git", "clone", "-q", "--bare", "--filter=blob:none", repos[n], f"{tmp}/{n}.git"], check=True, timeout=600), todo))
        for n in todo:
            path = f"{tmp}/{n}.git"
            known = [c for c in set(old.get(n, {}).values()) if subprocess.run(["git", "-C", path, "cat-file", "-e", c], capture_output=True).returncode == 0]
            if up := upstream(owner, n):  # 只看比上游多出来的
                subprocess.run(["git", "-C", path, "fetch", "-q", "--no-tags", "--filter=blob:none", up, "+refs/heads/*:refs/upstream/*"], check=True, timeout=600); known.append("--glob=refs/upstream/*")
            yield from ((f"{n}/{where}", text) for where, text in pushed(path, ["--branches", *(["--not", *known] if known else [])]))
    print(f"公开仓库 {len(repos)} 个，" + ("第一次跑，只记下现在的位置" if old is None else f"有新推送的 {len(todo)} 个：{'、'.join(todo) or '无'}"))
    recent.now = now


def published(repo):
    """同一份内容在几个分支上都有的，只扫一次。"""
    blobs = {}
    for ref in git(repo, "for-each-ref", "--format=%(refname)", "refs/remotes/origin").split() or git(repo, "for-each-ref", "--format=%(refname)", "refs/heads").split():
        for row in filter(None, git(repo, "ls-tree", "-r", "-z", "-l", ref).split("\0")):
            meta, name = row.split("\t", 1)
            _, kind, blob, size = meta.split()
            if kind == "blob" and int(size) < 5_000_000 and not BINARY.search(name):
                blobs.setdefault(blob, name)
    yield from ((n, None) for n in sorted({n for n in blobs.values() if LOCKED.search(n)}))
    want = [b for b, n in blobs.items() if not LOCKED.search(n)]
    p = subprocess.Popen(["git", "-C", repo, "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    threading.Thread(target=lambda: (p.stdin.write("\n".join(want + [""]).encode()), p.stdin.close()), daemon=True).start()
    while head := p.stdout.readline().split():
        raw = p.stdout.read(int(head[2]) + 1)[:-1]
        if b"\0" not in raw[:2000]:
            yield blobs[head[0].decode()], raw.decode("utf-8", "replace")


def files(paths):
    for p in map(pathlib.Path, paths):
        if not p.exists():
            raise SystemExit(f"没有这个路径：{p}")
        for f in sorted(p.rglob("*")) if p.is_dir() else [p]:
            if not f.is_file() or SKIP & set(f.parts):
                continue
            if LOCKED.search(f.as_posix()):
                yield str(f), None
            elif f.stat().st_size < 5_000_000:
                raw = f.read_bytes()
                if b"\0" not in raw[:2000]:
                    yield str(f), raw.decode("utf-8", "replace")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("paths", nargs="*"); p.add_argument("--git", metavar="仓库"); p.add_argument("--base"); p.add_argument("--published", metavar="仓库"); p.add_argument("--recent", metavar="GitHub 账号"); p.add_argument("--all", action="store_true", help="全部列出，不只前 60 处")
    a = p.parse_args()
    if sum(map(bool, (a.git, a.paths, a.published, a.recent))) != 1 or bool(a.git) != bool(a.base):
        p.error("四选一：给路径；给 --git 和 --base；给 --published；给 --recent")
    rules()
    todo = list(from_git(a.git, a.base) if a.git else published(a.published) if a.published else recent(a.recent) if a.recent else files(a.paths))
    if len(todo) > 300:  # 整个仓库有几亿字符，分四份扫，一分多钟变二十秒
        with cf.ProcessPoolExecutor(4) as ex:
            found = list(ex.map(job, todo, chunksize=25))
    else:
        found = map(job, todo)
    n, hits = len(todo), [h for part in found for h in part]
    top = len(hits) if a.all or a.recent else 60  # 巡查打印完就往前挪，截断了后面的就永远看不到
    print("\n".join(hits[:top]) + (f"\n……还有 {len(hits) - top} 处，加 --all 全部列出" if len(hits) > top else "") if hits else f"扫了 {n} 份，没有命中")
    if a.recent:  # 结果打出来了才往前挪，中途断了下次重看
        SEEN.parent.mkdir(parents=True, exist_ok=True); SEEN.write_text(json.dumps(recent.now, indent=1))
    sys.exit(1 if hits else 0)
