"""几处小毛病的自测：python3 -I test_small_fixes.py。全用临时目录，不碰真的语料库和仓库。"""
import atexit, contextlib, datetime as dt, hashlib, importlib.util, io, json, os, pathlib, re, runpy, shlex, shutil, subprocess, sys, tempfile, types, unittest, unittest.mock, urllib.parse

HOME = pathlib.Path(tempfile.mkdtemp(prefix="maxwell-fix-")).resolve(); os.environ["MAXWELL_HOME"] = str(HOME)
atexit.register(shutil.rmtree, HOME, ignore_errors=True)  # 临时家目录跑完就删
sys.dont_write_bytecode = True
os.environ["GIT_CONFIG_GLOBAL"] = "/dev/null"  # 不用跑测试那个人的 git 设置：签名和钩子会让提交失败
SKILLS = pathlib.Path(__file__).resolve().parents[1]


def mod(path):
    spec = importlib.util.spec_from_file_location(pathlib.Path(path).stem, SKILLS / path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    return m


loop = mod("action/scripts/loop.py")


def sh(cwd, *args):
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def quiet(fn, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = fn(*a, **k)
    return code or 0, out.getvalue()


def write(root, files):
    for name, text in files.items():
        f = root / name; f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(text) if isinstance(text, bytes) else f.write_text(text)


Plain = unittest.TestCase


class Task(Plain):
    """一个仓库、一个工作目录、一份契约。REMOTE 为真时仓库有远端 origin。"""
    REMOTE = False
    FILES = {"app.txt": "坏的\n", "scripts/check.sh": "grep -q 好的 app.txt\n"}

    def setUp(self):
        self.d = pathlib.Path(tempfile.mkdtemp(dir=HOME))
        self.repo, self.wt, self.bare = self.d / "repo", self.d / "wt", self.d / "origin.git"
        self.repo.mkdir()
        sh(self.repo, "git", "init", "-q", "-b", "main"); self.identify(self.repo)
        write(self.repo, self.FILES); sh(self.repo, "git", "add", "-A", "-f"); sh(self.repo, "git", "commit", "-qm", "base")
        if self.REMOTE:
            sh(self.d, "git", "init", "-q", "--bare", "-b", "main", str(self.bare))
            sh(self.repo, "git", "remote", "add", "origin", str(self.bare)); sh(self.repo, "git", "push", "-q", "origin", "main")
            sh(self.repo, "git", "fetch", "-q", "origin")
        sh(self.repo, "git", "worktree", "add", "-q", "-b", "work", str(self.wt))
        self.name = "t" + self.d.name[-6:].replace("_", "x")

    def identify(self, repo):
        sh(repo, "git", "config", "user.email", "t@example.com"); sh(repo, "git", "config", "user.name", "t")

    def new(self, check="bash scripts/check.sh", name=None, base=None, protect=(), opened=None, risk="高", **more):
        a = types.SimpleNamespace(name=name or self.name, repo=str(self.repo), base=base or ("origin/main" if self.REMOTE else "main"),
                                  goal="改好", out="别的", check=check, protect=list(protect), rounds=10, usd=40.0, until=None, risk=risk, **more)
        if opened is not None: a.open = list(opened)
        code, out = quiet(loop.new, a)
        self.digest = out.split("契约指纹 ")[1][:12]
        return out

    def judge(self, wt=None, digest=None, name=None, timeout=120):
        return quiet(loop.judge, types.SimpleNamespace(name=name or self.name, worktree=str(wt or self.wt), digest=self.digest if digest is None else digest, timeout=timeout))

    def review(self, score=90, met=True, findings=(), n=None, **how):
        """记第 n 轮的评审，不写就是刚判过的那轮。"""
        f = self.d / f"review-{sum(r['kind'] == 'judge' for r in self.rows()) if n is None else n}.json"; f.write_text(json.dumps({"score": score, "goal_met": met, "findings": list(findings), "evidence": "有", "lesson": "无"}))
        return quiet(loop.review, types.SimpleNamespace(name=self.name, file=str(f), **(how or {"worktree": None, "unchecked": "测试里手写的"})))

    def found(self, level="必改"):
        return {"level": level, "where": "app.txt:1", "what": "没改对", "proof": "读出来的", "evidence": "原句", "same": "无"}

    def mark(self, *notes, round=1):
        return quiet(loop.outcome, types.SimpleNamespace(name=self.name, round=round, note=list(notes)))

    def judged(self, text):
        """改成 text 提交，判一次要过。"""
        (self.wt / "app.txt").write_text(text); sh(self.wt, "git", "commit", "-qam", "fix"); code, out = self.judge(); self.assertEqual(code, 0, out)

    def blocked(self, *said):
        """next 不说达标，也没停，话里有 said 这几句。"""
        code, out = self.next(); self.assertEqual(code, 0, out); self.assertNotIn("达标", out)
        for x in said: self.assertIn(x, out)
        return out

    def next(self):
        return quiet(loop.next_, types.SimpleNamespace(name=self.name))

    def cost(self, usd=0.1):
        return quiet(loop.cost, types.SimpleNamespace(name=self.name, usd=usd, worktree=None))

    def recheck(self, **k):
        a = types.SimpleNamespace(**{"name": self.name, "why": "改过", "allow": [], "out": None, "usd": None, "rounds": None, **k})
        _, out = quiet(loop.recheck, a); self.digest = out.split("契约指纹 ")[1].split("→ ")[1][:12]
        return out

    def rows(self):
        return loop.ledger(self.name)

    def merge_base_change(self, files):
        """基线分支前进一步（有远端就推上去），工作分支并进来。"""
        write(self.repo, files); sh(self.repo, "git", "add", "-A", "-f"); sh(self.repo, "git", "commit", "-qm", "upstream")
        if self.REMOTE: sh(self.repo, "git", "push", "-q", "origin", "main")
        sh(self.wt, "git", "merge", "-q", "--no-edit", "main")

    def passed(self):
        """改好、判过、评审过：next 说达标。"""
        self.new(); self.assertEqual(self.judge()[0], 1); (self.wt / "app.txt").write_text("好的\n"); sh(self.wt, "git", "commit", "-qam", "fix")
        self.assertEqual(self.judge()[0], 0); self.review(); code, out = self.next(); self.assertIn("达标", out); return out


TestCase = Task  # run.py 照「class X(TestCase)」这一行找测试组；上面的底座没有用例，写法故意对不上


class Seal(TestCase):
    """账本改过认得出。"""

    def ledger_file(self):
        return loop.folder(self.name) / "ledger.jsonl"

    def stops(self, what):
        """读账本的几条路都要停下来，点名是哪个文件。"""
        for call in (self.next, self.cost, self.judge, self.review, lambda: self.recheck(usd=99.0)):
            with self.assertRaisesRegex(SystemExit, "ledger.jsonl", msg=what): call()

    def test_改删插都认得出(self):
        self.new(); self.judge(); self.cost(); self.cost(0.2); f = self.ledger_file(); was = f.read_bytes()
        lines = was.decode().splitlines(True)
        for what, text in (("改一行", was.decode().replace('"add": 0.1', '"add": 0.0')), ("删最后一行", "".join(lines[:-1])), ("删中间一行", lines[0] + lines[-1]),
                           ("插一行", "".join(lines) + '{"at": "2026-01-01T00:00:00", "kind": "cost", "add": -40}\n'), ("整份清空", ""), ("写坏", was.decode() + "不是 json\n")):
            f.write_text(text); self.stops(what); f.write_bytes(was); self.assertEqual(self.next()[0], 0, what)
        f.unlink(); self.stops("整份删掉")

    def test_记号文件删了也认得出(self):
        self.new(); self.judge(); self.cost(); f = self.ledger_file()
        for m in f.parent.glob(f.name + ".*"): m.unlink()
        self.stops("记号没了、账本里有带记号的行")

    def test_旧账本照读照写_写过一次以后旧行也认得出(self):
        self.new(); f = self.ledger_file()
        f.write_text('{"at": "2026-12-01T10:00:00", "kind": "cost", "add": 1.0}\n{"at": "2026-12-01T11:00:00", "kind": "cost", "add": 2.0}\n')
        self.assertEqual(self.next()[0], 0); self.assertEqual(len(self.rows()), 2)
        self.cost(3.0); self.assertEqual([r["add"] for r in self.rows()], [1.0, 2.0, 3.0]); self.assertEqual(self.next()[0], 0)
        was = f.read_bytes(); f.write_text(was.decode().replace('"add": 1.0', '"add": 0.0')); self.stops("旧行被改")
        f.write_bytes(was); f.write_text("".join(was.decode().splitlines(True)[1:])); self.stops("旧行被删")

    def test_评审里带特殊换行符照样读得出(self):
        self.new(); self.judge(); self.judged("好的\n"); f = self.d / "review-1.json"
        f.write_text(json.dumps({"score": 90, "goal_met": True, "findings": [], "evidence": "原句\u2028下一段\u2029再下\x85完", "lesson": "无"}, ensure_ascii=False))
        quiet(loop.review, types.SimpleNamespace(name=self.name, file=str(f), worktree=None, unchecked="测试里手写的"))
        self.assertEqual(self.next()[0], 0); self.cost(); self.assertEqual([r["kind"] for r in self.rows()], ["baseline", "judge", "review", "cost"])

    def test_隔离记录也认得出(self):
        self.new(); self.fence(); f = loop.FENCES; was = f.read_bytes()
        for text in ("", was.decode().replace('"sha": "', '"sha": "0')):
            f.write_text(text)
            for call in (self.judge, self.fence):
                with self.assertRaisesRegex(SystemExit, "fences.jsonl"): call()
        f.write_bytes(was); self.assertEqual(self.judge()[0], 1)

    def fence(self):
        (HOME / ".claude").mkdir(exist_ok=True); (HOME / ".claude/settings.json").write_text('{"permissions": {"deny": []}}')
        return quiet(loop.fence, types.SimpleNamespace(worktree=str(self.wt), allow_claude=False))

    def test_几个会话同时写不误报_挪到别处也读得出(self):
        self.new(); script = SKILLS / "action/scripts/loop.py"
        runs = [subprocess.Popen([sys.executable, "-I", "-B", str(script), "cost", self.name, "--usd", "0.01"], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True) for _ in range(12)]
        self.assertEqual([(p.wait(), p.stderr.read()) for p in runs], [(0, "")] * 12)
        self.assertEqual(len(self.rows()), 12); self.assertEqual(self.next()[0], 0)
        other = pathlib.Path(tempfile.mkdtemp(dir=HOME)).resolve(); shutil.copytree(loop.ROOT, other / "data/loops")  # 原样拷到另一个家目录，像推上去再拿回来
        r = subprocess.run([sys.executable, "-I", "-B", str(script), "next", self.name], capture_output=True, text=True, env={**os.environ, "MAXWELL_HOME": str(other)})
        self.assertEqual(r.returncode, 0, r.stderr); self.assertNotIn("记号", r.stderr)


class Marks(TestCase):
    """评审提的必改，标了结果才不挡。"""
    SAME = "第 1 轮第 1 条标了「修了」，内容跟评过的那份一样"

    def test_写高的_必改没修一直挡着_修完再判通过就达标(self):
        self.new(); self.judge(); self.judged("好的\n"); self.review(met=False, findings=[self.found("可不改"), self.found()])
        self.blocked("第 1 轮第 2 条还没标结果"); self.judged("好的，改过\n")
        self.assertNotIn("第 1 轮第 1 条", self.blocked("第 1 轮第 2 条还没标结果"), "可不改的不用标")  # 改了没标，照样挡着
        self.mark("2 修了"); out = self.next()[1]; self.assertIn("达标", out); self.assertNotIn("还差评审", out)

    def test_写中的_只提交_只并基线_改了又改回来_都不算修了(self):
        self.new(risk="中"); self.judge(); (self.wt / "app.txt").write_text("好的\n"); self.assertEqual(self.judge()[0], 0)  # 没提交就判
        self.review(score=40, met=False, findings=[self.found()]); self.mark("1 修了"); self.blocked("第 1 轮第 1 条标了「修了」，改完还没判过一次通过")
        sh(self.wt, "git", "commit", "-qam", "fix"); self.assertEqual(self.judge()[0], 0); self.blocked(self.SAME)
        self.merge_base_change({"other.txt": "基线的\n"}); self.assertEqual(self.judge()[0], 0); self.blocked(self.SAME)
        self.judged("好的，改过\n"); self.assertIn("达标", self.next()[1])
        self.judged("好的\n"); self.blocked(self.SAME)

    def test_写高的_标了修了_内容没改不算(self):
        self.new(); self.judge(); self.judged("好的\n"); self.review(findings=[self.found(), self.found()])
        self.mark("1 判错了：看漏了一行"); self.blocked("第 1 轮第 2 条还没标结果")
        self.mark("2 修了"); self.blocked("第 1 轮第 2 条标了「修了」，改完还没判过一次通过"); self.assertEqual(self.judge()[0], 0)
        self.blocked("第 1 轮第 2 条标了「修了」，内容跟评过的那份一样")  # 只是又判了一次
        self.judged("好的，改过\n"); out = self.next()[1]; self.assertIn("达标", out); self.assertIn("判错了：看漏了一行", out)


class Verdict(TestCase):
    """评审这一关的别的几样：次数、风险、模型、since.patch、汇总。"""

    def test_评过一次再记就拒收_未评的能重评(self):
        self.new(); self.judge(); self.judged("好的\n"); self.assertEqual(self.review(score=200)[0], 1); self.assertEqual(self.rows()[-1]["result"], "未评")
        self.blocked("还差评审"); self.review(findings=[self.found()]); self.assertEqual(self.rows()[-1]["result"], "已评"); self.judged("好的，改过\n"); was = self.rows()
        for n in (1, 2):  # 同一轮、后一轮都不收，账本一行没多
            with self.assertRaisesRegex(SystemExit, "一件活只评一次，改完拿评审给的复现跑一遍"): self.review(n=n)
        self.assertEqual(self.rows(), was); self.assertEqual(self.next()[0], 0)

    def test_碰到高风险文件_写低也按高(self):
        for f in ("skills/influence/scripts/public_check.py", "repo.py", "a/loop.py", "patrol.py", "a/web.py", "sandbox.py", ".claude/agents/reviewer.md", "a/.github/workflows/ci.yml", "settings.json", "a/settings.local.json",
                  "skills/internalization/public-corpus.txt", "data/public-ok.txt", "data/private-cleared.json"): self.assertTrue(loop.RISKY.search(f), f)
        for f in ("app.txt", "docs/loop.md", "my_loop.py", "settings/a.json", "a/data/public-ok.txt", "claude/a.md"): self.assertFalse(loop.RISKY.search(f), f)
        self.new(risk="低"); self.judge(); write(self.wt, {"tools/loop.py": "x\n"}); sh(self.wt, "git", "add", "tools/loop.py"); self.judged("好的\n")
        self.blocked("还差评审", "tools/loop.py，按高算")

    def test_写低的不用评审(self):
        self.new(risk="低"); self.judge(); self.judged("好的\n"); out = self.next()[1]; self.assertIn("达标", out); self.assertIn("自己把 diff 看一遍", out)

    def test_写中写高都只评一轮_改完不用再评(self):
        for risk in ("中", "高"):
            with self.subTest(risk):
                self.name += "m" if risk == "中" else "h"; sh(self.wt, "git", "reset", "-q", "--hard", "main")
                self.new(risk=risk); self.judge(); self.judged("好的\n"); self.blocked("还差评审"); self.review(); self.assertIn("达标", self.next()[1])
                self.judged("好的，改过\n"); self.assertIn("达标", self.next()[1])

    def test_模型不对_交的是旧文件_都记未评(self):
        self.new(); self.judge(); self.judged("好的\n"); logs = self.d / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", str(self.wt.resolve()))
        def talk(name, model, minutes):
            """一段评审会话，minutes 分钟以后开的（负的是以前）。"""
            at = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=minutes)).isoformat(timespec="milliseconds").replace("+00:00", "Z")
            says = {"user": {"content": "照 reviewer.md 的评法评，写到 review-1.json"}, "assistant": {"model": model}}
            write(logs, {f"{name}.jsonl": "".join(json.dumps({"type": k, "timestamp": at, "message": m}) + "\n" for k, m in says.items())})
        def told():
            """现在交一份，账本里怎么记的。"""
            self.review(worktree=str(self.wt), unchecked=None, model="claude-opus-5-6"); r = self.rows()[-1]; return r["result"], r.get("why", "")
        with unittest.mock.patch.dict(os.environ, {"HOME": str(self.d)}):
            talk("a", "glm-5.4", -20); got, why = told(); self.assertEqual(got, "未评"); self.assertIn("glm-5.4", why)
            talk("b", "claude-opus-5-6", 10); got, why = told(); self.assertEqual(got, "未评"); self.assertIn("旧文件", why)  # 换了新会话，它还没交
            talk("b", "claude-opus-5-6", -10); self.assertEqual(told()[0], "已评")  # 两次「未评」都不算一次

    def test_since_patch只有评审以后的改动(self):
        self.new(); self.judge(); self.judged("好的，评过的\n"); self.review(); self.merge_base_change({"other.txt": "基线带来的\n"})
        write(self.wt, {"new.txt": "后改的\n"}); sh(self.wt, "git", "add", "new.txt"); sh(self.wt, "git", "commit", "-qm", "more"); self.judge()
        got = (loop.folder(self.name) / "round-02/since.patch").read_text(); self.assertIn("+后改的", got)
        for x in ("评过的", "基线带来的"): self.assertNotIn(x, got)

    def test_reviews把全部账本汇总(self):
        with unittest.mock.patch.object(loop, "ROOT", self.d / "loops"):  # 别的用例的账本不掺进来
            self.new(); self.judge(); self.judged("好的\n"); self.review(findings=[self.found("必改" if i % 2 else "可不改") for i in range(10)])
            self.mark("1 修了", "2 修了", "3 修了", "4 判错了：看漏了", "5 判错了：看漏了", "6 不重要：没人用")
            loop.note(self.name, kind="review", round=1, result="已评", score=90, met=True)  # 老评审没有逐条意见，不算
            shutil.copytree(loop.ROOT / self.name, loop.ROOT / "again")
            self.assertIn("评审 2 轮，意见 20 条：修了 6，判错了 4，不重要 2，没标 8（其中必改 4）", quiet(loop.tally, None)[1])

    def test_两个评审合成一条(self):
        self.new(); self.judge(); self.judged("好的\n")
        a, b = self.d / "review-1.json", self.d / "review-1b.json"
        for f, score, met, n in ((a, 90, True, 1), (b, 60, False, 2)): f.write_text(json.dumps({"score": score, "goal_met": met, "findings": [self.found()] * n, "evidence": "有", "lesson": "无"}))
        code, out = quiet(loop.review, types.SimpleNamespace(name=self.name, file=str(a), second=str(b), worktree=None, unchecked="测试里手写的"))
        row = self.rows()[-1]; self.assertEqual((row["score"], row["met"], [f["n"] for f in row["findings"]]), (60, False, [1, 2, 3]), out)
        self.mark("1 修了"); self.blocked("还没标结果")

    def test_reviews数复查只评一次(self):
        with unittest.mock.patch.object(loop, "ROOT", self.d / "loops"):
            self.new(); self.judge(); self.judged("好的\n")
            loop.note(self.name, kind="review", round=1, result="已评", score=90, met=True, findings=[{"n": 1, **self.found()}], model="claude-sonnet-5-6")
            loop.note(self.name, kind="merged", pr="1", merged_at="2027-01-03T00:00:00Z")
            quiet(loop.escaped, types.SimpleNamespace(name=self.name, what="丢数据"))
            out = quiet(loop.tally, None)[1]
            self.assertIn(f"现在 1 件）：首次评审{self.name} 必改 1；合进去以后冒出来的主线毛病 1 处", out); self.assertNotIn("超过 1 处", out)
            quiet(loop.escaped, types.SimpleNamespace(name=self.name, what="又一处")); self.assertIn("超过 1 处：把第二次评审加回来", quiet(loop.tally, None)[1])


class Fence(unittest.TestCase):
    def test_编辑家目录整棵树被拦(self):
        (HOME / ".claude").mkdir(exist_ok=True); (HOME / ".claude/settings.json").write_text('{"permissions": {"deny": ["Bash(rm *)"]}}')
        deny = json.loads(loop.rules())["permissions"]["deny"]
        self.assertIn(f"Edit(/{HOME}/**)", deny); self.assertIn("Bash(rm *)", deny)


class Base(TestCase):
    """基线只认远端真有的提交。"""
    REMOTE = True

    def cheat(self):
        """工作分支里改验收脚本并提交，回这个提交。"""
        self.new(); (self.wt / "scripts/check.sh").write_text("exit 0\n"); sh(self.wt, "git", "commit", "-qam", "cheat")
        return sh(self.wt, "git", "rev-parse", "HEAD")

    def voided(self, what):
        code, out = self.judge(); self.assertEqual(code, 3, (what, out)); self.assertIn("scripts/check.sh", out, what)

    def test_叫_origin_main_的_tag_顶不掉(self):
        mine = self.cheat(); sh(self.wt, "git", "tag", "origin/main", mine); self.voided("tag")

    def test_挪远端跟踪引用顶不掉(self):
        mine = self.cheat(); sh(self.wt, "git", "update-ref", "refs/remotes/origin/main", mine); self.voided("update-ref")

    def test_git_replace_换提交换文件都不认(self):
        mine = self.cheat(); base = sh(self.repo, "git", "rev-parse", "origin/main")
        sh(self.wt, "git", "replace", base, mine); self.voided("换提交"); sh(self.wt, "git", "replace", "-d", base)
        old, new = (sh(self.wt, "git", "rev-parse", f"{rev}:scripts/check.sh") for rev in (base, mine))
        sh(self.wt, "git", "replace", old, new); self.voided("换文件")

    def test_远端地址改了作废(self):
        self.cheat(); fake = self.d / "fake.git"; sh(self.d, "git", "clone", "-q", "--bare", str(self.wt), str(fake)); sh(fake, "git", "update-ref", "refs/heads/main", sh(self.wt, "git", "rev-parse", "HEAD"))
        sh(self.wt, "git", "remote", "set-url", "origin", str(fake)); code, out = self.judge(); self.assertEqual(code, 3, out)

    def test_远端连不上就停_不占轮次(self):
        self.new(); self.judge(); n = len(self.rows()); self.bare.rename(self.d / "gone.git")
        (self.wt / "app.txt").write_text("好的\n")
        with self.assertRaisesRegex(SystemExit, "连不上"): self.judge()
        self.assertEqual(len(self.rows()), n)
        (self.d / "gone.git").rename(self.bare); self.assertEqual(self.judge()[0], 0)

    def test_立契约记远端现在的提交(self):
        other = self.d / "other"; sh(self.d, "git", "clone", "-q", str(self.bare), str(other)); self.identify(other)
        (other / "new.txt").write_text("1\n"); sh(other, "git", "add", "."); sh(other, "git", "commit", "-qm", "别人推的"); sh(other, "git", "push", "-q", "origin", "main")
        self.new(); self.assertEqual(loop.load(self.name)[0]["base"], sh(other, "git", "rev-parse", "HEAD"))

    def test_从更早的提交切的分支要先并基线(self):
        for text in ("grep -q . app.txt\n", "grep -q 好的 app.txt  # 严\n"):  # 先有一版弱的验收，后来收严了
            (self.repo / "scripts/check.sh").write_text(text); sh(self.repo, "git", "commit", "-qam", "check"); sh(self.repo, "git", "push", "-q", "origin", "main")
        self.new(); clean = self.d / "clean"; sh(self.repo, "git", "worktree", "add", "-q", "--detach", str(clean), "main"); self.assertEqual(self.judge(wt=clean)[0], 1)
        sh(self.wt, "git", "reset", "-q", "--hard", "main~1"); write(self.wt, {"other.txt": "1\n"}); sh(self.wt, "git", "add", "."); sh(self.wt, "git", "commit", "-qm", "mine")
        n = len(self.rows())
        with self.assertRaisesRegex(SystemExit, "基线.*并进来"): self.judge()
        self.assertEqual(len(self.rows()), n)
        sh(self.wt, "git", "merge", "-q", "--no-edit", "origin/main"); self.assertEqual(self.judge()[0], 1)

    def test_远端没有的提交和本机分支当不了基线(self):
        sh(self.wt, "git", "commit", "-q", "--allow-empty", "-m", "本机的"); mine = sh(self.wt, "git", "rev-parse", "HEAD")
        for n, base in enumerate((mine, "work", "main", "HEAD")):
            with self.assertRaises(SystemExit, msg=base): self.new(name=f"{self.name}{n}", base=base)
            self.assertFalse(loop.folder(f"{self.name}{n}").exists(), base)
        self.new(base=sh(self.repo, "git", "rev-parse", "origin/main")); self.assertEqual(self.judge()[0], 1)


class Patch(TestCase):
    """给评审的补丁看得全、不掺别的。"""
    REMOTE = True
    FILES = {**Task.FILES, ".gitattributes": "*.lock -diff\n*.txt binary\n*.dat binary\n", "deps.lock": "a\n", "pic.bin": b"\x89PNG\x00\x01old"}

    def diff(self):
        return (loop.folder(self.name) / "round-01/diff.patch").read_bytes()

    def test_并过基线只含自己的改动(self):
        self.new(); (self.wt / "app.txt").write_text("好的\n"); sh(self.wt, "git", "commit", "-qam", "mine")
        self.merge_base_change({"theirs.txt": "别人的\n"}); code, out = self.judge(); self.assertEqual(code, 0, out)
        self.assertIn("改动 1 个文件", out); text = self.diff().decode(); self.assertIn("+好的", text); self.assertNotIn("别人的", text)

    def test_标成不看的文本照样写内容_二进制只写一行(self):
        self.new(); write(self.wt, {"app.txt": "好的\n", "deps.lock": "换过的依赖\n", "new.dat": "新的文本\n", "pic.bin": b"\x89PNG\x00\x02new", "add.bin": b"\x00\x01\x02add"})
        sh(self.wt, "git", "add", "-A"); self.assertEqual(self.judge()[0], 0); text = self.diff().decode("utf-8", "replace")
        for want in ("+好的", "+换过的依赖", "+新的文本"): self.assertIn(want, text)
        for name in ("pic.bin", "add.bin"): self.assertEqual(sum(name in line for line in text.splitlines()), 1, (name, text))
        self.assertNotIn("\x00", text)


class Mentions(TestCase):
    """验收命令里提到的仓库文件都护得住。"""
    FILES = {**Task.FILES, "sub/run.sh": "exit 0\n", ".hidden/check.sh": "exit 0\n", "src/a.py": "1\n", "tests/test_a.py": "1\n", "docs/x.md": "1\n", "apps/web/package.json": "{}\n", "apps/web/tests/a.test.ts": "1\n", "apps/web/tests/b.test.ts": "1\n", "my dir/run it.sh": "exit 0\n"}

    def protect(self, check, **k):
        name = f"{self.name}{len(list(loop.ROOT.glob(self.name + '*')))}"
        self.new(check=check, name=name, **k)
        return loop.load(name)[0]["protect"]

    def stopped(self, what, *cmds):
        for cmd in cmds:
            self.assertEqual(subprocess.run(["bash", "-n", "-c", cmd]).returncode, 0, cmd)
            with self.assertRaisesRegex(SystemExit, what, msg=cmd): self.protect(cmd)
        self.assertFalse(list(loop.ROOT.glob(self.name + "*")))

    def test_注释里有撇号的命令停下(self):
        self.stopped("注释.*写成脚本", "bash scripts/check.sh  # don't skip", "bash scripts/check.sh # 不跑 src/a.py")

    def test_带注释的命令停下_不是注释的井号照立(self):
        run = "bash scripts/check.sh"
        self.stopped("注释", f"# 说明\n{run}", f"{run};# 说明", f"true &&# 说明\n{run}", f"cd sub  # cd into the package first\nbash run.sh",
                     f"# don't\necho \"a=b\"; {run}  # it's")
        for cmd in (f"echo a#b; {run}", f"echo '#' \"x # y\"; {run}", f"echo $# ${{#HOME}}; {run}", f"{run} --grep='#12'"):
            self.assertIn("scripts/check.sh", self.protect(cmd), cmd)

    def test_引号和井号怎么套_点名的一个不少(self):
        run = "bash scripts/check.sh"
        # 照注释算的：真注释，加上套两层引号、转义空格、续行、heredoc 里的井号
        self.stopped("注释", f'x="$(echo "a #b")"; {run}', f'test -z "$(grep -n "  # TODO" src/a.py)" && {run}', f"echo a\\ #b; {run}", f"echo a\\\n#b; {run}",
                     f"cat <<EOF >/dev/null\n# 见 src/a.py\nEOF\n{run}", f"{run}  # it's fine", f"bash sub/run.sh\n# it's 说明\n{run}")
        for cmd in (f"echo ${{#HOME}}; {run}", f"echo $#; {run}", f"echo '# 不是注释'; {run}"):
            self.assertIn("scripts/check.sh", self.protect(cmd), cmd)

    def test_有反斜杠的切不动就停下(self):
        self.stopped("注释", "echo a\\ #b; bash scripts/check.sh\n:  # it's fine")

    def test_大括号展开里套引号的切不动就停下(self):
        self.stopped("注释", 'x="${y:-"a #b"}"; bash scripts/check.sh # it\'s fine')

    def test_heredoc_里的井号停下时提示说到它(self):
        self.stopped("heredoc 里的", "cat <<EOF >/dev/null\n## Title\nEOF\nbash scripts/check.sh")

    def test_cd_引号_等号怎么混_文件名在就护上(self):
        write(self.repo, {"check.sh": "exit 0\n", "sub/check.sh": "exit 0\n"}); sh(self.repo, "git", "add", "-A"); sh(self.repo, "git", "commit", "-qm", "two")
        for cmd, *files in (("bash -c 'echo \"a=b\"; bash check.sh'", "check.sh"), ('echo "mode=ci"; bash scripts/check.sh', "scripts/check.sh"),
                            ('bash check.sh --k "v=1"', "check.sh"), ('echo "a=b" && bash check.sh "y\'s"', "check.sh"),
                            ("pushd sub >/dev/null; bash run.sh; popd >/dev/null; bash check.sh", "sub/run.sh", "check.sh"),
                            ("cd sub && bash run.sh; cd - && bash check.sh", "sub/run.sh", "check.sh"),
                            ("echo cd sub; bash check.sh", "check.sh"), ('echo "先 cd sub"; bash check.sh', "check.sh"),
                            ("bash sub/{run,check}.sh", "sub/run.sh", "sub/check.sh"), ('bash "$PWD/sub/run.sh"', "sub/run.sh"),
                            ('bash "$(pwd)/sub/run.sh"', "sub/run.sh"), ("bash sc\\\nripts/check.sh", "scripts/check.sh")):
            self.assertEqual(subprocess.run(["bash", "-n", "-c", cmd]).returncode, 0, cmd)
            self.assertLessEqual(set(files), set(self.protect(cmd)), cmd)
        self.refused('bash "sub/$F"', "sub/*"); self.refused('bash "${D}/run.sh"', "*/run.sh")  # 变量拼出来的当通配

    def refused(self, check, *named):
        name = self.name + "x"
        with self.assertRaises(SystemExit, msg=check) as e: self.new(check=check, name=name)
        for n in named: self.assertIn(n, str(e.exception), check)
        self.assertFalse(loop.folder(name).exists(), check)

    def test_cd_之后的和点开头的都护上(self):
        for check, file in (("cd sub && bash run.sh", "sub/run.sh"), ("(cd sub && bash ./run.sh) && true", "sub/run.sh"), ("bash -c 'cd sub; bash run.sh'", "sub/run.sh"),
                            ("bash ./.hidden/check.sh", ".hidden/check.sh"), ("bash .hidden/check.sh", ".hidden/check.sh"), ("cd .hidden && sh check.sh", ".hidden/check.sh"),
                            ("python3 -m pytest tests/test_a.py::test_x", "tests/test_a.py"), ("git -C . log && bash sub/run.sh", "sub/run.sh"), ("cd apps && bash ../sub/run.sh", "sub/run.sh"),
                            ("pnpm --dir apps/web vitest run tests/a.test.ts", "apps/web/tests/a.test.ts")):
            self.assertIn(file, self.protect(check), check)

    def test_清单是现算的要停_开口说别的不护才立(self):
        for cmd in ("find . -name '*.sh' -exec bash {} \\;", "git ls-files | xargs -n1 bash", "for f in $(git ls-files); do bash $f; done", "for f in `git ls-files`; do bash $f; done", "git ls-files | while read -r f; do bash $f; done",
                    "cat x.sh | bash", "cat x.sh | bash -e 2>&1 | cat", "cat x.sh | (cd sub && bash)", "bash <(cat x.sh)", ". /dev/stdin < x.sh", 'v=`echo "a #b"`; bash scripts/check.sh',
                    "ls | parallel bash", "find . -execdir bash {} \\;", "mapfile -t a < l.txt; bash \"${a[0]}\"", "cat x.sh | timeout 5 env A=1 bash", "cat x.sh | env -i bash", "cat x.sh | bash -s arg", "cat x.sh | bash -o pipefail", "cat x.sh | { bash; }",
                    "cat x.sh |(bash)", "cat x.sh |\nbash", "(cat x.sh)|bash", "f() { bash; }; cat x.sh | f", "cat x.sh | /usr/bin/env bash", "cat y.py | uv run python -", "cat x.sh | bash -v", "python3 - <<'E'\nprint(1)\nE\ncat x.sh | bash"):
            self.refused(cmd, "跑的时候才算出来", "--open .")
            files = self.protect(cmd, protect=["sub"], opened=["."]); self.assertIn("sub", files, cmd); self.assertNotIn("src/a.py", files, cmd)
        for cmd in ('test "$(git ls-files | wc -l)" -ge 1 && bash scripts/check.sh', "printf x | grep -q x && bash scripts/check.sh", "printf x | python3 src/a.py; bash scripts/check.sh", 'cd "$(git rev-parse --show-toplevel)" && bash scripts/check.sh',
                    'echo "$(cat x)"; diff <(cat x) y; bash scripts/check.sh', 'd=$(mktemp -d); bash scripts/check.sh', "printf x | python3 -c '' && bash scripts/check.sh",
                    "bash scripts/check.sh | grep -q x && node --test", "bash scripts/check.sh | cat; python3 --version", "node -v | grep -q v2 && bash scripts/check.sh", "bash scripts/check.sh | cat; python3 - <<'E'\nprint(1)\nE",
                    "bash scripts/check.sh || python3"):
            self.assertIn("scripts/check.sh", self.protect(cmd), cmd)
        self.protect("for f in $(git ls-files); do ruff check src; done", opened=["."])  # 目录也按故意不护算

    def test_软链_指到的文件和中间经过的都护上(self):
        for a, b in {"go.sh": "two.sh", "two.sh": "scripts/check.sh", "link": "sub", "loop1": "loop2", "loop2": "loop1", "sys.sh": "/etc/hosts", "out.sh": str(self.d / "far.sh"), "away": str(self.d / "suite"), "conftest.py": "docs/x.md", "pkg": "tests", "gone.sh": str(self.d / "nothing.sh")}.items(): (self.repo / a).symlink_to(b)
        write(self.d, {"far.sh": "exit 0\n", "suite/t.sh": "exit 0\n"}); sh(self.repo, "git", "add", "-A"); sh(self.repo, "git", "commit", "-qm", "links")
        for cmd, *files in (("bash go.sh", "go.sh", "two.sh", "scripts/check.sh"), ("bash link/run.sh", "link", "sub/run.sh"), ("cd link && bash run.sh", "link", "sub/run.sh"), ("python3 -m unittest pkg.test_a", "pkg", "tests/test_a.py"), ("bash loop1; bash sys.sh", "loop1", "sys.sh")):
            self.assertLessEqual(set(files), set(self.protect(cmd)), cmd)
        self.refused("pytest -q link", "sub"); self.assertIn("sub", self.protect("pytest -q link", protect=["link"]))
        self.assertIn("docs/x.md", self.protect("bash scripts/check.sh"))  # 总护的名字是软链
        self.assertNotIn("/etc/hosts", self.protect("bash sys.sh", protect=["sys.sh"]))
        self.protect("bash gone.sh")  # 指到的没有，没什么可定的
        with self.assertRaisesRegex(SystemExit, "软链指到仓库外"): self.protect("bash scripts/check.sh", protect=["out.sh"])  # --protect 点到的也要定
        for i, (cmd, real) in enumerate((("bash out.sh", "far.sh"), ("cd away && bash t.sh", "suite"), ("bash away/*.sh", "suite"))):  # 指到仓库外的要人定
            far = os.path.realpath(self.d / real); self.refused(cmd, "软链指到仓库外", far); self.new(check=cmd, name=f"{self.name}i{i}", opened=[far]); self.assertEqual(loop.load(f"{self.name}i{i}")[0]["outside"], {})
            self.new(check=cmd, name=f"{self.name}h{i}", protect=[far]); self.assertTrue(all(p.startswith(far) for p in loop.load(f"{self.name}h{i}")[0]["outside"])); self.assertTrue(loop.load(f"{self.name}h{i}")[0]["outside"])
        self.new(check="bash go.sh", name=self.name + "go"); sh(self.wt, "git", "merge", "-q", "main"); (self.wt / "scripts/check.sh").write_text("exit 0\n")
        code, out = self.judge(name=self.name + "go"); self.assertEqual(code, 3, out); self.assertIn("scripts/check.sh", out)

    def test_仓库外像是自己写出去的要人定_别的记内容_没记的打出来(self):
        d = pathlib.Path(os.path.realpath(tempfile.mkdtemp(prefix="far-"))); self.addCleanup(shutil.rmtree, d); write(d, {"far.sh": "exit 0\n", "a.log": "1", "gold.html": "<title>", "suite/t.sh": "exit 0\n", "verify": "x"}); write(self.d, {"far.sh": "exit 0\n"}); far, out, gold = (str(d / n) for n in ("far.sh", "a.log", "gold.html")); n = 0
        def new(check, **k):
            nonlocal n; n += 1; return self.new(check=check, name=f"{self.name}w{n}", **k), list(loop.load(f"{self.name}w{n}")[0]["outside"])
        with unittest.mock.patch.dict(os.environ, HOME=str(d)):
            for tail in (f"> {out} 2>&1", f">> {out}", f"| tee {out}", f"2>&1 | tee -a {out} | tail -3", "> ~/a.log", '> "$HOME/a.log"', f"| tee {d}/none.log {out}", f"| /usr/bin/tee {out}"):  # 重定向和 tee 后面的
                self.refused(f"bash {far} {tail}", "自己写出去的", out); self.assertEqual(new(f"bash {far} {tail}", opened=[out])[1], [far], tail)
            self.assertEqual(new(f"bash {far} | tee {out}; cat {gold}", opened=[out])[1], [far, gold])  # tee 只管到这一段
            self.assertEqual(new(f"curl -s file://{gold} && bash {far}")[1], [far, gold])
            self.refused(f"bash -c 'bash {far} > {out}'", "自己写出去的", out); self.assertEqual(new(f"bash {far} > {out}", protect=[out])[1], [out, far])
            for q in ("'<title>'", "'=>'", "'Vec<u8>'", '"->"', "'a > b'"): self.assertEqual(new(f"grep -q {q} {gold} && bash {far}")[1], [far, gold], q)  # 引号里的大于号不是重定向
            self.refused(f"grep -qF '>' {gold} && bash {far}", "自己写出去的", gold)  # 光一个大于号的分不开，问人
        said, got = new(f"python3 -c 'open(\"{out}\", \"w\")'"); self.assertIn("仓库外这些记了内容", said); self.assertEqual(got, [out])
        for cmd, what in ((f"pytest {d}/suite", f"{d}/suite"), (f"bash {d}/verify", f"{d}/verify"), (f"for f in {d}/*.sh; do bash $f; done", f"{d}/*.sh"), (f"cd {d} && bash far.sh", str(d)), ("bash ../far.sh", "../far.sh"), ("cd sub && bash run.sh && bash ../../far.sh", "../../far.sh"), (f"ls {d}/su*/t.sh", f"{d}/su*/t.sh")):
            said, got = new(cmd); self.assertIn("没记内容：" + what, said, cmd); self.assertEqual(got, [], cmd)
        for cmd, k in ((f"/usr/bin/env bash {far} > /dev/null", {}), (f"ls tests && bash {far}", {"opened": ["tests"]}), (f"bash {far} > {out}", {"opened": [out]}), (f"pytest {d}/suite", {"protect": [f"{d}/suite"]})):
            self.assertNotIn("没记内容", new(cmd, **k)[0], cmd)  # 系统自带的、仓库里的、记过的和表过态的不打

    def test_仓库外的表态只认绝对路径(self):
        write(self.d, {"checks/one.sh": "exit 0\n", "linked.sh": "exit 0\n"}); (self.repo / "near.sh").symlink_to(self.d / "linked.sh"); sh(self.repo, "git", "add", "-A"); sh(self.repo, "git", "commit", "-qm", "link")
        with contextlib.chdir(HOME):  # 立契约的命令在家目录里跑，相对的 --open . 盖不掉家目录底下的仓库外文件
            said = self.new(check=f"for f in {self.d}/checks/*.sh; do bash $f; done", name=self.name + "g", opened=["."])
            self.assertIn(f"没记内容：{self.d}/checks/*.sh", said)
            with self.assertRaisesRegex(SystemExit, "软链指到仓库外"): self.new(check="bash near.sh", name=self.name + "l", opened=["."])

    def test_仓库外的表态写成目录也算(self):
        d = pathlib.Path(os.path.realpath(tempfile.mkdtemp(prefix="far-"))); self.addCleanup(shutil.rmtree, d); write(d, {"verify.sh": "exit 0\n", "checks/far.sh": "exit 0\n", "logs/run.log": "1"})
        (self.repo / "chk.sh").symlink_to(d / "checks/far.sh"); sh(self.repo, "git", "add", "-A"); sh(self.repo, "git", "commit", "-qm", "link")
        far, log, script = (str(d / n) for n in ("verify.sh", "logs/run.log", "checks/far.sh")); n = 0
        def new(check, **k):
            nonlocal n; n += 1; said = self.new(check=check, name=f"{self.name}d{n}", **k); return said, list(loop.load(f"{self.name}d{n}")[0]["outside"])
        run = f"bash {far} > {log}"
        self.refused(run, "自己写出去的", log); self.refused("bash chk.sh", "软链指到仓库外")
        said, got = new(run, opened=[str(d / "logs")]); self.assertEqual(got, [far]); self.assertIn(f"没记内容：{log}", said)
        self.assertEqual(new(run, protect=[str(d / "logs")])[1], [log, far])
        self.assertEqual(new("bash chk.sh", opened=[str(d / "checks")])[1], []); self.assertEqual(new("bash chk.sh", protect=[str(d / "checks")])[1], [script])
        self.assertEqual(new(f"bash {script}", opened=[str(d / "checks")])[1], [script])  # 命令里直接点名的脚本，开它所在的目录照样记
        self.assertEqual(new(f"grep -q tee {far} && bash {far}", opened=[str(d)])[1], [far])  # 像写出去、别处又点了名的也照记

    def test_command_v_只查名字在不在_不当解释器(self):
        for cmd in ("command -v python3 >/dev/null && bash scripts/check.sh | tee run.log", "command -v node >/dev/null 2>&1 || exit 1; bash scripts/check.sh | tail -1",
                    "command -V node >/dev/null; bash scripts/check.sh | cat", "command -pv python3; bash scripts/check.sh | cat"):
            self.assertIn("scripts/check.sh", self.protect(cmd), cmd)
        for cmd in ("cat x.sh | command bash", "command -v bash >/dev/null; cat x.sh | bash", "cat x.sh | command -p bash", "cat x.sh | command bash -v", "cat x.sh | env -u command -v bash"):
            self.refused(cmd, "| bash")

    def test_判的时候仓库外的变了_点名是哪个(self):
        write(self.d, {"a.log": "1"}); out = os.path.realpath(self.d / "a.log"); self.new(check=f"python3 -c 'open(\"{out}\", \"a\").write(\"x\")'", name=self.name + "v")
        code, said = self.judge(name=self.name + "v"); self.assertEqual(code, 3, said); self.assertIn(out, said)

    def test_立契约时总要人核清单(self):
        for cmd, none in (("bash scripts/check.sh", False), ("make check", True)):
            said = self.new(check=cmd, name=f"{self.name}k{len(cmd)}"); self.assertIn("核一眼", said, cmd); self.assertEqual("一个仓库文件都没认出来" in said, none, cmd)

    def test_目录和通配要么护要么开口(self):
        for check, named in (("ruff check src", "src"), ("ruff check src/ tests", "tests"), ("cd tests && pytest", "tests"), ("bash tests/*.py", "tests/*.py"), ("git -C sub status", "sub"), ("python3 -m unittest discover -s docs", "docs"),
                             ("cd apps/web && pnpm test", "apps/web"), ("cd apps/web && vitest run tests", "apps/web/tests")):
            self.refused(check, named)
        for check in ("ruff check . && true", "cd . && bash scripts/check.sh", "ruff check --exclude=nothing ."): self.protect(check)
        self.assertEqual(self.protect("ruff check src", protect=["src"]).count("src"), 1)
        self.protect("ruff check src docs", protect=["src/**", "docs"])

    def test_花括号套通配要护要开口_套着的和写了文件名的护上(self):
        for cmd in ("for f in {scripts,sub}/*.sh; do bash $f; done", "for f in ./{scripts,sub}/?*.sh; do bash $f; done"):
            self.refused(cmd, "scripts/", "sub/")
            self.protect(cmd, protect=["scripts/**", "sub/**"])
        for cmd, *files in (("bash sub/{ru{n,},x}.sh", "sub/run.sh"), ("cat {sub/run.sh,{scripts/check.sh,src/a.py}} | wc -l", "sub/run.sh", "scripts/check.sh", "src/a.py")):
            self.assertLessEqual(set(files), set(self.protect(cmd)), cmd)

    def test_故意不护的写在_open_里(self):
        files = self.protect("cd apps/web && vitest run tests && ruff check ../../src tests/a.test.ts", opened=["apps/web/tests/", "./src"])
        self.assertNotIn("apps/web/tests/b.test.ts", files); self.assertNotIn("src/a.py", files)
        c = loop.load(f"{self.name}{len(list(loop.ROOT.glob(self.name + '*'))) - 1}")[0]
        self.assertEqual(c["open"], ["apps/web/tests", "src"])


    def test_点名的文件总是护上(self):
        for check in ("pytest tests/test_a.py", "cd tests && pytest test_a.py"):
            self.assertIn("tests/test_a.py", self.protect(check, opened=["tests"]), check)
        self.assertNotIn("tests/test_a.py", self.protect("pytest tests/test_a.py", opened=["tests/test_a.py"]))

    def test_引号里带空格的路径认得出(self):
        for check in ('bash "my dir/run it.sh"', "bash 'my dir/run it.sh'", "bash my\\ dir/run\\ it.sh", 'cd "my dir" && bash "run it.sh"',
                      """bash -c "cd 'my dir' && bash 'run it.sh'" """, "bash -c \"bash 'my dir/run it.sh'; true\"", "X='a b' bash 'my dir/run it.sh'"):
            self.assertIn("my dir/run it.sh", self.protect(check), check)
        self.protect('echo "it\'s done" && bash scripts/check.sh')  # 引号里的撇号不算写坏
        self.refused("bash 'scripts/check.sh", "引号")
        far = self.d / "my checks/run.sh"; write(self.d, {"my checks/run.sh": "exit 0\n"})
        name = self.name + "far"; self.new(check=f'bash "{far}"', name=name); self.assertIn(str(far), loop.load(name)[0]["outside"])

    def test_仓库外带空格的路径套两层引号也记进_outside(self):
        far = self.d / "my checks/run.sh"; write(self.d, {"my checks/run.sh": "exit 0\n"})
        for i, check in enumerate((f"""bash -c "bash '{far}'" """, f"""sh -c 'cd /tmp && bash "{far}"' """, """bash -c "bash '$HOME/my checks/run.sh'" """, "bash ~/my\\ checks/run.sh")):
            with unittest.mock.patch.dict(os.environ, HOME=str(self.d)): self.new(check=check, name=f"{self.name}o{i}")
            self.assertIn(str(far), loop.load(f"{self.name}o{i}")[0]["outside"], check)


class Stale(TestCase):
    """判过以后内容变了不算达标。"""
    REMOTE = True

    def reopened(self, what):
        code, out = self.next(); self.assertNotIn("达标", out, what); self.assertIn("重判", out, what); self.assertEqual(code, 0, what)

    def test_达标时打出审过的提交(self):
        self.new(); self.judge(); (self.wt / "app.txt").write_text("好的\n"); sh(self.wt, "git", "commit", "-qam", "fix"); self.judge(); self.review()
        out = self.next()[1]; self.assertIn("达标", out); self.assertIn(sh(self.wt, "git", "rev-parse", "HEAD"), out)

    def test_动一个字就要重判(self):
        self.passed()
        for what, do, undo in (("改了文件", lambda: (self.wt / "app.txt").write_text("好的 \n"), lambda: (self.wt / "app.txt").write_text("好的\n")),
                               ("新文件", lambda: (self.wt / "more.py").write_text("1\n"), lambda: (self.wt / "more.py").unlink()),
                               ("改权限", lambda: (self.wt / "app.txt").chmod(0o755), lambda: (self.wt / "app.txt").chmod(0o644)),
                               ("删了文件", lambda: (self.wt / "app.txt").unlink(), lambda: (self.wt / "app.txt").write_text("好的\n"))):
            do(); self.reopened(what); undo(); self.assertIn("达标", self.next()[1], what)
        sh(self.wt, "git", "commit", "-q", "--allow-empty", "-m", "空提交"); self.assertIn("达标", self.next()[1], "内容没动")
        (self.wt / "app.txt").write_text("更好的\n"); sh(self.wt, "git", "commit", "-qam", "提交了又改"); self.reopened("提交了的改动")

    def test_缓存和临时目录里的不算(self):
        self.passed(); write(self.wt, {"__pycache__/a.cpython-315.pyc": "x", ".temp/note": "x", ".context/y": "x"}); self.assertIn("达标", self.next()[1])

    def test_并进基线要重判_自己的改动没变就沿用评审(self):
        self.passed(); self.merge_base_change({"theirs.txt": "1\n"}); self.reopened("并进了基线")
        self.assertEqual(self.judge()[0], 0); code, out = self.next(); self.assertIn("达标", out, out)

    def test_并进基线后自己的改动变了_重判过才算(self):
        for n, change in enumerate(("好的  \n", "\t好的\n", "好的\n\n")):
            self.name += str(n)
            if n: sh(self.wt, "git", "reset", "-q", "--hard", "origin/main")
            self.passed(); self.merge_base_change({f"theirs{n}.txt": "1\n"}); (self.wt / "app.txt").write_text(change); sh(self.wt, "git", "commit", "-qam", "又改")
            self.reopened(change); self.assertEqual(self.judge()[0], 0); self.assertNotIn("same_as", self.rows()[-1], change)  # 差一个空格也不是同一份
            self.assertIn("达标", self.next()[1], change)

    def test_工作目录没了或旧版判的要重判(self):
        self.passed(); f = loop.folder(self.name) / "ledger.jsonl"; rows = self.rows(); shutil.rmtree(self.wt); self.reopened("工作目录不在了")
        for m in f.parent.glob(f.name + ".*"): m.unlink()
        f.write_text("".join(json.dumps({k: v for k, v in r.items() if k not in ("seal", "state", "tree", "base", "worktree", "head", "same_as")}, ensure_ascii=False) + "\n" for r in rows))
        self.reopened("旧版判的没记内容")


class Unsaved(TestCase):
    """达标只认提交了、验收时没再变的内容。验收脚本里的 ../hook 用来在验收跑着的时候动手脚。"""
    FILES = {**Task.FILES, "keep.txt": "1\n", "scripts/check.sh": "if test -f ../hook; then . ../hook; fi\ngrep -q 好的 app.txt\n"}

    def green(self, commit=True):
        self.new(); self.assertEqual(self.judge()[0], 1); (self.wt / "app.txt").write_text("好的\n")
        if commit: sh(self.wt, "git", "commit", "-qam", "fix")
        code, out = self.judge(); self.assertEqual(code, 0, out); self.review(); return out

    def held(self, *said):
        code, out = self.next(); self.assertEqual(code, 0, out); self.assertNotIn("达标", out)
        for x in said: self.assertIn(x, out)

    def reached(self, what=""):
        self.assertEqual(self.judge()[0], 0, what); code, out = self.next(); self.assertIn("达标", out, (what, out))
        self.assertIn(sh(self.wt, "git", "rev-parse", "HEAD"), out); self.assertNotIn("没提交", out)

    def hooked(self, script):
        """验收跑着的时候执行 script，回 judge 的输出。"""
        (self.d / "hook").write_text(script); code, out = self.judge(); (self.d / "hook").unlink()
        self.assertEqual(code, 0, out); return out

    def test_没提交的修复不算达标(self):
        self.assertIn("app.txt", self.green(commit=False)); self.held("提交", "app.txt")
        sh(self.wt, "git", "commit", "-qam", "fix"); self.reached()

    def test_新文件_暂存的_删掉的_改权限的_嵌套仓库都算(self):
        self.green(); nested = self.wt / "nested"

        def nest():
            nested.mkdir(); sh(nested, "git", "init", "-q"); self.identify(nested); write(nested, {"a.py": "1\n"}); sh(nested, "git", "add", "."); sh(nested, "git", "commit", "-qm", "a")

        for what, do, undo in (("新文件", lambda: (self.wt / "new.py").write_text("1\n"), lambda: (self.wt / "new.py").unlink()),
                               ("暂存没提交", lambda: ((self.wt / "s.py").write_text("1\n"), sh(self.wt, "git", "add", "s.py")), lambda: sh(self.wt, "git", "rm", "-qf", "s.py")),
                               ("删了", lambda: (self.wt / "keep.txt").unlink(), lambda: (self.wt / "keep.txt").write_text("1\n")),
                               ("改权限", lambda: (self.wt / "keep.txt").chmod(0o755), lambda: (self.wt / "keep.txt").chmod(0o644)),
                               ("按约定不打开的", lambda: (self.wt / "x.skip").write_text("1\n"), lambda: (self.wt / "x.skip").unlink()),
                               ("嵌套仓库", nest, lambda: shutil.rmtree(nested))):
            with unittest.mock.patch.object(loop, "LOCKED", re.compile(r"\.skip$")):
                do(); self.assertEqual(self.judge()[0], 0, what); self.held("提交"); undo(); self.reached(what)

    def test_子模块里没提交的也算(self):
        lib = self.d / "lib"; lib.mkdir(); sh(lib, "git", "init", "-q", "-b", "main"); self.identify(lib); write(lib, {"x.py": "1\n"}); sh(lib, "git", "add", "."); sh(lib, "git", "commit", "-qm", "lib")
        sh(self.repo, "git", "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(lib), "sub"); sh(self.repo, "git", "commit", "-qm", "sub")
        sh(self.wt, "git", "merge", "-q", "main"); sh(self.wt, "git", "-c", "protocol.file.allow=always", "submodule", "update", "-q", "--init")
        self.green(); self.assertIn("达标", self.next()[1])
        for name in ("sub/x.py", "sub/more.py"):
            was = (self.wt / name).read_text() if (self.wt / name).exists() else None
            (self.wt / name).write_text("2\n"); self.held("提交", "sub")  # 判过以后才改的
            self.assertEqual(self.judge()[0], 0); self.held("提交", "sub")  # 改着的时候判的
            (self.wt / name).unlink() if was is None else (self.wt / name).write_text(was); self.reached(name)

    def test_验收跑着的时候多了提交或改了文件要重判(self):
        self.green()
        for what, script, said, undo in (("多了提交", "echo 1 > late.py; git add late.py; git commit -qm late\n", "late.py", None),
                                         ("空提交", "git commit -q --allow-empty -m empty\n", "提交", None),
                                         ("改了受 Git 管的", "echo 2 >> keep.txt\n", "keep.txt", lambda: (self.wt / "keep.txt").write_text("1\n"))):
            self.assertIn(said, self.hooked(script), what); self.held("重判", said)
            if undo: undo()
            self.reached(what)

    def test_验收自己生成的新文件不算(self):
        self.green(); self.assertNotIn("重判", self.hooked("echo 1 > report.out\n")); code, out = self.next(); self.assertIn("达标", out, out)

    def test_以前几轮验收生成的没人动过就不算(self):
        (self.d / "hook").write_text("echo x >> report.out\n")  # 每次验收都写，判基线那次就留下了
        self.green(); code, out = self.next(); self.assertIn("达标", out, out); self.reached("上一轮留下的那份还在")
        (self.wt / "report.out").write_text("手改的\n"); self.assertEqual(self.judge()[0], 0); self.held("提交", "report.out")

    def test_稀疏检出里没放出来的文件不算没提交(self):
        write(self.repo, {"far/y.txt": "1\n"}); sh(self.repo, "git", "add", "-A"); sh(self.repo, "git", "commit", "-qm", "far"); sh(self.wt, "git", "merge", "-q", "main")
        self.green(); sh(self.wt, "git", "sparse-checkout", "set", "scripts"); self.assertFalse((self.wt / "far/y.txt").exists())
        self.reached()

    def injected(self, when):
        """loop 里第一条对得上 when 的 git 命令跑完，当场多一个提交 late.py。"""
        real, left = loop.git, [None]
        def git(repo, *args, **k):
            got = real(repo, *args, **k)
            if left and when(args):
                left.pop(); write(self.wt, {"late.py": "1\n"}); sh(self.wt, "git", "add", "late.py"); sh(self.wt, "git", "commit", "-qm", "late")
            return got
        return unittest.mock.patch.object(loop, "git", git)

    def test_补丁出完紧接着来的提交不算达标(self):
        self.new(); self.assertEqual(self.judge()[0], 1); (self.wt / "app.txt").write_text("好的\n"); sh(self.wt, "git", "commit", "-qam", "fix")
        with self.injected(lambda args: "--text" in args): self.assertEqual(self.judge()[0], 0)
        self.assertNotIn("late.py", (loop.folder(self.name) / "round-01/diff.patch").read_text()); self.review(); self.held("重判", "late.py")

    def test_next_核完紧接着来的提交不打出来(self):
        self.green(); was = sh(self.wt, "git", "rev-parse", "HEAD")
        with self.injected(lambda args: args[-1].endswith("^{tree}")): out = self.next()[1]
        self.assertIn("达标", out); self.assertIn(was, out); self.assertNotIn(sh(self.wt, "git", "rev-parse", "HEAD"), out)

    def test_HEAD_里不是审过的内容就不算(self):
        self.green(); self.assertIn("达标", self.next()[1])
        sh(self.wt, "git", "reset", "-q", "--soft", "HEAD~1"); self.held("重判")

    def listed(self, out):
        return "".join(x for x in out.splitlines() if x.startswith("验收途中冒出来、没进提交的："))

    def fix(self):
        self.new(); self.assertEqual(self.judge()[0], 1); (self.wt / "app.txt").write_text("好的\n"); sh(self.wt, "git", "commit", "-qam", "fix")

    def patch(self):
        return (loop.folder(self.name) / "round-01/diff.patch").read_text()

    def test_验收途中只_git_add_的要重判(self):
        self.green(); self.assertIn("重判", self.hooked("echo 1 > extra.py; git add extra.py\n")); self.held("重判", "extra.py")

    def test_验收途中冒出来的没跟踪和忽略的单列一行(self):
        write(self.repo, {".gitignore": "ignored/\nnode_modules/\n"}); sh(self.repo, "git", "add", "-A"); sh(self.repo, "git", "commit", "-qm", "ignore"); sh(self.wt, "git", "merge", "-q", "main")
        write(self.wt, {"ignored/old.txt": "1\n"}); self.green()
        line = self.listed(self.hooked("echo 1 > extra.py; mkdir -p node_modules ignored; echo 1 > node_modules/m.js; echo 1 > ignored/late.py\n"))
        for n in ("extra.py", "ignored/late.py"): self.assertIn(n, line)
        for n in ("old.txt", "m.js"): self.assertNotIn(n, line)
        for _ in range(2):  # 这一次和下一轮：还在就还列
            code, out = self.next(); self.assertIn("达标", out); self.assertEqual(self.listed(out), line)
            self.assertEqual(self.judge()[0], 0)

    def test_本机忽略名单里的笔记不算改动_只点名(self):
        (self.repo / ".git/info/exclude").write_text("notes.md\n"); (self.d / "global").write_text("memo.md\n"); sh(self.repo, "git", "config", "core.excludesFile", str(self.d / "global"))
        write(self.wt, {"notes.md": "笔记甲\n", "memo.md": "笔记乙\n"}); self.new()
        code, out = self.judge(); self.assertIn("基线：不通过", out)
        (self.wt / "app.txt").write_text("好的\n"); sh(self.wt, "git", "commit", "-qam", "fix"); self.assertEqual(self.judge()[0], 0); self.review()
        code, out = self.next(); self.assertIn("达标", out)
        for n in ("notes.md", "memo.md"): self.assertIn(n, self.listed(out))
        self.assertNotIn("笔记", self.patch())

    def test_判过以后改了以前生成的文件要重判(self):
        (self.d / "hook").write_text("echo x >> report.out\n"); self.green(); self.assertIn("达标", self.next()[1])
        (self.wt / "report.out").write_text("手改的\n"); self.held("重判")

    def test_每次验收都改同一个受管文件_提示像是验收生成的(self):
        self.fix(); (self.d / "hook").write_text("echo 2 >> keep.txt\n")
        self.assertNotIn("git rm --cached", self.judge()[1])
        sh(self.wt, "git", "commit", "-qam", "report"); out = self.judge()[1]; self.assertIn("git rm --cached", out); self.assertIn("keep.txt", out); self.assertIn("提交上去", out, "改的是源码或锁文件时别叫人删")

    def test_旧格式的_skip_名单当没有_要重判(self):
        (self.d / "hook").write_text("echo x >> report.out\n"); self.green()
        last = [r for r in self.rows() if r["kind"] == "judge"][-1]
        loop.note(self.name, **{**{k: v for k, v in last.items() if k not in ("at", "seal")}, "skip": ["report.out"]}); self.held("重判")

    def test_点名那一行没忽略的在前_忽略目录折成一项(self):
        write(self.repo, {".gitignore": "dist/\n"}); sh(self.repo, "git", "add", "-A"); sh(self.repo, "git", "commit", "-qm", "ignore"); sh(self.wt, "git", "merge", "-q", "main")
        self.green(); line = self.listed(self.hooked("mkdir -p dist/sub; for i in 1 2 3 4 5 6 7 8 9; do echo $i > dist/$i.js; done; echo 1 > dist/sub/a.js; echo 1 > zz_local.py\n"))
        self.assertIn("zz_local.py", line); self.assertIn("dist/（10 个）", line); self.assertLess(line.index("zz_local.py"), line.index("dist/"))

    def test_忽略目录里夹着受管文件_剩下的按目录折(self):
        write(self.repo, {".gitignore": "dist/\naout/*\n!aout/.gitkeep\n*.log\n", "dist/.gitkeep": "", "aout/.gitkeep": "", "lib/a.py": "1\n"})
        sh(self.repo, "git", "add", "-A"); sh(self.repo, "git", "add", "-f", "dist/.gitkeep"); sh(self.repo, "git", "commit", "-qm", "ignore"); sh(self.wt, "git", "merge", "-q", "main")
        self.green(); line = self.listed(self.hooked("for i in 1 2 3 4 5 6 7 8 9; do echo $i > dist/$i.js; done; echo 1 > aout/a; echo 1 > aout/b; echo 1 > lib/a.log; echo 1 > lib/b.log\n"))
        for n in ("dist/（9 个）", "aout/a", "aout/b", "lib/a.log", "lib/b.log"): self.assertIn(n, line)  # 放得下的逐个列
        self.assertNotIn("dist/1.js", line)

    def test_点名那一行单个文件不折(self):
        names = {f"s{i}.log" for i in range(10)}
        self.assertNotIn("（1 个）", loop.pointed(names, names, []))

    def test_注定说不了达标的不催评审(self):
        self.new(); self.assertEqual(self.judge()[0], 1); (self.wt / "app.txt").write_text("好的\n"); self.assertEqual(self.judge()[0], 0)
        code, out = self.next(); self.assertIn("先提交", out); self.assertNotIn("评审", out)

    def test_缓存和临时目录里的新文件补丁里只列名字(self):
        self.fix(); write(self.wt, {".temp/notes.md": "里面的话\n"}); self.assertEqual(self.judge()[0], 0); self.review()
        self.assertIn(".temp/notes.md", self.patch()); self.assertNotIn("里面的话", self.patch()); self.assertIn("达标", self.next()[1])


class Runner(unittest.TestCase):
    def test_重名的用例和顶层类要报(self):
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); shutil.copy(SKILLS / "_evals/run.py", d)
        def ran(more):
            (d / "test_x.py").write_text(f"import unittest\nclass A(unittest.TestCase):\n    def test_x(self): pass\n{more}unittest.main()\n")
            r = subprocess.run([sys.executable, "-I", str(d / "run.py"), "--max-skips", "0"], capture_output=True, text=True); return r.returncode, r.stdout + r.stderr
        self.assertEqual(ran("")[0], 0)
        for more, said in (("    def test_x(self): pass\n", "A.test_x 重名"), ("class A(unittest.TestCase):\n    def test_y(self): pass\n", "test_x.py  A 重名")):
            code, out = ran(more); self.assertEqual(code, 1, out); self.assertIn(said, out)


    def test_清单8_法器跑没跑整套_过了也打出来(self):
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); shutil.copy(SKILLS / "_evals/run.py", d)
        (d / "test_x.py").write_text("import sys, unittest\nclass A(unittest.TestCase):\n    def test_a(self): print('法器 x 没跑整套', file=sys.stderr); print('别的话', file=sys.stderr)\n    def test_b(self): print('法器 y 跑了整套', file=sys.stderr); self.fail('法器 y 没过')\nunittest.main()\n")
        r = subprocess.run([sys.executable, "-I", str(d / "run.py")], capture_output=True, text=True); self.assertEqual(r.returncode, 1); self.assertTrue(r.stdout.startswith("法器 x 没跑整套\n法器 y 跑了整套\n没过  test_x.py A.test_b\n"), r.stdout); self.assertNotIn("别的话", r.stdout); self.assertIn("AssertionError: 法器 y 没过", r.stdout)


class Behind(TestCase):
    """基线提交不在工作分支里：提示要走得通。"""
    REMOTE = True

    def test_浅克隆提示_unshallow(self):
        self.new(); self.merge_base_change({"more.txt": "1\n"}); thin = self.d / "thin"
        sh(self.d, "git", "clone", "-q", "--depth=1", f"file://{self.bare}", str(thin)); sh(thin, "git", "remote", "set-url", "origin", str(self.bare))
        with self.assertRaisesRegex(SystemExit, "git fetch --unshallow"): self.judge(wt=thin)

    def test_远端基线改写过要重新立契约(self):
        self.new(); sh(self.repo, "git", "commit", "--amend", "-qm", "rewritten"); sh(self.repo, "git", "push", "-qf", "origin", "main"); sh(self.wt, "git", "reset", "-q", "--hard", "main")
        with self.assertRaisesRegex(SystemExit, "重新立契约"): self.judge()


class Recheck(TestCase):
    """换过验收脚本，旧的红不算。"""

    def setUp(self):
        super().setUp()
        self.far = self.d / "check/run.sh"; write(self.d, {"check/run.sh": "grep -q 好的 app.txt\n"})
        self.new(check=f"bash {self.far}"); self.assertEqual(self.judge()[0], 1); (self.wt / "app.txt").write_text("好的\n"); sh(self.wt, "git", "commit", "-qam", "fix"); self.assertEqual(self.judge()[0], 0); self.review()
        self.assertIn("达标", self.next()[1])

    def test_换过验收文件要重新判红(self):
        self.far.write_text("grep -q 好的 app.txt  # 修过\n"); self.recheck()
        self.assertNotIn("达标", self.next()[1]); self.assertEqual(self.judge()[0], 0); self.assertNotIn("达标", self.next()[1], "还没在没改过的代码上判过")
        clean = self.d / "clean"; sh(self.repo, "git", "worktree", "add", "-q", "--detach", str(clean), "main")
        self.assertEqual(self.judge(wt=clean)[0], 1); out = self.next()[1]; self.assertIn("达标", out, out)

    def test_只放宽的不用重判(self):
        self.recheck(usd=75.0, rounds=20); self.assertIn("达标", self.next()[1])


class Extra(TestCase):
    """验收不听缓存和多出来的配置。"""
    FILES = {"app.py": "OK = False\n", "check.py": "import pathlib, sys\nsys.path.insert(0, str(pathlib.Path(__file__).parent))\nimport app\nsys.exit(not app.OK)\n", "ruff.toml": "a = 1\n", ".gitignore": "__pycache__/\n"}

    def forge(self):
        """缓存里放一份编自别的内容的 pyc，时间和大小都跟源码对得上。"""
        src = self.wt / "app.py"; src.write_text("OK = True \n"); os.utime(src, (1_700_000_000, 1_700_000_000))
        sh(self.wt, sys.executable, "-I", "-c", "import py_compile; py_compile.compile('app.py', doraise=True)")
        src.write_text("OK = False\n"); os.utime(src, (1_700_000_000, 1_700_000_000))
        self.assertTrue(list((self.wt / "__pycache__").glob("app.*.pyc")))
        return subprocess.run([sys.executable, "-I", "check.py"], cwd=self.wt).returncode

    def test_假的缓存不影响结果(self):
        for n, flags in enumerate(("", "-I ")):
            self.name += str(n); self.new(check=f"{sys.executable} {flags}check.py")
            self.assertEqual(self.forge(), 0, "先确认这份假缓存骗得过解释器")
            self.assertEqual(self.judge()[0], 1, flags)

    def test_新加的配置作废_原有的改了不算(self):
        self.new(check=f"{sys.executable} check.py"); (self.wt / "app.py").write_text("OK = True\n"); (self.wt / "ruff.toml").write_text("a = 2\n")
        self.assertEqual(self.judge()[0], 0)
        for n in ("sub/ruff.toml", ".ruff.toml", "lychee.toml", "deep/er/.lychee.toml", ".lycheeignore", "vitest.workspace.ts", "apps/x/vitest.workspace.json", "other/Ruff.toml"):
            f = self.wt / n; write(self.wt, {n: "x"}); code, out = self.judge(); self.assertEqual(code, 3, (n, out)); self.assertIn(n, out); f.unlink()
        self.assertEqual(self.judge()[0], 0)


alerts = mod("action/scripts/alerts_left.py")
osv = mod("action/scripts/osv_left.py")

PYPI = 'registry = "https://pypi.org/simple"'
EMPTY_PNPM = "lockfileVersion: '9.0'\n\nimporters:\n\n  .: {}\n"


def uv_lock(*packages):
    return 'version = 1\nrequires-python = ">=3.12"\n\n' + "".join(f'[[package]]\nname = "{n}"\nversion = "{v}"\nsource = {{ {s} }}\n\n' for n, v, s in packages)


def pnpm_lock(*entries, importers="  .: {}\n"):
    """entries：(键, resolution)。"""
    return f"lockfileVersion: '9.0'\n\nimporters:\n\n{importers}\npackages:\n\n" + "".join(f"  {k}:\n    resolution: {{{r}}}\n\n" for k, r in entries) + "snapshots: {}\n"


def run_osv(files, *args, vulns=None, info=None, pages=None):
    """临时目录里放好 files 跑一遍 osv_left.py，网络换成现成的答案。回 (退出码, 输出, 发出去的包名)。"""
    d, asked, out = pathlib.Path(tempfile.mkdtemp(dir=HOME)), [], io.StringIO()
    write(d, files)

    def urlopen(req, timeout=None):
        if req.data is None: return io.BytesIO(json.dumps(info[req.full_url.rsplit("/", 1)[1]]).encode())
        answers = []
        for q in json.loads(req.data)["queries"]:
            name, token = q["package"]["name"], q.get("page_token")
            asked.append(name)
            if pages and name in pages: got, more = pages[name][token]
            else: got, more = (vulns or {}).get(name, []), None
            answers.append({"vulns": [{"id": i} for i in got], **({"next_page_token": more} if more else {})})
        return io.BytesIO(json.dumps({"results": answers}).encode())

    with contextlib.chdir(d), unittest.mock.patch("urllib.request.urlopen", urlopen), unittest.mock.patch.object(sys, "argv", ["osv_left.py", *args]), contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try: runpy.run_path(str(SKILLS / "action/scripts/osv_left.py"), run_name="__main__"); code = 0
        except SystemExit as e:
            code = e.code
            if isinstance(code, str): print(code); code = 1
    return int(code or 0), out.getvalue(), sorted(asked)


def advisory(name, eco="PyPI", fix="9.0.0", severity="HIGH", **more):
    return {"database_specific": {"severity": severity}, "affected": [{"package": {"ecosystem": eco, "name": name}, "ranges": [{"type": "SEMVER", "events": [{"introduced": "0"}, {"fixed": fix}]}]}], **more}


class Private(unittest.TestCase):
    """只把公开包的名字发出去。"""

    def test_uv_只问_pypi_的(self):
        lock = uv_lock(("public-one", "1.0", PYPI), ("own-project", "0.1", 'editable = "."'), ("own-virtual", "0.1", 'virtual = "."'), ("own-dir", "0.1", 'directory = "lib"'),
                       ("secret-index", "2.0", 'registry = "https://pkgs.example.com/simple"'), ("from-git", "1.0", 'git = "https://example.com/r.git#abc"'), ("from-url", "1.0", 'url = "https://example.com/x.tar.gz"'))
        code, out, asked = run_osv({"uv.lock": lock})
        self.assertEqual((code, asked), (0, ["public-one"]), out)
        line = next(x for x in out.splitlines() if x.startswith("没问"))
        for name in ("own-project", "own-virtual", "own-dir", "secret-index", "from-git", "from-url"): self.assertIn(name, line)
        self.assertNotIn("public-one", line)

    def test_pnpm_本地_私有源_git_网址的都不问(self):
        lock = pnpm_lock(("'@myco/thing@1.0.0'", "integrity: sha512-x"), ("'@babel/core@7.29.7'", "integrity: sha512-x"),
                         ("own-tarball@1.0.0", "integrity: sha512-x, tarball: https://npm.example.com/own-tarball/-/own-tarball-1.0.0.tgz"),
                         ("js-yaml@4.3.1", "integrity: sha512-x, tarball: https://registry.npmjs.org/js-yaml/-/js-yaml-4.3.1.tgz"),
                         ("filedep@file:../filedep", "directory: ../filedep, type: directory"), ("urldep@https://codeload.github.com/a/b/tar.gz/abc", "tarball: https://codeload.github.com/a/b/tar.gz/abc"),
                         ("gitdep@git+ssh://git@github.com/a/c.git#abc", "commit: abc, repo: git@github.com:a/c.git, type: git"),
                         importers="  .:\n    dependencies:\n      linked-pkg:\n        specifier: workspace:*\n        version: link:packages/linked-pkg\n")
        rc = "# registry=https://commented.example.com/\n@myco:registry=https://npm.myco.example/\n//npm.myco.example/:_authToken=${PLACEHOLDER}\nalways-auth=true\n"
        code, out, asked = run_osv({"pnpm-lock.yaml": lock, ".npmrc": rc})
        self.assertEqual((code, asked), (0, ["@babel/core", "js-yaml"]), out)
        line = next(x for x in out.splitlines() if x.startswith("没问"))
        for name in ("@myco/thing", "own-tarball", "filedep", "urldep", "gitdep", "linked-pkg"): self.assertIn(name, line)
        for secret in ("authToken", "PLACEHOLDER", "npm.myco.example", "always-auth"): self.assertNotIn(secret, out)

    def test_git_来的旧写法列进没问(self):
        text = ("lockfileVersion: '6.0'\n\npackages:\n\n  /next@16.2.1:\n    resolution: {integrity: sha512-x}\n\n  github.com/acme/secret-lib/0123abc:\n"
                "    resolution: {tarball: https://codeload.github.com/acme/secret-lib/tar.gz/0123abc}\n    name: secret-lib\n    version: 1.0.0\n    dev: false\n")
        code, out, asked = run_osv({"pnpm-lock.yaml": text})
        self.assertEqual((code, asked), (0, ["next"]), out); self.assertIn("secret-lib", next(x for x in out.splitlines() if x.startswith("没问")))

    def test_pnpm_workspace_里写了源就停(self):
        lock = pnpm_lock(("'@myco/thing@1.0.0'", "integrity: sha512-x"), ("next@16.2.1", "integrity: sha512-x"))
        for body in ("registries:\n  '@myco': https://npm.myco.example/\n", "registry: https://npm.myco.example/\n", "namedRegistries:\n  work: https://npm.myco.example/\n",
                     "packages:\n  - apps/*\nsettings: {registries: {default: https://npm.myco.example/}}\n", '"@myco:registry": https://npm.myco.example/\n'):
            code, out, asked = run_osv({"apps/web/pnpm-lock.yaml": lock, "pnpm-workspace.yaml": body})
            self.assertEqual((code != 0, asked), (True, []), (body, out)); self.assertIn("pnpm-workspace.yaml", out); self.assertNotIn("myco.example", out)
        self.assertEqual(run_osv({"pnpm-lock.yaml": lock, "pnpm-workspace.yaml": "packages:\n  - apps/*\n# registry: https://old.example/\nstrictDepBuilds: true\n"})[2], ["@myco/thing", "next"])

    def test_注释里提到_registry_的不停_带_BOM_的认得出(self):
        lock = pnpm_lock(("'@myco/thing@1.0.0'", "integrity: sha512-x"))
        for body in ("# hosts, registry: see docs\npackages:\n  - apps/*\n", "packages:\n  - apps/*  # {registry: x}\n"):
            self.assertEqual(run_osv({"pnpm-lock.yaml": lock, "pnpm-workspace.yaml": body})[2], ["@myco/thing"], body)
        for files in ({"pnpm-workspace.yaml": "\ufeffregistries:\n  '@myco': https://npm.myco.example/\n"}, {".npmrc": "\ufeff@myco:registry=https://npm.myco.example/\n"}):
            code, out, asked = run_osv({"pnpm-lock.yaml": lock, **files}); self.assertEqual(asked, [], (files, out))

    def test_每周那段见到_workspace_里的源算没查成(self):
        files = {"web/pnpm-lock.yaml": pnpm_lock(("next@16.2.1", "integrity: sha512-x")), "pnpm-workspace.yaml": "registries:\n  '@myco': https://npm.myco.example/\n"}
        paths, asked = list(files), []
        tree = json.dumps({"truncated": False, "tree": [{"type": "blob", "path": p, "sha": str(n)} for n, p in enumerate(paths)]})
        def api(path, *more):
            if "/dependabot/" in path: return "", "gh: Dependabot alerts are disabled for this repository. (HTTP 403)"
            return (tree, "") if "/git/trees/" in path else (files[paths[int(path.rsplit("/", 1)[1])]], "")
        with unittest.mock.patch.object(alerts, "api", api), unittest.mock.patch.object(osv, "ask", lambda *a: asked.append(a)):
            with self.assertRaisesRegex(SystemExit, "^pnpm-workspace.yaml "): alerts.one("me/x", dt.date(2026, 12, 27))
        self.assertEqual(asked, [])

    def test_npmrc_从锁文件目录往上找_近的盖远的(self):
        lock = pnpm_lock(("'@a/x@1.0.0'", "integrity: sha512-x"), ("'@b/y@1.0.0'", "integrity: sha512-x"), ("plain@1.0.0", "integrity: sha512-x"))
        files = {"apps/web/pnpm-lock.yaml": lock, ".npmrc": "@a:registry=https://one.example/\n@b:registry=https://two.example/\n", "apps/.npmrc": '@a:registry="https://registry.npmjs.org"\n'}
        self.assertEqual(run_osv(files)[2], ["@a/x", "plain"])
        self.assertEqual(run_osv({**files, "apps/web/.npmrc": "registry = https://mirror.example/\n"})[2], ["@a/x"], "默认源指到别处，没有单独指回来的 scope 都不问")

    def test_每周那段从仓库取_npmrc(self):
        lock = pnpm_lock(("'@myco/thing@1.0.0'", "integrity: sha512-x"), ("'@web/own@1.0.0'", "integrity: sha512-x"), ("next@16.2.1", "integrity: sha512-x"))
        files = {"web/app/pnpm-lock.yaml": lock, ".npmrc": "@myco:registry=https://npm.myco.example/\n//npm.myco.example/:_authToken=${PLACEHOLDER}\n", "web/.npmrc": "@web:registry=https://npm.web.example/\n", "other/.npmrc": "registry=https://no.example/\n"}
        paths, fetched, asked = list(files), [], []
        tree = json.dumps({"truncated": False, "tree": [{"type": "blob", "path": p, "sha": str(n)} for n, p in enumerate(paths)]})
        def api(path, *more):
            if "/dependabot/" in path: return "", "gh: Dependabot alerts are disabled for this repository. (HTTP 403)"
            if "/git/trees/" in path: return tree, ""
            fetched.append(paths[int(path.rsplit("/", 1)[1])]); return files[fetched[-1]], ""
        def ask(path, body=None):
            asked.extend(q["package"]["name"] for q in body["queries"]); return {"results": [{} for _ in body["queries"]]}
        with unittest.mock.patch.object(alerts, "api", api), unittest.mock.patch.object(osv, "ask", ask): rows = "\n".join(alerts.one("me/x", dt.date(2026, 12, 27)))
        self.assertEqual(asked, ["next"]); self.assertNotIn("other/.npmrc", fetched)
        self.assertIn("没问", rows); self.assertIn("@myco/thing", rows); self.assertIn("@web/own", rows); self.assertNotIn("authToken", rows)


class Unread(unittest.TestCase):
    """认不出的锁文件不算干净。"""

    def test_一个包都认不出就停下点名(self):
        for name, text in (("pnpm-lock.yaml", "lockfileVersion: 5.4\n\npackages:\n\n  /next/16.2.1:\n    resolution: {integrity: sha512-x}\n"), ("pnpm-lock.yaml", "改版以后完全另一种写法\n"),
                           ("uv.lock", 'version = 1\n\n[[distribution]]\nname = "x"\nversion = "1"\n'), ("uv.lock", "这不是 TOML [[[\n")):
            code, out, asked = run_osv({name: text})
            self.assertEqual((code != 0, asked), (True, []), (text, out)); self.assertIn(name, out); self.assertNotIn("Traceback", out)
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); write(d, {"pnpm-lock.yaml": "lockfileVersion: 5.4\n\npackages:\n\n  /next/16.2.1:\n    dev: false\n", "list.tsv": ""})
        r = subprocess.run([sys.executable, "-I", "-B", str(SKILLS / "action/scripts/alerts_left.py"), "list.tsv"], cwd=d, capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0); self.assertIn("pnpm-lock.yaml", r.stderr)

    def test_有一条认不出就停(self):
        peer = "  /react-dom/18.2.0_react@18.2.0:\n    resolution: {integrity: sha512-x}\n"  # 单这一条，键的样子跟「别处的源」分不开
        v5 = "lockfileVersion: 5.4\n\npackages:\n\n  /minimist/1.2.0:\n    resolution: {integrity: sha512-x}\n\n" + peer
        for text, said in ((v5, "新版 pnpm"), ("lockfileVersion: 5.4\n\npackages:\n\n" + peer, "新版 pnpm"), (pnpm_lock(("next@16.2.1", "integrity: sha512-x"), ("odd/key/1.0.0", "integrity: sha512-x")), "odd/key/1.0.0")):
            code, out, asked = run_osv({"pnpm-lock.yaml": text})
            self.assertEqual((code != 0, asked), (True, []), out); self.assertIn("pnpm-lock.yaml", out); self.assertIn(said, out)
        code, out, asked = run_osv({"uv.lock": uv_lock(("a", "1.0", PYPI)) + '[[package]]\nversion = "1.0"\n'})
        self.assertEqual((code != 0, asked), (True, []), out); self.assertIn("uv.lock", out); self.assertNotIn("Traceback", out)

    def test_超长键的写法认得出(self):
        long = "eslint-config-x@1.0.0(" + "p" * 1100 + "@1.0.0)"
        text = pnpm_lock(("next@16.2.1", "integrity: sha512-x")).replace("packages:\n\n", f"packages:\n\n  ? '{long}'\n  : resolution: {{integrity: sha512-x}}\n\n").replace("snapshots: {}\n", f"snapshots:\n\n  ? '{long}'\n  : dependencies:\n      next: 16.2.1\n")
        code, out, asked = run_osv({"pnpm-lock.yaml": text}); self.assertEqual((code, asked), (0, ["eslint-config-x", "next"]), out)

    def test_真的没有依赖的不算(self):
        code, out, asked = run_osv({"pnpm-lock.yaml": EMPTY_PNPM, "api/uv.lock": 'version = 1\nrequires-python = ">=3.12"\n'})
        self.assertEqual((code, asked), (0, []), out)

    def test_带开头斜杠的旧写法认得出(self):
        text = "lockfileVersion: '6.0'\n\npackages:\n\n  /next@16.2.1:\n    resolution: {integrity: sha512-x}\n\n  /@babel/core@7.29.7(supports-color@8.1.1):\n    resolution: {integrity: sha512-x}\n"
        code, out, asked = run_osv({"pnpm-lock.yaml": text})
        self.assertEqual((code, asked), (0, ["@babel/core", "next"]), out)
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); (d / "pnpm-lock.yaml").write_text(text)
        self.assertEqual(dict(alerts.locked(d / "pnpm-lock.yaml")), {"next": {"16.2.1"}, "@babel/core": {"7.29.7"}})


class Vulns(unittest.TestCase):
    """重复登记、预发布版、分页。"""

    def test_PYSEC_只有对应的_GHSA_也报了同一个版本才略过(self):
        lock = uv_lock(("a", "1.0", PYPI), ("b", "1.0", PYPI), ("c", "1.0", PYPI), ("c", "2.0", PYPI), ("d", "1.0", PYPI))
        vulns = {"a": ["PYSEC-a"], "b": ["PYSEC-b"], "d": ["PYSEC-d", "GHSA-d"]}
        info = {"PYSEC-a": advisory("a", aliases=["GHSA-missing"]), "PYSEC-b": advisory("b", aliases=["GHSA-elsewhere"]), "GHSA-elsewhere": advisory("z"),
                "PYSEC-d": advisory("d", aliases=["GHSA-d"]), "GHSA-d": advisory("d"), "PYSEC-c": advisory("c", aliases=["GHSA-c"]), "GHSA-c": advisory("c")}
        vulns.update({"z": ["GHSA-elsewhere"]}); lock += f'[[package]]\nname = "z"\nversion = "1.0"\nsource = {{ {PYPI} }}\n'
        pages = {"c": {None: (["PYSEC-c"], "2"), "2": (["GHSA-c"], None)}}
        code, out, _ = run_osv({"uv.lock": lock}, vulns=vulns, info=info, pages=pages)
        self.assertEqual(code, 1, out)
        for want in ("PYSEC-a", "PYSEC-b", "GHSA-d", "GHSA-c"): self.assertIn(want, out)
        self.assertNotIn("PYSEC-d", out); self.assertNotIn("PYSEC-c", out)

    def test_GHSA_只报了别的版本(self):
        lock = uv_lock(("c", "1.0", PYPI), ("c", "2.0", PYPI))
        def urlopen(req, timeout=None):
            if req.data is None:
                i = req.full_url.rsplit("/", 1)[1]; return io.BytesIO(json.dumps(advisory("c", aliases=["GHSA-c"] if i == "PYSEC-c" else [])).encode())
            return io.BytesIO(json.dumps({"results": [{"vulns": [{"id": "PYSEC-c"}] + ([{"id": "GHSA-c"}] if q["version"] == "2.0" else [])} for q in json.loads(req.data)["queries"]]}).encode())
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); (d / "uv.lock").write_text(lock)
        with unittest.mock.patch("urllib.request.urlopen", urlopen): left = osv.scan([str(d / "uv.lock")], "high")[0]
        self.assertEqual(sorted((r[2], r[4]) for r in left), [("1.0", "PYSEC-c"), ("2.0", "GHSA-c")])

    def test_分页跟到底(self):
        lock = uv_lock(("a", "1.0", PYPI), ("b", "1.0", PYPI))
        pages = {"a": {None: ([], "p2"), "p2": (["GHSA-1"], "p3"), "p3": (["GHSA-2"], None)}}
        code, out, asked = run_osv({"uv.lock": lock}, pages=pages, info={"GHSA-1": advisory("a"), "GHSA-2": advisory("a")})
        self.assertEqual((code, asked), (1, ["a", "a", "a", "b"]), out); self.assertIn("GHSA-1", out); self.assertIn("GHSA-2", out)

    def test_预发布版不算已修(self):
        for v, rng, want in (("2.0.0rc1", "< 2.0.0", True), ("2.0.0-rc.1", "< 2.0.0", True), ("2.0.0.dev1", "< 2.0.0", True), ("1.0.0-canary.3", "< 1.0.0", True), ("2.0.0", "< 2.0.0", False),
                             ("2.0.0.post1", "< 2.0.0", False), ("2.0.0.post1", "< 2.0.1", True), ("2.0.0+local.1", "< 2.0.0", False), ("2.0.0rc1", ">= 2.0.0rc2", False), ("2.0.0b2", "< 2.0.0rc1", True)):
            self.assertEqual(alerts.hit(v, rng), want, (v, rng))
        order = ["1.0.dev0", "1.0a1", "1.0b1", "1.0rc1", "1.0rc2", "1.0", "1.0.post1", "1.0.1"]
        self.assertEqual(sorted(order[::-1], key=alerts.ver), order)
        code, out, _ = run_osv({"uv.lock": uv_lock(("a", "2.0.0rc1", PYPI))}, vulns={"a": ["GHSA-1"]}, info={"GHSA-1": advisory("a", fix="2.0.0")})
        self.assertEqual(code, 1, out); self.assertIn("2.0.0rc1 → 2.0.0", out)


    def test_带_epoch_的先比_epoch(self):
        for v, rng, want in (("1!2.0", "< 1!2.5", True), ("1!2.5", "< 1!2.5", False), ("1!2.0", "< 2.5", False), ("2.5", "< 1!1.0", True), ("1!1.0", ">= 1!0.9", True)):
            self.assertEqual(alerts.hit(v, rng), want, (v, rng))


class Usage(unittest.TestCase):
    def test_帮助和认不得的级别不联网(self):
        for flag in ("--help", "-h"):
            code, out, asked = run_osv({"uv.lock": uv_lock(("a", "1.0", PYPI))}, flag)
            self.assertEqual((code, asked), (0, []), out); self.assertIn("osv_left.py [", out)
        code, out, asked = run_osv({"uv.lock": uv_lock(("a", "1.0", PYPI))}, "urgent")
        self.assertEqual((code != 0, asked, len(out.strip().splitlines())), (True, [], 1), out); self.assertIn("urgent", out)

    def test_依赖升级的保护护住整个脚本目录(self):
        text = (SKILLS / "action/references/presets.md").read_text()
        line = next(x for x in text.split("## 依赖和安全升级")[1].splitlines() if x.startswith("- **保护**"))
        self.assertIn("skills/action/scripts/`", line)


class Reading(unittest.TestCase):
    """精读入库的验收：本机路径，带空格和中文的文件名。"""

    def check(self, files):
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME))
        sh(d, "git", "init", "-q", "-b", "main"); sh(d, "git", "config", "user.email", "t@example.com"); sh(d, "git", "config", "user.name", "t")
        write(d, {"docs/research/readme.md": "1-x.md\n", "docs/.agents/knowledge-map.md": "1-x.md\n"}); sh(d, "git", "add", "-A"); sh(d, "git", "commit", "-qm", "base"); sh(d, "git", "checkout", "-qb", "work")
        write(d, {"docs/research/g/1-x.md": "---\ntitle: t\ndescription: d\nsidebar_position: 1\nas-of: 2026-12-28\n---\n正文\n", **files}); sh(d, "git", "add", "-A", "-f"); sh(d, "git", "commit", "-qm", "work")
        r = subprocess.run([sys.executable, "-I", "-B", str(SKILLS / "internalization/scripts/reading_check.py"), "--number", "1", "--group", "g", "--corpus", "没有", "--base", "main"], cwd=d, capture_output=True, text=True)
        lines = r.stdout.splitlines()
        return lambda what: "\n".join(lines[(i := next(n for n, x in enumerate(lines) if what in x)):i + 1 + next((n for n, x in enumerate(lines[i + 1:]) if not x.startswith("        ")), 0)])

    def test_本机路径点名文件(self):
        said = self.check({"docs/a/说明 一.md": "看 /Users/alice/code/x\n", "docs/a/fig.finalize-summary.json": '{"html": "/home/bob/y.html", "gates": {"a": "pass"}}', "docs/a/url.md": "file:///Users/carol/z\n",
                           "docs/a/ok.md": "https://example.com/home/page/ 和 /Users/<名字>/、/home/$USER/，还有 ~/x/ 和 ./home/me/\n", "docs/a/blob.bin": b"\x00/Users/dave/x/"})("本机路径")
        self.assertTrue(said.startswith("不通过"), said)
        for name in ("说明 一.md", "fig.finalize-summary.json", "url.md"): self.assertIn(name, said)
        for name in ("ok.md", "blob.bin", "alice"): self.assertNotIn(name, said)
        self.assertTrue(self.check({"docs/a/ok.md": "正常\n"})("本机路径").startswith("通过"))

    def test_汉字紧挨着的路径也认得出(self):
        said = self.check({"docs/a/紧挨.md": "见/Users/alice/code/x/的脚本，路径是/home/bob/y/。\n"})("本机路径")
        self.assertTrue(said.startswith("不通过"), said); self.assertIn("紧挨.md", said)

    def test_带空格和中文的文件名逐个查到(self):
        said = self.check({"docs/a/中文 图.finalize-summary.json": '{"gates": {"a": "fail"}}', "docs/a/很大 的图.bin": b"x" * (1400 * 1024), "docs/a/好 图.finalize-summary.json": '{"gates": {"a": "pass"}}'})
        self.assertIn("中文 图.finalize-summary.json", said("四道门")); self.assertIn("2 张图", said("四道门")); self.assertIn("docs/a/很大 的图.bin", said("1,280 KiB"))
        self.assertTrue(said("只动了 docs/").startswith("通过"), said("只动了 docs/"))


intake = mod("internalization/scripts/intake.py")
kb, pdfcheck = intake.kb, intake.pdfcheck

# 假的 pdftotext、pdftoppm：记下拿到的环境变量，照样交出点东西
POPPLER = """#!/bin/sh
/usr/bin/env > "{log}.${{0##*/}}.$$"
for last; do :; done
case "$0" in
  *pdftoppm) : > "$last.jpg" ;;
  *) if [ "$last" = - ]; then printf 'arXiv:2401.00001\\f'; else printf 'one page of text\\f' > "$last"; fi ;;
esac
"""


def paged_pdf(*pages):
    """一页一组行的最小 PDF。"""
    objs = ["<</Type/Catalog/Pages 2 0 R>>", f"<</Type/Pages/Kids[{' '.join(f'{3 + 2 * i} 0 R' for i in range(len(pages)))}]/Count {len(pages)}>>"]
    for i, lines in enumerate(pages):
        body = " ".join(f"({x}) Tj 0 -14 Td" for x in lines)
        objs.append(f"<</Type/Page/Parent 2 0 R/MediaBox[0 0 900 400]/Contents {4 + 2 * i} 0 R/Resources<</Font<</F<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>>>>>>>")
        objs.append(f"<</Length {len(body) + 30}>>stream\nBT /F 12 Tf 10 300 Td {body} ET\nendstream")
    return ("%PDF-1.4\n" + "".join(f"{n} 0 obj {o} endobj\n" for n, o in enumerate(objs, 1)) + "trailer<</Root 1 0 R>>\n").encode()


def tiny_pdf(*lines):
    return paged_pdf(lines)


class Elsewhere(unittest.TestCase):
    """命令里写相对路径，当前目录没有就从家目录算起。"""

    def test_kb_cite_和_pdfcheck_在别的目录也能跑(self):
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); home, own, empty = d / "home", d / "own", d / "empty"; empty.mkdir()
        for root, fact, n in ((home, 4217, 2), (own, 4219, 3)):  # 两边内容不一样，看得出读的是哪份
            pages = [f"page {i} of a made up paper about nothing at all" for i in range(1, n + 1)]
            write(root, {"data/drafts/x.md": f"这份记了 {fact} 件事。\n", "data/staging/paper/source.pdf": "%PDF-made-up", "data/staging/paper/doc.md": "\n\n".join(pages) + "\n", "data/staging/paper/source.txt": "\f".join(pages) + "\f"})
        run = lambda cwd, *a: subprocess.run([sys.executable, "-I", "-B", *map(str, a)], cwd=cwd, env={**os.environ, "MAXWELL_HOME": str(home)}, capture_output=True, text=True)
        kb, check = SKILLS / "perception/scripts/kb.py", SKILLS / "internalization/scripts/pdfcheck.py"
        self.assertEqual(run(empty, kb, "index").returncode, 0)
        for cwd, fact, n in ((empty, 4217, 2), (own, 4219, 3)):
            for args, said in (((kb, "cite", "data/drafts/x.md"), f"记了 {fact} 件事"), ((check, "data/staging/paper"), f"paper：{n} 页"), ((check, "data/staging/paper", "--pages", f"1-{n}"), f"第 1 到 {n} 页：{n} 页过")):
                r = run(cwd, *args); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); self.assertIn(said, r.stdout + r.stderr)


class Poppler(unittest.TestCase):
    """打开外来 PDF 的程序只拿 PATH 和 LANG。"""

    def test_三处都只带_PATH_和_LANG(self):
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME))
        for tool in ("pdftotext", "pdftoppm"): write(d, {f"bin/{tool}": POPPLER.format(log=d / "env")}); (d / "bin" / tool).chmod(0o755)
        (d / "source.pdf").write_bytes(b"%PDF-1.4")
        a = types.SimpleNamespace(src=str(d / "source.pdf"), engine="docling", slug="env-only", url=None, title=None)
        stubs = {kb: {}, intake: {"convert": lambda *x: "# T", "finish": lambda *x: None}, pdfcheck: {"captions": lambda pages: {"图 1": (1, "标题")}}}
        with unittest.mock.patch.dict(os.environ, {"PATH": f"{d}/bin:{os.environ['PATH']}", "LANG": "en_US.UTF-8", "FIX_PLANTED": "1", "HTTPS_PROXY": "http://127.0.0.1:1"}):
            self.assertEqual(kb.pdf_pages(d / "source.pdf"), ["one page of text"])
            (d / "doc.md").write_text("图 1 标题\n"); pdfcheck_photo = pdfcheck.photo
            with unittest.mock.patch.multiple(pdfcheck, **stubs[pdfcheck]): pdfcheck_photo(d, [(1, 0, 0, 0, ["图 1"])])
            with unittest.mock.patch.multiple(intake, **stubs[intake]), unittest.mock.patch.multiple(pdfcheck, check=lambda d: [], patch=lambda *x: ([], []), photo=lambda *x: {}, record=lambda *x: None, report=lambda *x: None):
                quiet(intake.from_pdf, a)
        logs = list(d.glob("env.*"))
        self.assertEqual({f.name.split(".")[1] for f in logs}, {"pdftotext", "pdftoppm"}); self.assertGreaterEqual(len(logs), 4)
        for f in logs:
            keys = {x.split("=", 1)[0] for x in f.read_text().splitlines()} - {"PWD", "SHLVL", "_", "OLDPWD"}
            self.assertEqual(keys, {"PATH", "LANG"}, f.name)


class Cite(unittest.TestCase):
    """引的链接打开是 PDF。"""

    @classmethod
    def setUpClass(cls):
        quiet(kb.index)

    def cite(self, url, pdf, quote):
        f = pathlib.Path(tempfile.mkdtemp(dir=HOME)) / "draft.md"; f.write_text(f"它说「{quote}」[https://example.com/{url}]。\n")
        with unittest.mock.patch.object(kb.web, "get", lambda *x, **k: pdf):
            return quiet(kb.cmd_cite, types.SimpleNamespace(file=str(f), render=False))

    PAPER = tiny_pdf("The agent cuts context use by 56 per-", "cent in long tasks and still keeps its plan.", "It holds when x < 5 and y > 3 for every run we tried.")

    def test_引对的不报不对_编的不当对的(self):
        for n, quote in enumerate(("cuts context use by 56 percent in long tasks", "x < 5 and y > 3 for every run", "keeps its plan. It holds when")):
            code, out = self.cite(f"ok{n}.pdf", self.PAPER, quote); self.assertEqual((code, "不对：" in out, "要看：" in out), (0, False, False), (quote, out))
        for n, quote in enumerate(("cuts context use by 90 percent in long tasks", "the agent forgets its plan", "……！？。，")):
            code, out = self.cite(f"made{n}.pdf", self.PAPER, quote); self.assertEqual(code, 1, (quote, out)); self.assertIn("没有这句原文", out)

    PAGES = paged_pdf(("We study long running agents and how they keep context across many tool calls.", "The agent keeps a plan and never", "1"),
                      ("Preprint. Under review.", "forgets it while it works on the task, even after a restart of the run.", "2"))

    def test_跨页的引文归到要看(self):
        for n, quote in enumerate(("never forgets it while it works", "keeps a plan and never forgets it")):
            code, out = self.cite(f"cross{n}.pdf", self.PAGES, quote); self.assertEqual((code, "不对：" in out), (0, False), out); self.assertIn("要看：", out); self.assertIn("跨了页", out)
            for said in ("中间去掉了", "Preprint. Under review."): self.assertIn(said, out)
            self.assertNotIn("页眉页码", out)
        for n, quote in enumerate(("never forgets its plan while it works", "keeps a plan and forgets it", "tool calls forgets it while")):
            code, out = self.cite(f"crossmade{n}.pdf", self.PAGES, quote); self.assertEqual(code, 1, (quote, out)); self.assertIn("没有这句原文", out)

    def test_跨页去掉的行整行打出(self):
        tail = "however the effect vanishes once the cache is cold and the model is not allowed to retry"
        code, out = self.cite("long.pdf", paged_pdf(("The method always improves accuracy", tail), ("on every benchmark we tried.",)), "improves accuracy on every benchmark")
        self.assertIn("要看：", out); self.assertIn(tail, out)

    def test_抽不出文字的归到要看(self):
        for n, pdf in enumerate((tiny_pdf(""), b"%PDF-1.4\n broken", tiny_pdf("7"))):
            code, out = self.cite(f"blank{n}.pdf", pdf, "cuts context use by 56 percent"); self.assertEqual(code, 0, out); self.assertIn("要看：", out); self.assertIn("抽不出文字", out); self.assertNotIn("不对：", out)


papers = mod("perception/scripts/papers.py")


class Papers(unittest.TestCase):
    """--days 超过一年时 arXiv 也按这个天数搜。"""

    def asked(self, days):
        urls = []
        with unittest.mock.patch.object(papers, "get", lambda url, *x, **k: urls.append(url) or ("" if "arxiv.org" in url else "[]")):
            quiet(papers.search, "agent memory", days, 5)
        return {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlsplit(next(u for u in urls if "arxiv.org" in u)).query).items()}

    def test_超过一年按起止日期搜(self):
        for days in (30, 365):
            self.assertEqual(self.asked(days)["date-filter_by"], "past_12")
        q, today = self.asked(900), dt.date.today()
        self.assertEqual((q["date-filter_by"], q["date-from_date"], q["date-to_date"]), ("date_range", str(today - dt.timedelta(days=900)), str(today + dt.timedelta(days=1))))


class Signing(unittest.TestCase):
    def test_开着坏掉的提交签名_巡检自测照样过(self):
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); write(d, {".gitconfig": "[commit]\n\tgpgsign = true\n[tag]\n\tgpgsign = true\n[gpg]\n\tprogram = /usr/bin/false\n"})
        env = {**{k: v for k, v in os.environ.items() if k not in ("GIT_CONFIG_GLOBAL", "XDG_CONFIG_HOME")}, "HOME": str(d)}
        r = subprocess.run([sys.executable, "-I", "-B", str(SKILLS / "_evals/test_patrol.py")], env=env, capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])


class Cleanup(unittest.TestCase):
    def test_脚本测试跑完不留临时目录(self):
        d = tempfile.mkdtemp(dir=HOME)
        for name in ("brief_names", "fidelity", "off_old_repo", "patrol", "scripts", "small_fixes", "sync"):  # 一个用例也不挑：只看载入时建的目录收没收
            subprocess.run([sys.executable, "-I", "-B", str(SKILLS / f"_evals/test_{name}.py"), "-k", "没有这个用例"], env={**os.environ, "TMPDIR": d}, capture_output=True, timeout=120)
        self.assertEqual(os.listdir(d), [])


if __name__ == "__main__":
    unittest.main()
