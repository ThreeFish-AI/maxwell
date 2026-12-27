"""几处小毛病的自测：python3 -I test_small_fixes.py。全用临时目录，不碰真的语料库和仓库。"""
import contextlib, datetime as dt, hashlib, importlib.util, io, json, os, pathlib, shutil, subprocess, sys, tempfile, types, unittest, unittest.mock

HOME = pathlib.Path(tempfile.mkdtemp(prefix="maxwell-fix-")).resolve(); os.environ["MAXWELL_HOME"] = str(HOME)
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

    def new(self, check="bash scripts/check.sh", name=None, base=None, protect=(), opened=None, **more):
        a = types.SimpleNamespace(name=name or self.name, repo=str(self.repo), base=base or ("origin/main" if self.REMOTE else "main"),
                                  goal="改好", out="别的", check=check, protect=list(protect), rounds=10, usd=40.0, until=None, **more)
        if opened is not None: a.open = list(opened)
        code, out = quiet(loop.new, a)
        self.digest = out.split("契约指纹 ")[1][:12]
        return out

    def judge(self, wt=None, digest=None, name=None):
        return quiet(loop.judge, types.SimpleNamespace(name=name or self.name, worktree=str(wt or self.wt), digest=digest or self.digest, timeout=120))

    def review(self, score=90, met=True):
        f = self.d / "review.json"; f.write_text(json.dumps({"score": score, "goal_met": met, "evidence": "有", "lesson": "无"}))
        return quiet(loop.review, types.SimpleNamespace(name=self.name, file=str(f)))

    def next(self):
        return quiet(loop.next_, types.SimpleNamespace(name=self.name))

    def cost(self, usd=0.1):
        return quiet(loop.cost, types.SimpleNamespace(name=self.name, usd=usd, worktree=None))

    def recheck(self, **k):
        a = types.SimpleNamespace(**{"name": self.name, "why": "改过", "allow": [], "out": None, "usd": None, "rounds": None, **k})
        _, out = quiet(loop.recheck, a); self.digest = out.split("→ ")[1][:12]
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
        self.new(); self.assertEqual(self.judge()[0], 1); (self.wt / "app.txt").write_text("好的\n")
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
    FILES = {**Task.FILES, "sub/run.sh": "exit 0\n", ".hidden/check.sh": "exit 0\n", "src/a.py": "1\n", "tests/test_a.py": "1\n", "docs/x.md": "1\n", "apps/web/package.json": "{}\n", "apps/web/tests/a.test.ts": "1\n"}

    def protect(self, check, **k):
        name = f"{self.name}{len(list(loop.ROOT.glob(self.name + '*')))}"
        self.new(check=check, name=name, **k)
        return loop.load(name)[0]["protect"]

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

    def test_目录和通配要么护要么开口(self):
        for check, named in (("ruff check src", "src"), ("ruff check src/ tests", "tests"), ("cd tests && pytest", "tests"), ("bash tests/*.py", "tests/*.py"), ("git -C sub status", "sub"), ("python3 -m unittest discover -s docs", "docs"),
                             ("cd apps/web && pnpm test", "apps/web"), ("cd apps/web && vitest run tests", "apps/web/tests")):
            self.refused(check, named)
        for check in ("ruff check . && true", "cd . && bash scripts/check.sh", "ruff check --exclude=nothing ."): self.protect(check)
        self.assertEqual(self.protect("ruff check src", protect=["src"]).count("src"), 1)
        self.protect("ruff check src docs", protect=["src/**", "docs"])

    def test_故意不护的写在_open_里(self):
        files = self.protect("cd apps/web && vitest run tests && ruff check ../../src tests/a.test.ts", opened=["apps/web/tests/", "./src"])
        self.assertNotIn("apps/web/tests/a.test.ts", files)
        c = loop.load(f"{self.name}{len(list(loop.ROOT.glob(self.name + '*'))) - 1}")[0]
        self.assertEqual(c["open"], ["apps/web/tests", "src"])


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
        sh(self.wt, "git", "commit", "-qam", "提交一下"); self.assertIn("达标", self.next()[1], "只是提交了，内容没动")
        (self.wt / "app.txt").write_text("更好的\n"); sh(self.wt, "git", "commit", "-qam", "提交了又改"); self.reopened("提交了的改动")

    def test_缓存和临时目录里的不算(self):
        self.passed(); write(self.wt, {"__pycache__/a.cpython-315.pyc": "x", ".temp/note": "x", ".context/y": "x"}); self.assertIn("达标", self.next()[1])

    def test_并进基线要重判_自己的改动没变就沿用评审(self):
        self.passed(); self.merge_base_change({"theirs.txt": "1\n"}); self.reopened("并进了基线")
        self.assertEqual(self.judge()[0], 0); code, out = self.next(); self.assertIn("达标", out, out)

    def test_并进基线后自己的改动变了要重评(self):
        for n, change in enumerate(("好的  \n", "\t好的\n", "好的\n\n")):
            self.name += str(n)
            if n: sh(self.wt, "git", "reset", "-q", "--hard", "origin/main")
            self.passed(); self.merge_base_change({f"theirs{n}.txt": "1\n"}); (self.wt / "app.txt").write_text(change)
            self.assertEqual(self.judge()[0], 0); code, out = self.next(); self.assertNotIn("达标", out, change); self.assertIn("评审", out, change)

    def test_工作目录没了或旧版判的要重判(self):
        self.passed(); f = loop.folder(self.name) / "ledger.jsonl"; rows = self.rows(); shutil.rmtree(self.wt); self.reopened("工作目录不在了")
        for m in f.parent.glob(f.name + ".*"): m.unlink()
        f.write_text("".join(json.dumps({k: v for k, v in r.items() if k not in ("seal", "state", "tree", "base", "worktree", "head", "same_as")}, ensure_ascii=False) + "\n" for r in rows))
        self.reopened("旧版判的没记内容")


class Recheck(TestCase):
    """换过验收脚本，旧的红不算。"""

    def setUp(self):
        super().setUp()
        self.far = self.d / "check/run.sh"; write(self.d, {"check/run.sh": "grep -q 好的 app.txt\n"})
        self.new(check=f"bash {self.far}"); self.assertEqual(self.judge()[0], 1); (self.wt / "app.txt").write_text("好的\n"); self.assertEqual(self.judge()[0], 0); self.review()
        self.assertIn("达标", self.next()[1])

    def test_换过验收文件要重新判红(self):
        self.far.write_text("grep -q 好的 app.txt  # 修过\n"); self.recheck()
        self.assertNotIn("达标", self.next()[1]); self.assertEqual(self.judge()[0], 0); self.review(); self.assertNotIn("达标", self.next()[1], "还没在没改过的代码上判过")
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


if __name__ == "__main__":
    unittest.main()
