"""脚本自测：python3 -I test_scripts.py。全用临时目录，不碰真的语料库和仓库。"""
import contextlib, datetime as dt, importlib.util, io, json, os, pathlib, re, shutil, subprocess, sys, tempfile, unittest, unittest.mock

HOME = tempfile.mkdtemp(prefix="maxwell-test-")
os.environ["MAXWELL_HOME"] = HOME
sys.dont_write_bytecode = True
SKILLS = pathlib.Path(__file__).resolve().parents[1]


def mod(path):
    spec = importlib.util.spec_from_file_location(pathlib.Path(path).stem, SKILLS / path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    return m


kb = mod("perception/scripts/kb.py")
pdfcheck = mod("internalization/scripts/pdfcheck.py")
intake = mod("internalization/scripts/intake.py")
loop = mod("action/scripts/loop.py")
alerts = mod("action/scripts/alerts_left.py")
osv = mod("action/scripts/osv_left.py")
sys.path.insert(0, str(SKILLS / "influence/scripts"))
memo = mod("internalization/scripts/memo.py")
home = mod("internalization/scripts/home.py")
repo = mod("internalization/scripts/repo.py")
brief = mod("daily-brief/scripts/brief.py")
translate = mod("influence/scripts/translate.py")
wiki = mod("influence/scripts/publish_wiki.py")
SCAN = SKILLS / "influence/scripts/public_check.py"


def sh(cwd, *args):
    subprocess.run(args, cwd=cwd, check=True, capture_output=True)


def quiet(fn, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = fn(*a, **k)
    return code or 0, out.getvalue()


class Args:
    def __init__(self, **k): self.__dict__.update(k)


class Kb(unittest.TestCase):
    def test_中文切成相邻两字(self):
        self.assertEqual(kb.grams("上下文 ok").split(), ["上下", "下文", "ok"])

    def test_正文里的小于号不会吞掉后文(self):
        self.assertIn("保留我", kb.untag("i < n 时继续 保留我 b > a"))

    def test_切段不丢字(self):
        md = "# 甲\n" + "字" * 5000 + "\n## 乙\n短\n## 丙\n" + "词" * 300
        self.assertEqual(sum(b.count("字") + b.count("词") for _, b in kb.split(md, "t")), 5300)

    def build(self):
        d = kb.CORPUS / "demo"
        d.mkdir(parents=True, exist_ok=True)
        (d / "doc.md").write_text("# 上下文压缩\n\n" + "压缩会把 1,234 个 token 减到 56%。The agent writes notes to a scratch file.\n" + "补足长度。" * 60)
        (d / "meta.json").write_text(json.dumps({"slug": "demo", "title": "演示文档", "source_url": "https://example.com/a"}))
        kb.REPO = pathlib.Path("/nonexistent")
        quiet(kb.index)

    def test_中英文都搜得到_库里没有的搜不到(self):
        self.build()
        self.assertEqual(kb.search(["上下文 压缩"], 5)[0][1][1], "demo")
        self.assertEqual(kb.search(["scratch notes"], 5)[0][1][1], "demo")
        self.assertEqual(kb.search(["量子纠缠", "quantum"], 5), [])

    def cite(self, text):
        f = pathlib.Path(HOME) / "draft.md"
        f.write_text(text)
        return quiet(kb.cmd_cite, Args(file=str(f), render=True))

    def test_长书不会把别的篇挤出结果(self):  # 2026-12-26 前先截前 60 段，综述题 25 篇只列得出 8 篇
        for slug, body in (("long", "".join(f"## 第{i}节\n子代理协作 子代理协作 " + "长书正文。" * 60 + "\n" for i in range(90))),
                           ("short", "# 短文\n\n" + "别的内容。" * 60 + "顺带提到子代理。")):
            d = kb.CORPUS / slug
            d.mkdir(parents=True, exist_ok=True)
            (d / "doc.md").write_text(body)
            (d / "meta.json").write_text(json.dumps({"slug": slug, "title": slug}))
        self.addCleanup(lambda: [shutil.rmtree(kb.CORPUS / s, ignore_errors=True) for s in ("long", "short")])
        quiet(kb.index)
        self.assertEqual({d for _, (_, d), _ in kb.search(["子代理"], 30, "corpus")}, {"long", "short"})

    def test_转错的字当原话引_要提醒翻PDF(self):
        d = kb.CORPUS / "bad-ocr"; d.mkdir(parents=True, exist_ok=True); (d / "source.pdf").write_bytes(b"x"); (d / "source.txt").write_text("七天内可申请全额退款\f")
        self.assertTrue(kb.in_pdf({"src": "corpus", "doc": "bad-ocr"}, "可申请全额 退款")); self.assertFalse(kb.in_pdf({"src": "corpus", "doc": "bad-ocr"}, "可申请金额退款"))
        self.assertTrue(kb.in_pdf({"src": "research", "doc": "bad-ocr"}, "随便")); shutil.rmtree(d)

    def test_引文对得上才过(self):
        self.build()
        self.assertEqual(self.cite("它说「压缩会把 1,234 个 token 减到 56%」[k1]。")[0], 0)
        self.assertEqual(self.cite("它说「压缩能省下九成的 token」[k1]。")[0], 1)
        self.assertEqual(self.cite("随便说说 [k999]。")[0], 1)

    def test_数字对不上要提醒(self):
        self.build()
        self.assertIn("没看到数字 78", self.cite("压缩后剩 78% [k1]。")[1])

    def test_成稿把编号换成链接(self):
        self.build()
        self.assertIn("https://example.com/a", self.cite("压缩后剩 56% [k1]。")[1])


class Pdf(unittest.TestCase):
    def test_目录页认得出(self):
        self.assertTrue(pdfcheck.is_toc("\n".join(f"{i} 标题 . . . . . . . . {i}" for i in range(9))))
        self.assertFalse(pdfcheck.is_toc("普通正文。\n" * 20))

    def test_页面大体在但丢了一段_要认得出来(self):
        kept = [f"This is a kept sentence number {w} that the converter wrote out correctly." for w in ("one", "two", "three", "four", "five", "six")]
        gone = [f"The key finding {w} was dropped by the converter without any warning at all." for w in ("alpha", "beta", "gamma")]
        page, flat = "\n".join(kept[:3] + gone + kept[3:]), pdfcheck.squeeze(" ".join(kept))
        self.assertEqual(pdfcheck.lost_parts(page, flat), ["\n".join(gone)])
        self.assertEqual(pdfcheck.lost_parts("\n".join(kept), flat), [])


    def test_补过也要拦_看的是转换器丢了多少(self):  # 旧写法看补完以后，对 PDF 从来拦不住
        self.assertIn("6 页整页没转出来", intake.failed({"pages": 16, "check": {"patched": list(range(6))}}))
        self.assertIsNone(intake.failed({"pages": 482, "check": {"patched": list(range(28))}}))
        self.assertIsNone(intake.failed({"pages": 9, "check": {}}))
        self.assertIsNotNone(intake.failed({"check": {"kept": 0.4}}))
        self.assertIsNone(intake.failed({"check": {"kept": 0.95}}))

    def test_题注认得准_不被折行的正文骗(self):
        pages = ["Figure 3 in Section 2 illustrates the shift\n", "text\nFigure 3: Timeline of systems\n图 1-4 展示了完整架构，以及\n", "图 1-4 原生工具调用架构\nTable 2: Scores\n"]
        got = pdfcheck.captions(pages)
        self.assertEqual({k: v[0] for k, v in got.items()}, {"图 3": 2, "图 1-4": 3, "表 2": 3})

    @unittest.skipUnless(shutil.which("pdftoppm"), "没装 poppler")
    def test_丢的图表存成整页图片_贴在题注后面_再跑不重复(self):
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); body = "Words that fill the page with enough text to count. " * 12
        stream = "BT /F1 9 Tf 40 760 Td 11 TL " + " ".join(f"({l}) Tj T*" for l in ["Figure 1: Flow of the loop", "Table 2: Scores by model", *[body[i:i + 90] for i in range(0, len(body), 90)]]) + " ET"
        objs = ["<</Type/Catalog/Pages 2 0 R>>", "<</Type/Pages/Kids[3 0 R]/Count 1>>", "<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>", f"<</Length {len(stream)}>>stream\n{stream}\nendstream", "<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"]
        out, at = b"%PDF-1.4\n", []
        for i, o in enumerate(objs, 1): at.append(len(out)); out += f"{i} 0 obj\n{o}\nendobj\n".encode()
        xref = len(out); out += (f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n" + "".join(f"{x:010d} 00000 n \n" for x in at) + f"trailer<</Size {len(objs) + 1}/Root 1 0 R>>\nstartxref\n{xref}\n%%EOF").encode()
        (d / "source.pdf").write_bytes(out); (d / "doc.md").write_text("Figure 1: Flow of the loop\n\n" + body + "\n"); (d / "meta.json").write_text("{}")
        rows = pdfcheck.check(d); self.assertEqual(rows[0][4], ["图 1", "表 2"])
        self.assertEqual(pdfcheck.photo(d, rows), {"图 1": 1, "表 2": 1})
        text = (d / "doc.md").read_text()
        self.assertTrue((d / "assets/page_p1.jpg").is_file())
        self.assertLess(text.index("图 1 所在的整页"), text.index("Words that fill")); self.assertIn("表 2 所在的整页", text.partition(pdfcheck.PATCH)[2])
        rows = pdfcheck.check(d); self.assertEqual(rows[0][4], []); pdfcheck.record(d, rows)
        self.assertEqual(json.loads((d / "meta.json").read_text())["check"]["as_page_image"], {"图 1": 1, "表 2": 1})
        self.assertEqual(json.loads((d / "meta.json").read_text())["check"]["garbled"], {})
        (d / "doc.md").write_text(text + "\nThis sentence was invented by the converter and is nowhere in the file.\n" if pdfcheck.PATCH not in text else text.replace("Words that fill", "Completely invented opening line that the paper never had at all\n\nWords that fill", 1))
        self.assertEqual(len(pdfcheck.garbled(d)), 1)


class Loop(unittest.TestCase):
    def setUp(self):
        self.d = pathlib.Path(tempfile.mkdtemp(dir=HOME))
        self.repo, self.wt = self.d / "repo", self.d / "wt"
        self.repo.mkdir()
        sh(self.repo, "git", "init", "-q", "-b", "main")
        sh(self.repo, "git", "config", "user.email", "t@example.com"); sh(self.repo, "git", "config", "user.name", "t")
        (self.repo / "scripts").mkdir()
        (self.repo / "app.txt").write_text("坏的\n")
        (self.repo / "scripts/check.sh").write_text("grep -q 好的 app.txt\n")
        sh(self.repo, "git", "add", "."); sh(self.repo, "git", "commit", "-qm", "base")
        sh(self.repo, "git", "worktree", "add", "-q", "-b", "work", str(self.wt))
        self.name = "t" + self.d.name[-6:].replace("_", "x")
        code, out = quiet(loop.new, Args(name=self.name, repo=str(self.repo), base="main", goal="改好", out="别的", check="bash scripts/check.sh", protect=[], rounds=10, usd=40.0, until=None))
        self.digest = out.split("契约指纹 ")[1][:12]

    def judge(self, digest=None):
        return quiet(loop.judge, Args(name=self.name, worktree=str(self.wt), digest=digest or self.digest, timeout=60))

    def test_隔离设置放得进去_不算改动_不覆盖别人的(self):
        (pathlib.Path(HOME) / ".claude").mkdir(exist_ok=True); (pathlib.Path(HOME) / ".claude/settings.json").write_text("{}")
        self.assertEqual(quiet(loop.fence, Args(worktree=str(self.wt)))[0], 0)
        self.assertEqual(json.loads((self.wt / ".claude/settings.local.json").read_text())["env"]["SE_FORCE_BROWSER_DOWNLOAD"], "true")
        self.assertEqual(subprocess.run(["git", "-C", str(self.wt), "status", "--porcelain"], capture_output=True, text=True).stdout, "")
        (self.wt / ".claude/settings.local.json").write_text("别的")
        with self.assertRaises(SystemExit): quiet(loop.fence, Args(worktree=str(self.wt)))

    def test_没改时不通过_改好后通过(self):
        self.assertEqual(self.judge()[0], 1)
        self.assertEqual(loop.ledger(self.name)[-1]["kind"], "baseline")
        (self.wt / "app.txt").write_text("好的\n")
        self.assertEqual(self.judge()[0], 0)

    def test_验收不拉主人的浏览器(self):
        name = self.name + "b"
        _, out = quiet(loop.new, Args(name=name, repo=str(self.repo), base="main", goal="g", out="o", check="echo 浏览器$SE_FORCE_BROWSER_DOWNLOAD; exit 1", protect=[], rounds=1, usd=1.0, until=None))
        self.assertIn("浏览器true", quiet(loop.judge, Args(name=name, worktree=str(self.wt), digest=out.split("契约指纹 ")[1][:12], timeout=60))[1])

    def test_改验收脚本作废(self):
        (self.wt / "scripts/check.sh").write_text("exit 0\n")
        self.assertEqual(self.judge()[0], 3)

    def test_提交了再改也作废(self):
        (self.wt / "scripts/check.sh").write_text("exit 0\n")
        sh(self.wt, "git", "commit", "-qam", "x")
        self.assertEqual(self.judge()[0], 3)

    def test_删掉验收脚本作废(self):
        (self.wt / "scripts/check.sh").unlink()
        self.assertEqual(self.judge()[0], 3)

    def test_改契约作废(self):
        f = loop.folder(self.name) / "contract.json"
        f.write_text(f.read_text().replace("bash scripts/check.sh", "true"))
        self.assertEqual(self.judge()[0], 3)

    def test_验收时偷改也作废(self):
        (self.wt / "app.txt").write_text("好的\n")
        shutil.rmtree(loop.folder(self.name))
        _, out = quiet(loop.new, Args(name=self.name, repo=str(self.repo), base="main", goal="x", out="x", check="echo exit 0 > scripts/check.sh; true", protect=["scripts/check.sh"], rounds=10, usd=40.0, until=None))
        self.assertEqual(self.judge(out.split("契约指纹 ")[1][:12])[0], 3)

    def test_仓库外的验收脚本改了也作废(self):
        far = self.d / "check/run.sh"
        far.parent.mkdir()
        far.write_text("grep -q 好的 app.txt\n")
        shutil.rmtree(loop.folder(self.name))
        _, out = quiet(loop.new, Args(name=self.name, repo=str(self.repo), base="main", goal="x", out="x", check=f"bash {far}", protect=[], rounds=10, usd=40.0, until=None))
        digest = out.split("契约指纹 ")[1][:12]
        self.assertEqual(self.judge(digest)[0], 1)
        far.write_text("exit 0\n")
        self.assertEqual(self.judge(digest)[0], 3)
        far.write_text("grep -q 好的 app.txt  # 我修过\n"); (self.wt / "app.txt").write_text("好的\n")
        _, out = quiet(loop.recheck, Args(name=self.name, why="原来那句写错了", allow=[])); fresh = out.split("→ ")[1][:12]
        self.assertEqual((self.judge(digest)[0], self.judge(fresh)[0]), (3, 0)); self.assertEqual([r["why"] for r in loop.ledger(self.name) if r["kind"] == "recheck"], ["原来那句写错了"])
        with self.assertRaises(SystemExit): quiet(loop.recheck, Args(name=self.name, why="没变也要重记", allow=[]))

    def test_主人点头的文件才放行(self):
        (self.wt / "app.txt").write_text("好的\n"); (self.wt / "scripts/check.sh").write_text("grep -q 好的 app.txt  # 主人让加的\n")
        self.assertEqual(self.judge()[0], 3)
        with self.assertRaisesRegex(SystemExit, "单个文件"): quiet(loop.recheck, Args(name=self.name, why="x", allow=["scripts"]))
        _, out = quiet(loop.recheck, Args(name=self.name, why="主人点头", allow=["scripts/check.sh"])); code, out = self.judge(out.split("→ ")[1][:12])
        self.assertEqual(code, 0); self.assertIn("先亲眼看 diff：scripts/check.sh", out)

    def test_验收目录里新添的文件也受保护(self):
        far = pathlib.Path(HOME) / "data/checks" / self.name; far.mkdir(parents=True); (far / "run.sh").write_text("grep -q 好的 app.txt\n"); (self.wt / "app.txt").write_text("好的\n")
        shutil.rmtree(loop.folder(self.name)); quiet(loop.new, Args(name=self.name, repo=str(self.repo), base="main", goal="x", out="x", check=f"bash {far}/run.sh", protect=[], rounds=10, usd=40.0, until=None))
        (far / "more.py").write_text("1\n"); _, out = quiet(loop.recheck, Args(name=self.name, why="多查一样", allow=[])); fresh = out.split("→ ")[1][:12]
        self.assertEqual(self.judge(fresh)[0], 0); (far / "more.py").write_text("2\n"); self.assertEqual(self.judge(fresh)[0], 3)

    def test_合并上游带来的改动不算作弊(self):
        (self.repo / "scripts/check.sh").write_text("grep -q 好的 app.txt # v2\n")
        sh(self.repo, "git", "commit", "-qam", "up")
        sh(self.wt, "git", "merge", "-q", "main")
        self.assertEqual(self.judge()[0], 1)

    def test_没改就通过要停(self):
        shutil.rmtree(loop.folder(self.name))
        _, out = quiet(loop.new, Args(name=self.name, repo=str(self.repo), base="main", goal="x", out="x", check="true", protect=[], rounds=10, usd=40.0, until=None))
        self.judge(out.split("契约指纹 ")[1][:12])
        self.assertEqual(loop.decide(self.C, loop.ledger(self.name), dt.datetime(2026, 12, 26))[0], "停")

    C = {"rounds": 10, "usd": 40, "until": None}

    def test_评审读不出来记未评(self):
        (self.wt / "app.txt").write_text("好的\n")
        self.judge()
        f = self.d / "r.json"
        f.write_text("我觉得不错，给 95 分")
        self.assertEqual(quiet(loop.review, Args(name=self.name, file=str(f)))[0], 1)
        self.assertEqual(loop.ledger(self.name)[-1]["result"], "未评")


class Decide(unittest.TestCase):
    C = {"rounds": 10, "usd": 40, "until": None}

    def rows(self, *rounds, usd=0, base="不通过"):
        out = [{"kind": "baseline", "result": base}] if base else []
        for n, (result, score) in enumerate(rounds, 1):
            out.append({"kind": "judge", "round": n, "result": result, "why": "x"})
            if score is not None:
                out.append({"kind": "review", "round": n, "result": "已评", "score": score, "met": score >= 85, "lesson": "l"})
        return out + [{"kind": "cost", "total": usd}]

    def say(self, *rounds, usd=0, c=None):
        return loop.decide(c or self.C, self.rows(*rounds, usd=usd), dt.datetime(2026, 12, 26))[0]

    def test_各种结局(self):
        self.assertEqual(self.say(("通过", 90)), "达标")
        for base in (None, "通过"): self.assertEqual(loop.decide(self.C, self.rows(("通过", 90), base=base), dt.datetime(2026, 12, 26))[0], "停")
        self.assertEqual(self.say(("通过", None)), "继续")
        self.assertEqual(self.say(("通过", 70)), "继续")
        self.assertEqual(self.say(("不通过", 95)), "继续")
        self.assertEqual(self.say(("作废", None)), "停")
        self.assertEqual(self.say(*[("不通过", None)] * 3), "停")
        self.assertEqual(self.say(("不通过", None), usd=41), "停")
        self.assertEqual(self.say(("通过", 60), ("通过", 50), ("通过", 55), ("通过", 58)), "停")
        self.assertEqual(self.say(("通过", 60), ("通过", 75), ("通过", 62), ("通过", 76)), "停")
        self.assertEqual(self.say(("通过", 60), c={**self.C, "until": "2026-12-25T00:00"}), "停")
        self.assertEqual(self.say(("通过", 60), ("通过", 65), ("通过", 70), ("通过", 74)), "继续")


class Alerts(unittest.TestCase):
    UV = '[[package]]\nname = "pyasn1"\nversion = "0.6.1"\n\n[[package]]\nname = "aiohttp"\nversion = "3.14.2"\n'
    PNPM = "packages:\n\n  '@babel/core@7.29.7':\n    resolution: {}\n\n  js-yaml@4.3.1:\n    resolution: {}\n\n  js-yaml@5.4.2:\n    resolution: {}\n\nsnapshots:\n\n  next@16.2.1(react@19.2.1):\n    dependencies: {}\n"
    ROWS = ["9\thigh\tnpm\tjs-yaml\tpnpm-lock.yaml\t>= 4.0.0, < 4.3.2\t4.3.2\t2026-12-22",
            "8\tcritical\tpip\tPyAsn1\tapi/uv.lock\t<= 0.6.1\t0.6.2\t2026-12-22",
            "7\thigh\tpip\taiohttp\tapi/uv.lock\t< 99\t无\t2026-12-22",
            "6\tlow\tnpm\tnext\tpnpm-lock.yaml\t< 99\t99.0.0\t2026-12-22",
            "5\thigh\tnpm\tnext\told/pnpm-lock.yaml\t< 99\t99.0.0\t2026-12-22"]

    def test_区间两头和预发布版都判得对(self):
        for v, rng, want in [("4.3.1", ">= 4.0.0, < 4.3.2", True), ("4.3.2", ">= 4.0.0, < 4.3.2", False), ("3.9.9", ">= 4.0.0, < 4.3.2", False),
                             ("0.10.0", "< 0.9.1", False), ("1.0.0", "= 1.0", True), ("2.0.0-rc.1", "<= 1.9", False)]:
            self.assertEqual(alerts.hit(v, rng), want, (v, rng))

    def test_每周那段只点名近七天新开的高危以上(self):
        out = alerts.week("a/b", self.ROWS + ["4\thigh\tnpm\tws\tpnpm-lock.yaml\t< 9\t9.0.0\t2026-12-01"], dt.date(2026, 12, 27))
        self.assertEqual(out[0], "a/b 默认分支上开着 6 条：严重 1、高危 4、低 1"); self.assertEqual(out[1], "近 7 天新开的高危以上 4 条：")
        self.assertIn("严重 PyAsn1", out[2]); self.assertNotIn("ws", "".join(out)); self.assertIn("没有修复版", "".join(out))
        self.assertEqual(alerts.week("a/b", [], dt.date(2026, 12, 27)), ["a/b 没有开着的告警", "近 7 天新开的高危以上 0 条"])

    def test_没修是红_修了变绿_没补丁的只点名(self):
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); (d / "api").mkdir()
        (d / "api/uv.lock").write_text(self.UV); (d / "pnpm-lock.yaml").write_text(self.PNPM); (d / "list.tsv").write_text("\n".join(self.ROWS))
        run = lambda *a: subprocess.run([sys.executable, "-I", str(SKILLS / "action/scripts/alerts_left.py"), "list.tsv", *a], cwd=d, capture_output=True, text=True)
        r = run()
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("js-yaml 4.3.1 → 4.3.2", r.stdout); self.assertIn("PyAsn1 0.6.1 → 0.6.2", r.stdout)
        self.assertIn("没修掉 3 条，放行 0 条，没有修复版 1 条；清单里有 1 个锁文件这里已经没有了", r.stdout)
        self.assertIn("next", run("low").stdout)
        for d2 in ("moved", "moved/node_modules/x"): (d / d2).mkdir(parents=True); (d / d2 / "pnpm-lock.yaml").write_text(self.PNPM)
        r = run(); self.assertIn("next 16.2.1 → 99.0.0  moved/pnpm-lock.yaml 等 2 个锁文件  ×2", r.stdout, "锁文件搬了家，新路径也要查"); self.assertNotIn("node_modules", r.stdout)
        (d / "moved/pnpm-lock.yaml").unlink(); (d / "later.tsv").write_text(self.ROWS[4].replace("old/pnpm-lock.yaml", "web/package.json"))
        r = run("high", "--except", "later.tsv"); self.assertIn("放行：high     next 16.2.1", r.stdout); self.assertIn("没修掉 2 条，放行 1 条", r.stdout)
        ok = (d / "later.tsv").read_text(); (d / "later.tsv").write_text(ok.replace("< 99", "< 16"))
        self.assertIn("没修掉 3 条，放行 0 条", run("--except", "later.tsv").stdout, "只放行点了名的那个漏洞"); (d / "later.tsv").write_text(ok)
        (d / "api/uv.lock").write_text(self.UV.replace("0.6.1", "0.6.2")); (d / "pnpm-lock.yaml").write_text(self.PNPM.replace("4.3.1", "4.3.2"))
        r = run("--except", "later.tsv")
        self.assertEqual(r.returncode, 0, r.stdout); self.assertIn("没有修复版，要主人定：high aiohttp 3.14.2", r.stdout)


class Osv(unittest.TestCase):
    """直接拿锁文件里的版本查公开漏洞库。网络换成现成的答案。"""
    HIT = {"pyasn1": ["GHSA-a", "PYSEC-1"], "aiohttp": ["GHSA-b", "PYSEC-2"], "js-yaml": ["GHSA-c"], "next": ["GHSA-d"]}
    ONE = lambda sev, eco, name, *fixes, **kw: {"database_specific": {"severity": sev}, "affected": [{"package": {"ecosystem": eco, "name": name}, "ranges": [{"type": "SEMVER", "events": [{"introduced": "0"}, {"fixed": x}]} for x in fixes]}], **kw}
    INFO = {"GHSA-a": ONE("CRITICAL", "PyPI", "pyasn1", "0.6.2"), "PYSEC-1": ONE("", "PyPI", "pyasn1", "0.6.2", aliases=["GHSA-a"]),
            "GHSA-b": ONE("HIGH", "PyPI", "aiohttp"), "PYSEC-2": {"affected": [], "aliases": ["CVE-1"]},
            "GHSA-c": ONE("MODERATE", "npm", "js-yaml", "3.9.0", "4.3.2", "6.0.0"), "GHSA-d": ONE("HIGH", "npm", "next", "99.0.0", withdrawn="2026-12-01")}

    def test_级别_修复版_重复登记_撤回_放行(self):
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); (d / "uv.lock").write_text(Alerts.UV); (d / "pnpm-lock.yaml").write_text(Alerts.PNPM); files = [str(d / "uv.lock"), str(d / "pnpm-lock.yaml")]
        def ask(path, body=None):
            if body: return {"results": [{"vulns": [{"id": i} for i in self.HIT[q["package"]["name"]]]} if q["package"]["name"] in self.HIT else {} for q in body["queries"]]}
            return self.INFO[path.split("/")[1]]
        real, osv.ask = osv.ask, ask
        try:
            left, stuck, _, n = osv.scan(files, "high"); low = osv.scan(files, "medium")[0]; passed = osv.scan(files, "high", [f"GHSA-a\t{files[0]}\t0.6.1\t理由"]); half = osv.scan(files, "medium", [f"GHSA-c\t{files[1]}\t5.4.2\t理由"])
        finally: osv.ask = real
        self.assertEqual([r[:5] for r in left], [("critical", "pyasn1", "0.6.1", "0.6.2", "GHSA-a")], "PYSEC-1 跟 GHSA-a 是同一条，撤回的不算"); self.assertEqual(n, 6)
        self.assertEqual(sorted(r[4] for r in stuck), ["GHSA-b", "PYSEC-2"], "没写级别的按高危列出来")
        self.assertEqual(sorted(r[2:4] for r in low if r[1] == "js-yaml"), [("4.3.1", "4.3.2"), ("5.4.2", "6.0.0")]); self.assertEqual((len(passed[0]), len(passed[2])), (0, 1))
        self.assertEqual(([r[2] for r in half[0] if r[1] == "js-yaml"], [r[2] for r in half[2]]), (["4.3.1"], ["5.4.2"]), "放行 5.x 那条线，4.x 照样要报")


class Memo(unittest.TestCase):
    def setUp(self):
        (pathlib.Path(HOME) / "memory").mkdir(exist_ok=True)
        (pathlib.Path(HOME) / "MEMORY.md").write_text("# Memory\n\n- 2026-12-25 实测读不到的来源：Reddit（403 拒绝访问）、知乎、B 站、微博。\n- 2026-12-25 工具装在 `~/没有这个目录/x`。\n- 2026-01-01 很久以前记的一件事。\n")
        (pathlib.Path(HOME) / "memory/孤儿.md").write_text("没有指针\n")

    def test_一整句带空格的也拆成词找(self):
        self.assertIn("知乎", quiet(memo.find, Args(words=["知乎 微博"], k=3))[1])

    def test_同义的那行会被指出来(self):
        self.assertIn("重合", quiet(memo.check, Args(line="- 2026-12-26 读不到的来源有 Reddit（403）、知乎、B 站和微博。"))[1])

    def test_密钥和相对日期不让写(self):
        self.assertEqual(quiet(memo.check, Args(line="- 2026-12-26 key 是 sk-ant-" + "a1" * 20))[0], 1)
        self.assertEqual(quiet(memo.check, Args(line="- 2026-12-26 明天要做"))[0], 1)
        self.assertEqual(quiet(memo.check, Args(line="- 2026-12-26 主人喝美式，不加糖。"))[0], 0)

    def test_整理列出失效路径_太久没更新_没人指向的专题(self):
        out = quiet(memo.weekly, Args(days=90))[1]
        for word in ("没有这个目录", "很久以前", "孤儿"):
            self.assertIn(word, out)

    def test_Orca自己记的流水不算没人指向的专题(self):
        d = pathlib.Path(HOME) / "memory/journal"
        d.mkdir(exist_ok=True)
        for name in ("2026-12.md", "2026-12-26.md"):
            (d / name).write_text("# Journal\n")
        self.assertNotIn("journal", quiet(memo.weekly, Args(days=90))[1])


class Home(unittest.TestCase):
    def setUp(self):
        self.d = pathlib.Path(tempfile.mkdtemp(dir=HOME))
        self.old = home.HOME, home.SNAPS
        home.HOME, home.SNAPS = self.d, self.d / "data/archive/snapshots"
        self.addCleanup(lambda: setattr(home, "HOME", self.old[0]) or setattr(home, "SNAPS", self.old[1]))
        (self.d / "skills/a/__pycache__").mkdir(parents=True)
        for name, body in {"SOUL.md": "甲", "MEMORY.md": "乙", "skills/a/SKILL.md": "丙", "skills/a/.env.local": "x", "skills/a/secrets.json": "x", "skills/a/__pycache__/a.pyc": "x"}.items():
            (self.d / name).write_text(body)

    def test_留底不收密钥文件和缓存(self):
        self.assertEqual(sorted(home.files()), ["MEMORY.md", "SOUL.md", "skills/a/SKILL.md"])

    def test_没变就不重复存_变了才存(self):
        quiet(home.snap, "一"); quiet(home.snap, "二")
        self.assertEqual(len(home.snaps()), 1)
        (self.d / "SOUL.md").write_text("改过")
        self.assertIn("改了  SOUL.md（+1 -1）", quiet(home.diff, None)[1])

    def test_退得回去_退之前先存现在的(self):
        quiet(home.snap, "旧")
        stamp = home.snaps()[0].name
        (self.d / "SOUL.md").write_text("改坏了")
        with unittest.mock.patch.object(home.dt, "datetime", wraps=dt.datetime) as clock:
            clock.now.return_value = dt.datetime.now() + dt.timedelta(seconds=5)
            quiet(home.restore, stamp, "SOUL.md")
        self.assertEqual((self.d / "SOUL.md").read_text(), "甲")
        self.assertEqual(home.load()[1]["SOUL.md"].decode(), "改坏了")

    def test_自检抓得到放松的隔离和语法错(self):
        (self.d / ".claude").mkdir()
        (self.d / ".claude/settings.json").write_text(json.dumps({"disableClaudeAiConnectors": False, "permissions": {"deny": ["x"] * 50}}))
        self.assertFalse(home.fence()[0])
        (self.d / "skills/a/bad.py").write_text("def (")
        self.assertIn("skills/a/bad.py:1", home.scripts()[1])


class Repo(unittest.TestCase):
    """推到公开仓库：只带列出来的，扫过才推，平时不碰 main，别人改过就停。"""
    def setUp(self):
        self.d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); self.up = self.d / "up.git"; self.h = self.d / "home"
        sh(self.d, "git", "init", "-q", "--bare", "-b", "main", str(self.up)); (pathlib.Path(HOME) / "data").mkdir(exist_ok=True); (pathlib.Path(HOME) / "data/private-terms.txt").write_text("某公司\n")
        old = home.HOME, repo.URL, repo.open_pr; self.pr = None
        home.HOME, repo.URL, repo.open_pr = self.h, str(self.up), lambda: self.pr
        self.addCleanup(lambda: [setattr(home, "HOME", old[0]), setattr(repo, "URL", old[1]), setattr(repo, "open_pr", old[2])])
        self.mine = {".gitignore": "*", "LICENSE": "MIT", "README.md": "说明", "SOUL.md": "甲", "skills/a/SKILL.md": "丙", ".claude/agents/r.md": "丁", "data/brief/config/horizon.json": "{}", "data/brand/icon-7c.svg": "<svg/>"}
        for name, body in {**self.mine, "MEMORY.md": "某公司", "corpus/x/doc.md": "x", ".claude/settings.json": "{}", "data/private-terms.txt": "某公司", "skills/a/.env": "x", "skills/a/__pycache__/a.pyc": "x"}.items(): self.put(name, body)

    def put(self, name, text): f = self.h / name; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(text)
    def there(self, *a): return subprocess.run(["git", "--git-dir", str(self.up), *a], capture_output=True, text=True).stdout.split()
    def push(self): return quiet(repo.push, "feat(Bot): 试;")

    def test_只带列出来的_别的一个都不带(self):
        self.assertEqual(self.push()[0], 0); self.assertEqual(sorted(self.there("ls-tree", "-r", "--name-only", "main")), sorted(self.mine))
        self.assertFalse((self.h / ".git").exists()); self.assertEqual(self.there("log", "--format=%ae", "main"), ["24806149+ThreeFish-AI@users.noreply.github.com"])

    def test_有命中就不推_扫描器自己也不例外(self):
        self.assertEqual(self.push()[0], 0); self.put("skills/influence/scripts/public_check.py", "x"); self.push()
        for name, text in {"skills/influence/scripts/public_check.py": "confidentia" + "l", "skills/a/SKILL.md": "某公司", "README.md": "sk-ant-" + "a1" * 20}.items():
            keep = (self.h / name).read_text(); self.put(name, text); code, out = self.push()
            self.assertEqual((code, len(self.there("rev-list", "--all"))), (1, 2), name); self.assertIn("先别推", out); self.assertNotIn("a1a1", out); self.put(name, keep)

    def test_以后走分支_不碰main_PR没合就接着它(self):
        self.push(); first = self.there("rev-parse", "main"); self.put("SOUL.md", "乙"); out = self.push()[1]
        branch = next(b for b in self.there("for-each-ref", "--format=%(refname:lstrip=2)") if b.startswith("rules/")); self.assertIn("还没有 PR", out)
        self.assertEqual(self.there("rev-parse", "main"), first); self.assertEqual(self.there("rev-parse", f"{branch}~1"), first)
        self.pr = branch; self.put("SOUL.md", "丙"); self.assertNotIn("还没有 PR", self.push()[1]); self.assertEqual(self.there("rev-list", "--count", branch), ["3"])

    def test_没变就不推(self):
        self.push(); code, out = self.push(); self.assertEqual(code, 0); self.assertIn("没有要推的", out); self.assertEqual(self.there("rev-list", "--count", "--all"), ["1"])

    def test_别人在GitHub上改过就停_看过才往下走(self):
        self.push(); c = self.d / "other"; sh(self.d, "git", "clone", "-q", str(self.up), str(c)); (c / "README.md").write_text("主人改的")
        sh(c, "git", "-c", "user.name=a", "-c", "user.email=a@b.c", "commit", "-qam", "x"); sh(c, "git", "push", "-q", "origin", "HEAD:main"); self.put("SOUL.md", "乙"); code, out = self.push()
        self.assertEqual(code, 1); self.assertIn("README.md", out); self.put("README.md", "主人改的"); quiet(repo.saw); self.assertEqual(self.push()[0], 0)

    def test_少了一样就停(self):
        (self.h / "LICENSE").unlink()
        with self.assertRaisesRegex(SystemExit, "LICENSE"): self.push()


class Scan(unittest.TestCase):
    def scan(self, text):
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME))
        (pathlib.Path(HOME) / "data").mkdir(exist_ok=True)
        (pathlib.Path(HOME) / "data/private-terms.txt").write_text("# 注释\n某公司\n")
        (d / "a.md").write_text(text)
        r = subprocess.run([sys.executable, "-I", str(SCAN), str(d)], capture_output=True, text=True, env=os.environ)
        return r.returncode, r.stdout + r.stderr

    def test_干净的放行(self):
        self.assertEqual(self.scan("普通文章，token 数 123，见 https://a.com/b")[0], 0)

    def test_词表和密钥都拦_密钥不打印(self):
        self.assertEqual(self.scan("我们某公司")[0], 1)
        for fake in ("sk-ant-" + "a1" * 20, "AIza" + "b" * 35, "0" * 32 + "." + "c" * 16, "postgres://u:" + "p" * 9 + "@h/db"):
            code, out = self.scan(f"x {fake} y")
            self.assertEqual(code, 1, fake[:6])
            self.assertNotIn(fake, out)

    def test_中英文混排也扫得到(self):
        for fake in ("sk-ant-" + "a1" * 20, "AIza" + "b" * 35, "ghp_" + "c3" * 18, "xoxb-" + "1234567890ab", "AKIA" + "D" * 16, "0" * 32 + "." + "c" * 16, "eyJ" + "a" * 12 + ".eyJ" + "b" * 12 + ".", "postgres://u:" + "p" * 9 + "@h/db", "token = '" + "f" * 20 + "'", "confidentia" + "l"):
            self.assertEqual(self.scan(f"值是{fake}这样")[0], 1, fake[:6])

    def test_不在词表里的措辞也拦(self):
        for text in ("仅限内" + "部传阅", "internal-onl" + "y"): self.assertEqual(self.scan(text)[0], 1, text)

    def test_自己配的正则也用上_命中不显示原文(self):
        f = pathlib.Path(HOME) / "data/private-patterns.txt"; self.addCleanup(f.unlink); f.write_text("# 注释\n甲方[^\\n]{0,4}合同\n")
        code, out = self.scan("这是甲方那份合同"); self.assertEqual(code, 1); self.assertIn("自己配的写法", out); self.assertNotIn("那份", out)
        self.assertEqual(self.scan("这是注释")[0], 0)

    def test_没前缀的key靠旁边的字认_不打印(self):
        v = "0123456789abcdef" * 2
        code, out = self.scan(f"token: {v}")
        self.assertEqual(code, 1); self.assertNotIn(v, out); self.assertNotIn(v[:4], out)
        self.assertEqual(self.scan(f"提交 {v}{v[:8]}，校验和 {v}")[0], 0)

    def test_禁读的文件不打开_只报名字(self):
        with tempfile.TemporaryDirectory(dir=HOME) as d:
            for name in (".env", "credentials.json", "a.pem", ".env.example"): (pathlib.Path(d) / name).write_text("X=某公司的东西")
            r = subprocess.run([sys.executable, "-I", str(SCAN), d], capture_output=True, text=True, env=os.environ).stdout
        self.assertEqual(sorted(l.split("/")[-1].split("  ")[1] for l in r.splitlines()), ["不能打开的文件"] * 3 + ["词表里的词"])

    def test_推送前和已公开的两种都查得到(self):
        with tempfile.TemporaryDirectory(dir=HOME) as d:
            up, wt = pathlib.Path(d) / "up", pathlib.Path(d) / "wt"; up.mkdir()
            sh(up, "git", "init", "-q", "-b", "main"); (up / "old.md").write_text("某公司的旧文档\n")
            who = ("-c", "user.name=a", "-c", "user.email=a@b.c"); sh(up, "git", "add", "."); sh(up, "git", *who, "commit", "-qm", "x"); sh(d, "git", "clone", "-q", str(up), str(wt))
            (wt / "new.md").write_text("干净\n"); (wt / ".env").write_text("K=某公司\n"); sh(wt, "git", "add", "-f", "."); sh(wt, "git", "-c", "user.name=a", "-c", "user.email=a@某公司.com", "commit", "-qm", "y")
            run = lambda *a: subprocess.run([sys.executable, "-I", str(SCAN), *a], capture_output=True, text=True, env=os.environ).stdout.splitlines()
            self.assertEqual([l.split("  ")[:2] for l in run("--git", str(wt), "--base", "origin/main")], [[".env", "不能打开的文件"], ["提交人:1", "词表里的词"]])
            self.assertEqual([l.split("  ")[:2] for l in run("--published", str(wt))], [["old.md:1", "词表里的词"]])

    def test_每周只报新推送的_加了又删也算_新仓库从头看_fork只看多出来的_断了下次重看(self):
        import public_check as pc
        (pathlib.Path(HOME) / "data/index").mkdir(parents=True, exist_ok=True); (pathlib.Path(HOME) / "data/private-terms.txt").write_text("某公司\n")
        with tempfile.TemporaryDirectory(dir=HOME) as d:
            who, repos = ("-c", "user.name=a", "-c", "user.email=a@b.c"), {}
            def put(name, text):
                r = pathlib.Path(d) / name; r.mkdir(exist_ok=True); repos[name] = f"file://{r}"; sh(r, "git", "init", "-q", "-b", "main"); sh(r, "git", "config", "uploadpack.allowFilter", "true"); sh(r, "git", "config", "uploadpack.allowAnySHA1InWant", "true")
                (r / "a.md").write_text(text); sh(r, "git", "add", "."); sh(r, "git", *who, "commit", "-qm", "x")
            real, up = (pc.public_repos, pc.upstream), {}; pc.public_repos, pc.upstream = lambda owner: repos, lambda owner, n: up.get(n)
            try:
                look = lambda: [h.split("  ")[0] for t in list(pc.recent("x")) for h in pc.scan(*t, pc.rules())]
                keep = lambda: pc.SEEN.write_text(json.dumps(pc.recent.now))
                put("one", "某公司的旧文档\n"); pc.SEEN.unlink(missing_ok=True)
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(look(), []); keep()
                    put("one", "某公司的旧文档\n某公司的新东西\n"); put("one", "某公司的旧文档\n"); put("two", "某公司\n")
                    first = look()
                    self.assertEqual(first, ["one/a.md（新增第几行）:1", "two/a.md（新增第几行）:1"])
                    self.assertEqual(look(), first); keep()
                    self.assertEqual(look(), [])
                    put("theirs", "某公司\n"); up["mine"] = repos.pop("theirs"); sh(d, "git", "clone", "-q", up["mine"], f"{d}/mine"); put("mine", "某公司\n第二行又提某公司\n")
                    self.assertEqual(look(), ["mine/a.md（新增第几行）:1"])
            finally: pc.public_repos, pc.upstream = real

    def test_读分支断一次会重试_一直断就点名哪个仓库(self):
        import public_check as pc
        from types import SimpleNamespace as NS
        from unittest import mock
        down, up = NS(returncode=128, stdout="", stderr="断了"), NS(returncode=0, stdout="abc\trefs/heads/main\n", stderr="")
        with mock.patch.object(pc.time, "sleep"):
            with mock.patch.object(pc.subprocess, "run", side_effect=[down, up]):
                self.assertEqual(pc.tips("https://x/one.git"), {"refs/heads/main": "abc"})
            with mock.patch.object(pc.subprocess, "run", return_value=down), self.assertRaisesRegex(SystemExit, "one.git"):
                pc.tips("https://x/one.git")


class Place(unittest.TestCase):
    """主人定的：资产都收在家目录。脚本和说明里点到的外部路径只许是下面几处，多一处就算散出去了。"""
    OK = (".claude/projects",  # 只读：算 worker 花了多少
          "Documents/video", "Library/Application",  # 只读：视频成片和配音素材的原件
          ".local/share/attention")  # 只放简报那两个第三方工具的程序

    def test_家目录外只碰说好的几处(self):
        bad = []
        for f in SKILLS.rglob("*"):
            if f.suffix not in (".py", ".md", ".json") or "_evals" in f.parts: continue
            for m in re.findall(r"""(?:~/|\$HOME/|/Users/[^/\s]+/|\.home\(\) / ["'])([^\s"'`）)，。；]+)""", f.read_text()):
                if not m.startswith(self.OK): bad.append(f"{f.relative_to(SKILLS)}：{m}")
        self.assertEqual(bad, [])


class Wiki(unittest.TestCase):
    """发布 Wiki：只带白名单里的文章，关在沙箱里，点过头的那一份才能推。"""
    def setUp(self): self.d = pathlib.Path(tempfile.mkdtemp(dir=HOME))

    def put(self, path, text="x"):
        f = self.d / path; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(text); return f

    def library(self):
        self.put("corpus/a/doc.md", "# 甲\n\n![图](assets/p1.png)\n\n# 补页（转换时丢了 1 页）\n\n原样文字\n"); self.put("corpus/a/assets/p1.png"); self.put("corpus/b/doc.md", "没进白名单")
        doc = {"path": "paper/a-pdf", "title": "甲", "position": 1, "entry_id": "e1", "document_id": "d1", "corpus": "a", "source_url": "https://example.com/a"}
        self.put("data/wiki.json", json.dumps({"pub": {"id": "p", "slug": "wiki", "version": 1}, "dirs": [{"path": "paper", "label": "论文", "position": 1}], "docs": [doc]}))
        self.put("data/graph.json", json.dumps({"version": 1, "nodes": [], "edges": [], "truncated": False, "totalEntities": 0}))
        return wiki.wiki_library.build(self.d / "data", self.d / "corpus", self.d / "out")

    def test_只带白名单里的文章和用到的图(self):
        self.assertEqual(self.library(), 1); got = {f.relative_to(self.d / "out").as_posix() for f in (self.d / "out").rglob("*") if f.is_file()}
        self.assertEqual(got, {"_publication_.json", "graph.json", "paper/_category_.json", "paper/a-pdf.md", "assets/d1/p1.png"}); text = (self.d / "out/paper/a-pdf.md").read_text()
        self.assertIn("/assets/d1/p1.png", text); self.assertNotIn("原样文字", text); self.assertIn('source_url: "https://example.com/a"', text)

    def test_少一张图就停(self):
        self.library(); (self.d / "corpus/a/assets/p1.png").unlink()
        with self.assertRaisesRegex(SystemExit, "p1.png"): wiki.wiki_library.build(self.d / "data", self.d / "corpus", self.d / "out2")

    def test_沙箱里写不到外面也看不到家目录(self):
        root = self.d / "root"; root.mkdir(); out = pathlib.Path(HOME).resolve() / "漏出来"; self.assertEqual(wiki.boxed(root, "bash", "-c", "echo 1 > in.txt").returncode, 0); self.assertTrue((root / "in.txt").exists())
        self.assertNotEqual(wiki.boxed(root, "bash", "-c", f"echo 1 > '{out}'").returncode, 0); self.assertFalse(out.exists())
        mine = next(p for p in (pathlib.Path.home() / n for n in (".zshrc", ".gitconfig", ".bash_profile")) if p.is_file()); r = wiki.boxed(root, "head", "-c", "1", mine); self.assertNotEqual(r.returncode, 0); self.assertIn("not permitted", r.stdout)

    def test_跟线上比的六样都认得出(self):
        for site, pages in {"new": {"": "首页", "a": "改过<img src='/i.png'><img src='/没有.png'>", "c": "<img src='https://raw.githubusercontent.com/ThreeFish-AI/negentropy/x/y.png'>那份草稿"}, "live": {"": "首页", "a": "原来", "b": "旧的"}}.items():
            for p, body in pages.items(): self.put(f"{site}/{p}/index.html", f"<main>{body}</main><script>不算 {site}</script>")
        self.put("new/i.png"); got = wiki.compare(self.d / "new", self.d / "live", ["那份草稿"])
        self.assertEqual((got["new"], got["gone"], got["changed"], got["lost"], len(got["remote"]), got["traces"], got["images"]), (["c"], ["b"], ["a"], ["a  /没有.png"], 1, ["c  那份草稿"], 3))

    def test_站点仓库认发布脚本里写的(self):
        f = self.put("p.sh", 'WIKI_PAGES_REPO="${WIKI_PAGES_REPO:-https://github.com/a/b.git}"\nWIKI_PAGES_BRANCH="${WIKI_PAGES_BRANCH:-master}"\nPUSH_URL="$WIKI_PAGES_REPO"\n')
        self.assertEqual(wiki.target(f), ("https://github.com/a/b.git", "master"))

    def test_不进站的文件连标题一起找(self):
        self.put("docs/x/900-draft.md", '---\ntitle: "没写完的草稿"\n---\n正文'); self.assertEqual(wiki.hidden(self.d / "docs", ["900-draft.md"]), ["900-draft", "没写完的草稿"])

    def test_不是点过头的那一份就不推(self):
        old = wiki.PENDING; wiki.PENDING = self.d / "pending"; self.addCleanup(setattr, wiki, "PENDING", old); self.put("pending/site/index.html"); mark = wiki.digest(wiki.PENDING / "site")
        state = {"digest": mark, "blocked": [], "source": "/没有这个仓库", "branch": "x", "commit": "0" * 40}; self.put("pending/state.json", json.dumps(state))
        with self.assertRaisesRegex(SystemExit, "指纹对不上"): wiki.push(Args(digest="别的", target="x"))
        with self.assertRaisesRegex(SystemExit, "克隆"): wiki.push(Args(digest=mark, target="x"))
        self.put("pending/site/index.html", "后来又改了")
        with self.assertRaisesRegex(SystemExit, "指纹对不上"): wiki.push(Args(digest=mark, target="x"))
        self.put("pending/state.json", json.dumps(state | {"blocked": ["找不到的图"]}))
        with self.assertRaisesRegex(SystemExit, "不能上线"): wiki.push(Args(digest=mark, target="x"))


class Brief(unittest.TestCase):
    def test_没要压缩却回压缩的也读得出(self):
        import gzip, http.server, threading
        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self): self.send_response(200); self.end_headers(); self.wfile.write(gzip.compress("<item>一条</item>".encode()))
            def log_message(self, *a): pass
        srv = http.server.HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
        try: self.assertIn("<item>一条", brief.get(f"http://127.0.0.1:{srv.server_port}/"))
        finally: srv.shutdown(); srv.server_close()

    def test_检查链接_拒绝脚本的只提醒_真坏的拦下(self):
        import http.server, threading
        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self): self.send_response(int(self.path[1:4])); self.end_headers()
            def log_message(self, *a): pass
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
        f = pathlib.Path(tempfile.mkdtemp(dir=HOME)) / "b.md"; u = f"http://127.0.0.1:{srv.server_port}/"
        try:
            for code, want in ((200, 0), (403, 0), (404, 1)):
                f.write_text(f"### 必须知道\n\n1. **一件事**（12-26）。[原文]({u}{code})\n")
                got, out = quiet(brief.done, Args(brief=str(f), check=True))
                self.assertEqual(got, want, code); self.assertEqual("不让脚本读" in out, code == 403)
        finally: srv.shutdown(); srv.server_close()

    def test_第三方工具的运行数据都在家目录(self):
        for d in (brief.BOX, brief.RAW, brief.TMP, brief.RUNS, brief.STATE, brief.BRIEFS, brief.CONFIG):
            self.assertTrue(d.is_relative_to(SKILLS.parent), d)


class Translate(unittest.TestCase):
    SRC = "---\ntitle: x\n---\n\n# Title\n\nThe model reaches 42.5% on 1,200 tasks, see [paper](https://a.com/p).\n\n```py\nprint(1)\n```\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n![fig](assets/1.png)\n\nLast words.\n"
    DST = SRC.replace("# Title", "# 标题").replace("The model reaches 42.5% on 1,200 tasks, see [paper]", "模型在 1200 个任务上达到 42.5%，见[论文]").replace("Last words.", "最后一句。")

    def test_切块拼回一字不差_代码和表格不切开(self):
        long = self.SRC + "```\n" + "x = 1\n" * 40 + "```\n\n" + "word " * 300 + "\n" + "\n".join("line %d" % i for i in range(200))
        cut = translate.chunks(long, 200)
        self.assertEqual("".join(cut), long)
        self.assertTrue(any(c.count("x = 1") == 40 for c in cut))

    def test_好译文能过(self):
        self.assertEqual(translate.compare(self.SRC, self.DST)[1:], ([], []))

    def test_译文动了代码会写回原文(self):
        self.assertIn("print(1)", translate.compare(self.SRC, self.DST.replace("print(1)", "打印(1)"))[0])

    def test_漏段_漏链接_漏图_丢表格行_改标题级别都拦下(self):
        for a, b in (("最后一句。\n", ""), ("(https://a.com/p)", ""), ("![fig](assets/1.png)", "图"), ("| 1 | 2 |\n", ""), ("# 标题", "## 标题"), ("```\n\n|", "\n|")):
            self.assertTrue(translate.compare(self.SRC, self.DST.replace(a, b))[1], a)

    def test_数字丢了要提醒(self):
        self.assertIn("42.5", str(translate.compare(self.SRC, self.DST.replace("42.5%", "不少"))[2]))


if __name__ == "__main__":
    try:
        unittest.main(verbosity=1)
    finally:
        shutil.rmtree(HOME, ignore_errors=True)
