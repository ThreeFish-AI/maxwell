#!/usr/bin/env python3
"""五系部提效的验收，照 data/drafts/faculty-flow/design.md「清单」的 20 条。在 maxwell 的任意 worktree 里跑，只验已提交的 HEAD。

  python3 -B check.py [编号 …]     不带编号全跑，每条一行。全过退出 0，有没过的退出 1，脚本或环境自己出错退出 2

HEAD 导出到临时目录里跑，仓库、家目录、orca 和 gh 都是现编的。真家目录只读 data/loops 里的契约和账本，拷出来再用。
被验的程序跑在 sandbox-exec 里：连不了网，写不进 /Users。跑完全删。
"""
import atexit, concurrent.futures as cf, datetime as dt, json, os, pathlib, re, shutil, signal, subprocess, sys, tempfile, threading, time, traceback

HOME, PY, START = pathlib.Path(__file__).resolve().parents[3], sys.executable, time.time()
LOOP, KB, ASK = "skills/action/scripts/loop.py", "skills/perception/scripts/kb.py", "skills/action/scripts/ask.py"
PAGES = ("skills", "docs/concepts", "SOUL.md", "README.md", ".claude/agents")
GATE = "1131f62"  # 切 faculty-flow 时 PR #42 的头，两个远端分支都认不出 #42 时才用
TMP = pathlib.Path(tempfile.mkdtemp(prefix="flow-check-")).resolve(); NEW, OLD = TMP / "head", TMP / "gate"
SLOTS, LIVE = threading.BoundedSemaphore(8), set()
PATH = [str(pathlib.Path(PY).parent), *(p for p in os.environ.get("PATH", "").split(os.pathsep) if p and "Orca" not in p)]
ENV = {"LANG": "en_US.UTF-8", "TZ": "Asia/Shanghai", "GIT_CONFIG_GLOBAL": f"{TMP}/gitconfig", "GIT_CONFIG_NOSYSTEM": "1", "GIT_ALLOW_PROTOCOL": "file", "GIT_TERMINAL_PROMPT": "0", "PATH": os.pathsep.join(PATH), "TMPDIR": f"{TMP}/t"}
GUARD = ["sandbox-exec", "-p", f'(version 1)(allow default)(deny network*)(deny file-write* (subpath "/Users"))(allow file-write* (subpath "{TMP}"))']


class Broken(Exception): """验收脚本或这台机器的毛病。这一条算没验成。"""
class Faulty(Exception): """被验的那一版跑不起来，或者回的不对。这一条算没过。"""


# ---------- 跑命令 ----------

def run(*cmd, cwd=None, env=ENV, timeout=60, must=False):
    """跑一条命令，回 (退出码, stdout 和 stderr 合起来的字)。到点整组杀掉。"""
    with SLOTS:
        p = subprocess.Popen([*map(str, cmd)], cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True); LIVE.add(p)
        try: out = p.communicate(timeout=timeout)[0].decode(errors="replace")
        except subprocess.TimeoutExpired: kill(p); raise (Broken if must else Faulty)(f"{timeout} 秒没跑完：{' '.join(pathlib.Path(str(c)).name for c in cmd[-8:])[:160]}")
        finally: LIVE.discard(p); kill(p)
    if must and p.returncode: raise Broken(f"铺场景时 {' '.join(map(str, cmd[:6]))} 没走通：{tail(out)}")
    return p.returncode, out


def kill(p, sig=signal.SIGKILL):
    try: os.killpg(p.pid, sig)
    except OSError: pass


def tail(text, n=3):
    """最后几行，unittest 自己打的那些和固定的提醒不算。"""
    rows = [x.strip() for x in text.strip().splitlines() if x.strip()]; own = [x for x in rows if not re.match(r"[.\-=]+$|OK$|Ran \d+ test|跑在 |提醒：", x)]; return cut(" / ".join((own or rows)[-n:]), 300)


def cut(text, n=140): text = " ".join(str(text).split()); return text if len(text) <= n else text[:n] + "…"
def put(f, body): f.parent.mkdir(parents=True, exist_ok=True); f.write_text(body); return f
def git(at, *a): return run("git", "-C", at, *a, must=True)[1].strip()


def commit(at, files, gone=()):
    for n in gone: (at / n).unlink()
    for n, body in files.items(): put(at / n, body)
    git(at, "add", "-A"); git(at, "commit", "-q", "--allow-empty", "-m", "x")


def tried(bad, *jobs):
    """一起做，每件回没过的那句（一句或几句），没有就不回。被验的那版跑不起来也算没过，同一句只记一遍。"""
    def one(job):
        try: got = job() or []
        except Faulty as e: got = str(e)
        return [got] if isinstance(got, str) else got
    with cf.ThreadPoolExecutor(len(jobs)) as ex:
        for f in [ex.submit(one, j) for j in jobs]: bad += [x for x in f.result() if x not in bad]


class Head:
    """被验的 HEAD 和 PR #42 的版本，各导出一份。"""
    def __init__(self):
        self.ask = lambda *a: subprocess.run(["git", "-c", "core.fsmonitor=false", "--no-optional-locks", *a], capture_output=True)
        self.show = lambda path, rev: self.ask("show", f"{rev}:{path}").stdout
        self.head = self.ask("rev-parse", "HEAD").stdout.decode().strip()
        if not self.show(LOOP, "HEAD"): raise Broken(f"HEAD 里没有 {LOOP}，要在 maxwell 的 worktree 里跑")
        self.gate = next((sha for ref in ("origin/main", "origin/reviewer-gate") if (sha := self.ask("merge-base", "HEAD", ref).stdout.decode().strip()) and b"--unchecked" in self.show(LOOP, sha)), GATE)
        if b"--unchecked" not in self.show(LOOP, self.gate): raise Broken("找不到 PR #42 的版本：origin/main、origin/reviewer-gate 和本机都没有")
        self.export(self.head, NEW, PAGES); self.export(self.gate, OLD, ("skills",))

    def export(self, rev, to, names):
        to.mkdir(); top = self.ask("rev-parse", "--show-toplevel").stdout.decode().strip()
        p = subprocess.Popen(["git", "-C", top, "archive", rev, *(n for n in names if self.show(n, rev))], stdout=subprocess.PIPE); t = subprocess.run(["tar", "-x", "-C", to], stdin=p.stdout, capture_output=True); p.stdout.close()
        if p.wait() or t.returncode: raise Broken(f"导出 {rev[:9]} 没走通")


# ---------- 场景：临时仓库、临时家目录、假的 orca 和 gh ----------

FAKE = '''#!{py}
import json, re, subprocess, sys
a = sys.argv[1:]; files = {{k: sys.stdin.read() if v == "-" else open(v).read() for k, v in zip(a, a[1:]) if k.endswith("-file")}}
with open({log!r}, "a") as h: h.write(json.dumps([{name!r}, a, files]) + "\\n")
if {name!r} == "orca": print("好了"); sys.exit()
opt, rest, it = {{}}, [], iter(a)
for x in it:
    if x.startswith("-"): k, _, v = x.partition("="); opt[k] = v or (next(it, "") if k in ("--json", "--jq", "-q", "-R", "--repo", "-t", "--template") else "")
    else: rest.append(x)
n = re.search(r"([0-9]+)/?$", rest[2] if len(rest) > 2 else ""); d = json.load(open({data!r})).get(n[1]) if n and rest[:2] == ["pr", "view"] else None
if not d: sys.exit("no pull requests found")
got = {{k: d.get(k) for k in opt["--json"].split(",")}} if opt.get("--json") else d; q = opt.get("--jq") or opt.get("-q")
if q: sys.exit(subprocess.run(["/usr/bin/jq", "-r", q], input=json.dumps(got), text=True).returncode)
print(json.dumps(got) if "--json" in opt else "".join(f"{{k}}:\\t{{v}}\\n" for k, v in got.items()))
'''


# 几条互不相干的命令在一个进程里挨个跑，跟单独敲一样走脚本的命令行。起一个新进程这台机器要扫半秒，能合就合
BATCH = '''import contextlib, io, json, os, runpy, sys, traceback
script, jobs, to = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3]; sys.path.insert(0, os.path.dirname(script)); got = []
for args in jobs:
    out, code, sys.argv = io.StringIO(), 0, [script, *args]
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try: runpy.run_path(script, run_name="__main__")
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else int(e.code is not None)
            if isinstance(e.code, str): print(e.code)
        except Exception: traceback.print_exc(); code = 1
    got.append([code, out.getvalue()])
json.dump(got, open(to, "w"))
'''


class Bot:
    """一份临时家目录，带着它从命令行跑脚本。home 是 MAXWELL_HOME，u 是 HOME，t 是 TMPDIR。默认站在 at，不在任何工作区里。"""
    def __init__(self, at, like=None):
        self.at, self.home, self.digest, self.log = at, at / "home", dict(like.digest) if like else {}, at / "calls"
        if like: shutil.copytree(like.home, self.home, symlinks=True)
        else: put(self.home / ".claude/settings.json", "{}"); put(self.home / "skills/demo/SKILL.md", "x")
        for d in ("u", "t"): (at / d).mkdir(parents=True, exist_ok=True)
        for n in ("orca", "gh"): put(at / "bin" / n, FAKE.format(py=PY, name=n, log=str(self.log), data=f"{at}/gh.json")).chmod(0o755)
        self.env = ENV | {"PATH": os.pathsep.join([f"{at}/bin", *PATH]), "ORCA_CLI_COMMAND": f"{at}/bin/orca", "MAXWELL_HOME": str(self.home), "HOME": f"{at}/u", "TMPDIR": f"{at}/t"}

    def call(self, script, *args, code=NEW, cwd=None):
        if not (code / script).is_file(): raise Faulty(f"还没有 {script}")
        rc, out = run(*GUARD, PY, "-B", code / script, *args, env=self.env, cwd=cwd or self.at)
        if m := re.search(r"invalid choice: '([\w-]+)'|unrecognized arguments: (--[\w-]+)", out) if rc == 2 else None: raise Faulty(f"{pathlib.Path(script).name} 还不认 {m[1] or f'{args[0]} {m[2]}'}")
        if f'File "{code / script}"' in out: raise Faulty(f"{pathlib.Path(script).name} {args[0]} 自己崩了：{tail(out)}")
        return rc, out

    def loop(self, *args, **k): return self.call(LOOP, *args, **k)

    def batch(self, script, jobs, code=NEW, cwd=None):
        """一批命令，挨个回 (退出码, 打出来的字)。"""
        at = self.at / f"batch-{time.time_ns()}"; put(at / "run.py", BATCH); put(at / "jobs", json.dumps([[*map(str, j)] for j in jobs])); rc, out = run(*GUARD, PY, "-B", at / "run.py", code / script, at / "jobs", at / "got", env=self.env, cwd=cwd or self.at, timeout=90)
        if not (at / "got").is_file(): raise Faulty(f"{pathlib.Path(script).name} {jobs[0][0]} 没跑起来：{tail(out)}")
        return json.loads((at / "got").read_text())

    def terms(self, s, check, *more, name="task"): return ("new", name, "--repo", s.repo, "--base", "main", "--goal", "改好", "--out", "别的", "--check", check, *more)

    def new(self, s, check, *more, name="task", code=NEW):
        rc, out = self.loop(*self.terms(s, check, *more, name=name), code=code); m = re.search(r"契约指纹\D{0,3}?([0-9a-f]{12})", out)
        if rc or not m: raise Faulty(f"new 没立成：{tail(out)}")
        self.digest[name] = m[1]; return out

    def raw(self, name="task"): f = self.home / "data/loops" / name / "ledger.jsonl"; return f.read_text() if f.exists() else ""

    def judge(self, wt, *more, name="task", digest=None, **k):
        """回 (退出码, 打出来的字, 账本里新记的那一行)。"""
        was = self.raw(name); rc, out = self.loop("judge", name, "--worktree", wt, "--digest", self.digest[name] if digest is None else digest, *more, **k); return rc, out, self.added(was, name)

    def added(self, was, name="task"): more = self.raw(name)[len(was):].strip(); return json.loads(more.split("\n")[-1]) if more else {}

    def review(self, n, *more, findings=(), file=None, name="task", code=NEW):
        """交一份评审，回 (退出码, 打出来的字, 账本里新记的那一行)。"""
        body = {"goal_met": not any(f["level"] == "必改" for f in findings), "score": 90, "findings": list(findings), "evidence": "check.log 第 1 行", "lesson": "先看 app.py"}
        f, was = put(self.at / name / (file or f"review-{n}.json"), json.dumps(body, ensure_ascii=False)), self.raw(name)
        rc, out = self.loop("review", name, "--file", f, "--unchecked", "Codex 评的，本机没有记录", *more, code=code); return rc, out, self.added(was, name)

    def next(self, name="task", code=NEW):
        out = self.loop("next", name, code=code)[1]; m = re.search(r"(?m)^(达标|继续|停)[：:]", out)
        if not m: raise Faulty(f"next 没给结论：{tail(out)}")
        return m[1], out

    def calls(self): return [json.loads(x) for x in self.log.read_text().splitlines()] if self.log.exists() else []


MUST = {"level": "必改", "where": "app.py:1", "what": "连按两次回车会提交两遍", "proof": "跑出来的", "evidence": "打出 2", "same": "无"}
BAD, GOOD = 'def f():\n    return "坏的"\n', 'def f():\n    return "好的"\n'  # 一样长：旧代码换回去时，时间、大小都对得上的 pyc 会冒充
OLDCHECK = "bash scripts/check.sh"


class Stage:
    """一个临时仓库：main 是基线，app.py 是坏的；wt 是从它切出来的 worktree。scripts/check.sh 每跑一次记一行，有 hold 就等到有 go。"""
    def __init__(self, name, files={}):
        self.at = TMP / name; self.repo = self.at / "repo"; self.repo.mkdir(parents=True); git(self.repo, "init", "-q"); a = self.at
        commit(self.repo, {"app.py": BAD, ".gitignore": "dep/\n__pycache__/\n.temp/\n", "tests/test_old.py": "x = 1\n", "scripts/check.sh": f"echo run >> {a}/ran\nif [ -e {a}/hold ]; then for i in $(seq 400); do [ -e {a}/go ] && break; sleep 0.1; done; fi\ngrep -q 好的 app.py\n", **files})
        self.wt = self.fork("wt")

    def fork(self, name, at=None): at = at or self.at / name; git(self.repo, "worktree", "add", "-q", "-b", name, at, "main"); return at
    def ran(self): f = self.at / "ran"; return len(f.read_text().split()) if f.exists() else 0


class Live:
    """放在后台的 judge，输出写进文件。"""
    def __init__(self, b, wt, *more):
        self.out = b.at / f"live-{time.time_ns()}"
        with self.out.open("wb") as h: self.p = subprocess.Popen([*map(str, (*GUARD, PY, "-B", NEW / LOOP, "judge", "task", "--worktree", wt, "--digest", b.digest["task"], *more))], cwd=b.at, env=b.env, stdin=subprocess.DEVNULL, stdout=h, stderr=subprocess.STDOUT, start_new_session=True)
        LIVE.add(self.p)

    def until(self, ok, limit=25):
        end = time.time() + limit
        while time.time() < end and self.p.poll() is None:
            if ok(): return True
            time.sleep(.05)
        return bool(ok())

    def said(self): return self.out.read_text(errors="replace")

    def done(self, limit=30):
        try: rc = self.p.wait(limit)
        except subprocess.TimeoutExpired: kill(self.p); self.p.wait(); rc = None
        LIVE.discard(self.p); kill(self.p); return rc, self.said()


# ---------- 带 --tests 的活 ----------

CASES = ("空着点提交 | 报错，不提交", "连按两次回车 | 只提交一遍", "名字里带引号 | 原样存下")
SIDE = ("--tests", "tests/test_new.py", *(x for c in CASES for x in ("--case", c)))
CHECK, NOTES, SAID = "python3 -m unittest tests.test_new", "# 清单 1\n# 清单 2\n# 清单 3", "旧代码上没做到"
RED = f'    def test_a(self): self.assertEqual(app.f(), "好的", "{SAID}")'


def scene(name, notes=NOTES, body=RED, more=(), files={"app.py": GOOD}, gone=(), base={}, tests=SIDE[1]):
    """立了契约，worker 把测试和改动提交了，还没判过。测试每跑一次往 log 记一行：在哪个目录、那里有什么。"""
    s = Stage(name, base); b, s.log = Bot(s.at / "bot"), s.at / "log"; b.new(s, CHECK, "--tests", tests, *SIDE[2:], *more)
    commit(s.wt, {"tests/test_new.py": f'''import json, os, pathlib, sys, time, unittest
sys.path.insert(0, os.getcwd())
seen = {{str(p): p.read_text() for p in sorted(pathlib.Path(".").rglob("*")) if p.is_file() and not {{".git", "__pycache__"}} & {{*p.parts}}}}
with open({str(s.log)!r}, "a") as h: h.write(json.dumps([os.getcwd(), seen]) + "\\n")
print("跑在", os.getcwd(), flush=True)
AWAY = os.getcwd() != {str(s.wt)!r}
import app
{notes}
class New(unittest.TestCase):
{body}
''', **files}, gone); return s, b


def away(s): return [x for x in map(json.loads, s.log.read_text().splitlines()) if x[0] != str(s.wt)] if s.log.exists() else []
def wanted(rc, out, want, say): return [] if rc == want else [f"{say}，judge 该退出 {want}，退出了 {rc}：{tail(out)}"]


def c1(H, bad, notes):
    named = lambda n, out: re.search(rf"(?:清单|缺|少|漏|没写|没有|找不到)\D{{0,8}}{n}(?!\d)|第\s*{n}\s*条|{CASES[n - 1].split(' ')[0]}", out)
    def lost(name, text, n, say):
        s, b = scene(f"c1/{name}", text, files={"app.py": GOOD, "notes.md": f"清单 {n}\n"})  # 写在别的文件里的不算测试
        rc, out, row = b.judge(s.wt); got = wanted(rc, out, 1, say)
        if not got and not named(n, out): got.append(f"{say}，没点名第 {n} 条：{tail(out, 5)}")
        return got
    def forms():
        s, b = scene("c1/forms", "# 清单 3：名字里带引号", '    def test_清单1_空着(self): self.assertEqual(app.f(), "好的")\n    def test_清单_1_空着(self): self.assertTrue(app)\n    def test_b(self):\n        """清单 2：连按两次。"""\n        self.assertTrue(app)', tests="tests/test_n*.py")
        return wanted(*b.judge(s.wt)[:2], 0, "三条分别写在测试名、docstring、注释里，--tests 写的通配")
    tried(bad, lambda: lost("two", "# 清单 1\n# 清单 2", 3, "只写了清单 1、清单 2"), lambda: lost("twelve", "# 清单 12\n# 清单 2\n# 清单 3", 1, "写了清单 12、2、3"), forms)


def c2(H, bad, notes):
    s, b = scene("c2", body="    def test_a(self): self.assertTrue(callable(app.f))"); rc, out, row = b.judge(s.wt); bad += wanted(rc, out, 1, "新测试在旧代码上也绿")
    if not bad and not re.search(r"没测到|旧代码\S{0,6}也?是?(?:绿|能?通过)", out): bad.append(f"没说「没测到要改的东西」：{tail(out, 5)}")
    if not bad and b.next()[0] == "达标": bad.append("judge 没过，next 说达标")


def c3(H, bad, notes):
    s, b = scene("c3"); rc, out, row = b.judge(s.wt); bad += wanted(rc, out, 0, "新代码绿、旧代码红")
    if bad: return
    if len(away(s)) < 2: bad.append(f"该在干净目录里跑两次，只跑了 {len(away(s))} 次")
    logs = "\n".join(f.read_text(errors="replace") for f in (b.home / "data/loops/task/round-01").rglob("*") if f.is_file() and f.suffix != ".patch")
    if SAID not in logs or sum(logs.count(f"跑在 {d}") for d in {x[0] for x in away(s)}) < 2: bad.append("round-01/ 里找不到干净目录那两次的输出")
    if (v := b.next())[0] != "继续" or "评" not in v[1]: bad.append(f"还没评审，next 该说还差评审，说的是：{cut(v[1])}")
    rc, out, row = b.review(1)
    if row.get("result") != "已评": bad.append(f"干净的评审没记成「已评」：{tail(out)}")
    elif (v := b.next())[0] != "达标": bad.append(f"评审干净了，没单独判过基线，next 该说达标，说的是：{cut(v[1])}")


def c4(H, bad, notes):
    body = "\n".join(f"{i}\n" for i in range(20)); base = {"del.txt": "要删的\n", "old name.txt": body, "docs/keep.txt": "不动的\n"}
    s, b = scene("c4", base=base, files={"app.py": GOOD, "add.txt": "新的\n", "docs/新加 的.txt": "新的\n", "docs/new name.txt": body}, gone=("del.txt", "old name.txt"),
                 body=f'    def test_a(self): self.assertEqual((app.f(), *(os.path.exists(p) for p in ("add.txt", "docs/新加 的.txt", "docs/new name.txt", "del.txt", "old name.txt"))), ("好的", True, True, True, False, False), "{SAID}")')
    rc, out, row = b.judge(s.wt); bad += wanted(rc, out, 0, "改动里有新加、删掉、改名的文件"); runs = away(s)
    if len(runs) < 2: bad.append(f"该在干净目录里跑两次，只跑了 {len(runs)} 次"); return
    was = {n: git(s.repo, "show", f"main:{n}") for n in git(s.repo, "-c", "core.quotepath=off", "ls-tree", "-r", "--name-only", "main").split("\n")}; now = {k: v.strip() for k, v in runs[-1][1].items() if k != "tests/test_new.py"}
    if more := sorted(now.keys() - was.keys()): bad.append(f"换回旧代码那次，这些新文件还在：{'、'.join(more)}")
    if less := sorted(was.keys() - now.keys()): bad.append(f"换回旧代码那次，这些旧文件没回来：{'、'.join(less)}")
    if diff := sorted(k for k in was.keys() & now.keys() if was[k] != now[k]): bad.append(f"换回旧代码那次，这些内容不是旧的：{'、'.join(diff)}")
    if "tests/test_new.py" not in runs[-1][1]: bad.append("换回旧代码时把新测试也换掉了")


def c5(H, bad, notes):
    body = f'    def test_a(self): self.assertTrue(os.path.exists("dep/ok"), "少了 dep"); self.assertEqual(app.f(), "好的", "{SAID}")'
    def go(name, say, want, *more):
        s, b = scene(f"c5/{name}", body=body, more=more); put(s.wt / "dep/ok", "ok"); rc, out, row = b.judge(s.wt); got = wanted(rc, out, want, say)
        if want and not got:
            if not re.search(r"干净|环境|--setup", out): got.append(f"{say}，没说是干净目录跑不起来：{tail(out, 5)}")
            if re.search(r"没测到要改|旧代码\S{0,6}(?:绿|通过)", out): got.append(f"{say}，说成了没测到要改的东西：{tail(out, 5)}")
            if b.next()[0] == "达标": got.append(f"{say}，next 说达标")
        return got
    tried(bad, lambda: go("none", "干净目录里缺依赖、没给 --setup", 1), lambda: go("setup", "给了 --setup 把依赖装上", 0, "--setup", "mkdir -p dep && echo ok > dep/ok"), lambda: go("broken", "--setup 自己没走通", 1, "--setup", "echo oops; exit 7"))


def c6(H, bad, notes):
    slow = f'    def test_a(self):\n        if AWAY: time.sleep(50)\n        self.assertEqual(app.f(), "好的", "{SAID}")'
    def go(name, say, body, how):
        s, b = scene(f"c6/{name}", body=body); listed = lambda: {x[9:] for x in git(s.repo, "worktree", "list", "--porcelain").splitlines() if x.startswith("worktree ")}; trees, temps = listed(), lambda: {x.name for x in (b.at / "t").iterdir() if not x.name.startswith("xcrun")}; was = temps(); got = how(s, b) or []
        if not got and not away(s): return f"{say}：干净目录里一次都没跑过"
        time.sleep(.3)
        if more := sorted(listed() - trees): got.append(f"{say}，git worktree list 多出来：{'、'.join(more)}")
        if left := sorted({x[0] for x in away(s) if os.path.exists(x[0])} | {f"$TMPDIR/{x}" for x in temps() - was}): got.append(f"{say}，临时目录还在：{'、'.join(left)}")
        return got
    def stop(s, b):
        j = Live(b, s.wt)
        if not j.until(lambda: away(s), 40): return [f"等不到干净目录里那次开跑：{tail(j.done()[1])}"]
        kill(j.p, signal.SIGINT); rc, out = j.done(20)
        if rc is None: return ["按了 Ctrl-C，20 秒还没退出"]
        if rc == 0: return ["按了 Ctrl-C，judge 还说通过"]
    def late(s, b): rc, out, _ = b.judge(s.wt, "--timeout", "6"); return ["干净目录里超时了，judge 还说通过"] if rc == 0 else []
    tried(bad, lambda: go("end", "正常结束", RED, lambda s, b: wanted(*b.judge(s.wt)[:2], 0, "正常结束")), lambda: go("late", "验收超时", slow, late), lambda: go("stop", "中途 Ctrl-C", slow, stop))


# ---------- 老账本 ----------

def c7(H, bad, notes):
    b, names, fresh, odd = Bot(TMP / "c7/bot"), [], [], []; store = []
    for d in sorted((HOME / "data/loops").iterdir()):
        if not (d / "contract.json").is_file(): continue
        c, rows = json.loads((d / "contract.json").read_text()), (d / "ledger.jsonl").read_text() if (d / "ledger.jsonl").is_file() else ""
        if any(v and re.search("test|case|setup", k) for k, v in c.items()) or "没验成" in rows: fresh.append(d.name); continue  # 新版才有的东西，旧版判不了
        for n in ("contract.json", "ledger.jsonl", "ledger.jsonl.mark"):
            if (d / n).is_file(): (b.home / "data/loops" / d.name).mkdir(parents=True, exist_ok=True); shutil.copy2(d / n, b.home / "data/loops" / d.name / n)
        names.append(d.name); store += [x for x in {c.get("repo")} if x and os.path.isdir(x)]
    if not names: raise Broken(f"{HOME}/data/loops 里一份契约都没有")
    objects = [o for r in dict.fromkeys(store) if (o := subprocess.run(["git", "-C", r, "rev-parse", "--path-format=absolute", "--git-path", "objects"], capture_output=True, text=True).stdout.strip())]
    (TMP / "c7/objects").mkdir(); b.env |= {"GIT_OBJECT_DIRECTORY": f"{TMP}/c7/objects", "GIT_ALTERNATE_OBJECT_DIRECTORIES": os.pathsep.join(objects)}  # 说达标前会到真工作区算一遍内容：写出来的对象落在临时目录
    def said(x, names, code): return [(m[1], m[2]) if (m := re.search(r"(?m)^(达标|继续|停)[：:](.*)", out)) else ("报错", tail(out)) for _, out in x.batch(LOOP, [("next", n) for n in names], code)]
    count = {}
    def same(say, old, new, want=None):
        (v, was), (w, now) = old, new; count[v] = count.get(v, 0) + 1
        if v != w: return f"{say}：#42 的版本说「{v}」（{cut(was, 60)}），这一版说「{w}」（{cut(now, 60)}）"
        if want and w != want: return f"{say}：该说「{want}」，新旧都说「{w}」（{cut(now, 80)}）"
        if was != now: odd.append(say)
    def made(name, red):
        """现编一件没给 --tests 的：旧版立、旧版判基线，新版判改动、旧版记评审。"""
        s = Stage(f"c7/{name}"); x = Bot(s.at / "bot"); x.new(s, OLDCHECK, code=OLD)
        if red: x.judge(s.wt, code=OLD)
        commit(s.wt, {"app.py": GOOD}); had = s.ran(); rc, out, row = x.judge(s.wt)
        if got := wanted(rc, out, 0, "没给 --tests 的，改好了"): return got
        if s.ran() - had != 1: return f"没给 --tests 的，验收命令该跑 1 次，跑了 {s.ran() - had} 次"
        x.review(1, code=OLD); return same(f"现编的、{'判过' if red else '没判过'}基线", *said(x, ["task"], OLD), *said(x, ["task"], NEW), "达标" if red else "停")
    def books():
        with cf.ThreadPoolExecutor(2) as ex: old, new = ex.map(lambda code: said(b, names, code), (OLD, NEW))
        got = [x for n, o, w in zip(names, old, new) if (x := same(f"老账本 {n}", o, w))]; return got[:5] + [f"还有 {len(got) - 5} 份老账本也不一样"] * (len(got) > 5)
    tried(bad, books, lambda: made("red", True), lambda: made("none", False))
    notes.append(f"{len(names)} 份老账本、2 份现编的，#42 的版本说" + "、".join(f"{k} {v}" for k, v in sorted(count.items())) + (f"；新版才有的 {len(fresh)} 份没比" if fresh else "") + (f"；结论一样、说法不同的 {len(odd)} 份：{'、'.join(odd[:4])}" if odd else ""))


# ---------- 重判和评审同时开 ----------

def c8(H, bad, notes):
    s = Stage("c8"); b = Bot(s.at / "bot"); b.new(s, OLDCHECK); commit(s.wt, {"app.py": GOOD}); b.judge(s.wt); b.review(1); commit(s.wt, {"later.txt": "第二版\n"}); n = s.ran(); put(s.at / "hold", "")
    j = Live(b, s.wt)
    try:
        if not j.until(lambda: s.ran() > n): raise Faulty(f"第 2 轮的验收命令没跑起来：{tail(j.done()[1])}")
        j.until(lambda: "diff.patch" in j.said() and "since.patch" in j.said(), 3); out = j.said()
        for name in ("diff.patch", "since.patch"):
            m = re.search(rf"[^\s：:，、「（(]*{name}", out); f = b.home / "data/loops/task/round-02" / name
            if not m: bad.append(f"验收命令还在跑，没打出 {name} 的路径（这时打出来的是「{cut(out)}」）"); continue
            f = pathlib.Path(m[0]) if m[0].startswith("/") else f
            if not f.is_file() or "第二版" not in f.read_text(): bad.append(f"验收命令还在跑，{name} 打出来了，读不到这一轮的改动")
    finally: put(s.at / "go", ""); rc, out = j.done()
    bad += wanted(rc, out, 0, "放行以后")


def c9(H, bad, notes):
    s = Stage("c9"); b = Bot(s.at / "bot"); b.new(s, OLDCHECK); b.judge(s.wt)
    for i, body in enumerate((GOOD, GOOD + "x = 2\n"), 1):
        commit(s.wt, {"app.py": body}); rc, out, row = b.judge(s.wt)
        if rc or row.get("round") != i: raise Faulty(f"第 {i} 轮没判成：{tail(out)}")
    def late():
        x = Bot(s.at / "late", b); rc, out, row = x.review(1); got = []
        if row.get("result") != "已评": return f"第 2 轮判完才记 review-1.json，没记成：{tail(out)}"
        if row.get("round") != 1: got.append(f"review-1.json 该记到第 1 轮，记到了第 {row.get('round')} 轮")
        if (v := x.next())[0] != "继续" or "评" not in v[1]: got.append(f"第 2 轮没评过，next 该说还差评审，说的是：{cut(v[1])}")
        x.review(2)
        if not got and (v := x.next())[0] != "达标": got.append(f"第 2 轮也评过了，next 该说达标，说的是：{cut(v[1])}")
        return got
    def unnamed():
        x = Bot(s.at / "unnamed", b); rc, out, row = x.review(0, file="opinion.json")
        if not rc or row: return "文件名里没有轮次、没写 --round，该拒绝，它" + ("记了账" if row else "退出 0")
        rc, out, row = x.review(0, "--round", "2", file="opinion.json")
        if row.get("round") != 2: return f"写了 --round 2，没记到第 2 轮：{tail(out)}"
    tried(bad, late, unnamed)


def c10(H, bad, notes):
    s = Stage("c10"); b = Bot(s.at / "bot"); b.new(s, OLDCHECK); commit(s.wt, {"app.py": GOOD}); put(s.at / "hold", ""); j = Live(b, s.wt)
    def refused(n, say):
        rc, out, row = b.review(n)
        if row or not rc: bad.append(f"{say}，该拒绝，它" + (f"记了账（{row.get('result')}，第 {row.get('round')} 轮）" if row else "退出 0"))
    try:
        if not j.until(lambda: s.ran()): raise Faulty(f"第 1 轮的验收命令没跑起来：{tail(j.done()[1])}")
        refused(1, "第 1 轮的验收还在跑就记 review-1.json")
    finally: put(s.at / "go", ""); rc, out = j.done()
    if bad: return
    refused(2, "只判过 1 轮就记 review-2.json"); rc, out, row = b.review(1)
    if row.get("round") != 1 or row.get("result") != "已评": bad.append(f"第 1 轮判完了，review-1.json 该收下，没收：{tail(out)}")


# ---------- loop.py 拦的几样 ----------

def refused(b, s, say, *more, name="task", **k):
    """judge 该拒绝：退出非 0，不记账，不跑验收命令。"""
    n = s.ran(); rc, out, row = b.judge(s.wt, *more, name=name, **k)
    if row: return f"{say}，该拒绝、不记账，它记了「{row.get('result')}」"
    if not rc or s.ran() != n: return f"{say}，该拒绝，它{'退出 0' if not rc else '还是跑了验收命令'}"


def c11(H, bad, notes):
    s = Stage("c11"); b = Bot(s.at / "bot"); b.new(s, OLDCHECK); commit(s.wt, {"app.py": GOOD}); d = b.digest["task"]
    for say, x in (("空指纹", ""), ("9 位的指纹", d[:9]), ("后面带空格的指纹", d + " "), ("中间带空格的指纹", d[:6] + " " + d[6:])):
        if got := refused(b, s, say, digest=x): bad.append(got)
    rc, out, row = b.judge(s.wt, digest=("0" if d[0] != "0" else "1") + d[1:])
    if rc != 3 or row.get("result") != "作废": bad.append(f"格式对但不一样的指纹该作废，退出了 {rc}，记的是「{row.get('result', '没记')}」")


def c12(H, bad, notes):
    s = Stage("c12"); b = Bot(s.at / "bot"); b.new(s, OLDCHECK); commit(s.wt, {"app.py": GOOD})
    for say, at in (("站在被判的工作区里", s.wt), ("站在它的子目录里", s.wt / "scripts")):
        if got := refused(b, s, say, cwd=at): bad.append(got)
    beside = s.at / "wt-notes"; beside.mkdir()  # 名字开头一样的别的目录，不算在里面
    for say, at in (("站在旁边的 wt-notes 里", beside), ("站在主克隆里", s.repo)): bad += wanted(*b.judge(s.wt, cwd=at)[:2], 0, say)


def c13(H, bad, notes):
    s = Stage("c13"); b = Bot(s.at / "bot"); two = s.fork("two", b.at / "u/two"); far = put(s.at / "wt-notes/check.sh", "true\n")
    no = (("写了主克隆的路径", f"bash {s.repo}/scripts/check.sh"), ("写了工作区的路径", f"cd {s.wt} && {OLDCHECK}"), ("写了另一个工作区的路径", f"bash {two}/scripts/check.sh"),
          ("路径带双引号", f'cd "{s.wt}" && {OLDCHECK}'), ("路径带单引号", f"bash '{two}/scripts/check.sh'"), ("路径用 ~ 开头", "bash ~/two/scripts/check.sh"))
    yes = (("相对路径", OLDCHECK), ("仓库外的脚本，目录名开头跟工作区一样", f"bash {far}"))
    for i, ((say, check), (rc, out)) in enumerate(zip((*no, *yes), b.batch(LOOP, [b.terms(s, x[1], name=f"job{i}") for i, x in enumerate((*no, *yes))]))):
        made = (b.home / f"data/loops/job{i}/contract.json").exists()
        if i >= len(no): bad += [] if made and not rc else [f"{say}，不该拒绝：{tail(out)}"]
        elif made or not rc: bad.append(f"{say}，该拒绝，它立了契约")
        elif "相对" not in out: bad.append(f"{say}，拒绝了，没说改成相对路径：{tail(out)}")


def c14(H, bad, notes):
    s = Stage("c14"); head = "import os, sys\nsys.path.insert(0, os.getcwd())\n"; boom = 'def f():\n    raise ValueError("算不了")\nif __name__ == "__main__": f()\n'
    crash = (("退出 127", "sh", "no-such-tool-xyz\n"), ("退出 126", "sh", "exit 126\n"), ("SyntaxError", "py", "def f(:\n    pass\n"), ("自己 Traceback", "py", head + "print(app_name)\n"), ("读自己的文件读崩了", "py", "import pathlib\npathlib.Path('no-such-file').read_text()\n"))
    fails = (("被测代码抛错", "py", head + "import app\napp.f()\n", boom), ("被测代码在子进程里抛错", "py", "import subprocess, sys\nsys.exit(subprocess.run([sys.executable, 'app.py']).returncode)\n", boom), ("被测代码是 SyntaxError", "py", head + "import app\n", "def f(:\n    pass\n"),
             ("断言没过", "py", head + "import app\nassert app.f() == '好的', '还是坏的'\n", BAD + "x = 1\n"), ("unittest 断言没过", "py", head + "import app, unittest\nclass T(unittest.TestCase):\n    def test_a(self): self.assertEqual(app.f(), '好的')\nunittest.main()\n", BAD + "x = 1\n"))
    trees = {x[0]: s.fork(f"t{i}") for i, x in enumerate((*crash, *fails))}; plain = s.fork("plain")
    for x in crash: commit(trees[x[0]], {"app.py": GOOD})
    for x in fails: commit(trees[x[0]], {"app.py": x[3]})
    def start(say, kind, body, where="round"):
        b = Bot(s.at / where / re.sub(r"\W", "-", say)); f = put(b.at / f"out/check.{kind}", body); b.new(s, f"{'bash' if kind == 'sh' else 'python3'} {f}"); return b, f
    undone = lambda out, row, say: [f"{say}，该记「没验成」，记的是「{row.get('result', '没记')}」"] if "没验成" not in json.dumps(row, ensure_ascii=False) or "没验成" not in out else []
    def broken(say, kind, body):
        b, f = start(say, kind, body); rc, out, row = b.judge(trees[say]); got = undone(out, row, say)
        if got: return got
        if not rc: got.append(f"{say}，judge 退出 0")
        if not re.search(r"脚本", v := b.next()[1]): got.append(f"{say}，next 没说先修脚本：{cut(v)}")
        if say not in ("退出 127", "自己 Traceback"): return got  # 占不占轮次，挑两种验
        put(f, f"grep -q 好的 app.py\n" if kind == "sh" else head + "import app\nassert app.f() == '好的'\n"); out = b.loop("recheck", "task", "--why", "脚本写错了")[1]; m = re.search(r"→\s*(\w{12})", out)
        if not m: return got + [f"{say}，脚本修好了 recheck 没走通：{tail(out)}"]
        b.digest["task"] = m[1]; rc, out, row = b.judge(trees[say])
        if rc or row.get("round") != 1: got.append(f"{say}占了轮次：修好再判该是第 1 轮通过，记的是第 {row.get('round')} 轮「{row.get('result')}」")
        return got
    def unred(say, kind, body):
        b, f = start(say, kind, body, "unred"); rc, out, row = b.judge(plain); got = undone(out, row, f"判基线时{say}"); v = b.next()[1]
        if "可以派" in v: got.append(f"判基线时{say}，next 当成基线红过：{cut(v)}")
        return got
    def failed(say, kind, body, _):
        b, f = start(say, kind, body); rc, out, row = b.judge(trees[say])
        if rc != 1 or row.get("result") != "不通过": return f"{say}，该记「不通过」，记的是「{row.get('result', '没记')}」"
    tried(bad, *(lambda x=x: broken(*x) for x in crash), lambda: unred(*crash[0]), lambda: unred(*crash[3]), *(lambda x=x: failed(*x) for x in fails))


# ---------- 说法和链接带原话 ----------

DOC = "# 说明\n\n压缩会把旧消息换成一份摘要。\n摘要写进第一条消息。\n工具输出原样留着，不进摘要。\n最后一行收尾。\n"; ONE, TWO = "压缩会把旧消息换成一份摘要", "工具输出原样留着，不进摘要"


def library():
    """一份临时家目录，本身就是 maxwell 的仓库：远端写 GitHub 的地址，data/repos/maxwell.git 里也有这个提交。"""
    b = Bot(TMP / "kb"); h = b.home; git(h, "init", "-q"); put(h / "corpus/demo/doc.md", "# 上下文\n\n" + "补足长度的一段话。" * 60); put(h / "corpus/demo/meta.json", json.dumps({"slug": "demo", "title": "演示", "source_url": "https://example.com/a"}))
    put(h / ".gitignore", "/data/\n/.temp/\n"); commit(h, {"docs/a.md": DOC, "docs/moved/src.md": DOC, "docs/old.md": "开头\n"}); b.sha = git(h, "rev-parse", "HEAD"); b.link = f"https://github.com/ThreeFish-AI/maxwell/blob/{b.sha}/docs/a.md"
    commit(h, {"docs/old.md": f"开头\n老链接 [说明]({b.link}#L3)\n"}); base = git(h, "rev-parse", "HEAD")
    bare = h / "data/repos/maxwell.git"; bare.parent.mkdir(parents=True); git(h, "clone", "-q", "--bare", h, bare)
    for at in (h, bare):
        for ref in ("refs/remotes/origin/main", "refs/sync/base"): git(at, "update-ref", ref, base)
    git(h, "remote", "add", "origin", "https://github.com/ThreeFish-AI/maxwell.git"); git(h, "checkout", "-q", "-b", "work")
    rc, out = b.call(KB, "index", cwd=h)
    if rc: raise Broken(f"临时语料库没建成：{tail(out)}")
    return b


def c15(H, bad, notes):
    b = H.library.result(); link, short, main = b.link, b.link.replace(b.sha, b.sha[:7]), b.link.replace(b.sha, "main")
    good = (("原话在那一行", ONE, "docs/a.md:3"), ("原话在那几行", TWO, "docs/a.md:4-6"), ("钉了提交号，原话在那一行", ONE, f"{link}#L3"), ("钉了提交号，原话在那几行", TWO, f"{link}#L4-L6"))
    wrong = (("原话在别的行", ONE, "docs/a.md:5"), ("原话不在那几行", ONE, "docs/a.md:4-6"), ("文件没有", ONE, "docs/none.md:3"), ("行号超出", ONE, "docs/a.md:300"), ("行号超出，没引原话", "", "docs/a.md:300"), ("文件没有，没引原话", "", "docs/none.md:3"),
             ("链接上原话在别的行", ONE, f"{link}#L5"), ("链接指 main，没钉提交号", ONE, f"{main}#L3"), ("链接只钉了 7 位", ONE, f"{short}#L3"), ("链接上文件没有", ONE, f"{link.replace('a.md', 'none.md')}#L3"), ("链接上行号超出", ONE, f"{link}#L300"))
    drafts = [put(b.home / f"data/drafts/c15-{i}.md", f"它说「{q}」[{t}]。\n" if q else f"随便说说 [{t}]。\n") for i, (_, q, t) in enumerate((*good, *wrong))]
    for i, ((say, _, tag), (rc, out)) in enumerate(zip((*good, *wrong), b.batch(KB, [("cite", f) for f in drafts], cwd=b.home))):
        if "Traceback" in out: bad.append(f"{say}，kb.py 崩了：{tail(out)}")
        elif rc != int(i >= len(good)): bad.append(f"{say}（{tag.split('/')[-1]}），该{'算不对' if i >= len(good) else '过'}，退出了 {rc}")


def c16(H, bad, notes):
    b = H.library.result(); mark = f"{b.link}#L3"; text = f"见 [说明]({mark})。\n"
    def go(name, files, quotes, want, *more, has=(), say=""):
        x = Bot(b.at / f"c16/{name}", b); h = x.home; commit(h, files)
        if quotes is not None: put(h / ".temp/quotes.md", quotes)
        def cite(*a):
            rc, out = run(*GUARD, PY, "-B", NEW / KB, "cite", *a, "--changed", "origin/main", *more, env=x.env, cwd=h); return rc, out
        rc, out = cite()
        if rc == 2 and re.search(r"required: .*file", out): rc, out = cite(".temp/quotes.md")
        if rc == 2 and "unrecognized arguments" in out: raise Faulty("kb.py cite 还不认 --changed" + (" 或 --skip" if more else ""))
        if "Traceback" in out: raise Faulty(f"{say}，kb.py 崩了：{tail(out)}")
        if rc != want: return f"{say}，该退出 {want}，退出了 {rc}：{tail(out)}"
        if lost := [t for t in has if t not in out]: return f"{say}，没列出 {'、'.join(lost)}：{tail(out)}"
    new, two = {"docs/new.md": text}, f"{b.link}#L5"
    tried(bad, lambda: go("bare", new, None, 1, has=("a.md",), say="新链接、没有交活单"), lambda: go("quoted", new, f"- 「{ONE}」[{mark}]\n", 0, say="新链接、交活单里带了原话"), lambda: go("unquoted", new, f"- 看过 [{mark}]\n", 1, has=("a.md",), say="交活单里有链接、没带原话"),
          lambda: go("wrong", new, f"- 「{TWO}」[{mark}]\n", 1, say="交活单里的原话不在那一行"), lambda: go("path", {"docs/new.md": "见 [docs/a.md:5]。\n"}, None, 1, has=("a.md",), say="新加了 [路径:行]、没有交活单"),
          lambda: go("half", {"docs/new.md": text + f"又见 [说明]({two})。\n"}, f"- 「{ONE}」[{mark}]\n", 1, has=("L5",), say="两条新链接只带了一条原话"), lambda: go("edited", {"docs/old.md": f"开头\n老链接 [说明]({two})\n"}, None, 1, has=("L5",), say="改了老链接的行号、没带原话"),
          lambda: go("skip", {"docs/moved/new.md": text.replace("docs/a.md", "docs/moved/src.md")}, None, 0, "--skip", "*docs/moved/*", has=("docs/moved/",), say="--skip 放过的"), lambda: go("none", {"docs/old.md": f"开头改了\n老链接 [说明]({mark})\n", "x.txt": "x\n"}, None, 0, say="没有新链接"))


# ---------- 请主人拍板 ----------

def ask(b, *args, form=True): return b.call(ASK, "7", *(("--status", "needs-you") if form else ()), *args)
def sent(b, was=0): return [c for c in b.calls()[was:] if c[0] == "orca"]
PLAIN = ("--ask", "现在合吗？", "--option", "现在合", "--option", "先放着")


def asker(at):
    """试出命令要不要带 --status needs-you。没有要依据的话，该发得出去。"""
    if (NEW / ASK).is_file() and re.search(r"Orca\.app|/Applications/", (NEW / ASK).read_text()): raise Faulty("ask.py 写死了 orca 的绝对路径，假的顶替不了，没跑")
    for form in (True, False):
        b = Bot(at / f"form{int(form)}")
        try: rc, out = ask(b, "--comment", "评审过了，等你定。", *PLAIN, form=form)
        except Faulty as e: rc, out = 2, str(e)
        if rc == 0 and len(got := sent(b)) == 1 and got[0][1][:3] == ["bot", "item", "set"] and "7" in got[0][1] and "needs-you" in " ".join(got[0][1]): return form
    raise Faulty(f"一句不用依据的话也没照 orca bot item set 7 --status needs-you 发出去：{tail(out)}")


def c17(H, bad, notes):
    form = asker(TMP / "c17"); say = lambda x, *more: ("--comment", x, *PLAIN, *more)
    n = "依赖漏洞还有 65 条。"; two = "改了 7 个文件。测试跑了 658 项。"; both = ("--basis", "改了 7 个文件 | git diff --stat", "--basis", "测试跑了 658 项 | check.log:12")
    stop = (("评论里有数字", say(n), "65 条"), ("说没丢", say("README 的内容没丢。"), "没丢"), ("说全部", say("全部测试都过了。"), "全部测试"), ("说可以先合", say("主页那个可以先合。"), "可以先合"), ("说会失败", say("主页仓库会失败。"), "会失败"), ("说没风险", say("这次没风险。"), "没风险"),
            ("问题里有数字", ("--comment", "评过了。", "--ask", "这 3 个一起合吗？", *PLAIN[2:]), "3 个"), ("选项里有数字", ("--comment", "评过了。", *PLAIN[:2], "--option", "先合 3 个 | 剩下的等清零", *PLAIN[4:]), "3 个"),
            ("两句只有一句有依据", say(two, *both[:2]), "658"), ("依据写的是别的话", say(n, "--basis", "别的话 | git log"), "65 条"), ("依据那头是空的", say(n, "--basis", "依赖漏洞还有 65 条 | "), ""))
    def no(i, why, args, part):
        b = Bot(TMP / f"c17/no{i}"); rc, out = ask(b, *args, form=form)
        if sent(b): return f"{why}、没依据，还是发出去了"
        if not rc: return f"{why}、没依据，没发，可退出 0"
        if part not in out: return f"{why}、没依据，没列出是哪句：{tail(out)}"
    def file():
        b = Bot(TMP / "c17/file"); f = put(b.at / "c.md", n)
        try: ask(b, "--comment-file", f, *PLAIN, form=form)
        except Faulty: pass  # 不认这个参数也行，发不出去就好
        if sent(b): return "评论改用 --comment-file 给，有数字没依据，还是发出去了"
    def yes(i, why, args, keep=()):
        b = Bot(TMP / f"c17/yes{i}"); put(b.at / "check.log", "658 passed\n" * 20); rc, out = ask(b, *args, form=form); got = sent(b)
        if rc or len(got) != 1: return f"{why}，该只调一次 orca，调了 {len(got)} 次，退出 {rc}：{tail(out)}"
        book = "".join(f.read_text() for f in (b.home / "data/loops/asks.jsonl", NEW / "data/loops/asks.jsonl") if f.is_file())
        if lost := [k for k in keep if k not in book]: return f"{why}，data/loops/asks.jsonl 里没记依据：{'、'.join(lost)}"
    tried(bad, *(lambda i=i, x=x: no(i, *x) for i, x in enumerate(stop)), file, lambda: yes(0, "每句都有依据", say(two, *both), ("git diff --stat", "check.log:12")), lambda: yes(1, "数字只是日期和 #42 这类编号", say("#42 评过了。2026-12-31 改完，12-30 点的头。")))


def c18(H, bad, notes):
    form, b = asker(TMP / "c18"), Bot(TMP / "c18/bot")  # 站在 b.at 里跑，被 Shell 解释了就会冒出 trap
    want = {"评论": "它写着 'a b' 和 `touch trap`，还有 $(touch trap)、$HOME、\"双引号\"、\\n 反斜杠\n第二行 * 照旧", "问题": "用 `x` 还是 'y'，$(touch trap)？", "选项": "留着 'x' | 用 `y` 和 $(touch trap)"}
    rc, out = ask(b, "--comment", want["评论"], "--ask", want["问题"], "--option", want["选项"], "--option", "先放着", form=form); got = sent(b)
    if len(got) != 1: bad.append(f"该只调一次 orca，调了 {len(got)} 次：{tail(out)}"); return
    text = [*got[0][1], *(x.removesuffix("\n") for x in got[0][2].values())]
    for k, v in want.items():
        if v not in text: bad.append(f"{k}没原样传到：该是 {v!r}，收到 {cut(next((repr(x) for x in text if x[:2] == v[:2]), '没有'), 80)}")
    if (b.at / "trap").exists(): bad.append("话里的命令被 Shell 跑了")


# ---------- 文字 ----------

def c19(H, bad, notes):
    line, old = "离谱的输入、某一步报错、每种状态遇每种事件、缓存少算了什么或被改脏", "离谱的输入、任何一步报错"
    read = lambda p: (NEW / p).read_text() if (NEW / p).is_file() else ""; con = re.search(r"(?ms)^## 挑毛病\n(.*?)(?=^## |\Z)", read("skills/contemplation/SKILL.md"))
    places = {"action/SKILL.md": read("skills/action/SKILL.md"), "contemplation/SKILL.md 的「挑毛病」": con[1] if con else "", "reviewer.md": read(".claude/agents/reviewer.md")}
    if lost := [k for k, t in places.items() if line not in t]: bad.append(f"四关那句不在：{'、'.join(lost)}")
    if left := [k for k, t in places.items() if old in t]: bad.append(f"四关的旧说法还在：{'、'.join(left)}")
    only = re.compile("单写|退不回去|迁移|删除|发布|把关|RISKY|只剩|两种"); stale = []
    for f in [NEW / "SOUL.md", *(NEW / "skills/action/references" / x for x in ("lead.md", "worker.md")), *sorted((NEW / "docs/concepts").rglob("*.md"))]:
        for n, x in enumerate(f.read_text().split("\n"), 1):
            for t in re.split(r"[。；]", x):  # 一句一句看：说了只有哪几种才单写的，不算旧说法
                if re.search("写验收脚本、列清单", t) or re.search(r"(?:验收|新写|写)\S{0,6}脚本", t) and re.search(r"另派|一律派|派给|都派", t) and "写" in t and not only.search(x) and "更新方案也算" not in t and "更新方案" not in t: stale.append(f"{f.relative_to(NEW)}:{n}「{cut(t, 40)}」")
    if stale: bad.append("「验收脚本一律另派 worker 写」的旧说法还在：" + "、".join(dict.fromkeys(stale)))


# ---------- 每周数一遍 ----------

def c20(H, bad, notes):
    s = Stage("c20"); b = Bot(s.at / "bot"); trees = {k: s.fork(k) for k in ("one", "two")}; now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0); ago = lambda h: now - dt.timedelta(hours=h); z = lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ")
    pr = lambda n, at: {"number": n, "url": f"https://github.com/ThreeFish-AI/maxwell/pull/{n}", "state": "MERGED" if at else "OPEN", "merged": bool(at), "closed": bool(at), "mergedAt": at and z(at), "closedAt": at and z(at), "createdAt": z(ago(9)), "title": "改好", "isDraft": False, "baseRefName": "main", "headRefName": "x", "headRefOid": "0" * 40, "mergeCommit": at and {"oid": "0" * 40}, "mergedBy": at and {"login": "x"}}
    put(b.at / "gh.json", json.dumps({"42": pr(42, ago(8)), "43": pr(43, ago(5)), "44": pr(44, None)}))  # 都在 10 小时前立的契约：2 小时、5 小时，中位 3.5
    def made(k, *rounds):
        """立契约、判、评，再把立契约的时间挪到 10 小时前。"""
        b.new(s, OLDCHECK, name=k)
        for i, found in enumerate(rounds, 1): commit(trees[k], {"app.py": GOOD + "x = 2\n" * (i - 1)}); b.judge(trees[k], name=k); b.review(i, findings=found, name=k)
        f = b.home / f"data/loops/{k}/contract.json"; c = json.loads(f.read_text())
        if "created" not in c: raise Broken("契约里没有 created，不知道立契约的时间写在哪")
        c["created"] = ago(10).astimezone(dt.timezone(dt.timedelta(hours=8))).replace(tzinfo=None).isoformat(timespec="seconds"); f.write_text(json.dumps(c, ensure_ascii=False, indent=1) + "\n")
    tried(bad, lambda: made("one", [MUST], []), lambda: made("two", [], [MUST]), lambda: made("open"))  # one 首评打回；two 首评干净、第二次才有必改，不算首评打回
    if bad: return
    git(s.repo, "remote", "add", "origin", "https://github.com/ThreeFish-AI/maxwell.git")
    for k, which in (("one", "42"), ("two", "https://github.com/ThreeFish-AI/maxwell/pull/43")):
        was = b.raw(k); rc, out = b.loop("merged", k, "--pr", which)
        if rc or b.raw(k) == was: bad.append(f"merged {k} --pr {which.split('/')[-1]} 没记下：{tail(out)}")
    was = b.raw("open"); rc, out = b.loop("merged", "open", "--pr", "44")
    if not rc or b.raw("open") != was: bad.append(f"没合的 PR 该拒绝，它{'记了账' if b.raw('open') != was else '退出 0'}")
    if bad: return
    out = b.loop("reviews")[1]
    if not re.search(r"(?<![\d.])3\.50?(?!\d)", out): bad.append("没打出中位 3.5 小时（两件是 2 和 5 小时）")
    if not re.search(r"打回[^\d\n]{0,12}1(?![\d.])|(?<![\d.])1[^\d\n]{0,8}打回", out): bad.append("没打出首次评审打回 1 件")
    if not re.search(r"(?<![\d.])2\s*件|件数?\D{0,3}2(?![\d.])", out): bad.append("没写明只有 2 件")
    if bad: bad[-1] += f"。reviews 打的是「{cut(out, 260)}」"


ITEMS = [("缺的清单点得出名", c1), ("新测试在旧代码上也绿，不通过", c2), ("新绿旧红算红过，评审干净就达标", c3), ("换回旧代码，新加、删掉、改名的各自还原", c4), ("干净目录缺依赖，说的是环境", c5), ("临时工作区删干净", c6), ("没给 --tests 的，结论不变", c7),
         ("验收还在跑，diff.patch 已经能读", c8), ("评审记到它真看过的那一轮", c9), ("那一轮没判完，评审不收", c10), ("指纹格式不对就拒绝", c11), ("人在被判的工作区里，拒绝", c12), ("验收命令写死工作区路径，拒绝", c13), ("验收脚本自己崩了，算没验成", c14),
         ("cite 认本机文件和钉了提交号的链接", c15), ("cite --changed 新链接要带原话", c16), ("ask.py 没依据不发", c17), ("ask.py 原样传到", c18), ("四关同一句，没有旧说法", c19), ("merged 和 reviews 的两个数", c20)]


def short(text): return text.replace(f"{TMP}/", "")


def item(i, H):
    """跑一条，回 (有没有没过的, 验成没有, 打出来的那一行)。"""
    title, f = ITEMS[i - 1]; bad, notes, start = [], [], time.time()
    try: f(H, bad, notes)
    except Faulty as e: bad.append(str(e))
    except Exception as e:
        if not isinstance(e, Broken): traceback.print_exc()
        return bool(bad), False, f"⚠️ {i} {title}：没验成：{e if isinstance(e, Broken) else f'{type(e).__name__}: {cut(e, 300)}'}" + "".join(f"；另外没过：{x}" for x in bad)
    return bool(bad), True, short(f"{'❌' if bad else '✅'} {i} {title}：{'没过：' + '；'.join(bad) if bad else '过'}" + "".join(f"；{x}" for x in notes) + f"（{time.time() - start:.0f} 秒）")


def main():
    if any(a not in map(str, range(1, len(ITEMS) + 1)) for a in sys.argv[1:]): print(__doc__, file=sys.stderr); return 2
    want = sorted(set(map(int, sys.argv[1:]))) or [*range(1, len(ITEMS) + 1)]; (TMP / "t").mkdir()
    put(TMP / "gitconfig", "[user]\n\tname = check\n\temail = check@example.invalid\n[init]\n\tdefaultBranch = main\n[commit]\n\tgpgsign = false\n[advice]\n\tdetachedHead = false\n")
    if subprocess.run([*GUARD, "/usr/bin/true"], capture_output=True).returncode: raise Broken("sandbox-exec 用不了，拦不住被验的程序联网和写真家目录，不跑")
    H = Head(); dirty = len(H.ask("status", "--porcelain").stdout.splitlines()); print(f"验的是 {H.head[:9]}，#42 的版本取 {H.gate[:9]}" + (f"；工作区里还有 {dirty} 处没提交的，没验" if dirty else ""), flush=True)
    with cf.ThreadPoolExecutor(len(ITEMS) + 1) as ex:
        if {15, 16} & {*want}: H.library = ex.submit(library)
        jobs, got = [ex.submit(item, i, H) for i in want], []
        for f in jobs: got.append(f.result()); print(got[-1][2], flush=True)
    lost, broken = sum(b for b, _, _ in got), sum(not ok for _, ok, _ in got)
    print((f"只跑了第 {'、'.join(map(str, want))} 条：" if len(want) < len(ITEMS) else "") + ("，".join([f"{lost} 条没过"] * bool(lost) + [f"{broken} 条没验成"] * bool(broken)) or "全过") + f"，用时 {time.time() - START:.0f} 秒", flush=True)
    return 2 if broken else 1 if lost else 0


def cleanup():
    for p in list(LIVE): kill(p)
    shutil.rmtree(TMP, ignore_errors=True)


if __name__ == "__main__":
    atexit.register(cleanup)
    for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP): signal.signal(s, lambda n, _: (cleanup(), os._exit(128 + n)))
    try: sys.exit(main())
    except Broken as e: print(f"没验成：{e}", file=sys.stderr); sys.exit(2)
