"""五系部提效那份清单的自测：python3 -I test_flow.py。清单每条一个场景，测试名里写着清单几。
借 test_small_fixes.py 的临时仓库底座；gh 和 orca 用假的，不上网，不碰真的仓库。"""
import concurrent.futures, contextlib, datetime as dt, importlib.util, json, os, pathlib, re, shutil, signal, subprocess, sys, tempfile, threading, time, types, unittest, unittest.mock

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("test_small_fixes", pathlib.Path(__file__).with_name("test_small_fixes.py"))
fixes = sys.modules[spec.name] = importlib.util.module_from_spec(spec); spec.loader.exec_module(fixes)
from test_small_fixes import HOME, SKILLS, Task, loop, mod, quiet, sh, write

ROOT = SKILLS.parent
FIXED = "grep -q 好的 app.txt\n"  # 验收真正查的那件事


class Flow(Task):
    def put(self, files):
        write(self.wt, files); sh(self.wt, "git", "add", "-A"); sh(self.wt, "git", "commit", "-qm", "change")

    def owned(self, n=1, **more):
        """验收由 worker 写成 tests/new.sh 的契约，清单 n 条。"""
        return self.new(**{"check": "bash tests/new.sh", "case": [f"输入 {i} | 结果 {i}" for i in range(1, n + 1)], "tests": ["tests/*"], **more})

    def at(self, call):
        """不走整套 judge，只调里面的一步：call(工作区, 契约, 分叉点, HEAD)。"""
        c = loop.load(self.name)[0]; return call(self.wt, c, c["base"], sh(self.wt, "git", "rev-parse", "HEAD"))

    def judges(self, want, *said, **how):
        code, out = self.judge(**how); self.assertEqual(code, want, out)
        for x in said: self.assertIn(x, out)
        return out

    def stops(self, call, *said):
        """不收，说清为什么，账本一行没多。"""
        was = self.rows()
        with self.assertRaises(SystemExit) as e: call()
        for x in said: self.assertIn(x, str(e.exception))
        self.assertEqual(self.rows(), was)

    def cli(self, path, *args, **env):
        r = subprocess.run([sys.executable, "-B", str(SKILLS / path), *map(str, args)], cwd=self.d, env={**os.environ, **env}, capture_output=True, text=True, stdin=subprocess.DEVNULL); return r.returncode, r.stdout + r.stderr

    def fake(self, name, text):
        """一条假命令。"""
        f = self.d / "bin" / name; write(f.parent, {name: f"#!{sys.executable}\nimport json, os, sys\n{text}"}); f.chmod(0o755); return f


TestCase = Flow  # run.py 照「class X(TestCase)」这一行找测试组


class Tests(TestCase):
    """一、验收由 worker 写成仓库里的测试。"""
    FILES = {**Task.FILES, ".gitignore": "deps/\n", "tests/old.sh": "true\n", "run.sh": "true\n", "gone.txt": "要删的\n", "old name.txt": "要改名的\n", "thing": "文件变目录\n", "web/a.txt": "子工程\n"}

    def prove(self, limit=20, **more):
        """只查清单、干净目录、旧代码那三样，契约里的几项临时换掉：(哪几样不对, 打出来的话)。"""
        got, out = quiet(lambda: self.at(lambda wt, c, base, head: loop.proven(wt, {**c, **more}, base, head, self.d, limit))); return got or [], out

    def test_清单1_缺哪条点名_12不算1(self):
        self.assertIn("3. 输入 3 | 结果 3", self.owned(3)); flaws = lambda: self.prove()[0]
        self.put({"app.txt": "好的\n", "tests/new.sh": "# 清单 1\n# 清单 2\n" + FIXED}); self.judges(1, "清单第 3 条没有测试"); self.assertIn("清单第 3 条没有测试", self.next()[1])
        self.put({"tests/new.sh": "# 清单 12\n# 清单2\ntest_清单_3() { :; }\n" + FIXED}); self.assertRegex("".join(flaws()), "^清单第 1 条没有测试")
        self.put({"tests/new.sh": "# 清单 12，清单 1\n# 清单2\ntest_清单_3() { :; }\n" + FIXED}); self.assertEqual(flaws(), [])

    def test_清单2_新测试在旧代码上也绿(self):
        self.owned(); self.put({"app.txt": "好的\n", "tests/new.sh": "# 清单 1\ntrue\n"}); self.judges(1, "新测试在旧代码上也是绿的，没测到要改的东西"); self.assertFalse(self.rows()[-1].get("red"))

    def test_清单2_旧代码上命令找不到_不算红过(self):
        """红要由新测试自己报出来。入口、要调的命令旧代码里没有的，新测试一行没跑。"""
        self.owned(check="bash tools/accept.sh"); (self.wt / "run.sh").chmod(0o755); self.put({"need.py": "print('{}')\n", "tools/accept.sh": "bash tests/new.sh\n", "tests/new.sh": "# 清单 1\ntrue\n"})
        self.judges(1, "没跑起来", "退出码 127", "--tests", "red.log"); self.assertFalse(self.rows()[-1].get("red"))
        write(self.d / "checks", {"x.py": f"import json, subprocess\njson.loads(subprocess.run([{sys.executable!r}, 'need.py'], capture_output=True, text=True).stdout)\n"}); far = f"{self.d}/checks/x.py"
        for check, *said in (("./run.sh", "没跑起来", "退出码 126", "自己接住"), (f"{sys.executable} {far}", "没跑起来", "x.py", "JSONDecodeError")):  # 仓库外的脚本在旧代码上自己崩了，也没测着
            with self.subTest(check):
                got, _ = self.prove(check=check, outside={far: ""}); self.assertEqual(len(got), 1)
                for x in said: self.assertIn(x, got[0])
        got, out = self.prove(check="echo 前面的; ./run.sh || { echo 新命令没过; exit 1; }"); self.assertEqual(got, []); self.assertIn("新命令没过\n", out); self.assertIn("退出码 1", out)  # 自己接住的算，红在哪打到屏幕上

    HAS = "[ -e need.txt ]"  # 改完才有的文件

    def test_清单2_旧代码上到点被掐_不算红过(self):
        self.owned(); self.put({"need.txt": "", "tests/new.sh": "# 清单 1\n"})
        got, _ = self.prove(2, check=f"{self.HAS} || sleep 60"); self.assertEqual(len(got), 1); self.assertRegex(got[0], "没跑起来（超过 2 秒.*自己设时限")
        self.assertEqual(self.prove(check=f"{self.HAS} || exit 124")[0], [])  # 测试自己设时限退出的，是它报的没过
        got, _ = self.prove(2, check=self.HAS, setup="sleep 60"); self.assertEqual(len(got), 1); self.assertRegex(got[0], "干净目录跑不起来（超过 2 秒")

    def test_清单2_旧代码上准备命令没跑成_不算红过(self):
        self.owned(); self.put({"need.txt": "", "tests/new.sh": "# 清单 1\n"})
        for more, said in ((self.HAS, "退出码 1"), (f"{self.HAS} || sleep 60", "超过 2 秒")):
            got, _ = self.prove(2, check=self.HAS, setup=more); self.assertEqual(len(got), 1); self.assertRegex(got[0], f"没跑起来（准备命令{said}.*recheck --setup")
        self.assertEqual(self.prove(check=f"[ ! -e ro ] || exit 0; mkdir ro; touch ro/x; chmod 555 ro; {self.HAS}")[0], [])  # 上一遍留下的只读目录清得掉，不混进这一遍

    def test_清单3_新绿旧红算过_不用另判基线(self):
        """这一条从命令行走，新加的参数都带上。"""
        go = lambda *a: self.cli("action/scripts/loop.py", *a); self.name += "c"
        code, out = go("new", self.name, "--repo", self.repo, "--base", "main", "--goal", "改好", "--out", "别的", "--check", "bash tests/new.sh", "--case", "空的 | 报错", "--tests", "tests/*", "--setup", "true"); self.assertEqual(code, 0, out)
        self.assertIn("可以派 worker", go("next", self.name)[1]); self.put({"app.txt": "好的\n", "tests/new.sh": "# 清单 1\n" + FIXED})
        code, out = go("judge", self.name, "--worktree", self.wt, "--digest", re.search(r"契约指纹 (\w+)", out)[1]); self.assertEqual(code, 0, out)
        write(self.d, {"r.json": json.dumps({"score": 90, "goal_met": True, "findings": [], "evidence": "有", "lesson": "无"})}); self.assertEqual(go("review", self.name, "--file", self.d / "r.json", "--round", 1, "--unchecked", "手写的")[0], 0)
        self.assertIn("达标", go("next", self.name)[1]); self.assertEqual([r["kind"] for r in self.rows()], ["judge", "review"])

    def test_清单4_新加的删掉的改名的都还原(self):
        self.owned(); sh(self.wt, "git", "rm", "-q", "gone.txt", "thing"); sh(self.wt, "git", "mv", "old name.txt", "新名字.txt"); (self.wt / "run.sh").chmod(0o755)
        self.put({"app.txt": "好的\n", "added.txt": "新加的\n", "thing/inner.txt": "目录里的\n", "tests/new.sh": "# 清单 1\nfind . -type f ! -name .git | sort\n[ ! -x run.sh ] || echo 能执行\ntouch made.txt\n" + FIXED}); self.judges(0)
        clean, red = ((loop.folder(self.name) / f"round-01/{x}.log").read_text() for x in ("clean", "red"))
        for here, gone, x in ((red, clean, ("gone.txt", "old name.txt", "./thing\n")), (clean, red, ("added.txt", "新名字.txt", "thing/inner.txt", "\n能执行\n"))):
            for y in x: self.assertIn(y, here); self.assertNotIn(y, gone)
        for x in (clean, red): self.assertIn("tests/new.sh", x); self.assertIn("tests/old.sh", x); self.assertNotIn("made.txt", x)  # 上一遍跑出来的，不带进这一遍

    def test_清单5_干净目录缺依赖_说的是环境(self):
        write(self.wt, {"deps/lib.sh": "true\n"})  # 忽略名单里的，提交不了
        self.owned(); self.put({"app.txt": "好的\n", "tests/new.sh": "# 清单 1\n. deps/lib.sh || exit 1\n" + FIXED}); out = self.judges(1, "干净目录跑不起来", "环境", "--setup")
        for x in ("没测到", "红过", "旧代码"): self.assertNotIn(x, out)
        self.recheck(setup="mkdir -p deps && echo true > deps/lib.sh"); self.judges(0)

    def test_清单6_怎么结束都收拾干净(self):
        """Ctrl-C 走整套 judge，别的直接用那个临时工作区。"""
        write(self.wt, {"deps/here": ""}); (self.d / "tmp").mkdir(); mark = self.d / "mark"; trees = lambda: sh(self.repo, "git", "worktree", "list").count("\n"); was = trees(); hangs = 'sleep 60 & echo $! > "$MARK"; wait\n'
        self.addCleanup(signal.signal, signal.SIGINT, signal.signal(signal.SIGINT, signal.default_int_handler))  # 放后台跑的，shell 会让它忽略 Ctrl-C
        self.owned(); self.put({"app.txt": "好的\n", "tests/new.sh": "# 清单 1\n[ -e deps/here ] && exit 0\n" + hangs})  # 工作区里马上过，干净目录里睡着
        def one(cmd, limit):
            with loop.clean(self.wt, "HEAD") as d: self.assertEqual(trees(), was + 1); return loop.attempt(cmd, d, limit)[:2]
        def send(sig):
            while not (mark.exists() and mark.read_text().strip()): time.sleep(0.02)
            os.kill(os.getpid(), sig)
        ways = {"正常": lambda: self.assertEqual(one("mkdir -p ro/in; touch ro/in/x; chmod 555 ro/in ro", 20), (0, "退出码 0")),  # 只读目录也要删得掉
                "超时": lambda: self.assertEqual(one(hangs, 2), (None, "超过 2 秒，停掉了")), signal.SIGTERM: lambda: one(hangs, 60), signal.SIGINT: self.judge}
        with unittest.mock.patch.object(tempfile, "tempdir", str(self.d / "tmp")), unittest.mock.patch.dict(os.environ, {"MARK": str(mark)}):
            for how, go in ways.items():
                with self.subTest(how):
                    mark.unlink(missing_ok=True); rows = self.rows()
                    if isinstance(how, str): go()
                    else:
                        threading.Thread(target=send, args=(how,), daemon=True).start()
                        with self.assertRaises((KeyboardInterrupt, SystemExit)): go()
                    self.assertEqual(self.rows(), rows); self.assertEqual(trees(), was); self.assertEqual(os.listdir(self.d / "tmp"), [])
                    if mark.exists():
                        with self.assertRaises(ProcessLookupError):  # 睡着的那个也收掉了
                            for _ in range(100): os.kill(int(mark.read_text()), 0); time.sleep(0.02)

    # 加 --tests 那天，仓库里每份账本有几行、照那几行 next 的结论是什么。账本只追加，前几行不会变
    REVIEW, SWAPPED, FULL, DONE = "继续：验收命令过了，还差评审：开新会话评一次", "继续：换过验收文件，旧的结果不算：在没改过的代码上重判一次（要不通过），再判现在这份", "停：到了 3 轮上限", "达标：验收命令通过，评审 {} 分并确认目标达到。交给主人合并"
    THEN = {"ci-docs": (4, REVIEW), "ci-slow": (3, "继续：基线不通过，可以派 worker"), "converter-finish": (9, SWAPPED), "converter-mineru": (12, FULL), "cp-dead-code": (8, FULL), "cp-defects": (13, FULL), "external-skills": (9, DONE.format(90)),
            "faculty-names": (8, DONE.format(93)), "move-converter": (9, SWAPPED), "move-site": (9, SWAPPED), "off-old-repo": (13, REVIEW), "plan-align": (17, DONE.format(90)), "reading-263": (2, REVIEW),
            "reading-263-finish": (1, "继续：还没判过基线。先在没改过的工作目录上判一次，应该不通过"), "readme-home": (7, "继续：第 2 轮不通过，已花 0.00 美元"), "s01-viral-script": (4, REVIEW), "skills-anywhere": (7, DONE.format(85)),
            "tempo-forward": (5, REVIEW), "trial-split": (1, "继续：基线不通过，可以派 worker"), "trial-tests": (4, "停：花到 17.04 美元，上限 15.0"), "video-three-fixes": (10, "停：花到 33.11 美元，上限 20.0")}

    def test_清单7_没给tests的老账本结论不变(self):
        here = {n: ROOT / "data/loops" / n for n in self.THEN if (ROOT / "data/loops" / n / "ledger.jsonl").exists()}; self.assertTrue(here)  # 以后归档走的不比
        for n, d in here.items():
            rows = [json.loads(x) for x in (d / "ledger.jsonl").read_bytes().split(b"\n")[:self.THEN[n][0]]]
            with self.subTest(n): self.assertEqual("：".join(loop.decide(json.loads((d / "contract.json").read_text()), rows, dt.datetime(2026, 12, 31))), self.THEN[n][1])

    def test_写错的不立(self):
        case = ["空的 | 报错"]
        for more, said in (({"case": [" "]}, "--case"), ({"case": ["只有一半"]}, "--case"), ({"case": ["空的 | "]}, "--case"), ({"tests": ["tests/*"]}, "--case"), ({"case": case, "tests": ["/tmp/x"]}, "--tests"), ({"case": case, "tests": ["../x"]}, "--tests"), ({"case": case, "tests": ["."]}, "--tests"), ({"case": case, "setup": "true"}, "--tests"),
                           ({"case": case, "tests": ["tests/*", "tests/conftest.py"]}, "recheck --allow")):
            self.stops(lambda: self.new(**more), said); self.assertFalse(loop.folder(self.name).exists(), more)
        self.assertTrue(loop.theirs("app/[id]/a.test.ts", ["app/[id]/a.test.ts"], [])); self.assertTrue(loop.meets("ab/" * 340, "ab/*" + "ab/" * 339))  # 文件名里真有方括号的，原样写就认；路径再长也算得完
        self.owned(check="(cd web && bash tests/new.sh)", tests=["web/tests/new*"]); self.stops(lambda: self.recheck(setup="echo 'x"), "引号")  # 测试还没写，也算点了名，不用再给 web 表态


class Walls(TestCase):
    """--protect 护着的和 --tests 放开的撞上了，写得更细的算，打印的跟判的一样。"""
    FILES = {**Task.FILES, "tests/old.sh": "true\n", "tests/golden/a.txt": "42\n", "tests/b.snap": "旧的\n", "tests/unit/c.snap": "旧的\n", "app/[id]/a.ts": "旧的\n"}

    def walls(self, tests, protect):
        """立一份契约，回打印的「不能改」里的每一项。"""
        return self.owned(tests=tests, protect=protect).split("动了这一轮作废：")[1].split("\n")[0].split("、")

    def test_护标准答案_别的归worker(self):
        for n, protect in enumerate(("tests/golden", "tests/golden/*")):
            with self.subTest(protect):
                self.name += str(n); self.assertIn(protect, self.walls(["tests/**"], [protect]))
                self.put({"app.txt": "好的\n", "tests/new.sh": "# 清单 1\n" + FIXED}); self.judges(0); self.put({"tests/golden/a.txt": "43\n"}); self.judges(3, "作废", "不能动的文件：tests/golden/a.txt。"); sh(self.wt, "git", "reset", "-q", "--hard", "main")

    def test_写得更细的算(self):
        """每行：放开的, 护着的, 动了作废的, 能动的, 打印的清单里那一项。"""
        for n, (tests, protect, bad, free, said) in enumerate((
                (["tests/new.sh"], ["tests/"], ["tests/golden/a.txt", "tests/newer.sh", "tests/old.sh"], ["tests/new.sh"], "tests/（归你写的 tests/new.sh 除外）"),
                (["tests/new*"], ["tests"], ["tests/newer/conftest.py", "tests/old.sh"], ["tests/New.sh", "tests/newer/x.sh"], "tests（归你写的 tests/new* 除外）"),
                (["tests/**"], ["tests/old.sh"], ["tests/old.sh"], ["tests/new.sh"], "tests/old.sh"),
                (["tests/*", "tests/golden/new*"], ["Tests/Golden"], ["tests/golden/a.txt", "tests/golden/b.txt"], ["tests/golden/new.txt", "tests/new.sh"], "Tests/Golden（归你写的 tests/golden/new* 除外）"),
                (["**/*.sh"], ["tests/golden"], ["tests/golden/new.sh"], ["tests/new.sh"], "tests/golden"),
                (["tests/new.sh", "tests/*.txt"], ["tests/*.snap", "tests/golden"], ["tests/b.snap", "tests/golden/a.txt"], ["tests/new.sh", "tests/x.txt"], "tests/*.snap"),  # 碰不到一起的不拦
                (["tests/b*"], ["tests/[ab].snap"], ["tests/b.snap"], ["tests/b.sh"], "tests/[ab].snap"),
                (["app/*"], ["app/[id]"], ["app/[id]/a.ts", "app/[id]/b.ts"], ["app/b.ts", "app/i/c.ts"], "app/[id]"), (["app/[id]/b.ts"], ["app"], ["app/[id]/a.ts", "app/b.ts"], ["app/[id]/b.ts"], "app（归你写的 app/[id]/b.ts 除外）"))):  # 名字里真有方括号的
            with self.subTest(tests=tests, protect=protect):
                self.name += str(n); self.assertIn(said, self.walls(tests, protect)); self.put(dict.fromkeys(bad + free, "exit 0\n"))
                self.assertEqual(self.at(lambda wt, c, base, _: loop.touched(wt, c, base, base)), bad); sh(self.wt, "git", "reset", "-q", "--hard", "main")

    def test_分不出听谁的_不立(self):
        for t, p in (("tests/*", "tests/*.snap"), ("tests/*", "tests/"), ("tests/*", "tests"), ("tests/old.sh", "tests/old.sh"), ("tests/*", "**/*.snap"), ("tests/unit/*", "tests/**/*.snap"), ("tests/unit", "tests/*.snap"), ("Tests/b*", "tests/[ab]*.snap"), ("app.?xt", "**/*.txt")):
            with self.subTest(tests=t, protect=p): self.stops(lambda: self.owned(tests=[t], protect=[p]), "分不出听谁的", t, p); self.assertFalse(loop.folder(self.name).exists())


class Rounds(TestCase):
    """二、重判和评审同时开。"""
    FILES = {**Task.FILES, "scripts/check.sh": 'for i in $(seq 160); do [ -e "${GO:-/}" ] && break; sleep 0.05; done\n' + FIXED}

    def test_清单8_验收还在跑_补丁写好了_路径打出来了(self):
        self.new(); self.judged("好的，评过的\n"); self.review(); (self.wt / "app.txt").write_text("好的，又改了\n"); go = self.d / "go"; write(loop.folder(self.name), {"round-02/check.log": "上次没判完留下的\n"})
        p = subprocess.Popen([sys.executable, "-B", str(SKILLS / "action/scripts/loop.py"), "judge", self.name, "--worktree", str(self.wt), "--digest", self.digest], cwd=self.d, env={**os.environ, "GO": str(go)}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        said = p.stdout.readline()
        while "since.patch" not in said and (x := p.stdout.readline()): said += x
        files = [pathlib.Path(x) for x in re.findall(r"/\S+?\.patch", said)]; self.assertIsNone(p.poll(), said); self.assertEqual([f.name for f in files], ["diff.patch", "since.patch"])
        for f in files: self.assertIn("+好的，又改了", f.read_text())
        self.assertFalse(files[0].with_name("check.log").exists()); go.touch(); out = p.communicate(timeout=20)[0]; self.assertEqual(p.returncode, 0, out)

    def test_清单9_隔了一轮才记_记到评的那轮(self):
        self.new(); self.judged("好的\n"); self.judged("好的，又改了\n"); f = self.d / "review-1.json"; r = self.d / "r.json"
        for x in (f, r): x.write_text(json.dumps({"score": 90, "goal_met": True, "findings": [], "evidence": "有", "lesson": "无"}))
        say = lambda file, n: lambda: quiet(loop.review, types.SimpleNamespace(name=self.name, file=str(file), round=n, worktree=None, unchecked="手写的"))
        self.stops(say(r, None), "--round"); self.stops(say(f, 2), "--round"); say(f, None)(); self.assertEqual(self.rows()[-1]["round"], 1); self.assertIn("基线没红过", self.next()[1])  # 评审这关过了
        self.assertIn("第 1 轮评审以后", self.at(lambda wt, c, base, head: loop.after_review(wt, self.rows(), base, sh(wt, "git", "rev-parse", "HEAD^{tree}"), self.d / "x.patch")))

    def test_清单10_那一轮还没判完就记_不收(self):
        self.new(); self.judge(); self.stops(lambda: self.review(n=1), "第 1 轮还没判完"); write(loop.folder(self.name), {"round-01/diff.patch": "判到一半断了，那时候的改动\n"}); self.judged("好的\n"); self.assertEqual(self.rows()[-1]["round"], 2)
        for n in (0, 1, 3): self.stops(lambda: self.review(n=n), f"第 {n} 轮还没判完")

    def test_清单21_目标没达到_必改全驳回_停下问主人(self):
        self.new(); self.judged("好的\n"); self.review(met=False, findings=[self.found()]); self.mark("1 判错了：看漏了一行")
        for _ in range(2):  # 再判一次也一样
            code, out = self.next(); self.assertEqual(code, 2, out); self.assertIn("停：评审说目标没达到，必改都驳回了，去问主人", out); self.assertNotIn("另评", out); self.judge()

    def test_必改要改的不在仓库里_说清怎么标(self):
        self.new(); self.judged("好的\n"); self.review(findings=[self.found()]); self.mark("1 修了"); self.judge(); self.blocked("内容跟评过的那份一样，先改了再判", "改在仓库外的", "标「不重要」", "理由写改在哪")

    def test_评审还没交新的_不叫人另开(self):
        self.new(); self.judged("好的\n"); f = self.d / "review-1.json"; write(self.d / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", str(self.wt.resolve())), {"a.jsonl": "".join(json.dumps(
            {"type": k, "timestamp": "2026-12-30T10:00:00.000Z", "message": m}) + "\n" for k, m in {"user": {"content": "照 reviewer.md 评，写到 review-1.json"}, "assistant": {"model": "claude-opus-5-6"}}.items())})
        say = lambda: quiet(loop.review, types.SimpleNamespace(name=self.name, file=str(f), worktree=str(self.wt), unchecked=None, model="claude-opus-5-6"))[1]
        with unittest.mock.patch.dict(os.environ, {"HOME": str(self.d)}):
            f.write_text("{}"); os.utime(f, (1e9, 1e9)); f.write_text(json.dumps({"score": 90, "goal_met": True, "findings": [], "evidence": "有", "lesson": "无"})); os.utime(f, (1e9, 1e9)); self.assertIn("等它交了新的再记", say())
            self.assertNotIn("开新会话", self.blocked("等它交了新的再记")); f.write_text("{}"); say(); self.blocked("开新会话评一次")  # 交了，读不出来


class Guards(TestCase):
    """三、该拦的由 loop.py 拦。"""

    def test_清单11_指纹空的写错的不收_对不上的作废(self):
        self.new()
        for x in ("", self.digest[:9], self.digest + " ", self.digest[:6] + " " + self.digest[6:], self.digest + "0", self.digest + "\n"): self.stops(lambda: self.judge(digest=x), "指纹")
        self.judges(3, "作废", digest="0" * 12); self.assertEqual(self.rows()[-1]["result"], "作废")

    def test_清单12_人在被判的工作区里_不判(self):
        self.new(); (self.d / "link").symlink_to(self.wt)
        for here in (self.wt, self.wt / "scripts", self.d / "link/scripts"):
            with contextlib.chdir(here): self.stops(self.judge, "工作区"); self.stops(lambda: self.judge(wt=self.d / "link"), "工作区")
        with contextlib.chdir(self.repo): self.judges(1)

    def test_清单13_验收命令写死工作区的绝对路径_不立(self):
        other = self.d / "other tree"; sh(self.repo, "git", "worktree", "add", "-q", "--detach", str(other)); (self.d / "link").symlink_to(self.wt); wt = self.wt
        with unittest.mock.patch.dict(os.environ, {"HOME": str(self.d)}):
            for x in (f"bash {wt}/scripts/check.sh", f'bash "{wt}/scripts/check.sh"', f"bash -c 'bash {wt}/scripts/check.sh'", f"cd {self.repo} && bash scripts/check.sh", f"cd '{other}' && bash scripts/check.sh", "bash ~/wt/scripts/check.sh", 'bash "$HOME/wt/scripts/check.sh"', f"bash {self.d}/link/scripts/check.sh", f"git -C {wt} status", f"bash {wt}/还没写的.sh"):
                self.stops(lambda: self.new(check=x), "相对路径"); self.assertFalse(loop.folder(self.name).exists(), x)
            self.stops(lambda: self.owned(setup=f"cp {self.repo}/x ."), "相对路径"); write(self.d, {"wt-notes/x.sh": FIXED}); self.new(check=f"bash {self.d}/wt-notes/x.sh")  # 名字开头一样的不算

    FILES = {**Task.FILES, "app.py": "import sys\nif 'x' in sys.argv: raise KeyError('被测的')\n"}

    def outside(self, name, text):
        """仓库外的验收脚本，回跑它的命令。"""
        write(self.d / "checks", {name: text}); return f"{'bash' if name.endswith('sh') else sys.executable} {self.d}/checks/{name}"

    def broke(self, name, text):
        """在工作区里真跑一遍，看算不算脚本自己崩了。"""
        r = subprocess.run(["/bin/bash", "-c", self.outside(name, text)], cwd=self.wt, capture_output=True, text=True); self.assertTrue(r.returncode); return loop.crashed({"outside": {f"{self.d}/checks/{name}": ""}}, r.returncode, r.stdout + r.stderr)

    def test_清单14_验收脚本自己崩了_没验成(self):
        for name, text in (("b.sh", "if true; then\n"), ("c.py", "def f(:\n"), ("d.py", "import json\njson.loads(open('app.txt').read())\n"), ("e.py", "{}['键']\n")):
            with self.subTest(text): self.assertIn(name, self.broke(name, text))
        self.new(check=self.outside("a.sh", "exit 127\n"))
        crash = lambda: (self.judges(4, "没验成"), self.assertIn("先修脚本", self.next()[1]), self.assertEqual(self.rows()[-1]["kind"], "crash")); crash(); self.put({"app.txt": "好的\n"}); crash()  # 没改过代码的、改过的，都一样
        self.outside("a.sh", FIXED); self.recheck(); self.judges(0, "第 1 轮"); self.review(); self.assertIn("基线没红过", self.next()[1])  # 不占轮次，不算红过
        rows = self.rows(); done = [{"kind": "baseline", "round": 0, "result": "不通过"}, *rows[-2:]]; self.assertEqual([loop.decide(loop.load(self.name)[0], x, dt.datetime.now())[0] for x in (done, [*done, rows[1]])], ["达标", "继续"])  # 达标以后又没验成的，先修脚本

    def test_清单14_被测的代码报错和断言没过_是不通过(self):
        run = "import subprocess, sys\n"; self.new(check=self.outside("x.sh", f"{sys.executable} app.py x\n")); self.assertNotIn("没验成", self.judges(1)); self.assertEqual(self.rows()[-1]["result"], "不通过")
        for name, text in (("a.py", run + "r = subprocess.run([sys.executable, 'app.py', 'x'], capture_output=True, text=True); print(r.stderr); sys.exit(1)\n"), ("b.py", "import sys; sys.argv.append('x'); sys.path.insert(0, '.'); import app\n"), ("c.py", "assert '好的' in open('app.txt').read(), '还没改'\n"),
                           ("d.py", run + "subprocess.run([sys.executable, 'app.py', 'x'], check=True)\n"), ("e.py", "import unittest\nclass T(unittest.TestCase):\n    def test_a(self): {}['键']\n    def test_b(self): self.assertIn('好的', open('app.txt').read())\nunittest.main()\n")):
            with self.subTest(text): self.assertEqual(self.broke(name, text), "")


class Cite(TestCase):
    """五、说法和链接带原话。"""
    FILES = {"app.py": "第一行的原话\n第二行的原话\n第三行的原话\n", "docs/a.md": "旧的 [app.py:3]。\n"}
    kb = mod("perception/scripts/kb.py")

    def setUp(self):
        super().setUp(); self.sha = sh(self.repo, "git", "rev-parse", "HEAD"); sh(self.repo, "git", "remote", "add", "origin", "https://github.com/o/r.git")
        self.enterContext(contextlib.chdir(self.wt)); self.enterContext(unittest.mock.patch.object(self.kb.web, "get", self.fetch)); self.got = []

    def fetch(self, url, *a, **k): self.got.append(url); raise OSError("404")

    def link(self, lines, ref=None, path="app.py"): return f"https://github.com/o/r/blob/{ref or self.sha}/{path}#{lines}"

    def cite(self, draft=None, file=".temp/quotes.md", render=False, changed=None, skip=()):
        if draft is not None: write(self.wt, {".temp/quotes.md": draft})
        return quiet(self.kb.cmd_cite, types.SimpleNamespace(file=file, render=render, changed=changed, skip=list(skip)))

    def test_清单15_原话在那几行才算(self):
        say = lambda tags: "".join(f"- 它写着「第二行的原话」[{t}]。\n" for t in tags)
        code, out = self.cite(say(("app.py:2", "app.py:1-3", self.link("L2"), self.link("L1-L3")))); self.assertEqual(code, 0, out); self.assertEqual(self.got, [])  # 本机仓库里有的，不上网
        bad = ("app.py:1", "app.py:3", "没有.py:2", "没有.pem:2", "app.py:9", "app.py:2-9", "app.py:0", "app.py:3-1", self.link("L1"), self.link("L9"), self.link("L2", "main"), self.link("L2", self.sha[:12]), self.link("L2", path="none.py"))
        code, out = self.cite(say(bad)); self.assertEqual(code, 1, out); self.assertIn(f"{len(bad)} 处不对", out); self.assertRegex(out, "没有.pem:2.*按约定不打开")
        for t in bad: self.assertRegex(out, rf"不对：.*{re.escape(t)}", t)
        write(self.wt, {"sub/app.py": "别的\n"})
        with contextlib.chdir(self.wt / "sub"): self.assertEqual(self.kb.lines("app.py"), ["别的"])  # 换个目录，同名的是另一个文件
        far, text = self.link("L2", "a" * 40), "甲\n第二行的原话\n".encode()  # 本机没有这个提交，上网取
        with unittest.mock.patch.object(self.kb.web, "get", lambda url, *a, **k: self.got.append(url) or text): code, out = self.cite(say([far]))
        self.assertEqual(code, 0, out); self.assertEqual(self.got[-1], f"https://raw.githubusercontent.com/o/r/{'a' * 40}/app.py")

    def test_清单15_render换成点得开的(self):
        sh(self.repo, "git", "update-ref", "refs/remotes/origin/main", self.sha); write(self.wt, {".temp/x.txt": "第二行的原话\n"}); code, out = self.cite("甲「第二行的原话」[app.py:2]。乙「第二行的原话」[.temp/x.txt:1]。\n", render=True); self.assertEqual(code, 0, out)
        self.assertIn(f"({self.link('L2')})", out); self.assertIn("（.temp/x.txt 第 1 行）", out)

    def test_清单16_新链接要带原话(self):
        self.assertEqual(self.cite(changed="main", file=None)[0], 0)  # 没有新链接
        a, b, moved = self.link("L2"), self.link("L3"), self.link("L1"); self.put({"docs/a.md": f"旧的\n说法[见]({a})，另一句 [app.py:1]。\n", "docs/b.md": f"[见]({b})，挪过来的 [app.py:3]。\n", "docs/moved/c.md": f"[见]({moved})\n"})
        code, out = self.cite(changed="main", file=None); self.assertEqual(code, 1, out)
        for x in (a, b, moved, "app.py:1"): self.assertIn(x, out)
        self.assertNotIn("app.py:3", out)  # 从别的文件挪过来的不算新的
        have = f"甲「第二行的原话」[{a}]。\n乙「第一行的原话」[app.py:1]。\n"; code, out = self.cite(have + f"丙没带原话 [{b}]。\n", changed="main", skip=["docs/moved/*"]); self.assertEqual(code, 1, out); self.assertIn(b, out); self.assertNotIn(a, out)
        code, out = self.cite(have + f"丙「第三行的原话」[{b}]。\n", changed="main", skip=["docs/moved/*"]); self.assertEqual(code, 0, out); self.assertRegex(out, rf"放过.*{re.escape(moved)}")

    def test_清单16_只认这个仓库里的_不去家目录找(self):
        home = self.d / "home"; write(home, {"搬走了.py": "只有家里有的话\n", ".temp/quotes.md": "旧的「没有的话」[没有.py:1]。\n"}); self.enterContext(unittest.mock.patch.object(self.kb, "HOME", home))
        self.put({"docs/b.md": "见 [搬走了.py:1]。\n"}); code, out = self.cite("甲「只有家里有的话」[搬走了.py:1]。\n", changed="main"); self.assertEqual(code, 1, out); self.assertIn("没有这个文件", out)
        self.put({"docs/b.md": "见 [app.py:2]。\n"}); write(self.wt, {".temp/quotes.md": "甲「第二行的原话」[app.py:2]。\n"})
        sh(self.repo, "git", "update-ref", "refs/remotes/origin/main", self.sha)
        with contextlib.chdir(self.wt / "docs"): code, out = self.cite(changed="main", file=None, render=True)  # 在子目录里跑，交活单和路径都从仓库根算
        self.assertEqual(code, 0, out); self.assertIn(self.link("L2"), out)
        (self.wt / ".temp/quotes.md").unlink(); code, out = self.cite(changed="main"); self.assertEqual(code, 1, out); self.assertNotIn("没有.py", out)  # 没写交活单，不拿家里留着的那份

    def test_清单16_git没跑成就停_不当成没有新链接(self):
        go = lambda base="main": self.stops(lambda: self.cite(changed=base, file=None), "没跑成", said); self.put({"docs/a.md": "旧的 [app.py:3]，新加的 [app.py:2]。\n"}); real = subprocess.run
        for name in ("diff", "ls-files"):
            said = f"fatal: {name} 坏了"
            with self.subTest(name), unittest.mock.patch.object(subprocess, "run", lambda cmd, *a, **k: subprocess.CompletedProcess(cmd, 128, b"", said.encode()) if name in cmd else real(cmd, *a, **k)): go()
        sh(self.repo, "git", "config", "uploadpack.allowFilter", "true"); part = self.d / "part"; sh(self.d, "git", "clone", "-q", "--filter=blob:none", "-b", "work", f"file://{self.repo}", str(part))
        with contextlib.chdir(part), self.subTest("省略内容的克隆"): said = "promisor remote"; go("origin/main")
        write(self.wt, {".gitattributes": "*.md filter=bad\n"}); sh(self.wt, "git", "config", "filter.bad.clean", "false"); sh(self.wt, "git", "config", "filter.bad.required", "true"); (self.wt / "docs/a.md").write_text("又改了 [app.py:2]。\n")
        with self.subTest("过滤器坏了"): said = "clean filter 'bad' failed"; go()

    @unittest.mock.patch.object(sys.modules["public_check"], "LOCKED", re.compile(r"\.skip$"))  # 拿 .skip 当按约定不打开的，不真写一个像密钥的文件
    def test_清单16_没看过的文件不当成没有新链接(self):
        write(self.wt, {".gitattributes": "docs/* -diff\n", "docs/a.md": "旧的 [app.py:3]，新加的 [app.py:2]。\n", "docs/b.skip": "[app.py:1]\n"})
        code, out = self.cite(changed="main", file=None); self.assertEqual(code, 1, out); self.assertRegex(out, "docs/a.md .*app.py:2"); self.assertRegex(out, "docs/b.skip 按约定不打开，没查.*--skip"); self.assertNotIn("app.py:1", out); self.assertIn("指到行的链接 1 条", out)
        code, out = self.cite("见「第二行的原话」[app.py:2]。\n", changed="main", skip=["docs/b.skip"]); self.assertEqual(code, 0, out); self.assertRegex(out, "放过 docs/b.skip")


class Asks(TestCase):
    """七、请主人拍板，没写依据就发不出去。"""

    def ask(self, *args):
        """回 (退出码, 打出来的话, orca 收到的每次调用)。"""
        seen = self.d / "seen"; seen.write_text(""); orca = self.fake("orca", f"open({str(seen)!r}, 'a').write(json.dumps(sys.argv[1:]) + '\\n')\n")
        return *self.cli("action/scripts/ask.py", *args, ORCA_CLI_COMMAND=str(orca)), [json.loads(x) for x in seen.read_text().splitlines()]

    def test_清单17_没依据不发_有依据只调一次(self):
        base = ("94", "--status", "needs-you", "--comment", "PR #42 在 2026-12-30 开工，12-31 写好了，见 a/b.py:42 和 c.sh:7-9。锁文件里 65 条漏洞，补丁都打上了。", "--ask", "现在合吗？会不会失败？", "--option", "先合 | 不影响线上", "--option", "先放着")
        code, out, sent = self.ask(*base); self.assertNotEqual(code, 0); self.assertEqual(sent, []); self.assertIn("锁文件里 65 条漏洞", out); self.assertIn("不影响线上", out); self.assertNotIn("写好了", out); self.assertNotIn("？", out)
        one = ("--basis", "65 条漏洞 | osv_left.py 打出 0"); code, out, sent = self.ask(*base, *one); self.assertNotEqual(code, 0); self.assertEqual(sent, []); self.assertNotIn("锁文件里", out)
        code, out, sent = self.ask(*base, *one, "--basis=先合 | ci.yml:3", "--basis", "不影响线上 | ci.yml:9"); self.assertEqual(code, 0, out); self.assertEqual(sent, [["bot", "item", "set", *base]])
        kept = (loop.ROOT / "asks.jsonl").read_text()
        for x in ("osv_left.py 打出 0", "锁文件里 65 条漏洞"): self.assertIn(x, kept)

    # 编号、网址、代码后面紧跟着中文的，量出来的小数，光一个数字加括号或反引号的，都是在报数
    COUNTS = """claude-opus-5评审全部通过没漏 | v2版本所有用户都不会受影响 | 见 https://x.com/a全部通过 | a/b.py:42全部过了 | docs/a.md没漏 | precision 0.95 | Recall 97.5，比上次高 | 改了 `12` 个文件 | 打出 `65 passed` | 跑完 `696 项` | 失败（5） | 失败 (5) | 发现bug3个 | 验收3/3PASS | precision0.95 | PR3个都绿 | loop.py:5处没改
        | 3次/day | 限速 5/min | 50ms/次 | 3.5GB/s | 跑出来是 "9/10 过了" | 10/12 通过 | 2048.5 MB | 2000 多条 | 2000 tests | 2026 年 5 个项目 | 2026年10/12 过了 | 12 月 5 个 PR | 7 个包 | PR 3 个都绿 | 30/44 过了 | 大约 10 美元 | 10-15 条 | 漏洞清零 | 一条不剩 | 不会断 | 全部通过了 | 先合 | 2,781 项 | 97% | 涨了 2 倍 | 3 点建议"""
    NAMED = """PR #42 在 12-30 写好了。 | 事项 94 下午 3 点前定 | 用 Opus 5.6 来跑 | Claude Sonnet 5.6评的 | 固定在 Ubuntu 24.04 | 升到 0.6.28 吗 | - 0.6.28 的配置 | **1. 旧库备份**。 | 2. 自动检查 | （1）先备份，（2）再切换 | 第 3 步先做 | 第 3 到 5 步 | 2026-12-31 18:00 停 | 2026 年 12 月 31 日，2026/12/31，2026.12.31，2026-12 | 12 月 31 日 | 2000 年以前的 | `check.py 1 2 3` | 周额度清零后再做
        | 看 docs/a/2026.md，2026/12/a.md，v0.6 | 看 `040-routine.md` 和 01-a/b.md | 公司 2027 产品规划 | 会不会丢？ | 头 `27f9603` 合进去，CI 运行 52811474899 | 合并PR 42吗 | 「全部通过」那格 | Next.js 16.4.1→16.5.3 | 见 https://x.com/a/2026?b=3#L5，再说 | @"/a b/第 2 批 19 篇.md" | 在 "/Users/x/Application Support/3b7/a.md" | glm-5.4上 | loop.py:42-50、a/b.py:7"""

    def test_清单17_哪些算报数(self):
        claims = mod("action/scripts/ask.py").claims  # 在用例里加载：旧代码没有这个脚本，写在外面整份测试都起不来
        for want, text in ((True, self.COUNTS), (False, self.NAMED)):
            for x in map(str.strip, text.split("|")):
                with self.subTest(x): self.assertEqual(bool(claims(x)), want)
        code, out, sent = self.ask("94", "--comment", "claude-opus-5评审全部通过没漏，v2版本所有用户都不会受影响", "--ask", "合吗？", "--option", "合"); self.assertEqual((code, sent), (1, []), out)

    def test_第一个参数不是事项号_不发(self):
        for x in ("--comment", "#94", "94x", "0"):
            code, out, sent = self.ask(x, *["改好了"] * (x == "--comment"), "--ask", "行吗？"); self.assertNotEqual(code, 0, x); self.assertEqual(sent, [], x); self.assertIn("没有发", out)

    def test_引错了不发_发了没记上账说清楚(self):
        code, out, sent = self.ask("94", "--comment-file", "/没有"); self.assertNotEqual(code, 0); self.assertEqual(sent, []); self.assertIn("没有发", out)
        for basis in ("65 条 | a.py:3", "改 | a.py:3", "165 条 | 我数过", "165 条"):
            code, out, sent = self.ask("94", "--comment", "改了 165 条。", "--basis", basis); self.assertNotEqual(code, 0, basis); self.assertEqual(sent, [], basis); self.assertIn("没有发", out); self.assertIn("没依据：改了 165 条。", out)
        write(loop.ROOT, {"asks.jsonl": "坏的\n"}); self.addCleanup((loop.ROOT / "asks.jsonl").unlink); code, out, sent = self.ask("94", "--ask", "行吗？"); self.assertEqual((code, len(sent)), (0, 1), out); self.assertIn("别再发一遍", out)

    def test_清单18_话里的引号反引号原样传到(self):
        base = ("94", "--status", "needs-you", "--comment", "它说 'x' 和 \"y\"\n`touch 坏了` $(touch 坏了) ; touch 坏了 \\ *", "--ask", "'行'`吗`$(touch 坏了)？", "--option", "行 | $HOME")
        code, out, sent = self.ask(*base); self.assertEqual(code, 0, out); self.assertEqual(sent, [["bot", "item", "set", *base]]); self.assertFalse(list(self.d.rglob("坏了")))


class Words(unittest.TestCase):
    """四、十、说法对齐。"""

    def test_清单19_三处四关同一句_没有旧说法(self):
        read = lambda name: (ROOT / name).read_text(); lead, worker = ("skills/action/references/" + x for x in ("lead.md", "worker.md")); docs = ["docs/concepts/" + x for x in ("subsystems/039-the-routine-system.md", "subsystems/040-routine-multi-agent-faculty.md", "user-guide/chat-essentials.md", "user-guide/skills-basics.md")]
        for f in ("skills/action/SKILL.md", "skills/contemplation/SKILL.md", ".claude/agents/reviewer.md"): self.assertIn("离谱的输入、某一步报错、每种状态遇每种事件、缓存少算了什么或被改脏", read(f), f)
        for f in ("skills/action/SKILL.md", lead, worker, "skills/action/references/presets.md", "SOUL.md", *docs):
            for old in (r"另派一个 worker 写，", "执行的那个写", "列清单、更新方案", "自己出题自己答"): self.assertNotRegex(read(f), old, f)
        for f, x in (("SOUL.md", "写验收脚本、更新方案也算"), ("SOUL.md", "验收清单我在任务书里自己列"), (lead, "--case"), (lead, "ask.py"), (lead, "merged"), (worker, "先提交测试、再提交改动"), (worker, "red.log")): self.assertIn(x, read(f), f)


class Merged(TestCase):
    """九、每周数一遍。"""

    def test_清单20_记过两件_打出中位和打回数(self):
        at = lambda name, hours: (dt.datetime.fromisoformat(json.loads((loop.folder(name) / "contract.json").read_text())["created"]).astimezone(dt.timezone.utc) + dt.timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
        when = {"9": None}; write(self.d, {"when": ""}); self.fake("gh", f"n = next(x for x in sys.argv if x.isdigit() or '/pull/' in x).split('/')[-1]; at = json.load(open({str(self.d / 'when')!r}))[n]\nprint(json.dumps({{'state': 'MERGED' if at else 'OPEN', 'mergedAt': at, 'url': 'https://github.com/o/r/pull/' + n}}))\n")
        with unittest.mock.patch.object(loop, "ROOT", self.d / "loops"), unittest.mock.patch.dict(os.environ, {"PATH": f"{self.d / 'bin'}:{os.environ['PATH']}"}):
            for n, name, hours, met in (("1", "one", 2, False), ("2", "two", 5, True)):
                self.name = name; self.new(); loop.note(name, kind="judge", round=1, result="通过", exit=0); self.review(met=met, findings=[] if met else [self.found()]); when[n] = at(name, hours)
            (self.d / "when").write_text(json.dumps(when)); merged = lambda name, pr: quiet(loop.merged, types.SimpleNamespace(name=name, pr=pr)); tally = lambda: quiet(loop.tally, None)[1]
            self.stops(lambda: merged("two", "9"), "没合"); self.stops(lambda: merged("two", "--web"), "--pr"); (self.d / "when").write_text(json.dumps({**when, "9": "昨天"})); self.stops(lambda: merged("two", "9"), "没查成"); self.assertIn("只有 0 件", tally()); merged("one", "#1"); merged("two", "https://github.com/o/r/pull/2"); out = tally()
            for x in ("只有 2 件", "中位 3.5 小时", "打回 1 件"): self.assertIn(x, out)


if __name__ == "__main__":
    if sys.argv[1:]: unittest.main()
    # 没点名的一条一个进程一起跑：一次 judge 起五六十个 git，挨个跑要好几分钟
    names = [t.id().partition(".")[2] for s in unittest.defaultTestLoader.loadTestsFromModule(sys.modules["__main__"]) for t in s]; began = time.time()
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as ex: bad = [r.stderr for r in ex.map(lambda n: subprocess.run([sys.executable, "-I", __file__, n], capture_output=True, text=True), names) if r.returncode]
    print(*bad, f"{len(names)} 条，{len(bad)} 条没过，{time.time() - began:.0f} 秒", sep="\n"); sys.exit(bool(bad))
