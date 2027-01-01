#!/usr/bin/env python3
"""护道人评审改法的验收，约定在 data/drafts/reviewer-gate/design.md。在 maxwell 的 worktree 根目录跑，验已经提交的 HEAD，工作区里没提交的不算。

  python3 -B check.py [编号 …]     不带编号九项全跑，每项一行。全过退出 0，有没过的退出 1，有哪项没验成（场景没铺成、没跑完）退出 2

  1 过关条件，分数不当门槛      2 意见的结果和 reviews 汇总     3 风险三档
  4 满 3 次评审就停             5 核模型                        6 since.patch
  7 老账本的结论不变            8 规矩、说明页和闭环图的文字    9 测试全过，只动该动的

改代码时跑 1 到 8，一分钟以内。第 9 项等它们跑完，再把脚本测试跑全，要几分钟。
1 到 8 项同时最多 8 个进程，第 9 项照 run.py 自己的，有几个核就几个。不联网。真家目录只读 data/loops 里的契约和账本，拷出来再用；仓库、家目录和会话记录全是临时现编的，跑完就删。
"""
import ast, atexit, concurrent.futures as cf, json, os, pathlib, re, shutil, signal, subprocess, sys, tempfile, threading, time, traceback

HOME, PY, START = pathlib.Path(__file__).resolve().parents[3], sys.executable, time.time()
LOOP, WORKER, EVALS = "skills/action/scripts/loop.py", "skills/action/references/worker.md", "skills/_evals/"
FIGURE = ["docs/assets/mermaid/maxwell/maxwell--task-loop.mmd", "docs/diagrams/maxwell--task-loop/maxwell--task-loop.json", *(f"docs/assets/architecture/maxwell/maxwell--task-loop{x}" for x in (".html", ".finalize-summary.json", "-dark.png", "-light.png"))]
ALLOWED = {LOOP, WORKER, "skills/action/references/lead.md", "skills/action/references/patrol.md", "skills/influence/SKILL.md", ".claude/agents/reviewer.md", "docs/.agents/issue.md", "SOUL.md", "README.md", *FIGURE}  # 准改的，另加 docs/concepts/ 下的 .md 和测试
PAGES = ("SOUL.md", "README.md", ".claude/agents", "docs/concepts", "skills")  # 规矩和说明页
WANT = ("skills", "tests", "data", "SOUL.md", "README.md", ".gitignore", ".claude", "memory", "MEMORY.md", "docs/.agents", "docs/concepts")  # 测试要读的就这些；corpus/、apps/ 有上百 MB，不导出
RISKY = ("skills/influence/scripts/public_check.py", "skills/internalization/scripts/repo.py", LOOP, "skills/action/scripts/patrol.py", "skills/perception/scripts/web.py", "skills/perception/scripts/sandbox.py",
         ".claude/agents/reviewer.md", ".github/workflows/checks.yml", "apps/demo/settings.local.json", "skills/internalization/public-corpus.txt", "data/public-ok.txt", "data/private-cleared.json")  # 约定里每一样各一个
TMP = pathlib.Path(tempfile.mkdtemp(prefix="gate-check-")).resolve(); NEW, OLD = TMP / "head", TMP / "base"
SLOTS, QUICK, LIVE = threading.BoundedSemaphore(8), threading.Event(), set()
ENV = {"PATH": os.environ["PATH"], "TMPDIR": f"{TMP}/t", "LANG": "en_US.UTF-8", "GIT_CONFIG_GLOBAL": f"{TMP}/gitconfig", "GIT_CONFIG_NOSYSTEM": "1", "GIT_ALLOW_PROTOCOL": "file", "GIT_TERMINAL_PROMPT": "0"}
TESTENV = {k: os.environ[k] for k in ("PATH", "HOME", "LANG", "LC_ALL", "LC_CTYPE", "USER", "LOGNAME", "SHELL", "TERM") if k in os.environ} | {"TMPDIR": f"{TMP}/t"}  # 会改行为的、像密钥的环境变量都不带给测试


class Broken(Exception): """验收脚本或这台机器的毛病：场景没铺成、没跑完。这一项算没验成。"""
class Faulty(Exception): """被验的那一版跑不起来，或者回的不对。这一项算没过。"""
class Missing(Faulty): """loop.py 还不认这个命令或参数。"""


def run(*cmd, cwd=None, env=ENV, timeout=120, must=False):
    """跑一条命令，回 (退出码, stdout 和 stderr 合起来的字)。占一个进程位子；到点整组杀掉，算没验成。"""
    with SLOTS:
        p = subprocess.Popen([*map(str, cmd)], cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True); LIVE.add(p)
        try: out = p.communicate(timeout=timeout)[0].decode(errors="replace")
        except subprocess.TimeoutExpired: kill(p); raise Broken(f"{timeout} 秒没跑完：{' '.join(pathlib.Path(str(c)).name for c in cmd[:6])[:120]}")
        finally: LIVE.discard(p)
    if must and p.returncode: raise Broken(f"铺场景时 {' '.join(map(str, cmd[:5]))} 没走通：{tail(out)}")
    return p.returncode, out


def kill(p):
    try: os.killpg(p.pid, signal.SIGKILL)
    except OSError: pass


def tail(text, n=3): return " / ".join(x.strip() for x in text.strip().splitlines()[-n:])[-400:]
def cut(text, n=110): text = " ".join(str(text).split()); return text if len(text) <= n else text[:n] + "…"
def put(f, body): f.parent.mkdir(parents=True, exist_ok=True); f.write_text(body); return f
def git(at, *a): return run("git", "-C", at, *a, must=True)[1].strip()


def together(*jobs):
    """几件互不依赖的事一起做，按给的次序回结果。"""
    with cf.ThreadPoolExecutor(len(jobs) or 1) as ex: return [f.result() for f in [ex.submit(j) for j in jobs]]


def tried(bad, *jobs):
    """一起做，每件回没过的那句（一句或几句），没有就不回。被验的那版跑不起来也算没过，同一句只记一遍。"""
    def one(job):
        try: got = job() or []
        except Faulty as e: got = str(e)
        return [got] if isinstance(got, str) else got
    for got in together(*(lambda j=j: one(j) for j in jobs)): bad += [x for x in got if x not in bad]


def commit(at, files):
    for n, body in files.items(): put(at / n, body)
    git(at, "add", "-A"); git(at, "commit", "-q", "--allow-empty", "-m", "x")


class Head:
    """被验的那一版：工作区已提交的 HEAD，跟 origin/main 的合并基点，各导出一份。"""
    def __init__(self):
        ask = lambda *a: subprocess.run(["git", "-c", "core.quotepath=off", "-c", "core.fsmonitor=false", "--no-optional-locks", *a], capture_output=True)
        def must(*a):
            r = ask(*a)
            if r.returncode: raise Broken(f"git {a[0]} 没走通（要在 maxwell 的 worktree 里跑）：{r.stderr.decode(errors='replace').strip()[-200:]}")
            return r.stdout
        self.must = must; self.top, self.head, self.base = (must(*a).decode().strip() for a in (("rev-parse", "--show-toplevel"), ("rev-parse", "HEAD"), ("merge-base", "HEAD", "origin/main")))
        self.changed = [x for x in must("diff", "--name-only", "--no-renames", "-z", self.base, self.head).decode().split("\0") if x]
        self.dirty = len(must("status", "--porcelain").splitlines()); self.show = lambda path, rev=None: ask("show", f"{rev or self.head}:{path}").stdout
        if not self.show(LOOP) or not self.show(LOOP, self.base): raise Broken(f"HEAD 或基线里没有 {LOOP}，不是 maxwell 的 worktree")
        self.export(self.base, OLD, ("skills",)); self.export(self.head, NEW, PAGES)

    def export(self, rev, to, names):
        to.mkdir(); p = subprocess.Popen(["git", "-C", self.top, "archive", rev, *(n for n in names if self.show(n, rev))], stdout=subprocess.PIPE); t = subprocess.run(["tar", "-x", "-C", to], stdin=p.stdout, capture_output=True); p.stdout.close()
        if p.wait() or t.returncode: raise Broken(f"导出 {rev[:9]} 没走通")


# ---------- 场景：临时仓库、临时家目录、命令行跑 loop.py ----------

ELSEWHERE = ("--unchecked", "Codex 评的，本机没有会话记录")  # 不验模型的几项都这么交


class Bot:
    """一份临时家目录，带着它从命令行跑 loop.py。at/home 是 MAXWELL_HOME，at/u 是 HOME（会话记录在里面）。"""
    def __init__(self, at, like=None):
        self.at, self.home, self.digest = at, at / "home", dict(like.digest) if like else {}
        if like: shutil.copytree(like.home, self.home, symlinks=True)
        else: put(self.home / ".claude/settings.json", "{}"); put(self.home / "skills/demo/SKILL.md", "x")
        (at / "u").mkdir(parents=True, exist_ok=True)

    def call(self, *args, code=NEW):
        rc, out = run(PY, "-I", "-B", code / LOOP, *args, env=ENV | {"MAXWELL_HOME": str(self.home), "HOME": f"{self.at}/u"})
        if "Traceback" in out: raise Faulty(f"loop.py {args[0]} 出错：{tail(out)}")
        if rc == 2 and (m := re.search(r"invalid choice: '(\w+)'|unrecognized arguments: (--[\w-]+)", out)): raise Missing(f"loop.py 还不认 {m[1] or f'{args[0]} {m[2]}'}")
        return rc, out

    def new(self, s, *risk, name="task"):
        rc, out = self.call("new", name, "--repo", s.repo, "--base", "main", "--goal", "改好", "--out", "别的", "--check", "bash scripts/check.sh", *risk); m = re.search(r"契约指纹 (\w+)", out)
        if rc or not m: raise Faulty(f"new {' '.join(risk)} 没立成：{tail(out)}")
        self.digest[name] = m[1]

    def twin(self, name, *others):
        """把一个任务的契约和账本原样抄成另外几个。"""
        for x in others: shutil.copytree(self.home / "data/loops" / name, self.home / "data/loops" / x); self.digest[x] = self.digest[name]

    def allow(self, path, name="task"):
        rc, out = self.call("recheck", name, "--why", "主人点头", "--allow", path); m = re.search(r"契约指纹 \w+ → (\w+)", out)
        if rc or not m: raise Faulty(f"recheck --allow {path} 没走通：{tail(out)}")
        self.digest[name] = m[1]

    def fence(self, wt):
        rc, out = self.call("fence", "--worktree", wt)
        if rc: raise Faulty(f"fence 没放成：{tail(out)}")

    def judge(self, wt, want=0, name="task"):
        rc, out = self.call("judge", name, "--worktree", wt, "--digest", self.digest[name])
        if rc != want: raise Faulty(f"judge 该退出 {want}，退出了 {rc}：{tail(out)}")
        return out

    def raw(self, name="task"):
        f = self.home / "data/loops" / name / "ledger.jsonl"; return f.read_text() if f.exists() else ""

    def paper(self, name="task"): return self.at / name / ".temp/review-1.json"  # 几个任务同时交，各写各的

    def review(self, body, how=ELSEWHERE, name="task", code=NEW):
        """交一份评审，回 (账本里新记的那一行，没记就是空的, 退出码, 打出来的字)。"""
        args, was = ("review", name, "--file", put(self.paper(name), body if isinstance(body, str) else json.dumps(body, ensure_ascii=False))), self.raw(name)
        try: rc, out = self.call(*args, *how, code=code)
        except Missing:
            if how is not ELSEWHERE: raise
            rc, out = self.call(*args)  # 还没有 --unchecked 的版本照旧的交，好看清它在这一项上差什么；缺这个参数归第 5 项管
        more = self.raw(name)[len(was):].strip(); return json.loads(more.split("\n")[-1]) if more else {}, rc, out

    def mark(self, *notes, round=1, name="task"):
        return self.call("mark", name, "--round", round, *(x for n in notes for x in ("--note", n)))

    def marked(self, *notes, **k):
        rc, out = self.mark(*notes, **k)
        if rc: raise Faulty(f"mark {'、'.join(notes)} 没记下：{tail(out)}")

    def next(self, name="task", code=NEW):
        """回 (达标、继续还是停, 打出来的字)。"""
        out = self.call("next", name, code=code)[1]; m = re.search(r"(?m)^(达标|继续|停)：", out)
        if not m: raise Faulty(f"next 没给结论：{tail(out)}")
        return m[1], out


class Stage:
    """一个临时仓库：main 是基线，app.txt 是坏的；wt 是从它切出来的 worktree。"""
    def __init__(self, name, files={}):
        self.at = TMP / name; self.repo = self.at / "repo"; self.repo.mkdir(parents=True); git(self.repo, "init", "-q")
        commit(self.repo, {"app.txt": "坏的\n", "scripts/check.sh": "grep -q 好的 app.txt\n", **files}); self.wt = self.fork("wt", "main")

    def fork(self, name, rev): git(self.repo, "worktree", "add", "-q", "-b", name, self.at / name, rev); return self.at / name


def green():
    """好几项共用的一幕：立了契约，没改时判过红，改好提交了，第 1 轮判过绿，还没评审。"""
    s, b = Stage("green"), Bot(TMP / "green/bot"); b.new(s); b.fence(s.wt); b.judge(s.wt, 1); commit(s.wt, {"app.txt": "好的\n"}); b.judge(s.wt); return s, b


def found(level="必改", what="连按两次回车，用户的单子会提交两遍", **more):
    return {"level": level, "where": "app.txt:1", "what": what, "proof": "跑出来的", "evidence": "grep -c 好的 app.txt 打出 1", "same": "无", **more}
def opinion(score, met, *findings): return {"goal_met": met, "score": score, "findings": list(findings), "evidence": "check.log 第 1 行", "lesson": "先看 app.txt"}


# ---------- 1 过关条件 ----------

def c1(H, bad, notes):
    s, g = H.green.result(); full, plain = opinion(95, True, found("可不改")), found("可不改")
    lack = lambda d, k: {x: v for x, v in d.items() if x != k}
    cases = [("60 分、没有必改", opinion(60, True, plain, found("原来就有", proof="读出来的")), "已评", "达标"), ("60 分、findings 是空的", opinion(60, True), "已评", "达标"),
             ("95 分、有一条必改", opinion(95, True, found()), "已评", "继续"), ("goal_met 是 false、有必改", opinion(40, False, found()), "已评", "继续"),
             ("goal_met 是 false、没有必改", opinion(40, False, plain), "未评", ""), ("不是 JSON", "我觉得不错，给 95 分", "未评", ""),
             *((f"缺 {k}", lack(full, k), "未评", "") for k in full), *((f"意见里缺 {k}", opinion(95, True, lack(plain, k)), "未评", "") for k in plain),
             *((f"{k} 是空的", opinion(95, True, {**plain, k: ""}), "未评", "") for k in ("where", "what", "evidence")),
             ("level 写了「建议」", opinion(95, True, found("建议")), "未评", ""), ("proof 写了「猜的」", opinion(95, True, found("可不改", proof="猜的")), "未评", "")]
    wrong = {}
    def case(i, say, body, kind, want):
        b = Bot(TMP / f"c1/{i}", g); row = b.review(body)[0]; got = row.get("result", "没记")
        if got != kind: wrong[i] = (kind, got, say)
        elif want and (v := b.next()[0]) != want: return f"{say}，next 该说「{want}」，说的是「{v}」"
    tried(bad, *(lambda i=i, c=c: case(i, *c) for i, c in enumerate(cases)))
    for kind, got in dict.fromkeys(x[:2] for _, x in sorted(wrong.items())): bad.append(f"该记「{kind}」的，结果是「{got}」：" + "、".join(x[2] for _, x in sorted(wrong.items()) if x[:2] == (kind, got)))
    if not bad: notes.append(f"{len(cases)} 份评审都对")


# ---------- 2 意见的结果 ----------

def c2(H, bad, notes):
    s, g = H.green.result(); one, two, why, say = "空着点提交会报错", "窄屏上按钮被挡住", "验收第 2 行跑的就是它，评审看漏了", "只有后台页面用得到，一年开两回"
    b = Bot(TMP / "c2/bot", g); b.review(opinion(95, True, found(what=one), found(what=two), found("可不改")))
    def refused():
        """不合规矩的都要报错，一个字不记。"""
        x = Bot(TMP / "c2/refused", b); was, lost = x.raw(), []
        for note in ("1 判错了", "1 判错了：", "2 不重要", "2 不重要：", "1 先放着：下次再说"):
            if not x.mark(note)[0] or x.raw() != was: lost.append(f"「{note}」")
            was = x.raw()
        if lost: return f"{'、'.join(lost)} 该报错、不记，它没报错或记下了"
    def dismissed():
        x = Bot(TMP / "c2/dismissed", b); x.marked(f"1 判错了：{why}", f"2 不重要：{say}"); v, out = x.next()
        if v != "达标": return f"两条必改都写了理由驳回，next 该说「达标」，说的是「{v}」"
        if lost := [t for t in (one, two, why, say) if t not in out]: return f"next 说达标时没原样列出：{'、'.join(lost)}"
    def unproved():
        x = Bot(TMP / "c2/unproved", b); x.marked("1 修了", f"2 不重要：{say}"); v = x.next()[0]
        if v == "达标": return "标了「修了」，没再判过就说达标"
    def summary():
        """三份新评审、一份老评审：老的不算。各样的数都不一样，对得上才是真数过。"""
        x = Bot(TMP / "c2/summary", g); x.twin("task", "one", "two", "three"); x.review({"score": 90, "goal_met": True, "evidence": "有", "lesson": "无"}, (), code=OLD)
        for name, marks in (("one", "修修修修错错错轻没"), ("two", "修修修错错轻没"), ("three", "轻轻")):
            x.review(opinion(70, True, *(found("必改" if i % 2 else "可不改", what=f"第 {i} 处") for i in range(len(marks)))), name=name)
            x.marked(*(f"{i} " + {"修": "修了", "错": f"判错了：{why}", "轻": f"不重要：{say}"}[m] for i, m in enumerate(marks, 1) if m != "没"), name=name)
        rc, out = x.call("reviews"); beside = lambda k, n: re.search(rf"(?:{k})[^\d\n]{{0,8}}{n}(?!\d)|(?<!\d){n}[^\d\n]{{0,4}}(?:{k})", out)
        if lost := [f"{k.split('|')[0]} {n}" for k, n in (("轮|次", 3), ("意见|条", 18), ("修了", 7), ("判错了", 5), ("不重要", 4), ("没标|未标", 2)) if not beside(k, n)]: return f"reviews 汇总里找不到：{'、'.join(lost)}。它打的是「{cut(out, 200)}」"
    tried(bad, refused, dismissed, unproved, summary)
    if not bad: notes.append("驳回的和理由都列出来了，汇总的六个数都对")


# ---------- 3 风险三档 ----------

def c3(H, bad, notes):
    s, b = Stage("c3"), Bot(TMP / "c3/bot"); risks = {"low": ("--risk", "低"), "mid": ("--risk", "中"), "high": ("--risk", "高"), "none": ()}; later = ("mid", "fixed", "denied", "high", "none")
    together(*(lambda k=k, r=r: b.new(s, *r, name=k) for k, r in risks.items())); b.fence(s.wt)
    everyone = lambda f, names: dict(zip(names, together(*(lambda k=k: f(k) for k in names))))
    everyone(lambda k: b.judge(s.wt, 1, k), risks); commit(s.wt, {"app.txt": "好的\n"}); rev = git(s.wt, "rev-parse", "HEAD")
    before = Bot(TMP / "c3/before", b)  # 判过红、还没判绿的那一刻，下面碰高风险文件的从这儿接着
    def ladder():
        out = []; no = lambda who, when, got, want: out.append(f"{who}，{when}，next 该说「{want}」，说的是「{got}」") if got != want else None
        everyone(lambda k: b.judge(s.wt, 0, k), risks); got = everyone(b.next, risks); v, text = got["low"]; no("写低", "判过一次通过", v, "达标")
        if v == "达标" and "diff" not in text: out.append("写低的达标了，next 没提醒自己看 diff")
        for k, say in (("mid", "写中"), ("high", "写高"), ("none", "没写风险")): no(say, "判过、没评审", got[k][0], "继续")
        b.twin("mid", "fixed", "denied"); a, c = found(), found(what="窄屏上按钮被挡住")
        everyone(lambda k: b.review(opinion(*((40, False, a) if k in ("fixed", "denied") else (90, True, a, c)[: 4 if k == "mid" else 3])), name=k), later)
        everyone(lambda k: b.marked("1 判错了：评审看漏了" if k == "denied" else "1 修了", name=k), later)
        no("写中", "评过一轮、必改标了修了、没再判", b.next("fixed")[0], "继续")
        commit(s.wt, {"app.txt": "好的，按意见改过\n"}); everyone(lambda k: b.judge(s.wt, 0, k), later); got = {k: v for k, (v, _) in everyone(b.next, later).items()}
        no("写中", "改完又判过，可还有一条必改没标结果", got["mid"], "继续"); b.marked("2 不重要：只有后台页面用得到", name="mid"); no("写中", "必改都标了结果、改完又判过", b.next("mid")[0], "达标")
        no("写中", "评审说目标没达到，唯一的必改修了、又判过", got["fixed"], "达标"); no("写中", "评审说目标没达到，必改全是驳回的", got["denied"], "继续")
        for k, say in (("high", "写高"), ("none", "没写风险")): no(say, "改完判过、没再评", got[k], "继续")
        b.review(opinion(60, True), name="high"); no("写高", "改完又评过、没有必改", b.next("high")[0], "达标"); return out
    def raised(i, path):
        x, wt = Bot(TMP / f"c3/risky{i}", before), s.fork(f"r{i}", rev); commit(wt, {path: "改过\n"})
        if path.startswith(".github/"): x.allow(path, "low")  # 本来就护着，放行了才判得过
        x.judge(wt, name="low"); v, out = x.next("low")
        if v != "继续": return f"写低、碰了 {path}，没评审就说「{v}」"
        if pathlib.Path(path).name not in out: return f"写低、碰了 {path}，next 没说是它抬上去的：「{cut(out)}」"
    def middle():
        x, wt = Bot(TMP / "c3/middle-bot", before), s.fork("middle", rev); commit(wt, {LOOP: "改过\n"}); x.judge(wt, name="mid"); x.review(opinion(90, True, found()), name="mid"); x.marked("1 修了", name="mid")
        commit(wt, {LOOP: "又改过\n"}); x.judge(wt, name="mid"); v = x.next("mid")[0]
        if v != "继续": return f"写中、碰了 {LOOP}，改完没再评就说「{v}」"
    tried(bad, ladder, middle, *(lambda i=i, p=p: raised(i, p) for i, p in enumerate(RISKY)))
    if not bad: notes.append(f"三档都对，{len(RISKY)} 样高风险文件都抬成高")


# ---------- 4 满 3 次评审就停 ----------

def c4(H, bad, notes):
    s, g = H.green.result(); b, wt = Bot(TMP / "c4", g), s.fork("rounds", "wt"); b.review(opinion(60, False, found()))
    commit(wt, {"app.txt": "好的，第 2 版\n"}); b.judge(wt); b.review(opinion(70, False, found())); b.review("读不出来的")
    if (v := b.next()[0]) != "继续": bad.append(f"只评过 2 次、另有 1 次未评，next 该说「继续」，说的是「{v}」")
    commit(wt, {"app.txt": "好的，第 3 版\n"}); b.judge(wt)
    def full():
        x = Bot(TMP / "c4-full", b); x.review(opinion(95, True, found())); v, out = x.next()
        if v != "停": return f"评过 3 次、第 3 次还有必改，next 该说「停」，说的是「{v}」"
        if lost := [say for say, rx in (("满 3 轮", r"[3三]\s*[轮次]"), ("先回头想做法", "做法"), ("问主人", "主人")) if not re.search(rx, out)]: return f"停的理由里没写：{'、'.join(lost)}：「{cut(out)}」"
    def clean():
        x = Bot(TMP / "c4-clean", b); x.marked("1 修了"); x.marked("1 修了", round=2); x.review(opinion(80, True)); v = x.next()[0]
        if v != "达标": return f"第 3 次评审没有必改、前两次的都修了，next 该说「达标」，说的是「{v}」"
    tried(bad, full, clean)


# ---------- 5 核模型 ----------

OPUS, SONNET, GLM = "claude-opus-5-6", "claude-sonnet-5-6", "glm-5.4"
CARD = "照 /Users/x/bot/.claude/agents/reviewer.md 的评法评。只读，限时 15 分钟。把结果写到 {f}，只放这一个 JSON。"


def session(home, wt, n, says, models):
    """现编一段 Claude Code 的会话记录，字段照真的：开头有几行杂的，回复的 message.model 才是实际的模型。n 越大越新。says 是用户说的话：派活的 content 是一个列表，人手打的（单给一个字符串）直接是字。"""
    now = time.time() + n; at, rows = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(now)), [{"type": "queue-operation", "operation": "enqueue"}, {"type": "attachment", "attachment": {"type": "hook"}}]
    rows += [{"type": "user", "message": {"role": "user", "content": x if isinstance(says, str) else [{"type": "text", "text": f"你在 Orca 里干活。\n\n{x}"}]}} for x in ([says] if isinstance(says, str) else says)]
    rows += [{"type": "assistant", "requestedModel": OPUS, "message": {"id": f"msg_{n}{i}", "type": "message", "role": "assistant", "model": m, "content": [{"type": "text", "text": "好"}], "usage": {"input_tokens": 1, "output_tokens": 1}}} for i, m in enumerate(models)]
    f = put(home / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", str(wt)) / f"0000000{n}-0000-4000-8000-000000000000.jsonl", "".join(json.dumps({**r, "uuid": f"{n}-{i}", "sessionId": str(n), "cwd": str(wt), "timestamp": at}, ensure_ascii=False) + "\n" for i, r in enumerate(rows)))
    os.utime(f, (now, now))


def c5(H, bad, notes):
    s, g = H.green.result(); good, other = opinion(95, True), CARD.replace("{f}", "/tmp/review-9.json")
    strangers = lambda m: [("帮我看看 {f} 里写了什么", [m]), ([other], [m]), (["先等着。", CARD], [m])]  # 没提角色卡的、评别的文件的、后面才说到的
    cases = (("全是指定的模型", [([CARD], [OPUS] * 3)], (), "已评", ""), ("夹着 <synthetic>", [([CARD], [OPUS, "<synthetic>", OPUS])], (), "已评", ""), ("混了一条别的模型", [([CARD], [OPUS, GLM, OPUS])], (), "未评", GLM),
             ("全是别的模型", [([CARD], [SONNET] * 3)], (), "未评", SONNET), ("--model 写了实际用的那个", [([CARD], [SONNET] * 3)], ("--model", SONNET), "已评", ""), ("一段会话都没有", [], (), "未评", ""),
             ("只有不相干的会话", strangers(OPUS), (), "未评", ""), ("评过两遍，新的那遍模型对", [([CARD], [GLM]), ([CARD], [OPUS])], (), "已评", ""), ("评过两遍，新的那遍模型不对", [([CARD], [OPUS]), ([CARD], [GLM])], (), "未评", GLM),
             ("后面还有不相干的会话，用的别的模型", [([CARD], [OPUS]), *strangers(GLM)], (), "已评", ""))
    def case(i, say, logs, more, kind, name):
        b = Bot(TMP / f"c5/{i}", g); f = b.paper()
        for n, (says, models) in enumerate(logs): session(b.at / "u", s.wt, n, says.replace("{f}", str(f)) if isinstance(says, str) else [x.replace("{f}", str(f)) for x in says], models)
        row, _, out = b.review(good, ("--worktree", s.wt, *more)); got = row.get("result", "没记")
        if got != kind: return f"{say}，该记「{kind}」，结果是「{got}」：{cut(out)}"
        if name and name not in json.dumps(row, ensure_ascii=False): return f"{say}，原因里没写实际的模型 {name}：「{cut(row.get('why'))}」"
        if kind == "已评" and ((v := b.next())[0] != "达标" or "模型没核" in v[1]): return f"{say}，next 该说「达标」、不提模型没核，它说「{cut(v[1])}」"
    def unchecked():
        b = Bot(TMP / "c5/unchecked", g); row, _, out = b.review(good, ("--unchecked", "Codex 评的，本机没有记录")); got, (v, text) = json.dumps(row, ensure_ascii=False), b.next()
        if row.get("result") != "已评" or v != "达标": return f"--unchecked 该照收、next 说「达标」，结果是「{row.get('result', '没记')}」「{v}」"
        if lost := [k for k, ok in (("账本", "模型没核" in got or "Codex 评的" in got), ("next", "模型没核" in text)) if not ok]: return f"--unchecked 收下了，{'、'.join(lost)}没标明「模型没核」"
    def neither():
        b = Bot(TMP / "c5/neither", g); row, rc, _ = b.review(good, ())
        if not rc or row: return "--worktree 和 --unchecked 都没给，该报错、不记，它" + (f"记成了「{row.get('result')}」" if row else "退出 0")
    tried(bad, *(lambda i=i, c=c: case(i, *c) for i, c in enumerate(cases)), unchecked, neither)
    if not bad: notes.append(f"{len(cases)} 种会话记录都认对，没核的标明了")


# ---------- 6 since.patch ----------

def c6(H, bad, notes):
    lines = lambda **at: "".join(at.get(f"l{i}", f"第 {i} 行") + "\n" for i in range(1, 31))
    s = Stage("c6", {"shared.txt": lines()}); b, wt = Bot(TMP / "c6/bot"), s.wt; b.new(s); b.judge(wt, 1); commit(wt, {"app.txt": "好的，评过的甲\n"}); b.judge(wt); b.review(opinion(90, True))
    def since(n, out, want, never):
        f = b.home / f"data/loops/task/round-{n:02d}/since.patch"
        if not f.exists(): bad.append(f"第 {n} 轮没写 since.patch"); return
        got = "\n".join(x for x in f.read_text().split("\n") if re.match(r"[+-](?![+-]{2})", x))
        if lost := [x for x in want if x not in got]: bad.append(f"第 {n} 轮的 since.patch 里少了评审以后改的：{'、'.join(lost)}")
        if more := [say for x, say in never.items() if x in got]: bad.append(f"第 {n} 轮的 since.patch 里混进了{'、'.join(more)}")
    commit(wt, {"new.txt": "后改的乙\n"}); since(2, b.judge(wt), ["后改的乙"], {"评过的甲": "评审过的改动"})  # 这一轮没评，下一轮照样从第 1 轮算起
    commit(s.repo, {"shared.txt": lines(l3="基线带来的")}); git(wt, "merge", "-q", "--no-edit", "main"); commit(wt, {"shared.txt": lines(l3="基线带来的", l27="后改的丙")})
    since(3, b.judge(wt), ["后改的乙", "后改的丙"], {"评过的甲": "评审过的改动", "基线带来的": "基线并进来的改动"})
    commit(s.repo, {"app.txt": "坏的，基线也改了这行\n"}); run("git", "-C", wt, "merge", "-q", "--no-edit", "main"); commit(wt, {"app.txt": "好的，两边合起来\n"}); out = b.judge(wt); f = b.home / "data/loops/task/round-04/since.patch"  # 评过的那一行基线也改了：自动搬不过去
    if f.exists() and not f.read_text().strip(): bad.append("评过的那一行跟基线撞了，since.patch 写成了空文件")
    if not f.exists() and not re.search(r"since\.patch|算不出", out) and not bad: bad.append(f"评过的那一行跟基线撞了，没写 since.patch，judge 也没说算不出来：「{cut(out)}」")


# ---------- 7 老账本 ----------

def c7(H, bad, notes):
    b, names, fresh = Bot(TMP / "c7"), [], 0
    for d in sorted((HOME / "data/loops").iterdir()):
        if not (d / "contract.json").is_file(): continue
        if '"findings"' in ((f := d / "ledger.jsonl").is_file() and f.read_text() or "") or re.search(r': "[低中高]"[,}\n]', (d / "contract.json").read_text()): fresh += 1; continue  # 新版评的、新版立的，旧版判不了
        for n in ("contract.json", "ledger.jsonl", "ledger.jsonl.mark"):
            if (d / n).is_file(): (b.home / "data/loops" / d.name).mkdir(parents=True, exist_ok=True); shutil.copy2(d / n, b.home / "data/loops" / d.name / n)
        names.append(d.name)
    if not names: raise Broken(f"{HOME}/data/loops 里一份契约都没有")
    def said(x, name, code):
        try: v, out = x.next(name, code)
        except Missing: raise
        except Faulty as e: return "报错", str(e)
        return v, next(t for t in out.split("\n") if t.startswith(v + "："))
    def same(x, name, say, want=""):
        (v, was), (w, now) = (said(x, name, code) for code in (OLD, NEW))
        if v != w: return f"{say} 旧版说「{v}」，新版说「{w}」：{cut(now)}"
        if "判一次" in was and was != now: return f"{say} 旧版说只差再判一次（{cut(was, 50)}），新版说的不是这个：{cut(now)}"  # 评审那关过了才说得到这句，光比「继续」两个字看不出来
        if want and w != want: return f"{say} 该是「{want}」，新旧都说「{w}」"
    def made(i, score, met, want):
        """旧格式的评审，旧版记的，85 分以上且目标达到才算过。真账本里的工作目录多半不在了，说不到达标。"""
        x = Bot(TMP / f"c7-made/{i}", H.green.result()[1]); x.review({"score": score, "goal_met": met, "evidence": "有", "lesson": "无"}, (), code=OLD); return same(x, "task", f"现编的老评审（{score} 分、目标{'达到' if met else '没达到'}）", want)
    tried(bad, *(lambda n=n: same(b, n, f"老账本 {n}") for n in names), *(lambda i=i, c=c: made(i, *c) for i, c in enumerate(((84, True, "继续"), (85, True, "达标"), (95, False, "继续")))))
    if not bad: notes.append(f"{len(names)} 份老账本、3 份现编的，新旧结论一样" + (f"；{fresh} 份是新版记的，没比" if fresh else ""))


# ---------- 8 文字 ----------

def c8(H, bad, notes):
    text, at, got = (NEW / WORKER).read_text(), 0, []
    while (at := text.find("{", at)) >= 0:
        try: x, end = json.JSONDecoder().raw_decode(text, at)
        except ValueError: at += 1; continue
        got += [x] * ("goal_met" in x); at = end
    def sample():
        if not got: return f"{WORKER} 里没有能直接读的评审 JSON 样例"
        for i, x in enumerate(got):
            row, _, out = Bot(TMP / f"c8/{i}", H.green.result()[1]).review(x)
            if row.get("result") != "已评": return f"{WORKER} 的 JSON 样例，review 读不过：{cut(row.get('why') or out)}"
    tried(bad, sample); old = []
    for f in sorted(x for p in PAGES for x in ([NEW / p] if (NEW / p).is_file() else (NEW / p).rglob("*.md"))):  # 讲老账本照旧规矩判的、说不再看分的，不算
        old += [f"{f.relative_to(NEW)}:{n}" for n, x in enumerate(f.read_text().split("\n"), 1) if re.search(r"(?<![\d.])85(?![\d.%])", x) and re.search("分|评审|达标", x) and not re.search("老|旧|以前|不再|不当|不看", x)]
    old += [f"{p}（闭环图）" for p in FIGURE if not p.endswith(".png") and re.search(r"85\s*分", H.show(p).decode())] + [f"{p}（没重出，图上还是旧字）" for p in FIGURE if p.endswith(".png") and H.show(p) == H.show(p, H.base)]
    if old: bad.append("还拿 85 分当门槛：" + "、".join(old))
    rule = re.search(r"(?m)^- \*\*评审\*\*.*", (NEW / "SOUL.md").read_text())
    if not rule or "风险" not in rule[0]: bad.append("SOUL.md 的「评审」那条没写按风险定")


# ---------- 9 测试全过，只动该动的 ----------

def cases(src):
    """源码里要跑的用例「类.方法」。父类在同一个文件里的，连父类的一起算，跟 skills/_evals/run.py 一个算法。"""
    known, got = {"TestCase": set(), "unittest.TestCase": set()}, set()
    for c in ast.parse(src).body:
        if isinstance(c, ast.ClassDef) and (bases := [known[b] for b in map(ast.unparse, c.bases) if b in known]):
            known[c.name] = set().union(*bases, (n.name for n in c.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_"))); got |= {f"{c.name}.{k}" for k in known[c.name]}
    return got


def c9(H, bad, notes):
    if extra := [p for p in H.changed if p not in ALLOWED and not re.fullmatch(r"docs/concepts/.+\.md|skills/_evals/test_\w+\.py|tests/.+", p)]: bad.append(f"动了不该动的 {len(extra)} 个：" + "、".join(extra[:10]))
    files = lambda rev: [x for x in H.must("ls-tree", "-r", "--full-tree", "--name-only", rev, EVALS, "tests/").decode().split() if re.search(r"/test_\w+\.py$", x)]; now = {f: cases(H.show(f)) for f in files(H.head)}
    for f in files(H.base):
        if (n := len(now.get(f, ()))) < (was := len(cases(H.show(f, H.base)))): bad.append(f"{f} 从 {was} 项少到 {n} 项")
    QUICK.wait(); code, start = TMP / "tests", time.time(); H.export(H.head, code, WANT); old = code / "data/repos/maxwell.git"; run("git", "init", "-q", "--bare", old, must=True)  # 有几条测试要拿旧版规则来比，照 CI 给它备一份；对象不拷，只指到工作区那个仓库
    put(old / "objects/info/alternates", H.must("rev-parse", "--path-format=absolute", "--git-path", "objects").decode()); put(old / "refs/remotes/origin/main", H.base + "\n")
    def routes():
        rc, out = run(PY, "-B", "-m", "unittest", "discover", "-s", "tests", "-t", "tests", cwd=code, env=TESTENV); n = re.search(r"Ran (\d+) tests? in", out)
        if rc or not n or not int(n[1]) or not re.search(r"\nOK\s*$", out): bad.append(f"tests/ 没过：{tail(out)}")
    def scripts():
        rc, out = run(PY, "-I", "-B", code / EVALS / "run.py", "--max-skips", "0", cwd=code, env=TESTENV, timeout=1500); lost, n = re.findall(r"(?m)^没过  (\S+) (\S+)$", out), re.search(r"(?m)^(\d+) 项，\d+ 项没过", out)
        if not n: bad.append(f"脚本测试没跑起来：{tail(out)}"); return
        if skipped := re.findall(r"(?m)^跳过  \S+ (\S+)$", out): bad.append(f"跳过了 {len(skipped)} 项：" + "、".join(skipped[:8]))
        again = [x for x, ok in zip(lost, together(*(lambda f=f, c=c: not run(PY, "-I", "-B", code / EVALS / f, c, cwd=code, env=TESTENV, timeout=600)[0] for f, c in lost[:16]))) if not ok] + lost[16:]  # 机器忙时偶尔有挤红的，单独再跑一遍，还红才算
        if again: bad.append(f"测试没过 {len(again)} 项：" + "、".join(f"{f} {c}" for f, c in again[:8]))
        elif rc and not lost and not skipped: bad.append(f"run.py 退出 {rc}：{tail(out)}")
        want = sum(len(v) for f, v in now.items() if f.startswith(EVALS)); notes.append(f"脚本测试 {n[1]} 项{'' if again else '全过'}，{time.time() - start:.0f} 秒" + (f"，{len(lost) - len(again)} 项头一遍没过、单独再跑过了" if len(lost) > len(again) else ""))
        if int(n[1]) != want: bad.append(f"该跑 {want} 项，只跑了 {n[1]} 项")
    together(routes, scripts); notes.append(f"改了 {len(H.changed)} 个文件")


ITEMS = [("过关条件，分数不当门槛", c1), ("意见的结果和 reviews 汇总", c2), ("风险三档", c3), ("满 3 次评审就停", c4), ("核模型", c5), ("since.patch 只有评审以后的改动", c6), ("老账本的结论不变", c7), ("规矩、说明页和闭环图的文字", c8), ("测试全过，只动该动的", c9)]


def item(i, H):
    """跑一项，回 (有没有没过的, 验成没有, 打出来的那一行)。"""
    title, f = ITEMS[i - 1]; bad, notes, start = [], [], time.time()
    try: f(H, bad, notes)
    except Faulty as e: bad.append(str(e))
    except Exception as e:
        if not isinstance(e, Broken): traceback.print_exc()
        return bool(bad), False, f"⚠️ {i} {title}：没验成：{e if isinstance(e, Broken) else f'{type(e).__name__}: {cut(e, 300)}'}" + "".join(f"；另外没过：{x}" for x in bad)
    return bool(bad), True, f"{'❌' if bad else '✅'} {i} {title}：{'没过：' + '；'.join(bad) if bad else '过'}" + "".join(f"；{x}" for x in notes) + f"（{time.time() - start:.0f} 秒）"


def main():
    if any(a not in map(str, range(1, len(ITEMS) + 1)) for a in sys.argv[1:]): print(__doc__, file=sys.stderr); return 2
    want = sorted(set(map(int, sys.argv[1:]))) or [*range(1, len(ITEMS) + 1)]; (TMP / "t").mkdir()
    put(TMP / "gitconfig", "[user]\n\tname = check\n\temail = check@example.invalid\n[init]\n\tdefaultBranch = main\n[commit]\n\tgpgsign = false\n")
    H = Head(); print(f"验的是 {H.head[:9]}，基线 {H.base[:9]}" + (f"；工作区里还有 {H.dirty} 处没提交的，没验" if H.dirty else ""), flush=True)
    with cf.ThreadPoolExecutor(len(ITEMS) + 1) as ex:
        if {1, 2, 4, 5, 7, 8} & {*want}: H.green = ex.submit(green)
        jobs = {i: ex.submit(item, i, H) for i in want}; quick = [f for i, f in jobs.items() if i != 9]
        threading.Thread(target=lambda: (cf.wait(quick), QUICK.set()), daemon=True).start()
        got = []
        for f in jobs.values(): got.append(f.result()); print(got[-1][2], flush=True)
    lost, broken = sum(b for b, _, _ in got), sum(not ok for _, ok, _ in got)
    print((f"只跑了第 {'、'.join(map(str, want))} 项：" if len(want) < len(ITEMS) else "") + ("，".join([f"{lost} 项没过"] * bool(lost) + [f"{broken} 项没验成"] * bool(broken)) or "全部通过") + f"，用时 {time.time() - START:.0f} 秒", flush=True)
    return 2 if broken else 1 if lost else 0


def cleanup():
    for p in list(LIVE): kill(p)
    shutil.rmtree(TMP, ignore_errors=True)


if __name__ == "__main__":
    atexit.register(cleanup)
    for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP): signal.signal(s, lambda n, _: (cleanup(), os._exit(128 + n)))
    try: sys.exit(main())
    except Broken as e: print(f"没验成：{e}", file=sys.stderr); sys.exit(2)
