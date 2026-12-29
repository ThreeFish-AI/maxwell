#!/usr/bin/env python3
"""剩下几条小毛病的验收。在 maxwell 的工作目录里跑，验那里已经提交的 HEAD（导出到 /private/tmp 再验）：

  python3 -B check.py          九条全跑
  python3 -B check.py 2 6      只跑这几条

全过退出 0，否则 1。不联网：远端是本机的仓库，gh 和 git 计数器是假的，家目录是临时的；密钥、词和项目名全是现编现拼的。
"""
import ast, concurrent.futures as cf, hashlib, json, os, pathlib, random, re, shutil, signal, string, subprocess, sys, tempfile, threading

BASE = "5a06bb43d910a2deb6fd91b22b4da411f2c2ae56"  # 对照用的旧版
PY = sys.executable
TMP = pathlib.Path(tempfile.mkdtemp(prefix="leftovers-", dir="/private/tmp"))
LIVE, DONE = set(), []
SLOTS = threading.BoundedSemaphore(4)  # 同时最多 4 个进程
ENV = {"PATH": f"{TMP}/nobin:" + os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(TMP / "u"), "TMPDIR": str(TMP / "t"), "LANG": "en_US.UTF-8", "MAXWELL_HOME": str(TMP / "nohome"),
       "GIT_CONFIG_GLOBAL": str(TMP / "gitconfig"), "GIT_CONFIG_NOSYSTEM": "1", "GIT_ALLOW_PROTOCOL": "file", "GIT_TERMINAL_PROMPT": "0"}
WORD = "zq" + "fenwick"  # 现编的词表词
NOTE = "- 2026-01-01 现编的清单，公开词：Quollia Ledger（账本）{}。\n"  # 现编的项目名清单

class Broken(Exception):
    """铺场景的步骤没走通。"""

def cleanup():
    DONE.append(1)
    for p in list(LIVE):
        try: os.killpg(p.pid, signal.SIGKILL)
        except OSError: pass
    for _ in range(3):
        shutil.rmtree(TMP, ignore_errors=True)

def interrupted(sig, _):
    cleanup(); os._exit(128 + sig)

def run(args, cwd=None, env=None, feed=None, must=False, timeout=80):
    """回 (退出码, stdout 和 stderr 合起来的字)。每个进程自成一组，停下时整组杀掉。"""
    with SLOTS:
        if DONE: raise Broken("正在收尾")
        p = subprocess.Popen([str(a) for a in args], cwd=cwd or TMP, env=env or ENV, start_new_session=True,
                             stdin=subprocess.PIPE if feed is not None else subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        LIVE.add(p)
        try: out = p.communicate(feed.encode() if isinstance(feed, str) else feed, timeout=timeout)[0]
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL); out = p.communicate()[0] + f"\n超过 {timeout} 秒".encode()
        finally: LIVE.discard(p)
    text = out.decode(errors="replace")
    if must and p.returncode: raise Broken(f"铺场景时 {pathlib.Path(str(args[0])).name} {args[1]} 没走通：{tail(text)}")
    return p.returncode, text

def tail(text):
    return " / ".join(x.strip() for x in text.strip().splitlines()[-3:])[-300:]

def put(root, name, body):
    if DONE: raise Broken("正在收尾")
    f = root / name; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(body)
    return f

def script(path, body):
    put(path.parent, path.name, body).chmod(0o755)

def private(home, notes=""):
    put(home, "data/private-terms.txt", WORD + "\n"); put(home, "data/private-notes.md", NOTE.format(notes))

def token():
    """现拼一把像真的假密钥。"""
    return "gh" + "p_" + "".join(random.choice(string.ascii_letters) + random.choice(string.digits) for _ in range(18))

def export(top, rev, name, *paths):
    out, tar = TMP / name, TMP / f"{name}.tar"
    out.mkdir()
    run(["git", "-C", top, "archive", "-o", tar, rev, "--", *paths], env=dict(os.environ), must=True)
    run(["tar", "-xf", tar, "-C", out], must=True); tar.unlink()
    return out

# ---------- 推送脚本的场景 ----------

FAKE_GH = """import json, pathlib, subprocess, sys
d, a = pathlib.Path(sys.argv[1]), sys.argv[2:]
if a[:2] != ["pr", "list"]: sys.exit("假 gh 不认得：" + " ".join(a))
opt = lambda k: a[a.index(k) + 1] if k in a else None
tip = lambda b: subprocess.run(["git", "--git-dir", str(d / "up.git"), "rev-parse", "-q", "--verify", "refs/heads/" + b], capture_output=True, text=True).stdout.strip()
want, state, rows = opt("--head"), opt("--state"), []
for b, got in json.loads((d / "prs.json").read_text()).items():
    rows += [{"state": s, "mergeCommit": None, "headRefName": b, "headRefOid": tip(b), "number": i + 1, "isCrossRepository": False}
             for i, s in enumerate(got) if want in (None, b) and (state != "open" or s == "OPEN")]
print(json.dumps(rows))
"""

class Hub:
    """一套临时的家目录和远端。PR 的状态放在 self.prs 里，假 gh 照着答。like：照现成的一套复制。"""
    def __init__(self, code, name, like=None):
        self.code, self.d, self.prs = code, TMP / name, {}
        self.h, self.up = self.d / "home", self.d / "up.git"
        if like: shutil.copytree(like.d, self.d)
        else:
            self.d.mkdir()
            run(["git", "init", "-q", "--bare", "-b", "main", self.up], must=True)
            files = {".gitignore": (code / ".gitignore").read_text(), "LICENSE": "MIT", "README.md": "说明", "SOUL.md": "甲", "MEMORY.md": "记一笔", "skills/a/SKILL.md": "丙",
                     ".claude/agents/r.md": "丁", "data/brand/icon-7c.svg": "<svg/>", "corpus/x/doc.md": "x", "skills/internalization/public-corpus.txt": "x\n", "data/private-hold.json": "{}"}
            for n, body in files.items(): put(self.h, n, body)
            private(self.h)
        put(self.d, "gitconfig", (TMP / "gitconfig").read_text() + f'[url "file://{self.up}"]\n\tinsteadOf = https://github.com/ThreeFish-AI/maxwell.git\n')
        put(self.d, "gh.py", FAKE_GH)
        script(self.d / "bin/gh", f'#!/bin/sh\nexec "{PY}" -B "{self.d}/gh.py" "{self.d}" "$@"\n')
        self.env = {**ENV, "MAXWELL_HOME": str(self.h), "GIT_CONFIG_GLOBAL": str(self.d / "gitconfig"), "PATH": f"{self.d}/bin:{ENV['PATH']}"}

    def put(self, name, body):
        put(self.h, name, body)

    def repo(self, *a):
        put(self.d, "prs.json", json.dumps(self.prs))
        return run([PY, "-B", self.code / "skills/internalization/scripts/repo.py", *a], env=self.env)

    def push(self, *new):
        return self.repo("push", "--why", "feat(Bot): 试;", *(["--new", *new] if new else []))

    def ok(self, got, what, says=""):
        if got[0] or says not in got[1]: raise Broken(f"铺场景时{what}没走通（退出 {got[0]}）：{tail(got[1])}")

    def releasable(self):
        """清点名单：家里 data、memory、MEMORY.md 现在的 blob 号。"""
        got = [p for top in ("data", "memory", "MEMORY.md") for p in [self.h / top, *(self.h / top).rglob("*")] if p.is_file()]
        self.put("data/drafts/maxwell/data-releasable.tsv", "".join(f"{hashlib.sha1(b'blob %d' % len(b) + bytes(1) + b).hexdigest()}\t{p.relative_to(self.h).as_posix()}\n" for p in got for b in [p.read_bytes()]))

    def git(self, *a, feed=None, **env):
        return run(["git", "--git-dir", self.up, *a], env={**self.env, **env}, feed=feed, must=True)[1].strip()

    def tip(self, branch):
        return self.git("rev-parse", f"refs/heads/{branch}")

    def commit(self, branch, files):
        """远端那头别人的提交：branch 还没有就从 main 起。"""
        index = {"GIT_INDEX_FILE": str(self.d / "other.index")}
        start = branch if self.git("for-each-ref", f"refs/heads/{branch}") else "main"
        self.git("read-tree", start, **index)
        for n, body in files.items():
            self.git("update-index", "--add", "--cacheinfo", f"100644,{self.git('hash-object', '-w', '--stdin', feed=body)},{n}", **index)
        self.git("update-ref", f"refs/heads/{branch}", self.git("commit-tree", self.git("write-tree", **index), "-p", start, "-m", "x"))
        (self.d / "other.index").unlink()

    def settle(self):
        self.releasable(); self.ok(self.push(), "第一次推"); self.ok(self.repo("pull"), "pull")

    def branch(self):
        """settle 过的再推一笔进分支，PR 开着。"""
        self.put("SOUL.md", "第一笔"); self.ok(self.push(), "推分支")
        b = self.git("for-each-ref", "--format=%(refname:lstrip=2)", "refs/heads/rules"); self.prs[b] = ["OPEN"]
        return b

    def stopped(self, got, branch, before, name="SOUL.md"):
        """该停下点名 name、分支一步不动。做到了回 None。"""
        rc, out = got; moved = self.tip(branch) != before
        if rc and not moved and "Traceback" not in out and name in out.partition("先别推")[2]: return None
        return f"push 退出 {rc}，分支{'被改了' if moved else '没动'}，{'停下的话里' if '先别推' in out else '没停下，也就没'}点名 {name}"

def same_elsewhere(hub, how):
    """别人在分支 b 上改的，存进家里后认下（push 或 saw）；b 关掉、家里改回去；同样的改动又出现在分支 c。"""
    hub.commit("rules/b", {"SOUL.md": "别人改的"}); hub.prs["rules/b"] = ["OPEN"]; hub.put("SOUL.md", "别人改的")
    if how == "push": hub.ok(hub.push(), "在 b 上推", "没有要推的")
    else: hub.ok(hub.repo("saw", hub.tip("rules/b")[:9]), "saw 认下 b")
    hub.prs["rules/b"] = ["CLOSED"]; hub.put("SOUL.md", "甲")
    hub.commit("rules/c", {"SOUL.md": "别人改的", "docs/c.md": "c"}); hub.prs["rules/c"] = ["OPEN"]
    hub.put("docs/c.md", "c"); hub.put("MEMORY.md", "又记一笔"); hub.releasable()
    before = hub.tip("rules/c")
    return hub.stopped(hub.push("MEMORY.md", "docs"), "rules/c", before)

def rewound(hub, main):
    """别人在分支上改的存进家里、push 说没有要推的，之后分支被倒回：该问。main 为真时，分支里还合进了 main 带来的、没点头的语料。"""
    b = hub.branch()
    if main:
        hub.commit("main", {"corpus/y/doc.md": "x"}); hub.ok(hub.repo("pull"), "pull")
        merged = hub.git("commit-tree", hub.git("merge-tree", "--write-tree", b, "main"), "-p", b, "-p", "main", "-m", "合")
        hub.git("update-ref", f"refs/heads/{b}", merged)
    back = hub.tip(b)
    hub.commit(b, {"SOUL.md": "别人改的"}); hub.put("SOUL.md", "别人改的"); hub.ok(hub.push(), "没有要推的那次", "没有要推的")
    hub.git("update-ref", f"refs/heads/{b}", back); hub.put("MEMORY.md", "又记一笔"); hub.releasable()
    return hub.stopped(hub.push("MEMORY.md"), b, back)

def unapproved(hub):
    """别人在分支上改过没点头的语料：没比过它，不能算看过；点了头再推要问。"""
    b = hub.branch(); corpus = "skills/internalization/public-corpus.txt"
    hub.put(corpus, "y\n"); hub.ok(hub.push(), "撤掉语料的点头"); hub.commit(b, {"corpus/x/doc.md": "别人改的"})
    hub.ok(hub.push(), "没有要推的那次", "没有要推的"); hub.put(corpus, "x\n"); hub.releasable()
    before = hub.tip(b)
    return hub.stopped(hub.push("corpus"), b, before, "corpus/x/doc.md")

def c2(code):
    base = Hub(code, "c2"); base.settle()
    hub = lambda name: Hub(code, f"c2-{name}", base)
    cases = {"push 路": lambda: same_elsewhere(hub("push"), "push"), "saw 路": lambda: same_elsewhere(hub("saw"), "saw"), "main 带来语料后倒回": lambda: rewound(hub("main"), True),
             "对照·同分支倒回": lambda: rewound(hub("same"), False), "对照·分支上的语料没比过": lambda: unapproved(hub("corpus"))}
    with cf.ThreadPoolExecutor(4) as ex:
        got = dict(zip(cases, ex.map(lambda f: f(), cases.values())))
    return "；".join(f"{k}：{v}" for k, v in got.items() if v) or None

def c7(code):
    git = shutil.which("git", path=ENV["PATH"])
    def count(n):
        hub = Hub(code, f"c7-{n}")
        for i in range(n): hub.put(f"docs/notes/n{i:03d}.md", f"第 {i} 条现编的笔记。\n")
        planted = f"docs/notes/n{n * 2 // 3:03d}.md"; hub.put(planted, token() + "\n")
        hub.releasable()
        log = hub.d / "git.log"
        script(hub.d / "bin/git", f'#!/bin/sh\necho x >> "{log}"\nexec "{git}" "$@"\n')  # 铺完场景才垫上，只数这一次 push
        rc, out = hub.push()
        return len(log.read_text().splitlines()), bool(rc and f"{planted}:" in out), tail(out)
    with cf.ThreadPoolExecutor(2) as ex:
        small, big = ex.map(count, (30, 300))
    for n, (_, named, said) in ((30, small), (300, big)):
        if not named: return f"{n} 份里埋了一把现编的 key，push 该停下点名那一份，实际：{said}"
    if big[0] - small[0] > 10: return f"推 30 份起了 {small[0]} 次 git，推 300 份起了 {big[0]} 次；次数不该跟着文件数涨"

# ---------- 公开扫描 ----------

class Account:
    """名下只有一个公开仓库的假账号。"""
    def __init__(self, code, name, repo, files):
        self.code, self.d, self.name = code, TMP / name, repo
        self.h, self.work = self.d / "home", self.d / repo
        private(self.h)
        run(["git", "init", "-q", "-b", "main", self.work], must=True)
        for k in ("allowFilter", "allowAnySHA1InWant"): run(["git", "-C", self.work, "config", f"uploadpack.{k}", "true"], must=True)
        self.commit(files)
        row = json.dumps([repo, f"file://{self.work}", False])
        script(self.d / "bin/gh", f"#!/bin/sh\ncase \"$*\" in *users/acct/repos*) echo '{row}';; *) echo \"假 gh 不认得：$*\" >&2; exit 1;; esac\n")

    def commit(self, files={}, drop=()):
        for n, body in files.items(): put(self.work, n, body)
        for n in drop: (self.work / n).unlink()
        run(["git", "-C", self.work, "add", "-A"], must=True); run(["git", "-C", self.work, "commit", "-qm", "x"], must=True)

    def history(self):
        rc, out = run([PY, "-B", self.code / "skills/influence/scripts/public_check.py", "--history", "acct"], env={**ENV, "MAXWELL_HOME": str(self.h), "PATH": f"{self.d}/bin:{ENV['PATH']}"})
        if "Traceback" in out: raise Broken(f"扫描脚本出错：{tail(out)}")
        return rc, out

def c3(code):
    a = Account(code, "c3", "kettle-notes", {"a.txt": token() + "\n", "b.txt": "x\n"})
    rc, out = a.history()
    if rc != 1 or "kettle-notes/a.txt@" not in out: raise Broken(f"第一次扫整段历史没扫出埋的 key：{tail(out)}")
    a.commit(drop=["a.txt"])
    rc, out = a.history()
    named = any(a.name in x and not x.startswith(("==", "没看成")) for x in out.splitlines())
    if not (rc and named): return f"删掉文件再提交后重跑：退出 {rc}，{'点了名' if named else '没点名这个仓库'}；旧提交里的命中还公开着，该退非 0 并点名"

def c4(code):
    marks = {"词表": "vexil" + "lium", "项目清单": "Marigold Abacus", "自配写法": "zq-" + "734219"}
    def one(kind):
        a = Account(code, f"c4-{list(marks).index(kind)}", "teapot-notes", {"a.txt": f"记一句 {marks[kind]}。\n"})
        rc, out = a.history()
        if rc: raise Broken(f"加规则之前就没扫过去：{tail(out)}")
        if kind == "词表": put(a.h, "data/private-terms.txt", f"{WORD}\n{marks[kind]}\n")
        elif kind == "项目清单": private(a.h, f"、{marks[kind]}（算盘）")
        else: put(a.h, "data/private-patterns.txt", "zq-[0-9]{6}\n")
        rc, out = a.history()
        if not (rc and (f"{a.name}/a.txt@" in out or "--again" in out or "从头" in out)): return f"{kind}加了一条历史里有的内容后重跑退出 {rc}"
    with cf.ThreadPoolExecutor(3) as ex:
        got = [x for x in ex.map(one, marks) if x]
    if got: return "；".join(got) + "；该扫出来，或退非 0 并说清要从头扫"

SCAN = """import importlib.util, json, pathlib, sys
spec = importlib.util.spec_from_file_location("new_check", sys.argv[1]); m = importlib.util.module_from_spec(spec); sys.modules["new_check"] = m; spec.loader.exec_module(m)
rs, root, got = m.rules(False), pathlib.Path(sys.argv[2]), set()  # 项目名那几条两版一样，用不着跑
for name in json.load(sys.stdin):
    f = root / name
    for where, text in m.entry(name, f.stat().st_size, f.read_bytes):
        got.update(h for h in m.scan(where, text, rs) if m.UNREAD not in h)
print("\\n" + json.dumps(sorted(got)))
"""
OLD_HIT = ("apps/perceives/src/negentropy/perceives/cli/commands/discover_links.py", "docs/research/mapping-negentropy.md",  # 旧版扫旧仓库，命中在这几份里
           "docs/research/agent-runtime/020-agent-runtime-frameworks.md", "docs/research/retrieval-storage/030-vector-search-algorithm.md")

def whole_repo(code, top):
    """旧版整个仓库（图片里扫不出命中，不导出），回 (旧脚本的命中, 新脚本的命中)。新脚本分四份扫全部；旧脚本只扫有命中的和新脚本多出来的那些文件。"""
    base = export(top, BASE, "base", ".", *(f":(exclude,glob)**/*.{x}" for x in ("png", "jpg", "jpeg", "gif", "webp", "ico")))
    home = TMP / "c5-home"; private(home); env = {**ENV, "MAXWELL_HOME": str(home)}
    old = put(TMP / "c5-old", "public_check.py", (base / "skills/influence/scripts/public_check.py").read_text())
    new = code / "skills/influence/scripts/public_check.py"

    def cli(script, *paths):
        rc, out = run([PY, "-B", script, *paths, "--all"], cwd=base, env=env)
        if rc > 1 or "Traceback" in out: raise Broken(f"整个仓库没扫完：{tail(out)}")
        return {x for x in out.splitlines() if re.match(r"(?!文件名).+:\d+  ", x) and "  没扫  " not in x}

    heavy = lambda f: f.stat().st_size * (2 if f.suffix == ".pdf" else 1)
    bins, load = [[] for _ in range(4)], [0] * 4
    for f in sorted((f for f in base.rglob("*") if f.is_file() and not f.is_symlink()), key=heavy, reverse=True):
        i = load.index(min(load)); bins[i].append(f.relative_to(base).as_posix()); load[i] += heavy(f)
    job = put(TMP, "c5-scan.py", SCAN)
    with cf.ThreadPoolExecutor(5) as ex:
        before = ex.submit(cli, old, *OLD_HIT)
        got = list(ex.map(lambda b: run([PY, "-B", job, new, base], env=env, feed=json.dumps(b)), bins))
    before = before.result()
    if any(rc for rc, _ in got): after = cli(new, ".")  # 里面的函数改过名、直接调不动的：走命令行
    else: after = {h for _, out in got for h in json.loads(out.strip().splitlines()[-1])}
    if not before: raise Broken("旧脚本在旧仓库上一处都没扫出来")
    if extra := sorted({x.split(":")[0] for x in after - before} - set(OLD_HIT)): before |= cli(old, *extra)
    return before, after

def c5(code, top):
    d, forms = TMP / "c5-yaml", [(k, v, s) for k, v in ((8, 10), (8, 12), (10, 12)) for s in ("|", ">-")]
    for i, (k, v, style) in enumerate(forms):
        keys = [" " * n + f"k{n}:" for n in range(0, k, 2)]
        put(d, f"form{i}.yml", "\n".join([*keys, " " * k + f"token: {style}", " " * v + token()[4:], ""]))
    home = TMP / "c5-yaml-home"; private(home)
    rc, out = run([PY, "-B", code / "skills/influence/scripts/public_check.py", d], env={**ENV, "MAXWELL_HOME": str(home)})
    if "Traceback" in out: raise Broken(f"扫描脚本出错：{tail(out)}")
    found = sum(any(f"form{i}.yml:" in x and "没扫" not in x for x in out.splitlines()) for i in range(len(forms)))
    why = [f"嵌套 YAML（键缩进 8、10，值缩进 10、12，| 和 >-）{len(forms)} 份只认出 {found} 份，该全认出"] * (found < len(forms))
    old, new = whole_repo(code, top)
    if len(old) != len(new):
        diff = [f"{'多出' if x in new else '少了'} {x.split('  （')[0]}" for x in sorted(old ^ new)[:3]]
        why.append(f"整个旧版仓库旧脚本 {len(old)} 处、新脚本 {len(new)} 处，该一样：{'、'.join(diff)}")
    return "；".join(why) or None

# ---------- 立契约、测试、两条带路径的命令 ----------

def c1(code):
    text = (code / ".github/workflows/checks.yml").read_text()
    for job in re.split(r"(?m)^  (?=[\w-]+:[ \t]*$)", text.partition("\njobs:\n")[2]):
        if re.search(r"""(?m)^    name:[ \t]*["']?脚本["']?[ \t]*(#.*)?$""", job):
            m = re.search(r"(?m)^    timeout-minutes:[ \t]*(\d+)", job)
            return None if m and int(m[1]) >= 25 else f"timeout-minutes 是 {m[1] if m else '没写整数'}，该至少 25"
    return "没有名字叫「脚本」的那一格"

def c6(code):
    d = TMP / "c6"; home, far, repo = d / "home", d / "far", d / "repo"
    for root, name in ((home, "data/checks/t/one.sh"), (home, "data/checks/t/linked.sh"), (far, "verify.sh"), (far, "checks/far.sh"), (far, "logs/run.log"), (repo, "a.sh")):
        put(root, name, "true\n")
    run(["git", "init", "-q", "-b", "main", repo], must=True)
    os.symlink(far / "checks/far.sh", repo / "chk.sh"); os.symlink(home / "data/checks/t/linked.sh", repo / "near.sh")
    run(["git", "-C", repo, "add", "-A"], must=True); run(["git", "-C", repo, "commit", "-qm", "x"], must=True)
    env = {**ENV, "MAXWELL_HOME": str(home)}

    def new(check, *extra):
        """在家目录里立一份契约。回 (退出码, 输出, 记了内容的仓库外文件)。"""
        new.n += 1; name = f"t{new.n:02d}"
        rc, out = run([PY, "-B", code / "skills/action/scripts/loop.py", "new", name, "--repo", repo, "--base", "HEAD", "--goal", "试", "--out", "别的不动", "--check", check, *extra], cwd=home, env=env)
        if "Traceback" in out: raise Broken(f"loop.py 出错：{tail(out)}")
        f = home / "data/loops" / name / "contract.json"
        return rc, out, json.loads(f.read_text())["outside"] if f.exists() else {}
    new.n = 0
    why = []

    rc, out, outer = new(f"for f in {home}/data/checks/t/*.sh; do bash $f; done", "--open", ".")
    said = any("data/checks/t" in x and ("没记内容" in x or rc) for x in out.splitlines())
    if not (said or any("data/checks/t/" in p for p in outer)): why.append("在家目录里加 --open .，清单所指的仓库外文件既没记内容、没停、也没打出来")
    rc, out, outer = new("bash near.sh", "--open", ".")
    if not (rc and "linked.sh" in out or any(p.endswith("linked.sh") for p in outer)): why.append("软链指到家目录底下，只写相对的 --open . 就放过了，该停下问")

    written = f"bash {far}/verify.sh > {far}/logs/run.log"
    for label, check, flag, at in (("写出去的日志", written, "--open", "logs"), ("写出去的日志", written, "--protect", "logs"), ("软链", "bash chk.sh", "--protect", "checks"), ("软链", "bash chk.sh", "--open", "checks")):
        rc, out, outer = new(check, flag, f"{far}/{at}")
        if rc: why.append(f"{label}的目录写进 {flag} 还是被拦，该算表过态")
        elif flag == "--open" and any(p.startswith(f"{far}/{at}/") for p in outer): why.append(f"{label}的目录 --open 了，里面的文件还记了内容")

    for label, check in (("写出去的日志", written), ("软链", "bash chk.sh")):
        if not new(check)[0]: why.append(f"对照：{label}什么都没表态该停下，却立成了")
    for check in ("command -v python3 >/dev/null && bash a.sh | tee run.log", "command -v node >/dev/null 2>&1 || exit 1; bash a.sh | tail -1"):
        rc, out, _ = new(check)
        if rc: why.append(f"`command -v {check.split()[2]} …` 后面接管道被拦了，该立得了")
    for check in ("cat a.sh | command bash", "command -v bash >/dev/null; cat a.sh | bash"):
        rc, out, _ = new(check)
        if not (rc and "| bash" in out): why.append(f"对照：`{check}` 是把文件喂给解释器，该停下，却没停")
    rc, out, outer = new(f"bash {far}/checks/far.sh", "--open", f"{far}/checks")  # 验收脚本自己：只开它所在的目录，照样护着
    if rc or f"{far}/checks/far.sh" not in {os.path.normpath(p) for p in outer}: why.append("对照：命令里直接点名的脚本，把它所在的目录写进 --open 就不记内容了，worker 改得动它")
    return "；".join(why) or None

FAST = {"test_brief_names.py": "BriefNames.test_清单里的项目名一个不漏", "test_fidelity.py": "Guard.test_扫描版没法只重跑几页", "test_off_old_repo.py": "Scores.test_问答打分读的地方跟kb一样",
        "test_papers.py": "About.test_withdrawn_says_why", "test_patrol.py": "Judge.test_合进基线才算合", "test_scripts.py": "Kb.test_中文切成相邻两字",
        "test_small_fixes.py": "Unread.test_超长键的写法认得出", "test_sync.py": "Corpus.test_没有名单就停"}  # 改了名或新增的文件，跑它的第一个用例

def c8(code):
    def one(f):
        cases = [f"{c.name}.{n.name}" for c in ast.parse(f.read_text()).body if isinstance(c, ast.ClassDef) for n in c.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
        case = FAST.get(f.name) if FAST.get(f.name) in cases else cases[0]
        box = TMP / "c8" / f.stem; box.mkdir(parents=True)
        rc, out = run([PY, "-I", "-B", f, case], env={**ENV, "TMPDIR": str(box)})
        if rc or "Ran 1 test" not in out: return f"{f.name} {case} 没跑过：{tail(out)}"
        left = [p.name for p in box.iterdir() if not p.name.startswith("xcrun_db")]  # 系统自带工具的缓存不算
        if left: return f"{f.name} 留下 {'、'.join(left[:3])}"
    with cf.ThreadPoolExecutor(4) as ex:
        got = [x for x in ex.map(one, sorted((code / "skills/_evals").glob("test_*.py"))) if x]
    if got: return "；".join(got) + "；TMPDIR 跑完该是空的"

def c9(code):
    d = TMP / "c9"; home, empty, own = d / "home", d / "empty", d / "own"
    empty.mkdir(parents=True)
    for root, label, n in ((home, "家里", 2), (own, "当前目录", 3)):
        put(root, "data/drafts/x.md", f"{label}这份记了 4217 件事。\n")
        pages = [f"page {i} of a made up paper" for i in range(1, n + 1)]
        put(root, "data/staging/paper/source.pdf", "%PDF-made-up"); put(root, "data/staging/paper/doc.md", "\n\n".join(pages) + "\n")
        put(root, "data/staging/paper/source.txt", "\f".join(pages) + "\f")  # 比 pdf 新，不会真去抽字
    env = {**ENV, "MAXWELL_HOME": str(home)}
    kb = code / "skills/perception/scripts/kb.py"
    run([PY, "-B", kb, "index"], env=env, must=True)
    why = []
    for cwd, where, label, n in ((empty, "当前目录没有这个文件时", "家里", 2), (own, "当前目录有这个文件时", "当前目录", 3)):
        for cmd, says, args in (("kb.py cite", f"{label}这份", [kb, "cite", "data/drafts/x.md"]), ("pdfcheck.py", f"paper：{n} 页", [code / "skills/internalization/scripts/pdfcheck.py", "data/staging/paper"])):
            rc, out = run([PY, "-B", *args], cwd=cwd, env=env)
            if rc or says not in out: why.append(f"{where} {cmd} 该读{label}那份，实际退出 {rc}：{tail(out)[-90:]}")
    return "；".join(why) or None

CHECKS = {1: ("「脚本」那格的上限", c1), 2: ("「看过」连分支一起记", c2), 3: ("整段历史的旧命中不丢", c3), 4: ("换了规则旧记录作废", c4), 5: ("嵌套深的 YAML", c5),
          6: ("立契约的三条", c6), 7: ("推送读文件不逐个起进程", c7), 8: ("测试不留临时家目录", c8), 9: ("带路径的命令在别处能跑", c9)}

def main():
    wanted = [int(x) for x in sys.argv[1:]] or list(CHECKS)
    if set(wanted) - set(CHECKS): sys.exit(f"编号是 1 到 {len(CHECKS)}")
    for n in ("u", "t"): (TMP / n).mkdir()
    script(TMP / "nobin/gh", "#!/bin/sh\nexit 1\n")  # 万一哪个脚本去调 gh，碰到的是假的
    put(TMP, "gitconfig", "[user]\n\tname = check\n\temail = check@example.invalid\n[init]\n\tdefaultBranch = main\n")
    rc, top = run(["git", "-C", os.getcwd(), "rev-parse", "--show-toplevel"], env=dict(os.environ))
    if rc or run(["git", "-C", top.strip(), "cat-file", "-e", f"{BASE}^{{commit}}"], env=dict(os.environ))[0]:
        sys.exit(f"要在 maxwell 的工作目录里跑，且取得到对照提交 {BASE[:9]}")
    top = top.strip(); code = export(top, "HEAD", "head", "skills", ".github", ".gitignore", "README.md", "SOUL.md", "MEMORY.md", "LICENSE")

    def one(n):
        name, check = CHECKS[n]
        try: why = check(code, top) if n == 5 else check(code)
        except Broken as e: why = str(e)
        except Exception as e: why = f"验收脚本出错 {type(e).__name__}: {e}"
        return f"{n} {name}：" + ("没过：" + " ".join(why.split("\n")) if why else "过"), bool(why)

    bad = False
    with cf.ThreadPoolExecutor(len(wanted)) as ex:
        for line, failed in ex.map(one, wanted):
            print(line, flush=True); bad |= failed
    return 1 if bad else 0

if __name__ == "__main__":
    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP): signal.signal(sig, interrupted)
    try: sys.exit(main())
    finally: cleanup()
