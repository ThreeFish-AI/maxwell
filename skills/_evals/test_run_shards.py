"""分份跑脚本测试的自测：python3 -I skills/_evals/test_run_shards.py。run.py 带 --shard k/n 只跑第 k 份，CI 把三份分给三台机器；这里拿临时目录里的假用例数它到底跑了谁。"""
import json, os, pathlib, re, shutil, subprocess, sys, tempfile, unittest

sys.dont_write_bytecode = True
SKILLS = pathlib.Path(__file__).resolve().parents[1]

# 假测试文件的底座：每个用例一跑，就把「类.方法 文件名」记到同目录的 ran 里
BASE = 'import pathlib, unittest\nclass TestCase(unittest.TestCase):\n    def setUp(self): pathlib.Path(__file__).with_name("ran").open("a").write(f"{type(self).__name__}.{self._testMethodName} {pathlib.Path(__file__).name}\\n")\n\n'


def fake(*classes):
    """一个假测试文件：classes 是（类名, 父类, 方法名们），父类可以是同一个文件里前面的类。"""
    return BASE + "".join(f"class {c}({base}):\n" + "".join(f"    def {m}(self): pass\n" for m in ms) + "\n" for c, base, *ms in classes) + "unittest.main()\n"


# 三个文件十五个用例；B 接着 A，父类那三条在 B 名下再算一遍
FAKE = [("test_a.py", fake(("A", "TestCase", "test_1", "test_2", "test_3"), ("B", "A", "test_4", "test_5"))), ("test_b.py", fake(("C", "TestCase", "test_1", "test_2", "test_3", "test_4", "test_5"))), ("test_c.py", fake(("D", "TestCase", "test_1", "test_2")))]
WANT = {("test_a.py", f"{c}.test_{i}") for c, n in (("A", 3), ("B", 5)) for i in range(1, n + 1)} | {("test_b.py", f"C.test_{i}") for i in range(1, 6)} | {("test_c.py", f"D.test_{i}") for i in range(1, 3)}
# 表里没有的用例一样重：照排好的顺序轮着分，第 2 份拿的是排第 2、5、8、11、14 的那五条
SECOND = {("test_a.py", "A.test_2"), ("test_a.py", "B.test_2"), ("test_a.py", "B.test_5"), ("test_b.py", "C.test_3"), ("test_c.py", "D.test_1")}


def go(d, *args):
    """跑一遍 d 里的 run.py，回（退出码, 输出, 跑了谁）。时限设在这：卡住了算这条没过，不等外面来掐。"""
    (d / "ran").unlink(missing_ok=True)
    r = subprocess.run([sys.executable, "-I", str(d / "run.py"), *args], capture_output=True, text=True, timeout=120)
    ran = [(f, c) for c, f in (l.split(" ") for l in (d / "ran").read_text().splitlines())] if (d / "ran").exists() else []
    return r.returncode, r.stdout + r.stderr, ran


# 只动了脚本的 PR 上别的格的样子：「改了哪块」「公开扫描」过了，其余跳过
OTHERS = dict.fromkeys(("changes", "scan", "look", "wiki"), {"result": "skipped"}); OTHERS.update(changes={"result": "success"}, scan={"result": "success"})


class Shards(unittest.TestCase):
    def yard(self, *extra):
        """临时目录里放一份 run.py 和三个假测试文件，extra 是再放的（文件名, 内容）。"""
        d = pathlib.Path(tempfile.mkdtemp(prefix="maxwell-shards-"))
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        shutil.copy(SKILLS / "_evals/run.py", d)
        for name, text in FAKE + list(extra): (d / name).write_text(text)
        return d

    def test_清单1_三份合起来跟不拆时一条不差(self):
        d = self.yard(); code, out, whole = go(d)
        self.assertEqual((code, sorted(whole)), (0, sorted(WANT)), out)  # 不拆的时候就是这十五条
        parts = [go(d, "--shard", f"{k}/3") for k in (1, 2, 3)]
        for code, out, _ in parts: self.assertEqual(code, 0, out)
        ran = [c for _, _, one in parts for c in one]
        self.assertCountEqual(ran, WANT, "三份合起来得多一条、少一条或者跑两遍")  # 比的是多重集：同一条跑两次也算不对
        self.assertTrue(all(one for _, _, one in parts), "有空着的份")

    def test_清单2_指定一份只跑这一份里的用例(self):
        d = self.yard(); code, out, mine = go(d, "--shard", "2/3")
        self.assertEqual((code, set(mine)), (0, SECOND), out)
        self.assertEqual(set(go(d, "--shard", "2/3")[2]), SECOND)  # 同一份每次分到的一样
        others = {c for k in (1, 3) for c in go(d, "--shard", f"{k}/3")[2]}
        self.assertFalse(mine and set(mine) & others, f"跑到别的份里去了：{sorted(set(mine) & others)}")
        self.assertEqual(set(mine) | others, WANT)

    def test_清单3_份号写错了报错退出不悄悄全跑(self):
        d = self.yard()
        for bad in ("0/3", "4/3", "3", "2/0", "a/3", "1/2/3", "--shard"):
            with self.subTest(bad=bad):
                code, out, ran = go(d, *([bad] if bad == "--shard" else ["--shard", bad]))
                self.assertNotEqual(code, 0, out); self.assertEqual(ran, [], f"--shard {bad} 写错了却跑了用例"); self.assertIn("--shard", out)  # 说得出错在哪

    def test_清单4_不带shard跟以前一样全跑_最后一行格式不变(self):
        d = self.yard(); code, out, whole = go(d)
        self.assertEqual(code, 0, out); self.assertCountEqual(whole, WANT)
        self.assertRegex(out, r"\A15 项，0 项没过，\d+ 秒\n\Z")  # 都过的时候只有这一行，跟以前一字不差
        code, out, whole = go(d, "--max-skips", "0")
        self.assertEqual(code, 0, out); self.assertCountEqual(whole, WANT)
        self.assertRegex(out, r"\A对数：源码里没收进来的用例 0 个\n15 项，0 项没过，\d+ 秒\n\Z")

    def test_清单5_有一份里没过_就这一份退出不是0(self):
        d = self.yard(("test_e.py", fake(("E", "TestCase", "test_1", "test_2")).replace("def test_1(self): pass", "def test_1(self): self.fail('故意没过')")))
        parts = [go(d, "--shard", f"{k}/3") for k in (1, 2, 3)]
        self.assertEqual([k for k, (code, _, _) in zip((1, 2, 3), parts) if code], [1])  # test_e.py 排第十五，落在第 1 份；别的份照常是 0
        self.assertIn("没过  test_e.py E.test_1", parts[0][1]); self.assertIn("故意没过", parts[0][1])
        self.assertRegex(parts[0][1].splitlines()[-1], r"^\d+ 项，1 项没过，\d+ 秒$")

    def test_清单5_没收进来的用例_每一份都退出不是0(self):
        d = self.yard(("test_e.py", "import unittest\ndef test_loose(): pass\n"))  # 写了 test_ 却没挂在 TestCase 底下
        for k in (1, 2, 3):
            with self.subTest(shard=k):
                code, out, ran = go(d, "--max-skips", "0", "--shard", f"{k}/3")
                self.assertEqual(code, 1, out); self.assertEqual(ran, [], out); self.assertIn("test_e.py  test_loose", out)

    def test_清单2_PR上脚本那一格分三份同时跑(self):
        yml = (SKILLS.parent / ".github/workflows/checks.yml").read_text()
        job = yml[yml.index("\n  skills:\n"):yml.index("\n  look:\n")]
        self.assertIn("shard: [1, 2, 3]", job)
        self.assertIn("fail-fast: false", job)  # 一份红了，别的份照样跑完，日志才留得下来
        self.assertIn("python3 -I -X cpu_count=6 skills/_evals/run.py --max-skips 0 --shard ${{ matrix.shard }}/3", job)  # 并发还是 6
        self.assertRegex(yml[yml.index("name: 全部通过"):], r"needs: \[[^\]]*\bskills\b[^\]]*\]")  # 份数变了，「全部通过」还认得它


    def gate(self, skills):
        """拿真的 bash 和 jq 跑 checks.yml 里「全部通过」那一步：skills 给一份一个结果的列表（matrix 的样子），回（退出码, 输出）。"""
        if not shutil.which("jq"): self.skipTest("这台机器没有 jq，量不了")
        head = (SKILLS.parent / ".github/workflows/checks.yml").read_text(); head = head[head.index("name: 全部通过"):]
        at = head.index("run: |\n"); depth = at - (head.rindex("\n", 0, at) + 1) + 2  # run: 缩进几格，脚本就比它多两格
        body = []
        for l in head[at + len("run: |\n"):].splitlines():
            if l.strip() and not l.startswith(" " * depth): break  # 退一步就到下一步了
            body.append(l[depth:])
        needs = {**OTHERS, "skills": [{"result": r} for r in skills] if isinstance(skills, list) else skills}
        r = subprocess.run(["bash", "-eo", "pipefail", "-c", "\n".join(body) + "\n"], env={"PATH": os.environ["PATH"], "NEEDS": json.dumps(needs)}, capture_output=True, text=True, timeout=60)
        return r.returncode, r.stdout + r.stderr

    def test_清单2_三份都过了_全部通过才是绿的(self):
        code, out = self.gate(["success"] * 3)
        self.assertEqual(code, 0, out); self.assertEqual(out.count("skills"), 3, out)  # 三份各打一行
        self.assertEqual(self.gate({"result": "success"})[0], 0)  # 哪个格不是 matrix、只是一个对象，也认

    def test_清单5_有一份没过或被掐_全部通过就红(self):
        for bad in ("failure", "cancelled"):
            with self.subTest(bad=bad):
                code, out = self.gate(["success", bad, "success"]); self.assertNotEqual(code, 0, out)

    def test_清单4_只改文档跳过脚本_全部通过照旧绿(self):
        code, out = self.gate(["skipped"] * 3); self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
