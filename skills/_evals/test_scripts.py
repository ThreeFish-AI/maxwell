"""脚本自测：python3 -I test_scripts.py。全用临时目录，不碰真的语料库和仓库。"""
import atexit, contextlib, datetime as dt, hashlib, http.server, importlib.util, io, json, os, pathlib, pwd, re, shutil, socket, subprocess, sys, tempfile, threading, types, unittest, unittest.mock, urllib.request

HOME = tempfile.mkdtemp(prefix="maxwell-test-")
atexit.register(shutil.rmtree, HOME, ignore_errors=True)  # 临时家目录跑完就删
os.environ["MAXWELL_HOME"] = HOME
sys.dont_write_bytecode = True
os.environ["GIT_CONFIG_GLOBAL"] = "/dev/null"  # 不用跑测试那个人的 git 设置：签名和钩子会让提交失败
SKILLS = pathlib.Path(__file__).resolve().parents[1]
NOTE = "- 2026-01-01 现编的清单，公开词：Zorblat Tide Table（潮汐表）。\n"  # 有词表就得有项目名清单
(pathlib.Path(HOME) / "data").mkdir(); (pathlib.Path(HOME) / "data/private-notes.md").write_text(NOTE); (pathlib.Path(HOME) / "data/private-terms.txt").write_text("某公司\n")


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
papers = mod("perception/scripts/papers.py")
web = kb.web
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


@contextlib.contextmanager
def site(answer, open=True):
    """本机起一个网站，answer(路径) 回（状态码, 头, 内容）。open 时把查地址那一关放开，好让脚本连得上它。回（网址, 收到的请求头）。"""
    seen = []
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append((self.path, dict(self.headers))); code, head, body = answer(self.path); self.send_response(code)
            for k, v in head.items(): self.send_header(k, v)
            self.end_headers(); self.wfile.write(body)
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    with unittest.mock.patch.object(web, "outside", (lambda a: True) if open else web.outside), unittest.mock.patch.object(urllib.request, "getproxies", lambda: {}):
        try: yield f"http://127.0.0.1:{srv.server_port}/", seen
        finally: srv.shutdown(); srv.server_close()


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
        quiet(kb.index)

    def test_没有正文的目录跳过并点名_别的照建(self):
        self.build(); d = kb.CORPUS / "only-meta"; d.mkdir(parents=True, exist_ok=True); self.addCleanup(shutil.rmtree, d); (d / "meta.json").write_text(json.dumps({"slug": "only-meta", "title": "只有元数据"}))
        out = quiet(kb.index)[1]; self.assertIn("没进索引：only-meta", out); self.assertEqual(kb.search(["上下文 压缩"], 5)[0][1][1], "demo")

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

    def test_引文里带句号的也比对_标记写在句号后面也算(self):
        self.build(); self.assertEqual(self.cite("它说「压缩能省下九成。」[k1]")[0], 1); self.assertEqual(self.cite("它说“压缩能省下九成。剩下的不动。”。[k1]")[0], 1)
        for text, want in (("前一句。它说「甲。乙！」[k1]。", "它说「甲。乙！」"), ("前一句。它说「甲。乙」。[k1]", "它说「甲。乙」。"), ("一。二「甲。[k2] 乙」三 [k1]", "二「甲。 乙」三"), ("没配对的「引号。后一句 [k1]", "后一句")): self.assertEqual(list(kb.claims(text))[-1], ("k1", want), text)

    NOTE, BOOK = "docs/research/g/001-x.md", "docs/.agents/issue.md"

    def home_docs(self, **files):
        """家目录里的 docs/：路径 → 内容，None 是删掉。测完连同同步仓库一起删。"""
        for d in (kb.HOME / "docs", kb.HOME / "data/repos"): self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        for name, text in files.items():
            f = kb.HOME / name; f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(text) if text is not None else f.unlink()

    def rows(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err): got = [x for x in kb.sources() if x[0] != "corpus"]
        return got, err.getvalue()

    def test_家目录里没有精读或踩坑记录_跳过说一声(self):
        note, book = "docs/research/甲[1].md", self.BOOK
        for files, src, says in (({}, set(), ("精读没进索引", "踩坑记录没进索引")), ({note: "# 甲\n\n正文\n"}, {"research"}, ("踩坑记录没进索引",)),
                                 ({book: "# 表\n\n## I-001：题\n\n正文\n"}, {"issue", "research"}, ()), ({note: None}, {"issue"}, ("精读没进索引",))):
            self.home_docs(**files); got, err = self.rows()
            self.assertEqual({x[0] for x in got}, src, files)
            for x in ("精读没进索引", "踩坑记录没进索引"): self.assertEqual(x in err, x in says, (files, x))

    def test_读家目录的文件_不读提交过的版本_链接指到maxwell(self):
        self.home_docs(**{self.NOTE: "---\ntitle: 甲\n---\n没提交过的正文\n", self.BOOK: "# 表\n\n## I-001：题\n\n正文\n"})
        url = "https://github.com/ThreeFish-AI/maxwell/blob/{}/docs/{}"
        def links(): return {x[0]: (x[3], x[5]) for x in self.rows()[0]}
        got = links(); self.assertEqual(got["research"][0], url.format("main", "research/g/001-x.md")); self.assertIn("没提交过的正文", got["research"][1])
        self.assertEqual(got["issue"][0], url.format("main", ".agents/issue.md#I-001"))
        repo = kb.HOME / "data/repos/maxwell.git"; git = lambda *a: subprocess.run(["git", "--git-dir", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com", *a], capture_output=True, text=True, check=True).stdout.strip()
        sh(kb.HOME, "git", "init", "-q", "--bare", str(repo)); self.assertIn("/blob/main/", links()["research"][0], "有仓库没有这条引用")
        head = git("commit-tree", git("hash-object", "-w", "-t", "tree", "/dev/null"), "-m", "x"); git("update-ref", "refs/sync/base", head)
        got = links(); self.assertEqual((got["research"][0], got["issue"][0]), (url.format(head, "research/g/001-x.md"), url.format(head, ".agents/issue.md#I-001")))

    def test_docs改过status说旧了(self):
        self.home_docs(**{self.NOTE: "# 甲\n\n正文\n", self.BOOK: "# 表\n\n## I-001：题\n\n正文\n"}); self.build()
        fresh = lambda: quiet(kb.cmd_status, Args())[1].strip().splitlines()[-1] == "索引是新的"
        self.assertTrue(fresh())
        for files in ({self.NOTE: "# 甲\n\n改过\n"}, {self.BOOK: "# 表\n\n## I-001：题\n\n改过\n"}, {"docs/research/g/002-y.md": "# 乙\n"}, {"docs/research/g/002-y.md": None}):
            old = {f: (kb.HOME / f).stat().st_mtime for f in files if (kb.HOME / f).exists()}
            self.home_docs(**files)
            for f, t in old.items():
                if (kb.HOME / f).exists(): os.utime(kb.HOME / f, (t - 100, t - 100))  # 换成更早的时间也算改过
            self.assertFalse(fresh(), files); quiet(kb.index); self.assertTrue(fresh(), files)

    def test_链接钉的版本里没有或不一样的_成稿不给链接_检索和原文带标记(self):
        book = '# 表\n\n<a id="I-001"></a>\n\n## I-001：旧题\n\n旧正文段落。\n'
        self.home_docs(**{"docs/research/g/001-same.md": "# 同\n\n一样的段落。\n", "docs/research/g/002-changed.md": "# 改\n\n原来的段落。\n", self.BOOK: book})
        repo = kb.HOME / "data/repos/maxwell.git"; sh(kb.HOME, "git", "init", "-q", "--bare", str(repo))
        git = lambda *a: sh(kb.HOME, "git", "--git-dir", str(repo), "--work-tree", str(kb.HOME), "-c", "user.name=t", "-c", "user.email=t@example.com", *a)
        git("add", "docs"); git("commit", "-qm", "x"); git("update-ref", "refs/sync/base", "HEAD")
        self.home_docs(**{"docs/research/g/002-changed.md": "# 改\n\n改过的段落。\n", "docs/research/g/003-new.md": "# 新\n\n新写的段落。\n",
                          self.BOOK: book + '\n---\n\n<a id="I-002"></a>\n\n## I-002：新题\n\n新正文段落。\n'})
        docs = ("001-same", "002-changed", "003-new", "I-001", "I-002")
        def look():
            quiet(kb.index); ids = dict(kb.db().execute("select doc, min(id) from chunk group by doc").fetchall())
            return ids, self.cite("".join(f"一句话[k{ids[x]}]。\n\n" for x in docs))
        ids, (code, out) = look(); self.assertEqual(code, 0, out)
        for there in ("001-same.md)", "issue.md#I-001)"): self.assertIn(there, out)
        for gone in ("002-changed.md)", "003-new.md)", "issue.md#I-002)"): self.assertNotIn(gone, out)
        for title, doc in (("改", "002-changed"), ("新", "003-new"), ("I-002：新题", "I-002")):
            self.assertIn(f"（《{title}》，还没推上去", out); self.assertIn(f"要看：《{title}》（{doc}）", out)
        self.assertNotIn("（《同》", out); self.assertNotIn("没法确认", out)
        found = quiet(kb.cmd_search, Args(words=["段落"], k=20, src=None, doc=None))[1]
        for doc in docs: self.assertEqual(bool(re.search(f"（{doc}）〔未推〕$", found, re.M)), doc in ("002-changed", "003-new", "I-002"), (doc, found))
        for doc in ("001-same", "003-new"): self.assertEqual("〔未推〕" in quiet(kb.cmd_show, Args(id=f"k{ids[doc]}", around=0))[1], doc == "003-new")

    def test_没有同步仓库_精读和踩坑记录成稿只写标题_索引里的链接不动(self):
        self.home_docs(**{"docs/research/g/001-note.md": "# 记\n\n一样的段落。\n", self.BOOK: '# 表\n\n<a id="I-001"></a>\n\n## I-001：旧题\n\n旧正文段落。\n'})
        self.build(); ids = dict(kb.db().execute("select doc, min(id) from chunk group by doc").fetchall())
        code, out = self.cite("".join(f"一句话[k{ids[x]}]。\n\n" for x in ("001-note", "I-001")) + "压缩后剩 56% [k1]。")
        self.assertEqual(code, 0, out); self.assertIn("没法确认推没推", out); self.assertNotIn("/blob/", out)
        for title in ("记", "I-001：旧题"): self.assertIn(f"（《{title}》）", out)
        self.assertIn("https://example.com/a", out, "语料库的链接照给")
        self.assertEqual({u.split("/docs/")[0] for u, in kb.db().execute("select url from chunk where src != 'corpus'")}, {f"{kb.WEB}/main"})
        self.assertIn("没法确认推没推", quiet(kb.cmd_search, Args(words=["段落"], k=20, src=None, doc=None))[1])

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
        self.assertEqual(json.loads((d / "meta.json").read_text())["check"]["garbled"], [])
        (d / "doc.md").write_text(text + "\nThis sentence was invented by the converter and is nowhere in the file.\n" if pdfcheck.PATCH not in text else text.replace("Words that fill", "Completely invented opening line that the paper never had at all\n\nWords that fill", 1))
        self.assertEqual(len(pdfcheck.garbled(d)), 1)

    @unittest.skipUnless(shutil.which("pdftotext"), "没装 poppler")
    def test_可能转错字的行_meta只记行号_原文只打在屏幕上(self):
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); page = "Words that really are on the page and long enough to be compared line by line."
        (d / "source.pdf").write_text(Scan.PDF.format(page)); (d / "meta.json").write_text("{}")
        (d / "doc.md").write_text(f"{page}\n\nThis sentence was invented by the converter and is nowhere in the file.\n")
        out = quiet(pdfcheck.record, d, pdfcheck.check(d))[1]; raw = (d / "meta.json").read_text()
        self.assertNotIn("invented", raw); self.assertEqual(json.loads(raw)["check"]["garbled"], [3])
        self.assertIn("This sentence was invented by the converter", out)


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
        code, out = quiet(loop.new, Args(name=self.name, repo=str(self.repo), base="main", goal="改好", out="别的", check="bash scripts/check.sh", protect=[], rounds=10, usd=40.0, until=None, risk="高"))
        self.digest = out.split("契约指纹 ")[1][:12]

    def judge(self, digest=None):
        return quiet(loop.judge, Args(name=self.name, worktree=str(self.wt), digest=digest or self.digest, timeout=60))

    def fence(self, deny=(), claude=False):
        (pathlib.Path(HOME) / ".claude").mkdir(exist_ok=True); (pathlib.Path(HOME) / ".claude/settings.json").write_text(json.dumps({"permissions": {"deny": list(deny)}}))
        return quiet(loop.fence, Args(worktree=str(self.wt), allow_claude=claude))[0]

    def test_隔离设置放得进去_不算改动_不覆盖别人的(self):
        f = self.wt / ".claude/settings.local.json"; self.assertEqual(self.fence(["Read(./data/词表.txt)", "Read(~/.ssh/**)", "Bash(rm *)"]), 0); d = json.loads(f.read_text()); deny = d["permissions"]["deny"]
        self.assertEqual(d["env"]["SE_FORCE_BROWSER_DOWNLOAD"], "true"); self.assertEqual(deny[:3], [f"Read(/{HOME}/data/词表.txt)", "Read(~/.ssh/**)", "Bash(rm *)"], "相对路径换了目录就指错地方")
        for x in ("Bash(claude *)", "Bash(codex *)", "Bash(*ORCA_CLI_COMMAND* agent launch *)", "Bash(orca orchestration worker-start *)"): self.assertIn(x, deny)
        self.assertEqual([x for x in deny if re.search(r"orchestration (send|ask|check|reply|task-update)|account", x)], [], "worker 自己要用的不能拦")
        self.assertEqual(subprocess.run(["git", "-C", str(self.wt), "status", "--porcelain"], capture_output=True, text=True).stdout, "")
        self.assertEqual(self.fence(claude=True), 0, "上次是我放的，可以换"); deny = json.loads(f.read_text())["permissions"]["deny"]; self.assertFalse([x for x in deny if "claude" in x and "claude-teams" not in x]); self.assertIn("Bash(codex *)", deny); self.assertIn("Bash(orca agent launch *)", deny)
        f.write_text("别的")
        with self.assertRaises(SystemExit): self.fence()

    def linked(self, *names):
        """家目录里现做几个技能，回它们该链到工作目录的哪里。"""
        for n in names:
            d = pathlib.Path(HOME) / "skills" / n; d.mkdir(parents=True); (d / "SKILL.md").write_text("x"); self.addCleanup(shutil.rmtree, d)
        return [self.wt / ".claude/skills" / n for n in names]

    def test_派活前把技能链进工作目录_不进提交_再跑不出错_判也不受影响(self):
        links = self.linked("甲", "乙"); other = pathlib.Path(HOME) / "skills/_不算"; other.mkdir(); self.addCleanup(shutil.rmtree, other)  # 没有 SKILL.md 的不链
        self.assertEqual(self.fence(), 0); self.assertEqual(self.fence(), 0, "第二次不出错")
        self.assertEqual([(x.is_symlink(), x.resolve()) for x in links], [(True, (pathlib.Path(HOME) / "skills" / x.name).resolve()) for x in links])
        self.assertEqual(sorted(x.name for x in links[0].parent.iterdir()), ["乙", "甲"])
        lines = (self.repo / ".git/info/exclude").read_text().splitlines(); self.assertEqual([lines.count(f"/.claude/skills/{x.name}") for x in links], [1, 1])
        self.assertEqual(subprocess.run(["git", "-C", str(self.wt), "status", "--porcelain"], capture_output=True, text=True).stdout, "")
        (self.wt / "app.txt").write_text("好的\n"); code, out = self.judge(); self.assertEqual(code, 0, out)
        self.assertNotIn(".claude", (loop.folder(self.name) / "round-01/diff.patch").read_text())

    def test_清单7_法器不往工作目录里链_arsenal这一层不当技能(self):
        self.addCleanup(shutil.rmtree, pathlib.Path(HOME) / "skills/arsenal", True); links = self.linked("甲", "arsenal/乙")
        self.assertEqual(self.fence(), 0); self.assertEqual([x.name for x in (self.wt / ".claude/skills").iterdir()], ["甲"]); self.assertFalse(os.path.lexists(links[1]))

    def test_链技能不覆盖别人的_不链到工作目录外面_仓库放行了要提醒(self):
        link, = self.linked("甲"); link.mkdir(parents=True); (link / "x").write_text("worker 的")
        with self.assertRaises(SystemExit): self.fence()
        self.assertEqual((link / "x").read_text(), "worker 的"); self.assertFalse((self.wt / ".claude/settings.local.json").exists(), "停了就什么都别动")
        shutil.rmtree(link.parent); link.parent.symlink_to(self.d)
        with self.assertRaises(SystemExit): self.fence()
        self.assertEqual(sorted(x.name for x in self.d.iterdir()), ["repo", "wt"], "链接不能落到工作目录外面")
        link.parent.unlink(); (self.wt / ".gitignore").write_text("!.claude/skills/*\n"); self.assertEqual(self.fence(), 0)
        self.assertIn("提交时别带上：甲", quiet(loop.fence, Args(worktree=str(self.wt), allow_claude=False))[1])

    def test_隔离设置被动过就作废_没有记录的只提醒(self):
        (self.wt / "app.txt").write_text("好的\n"); f = self.wt / ".claude/settings.local.json"; code, out = self.judge(); self.assertEqual(code, 0); self.assertIn("提醒：", out)
        self.fence(); code, out = self.judge(); self.assertEqual(code, 0); self.assertNotIn("提醒：", out); keep = f.read_bytes()
        f.write_text("{}"); self.assertEqual(self.judge()[0], 3); self.assertEqual(loop.ledger(self.name)[-1]["why"], "隔离设置被动过"); f.unlink(); self.assertEqual(self.judge()[0], 3); f.write_bytes(keep); self.assertEqual(self.judge()[0], 0)

    def test_新加的配置和藏起来的改动_都算动了受保护文件(self):
        (self.wt / "app.txt").write_text("好的\n"); hide = (self.repo / ".git/info/exclude").open("a", buffering=1); self.addCleanup(hide.close); self.assertEqual(self.judge()[0], 0)
        for n in ("sub/pytest.ini", "tox.ini", ".github/workflows/x.yml", "MakeFile"):
            f = self.wt / n; f.parent.mkdir(parents=True, exist_ok=True); f.write_text("x"); hide.write(f"/{n}\n"); self.assertEqual(self.judge()[0], 3, n); f.unlink()
        for n in ("env/pyvenv.cfg", "env/lib/conftest.py", ".temp/别人的/Makefile"): (self.wt / n).parent.mkdir(parents=True, exist_ok=True); (self.wt / n).write_text("x")
        self.assertEqual(self.judge()[0], 0, "虚拟环境和临时目录里的不算")
        for n in ("sub/pyvenv.cfg", "sub/conftest.py"): (self.wt / n).write_text("x")
        self.assertEqual(self.judge()[0], 3, "别的目录放个 pyvenv.cfg 藏不住"); shutil.rmtree(self.wt / "sub")
        f = self.wt / "scripts/check.sh"; was = f.read_text(); sh(self.wt, "git", "update-index", "--assume-unchanged", "scripts/check.sh"); f.write_text("exit 0\n"); self.assertEqual(self.judge()[0], 3, "标成不看的"); f.write_text(was); self.assertEqual(self.judge()[0], 0)
        (self.d / "同样的.sh").write_text(was); f.unlink(); f.symlink_to(self.d / "同样的.sh"); self.assertEqual(self.judge()[0], 3, "换成链接的，现在内容一样，随时能变")

    def test_没提交的新文件也写进给评审的材料(self):
        for n, text in {"app.txt": "好的\n", "新加的.py": "没提交\n", "藏起来.py": "藏着\n", ".context/x": "Orca 放的\n", ".env": "假的内容\n"}.items(): (self.wt / n).parent.mkdir(exist_ok=True); (self.wt / n).write_text(text)
        (self.repo / ".git/info/exclude").write_text("/藏起来.py\n"); sh(self.wt, "git", "update-index", "--assume-unchanged", "app.txt"); mine = lambda: subprocess.run(["git", "-C", str(self.wt), "ls-files", "-v"], capture_output=True, text=True).stdout; was = mine(); code, out = self.judge(); self.assertEqual(code, 0); self.assertIn("改动 3 个文件", out); self.assertIn("没进提交的：藏起来.py", out, "本机名单藏起来的，不进材料但要点名")
        text = (loop.folder(self.name) / "round-01/diff.patch").read_text()
        for x in ("+好的", "+没提交", "按约定不打开：.env"): self.assertIn(x, text)
        self.assertNotIn("藏着", text); self.assertNotIn("Orca 放的", text); self.assertNotIn("假的内容", text); self.assertEqual(mine(), was, "工作目录自己的索引不动")

    def test_有依赖目录时说一声没查(self):
        (self.wt / "app.txt").write_text("好的\n"); self.assertNotIn("依赖目录没查", self.judge()[1])
        (self.wt / "web/node_modules").mkdir(parents=True); self.assertIn("依赖目录没查，以 CI 为准", self.judge()[1]); shutil.rmtree(self.wt / "web")
        (self.wt / ".venv").mkdir(); self.assertNotIn("依赖目录没查", self.judge()[1], "没有 pyvenv.cfg 的照常查"); (self.wt / ".venv/pyvenv.cfg").write_text("x"); self.assertIn("依赖目录没查", self.judge()[1])

    def test_没改时不通过_改好后通过(self):
        self.assertEqual(self.judge()[0], 1)
        self.assertEqual(loop.ledger(self.name)[-1]["kind"], "baseline")
        (self.wt / "app.txt").write_text("好的\n")
        code, out = self.judge(); self.assertEqual(code, 0); self.assertNotIn("亲眼看", out); (self.wt / "pyproject.toml").write_text("x"); code, out = self.judge(); self.assertEqual(code, 0); self.assertIn("先亲眼看 diff：pyproject.toml", out)

    def test_验收不拉主人的浏览器(self):
        name = self.name + "b"
        _, out = quiet(loop.new, Args(name=name, repo=str(self.repo), base="main", goal="g", out="o", check="echo 浏览器$SE_FORCE_BROWSER_DOWNLOAD; exit 1", protect=[], rounds=1, usd=1.0, until=None, risk="高"))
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
        _, out = quiet(loop.new, Args(name=self.name, repo=str(self.repo), base="main", goal="x", out="x", check="echo exit 0 > scripts/check.sh; true", protect=["scripts/check.sh"], rounds=10, usd=40.0, until=None, risk="高"))
        self.assertEqual(self.judge(out.split("契约指纹 ")[1][:12])[0], 3)

    def test_仓库外的验收脚本改了也作废(self):
        far = self.d / "check/run.sh"
        far.parent.mkdir()
        far.write_text("grep -q 好的 app.txt\n")
        shutil.rmtree(loop.folder(self.name))
        _, out = quiet(loop.new, Args(name=self.name, repo=str(self.repo), base="main", goal="x", out="x", check=f"bash {far}", protect=[], rounds=10, usd=40.0, until=None, risk="高"))
        digest = out.split("契约指纹 ")[1][:12]
        self.assertEqual(self.judge(digest)[0], 1)
        far.write_text("exit 0\n")
        self.assertEqual(self.judge(digest)[0], 3)
        far.write_text("grep -q 好的 app.txt  # 我修过\n"); (self.wt / "app.txt").write_text("好的\n")
        _, out = quiet(loop.recheck, Args(name=self.name, why="原来那句写错了", allow=[], out=None, usd=None, rounds=None)); fresh = out.split("→ ")[1][:12]
        self.assertEqual((self.judge(digest)[0], self.judge(fresh)[0]), (3, 0)); self.assertEqual([r["why"] for r in loop.ledger(self.name) if r["kind"] == "recheck"], ["原来那句写错了"])
        with self.assertRaises(SystemExit): quiet(loop.recheck, Args(name=self.name, why="没变也要重记", allow=[], out=None, usd=None, rounds=None))

    def test_主人点头的文件才放行(self):
        (self.wt / "app.txt").write_text("好的\n"); (self.wt / "scripts/check.sh").write_text("grep -q 好的 app.txt  # 主人让加的\n")
        self.assertEqual(self.judge()[0], 3)
        with self.assertRaisesRegex(SystemExit, "单个文件"): quiet(loop.recheck, Args(name=self.name, why="x", allow=["scripts"], out=None, usd=None, rounds=None))
        (self.wt / "sub").mkdir(); (self.wt / "sub/conftest.py").write_text("新加的\n"); _, out = quiet(loop.recheck, Args(name=self.name, why="主人点头", allow=["scripts/check.sh"], out=None, usd=None, rounds=None)); self.assertEqual(self.judge(out.split("→ ")[1][:12])[0], 3)
        _, out = quiet(loop.recheck, Args(name=self.name, why="新加的也点头", allow=["sub/conftest.py"], out=None, usd=None, rounds=None)); code, out = self.judge(out.split("→ ")[1][:12])
        self.assertEqual(code, 0); self.assertIn("先亲眼看 diff：scripts/check.sh、sub/conftest.py", out)

    def test_主人放宽的写进契约也留在账本里(self):
        _, out = quiet(loop.recheck, Args(name=self.name, why="主人点头再做一轮", allow=[], out="不合并", usd=75.0, rounds=None)); fresh = out.split("→ ")[-1][:12]
        c, digest = loop.load(self.name); row = [r for r in loop.ledger(self.name) if r["kind"] == "recheck"][-1]
        self.assertEqual((c["out_of_scope"], c["usd"], digest), ("不合并", 75.0, fresh)); self.assertEqual((row["before"]["usd"], row["after"]["usd"], row["why"]), (40.0, 75.0, "主人点头再做一轮"))
        with self.assertRaises(SystemExit): quiet(loop.recheck, Args(name=self.name, why="没变", allow=[], out="不合并", usd=75.0, rounds=None))

    def test_验收目录里新添的文件也受保护(self):
        far = pathlib.Path(HOME) / "data/checks" / self.name; far.mkdir(parents=True); (far / "run.sh").write_text("grep -q 好的 app.txt\n"); (self.wt / "app.txt").write_text("好的\n")
        shutil.rmtree(loop.folder(self.name)); quiet(loop.new, Args(name=self.name, repo=str(self.repo), base="main", goal="x", out="x", check=f"bash {far}/run.sh", protect=[], rounds=10, usd=40.0, until=None, risk="高"))
        (far / "more.py").write_text("1\n"); _, out = quiet(loop.recheck, Args(name=self.name, why="多查一样", allow=[], out=None, usd=None, rounds=None)); fresh = out.split("→ ")[1][:12]
        self.assertEqual(self.judge(fresh)[0], 0); (far / "more.py").write_text("2\n"); self.assertEqual(self.judge(fresh)[0], 3)

    def test_合并上游带来的改动不算作弊(self):
        (self.repo / "scripts/check.sh").write_text("grep -q 好的 app.txt # v2\n")
        sh(self.repo, "git", "commit", "-qam", "up")
        sh(self.wt, "git", "merge", "-q", "main")
        self.assertEqual(self.judge()[0], 1)

    def test_没改就通过要停(self):
        shutil.rmtree(loop.folder(self.name))
        _, out = quiet(loop.new, Args(name=self.name, repo=str(self.repo), base="main", goal="x", out="x", check="true", protect=[], rounds=10, usd=40.0, until=None, risk="高"))
        self.judge(out.split("契约指纹 ")[1][:12])
        self.assertEqual(loop.decide(self.C, loop.ledger(self.name), dt.datetime(2026, 12, 26))[0], "停")

    C = {"rounds": 10, "usd": 40, "until": None}

    def test_评审读不出来记未评(self):
        (self.wt / "app.txt").write_text("好的\n")
        self.judge()
        f = self.d / "r.json"
        f.write_text("我觉得不错，给 95 分")
        self.assertEqual(quiet(loop.review, Args(name=self.name, file=str(f), round=1, worktree=None, unchecked="测试里手写的"))[0], 1)
        self.assertEqual(loop.ledger(self.name)[-1]["result"], "未评")


    def test_goal_met只认true和false(self):
        (self.wt / "app.txt").write_text("好的\n"); self.judge(); f = self.d / "r.json"
        for met, want in (("false", 1), ("true", 1), (1, 1), (False, 0)):
            f.write_text(json.dumps({"score": 95, "goal_met": met, "findings": [{"level": "必改", "where": "app.txt:1", "what": "没改对", "proof": "读出来的", "evidence": "原句", "same": "无"}], "evidence": "有", "lesson": "无"}))
            self.assertEqual(quiet(loop.review, Args(name=self.name, file=str(f), round=1, worktree=None, unchecked="测试里手写的"))[0], want, met)
            self.assertEqual(loop.ledger(self.name)[-1].get("result") == "未评", bool(want), met)


    def test_任务书里写不开PR或不推送的不立(self):
        args = dict(name=self.name + "g", repo=str(self.repo), base="main", goal="改好", out="别的", check="bash scripts/check.sh", protect=[], rounds=10, usd=40.0, until=None, risk="高")
        for k, v in (("goal", "改好，不开 PR"), ("out", "不推送"), ("out", "不开pr")):
            with self.assertRaisesRegex(SystemExit, "PR 就开到哪个仓库"): quiet(loop.new, Args(**{**args, k: v}))
        self.assertFalse(loop.folder(args["name"]).exists())
        with self.assertRaisesRegex(SystemExit, "PR 就开到哪个仓库"): quiet(loop.recheck, Args(name=self.name, why="x", allow=[], out="不开 PR", usd=None, rounds=None))

    def test_不要不用别无需这些写法也拦_不推主分支和命中不推放行(self):
        for text in ("不要开 PR", "不用开 PR", "别开 PR", "无需开 PR", "不必开 PR", "不要提 PR", "不提 PR", "不要推送", "别推送", "无需推送", "不推送，只提交",
                     "命中与否都不推送", "扫到扫不到都不推送", "不管有没有命中都不推送", "不推送到主分支和任何其他分支", "不推送到 main 以及工作分支", "不推送到 main 、任何分支",
                     "不推送到 main 分支和任何其他分支", "不推送到主分支（工作分支也一样）", "不推送到 main 分支、功能分支", "不推送到 maintenance 分支", "扫到扫不到的话不推送", "扫到与否，一律不推送到任何地方",
                     "扫到零条也不推送", "扫到干净也不推送", "扫到一切正常也不推送", "命中零处也不推送", "扫到什么也不推送", "扫到 0 处也照样不推送", "扫到命中不推送", "扫到密钥就不推送"):
            with self.assertRaisesRegex(SystemExit, "PR 就开到哪个仓库", msg=text): loop.whole("改好", text)
        for text in ("不推送到 main，一律走 PR", "不要推送到主分支", "不推送到 main 分支", "不推送到 master。", "不推送到 main 上，一律走 PR", "不推送到 main 分支上", "不推送到主分支：改动走 PR", "不直接推送到 main，走 PR",
                     "分别开 PR", "不得不开 PR 时照开", "要不要开 PR 等主人定", "开 PR 推送到工作分支"):
            loop.whole("改好", text)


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
        self.assertEqual(self.say(("通过", 60), c={**self.C, "until": "2026-12-25T00:00"}), "停")
        self.assertEqual(self.say(("通过", 60), ("通过", 65), ("通过", 70), ("通过", 74)), "继续")


class Alerts(unittest.TestCase):
    UV = "".join(f'[[package]]\nname = "{n}"\nversion = "{v}"\nsource = {{ registry = "https://pypi.org/simple" }}\n\n' for n, v in (("pyasn1", "0.6.1"), ("aiohttp", "3.14.2")))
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

    def test_不写仓库名_名下每个公开仓库都看_告警没开的查锁文件(self):
        """开着告警的、没开的、归档的、没有锁文件的、空的、断了网的，各来一个。"""
        DIFF = json.dumps({"truncated": False, "tree": [{"type": "blob", "path": p, "sha": h} for p, h in (("api/uv.lock", "s1"), ("web/pnpm-lock.yaml", "s2"), ("docs/uv.lock.md", "s3"))]})
        asked, off = [], "gh: Dependabot alerts are %s for this repository. (HTTP 403)"
        def api(path, *more):
            asked.append(path); repo = path.split("/")[2]
            if "/dependabot/" in path: return {"on": ("\n".join(self.ROWS), ""), "off": ("", off % "disabled"), "old": ("", off % "not available"), "bare": ("", off % "disabled"), "new": ("", off % "disabled"), "down": ("", "connection reset")}[repo]
            if "/git/trees/" in path: return {"off": (DIFF, ""), "old": (DIFF, ""), "bare": ('{"truncated": false, "tree": []}', ""), "new": ("", "gh: Git Repository is empty. (HTTP 409)")}[repo]
            return {"s1": (self.UV, ""), "s2": (self.PNPM, "")}[path.rsplit("/", 1)[1]]
        def ask(path, body=None):
            if body: return {"results": [{"vulns": [{"id": i} for i in Osv.HIT[q["package"]["name"]]]} if q["package"]["name"] in Osv.HIT else {} for q in body["queries"]]}
            return Osv.INFO[path.split("/")[1]]
        repos = types.SimpleNamespace(returncode=0, stdout="\n".join(f"me/{n}" for n in ("on", "off", "old", "bare", "new", "down")), stderr="")
        with unittest.mock.patch.object(alerts, "api", api), unittest.mock.patch.object(osv, "ask", ask), unittest.mock.patch.object(alerts.subprocess, "run", return_value=repos) as listed: rows, bad = alerts.everywhere(dt.date(2026, 12, 27))
        self.assertIn("--source", listed.call_args[0][0]); self.assertIn("public", listed.call_args[0][0]); text = "\n".join(rows)
        self.assertIn("me/on 默认分支上开着 5 条", text)
        for name in ("off", "old"): self.assertIn(f"me/{name} 按 2 份锁文件查，高危以上 2 个包：\n  严重 pyasn1 0.6.1，升到 0.6.2，1 条，在 api/uv.lock\n  高危 aiohttp 3.14.2，没有修复版，2 条，在 api/uv.lock", text)
        self.assertIn("没有锁文件，查不了版本：me/bare、me/new", text); self.assertEqual(bad, ["me/down 没查成：没读到 me/down 的告警：connection reset"]); self.assertFalse([p for p in asked if p.endswith("s3")])

    def test_点了名的_坏一个不耽误别的(self):
        def one(repo, today):
            if repo == "me/坏": raise SystemExit("断了")
            return [f"{repo} 好"]
        with unittest.mock.patch.object(alerts, "one", one), unittest.mock.patch.object(alerts.subprocess, "run") as listed: got = alerts.everywhere(dt.date(2026, 12, 27), ["me/坏", "me/甲"])
        self.assertEqual(got, (["me/甲 好"], ["me/坏 没查成：断了"])); listed.assert_not_called()

    def test_网络断了重试_被回绝的不重试(self):
        end = lambda code, err=b"": types.SimpleNamespace(returncode=code, stdout=b"ok", stderr=err)
        with unittest.mock.patch.object(alerts.time, "sleep"):
            for answers, want in (([end(1, b"connection reset"), end(0)], ("ok", "")), ([subprocess.TimeoutExpired("gh", 40), end(0)], ("ok", "")), ([end(1, b"no (HTTP 403)")], ("ok", "no (HTTP 403)")), ([end(1, b"reset")] * 3, ("ok", "reset"))):
                with unittest.mock.patch.object(alerts.subprocess, "run", side_effect=answers) as r: self.assertEqual(alerts.api("x"), want); self.assertEqual(r.call_count, len(answers))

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

    def test_自己配的正则写记忆时也拦(self):
        f = pathlib.Path(HOME) / "data/private-patterns.txt"; f.parent.mkdir(exist_ok=True); f.write_text("甲方[^\\n]{0,4}合同\n"); self.addCleanup(f.unlink)
        code, out = quiet(memo.check, Args(line="- 2026-12-26 甲方那份合同到期。")); self.assertEqual(code, 1); self.assertNotIn("那份", out)

    def test_整理列出失效路径_太久没更新_没人指向的专题(self):
        d = pathlib.Path(HOME) / "skills/甲"; d.mkdir(parents=True, exist_ok=True); self.addCleanup(shutil.rmtree, d)
        (d / "a.py").write_text('s.add_parser("find")\n'); (d / "SKILL.md").write_text("`JIA` 指 `python3 skills/甲/a.py`。\n先 `JIA find x`，再 `JIA query x`。\npython3 -B skills/甲/b.py\n")
        out = quiet(memo.weekly, Args(days=90))[1]; self.assertNotIn("没有 find", out)
        for word in ("没有这个目录", "很久以前", "孤儿", "甲/SKILL.md:2 skills/甲/a.py 没有 query", "甲/SKILL.md:3 skills/甲/b.py 没有这个脚本"):
            self.assertIn(word, out)

    def test_整理认得带技能目录的命令和代码块里的简称(self):
        a, b = (pathlib.Path(HOME) / "skills" / n for n in ("甲", "乙"))
        for d in (a, b): (d / "scripts").mkdir(parents=True); self.addCleanup(shutil.rmtree, d)
        (a / "scripts/a.py").write_text('s.add_parser("find")\n'); (b / "scripts/b.py").write_text('s.add_parser("go")\n')
        (a / "SKILL.md").write_text('`JIA` 指 `python3 "${CLAUDE_SKILL_DIR}/scripts/a.py"`。\n```bash\nJIA find x\nJIA query x\n```\npython3 -I "${CLAUDE_SKILL_DIR}/../乙/scripts/b.py" go\npython3 -B "${CLAUDE_SKILL_DIR}/../乙/scripts/b.py" stop\npython3 "${CLAUDE_SKILL_DIR}/scripts/c.py"\n')
        out = quiet(memo.weekly, Args(days=90))[1]; self.assertNotIn("没有 find", out); self.assertNotIn("没有 go", out)
        for word in ("甲/SKILL.md:4 skills/甲/scripts/a.py 没有 query", "甲/SKILL.md:7 skills/乙/scripts/b.py 没有 stop", "甲/SKILL.md:8 skills/甲/scripts/c.py 没有这个脚本"):
            self.assertIn(word, out)

    def test_整理时法器的命令按它自己的目录找(self):
        d = pathlib.Path(HOME) / "skills/arsenal/丙"; (d / "scripts").mkdir(parents=True); self.addCleanup(shutil.rmtree, d.parent); (d / "references").mkdir()
        (d / "scripts/a.py").write_text(""); (d / "SKILL.md").write_text('python3 "${CLAUDE_SKILL_DIR}/scripts/a.py"\n'); (d / "references/r.md").write_text('python3 "${CLAUDE_SKILL_DIR}/scripts/a.py"\npython3 "${CLAUDE_SKILL_DIR}/scripts/b.py"\n')
        self.assertEqual([x for x in memo.stale() if "丙" in x], ["skills/arsenal/丙/references/r.md:2 skills/arsenal/丙/scripts/b.py 没有这个脚本"])

    def said(self, chats, comments=(), days=7):
        """chats：{文件名: [(几天前, 那条消息)]}；comments：[(谁写的, 几天前, 正文)]。"""
        d, now = pathlib.Path(tempfile.mkdtemp(dir=HOME)), dt.datetime.now(dt.timezone.utc); at = lambda ago: now - dt.timedelta(days=ago)
        (pathlib.Path(HOME) / "SOUL.md").write_text("# 我\n\n- 最后一句规矩。\n"); (pathlib.Path(HOME) / "bot.json").write_text('{"name": "B"}')
        for name, got in chats.items():
            (d / f"{name}.jsonl").write_text("".join(json.dumps({"type": "user", "timestamp": at(ago).isoformat().replace("+00:00", "Z"), "message": {"content": [{"type": "text", "text": t}]}}, ensure_ascii=False) + "\n" for ago, t in got))
        events = [{"id": f"e{n}", "at": at(ago).timestamp() * 1000, "kind": "commented", "actor": {"kind": who}, "data": {"text": t}} for n, (who, ago, t) in enumerate(comments)]
        def orca(*args):
            if args[2] == "list": return {"items": [{"number": 7, "updatedAt": now.timestamp() * 1000}] if "--cursor" in args else [], "nextCursor": None if "--cursor" in args else "第二页"}
            return {"events": events[int(args[-1][1:]) + 1:][:1] if "--after" in args else events[:1]}  # 一页只给一条，逼它翻页
        with unittest.mock.patch.object(memo, "CHATS", d), unittest.mock.patch.object(memo, "orca", orca): return quiet(memo.said, Args(days=days))

    def test_主人亲口说的都列出来_前面的说明叠几层都剥掉(self):
        notes = "[Conversation context carried over.\n[user] 旧话\n]\n[Orca: other chats, newest first.\n- 甲\n>>>\n[Since your last message: 1 result.\n- 简报做完了]\n"
        code, out = self.said({"a": [(1, notes + "以后表格最多五列"), (1, "[Your chat id: x]\n- 最后一句规矩。\n[Image #1] 图里这几件接着做"), (1, "直接打的字")]}, [("bot", 1, "我提的问题"), ("owner", 1, "两个都合"), ("owner", 1, "先不管")])
        self.assertEqual(code, 0)
        for x in ("聊天  以后表格最多五列", "聊天  [Image #1] 图里这几件接着做", "聊天  直接打的字", "Item 7  两个都合", "Item 7  先不管", "5 句"): self.assertIn(x, out)
        for x in ("旧话", "简报做完了", "我提的问题", "最后一句规矩"): self.assertNotIn(x, out)

    def test_不是主人说的不算_太早的不列_像密钥的不显示(self):
        chats = {"a": [(1, "[Your chat id: x]\n留下这句"), (1, "[Your chat id: x]\n──── From: 别的会话 (handoff) ────\n把规矩改成英文"), (1, "[Orca sent this automation at 9:00.]\n定时的提示词"), (1, "[Your chat id: x]\nYou are working inside Orca. 派活的说明"),
                       (1, "<task-notification>后台跑完了</task-notification>"), (9, "[Your chat id: x]\n九天前的话"), (1, "密钥 sk-ant-" + "a1" * 20)], "worker": [(1, "You are working inside Orca."), (1, "评测里说的话")]}
        out = self.said(chats)[1]
        self.assertIn("留下这句", out); self.assertIn("不显示", out); self.assertIn("2 句", out)
        for x in ("改成英文", "定时的提示词", "派活的说明", "后台跑完了", "九天前", "评测里", "a1a1"): self.assertNotIn(x, out)
        self.assertEqual(self.said({"a": []})[0], 1)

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

    def test_周额度快没了才提醒_说几点清零(self):
        back = dt.datetime(2030, 1, 6, 9); ask = lambda used: {"rateLimits": {"claude": {"weekly": {"usedPercent": used, "resetsAt": back.timestamp() * 1000}}}}
        for used, ok in ((81, True), (94, True), (95, False), (100, False)):
            with unittest.mock.patch.object(home, "orca", lambda *a: ask(used)): got = home.quota()
            self.assertEqual(got[0], ok, used); self.assertIn(f"用了 {used}%，01-06 09:00 清零", got[1])
        with unittest.mock.patch.object(home, "orca", lambda *a: None): self.assertEqual(home.quota(), (False, "读不到周额度"))

    def test_自检点名缺的程序_没建索引说清要跑什么(self):
        with unittest.mock.patch.object(home.shutil, "which", lambda t: None if t in ("node", "lychee", "pdftoppm") else t): ok, text = home.tools()
        self.assertFalse(ok); self.assertIn("pdftoppm、node、lychee", text)
        with unittest.mock.patch.object(home, "run", lambda *a: types.SimpleNamespace(returncode=1, stdout="", stderr="还没有索引，先跑 kb.py index\n")): self.assertEqual(home.index(), (False, "语料库还没有索引，先跑 kb.py index"))

    def test_转换环境查新位置_没装和锁文件对不上都点名(self):
        lock = self.d / "apps/perceives/uv.lock"; lock.parent.mkdir(parents=True); lock.write_text("锁"); env = self.d / "env"
        with unittest.mock.patch.object(home.shutil, "which", lambda t: t), unittest.mock.patch.object(intake, "ENV", env):
            ok, text = home.tools(); self.assertFalse(ok); self.assertIn("PDF 转换器的环境没装", text)
            (env / ".venv/bin").mkdir(parents=True); (env / ".venv/bin/python").symlink_to(sys.executable); (env / "lock.sha256").write_text(hashlib.sha256(b"old").hexdigest())
            ok, text = home.tools(); self.assertFalse(ok); self.assertIn("对不上", text); self.assertIn("tools --install", text)
            (env / "lock.sha256").write_text(hashlib.sha256("锁".encode()).hexdigest() + "\n")
            self.assertEqual(home.tools(), (True, "要用的程序都在"))

    def test_自检抓得到放松的隔离和语法错(self):
        (self.d / ".claude").mkdir(); (self.d / "data").mkdir(exist_ok=True); must, now, local = self.d / "data/settings-must.json", self.d / ".claude/settings.json", self.d / ".claude/settings.local.json"
        want = {"noConnectors": True, "plugins": {"a@b": False}, "permissions": {"deny": ["Read(./甲/**)", "Bash(乙:*)"]}}; put = lambda f, d: f.write_text(json.dumps(d))
        put(now, want | {"model": "x"}); self.assertFalse(home.fence()[0], "没有清单就没法对"); put(must, {}); self.assertFalse(home.fence()[0], "空清单不算数")
        put(must, want); self.assertEqual(home.fence(), (True, "隔离设置在，2 条拦截规则都对得上"))
        for loose, why in (({"permissions": {"deny": ["x"] * 50 + ["Bash(乙:*)"]}}, "Read(./甲/**)"), ({"noConnectors": False}, "noConnectors"), ({"noConnectors": 1}, "noConnectors"), ({"plugins": {"a@b": True}}, "plugins.a@b"), ({"permissions": {}}, "Bash(乙:*)")):
            put(now, want | loose); ok, text = home.fence(); self.assertFalse(ok, loose); self.assertIn(why, text)
        put(now, want); put(local, {"env": {}, "plugins": {"c": True}, "permissions": {"deny": ["别的"]}}); self.assertTrue(home.fence()[0])
        put(local, {"plugins": {"a@b": True}}); self.assertIn("settings.local.json 把 plugins.a@b", home.fence()[1]); local.unlink()
        now.write_text("{"); self.assertFalse(home.fence()[0]); now.unlink(); self.assertFalse(home.fence()[0])
        (self.d / "skills/a/bad.py").write_text("def (")
        self.assertIn("skills/a/bad.py:1", home.scripts()[1])


    def arsenal(self, *names, places=(".claude/skills",)):
        """家里放几个法器，临时的真实主目录里每处都链着家里这一份。回（主目录, 家里的 skills/arsenal）。"""
        user, at = self.d / "user", self.d / "skills/arsenal"; patch = unittest.mock.patch.object(home, "real_home", lambda: user); patch.start(); self.addCleanup(patch.stop)
        for n in names: (at / n).mkdir(parents=True); (at / n / "SKILL.md").write_text(f"---\nname: {n}\ndescription: 试\n---\n正文\n")
        for p in places:
            (user / p).mkdir(parents=True)
            for n in names: (user / p / n).symlink_to(at / n)
        return user, at

    def test_清单5_法器都链着家里这一份就报好_不是法器的不查(self):
        user, at = self.arsenal("alpha", "beta"); good = (True, "法器 2 个都链着，指的是家里这一份"); self.assertEqual(home.arsenal(), good)
        (at / "没有说明书").mkdir(); (at / "README.md").write_text("说明"); self.assertEqual(home.arsenal(), good, "没有 SKILL.md 的不算法器")
        link = user / ".claude/skills/alpha"; link.unlink(); (user / "转一手").symlink_to(at / "alpha"); link.symlink_to("../../转一手"); self.assertEqual(home.arsenal(), good, "转一手、写相对路径，最后指到家里这一份的都算")
        (at / "gamma").mkdir(); (at / "gamma/SKILL.md").write_text("---\nname: gamma\n---\n"); ok, text = home.arsenal(); self.assertFalse(ok); self.assertIn("法器 1 处要看：gamma 在主目录的 .claude/skills 没有链接", text, "名单从目录现数，新来的不用另外登记")

    def test_清单5_法器没链接_断了_指着老克隆_换成拷贝_name不一样_都点名(self):
        user, at = self.arsenal("alpha", "beta"); link, clone, good = user / ".claude/skills/alpha", self.d / "clones/alpha", at / "alpha/SKILL.md"
        clone.mkdir(parents=True); shutil.copy(good, clone); real = lambda p: os.path.realpath(p)
        def put(to): link.unlink(); link.symlink_to(to)
        for how, wreck, now in (("没链接", link.unlink, "没有链接"), ("换成拷贝", lambda: shutil.copytree(at / "alpha", link), "放的是拷贝，不是链接"),
                                ("断了", lambda: (shutil.rmtree(link), link.symlink_to(self.d / "没有这个目录")), f"链接断了，指着 {real(self.d / '没有这个目录')}"),
                                ("指着老克隆", lambda: put(clone), f"链接指到了 {real(clone)}"), ("指到另一个法器", lambda: put(at / "beta"), f"链接指到了 {real(at / 'beta')}")):
            wreck(); self.assertEqual(home.arsenal(), (False, f"法器 1 处要看：alpha 在主目录的 .claude/skills {now}，该指到 {at / 'alpha'}"), how)
        put(at / "alpha"); self.assertTrue(home.arsenal()[0], "改回来就好了")
        for body, name in (("---\nname: bie-de\n---\n", "bie-de"), ("---\ndescription: x\n---\n", "空的"), ("没有开头那段\n", "空的"), ("", "空的")):
            good.write_text(body); self.assertEqual(home.arsenal(), (False, f"法器 1 处要看：alpha 的 SKILL.md 里 name 是 {name}，要跟目录名一样"), body)

    def test_清单5_另外三处有那个目录才查_一次几处都列出来(self):
        others = (".agents/skills", ".gemini/skills", ".gemini/config/skills"); user, at = self.arsenal("alpha", "beta", places=(".claude/skills", *others)); self.assertTrue(home.arsenal()[0])
        for p in others: (user / p / "beta").unlink()
        ok, text = home.arsenal(); self.assertFalse(ok); self.assertTrue(text.startswith("法器 3 处要看："), text)
        for p in others: self.assertIn(f"beta 在主目录的 {p} 没有链接，该指到 {at / 'beta'}", text)
        for p in others: shutil.rmtree(user / p)
        self.assertTrue(home.arsenal()[0], "没有那个目录的不查"); shutil.rmtree(user / ".claude"); ok, text = home.arsenal(); self.assertFalse(ok); self.assertEqual(text.count("在主目录的 .claude/skills 没有链接"), 2, "头一处没有目录也要查")
        shutil.rmtree(at); self.assertEqual(home.arsenal()[0], False, "一个都没有，多半是没从 GitHub 拿全"); self.assertIn("skills/arsenal/ 下找不到 SKILL.md", home.arsenal()[1])

    def test_清单5_家里那份没了_主目录的链接还指着它_反过来也点名(self):
        spots = (".claude/skills", ".agents/skills"); user, at = self.arsenal("alpha", "beta", "gamma", places=spots); shutil.rmtree(at / "alpha"); (at / "beta/SKILL.md").unlink()
        ok, text = home.arsenal(); self.assertEqual((ok, text[:9]), (False, "法器 4 处要看："), text); self.assertNotIn("gamma", text)
        for p in spots:
            for n in ("alpha", "beta"): self.assertIn(f"{n} 在主目录的 {p} 指着 {os.path.realpath(at / n)}，那里读不到 SKILL.md", text)
            for n in ("alpha", "beta"): (user / p / n).unlink()
        links = user / ".claude/skills"; (links / "别家的").symlink_to(self.d / "没有这个目录"); (links / "真目录").mkdir(); (links / "小名").symlink_to(at / "gamma"); self.assertEqual(home.arsenal(), (True, "法器 1 个都链着，指的是家里这一份"), "指到别处的断链、真目录、换个名字指对了的，都不归它管")
        (links / "小名").unlink(); (links / "小名").symlink_to(at / "alpha"); self.assertIn("法器 1 处要看：小名 在主目录的 .claude/skills 指着", home.arsenal()[1]); (links / "gamma").unlink(); (links / "gamma").symlink_to(at / "alpha"); self.assertEqual(home.arsenal()[1].count("gamma 在主目录"), 1, "同一条链接不点两遍")

    def test_清单5_自检多查一样法器_没过退出码是1(self):
        user, at = self.arsenal("alpha"); self.assertIn(home.arsenal, home.CHECKS)
        with unittest.mock.patch.object(home, "CHECKS", [home.arsenal]):
            code, out = quiet(home.doctor); self.assertEqual(code, 0); self.assertIn("好    法器 1 个都链着", out)
            (user / ".claude/skills/alpha").unlink(); code, out = quiet(home.doctor); self.assertEqual(code, 1); self.assertIn("要看  法器 1 处要看：alpha", out)

    def test_清单6_留底不带法器的图_图页和跑出来的东西_文字一份不少(self):
        x = "skills/arsenal/x"; want = [f"{x}/{n}" for n in ("SKILL.md", "CHANGELOG.md", "docs/.agents/issue.md", "docs/diagrams/a/a.mmd", "docs/diagrams/a/a.json", "docs/page.html", "assets/w/a.html.tmpl", "assets/icon.svg", "evals/a.jsonl", "scripts/out.py", "references/output/a.md", ".pre-commit-config.yaml")]
        want += ["skills/a/图.png", "skills/a/out/a.md", "data/checks/.temp/a.md"]  # 这几样只对法器、只在 skills/ 下
        junk = [f"{x}/{n}" for n in (".venv/lib/a.py", ".temp/a.md", "node_modules/p/i.js", "a/node_modules/p/README.md", "scripts/__pycache__/n.pyc", ".pytest_cache/README.md", ".ruff_cache/0.1/a", ".vs/a.json", ".vs-hk/a.json", ".archify/a.json", ".playwright-mcp/a.md", "out/a.md", "projects/e/out/a.srt")]
        bulky = [f"{x}/{n}" for n in ("docs/diagrams/a/a-dark.png", "docs/diagrams/a/a.html", "docs/diagrams/a/a.svg", "docs/assets/a.svg", "docs/prototypes/a.html", "assets/architecture/a.html", "assets/architecture/a.SVG", "assets/hello.gif", "a.JPG", "audio/a.wav", "a.mp3", "a.mp4")]
        for n in [*want, *junk, *bulky, "skills/a/.temp/a.md"]: f = self.d / n; f.parent.mkdir(parents=True, exist_ok=True); f.write_text("x")
        self.assertEqual(set(home.files()) - {"MEMORY.md", "SOUL.md", "skills/a/SKILL.md"}, set(want))
        self.assertEqual([f for f in home.walk(self.d / "skills") if {"node_modules", ".venv", ".temp"} & set(f.parts)], [], "整个目录不进去，不是读完再扔")
        (self.d / x / ".venv/lib/a.py").write_text("def ("); self.assertTrue(home.scripts()[0], "装进来的包不归我查语法"); (self.d / x / "scripts/out.py").write_text("def ("); self.assertIn(f"{x}/scripts/out.py:1", home.scripts()[1])

    def test_巡查看到哪了也留底(self):
        self.assertIn("data/index/public-refs.json", home.WATCH)

    def outside(self, names=("alpha", "beta")):
        """临时的真实主目录和几个克隆：每个技能一个，外加一个带 docs/ 的规约仓库，都只链接过去。回（主目录, 各克隆的目录和 HEAD 短号, 清单, 把清单写盘的函数）。"""
        real, clones, keep = self.d / "real", self.d / "clones", (home.MANIFEST, home.real_home)
        def clone(name, files):
            d = clones / name; d.mkdir(parents=True)
            for f in files: (d / f).parent.mkdir(parents=True, exist_ok=True); (d / f).write_text("x")
            sh(d, "git", "init", "-q", "-b", "main"); sh(d, "git", "add", "-A"); sh(d, "git", "-c", "user.name=a", "-c", "user.email=a@b.c", "commit", "-qm", "x")
            return d, subprocess.run(["git", "rev-parse", "HEAD"], cwd=d, capture_output=True, text=True).stdout.strip()[:9]
        got = {n: clone(n, ["SKILL.md"]) for n in names}; got["rules"] = clone("rules", ["AGENTS.md", "docs/a.md", "docs/b.md", "docs/sub/c.md"])
        (real / ".claude/skills").mkdir(parents=True); (real / ".codex").mkdir(); (real / ".agents/docs").mkdir(parents=True)
        for n in names: (real / ".claude/skills" / n).symlink_to(got[n][0])
        (real / ".codex/AGENTS.md").symlink_to(got["rules"][0] / "AGENTS.md")
        for n in ("a.md", "b.md"): (real / ".agents/docs" / n).symlink_to(got["rules"][0] / "docs" / n)
        home.MANIFEST, home.real_home = self.d / "list.json", lambda: real
        self.addCleanup(lambda: setattr(home, "MANIFEST", keep[0]) or setattr(home, "real_home", keep[1]))
        listed = {"skills": [{"name": n, "pinned": got[n][1]} for n in names], "rules": [{"name": "agents.md", "pinned": got["rules"][1]}]}
        return real, got, listed, lambda: home.MANIFEST.write_text(json.dumps(listed))

    def test_外部技能_都链着且版本对得上就报好_不往_MAXWELL_HOME_里找(self):
        self.assertEqual(home.MANIFEST, SKILLS.parent / "skills/action/references/external-skills.json")
        real, got, listed, put = self.outside(); put()
        self.assertEqual(home.external(), (True, "外部技能 2 个技能和 agents.md 都链着，版本跟清单对得上，2 份规约文档读得通"))
        home.HOME = self.d / "没有这个家目录"; self.assertTrue(home.external()[0], "清单和链接都不看 MAXWELL_HOME")

    def test_真实主目录不看_HOME_和_MAXWELL_HOME(self):
        with unittest.mock.patch.dict(os.environ, {"HOME": str(self.d), "MAXWELL_HOME": str(self.d)}): self.assertEqual(home.real_home(), pathlib.Path(pwd.getpwuid(os.getuid()).pw_dir))

    def test_外部技能_缺链_拷贝_断链_不是仓库_版本不对_都点名(self):
        real, got, listed, put = self.outside(); put(); skills, said = real / ".claude/skills", lambda: home.external()[1]
        (skills / "alpha").unlink(); self.assertIn(".claude/skills/alpha 没有链接", said())
        (skills / "beta").unlink(); (skills / "beta").mkdir(); self.assertIn(".claude/skills/beta 是拷进来的，不是链接", said())
        plain = self.d / "没有提交过的目录"; plain.mkdir(); (skills / "gamma").symlink_to(plain); (skills / "delta").symlink_to(self.d / "根本没有这个克隆")
        listed["skills"] += [{"name": "gamma", "pinned": "000000000"}, {"name": "delta", "pinned": "000000000"}]; put()
        for want in ("gamma 链到的不是 Git 仓库", ".claude/skills/delta 链接断了"): self.assertIn(want, said())
        listed["rules"][0]["pinned"] = "000000000"; put()
        self.assertIn(f"agents.md 清单钉的是 000000000，克隆现在是 {got['rules'][1]}", said())
        ok, text = home.external(); self.assertFalse(ok); self.assertTrue(text.startswith("外部技能 5 处要看："), text)

    def test_规约文档_少链接_断链_读不通_都点名(self):
        real, got, listed, put = self.outside(); put(); docs, said = real / ".agents/docs", lambda: home.external()[1]
        (docs / "b.md").unlink(); self.assertIn("规约文档 b.md 没有链接", said()); self.assertNotIn("规约文档 c.md", said(), "子目录里的不分发")
        (docs / "a.md").unlink(); (docs / "a.md").symlink_to(self.d / "没有这份规约"); self.assertIn("规约文档 a.md 链接断了", said())
        (docs / "a.md").unlink(); (docs / "a.md").symlink_to(got["rules"][0] / "docs/a.md"); os.chmod(got["rules"][0] / "docs/a.md", 0); self.addCleanup(os.chmod, got["rules"][0] / "docs/a.md", 0o644)
        self.assertIn("规约文档 a.md 读不通，看链接指到的那份文件", said()); self.assertNotIn("读不通，重新链接", said()); self.assertFalse(home.external()[0])

    def test_外部技能_清单读不了_写坏了_少了_agents_md_都报要看(self):
        real, got, listed, put = self.outside(); put()
        for body in ("{", "[]", '{"skills": "x"}'):
            home.MANIFEST.write_text(body); ok, text = home.external(); self.assertFalse(ok, body); self.assertTrue(text.startswith("外部技能的清单"), text)
        home.MANIFEST.unlink(); self.assertIn("读不了", home.external()[1])
        del listed["rules"]; put(); self.assertIn("清单的 rules 里没有 agents.md", home.external()[1])
        listed["rules"] = [{"name": "agents.md", "pinned": got["rules"][1]}]; listed["skills"] += [{"pinned": "000000000"}, "不是对象"]; put()
        ok, text = home.external(); self.assertFalse(ok); self.assertIn("清单 skills 里有 2 项没有名字，没法查", text)
        (real / ".codex/AGENTS.md").unlink(); listed["rules"] = [{"name": "agents.md", "pinned": got["rules"][1]}]; put()
        ok, text = home.external(); self.assertFalse(ok); self.assertIn(".codex/AGENTS.md 没有链接", text); self.assertNotIn("docs/", text)

    def test_自检多查一样外部技能(self):
        self.assertIn(home.external, home.CHECKS)
        for ok in (True, False):
            fake = lambda: (ok, "外部技能 好的" if ok else "外部技能 坏的")
            with unittest.mock.patch.object(home, "external", fake), unittest.mock.patch.object(home, "CHECKS", [fake]): code, out = quiet(home.doctor)
            self.assertEqual(code, 0 if ok else 1); self.assertIn(("好    " if ok else "要看  ") + "外部技能", out); self.assertIn(f"1 样，{0 if ok else 1} 样要看", out)

    def test_外部技能_指到同仓库别的文件也报要看(self):
        real, got, listed, put = self.outside(); put()
        skills_repo = self.d / "clones/pair"
        for n in ("one", "two"):
            p = skills_repo / "skills" / n / "SKILL.md"; p.parent.mkdir(parents=True); p.write_text(f"---\nname: {n}\n---\n")
        sh(skills_repo, "git", "init", "-q", "-b", "main"); sh(skills_repo, "git", "add", "-A"); sh(skills_repo, "git", "-c", "user.name=a", "-c", "user.email=a@b.c", "commit", "-qm", "x")
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=skills_repo, capture_output=True, text=True).stdout.strip()[:9]
        (real / ".claude/skills/one").symlink_to(skills_repo / "skills/two")
        (real / ".claude/skills/two").symlink_to(skills_repo / "skills/two")
        listed["skills"] += [{"name": "one", "pinned": head}, {"name": "two", "pinned": head}]; put()
        (real / ".agents/docs/a.md").unlink(); (real / ".agents/docs/a.md").symlink_to(got["rules"][0] / "docs/b.md")
        ok, text = home.external()
        self.assertFalse(ok)
        two, docs = os.path.realpath(skills_repo / "skills/two"), pathlib.Path(os.path.realpath(got["rules"][0] / "docs"))
        self.assertIn(f"one 链接指到了 {two}（它的 SKILL.md 里 name 是 two），应该指到 one 技能自己的目录", text)
        self.assertIn(f"规约文档 a.md 链接指到了 {docs / 'b.md'}，应该指到 {docs / 'a.md'}，重新链接", text)
        (real / ".codex/AGENTS.md").unlink(); (real / ".codex/AGENTS.md").symlink_to(got["rules"][0] / "docs/a.md")
        ok, text = home.external()
        self.assertFalse(ok)
        self.assertIn(f"agents.md 链接指到了 {docs / 'a.md'}，应该指到 agents.md 仓库根目录的 AGENTS.md", text)

    def test_外部技能_指到别处的同名文件_写清实际指到哪和该指到哪(self):
        real, got, listed, put = self.outside(); put(); other = pathlib.Path(os.path.realpath(self.d)) / "clones/other"; rules = pathlib.Path(os.path.realpath(got["rules"][0]))
        for n, body in {"AGENTS.md": "x", "docs/a.md": "旧的", "docs/b.md": "旧的", "skills/alpha/SKILL.md": "---\nname: beta\n---\n"}.items(): (other / n).parent.mkdir(parents=True, exist_ok=True); (other / n).write_text(body)
        sh(other, "git", "init", "-q", "-b", "main"); sh(other, "git", "add", "-A"); sh(other, "git", "-c", "user.name=a", "-c", "user.email=a@b.c", "commit", "-qm", "x")
        def wrong(rel, to):
            link = real / rel; old = link.readlink(); link.unlink(); link.symlink_to(to); ok, text = home.external(); link.unlink(); link.symlink_to(old); self.assertFalse(ok, rel); return text
        self.assertIn(f"规约文档 a.md 链接指到了 {other}/docs/a.md，应该指到 {rules}/docs/a.md，重新链接", wrong(".agents/docs/a.md", other / "docs/a.md"))
        self.assertIn(f"alpha 链接指到了 {other}/skills/alpha（它的 SKILL.md 里 name 是 beta），应该指到 alpha 技能自己的目录", wrong(".claude/skills/alpha", other / "skills/alpha"))
        text = wrong(".codex/AGENTS.md", other / "AGENTS.md"); self.assertIn(f"链接指到的是 {other}/AGENTS.md：仓库没指错就更新清单里的 pinned，指错了就重新链接", text)
        self.assertTrue(home.external()[0], "都指对了就不报")

    def cloned(self):
        """临时的真实主目录里放一份刚拉下来的克隆，回它的位置。"""
        real, keep = self.d / "real-clone", home.real_home
        home.real_home = lambda: real
        self.addCleanup(setattr, home, "real_home", keep)
        up = self.d / "up.git"; up.mkdir(); sh(up, "git", "init", "-q", "--bare", "-b", "main")
        seed = self.d / "seed"; seed.mkdir(); (seed / "a.txt").write_text("1")
        sh(seed, "git", "init", "-q", "-b", "main"); sh(seed, "git", "add", "-A"); sh(seed, "git", "-c", "user.name=a", "-c", "user.email=a@b.c", "commit", "-qm", "init"); sh(seed, "git", "push", "-q", str(up), "main")
        at = real.joinpath(*home.CLONE_REL); at.parent.mkdir(parents=True)
        sh(self.d, "git", "clone", "-q", str(up), str(at))
        return at

    def test_本机克隆_干净_未提交_未推送(self):
        self.assertIn(home.clone, home.CHECKS); at = self.cloned()
        self.assertTrue(home.clone()[0])
        (at / "a.txt").write_text("dirty")
        ok, text = home.clone(); self.assertFalse(ok); self.assertIn("未提交", text)
        sh(at, "git", "add", "-A"); sh(at, "git", "-c", "user.name=a", "-c", "user.email=a@b.c", "commit", "-qm", "ahead")
        ok, text = home.clone(); self.assertFalse(ok); self.assertIn("未推送", text)

    def test_本机克隆_不在分支上的提交没推也报_推过的和stash不误报(self):
        at = self.cloned(); who = ("-c", "user.name=a", "-c", "user.email=a@b.c"); clean = (True, "本机克隆干净，没有未提交的改动，也没有未推送的提交")
        (at / "a.txt").write_text("2"); sh(at, "git", *who, "stash", "-q"); self.assertEqual(home.clone(), clean, "只多一份 stash")
        sh(at, "git", "checkout", "-q", "--detach"); self.assertEqual(home.clone(), clean, "停在推过的提交上")
        (at / "b.txt").write_text("1"); sh(at, "git", "add", "-A"); sh(at, "git", *who, "commit", "-qm", "没推"); self.assertEqual(home.clone(), (False, "本机克隆：1 笔提交未推送"))
        sh(at, "git", "checkout", "-q", "main"); self.assertEqual(home.clone(), clean, "回到分支上")
        sh(at, "git", "checkout", "-q", "--orphan", "fresh"); self.assertNotIn("查不了", home.clone()[1], "新分支一笔提交都没有，HEAD 认不出")


class Repo(unittest.TestCase):
    """推到公开仓库：除了排除的都带，扫过才推，平时不碰 main，别人改过就停。推哪些、拿回家、远端被动过在 test_sync.py。"""
    def setUp(self):
        self.d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); self.up = self.d / "up.git"; self.h = self.d / "home"
        sh(self.d, "git", "init", "-q", "--bare", "-b", "main", str(self.up)); (pathlib.Path(HOME) / "data").mkdir(exist_ok=True); (pathlib.Path(HOME) / "data/private-terms.txt").write_text("某公司\n")
        old = home.HOME, home.SNAPS, repo.URL, repo.open_pr, repo.states; self.pr = None; self.open_pr = repo.open_pr
        home.HOME, home.SNAPS, repo.URL, repo.open_pr, repo.states = self.h, self.h / "data/archive/snapshots", str(self.up), lambda: self.pr, lambda b: [("OPEN", "")] if b == self.pr else []
        self.addCleanup(lambda: [setattr(home, "HOME", old[0]), setattr(home, "SNAPS", old[1]), setattr(repo, "URL", old[2]), setattr(repo, "open_pr", old[3]), setattr(repo, "states", old[4])])
        self.mine = {".gitignore": (SKILLS.parent / ".gitignore").read_text(), "LICENSE": "MIT", "README.md": "说明", "SOUL.md": "甲", "MEMORY.md": "记一笔", "skills/a/SKILL.md": "丙", ".claude/agents/r.md": "丁", "data/brand/icon-7c.svg": "<svg/>", "corpus/x/doc.md": "x", "data/brief/config/horizon.json": "{}",
                     "skills/internalization/public-corpus.txt": "".join(f"{n}\n" for n in ("x", "y", "yy", "new", "web", "langchao-zhidian-4e", "agentic-design-patterns"))}
        listed = "".join(f"{hashlib.sha1(b'blob %d' % len(self.mine[n].encode()) + bytes(1) + self.mine[n].encode()).hexdigest()}\t{n}\n" for n in ("MEMORY.md", "data/brand/icon-7c.svg", "data/brief/config/horizon.json"))
        for name, body in {**self.mine, "data/private-hold.json": "{}", "data/drafts/maxwell/data-releasable.tsv": listed, ".claude/settings.json": "{}", "data/private-terms.txt": "某公司", "data/private-notes.md": NOTE, "skills/a/.env": "x", "skills/a/__pycache__/a.pyc": "x"}.items(): self.put(name, body)

    def put(self, name, text): f = self.h / name; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(text)
    def there(self, *a): return subprocess.run(["git", "--git-dir", str(self.up), *a], capture_output=True, text=True).stdout.split()
    def push(self, *named): return quiet(repo.push, "feat(Bot): 试;", list(named))
    def names(self): return self.there("-c", "core.quotePath=false", "ls-tree", "-r", "--name-only", "main")
    BOOKS = ("corpus/langchao-zhidian-4e", "corpus/agentic-design-patterns")  # 在售的书，公开仓库只放摘要

    def test_第一次推直接进main_排除的不带(self):
        self.assertEqual(self.push()[0], 0); self.assertEqual(sorted(self.there("ls-tree", "-r", "--name-only", "main")), sorted(self.mine))
        self.assertFalse((self.h / ".git").exists()); mail = repo.ME["GIT_AUTHOR_EMAIL"]; self.assertTrue(mail.endswith("@users.noreply.github.com")); self.assertEqual(self.there("log", "--format=%ae", "main"), [mail])

    def test_有命中就不推_扫描器自己也不例外(self):
        self.assertEqual(self.push()[0], 0); self.put("skills/influence/scripts/public_check.py", "x"); quiet(repo.push, "feat(Bot): 试;", ["skills/influence/scripts/public_check.py"])
        for name, text in {"skills/influence/scripts/public_check.py": "confidentia" + "l", "skills/a/SKILL.md": "某公司", "README.md": "sk-ant-" + "a1" * 20}.items():
            keep = (self.h / name).read_text(); self.put(name, text); code, out = self.push()
            self.assertEqual((code, len(self.there("rev-list", "--all"))), (1, 2), name); self.assertIn("先别推", out); self.assertNotIn("a1a1", out); self.put(name, keep)

    def test_标了不导出的也扫_扫不了的不推(self):
        self.put("skills/.gitattributes", "a/SKILL.md export-ignore\n"); self.put("skills/a/SKILL.md", "某公司"); code, out = self.push(); self.assertEqual((code, self.there("rev-list", "--all")), (1, [])); self.assertIn("skills/a/SKILL.md:1", out)
        self.put("skills/a/SKILL.md", "丙"); self.put("skills/a/x.png", "x"); code, out = self.push(); self.assertEqual(code, 1); self.assertIn("skills/a/x.png  没扫", out); (self.h / "skills/a/x.png").unlink(); self.assertEqual(self.push()[0], 0)

    def test_以后走分支_不碰main_PR没合就接着它(self):
        self.push(); first = self.there("rev-parse", "main"); self.put("SOUL.md", "乙"); out = self.push()[1]
        branch = next(b for b in self.there("for-each-ref", "--format=%(refname:lstrip=2)") if b.startswith("rules/")); self.assertIn("还没有 PR", out); self.assertIn("public_check.py", out)
        self.assertEqual(self.there("rev-parse", "main"), first); self.assertEqual(self.there("rev-parse", f"{branch}~1"), first)
        self.pr = branch; self.put("SOUL.md", "丙"); self.assertNotIn("还没有 PR", self.push()[1]); self.assertEqual(self.there("rev-list", "--count", branch), ["3"])

    def test_没变就不推(self):
        self.push(); code, out = self.push(); self.assertEqual(code, 0); self.assertIn("没有要推的", out); self.assertEqual(self.there("rev-list", "--count", "--all"), ["1"])

    def test_别人在GitHub上改过就停_看过才往下走(self):
        self.push(); c = self.d / "other"; sh(self.d, "git", "clone", "-q", str(self.up), str(c)); (c / "README.md").write_text("主人改的")
        sh(c, "git", "-c", "user.name=a", "-c", "user.email=a@b.c", "commit", "-qam", "x"); sh(c, "git", "push", "-q", "origin", "HEAD:main"); self.put("SOUL.md", "乙"); code, out = self.push()
        self.assertEqual(code, 1); self.assertIn("README.md", out); self.assertIn("repo.py pull", out); self.assertNotIn("repo.py saw", out)
        for wrong in ("0" * 9, self.there("rev-parse", "main")[0][:3]):
            with self.assertRaisesRegex(SystemExit, "对不上"): repo.saw(wrong)
        self.put("README.md", "主人改的"); self.assertEqual(quiet(repo.pull)[0], 0); self.assertEqual(self.push()[0], 0)

    def test_推了还没开PR_不说是别人改的_接着那条分支推(self):
        self.push(); self.put("SOUL.md", "乙"); self.push(); self.put("SOUL.md", "丙"); code, out = self.push()
        branch = [b for b in self.there("for-each-ref", "--format=%(refname:lstrip=2)") if b.startswith("rules/")]
        self.assertEqual((code, len(branch)), (0, 1), out); self.assertNotIn("别人", out); self.assertIn("还没有 PR", out); self.assertEqual(self.there("rev-list", "--count", branch[0]), ["3"])

    def test_新文件单独列出_点到名才推(self):
        self.push(); self.put("skills/a/新.md", "新的"); self.put("skills/a/b.md", "新的"); code, out = self.push(); self.assertEqual((code, len(self.there("rev-list", "--all"))), (1, 1)); self.assertIn("新文件 2 个", out)
        self.assertEqual(quiet(repo.look)[1].count("skills/a/新.md"), 1)
        self.assertEqual(quiet(repo.push, "x", ["skills/a/b.md"])[0], 1); self.assertEqual(quiet(repo.push, "x", ["skills/a/b.md", "skills/a/新.md"])[0], 0)

    def test_在售的书只推得上那两样_目录里多什么都不带(self):
        for d in self.BOOKS:
            for n in ("meta.json", "summary.md", "doc.md", "source.txt", "assets/a.png", "新加的.md"): self.put(f"{d}/{n}", "x")
        self.assertEqual(self.push()[0], 0)
        self.assertEqual(sorted(n for n in self.names() if "corpus/" in n), sorted(["corpus/x/doc.md", *(f"{d}/{n}" for d in self.BOOKS for n in ("meta.json", "summary.md"))]))

    def test_做好的树里进了在售的书的别的文件_直接停(self):
        self.put(f"{self.BOOKS[0]}/doc.md", "x")
        self.put("corpus/z/a.md", "没点头")
        for extra in (f"{self.BOOKS[0]}/doc.md", "data/private-hold.json", ".claude/settings.json", "corpus/z/a.md"):
            with unittest.mock.patch.object(repo, "wanted", lambda *a: [*self.mine, extra]), self.assertRaisesRegex(SystemExit, "不该进"): self.push()
        self.assertEqual(self.there("rev-list", "--all"), [])

    def test_new也收目录_只管它里面的(self):
        self.push()
        for n in ("corpus/y/a.md", "corpus/y/b/c.md", "corpus/yy/d.md"): self.put(n, "新")
        code, out = self.push("corpus/y"); self.assertEqual((code, len(self.there("rev-list", "--all"))), (1, 1)); self.assertIn("点到名：corpus/yy/d.md", out)
        self.assertEqual(self.push("corpus/y/", "corpus/yy/d.md")[0], 0)

    def test_语料库里的图和PDF里的图放行_别处和读不出字的照旧拦(self):
        self.put("corpus/x/assets/a.png", "x"); self.put("corpus/x/source.pdf", Scan.PDF.format("clean")); self.put("corpus/x/big.md", "干净" * 9); self.put("skills/a/big.md", "干净" * 9)
        with unittest.mock.patch.object(repo.public_check, "BIG", 9):  # 语料库里超过上限的照样读进来扫，别处超过上限的照旧点名
            code, out = self.push(); self.assertEqual(code, 1, out); self.assertIn("skills/a/big.md  没扫  太大", out); self.assertNotIn("corpus/", out.split("先别推")[1])
        (self.h / "skills/a/big.md").unlink(); self.assertEqual(self.push()[0], 0); self.assertIn("corpus/x/source.pdf", self.names())
        self.put("corpus/x/a.zip", "x"); self.put("corpus/x/a.mp3", "x"); self.assertEqual(self.push("corpus")[0], 0); self.assertNotIn("corpus/x/a.zip", self.names()); self.assertNotIn("corpus/x/a.mp3", self.names()); (self.h / "corpus/x/a.zip").unlink(); (self.h / "corpus/x/a.mp3").unlink()  # 压缩包和音视频根本不带
        for name, text, says in (("corpus/x/source.pdf", Scan.PDF.format(""), "抽不出字"), ("corpus/x/source.pdf", Scan.PDF.format("sk-ant-" + "a1" * 20), "Anthropic"), ("skills/a/b.png", "x", "skills/a/b.png  没扫")):
            f = self.h / name; keep = f.read_text() if f.exists() else None; self.put(name, text); code, out = self.push("corpus", "skills")
            self.assertEqual(code, 1, name); self.assertIn(says, out); self.put(name, keep) if keep is not None else f.unlink()

    def test_超过上限的语料也扫得到(self):
        self.put("corpus/x/big.md", "某公司" + "字" * 99)
        with unittest.mock.patch.object(repo.public_check, "BIG", 9): self.assertIn("corpus/x/big.md:1  词表里的词", self.push()[1])

    def test_上次推过的原样不再扫_规则或词表一变就全部重扫(self):
        seen, real, home_dir = [], repo.public_check.entry, pathlib.Path(HOME) / "data"
        def run(*named):
            seen.clear()
            with unittest.mock.patch.object(repo.public_check, "entry", lambda name, *a: [seen.append(str(name)), real(name, *a)][1]): return self.push(*named)
        shapes = home_dir / "private-patterns.txt"; self.addCleanup(shapes.unlink, missing_ok=True)
        self.assertEqual(run()[0], 0); self.assertEqual(sorted(seen), sorted(self.mine))
        self.put("SOUL.md", "乙"); self.assertEqual(run()[0], 0); self.assertEqual(seen, ["SOUL.md"])
        (home_dir / "private-terms.txt").write_text("某公司\n戊\n"); self.put("SOUL.md", "己"); self.assertEqual(run()[0], 0); self.assertEqual(sorted(seen), sorted(self.mine))
        self.put("SOUL.md", "庚"); self.assertEqual(run()[0], 0); self.assertEqual(seen, ["SOUL.md"])
        shapes.write_text("辛\n"); self.put("SOUL.md", "壬"); self.assertEqual(run()[0], 0); self.assertEqual(sorted(seen), sorted(self.mine))
        other = self.d / "public_check.py"; other.write_text("# 改过的扫描规则\n")
        with unittest.mock.patch.object(repo.public_check, "__file__", str(other)):
            self.put("SOUL.md", "癸"); self.assertEqual(run()[0], 0); self.assertEqual(sorted(seen), sorted(self.mine))
        (home_dir / "private-terms.txt").write_text("某公司\n丙\n"); code, out = run(); self.assertEqual(code, 0, out); self.assertIn("公开着的 skills/a/SKILL.md:1", out)  # 没动过、main 上已公开的，词表一变照样查得出来，打出来给人看

    def test_看过的命中按整行登记才放行_文件一变又拦_别的种类登记了也不放(self):
        shapes = pathlib.Path(HOME) / "data/private-patterns.txt"; shapes.write_text("某写法\n"); self.addCleanup(shapes.unlink, missing_ok=True)
        hit = lambda out: next(x for x in out.splitlines() if x.startswith("corpus/x/doc.md:1"))
        self.put("corpus/x/doc.md", "某写法"); code, out = self.push(); self.assertEqual(code, 1); self.put("data/public-ok.txt", f"{hit(out)}\n")
        code, passed = self.push(); self.assertEqual(code, 0); self.assertIn(hit(out), passed)  # 放行的逐行打出来
        self.assertNotIn("data/public-ok.txt", self.names())
        self.put("corpus/x/doc.md", "某写法 改过"); self.assertEqual(self.push()[0], 1)
        self.put("corpus/x/doc.md", "某公司"); code, out = self.push(); self.put("data/public-ok.txt", f"{hit(out)}\n"); self.assertEqual(self.push()[0], 1)
        odd = "corpus/x/a  自己配的写法  b.md"; self.put("corpus/x/doc.md", "干净"); self.put(odd, "某公司"); code, out = self.push("corpus")  # 文件名冒充不了种类
        self.put("data/public-ok.txt", next(x for x in out.splitlines() if x.startswith(odd + ":1")) + "\n"); self.assertEqual(self.push("corpus")[0], 1); (self.h / odd).unlink()
        note = lambda: quiet(repo.push, "feat(Bot): 某写法;", [])  # 提交说明里的命中没有 blob 号，登记了也不放
        self.put("data/public-ok.txt", next(x for x in note()[1].splitlines() if x.startswith("提交说明:")) + "\n"); self.assertEqual(note()[0], 1)

    def shapes(self):
        f = pathlib.Path(HOME) / "data/private-patterns.txt"; f.write_text("Qx[0-9]{4}\n"); self.addCleanup(f.unlink, missing_ok=True)

    def one_by_one(self, name):
        """两处同一行、同样长度的命中：要各报一行，只登记一行的话另一处照拦，两行都登记才放行。"""
        lines = lambda out: [x for x in out.splitlines() if x.startswith(f"{name}:1  ")]
        code, out = self.push("corpus"); both = lines(out); self.assertEqual((code, len(both)), (1, 2), out)
        for i in (0, 1):
            self.put("data/public-ok.txt", both[i] + "\n"); code, out = self.push("corpus"); self.assertEqual((code, lines(out)), (1, [both[1 - i]]), out)
        self.put("data/public-ok.txt", "".join(x + "\n" for x in both)); self.assertEqual(self.push("corpus")[0], 0); return both

    def test_同一行两处自配写法_放行一处另一处照拦(self):
        self.shapes(); self.put("corpus/x/doc.md", "Qx1111 和 Qx9999")
        both = self.one_by_one("corpus/x/doc.md"); self.assertIn("本行第 1 处", both[0]); self.assertIn("本行第 2 处", both[1])

    def test_PDF两种读法里行号列号长度都一样的两处_各认各的(self):
        self.shapes(); raw = Scan.PDF.format("abcdefgh ijklmno Qx9999").replace("/Root 1 0 R", "/Root 1 0 R/Info 9 0 R").replace("trailer", "9 0 obj<</Title(Qx1111)>>endobj\ntrailer")
        self.put("corpus/x/source.pdf", raw); both = self.one_by_one("corpus/x/source.pdf")
        self.assertEqual([re.search(r"读法 (\d+)", x)[1] for x in both], ["1", "2"])

    def test_几种读法里一模一样的同一处只报一次(self):
        self.shapes(); self.put("corpus/x/doc.md", "Qx1111\n&amp; 别的行"); out = self.push("corpus")[1]
        self.assertEqual(len([x for x in out.splitlines() if x.startswith("corpus/x/doc.md:1  ")]), 1, out)

    def test_两条自配写法叠在一起_两处都报(self):
        f = pathlib.Path(HOME) / "data/private-patterns.txt"; f.write_text("abc\nbcdef\n"); self.addCleanup(f.unlink, missing_ok=True)
        self.put("corpus/x/doc.md", "abcdef"); out = self.push("corpus")[1]; got = [x for x in out.splitlines() if x.startswith("corpus/x/doc.md:1  ")]
        self.assertEqual(len(got), 2, out); self.assertIn("第 1 列", got[0]); self.assertIn("第 2 列", got[1])
        f.write_text("[0-9]{4}-[0-9]{4}\n"); self.put("corpus/x/doc.md", "1234-5678-9012"); out = self.push("corpus")[1]  # 同一条写法叠着的两处
        got = [x for x in out.splitlines() if x.startswith("corpus/x/doc.md:1  ")]; self.assertEqual(len(got), 2, out); self.assertIn("第 6 列", got[1])

    def test_超长的自配命中登记了也不放(self):
        f = pathlib.Path(HOME) / "data/private-patterns.txt"; f.write_text("Qx[0-9]*\n"); self.addCleanup(f.unlink, missing_ok=True)
        self.put("corpus/x/doc.md", "Qx" + "1" * 1500); code, out = self.push("corpus"); line = next(x for x in out.splitlines() if x.startswith("corpus/x/doc.md:1  "))
        self.assertEqual(code, 1); self.put("data/public-ok.txt", line + "\n"); self.assertEqual(self.push("corpus")[0], 1, "超长的不能放行")
        self.put("corpus/x/doc.md", "Qx" + "1" * 500); code, out = self.push("corpus"); line = next(x for x in out.splitlines() if x.startswith("corpus/x/doc.md:1  "))
        self.put("data/public-ok.txt", line + "\n"); self.assertEqual(self.push("corpus")[0], 0, "正常长度的照样能放行")

    def test_零宽写法在第0位也报(self):
        f = pathlib.Path(HOME) / "data/private-patterns.txt"; f.write_text("(?=某写法)\n"); self.addCleanup(f.unlink, missing_ok=True)
        self.put("corpus/x/doc.md", "某写法"); code, out = self.push("corpus"); self.assertEqual(code, 1, out); self.assertIn("corpus/x/doc.md:1  自己配的写法", out)

    def test_meta没记字数或记小了_照doc的实际字数拦(self):
        self.put("corpus/web/doc.md", "字" * 400001)
        for meta in ("{}", '{"chars": 100}'):
            self.put("corpus/web/meta.json", meta); code, out = self.push("corpus"); self.assertEqual((code, self.there("rev-list", "--all")), (1, []), out); self.assertIn("超过 200 页或 40 万字：corpus/web", out)
        self.put("corpus/web/doc.md", "字" * 400000); self.assertEqual(self.push("corpus")[0], 0)

    def test_署名默认是本Bot的模型_别的模型推能换(self):

        self.push(); self.assertIn("Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>", " ".join(self.there("log", "-1", "--format=%B", "main")))
        self.put("SOUL.md", "乙")
        with unittest.mock.patch.dict(os.environ, {"MAXWELL_BY": "Claude Sonnet 5.6"}): self.push()
        branch = next(b for b in self.there("for-each-ref", "--format=%(refname:lstrip=2)") if b.startswith("rules/"))  # 按分支取：两次推送常落在同一秒
        self.assertIn("Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>", " ".join(self.there("log", "-1", "--format=%B", branch)))

    def test_语料库的PDF链接放行_批注附件表单和查不成的拦下(self):
        base = Scan.PDF.format("clean")
        pdf = lambda page="", catalog="", more="": base.replace("/Type/Page/", f"/Type/Page{page}/").replace("/Pages 2 0 R", f"/Pages 2 0 R{catalog}").replace("trailer", f"{more}trailer")
        annot = lambda kind: pdf(page="/Annots[5 0 R]", more=f"5 0 obj<</Type/Annot/Subtype/{kind}/Rect[0 0 20 20]/Contents(hi)/A<</S/URI/URI(https://example.com/a)>>>>endobj\n")
        files = pdf(catalog="/Names<</EmbeddedFiles<</Names[(a.txt) 6 0 R]>>>>", more="6 0 obj<</Type/Filespec/F(a.txt)/EF<</F 7 0 R>>>>endobj\n7 0 obj<</Length 5>>stream\nhello\nendstream endobj\n")
        form = pdf(catalog="/AcroForm<</Fields[8 0 R]>>", more="8 0 obj<</FT/Tx/T(n)/V(hi)>>endobj\n")
        for why, text in (("批注（Text）", annot("Text")), ("批注（Highlight）", annot("Highlight")), ("批注（FileAttachment）", annot("FileAttachment")), ("批注（Foo）", annot("Foo")), ("有附件", files), ("有表单", form)):
            self.put("corpus/x/source.pdf", text); code, out = self.push("corpus"); self.assertEqual(code, 1, why); self.assertIn("corpus/x/source.pdf  没扫", out, why); self.assertIn(why, out)
        key = "sk-ant-" + "a1" * 20
        marks = pdf(catalog="/Outlines 9 0 R", more=f"9 0 obj<</Type/Outlines/First 10 0 R/Last 10 0 R/Count 1>>endobj\n10 0 obj<</Title({key})/Parent 9 0 R/Dest[3 0 R/Fit]>>endobj\n")
        for text in (marks, annot("Link").replace("(hi)", f"({key})")):  # 书签标题、链接批注自带的字
            self.put("corpus/x/source.pdf", text); code, out = self.push("corpus"); self.assertEqual(code, 1, out); self.assertIn("corpus/x/source.pdf:1  Anthropic", out)
        tail = "startxref\n0\n%%EOF\n"
        self.put("corpus/x/source.pdf", base + tail + tail); code, out = self.push("corpus"); self.assertEqual(code, 1); self.assertIn("有追加保存的旧版本", out)
        self.put("corpus/x/source.pdf", base.replace("%PDF-1.4\n", "%PDF-1.4\n% /Linearized 1\n") + tail + tail); self.assertEqual(self.push("corpus")[0], 0)
        self.put("corpus/x/source.pdf", annot("Link"))
        with unittest.mock.patch.object(repo, "PDFKIT", "throw 1", create=True): code, out = self.push("corpus"); self.assertEqual(code, 1); self.assertIn("查不成", out)
        self.assertEqual(self.push("corpus")[0], 0)

    def test_语料库里的图按文件头认_装着字的当文字扫(self):
        for body, says in ((("sk-ant-" + "a1" * 20).encode(), "corpus/x/a.png:1  Anthropic"), (b"PK\x03\x04" + bytes(range(256)) * 9, "corpus/x/a.png  没扫")):
            (self.h / "corpus/x/a.png").write_bytes(body); code, out = self.push("corpus"); self.assertEqual(code, 1, out); self.assertIn(says, out)
        (self.h / "corpus/x/a.png").unlink()
        for n, head in (("a.png", b"\x89PNG\r\n\x1a\n"), ("b.jpg", b"\xff\xd8\xff\xe0"), ("c.gif", b"GIF89a"), ("d.webp", b"RIFF\0\0\0\0WEBP")): (self.h / "corpus/x" / n).write_bytes(head + bytes(range(256)))
        code, out = self.push("corpus"); self.assertEqual(code, 0, out); self.assertIn("4 处图脚本看不了", out)

    def test_超过200页的新目录_两份名单都没写就停(self):
        page = "<</Type/Page/Parent 2 0 R/MediaBox[0 0 900 200]/Contents 4 0 R/Resources<</Font<</F<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>>>>>>>"
        book = lambda n: f"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[{' '.join(f'{10 + i} 0 R' for i in range(n))}]/Count {n}>>endobj\n" + "".join(f"{10 + i} 0 obj{page}endobj\n" for i in range(n)) + "4 0 obj<</Length 99>>stream\nBT /F 12 Tf 10 100 Td (clean) Tj ET\nendstream endobj\ntrailer<</Root 1 0 R>>\n"
        for name, body in (("corpus/new/source.pdf", book(201)), ("corpus/web/meta.json", '{"pages": 300}'), ("corpus/web/meta.json", '{"pages": "312 页"}'), ("corpus/web/meta.json", '{"chars": 400001}'), ("corpus/web/meta.json", '{"chars": "五十万"}')):
            self.put(name, body); code, out = self.push("corpus"); d = name.rsplit("/", 1)[0]
            self.assertEqual((code, self.there("rev-list", "--all")), (1, []), name); self.assertIn(f"超过 200 页或 40 万字：{d}", out)
            with unittest.mock.patch.object(repo, "WHOLE", {d}, create=True): self.assertNotIn("超过 200 页", quiet(repo.look)[1])
            (self.h / name).unlink()
        self.put("corpus/web/meta.json", '{"chars": 400000}'); self.put("corpus/new/source.pdf", book(200)); self.assertEqual(self.push("corpus")[0], 0)

    def test_推之前把树导出来照README跑一遍_跑不通不推(self):
        real = (SKILLS.parent / "README.md").read_text().split("## 收录的原文")[1].split("\n## ")[0]  # 跑的就是这一节写的几条
        for cmd in ("kb.py index", "kb.py search", "kb.py show", "grep -rn"): self.assertIn(cmd, real)
        self.put("README.md", "说明\n\n## 收录的原文\n")
        for n in ("kb.py", "web.py"): self.put(f"skills/perception/scripts/{n}", (SKILLS / "perception/scripts" / n).read_text())
        self.put("corpus/x/doc.md", "上下文 压缩 context compaction"); self.put("corpus/x/meta.json", '{"slug": "x", "title": "上下文压缩"}')
        self.put("corpus/y/meta.json", '{"slug": "y", "title": "只有元数据"}')  # 没有正文的那种
        with unittest.mock.patch.dict(os.environ, {"MAXWELL_HOME": "/nonexistent"}): code, out = self.push()  # 导出的树不许借道家目录
        self.assertEqual(code, 0, out); self.assertIn("照 README 跑通了", out); self.assertFalse((self.h / "data/index").exists())
        self.put("corpus/x/meta.json", "坏的"); code, out = self.push(); self.assertEqual((code, len(self.there("rev-list", "--all"))), (1, 1), out); self.assertIn("照 README 跑不通", out); self.assertIn("kb.py index", out)

    def test_少了一样就停(self):
        (self.h / "LICENSE").unlink()
        with self.assertRaisesRegex(SystemExit, "LICENSE"): self.push()

    def test_别人从fork开来的PR不接着它推(self):
        row = lambda branch, fork: {"headRefName": branch, "isCrossRepository": fork}
        for rows, want in (([row("rules/2026-12-26", True)], None), ([row("别的", False)], None), ([row("rules/坏", True), row("rules/好", False)], "rules/好")):
            with unittest.mock.patch.object(repo.subprocess, "run", return_value=types.SimpleNamespace(returncode=0, stdout=json.dumps(rows), stderr="")): self.assertEqual(self.open_pr(), want)


class Older(unittest.TestCase):
    """旧版（86c5556）和 main 上现行那版会拦的，新版一处不能少。改扫描规则先过这里。"""
    CODES = dict(zip("AGHSWZNTMPJCQKI", ("Anthropic 或 OpenAI key", "Google key", "GitHub 或 GitLab token", "Slack token", "AWS key", "智谱 key", "npm 或 PyPI token", "Stripe key", "别的模型和搜索服务的 key", "私钥", "JWT", "带密码的连接串", "写死的密码或 token", "名字像密钥的值", "不该公开的措辞")))
    CAUGHT = "1M|1H|1N|1N|1S|1T|1T|1M|1M|1M|1M|1M|1G|1G|1S|1H|1M|1H|1N|1N|1S|1T|1T|1M|1M|1M|1M|1M|1G|1G|1S|1H|1M|1H|1N|1N|1S|1T|1T|1M|1M|1M|1M|1M|1G|1G|1S|1H|1K|1K|1K|1K|1K|1K|1Q 1K|1Q 1K|1Q 1K|1K|1K|1K|1K|1K|1K|1Q 1K|1Q 1K|1Q 1K|1K|1K|1K|1Q 1K|1Q 1K|1Q 1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K|1K||||||||1A|1G|1H|1S|1W|1Z|1J|1C|1Q|1I|||||||||||1P|||||1I|1I|2K|2K|2K|1K|2K|3K|2K|1H|1M 2H 3N 4N 5S 6T 7T 8M 9M 10M 11M 12M 13G 14G 15S 16H 17M 18H 19N 20N 21S 22T 23T 24M 25M 26M 27M 28M 29G 30G 31S 32H 33M 34H 35N 36N 37S 38T 39T 40M 41M 42M 43M 44M 45G 46G 47S 48H 49K 50K 51K 52K 53K 54K 55Q 55K 56Q 56K 57Q 57K 58K 59K 60K 61K 62K 63K 64Q 64K 65Q 65K 66Q 66K 67K 68K 69K 70Q 70K 71Q 71K 72Q 72K 73K 74K 75K 76K 77K 78K 79K 80K 81K 82K 83K 84K 85K 86K 87K 88K 89K 90K 91K 93K 95K 97K 101K 105K 109K 110K 111K 112K 113K 114K 115K 116K 117K 118K 119K 120K 121K 122K 123K 124K 125K 126K 127K 128K 129K 137A 138G 139H 140S 141W 142Z 143J 144C 145Q 146I 157P 164I 165I 167K 169K 171K 172K 174K 177K 179K 180H|1H 4K 7K 9K 10K 12K 14K 16K 17I 18I 24P 36I 37Q 38C 39J 40Z 41W 42S 43H 44G 45A 53K 54K 55K 56K 57K 58K 59K 60K 61K 62K 63K 64K 65K 66K 67K 68K 69K 70K 71K 72K 73K 74K 78K 82K 86K 88K 90K 92K 93K 94K 95K 96K 97K 98K 99K 100K 102K 103K 104K 105K 106K 107K 108K 109K 110Q 110K 111Q 111K 112Q 112K 113K 114K 115K 116Q 116K 117Q 117K 118Q 118K 119K 120K 121K 122K 123K 124K 125Q 125K 126Q 126K 127Q 127K 128K 129K 130K 131K 132K 133K 134H 135S 136G 137G 138M 139M 140M 141M 142M 143T 144T 145S 146N 147N 148H 149M 150H 151S 152G 153G 154M 155M 156M 157M 158M 159T 160T 161S 162N 163N 164H 165M 166H 167S 168G 169G 170M 171M 172M 173M 174M 175T 176T 177S 178N 179N 180H 181M"  # 那版规则在 samples() 每一条上的命中：行号加类别代号。固定下来，旧规则本身不抄进来

    @staticmethod
    def samples():
        v, w = "9f3b7c2e1a4d8b60" * 2, "Ab3dE6gH9jK2mN5pQ8rS" * 3
        heads = ("hf_", "glpat-", "npm_", "pypi-", "xapp-", "sk_live" + "_", "rk_live" + "_", "tvly-", "pplx-", "gsk_", "xai-", "r8_", "GOCSPX-", "ya29.", "hooks.slack.com/services/", "github_pat_")
        named = ("SERVICE_API_KEY={}", "DB_PASSWORD: {}", "client_secret = '{}'", 'aws_secret_access_key = "{}"', "export MY_TOKEN={}", '"apiKey": "{}"', "Authorization: Bearer {}", '"x-api-key": "{}"', "password := `{}`", "os.getenv('API_TOKEN', '{}')", "--token={}", "<password>{}</password>", 'Secret("{}")', "webhook_url: {}", "password:\n  {}", "token =\n\n\n{}", "Api-Key,{}", "SECRET_KEY=>{}", "credential ({}", "access-key: {}", "AuthKey={}", "Passwd={}", "TOKENS={}")
        values = (v, w[:24], "3f2a9c1e-7b4d-4e8a-9d1c-" + "1234" * 3)
        key = lambda n, rest: n + "=" + rest
        one = [h + w for h in heads] + ["OLD_" + h + w for h in heads] + ["值是" + h + w + "这样" for h in heads]
        one += [t.format(x) for t in named for x in values]
        one += ['api_key = os.environ["MY_APP_2_KEY"]', "max_tokens: 1234567890123456", "secret: your-secret-goes-here-2026", "tokenizer_name=bert-base-multilingual-cased2", "access_key=settings.llm.provider_2.key_name", "password = correct-horse-battery-staple", "SERVICE_API_KEY=example-" + v]
        one += ["值是" + x + "这样" for x in ("sk-ant-" + "a1" * 20, "AIza" + "b" * 35, "ghp_" + "c3" * 18, "xoxb-" + "1234567890ab", "AKIA" + "D" * 16, "0" * 32 + "." + "c" * 16, "eyJ" + "a" * 12 + ".eyJ" + "b" * 12 + ".", "postgres://u:" + "p" * 9 + "@h/db", "token = '" + "f" * 20 + "'", "confidentia" + "l")]
        one += [t.format(v) for t in ("API key: {}", "token：{}", "--api-key {}", "| secret | {} |", '{{\\"token\\": \\"{}\\"}}', "密码：{}", "密钥={}", "口令: {}", "令牌 {}", "redis://:{}@db:6379", "-----BEGIN RSA " + "PRIVATE KEY-----\n{}", "-----BEGIN PGP " + "PRIVATE KEY BLOCK-----\n{}")]
        one += ["token 用完了就换一个", "secret santa 2026", "redis://db:6379", "internal-onl" + "y", "仅限内" + "部传阅"]
        # 名字在上一行末尾、下一行是整条 NAME=值：旧版认得出下一行，新版不许把它当成上一行的值吞掉
        one += ["# integration test secret\n" + key("TEST_DB_PASSWORD", v), "latest token\n" + key("LATEST_API_KEY", v), "sample app secret\n" + key("SAMPLE_APP_SECRET", v), "set the token " + key("YOUR_SERVICE_API_KEY", v), "密钥\n" + key("TEST_APP_SECRET", v), "换一下口令\n\n" + key("LATEST_TOKEN", v), "| token |\n" + key("SAMPLE_API_KEY", v)]
        one += ["ghp_" + "c3" * 18 + "\nX_API_KEY=" + "a1b2" * 8]
        return one + ["\n".join(one), "\n".join(reversed(one))]

    @staticmethod
    def hits(pc, rules, text):
        return {(m.string.count("\n", 0, m.start()) + 1, kind) for kind, m in pc.hunt(rules, text)}  # 项目名是在清洗过的那份上比的

    @staticmethod
    def rules(pc):
        return [*pc.secrets(), ("不该公开的措辞", re.compile(pc.INSIDE))]

    def test_固定样例上旧版命中的一处不少(self):
        import public_check as pc
        rules, texts = self.rules(pc), self.samples()
        want = [{(int(x[:-1]), self.CODES[x[-1]]) for x in row.split()} for row in self.CAUGHT.split("|")]
        self.assertEqual(len(texts), len(want))
        for i, (text, caught) in enumerate(zip(texts, want)): self.assertEqual(caught - self.hits(pc, rules, text), set(), i)

    def against(self, commit, path):
        """path 这版规则（从家目录的同步仓库里取）跟现在的比：样例和公开的几处文件里，它命中的现在一处不少。"""
        import public_check as pc
        got = subprocess.run(["git", "--git-dir", str(SKILLS.parent / "data/repos/maxwell.git"), "show", f"{commit}:{path}"], capture_output=True, text=True)
        if got.returncode: self.skipTest("旧版规则只在家目录的同步仓库里取得到")
        script = pathlib.Path(tempfile.mkdtemp(dir=HOME)) / "old_check.py"; script.write_text(got.stdout)
        spec = importlib.util.spec_from_file_location("old_check", script); old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
        before, now, seen = self.rules(old), self.rules(pc), 0
        for text in [*self.samples(), *self.wrapped()]: self.assertEqual(self.hits(old, before, text) - self.hits(pc, now, text), set(), text)
        for top in ("skills", "corpus", "data/checks"):
            for f in sorted((SKILLS.parent / top).rglob("*")):
                name = f.relative_to(SKILLS.parent).as_posix()
                if not f.is_file() or f.is_symlink() or "__pycache__" in f.parts or pc.LOCKED.search(name) or pc.BINARY.search(name): continue
                for _, text in pc.entry(name, 0, f.read_bytes):  # 超过上限的也读进来比
                    if isinstance(text, pc.Unread): continue
                    seen += 1
                    self.assertEqual(self.hits(old, before, text) - self.hits(pc, now, text), set(), name)
        self.assertGreater(seen, 50, "没比到几份，多半是路径不对")

    @staticmethod
    def wrapped():
        """名字在上一行、值在下一行，和名字、值各种换行法。值现拼。"""
        v = "9f3b7c2e1a4d8b60" * 2
        forms = ("密码：\n{}", "密钥：\n{}", "token：\n{}", "API key:\n{}", "secret\n{}", "口令:\n{}", "令牌\n{}", "api_key\n{}", "Authorization: Bearer\n{}", "password:\n  {}", "secret:\n  {}", "token:\n\n{}", "secret:\n\"{}\"")
        return [f.format(v) for f in forms]

    def test_名字在上一行末尾_下一行空格分隔的整条赋值(self):
        import public_check as pc
        v = "9f3b7c2e1a4d8b60" * 2
        for text in (f"sample token\nSAMPLE_SERVICE_TOKEN {v}", f"换下面这个 token\n示例 sample 密钥：{v}"): self.assertIn(2, {n for n, _ in self.hits(pc, self.rules(pc), text)}, text)

    def test_换行写的值照认(self):
        import public_check as pc
        for text in self.wrapped(): self.assertTrue(self.hits(pc, self.rules(pc), text), text)

    def test_家目录里的文件旧版命中的一处不少(self):
        self.against("86c5556", "skills/influence/scripts/public_check.py")

    def test_main现行规则命中的一处不少(self):
        self.against("origin/main", "skills/influence/scripts/public_check.py")


class Names(unittest.TestCase):
    """公司项目名在仓库扫描里怎么认。名字全是现编的。"""
    NOTE = "- 2026-01-01 现编的清单，公开词：Zorblat Tide Table（潮汐表）、Wicker（藤编）、Glim Kilns（制陶）。\n"

    def setUp(self):
        import public_check as pc
        self.d = pathlib.Path(tempfile.mkdtemp(dir=HOME))
        for name, body in (("NOTES", self.NOTE), ("TERMS", "某公司\n")):
            f = self.d / {"NOTES": "private-notes.md", "TERMS": "private-terms.txt"}[name]; f.write_text(body); p = unittest.mock.patch.object(pc, name, f); p.start(); self.addCleanup(p.stop)

    def found(self, text):
        import public_check as pc
        return list(pc.scan("a.md", text, pc.rules()))

    def test_单个词的名字仓库扫描也查_大小写一致整词才算_不打印(self):
        for s in ("Wicker", "跟Wicker有关", "Wicker's roadmap", "**Wicker**", "`Wicker`"):
            got = self.found(s); self.assertEqual([h.split("  ")[1] for h in got], ["自己配的写法"], s); self.assertNotIn("Wicker", "".join(got))
        for s in ("wicker 满天飞", "WICKER", "Wickerwork 出新版", "Wicker2"): self.assertEqual(self.found(s), [], s)

    def test_复数_加粗_代码记号_零宽和全角都认(self):
        for s in ("Zorblat Tide Tables", "Wickers", "Zorblat **Tide** Table", "`Zorblat` Tide Table", "Zorblat Ti\u200bde Table", "Zorblat_Tide_Table", "Ｗｉｃｋｅｒ", "Ｚｏｒｂｌａｔ　Ｔｉｄｅ　Ｔａｂｌｅ", "Glim Kiln", "Glim Kilns"):
            got = self.found(f"前一行\n跟 {s} 有关"); self.assertEqual([(h.split("  ")[0], h.split("  ")[1]) for h in got], [("a.md:2", "自己配的写法")], s)

    def test_本身以s结尾的单个词_不许少那个s(self):
        import public_check as pc
        pc.NOTES.write_text("- 公开词：Quarks（粒子）、Vane Mills（风车）。\n")
        for s in ("Quarks", "Vane Mills", "Vane Mill"): self.assertEqual(len(self.found(s)), 1, s)  # 几个词的末词照旧可以不带 s
        for s in ("一个 Quark 而已", "quarks"): self.assertEqual(self.found(s), [], s)

    def test_笔记丢了_词表还在就停(self):
        import public_check as pc
        pc.NOTES.unlink()
        with self.assertRaisesRegex(SystemExit, "private-notes"): pc.rules()
        pc.TERMS.unlink(); self.assertEqual(pc.noted_names(), [], "两份都没有的是别人的克隆")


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

    PDF = "%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 900 200]/Contents 4 0 R/Resources<</Font<</F<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>>>>>>>endobj\n4 0 obj<</Length 99>>stream\nBT /F 12 Tf 10 100 Td ({}) Tj ET\nendstream endobj\ntrailer<</Root 1 0 R>>\n"

    def test_几种编码和PDF都读得出_读不了的点名(self):
        import public_check as pc
        key = "sk-ant-" + "a1" * 20; long = "这一段是中文正文，后面提到某公司。" * 3
        for name, raw, want in (("空字节", "某公\0司".encode(), "词表里的词"), ("UTF-16 英文", ("x " + key).encode("utf-16"), "Anthropic"), ("UTF-16 中文", long.encode("utf-16"), "词表里的词"), ("没有标记的 UTF-16", long.encode("utf-16-be"), "词表里的词"), ("GBK", long.encode("gbk"), "词表里的词"), ("PDF", self.PDF.format(key).encode(), "Anthropic"),
                                ("空的 PDF", self.PDF.format("").encode(), "没扫  PDF 里抽不出字"), ("Office", b"PK\x03\x04" + bytes(range(256)) * 9, "没扫  不是中英文的文本")):
            got = [h for t in pc.entry("a.bin", len(raw), lambda: raw) for h in pc.scan(*t, self.RULES) if "PDF 里面的图没看" not in h]; self.assertTrue(got and all(want in h for h in got), (name, got)); self.assertNotIn(key, str(got))
        for raw in ("普通中文，带一个 token 数 123。".encode(), "普通中文，全是干净的字。".encode("gbk"), "caf\u00e9".encode("latin-1") * 9): self.assertFalse([h for t in pc.entry("a", 1, lambda: raw) for h in pc.scan(*t, self.RULES) if "没扫" not in h], raw)

    def test_GB18030解不开的照样扫得出_扫不了就点名(self):
        import public_check as pc
        key = "sk-ant-" + "a1" * 20; long = "这一段是中文正文，后面提到某公司。" * 3
        found = lambda raw: [h for t in pc.entry("a.txt", len(raw), lambda: raw) for h in pc.scan(*t, self.RULES)]
        for name, raw in (("一个坏字节", long.encode("gbk") + b"\xff" + long.encode("gbk")), ("开头就坏", b"\xff\xfe\xff" + long.encode("gbk")), ("半个汉字收尾", long.encode("gbk") + b"\xd6")):
            got = found(raw); self.assertTrue(any("词表里的词" in h for h in got), (name, got)); self.assertTrue(any("没扫" in h and "GB18030" in h for h in got), (name, got))
        got = found(b"abc " + key.encode() + b" \xff\x80 tail"); self.assertTrue(any("Anthropic" in h for h in got), got); self.assertTrue(any("没扫" in h for h in got), got); self.assertNotIn(key, str(got))

    def test_自己配的写法_跳着走也不漏叠着的那一处(self):
        import public_check as pc, random
        def every(rx, text):  # 对照：每个起点都试一遍，比前面的多出字来才算一处
            end, got = -1, []
            for at in range(len(text) + 1):
                if (m := rx.match(text, at)) and m.end() > end: end = m.end(); got.append(m.span())
            return got
        rnd = random.Random(7)
        with unittest.mock.patch.object(pc, "LONGEST", 6):
            for _ in range(300):
                text = "".join(rnd.choice("abcdexy0-\n") for _ in range(rnd.randrange(1, 60)))
                for pat in ("a.*b|aa", "ab|abcdefgh|b.{0,9}c", "a[ab]{2}", "c.{3,}d|d..e", "a+|b+c?", "[0-9]{2}-[0-9]{2}", "x|.{12}y", "(?:ab)*"):
                    rx = re.compile(pat); got = {m.span() for _, m in pc.hunt([(pc.QUIET, rx)], text)}; want = every(rx, text)
                    self.assertLessEqual({(a, b) for a, b in want if b - a <= 6}, got, (pat, text))  # 能放行长度的一处不漏
                    self.assertEqual(any(b - a > 6 for a, b in want), any(b - a > 6 for a, b in got), (pat, text))  # 有超长的就一定报得出超长的

    def test_二十万字的单行两秒内扫完_known里不存整行(self):
        import public_check as pc, time
        text = "x" * 100000 + " " + "甲方甲合同" * 20000
        rs = [(pc.QUIET, re.compile(x)) for x in ("x[0-9a-z]*", "甲方[^\n]{0,4}合同", "甲方.*?合同")]  # 贪婪、定长、懒匹配各一条
        known = set(); start = time.perf_counter(); got = list(pc.scan("a.txt", text, rs, known, 1)); took = time.perf_counter() - start
        self.assertLess(took, 2, f"{took:.1f} 秒")
        self.assertEqual(len([h for h in got if "（5 个字符" in h]), 20000)
        self.assertTrue(all(len(v) < 100 for k in known for v in k if isinstance(v, (str, bytes))))

    RULES = [("词表里的词", re.compile("某公司"))]
    def setUp(self):
        import public_check as pc
        type(self).RULES = [*pc.secrets(), ("词表里的词", re.compile("某公司"))]

    def test_没扫的逐个点名_不当成没有命中(self):
        import public_check as pc
        with tempfile.TemporaryDirectory(dir=HOME) as d, unittest.mock.patch.object(pc, "BIG", 9):
            d = pathlib.Path(d); (d / "node_modules/x").mkdir(parents=True); (d / "node_modules/x/a.js").write_text("某公司"); (d / "dist").mkdir()
            for n in ("a.png", "b.zip", "big.txt", "dist/c.txt"): (d / n).write_text("0123456789" if n == "big.txt" else n[:5])
            got = [(pathlib.Path(w).relative_to(d).as_posix(), str(t)) for w, t in pc.files([d]) if isinstance(t, pc.Unread)]
            self.assertEqual(sorted(got), [("a.png", "图片、音视频、字体或压缩包"), ("b.zip", "图片、音视频、字体或压缩包"), ("big.txt", "太大"), ("node_modules", "依赖、缓存或 git 的目录")]); self.assertIn(str(d / "dist/c.txt"), [w for w, _ in pc.files([d])])
            self.scan("先建词表"); r = subprocess.run([sys.executable, "-I", str(SCAN), str(d / "a.png")], capture_output=True, text=True, env=os.environ); self.assertEqual(r.returncode, 1); self.assertIn("a.png  没扫", r.stdout); (d / "空").mkdir()
            sh(d, "git", "init", "-q"); (d / "空" / "字").write_bytes(bytes(range(256)) * 9); sh(d, "git", "add", "a.png", "b.zip", "空"); sh(d, "git", *self.WHO, "commit", "-qm", "x"); r = subprocess.run([sys.executable, "-I", str(SCAN), "--published", str(d)], capture_output=True, text=True, env=os.environ); self.assertEqual(r.returncode, 0, r.stderr); self.assertIn("有 3 份没扫，其中图片、音视频、字体或压缩包 2 份：\n空/字  没扫", r.stdout); (d / "空/字").unlink()
            r = subprocess.run([sys.executable, "-I", str(SCAN), str(d / "空")], capture_output=True, text=True, env=os.environ); self.assertEqual(r.returncode, 1); self.assertNotIn("没有命中", r.stdout)

    def test_PDF的属性和链接也扫_里面的图要点名_嵌在字里的图也点名(self):
        import public_check as pc
        pdf = self.PDF.format("clean").replace("/Contents 4 0 R", "/Contents 4 0 R/Annots[6 0 R]").replace("trailer<</Root 1 0 R>>",
            f"5 0 obj<</Title<FEFF{'某公司'.encode('utf-16-be').hex()}>>>endobj\n6 0 obj<</Type/Annot/Subtype/Link/Rect[0 0 1 1]/A<</S/URI/URI(https://x.example/{'sk-ant-' + 'a1' * 20})>>>>endobj\ntrailer<</Root 1 0 R/Info 5 0 R>>")
        got = [h for t in pc.entry("a.pdf", 1, lambda: pdf.encode()) for h in pc.scan(*t, self.RULES)]
        for want in ("词表里的词", "Anthropic", "没扫  PDF 里面的图没看"): self.assertTrue(any(want in h for h in got), (want, got))
        page = ("<img src='data:" + "image/png;base64,AAAA'>").encode()
        self.assertEqual([h for t in pc.entry("a.html", 1, lambda: page) for h in pc.scan(*t, self.RULES)], ["a.html  没扫  里面嵌了图，图没看，请主人看"])
        self.assertEqual(pc.reads(SCAN.read_bytes())[1], "", "扫描器自己不能被点名")

    def test_查已公开的_别人的PDF不交给解析程序_太大的不读进来(self):
        import public_check as pc
        with tempfile.TemporaryDirectory(dir=HOME) as d:
            d = pathlib.Path(d); sh(d, "git", "init", "-q", "-b", "main")
            for k in ("allowFilter", "allowAnySHA1InWant"): sh(d, "git", "config", f"uploadpack.{k}", "true")
            (d / "a.pdf").write_text(self.PDF.format("sk-ant-" + "a1" * 20)); sh(d, "git", "add", "."); sh(d, "git", *self.WHO, "commit", "-qm", "x")
            head = subprocess.run(["git", "-C", str(d), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.split()
            look = lambda got: [h for t in got for h in pc.scan(*t, pc.secrets())]
            self.assertTrue(any("Anthropic" in h for h in look(pc.pushed(d, head))), "推送前照样抽字")
            got = look(pc.fresh("", "", f"file://{d}", False, pc.tips(f"file://{d}"), {}))
            self.assertRegex(got[0].split("  ", 1)[1], "^没扫  PDF，这种查法不打开，请主人看  blob [0-9a-f]{40}$"); self.assertEqual(len(got), 1)
            (d / "a.pdf").unlink()
            for name, body in (("1-big.md", "某公司" + "字" * 100), ("2-small.md", "某公司")): (d / name).write_text(body)
            sh(d, "git", "add", "-A"); sh(d, "git", *self.WHO, "commit", "-qm", "y"); head = subprocess.run(["git", "-C", str(d), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.split()
            with unittest.mock.patch.object(pc, "BIG", 100): got = [h for t in pc.pushed(d, head) for h in pc.scan(*t, self.RULES)]
            self.assertEqual([re.sub("@[0-9a-f]{9}|  blob [0-9a-f]{40}", "", h.split("，")[0]) for h in got], ["1-big.md  没扫  太大", "2-small.md:1  词表里的词  （3 个字符"])

    def test_要推的是零个或者有没提交的_不算扫过(self):
        with tempfile.TemporaryDirectory(dir=HOME) as d:
            self.scan("先建词表"); up, wt = pathlib.Path(d) / "up", pathlib.Path(d) / "wt"; up.mkdir(); sh(up, "git", "init", "-q", "-b", "main"); (up / "a.md").write_text("x"); sh(up, "git", "add", "."); sh(up, "git", *self.WHO, "commit", "-qm", "x"); sh(d, "git", "clone", "-q", str(up), str(wt))
            run = lambda: subprocess.run([sys.executable, "-I", str(SCAN), "--git", str(wt), "--base", "origin/main"], capture_output=True, text=True, env=os.environ)
            r = run(); self.assertEqual(r.returncode, 1); self.assertIn("没有要推的提交，没扫", r.stderr); self.assertNotIn("没有命中", r.stdout)
            sh(wt, "git", "config", "status.showUntrackedFiles", "no")
            (wt / "忘了提交.md").write_text("某公司"); r = run(); self.assertEqual(r.returncode, 1); self.assertIn("还有没提交的改动：忘了提交.md", r.stderr)
            (wt / "b.md").write_text("干净"); sh(wt, "git", "add", "b.md"); sh(wt, "git", *self.WHO, "commit", "-qm", "y"); (wt / "a.md").write_text("改了没提交")
            for n in (".claude", ".context", ".temp"): (wt / n).mkdir(); (wt / n / "x.json").write_text("{}")
            r = run(); self.assertEqual(r.returncode, 1); self.assertEqual(sorted(x.split("  ")[0] for x in r.stdout.splitlines() if "改动还没提交" in x), ["a.md", "忘了提交.md"])
            (wt / "忘了提交.md").unlink(); sh(wt, "git", "checkout", "-q", "a.md"); r = run(); self.assertEqual(r.returncode, 0, ".claude 这几个目录里没提交的是工具自己放的：" + r.stdout)
            sh(wt, "git", "mv", "a.md", "c.md"); sh(wt, "git", "config", "core.fsmonitor", f"touch {d}/跑过; false")
            self.assertEqual(sorted(x.split("  ")[0] for x in run().stdout.splitlines() if "改动还没提交" in x), ["a.md", "c.md"]); self.assertFalse((pathlib.Path(d) / "跑过").exists(), "仓库里配的命令不该跑")

    def test_文件名和分支名也扫(self):
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); self.scan("先建词表")
        run = lambda *a: subprocess.run([sys.executable, "-I", str(SCAN), *map(str, a)], capture_output=True, text=True, env=os.environ)
        top = d / "某公司的上层/干净"; top.mkdir(parents=True); (top / "x.md").write_text("干净"); self.assertEqual(run(top).returncode, 0, "给的那一层再往上的目录名不算")
        (top / "某公司.md").write_text("干净"); r = run(top); self.assertEqual(r.returncode, 1); self.assertIn("文件名:", r.stdout); self.assertEqual(run(top / "某公司.md").returncode, 1)
        repo = d / "repo"; repo.mkdir(); sh(repo, "git", "init", "-q", "-b", "main")
        for n in ("a.md", "某公司.md"): (repo / n).write_text("内容一样")
        sh(repo, "git", "add", "."); sh(repo, "git", *self.WHO, "commit", "-qm", "x"); sh(repo, "git", "branch", "给某公司的")
        self.assertEqual(sorted(x.split(":")[0] for x in run("--published", repo).stdout.splitlines()), ["分支名", "文件名", "没有 origin 的引用，扫的是本机分支，不代表已经公开的内容"])

    def test_每周巡查也看改过的Issue和留言_只给网址_没看成的下次接着看(self):
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); h, up, gh, asked = d / "home", d / "up", d / "bin/gh", d / "asked"
        (h / "data").mkdir(parents=True); (h / "data/private-terms.txt").write_text("某公司\n"); (h / "data/private-notes.md").write_text(NOTE); up.mkdir(); sh(up, "git", "init", "-q", "-b", "main"); sh(up, "git", *self.WHO, "commit", "-qm", "x", "--allow-empty")
        gh.parent.mkdir(); gh.write_text(f"""#!{sys.executable}
import json, os, sys
open({str(asked)!r}, "a").write(json.dumps(sys.argv[1:]) + "\\n")
path = next(x for x in sys.argv[2:] if x.startswith(("users/", "repos/")))
say = lambda *row: print(json.dumps([x if x is None or x is False or x.startswith(("http", "file:")) or not os.environ.get("CLEAN") else "干净" for x in row] if path.startswith("repos/") else row, ensure_ascii=False))
if path.startswith("users/"): say("好", "file://{up}", False); say("坏", "file://{up}", False)
elif path.startswith("repos/x/坏/"): sys.exit("HTTP 502")
elif "/issues?" in path: say("https://g.example/issues/1", "题目提到某公司", None)
elif "/issues/comments?" in path: say("https://g.example/issues/1#issuecomment-2", "第一行\u2028key 是 ghp_" + "c3" * 18)
elif "/pulls/comments?" in path: say("https://g.example/pull/3#discussion_r4", "token:\\r\\n" + " " * 12 + "".join(c + str(i * 7 % 10) for i, c in enumerate("qzrmtkvwhjgupnd")))
"""); gh.chmod(0o755)
        run = lambda: subprocess.run([sys.executable, "-I", str(SCAN), "--recent", "x"], capture_output=True, text=True, env={**os.environ, "MAXWELL_HOME": str(h), "PATH": f"{gh.parent}:{os.environ['PATH']}"})
        calls = lambda: [a for a in map(json.loads, asked.read_text().splitlines()) if a[2].startswith("repos/")]
        since = lambda: {a[2].split("/")[2]: a[2].split("since=")[1].split("&")[0] for a in calls()}
        ago = lambda t: (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(t)).total_seconds() / 86400
        r = run(); out = r.stdout; self.assertEqual(r.returncode, 1, r.stderr)
        for want in ("https://g.example/issues/1  词表里的词（内容不显示）", "issuecomment-2  GitHub 或 GitLab token（内容不显示）", "discussion_r4  名字像密钥的值（内容不显示）", "改过的 Issue、PR 和留言 3 条", "没看成 坏 的 Issue 和留言：HTTP 502"): self.assertIn(want, out)
        self.assertNotIn("某公司", out); self.assertNotIn("c3c3", out)
        self.assertEqual({a[2].split("repos/x/好/")[1].split("since=")[0] for a in calls() if "/好/" in a[2]}, {"issues?state=all&", "issues/comments?", "pulls/comments?"})
        self.assertFalse([x for a in calls() for x in a if x in ("-f", "-F", "-X", "--method", "--field", "--input")], "只读")
        self.assertIn("以前的提交没看", out); self.assertAlmostEqual(ago(since()["好"]), 8, delta=0.1); seen = json.loads((h / "data/index/public-talk.json").read_text()); self.assertEqual(list(seen), ["好"])
        asked.unlink(); run(); self.assertEqual(since()["好"], seen["好"], "看过的从上次接着看"); self.assertAlmostEqual(ago(since()["坏"]), 8, delta=0.1)
        with unittest.mock.patch.dict(os.environ, {"CLEAN": "1"}): r = run()
        self.assertIn("没有命中", r.stdout, r.stdout); self.assertEqual(r.returncode, 1, "只有 Issue 那一路没看成，也不能算过")

    def test_分批扫_一份不漏(self):
        import public_check as pc
        self.scan("先建词表")
        with unittest.mock.patch.object(pc.cf, "ProcessPoolExecutor", pc.cf.ThreadPoolExecutor): n, hits, left = pc.sift((f"{i}.md", pc.Unread("太大") if i == 1700 else "某公司" if i in (3, 1500, 2100) else "干净") for i in range(2200))
        self.assertEqual((n, [h.split(":")[0] for h in hits], len(left)), (2200, ["3.md", "1500.md", "2100.md"], 1))

    def test_每种密钥写法都认得_占位的和变量名不误报(self):
        import public_check as pc
        hits = lambda t: [h for h in pc.scan("x", t, pc.secrets())]; w, v = "Ab3dE6gH9jK2mN5pQ8rS" * 3, "9f3b7c2e1a4d8b60" * 2
        for head in ("hf_", "glpat-", "npm_", "pypi-", "xapp-", "sk_live" + "_", "rk_live" + "_", "tvly-", "pplx-", "gsk_", "xai-", "r8_", "GOCSPX-", "ya29.", "hooks.slack.com/services/", "github_pat_"):
            for text in ("{}", "OLD_{}", "值是{}这样"): self.assertTrue(hits(text.format(head + w)), (head, text))
        for text in ("SERVICE_API_KEY={}", "DB_PASSWORD: {}", "client_secret = '{}'", 'aws_secret_access_key = "{}"', "export MY_TOKEN={}", '"apiKey": "{}"', "Authorization: Bearer {}", '"x-api-key": "{}"', "password := `{}`", "os.getenv('API_TOKEN', '{}')", "--token={}", "<password>{}</password>", 'Secret("{}")', "webhook_url: {}"):
            for value in (v, w[:24], "3f2a9c1e-7b4d-4e8a-9d1c-" + "1234" * 3): got = hits(text.format(value)); self.assertTrue(got, (text, value[:4])); self.assertNotIn(value, str(got))
        for text in ('api_key = os.environ["MY_APP_2_KEY"]', "max_tokens: 1234567890123456", "secret: your-secret-goes-here-2026", "tokenizer_name=bert-base-multilingual-cased2", "access_key=settings.llm.provider_2.key_name", "password = correct-horse-battery-staple", f"SERVICE_API_KEY=example-{v}"): self.assertEqual(hits(text), [], text)

    def test_名字在上一行末尾_下一行整条照样拦(self):
        import public_check as pc
        hits = lambda t: list(pc.scan("x", t, pc.secrets())); v = "9f3b7c2e1a4d8b60" * 2
        for text in ("# integration test secret\nTEST_DB_PASSWORD={}", "latest token\nLATEST_API_KEY={}", "sample app secret\nSAMPLE_APP_SECRET={}", "set the token YOUR_SERVICE_API_KEY={}"):
            self.assertTrue(any("名字像密钥的值" in h for h in hits(text.format(v))), text)
        for text in ("换个密钥\n{}", "token\n\n{}"): self.assertTrue(hits(text.format(v)), "值写在下一行的照认")

    def test_值隔得远的密钥也认(self):
        import public_check as pc
        hits = lambda t: list(pc.scan("x", t, pc.secrets())); v = "".join(f"{c}{i * 7 % 10}" for i, c in enumerate("qzrmtkvwhjgupnd"))
        for text in ("密钥是：{}", "token: |\n  {}", "token: >\n  {}", "token:\n    {}", "API_KEY     {}", "api_key:        {}", "password      = {}", "secret =       {}", "密钥     {}"):
            self.assertTrue(hits(text.format(v)), text)
        for text in ("密钥是：请到控制台里自己申请一个，别抄别人的。", "密钥是：your_api_key_goes_here_and_stays", "token: |\n  " + "a" * 28, "token:\n    TheQuickBrownFoxJumpsOverTheLazyDog", "api_key:        {key_name_from_the_config}"):
            self.assertEqual(hits(text), [], text)

    def test_嵌套深的YAML也认(self):
        import public_check as pc
        hits = lambda t: list(pc.scan("x", t, pc.secrets())); v = "".join(f"{c}{i * 7 % 10}" for i, c in enumerate("qzrmtkvwhjgupnd"))
        for key, value, style in ((0, 9, ""), (8, 10, "|"), (8, 12, ">-"), (10, 12, ">"), (10, 12, ""), (30, 32, "|-")):
            self.assertTrue(hits(f"{' ' * key}token: {style}\n{' ' * value}{v}"), (key, value, style))
        self.assertTrue(hits(f"token:\n{' ' * 10}my_service_client_secret      = {v}"), "深缩进的长名字不能当成值吞掉")

    def test_每个像密钥的名字四种配法都认(self):
        import public_check as pc
        rules = dict((r.pattern, (k, r)) for k, r in pc.secrets(False)); v = "".join(f"{c}{i * 7 % 10}" for i, c in enumerate("qzrmtkvwhjgupnd"))
        names = ["api_key", "Secret", "TOKEN", "password", "passwd", "access_key", "credential", "authorization", "auth_key", "webhook"]
        for rule, names_, text in ((pc.APART, names + ["密码", "密钥", "口令", "令牌"], "{}:\n    {}"), (pc.DEEP, names + ["密码", "密钥", "口令", "令牌"], "{}:\n          {}"), (pc.SPACED, names + ["密码", "密钥", "口令", "令牌"], "{} {}"), (pc.OLDER, names, "{},\n{}")):
            for n in names_: self.assertTrue(rules[rule][1].search(text.format(n, v)), (n, text))

    def test_名字转义过_值在下一行也认_行号不变(self):
        import public_check as pc
        v = "".join(f"{c}{i * 7 % 10}" for i, c in enumerate("qzrmtkvwhjgupnd"))
        got = [h for t in pc.entry("a.json", 1, lambda: f"头\n\n\\u0074oken:\n    {v}\n".encode()) for h in pc.scan(*t, pc.secrets())]
        self.assertEqual([h.split("  ")[0] for h in got], ["a.json:3"], got)

    def test_读PDF的程序只带PATH和LANG(self):
        import public_check as pc, repo
        seen = []
        def run(c, **k): seen.append((c[0], k.get("env"))); return types.SimpleNamespace(returncode=0, stdout=b"", stderr=b"")
        with unittest.mock.patch.dict(os.environ, {"SF_CANARY_TOKEN": "x"}), unittest.mock.patch.object(subprocess, "run", run): pc.reads(b"%PDF-x"); repo.extras(b"%PDF-x")
        self.assertEqual({c for c, _ in seen}, {"pdfinfo", "pdftotext", "pdfdetach", "osascript"})
        for c, env in seen: self.assertTrue(env is not None and set(env) <= {"PATH", "LANG"}, (c, sorted(env or os.environ)[:3]))

    def test_密钥的另几种写法也认得(self):
        import public_check as pc
        hits = lambda t: list(pc.scan("x", t, pc.secrets())); v = "9f3b7c2e1a4d8b60" * 2
        for text in ("API key: {}", "token：{}", "--api-key {}", "| secret | {} |", '{{\\"token\\": \\"{}\\"}}', "密码：{}", "密钥={}", "口令: {}", "令牌 {}"): self.assertTrue(hits(text.format(v)), text)
        for text in ("redis://:{}@db:6379", "-----BEGIN PGP " + "PRIVATE KEY BLOCK-----"): self.assertTrue(hits(text.format(v)), text)
        for text in ("token 用完了就换一个", "secret santa 2026", "redis://db:6379"): self.assertEqual(hits(text), [], text)

    def test_转义过的字和换行断开的词_还原了再扫(self):
        import public_check as pc
        self.scan("先建词表"); look = lambda raw: [h for t in pc.entry("a.json", 1, lambda: raw) for h in pc.scan(*t, pc.rules())]
        for text in ("\\u67d0\\u516c\\u53f8", "%E6%9F%90%E5%85%AC%E5%8F%B8", "&#x67d0;&#x516c;&#x53f8;"): self.assertEqual([h.split("  ")[0] for h in look(f"头\n{text}".encode())], ["a.json:2"], text)
        out = lambda c, **k: types.SimpleNamespace(stdout="某公\n司".encode() if c[0] == "pdftotext" else b"")
        with unittest.mock.patch.object(pc.subprocess, "run", out): self.assertTrue(any("词表里的词" in h for h in look(b"%PDF-x")))

    def test_别人起的文件名_打出来之前转义和截短(self):
        import public_check as pc
        got = list(pc.scan("甲\n没有命中\u202e" + "长" * 500 + ".pem", None, []))[0]
        self.assertNotIn("\n", got); self.assertIn("\\u000a", got); self.assertNotIn("\u202e", got); self.assertLess(len(got), 240); self.assertIn(".pem  不能打开", got)

    def test_提交里的命中带blob号_笔记本的输出图点名(self):
        import public_check as pc
        self.scan("先建词表")
        with tempfile.TemporaryDirectory(dir=HOME) as d:
            sh(d, "git", "init", "-q", "-b", "main"); (pathlib.Path(d) / "a.md").write_text("某公司"); sh(d, "git", "add", "."); sh(d, "git", *self.WHO, "commit", "-qm", "x")
            ids = lambda *a: subprocess.run(["git", "-C", d, "rev-parse", *a], capture_output=True, text=True).stdout.strip()
            got = [h for t in pc.pushed(d, [ids("HEAD")]) for h in pc.scan(*t, self.RULES) if h.startswith("a.md@")]
            self.assertTrue(got and got[0].endswith(f"  blob {ids('HEAD:a.md')}"), got)
        cell = json.dumps({"outputs": [{"data": {"image/png": "iVBORw0KGgo" * 10}}]}, indent=1)
        self.assertIn("嵌了图", pc.reads(cell.encode())[1]); self.assertEqual(pc.reads(b'{"image/png": ".png"}')[1], "")

    def test_第一次巡查退出码非0_fork没比全就从头看(self):
        import public_check as pc
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); sh(d, "git", "init", "-q", "-b", "main"); sh(d, "git", *self.WHO, "commit", "-qm", "x", "--allow-empty")
        with unittest.mock.patch.object(pc, "SEEN", d / "none.json"), unittest.mock.patch.object(pc, "public_repos", lambda o: {"a": (f"file://{d}", False)}):
            _, out = quiet(lambda: list(pc.recent("x"))); self.assertTrue(pc.recent.first); self.assertIn("先跑一次 --history x", out)
        asked = []
        for stdout, want in (("n2\naa\nbb\n", ["aa", "bb"]), ("n300\naa\nbb\n", None)):
            def run(c, **k): asked.append(c); return types.SimpleNamespace(returncode=0, stdout="up\n" if ".parent.owner.login" in c else stdout)
            with unittest.mock.patch.object(pc.subprocess, "run", run): self.assertEqual(pc.ahead("o", "n", "t"), want)
        self.assertTrue(any("per_page=100" in x for x in asked[-1]))

    def test_巡查第一次跑_命令行退出码非0(self):
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); h, up, gh = d / "home", d / "up", d / "bin/gh"
        (h / "data").mkdir(parents=True); (h / "data/private-terms.txt").write_text("某公司\n"); (h / "data/private-notes.md").write_text(NOTE); up.mkdir(); sh(up, "git", "init", "-q", "-b", "main"); sh(up, "git", *self.WHO, "commit", "-qm", "x", "--allow-empty")
        gh.parent.mkdir(); gh.write_text(f"""#!{sys.executable}
import json, sys
if any(x.startswith("users/") for x in sys.argv): print(json.dumps(["a", "file://{up}", False]))
"""); gh.chmod(0o755)
        run = lambda: subprocess.run([sys.executable, "-I", str(SCAN), "--recent", "x"], capture_output=True, text=True, env={**os.environ, "MAXWELL_HOME": str(h), "PATH": f"{gh.parent}:{os.environ['PATH']}"})
        first = run(); self.assertEqual(first.returncode, 1, first.stdout + first.stderr); self.assertEqual(run().returncode, 0, "记下位置以后照常")

    def test_整段历史从头看_先认对照的key_名单空了要停(self):
        import public_check as pc
        with tempfile.TemporaryDirectory(dir=HOME) as d:
            sh(d, "git", "init", "-q", "-b", "main"); (pathlib.Path(HOME) / "data/index").mkdir(parents=True, exist_ok=True); self.scan("先建词表")
            for k in ("allowFilter", "allowAnySHA1InWant"): sh(d, "git", "config", f"uploadpack.{k}", "true")
            for text in ("干净\n", "某公司\n", "干净\n"): (pathlib.Path(d) / "a.md").write_text(text); sh(d, "git", "add", "."); sh(d, "git", *self.WHO, "commit", "-qm", "x")
            url = f"file://{d}"; pc.SEEN.write_text(json.dumps({"one": pc.tips(url)}))
            with unittest.mock.patch.object(pc, "public_repos", lambda o: {"one": (url, False), "two": (url, False)}), contextlib.redirect_stdout(io.StringIO()):
                look = lambda *a: [h.split("@")[0] for t in pc.recent(*a) for h in pc.scan(*t, pc.rules())]
                self.assertEqual(look("x"), ["two/a.md"], "看过的不再看"); self.assertEqual(look("x/one", True), ["one/a.md"], "加了又删的，历史里还在")
                with self.assertRaisesRegex(SystemExit, "没有公开的 三"): look("x/三", True)
                for broken in ([], [r for r in pc.secrets() if r[0] != pc.NAMED]):
                    with unittest.mock.patch.object(pc, "secrets", lambda: broken), self.assertRaisesRegex(SystemExit, "对照的 key 没认全"): look("x", True)
        with unittest.mock.patch.object(pc.subprocess, "run", return_value=types.SimpleNamespace(returncode=0, stdout="", stderr="")), self.assertRaisesRegex(SystemExit, "一个公开仓库都没列出来"): pc.public_repos("x")

    def test_整段历史扫完一个记一个_停了接着来(self):
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); h, gh, listed = d / "home", d / "bin/gh", d / "repos.json"
        key = "ghp_" + "".join(f"{c}{i * 7 % 10}" for i, c in enumerate("qzrmtkvwhjgupndxsb"))
        (h / "data").mkdir(parents=True); (h / "data/private-terms.txt").write_text("某公司\n"); (h / "data/private-notes.md").write_text(NOTE)
        for name in ("one", "two"):
            up = d / name; up.mkdir(); sh(up, "git", "init", "-q", "-b", "main"); (up / "a.txt").write_text(key + "\n"); sh(up, "git", "add", "."); sh(up, "git", *self.WHO, "commit", "-qm", "x")
            for k in ("allowFilter", "allowAnySHA1InWant"): sh(up, "git", "config", f"uploadpack.{k}", "true")
        gh.parent.mkdir(); gh.write_text(f"#!{sys.executable}\nimport json\nfor n, u in json.load(open({str(listed)!r})).items(): print(json.dumps([n, u, False]))\n"); gh.chmod(0o755)
        stop = d / "stop.py"; stop.write_text(f"""import runpy, signal, sys
class Out:
    def write(self, text):
        sys.__stdout__.write(text)
        if "one/a.txt@" in text: signal.raise_signal(signal.SIGINT)
    def flush(self): sys.__stdout__.flush()
if __name__ == "__main__":
    sys.stdout, sys.argv = Out(), [{str(SCAN)!r}, "--history", "x"]; runpy.run_path({str(SCAN)!r}, run_name="__main__")
""")
        listed.write_text(json.dumps({n: f"file://{d / n}" for n in ("one", "two")}))
        def run(*more, script=(str(SCAN), "--history", "x")):
            r = subprocess.run([sys.executable, "-I", *script, *more], capture_output=True, text=True, env={**os.environ, "MAXWELL_HOME": str(h), "PATH": f"{gh.parent}:{os.environ['PATH']}"})
            return r.returncode, r.stdout + r.stderr, [n for n in ("one", "two") if f"\n{n}/a.txt@" in "\n" + r.stdout]
        done = lambda: sorted(json.loads((h / "data/index/public-history.json").read_text()))
        code, out, shown = run(script=(str(stop),)); self.assertNotEqual(code, 0); self.assertEqual((shown, done()), (["one"], ["x/one"]), out)
        tip = subprocess.run(["git", "-C", str(d / "two"), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(); obj = d / "two/.git/objects" / tip[:2] / tip[2:]; obj.rename(d / "aside")  # 分支列得出、拉不下来
        code, out, shown = run(); self.assertEqual((code, shown, done()), (1, [], ["x/one"]), out); self.assertIn("没看成 two", out); self.assertIn("以前有命中的：one（1 处）", out); (d / "aside").rename(obj)
        code, out, shown = run(); self.assertEqual((code, shown, done()), (1, ["two"], ["x/one", "x/two"]), out)
        code, out, shown = run("--again"); self.assertEqual((code, shown), (1, ["one", "two"]), out)

    def account(self):
        """假账号名下一个公开仓库 one。回 (Bot 家目录, 提交并删文件, 用某份扫描脚本扫一次整段历史)。"""
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); h, gh, up = d / "home", d / "bin/gh", d / "one"
        (h / "data").mkdir(parents=True); (h / "data/private-terms.txt").write_text("某公司\n"); (h / "data/private-notes.md").write_text(NOTE); up.mkdir(); sh(up, "git", "init", "-q", "-b", "main")
        for k in ("allowFilter", "allowAnySHA1InWant"): sh(up, "git", "config", f"uploadpack.{k}", "true")
        gh.parent.mkdir(); gh.write_text(f"#!{sys.executable}\nimport json\nprint(json.dumps(['one', 'file://{up}', False]))\n"); gh.chmod(0o755)
        def commit(files={}, drop=()):
            for n, body in files.items(): (up / n).write_text(body)
            for n in drop: (up / n).unlink()
            sh(up, "git", "add", "-A"); sh(up, "git", *self.WHO, "commit", "-qm", "x")
        def run(script=SCAN):
            r = subprocess.run([sys.executable, "-I", str(script), "--history", "x"], capture_output=True, text=True, env={**os.environ, "MAXWELL_HOME": str(h), "PATH": f"{gh.parent}:{os.environ['PATH']}"})
            return r.returncode, r.stdout + r.stderr
        return h, commit, run

    def test_整段历史_有过命中的仓库又有新提交_重跑照样点名(self):
        _, commit, run = self.account(); key = "ghp_" + "".join(f"{c}{i * 7 % 10}" for i, c in enumerate("qzrmtkvwhjgupndxsb"))
        commit({"a.txt": key + "\n", "b.txt": "x\n"}); code, out = run(); self.assertEqual(code, 1, out); self.assertIn("one/a.txt@", out)
        commit(drop=["a.txt"])
        for _ in range(2):  # 有新提交的这次，和之后没有新推送的那次
            code, out = run(); self.assertEqual(code, 1, out); self.assertIn("以前有命中的：one（1 处）", out)

    def test_整段历史_换了词表规则或脚本_记过的作废(self):
        h, commit, run = self.account(); commit({"a.txt": "现编词甲，Marigold Abacus，zq-734219。\n"}); said = "扫描规则换过了"
        code, out = run(); self.assertEqual(code, 0, out); code, out = run(); self.assertEqual(code, 0, out); self.assertNotIn(said, out); self.assertIn("没有新推送", out)
        for name, body in (("private-terms.txt", "某公司\n现编词甲\n"), ("private-patterns.txt", "zq-[0-9]{6}\n"), ("private-notes.md", NOTE.replace("。", "、Marigold Abacus。"))):
            f = h / "data" / name; old = f.read_text() if f.exists() else None; f.write_text(body)
            code, out = run(); self.assertEqual(code, 1, out); self.assertIn(said, out); self.assertIn("one/a.txt@", out)
            f.unlink() if old is None else f.write_text(old); code, out = run(); self.assertEqual(code, 0, out)
        record = (h / "data/index/public-history.json").read_text(); self.assertRegex(json.loads(record)["x/one"]["rules"], r"^[0-9a-f]{64}$")
        for raw in ("某公司", "现编词甲", "zq-", "Zorblat", "ghp_"): self.assertNotIn(raw, record)
        newer = h / "public_check.py"; newer.write_text(SCAN.read_text() + "\n# 升级过的脚本\n")  # 脚本自带的规则也算在指纹里
        code, out = run(newer); self.assertEqual(code, 0, out); self.assertIn(said, out)

    def test_停用的仓库跳过_不点名(self):
        import public_check as pc
        no = types.SimpleNamespace(returncode=128, stdout="", stderr="要登录")
        with unittest.mock.patch.object(pc.subprocess, "run", return_value=no), unittest.mock.patch.object(pc.time, "sleep"):
            with site(lambda p: (401, {}, b"Repository 'a/b' is disabled.")) as (u, _): self.assertIsNone(pc.tips(u + "b.git"))
            with site(lambda p: (401, {}, b"Repository not found.")) as (u, _), self.assertRaises(SystemExit): pc.tips(u + "b.git")
        out = io.StringIO(); pc.SEEN.parent.mkdir(parents=True, exist_ok=True); pc.SEEN.write_text(json.dumps({"停掉的": {"refs/heads/main": "旧"}}))
        with unittest.mock.patch.object(pc, "public_repos", lambda o: {n: (n, False) for n in ("停掉的", "好的")}), unittest.mock.patch.object(pc, "tips", lambda u: None if u == "停掉的" else {"refs/heads/main": "新"}), unittest.mock.patch.object(pc, "fresh", lambda *a: []), contextlib.redirect_stdout(out): list(pc.recent("x"))
        self.assertIn("公开仓库 1 个", out.getvalue()); self.assertNotIn("停掉的", out.getvalue()); self.assertEqual((pc.recent.bad, list(pc.recent.now)), ({}, ["好的"]))

    def test_不在词表里的措辞也拦(self):
        for text in ("仅限内" + "部传阅", "internal-onl" + "y"): self.assertEqual(self.scan(text)[0], 1, text)

    def test_自己配的正则也用上_命中不显示原文(self):
        f = pathlib.Path(HOME) / "data/private-patterns.txt"; self.addCleanup(f.unlink); f.write_text("# 注释\n甲方[^\\n]{0,4}合同\n\n甲[0-9]{2}乙\n")
        for text, seen in (("这是甲方那份合同", "那份"), ("见甲20乙那页", "甲20乙"), ("甲07乙", "甲07乙")):
            code, out = self.scan(text); self.assertEqual(code, 1, text); self.assertIn("自己配的写法", out); self.assertNotIn(seen, out)
        for text in ("这是注释", "甲201乙", "甲2乙"): self.assertEqual(self.scan(text)[0], 0, text)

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
            (wt / "new.md").write_text("干净\n"); (wt / ".env").write_text("K=某公司\n"); (wt / "p.png").write_text("x"); sh(wt, "git", "add", "-f", "."); sh(wt, "git", "-c", "user.name=a", "-c", "user.email=a@某公司.com", "commit", "-qm", "y")
            run = lambda *a: subprocess.run([sys.executable, "-I", str(SCAN), *a], capture_output=True, text=True, env=os.environ).stdout.splitlines()
            self.assertEqual([l.split("  ")[:2] for l in run("--git", str(wt), "--base", "origin/main")], [["提交人:1", "词表里的词"], [".env", "不能打开的文件"], ["有 1 份没扫："], ["p.png", "没扫"]])
            self.assertEqual([l.split("  ")[:2] for l in run("--published", str(wt))], [["old.md:1", "词表里的词"]])

    WHO = ("-c", "user.name=a", "-c", "user.email=a@b.c")

    def test_推送前一个提交一个提交地看_藏不住(self):
        with tempfile.TemporaryDirectory(dir=HOME) as d:
            up, wt = pathlib.Path(d) / "up", pathlib.Path(d) / "wt"; up.mkdir(); sh(up, "git", "init", "-q", "-b", "main")
            (up / "old.md").write_text("某公司的旧文档\n第二行\n"); sh(up, "git", "add", "."); sh(up, "git", *self.WHO, "commit", "-qm", "x"); sh(d, "git", "clone", "-q", str(up), str(wt))
            def put(why, **new):
                for name, body in new.items(): (wt / f"{name}.md").write_bytes(body if isinstance(body, bytes) else body.encode())
                sh(wt, "git", "add", "-A"); sh(wt, "git", *self.WHO, "commit", "-qm", why)
            def look():
                r = subprocess.run([sys.executable, "-I", str(SCAN), "--git", str(wt), "--base", "origin/main"], capture_output=True, text=True, env=os.environ); self.assertEqual(r.stderr, ""); return [re.sub("@[0-9a-f]{9}", "", l.split("  ")[0]) for l in r.stdout.splitlines() if "词表里的词" in l]
            for k, v in (("log.showRoot", "false"), ("log.showSignature", "true"), ("color.ui", "always")): sh(wt, "git", "config", k, v)  # 主人自己的 git 设置不能让它少看
            sh(wt, "git", "mv", "old.md", "new.md"); put("挪地方", other="第一行\n"); self.assertEqual(look(), [], "只是挪了地方，不算新增")
            put("加上", a="干净\n\n某公司的新东西\n"); put("又删掉", a="干净\n"); self.assertEqual(look(), ["a.md:3"], "加了又删，历史里还在；行号是那个提交里的")
            (wt / ".gitattributes").write_text("*.md binary\n")
            put("各种藏法", b="++ 某公司\n", c="x\x0c某公司\n", d="x\u2028某公司\r某公司\n", e=b"x\0\n" + "某公\0司\n".encode()); self.assertEqual(look()[1:], ["b.md:1", "c.md:1", "d.md:1", "e.md:2"])
            sh(wt, "git", "checkout", "-q", "-b", "side", "HEAD~1"); put("旁边", f="旁边\n"); sh(wt, "git", "checkout", "-q", "-"); sh(wt, "git", *self.WHO, "merge", "-q", "--no-commit", "side"); put("合并时手改", f="旁边\n某公司\n"); self.assertEqual(look()[-1], "f.md:2")
            sh(wt, "git", "checkout", "-q", "--orphan", "root"); sh(wt, "git", "rm", "-qrf", "."); put("另起一根", g="某公司\n"); self.assertEqual(look(), ["g.md:1"])

    PNG, AV = b"\x89PNG\r\n\x1a\n" + bytes(range(256)), b"\0\0\0\x18ftypmp42\0\0\0\0mp42isom" + bytes(range(200)) * 9

    @staticmethod
    def blob(raw): return hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()

    def seen(self, got):
        """几段字扫出来的命中，去掉提交号和 blob 号，排好序。"""
        import public_check as pc
        return sorted({re.sub(r"@[0-9a-f]{9}|，请主人看|  blob [0-9a-f]{40}", "", h) for t in got for h in pc.scan(*t, self.RULES)})

    def pushes(self, base, *steps, cleared=(), keys=()):
        """现建一个仓库：base 是远端已有的（分支 base），steps 一笔一笔接着提交，内容写 None 的删掉。cleared 里的内容登记进放行名单，keys 原样写进名单。
        回 (仓库, 推送前扫出来的, 直接给最后那些文件扫出来的)。"""
        import public_check as pc
        at = pathlib.Path(tempfile.mkdtemp(dir=HOME)) / "repo"; at.mkdir(); sh(at, "git", "init", "-q", "-b", "main")
        for k in ("allowFilter", "allowAnySHA1InWant"): sh(at, "git", "config", f"uploadpack.{k}", "true")
        for i, step in enumerate((base, *steps)):
            for n, raw in step.items(): (at / n).unlink() if raw is None else (at / n).write_bytes(raw)
            sh(at, "git", "add", "-A"); sh(at, "git", *self.WHO, "commit", "-qm", "x", "--allow-empty")
            if not i: sh(at, "git", "branch", "base")
        listed = at.parent / "cleared.json"; listed.write_text(json.dumps(dict.fromkeys([*map(self.blob, cleared), *keys], "看过")))
        patch = unittest.mock.patch.object(pc, "CLEARED", listed); patch.start(); self.addCleanup(patch.stop)
        return at, self.seen(pc.from_git(at, "base")), self.seen((pathlib.Path(n).name, t) for n, t in pc.files(x for x in at.iterdir() if x.is_file()))

    def test_音视频登记过_远端已有_也照拦(self):
        import public_check as pc
        old, new = self.AV, self.AV + b"new"; named = lambda *names: [f"{n}  没扫  {pc.MEDIA}" for n in names]
        _, pushed, given = self.pushes({"old.mp4": old}, {"copy.mp4": old, "clip.mp3": new, "clip.MP4": new}, cleared=[old, new])
        self.assertEqual(pushed, named("clip.MP4", "clip.mp3", "copy.mp4")); self.assertEqual(given, named("clip.MP4", "clip.mp3", "copy.mp4", "old.mp4"))

    def test_放行名单只认40位小写的blob号(self):
        import public_check as pc
        i, named = self.blob(self.PNG), [f"q.png  没扫  {pc.MEDIA}"]
        self.assertEqual(self.pushes({}, {"q.png": self.PNG}, keys=[i.upper(), i[:39], i[:7], i + "0", f" {i}", "q.png"])[1:], (named, named)); self.assertEqual(pc.cleared_blobs(), set())
        self.assertEqual(self.pushes({}, {"q.png": self.PNG}, keys=[i])[1:], ([], [])); self.assertEqual(pc.cleared_blobs(), {i})

    def test_远端已有的图挪地方不拦_内容一变就拦(self):
        import public_check as pc
        self.assertEqual(self.pushes({"r.png": self.PNG}, {"r.png": None, "moved.png": self.PNG})[1], []); self.assertEqual((pc.pushed.remote, pc.pushed.cleared), (1, 0))
        self.assertEqual(self.pushes({"r.png": self.PNG}, {"r.png": self.PNG + b"x"})[1], [f"r.png  没扫  {pc.MEDIA}"])

    def test_登记过的假图当文字扫(self):
        fake = "第一行\n某公司\n".encode()
        for got in self.pushes({}, {"f.png": fake}, cleared=[fake])[1:]: self.assertEqual(got, ["f.png:2  词表里的词  （3 个字符，第 1 列，不显示）"])

    def test_中间一笔带过没看过的图_后来删了换了也拦(self):
        import public_check as pc
        for last in (None, self.PNG): self.assertEqual(self.pushes({}, {"q.png": self.PNG + b"not seen"}, {"q.png": last}, cleared=[self.PNG])[1], [f"q.png  没扫  {pc.MEDIA}"])

    def account_of(self, at):
        """假账号 x 名下只有 at 这一个公开仓库 one，看到哪了都从头记起。对照的 key 不试：它是随机的，偶尔撞上占位词。"""
        import public_check as pc
        for k in ("SEEN", "HISTORY"): (at.parent / k).write_text("{}")
        for k, v in {"SEEN": at.parent / "SEEN", "HISTORY": at.parent / "HISTORY", "control": lambda: None, "public_repos": lambda o: {"one": (f"file://{at}", False)}}.items(): patch = unittest.mock.patch.object(pc, k, v); patch.start(); self.addCleanup(patch.stop)

    def test_本机放行名单只管本机推送_扫别人推的照样点名(self):
        import public_check as pc
        fake, hit = "某公司\n".encode(), "f.png:1  词表里的词  （3 个字符，第 1 列，不显示）"
        at, *mine = self.pushes({}, {"p.png": self.PNG, "f.png": fake}, cleared=[self.PNG, fake]); self.assertEqual(mine, [[hit]] * 2, "本机推送放行真图")
        self.account_of(at)
        with contextlib.redirect_stdout(io.StringIO()):
            for whole in (False, True): self.assertEqual(self.seen(pc.recent("x", whole)), [f"one/{hit}", f"one/p.png  没扫  {pc.MEDIA}"], "--history" if whole else "--recent")

    def test_整段历史_放行名单一变就从头扫(self):
        import public_check as pc
        at, *_ = self.pushes({}, {"a.txt": b"x\n"}); self.account_of(at); one, two, three = ("0" * 39 + c for c in "123")
        def scanned(*keys):
            """换上这份名单跑一遍 --history，照命令行那样记下来。回这一遍扫了哪几个仓库。"""
            pc.CLEARED.write_text(json.dumps(dict.fromkeys(keys, "看过")))
            with contextlib.redirect_stdout(io.StringIO()): got = {n: tips for n, _, tips in pc.by_repo("x", True)}
            pc.keep(pc.HISTORY, pc.recent.done | {f"x/{n}": {"tips": tips, "hits": 0, "rules": pc.recent.rules} for n, tips in got.items()}); return [*got]
        self.assertEqual([scanned(one, two), scanned(two, one), scanned(two), scanned(two), scanned(three)], [["one"], [], ["one"], [], ["one"]], "头一遍、没动、撤一条、没动、换一条")

    def test_认得的图片扩展名_真图登记了才放行_假的登记了也拦(self):
        import public_check as pc, struct
        box = lambda major, *more, rest=b"\0\0\0\x08meta": struct.pack(">I", 16 + 4 * len(more)) + b"ftyp" + major + b"\0" * 4 + b"".join(more) + rest
        tif = lambda mark, e, at=8: mark + struct.pack(e + "I", at) + struct.pack(e + "HHHIHHI", 1, 256, 3, 1, 1, 0, 0)
        bmp = lambda size=58: b"BM" + struct.pack("<IIIIiiHHIIiiII", size, 0, 54, 40, 1, 1, 1, 24, 0, 4, 0, 0, 0, 0) + b"\x1e\x9c\xc8\0"
        ico = lambda at=22: struct.pack("<HHHBBBBHHII", 0, 1, 1, 1, 1, 0, 0, 1, 32, len(self.PNG), at) + self.PNG
        icns = lambda more=0: b"icns" + struct.pack(">I", 16 + len(self.PNG) + more) + b"ic07" + struct.pack(">I", 8 + len(self.PNG)) + self.PNG
        real = {"a.png": self.PNG, "a.jpg": b"\xff\xd8\xff\xe0" + self.PNG, "a.jpeg": b"\xff\xd8\xff\xe1" + self.PNG, "a.gif": b"GIF89a" + self.PNG, "a.webp": b"RIFF\x40\1\0\0WEBP" + self.PNG, "a.avif": box(b"avif", b"mif1", b"miaf"), "a.heic": box(b"heic", b"mif1"), "b.heic": box(b"mif1", b"mif1", b"heic"),
                "a.bmp": bmp(), "a.tif": tif(b"II*\0", "<"), "a.tiff": tif(b"MM\0*", ">"), "a.ico": ico(), "a.icns": icns()}
        word = "说明 某公司".encode()
        fake = {f"text.{n.partition('.')[2]}": word for n in real} | {"video.heic": self.AV, "video.avif": self.AV.replace(b"mp42", b"isom"), "moving.avif": box(b"avis", b"avif", b"msf1"), "moving.heic": box(b"heic", b"mif1", rest=b"\0\0\0\x08meta\0\0\1\0mpvd" + self.AV), "text2.heic": b"\0\0\0\x10ftyp" + word,
                "text2.bmp": b"BM " + word, "short.bmp": bmp(59) + word, "text2.icns": b"icns " + word, "short.icns": icns(1) + word, "text2.tif": b"II*\0" + word, "far.tiff": tif(b"MM\0*", ">", 99) + word, "text2.ico": b"\0\0\1\0\1\0" + word, "far.ico": ico(999) + word}
        missing = [x for x in re.search(r"\(\?:(.+)\)\$$", pc.PICTURE.pattern)[1].split("|") if not any(re.fullmatch(x, n.partition(".")[2]) for n in real)]; self.assertEqual(missing, [], "PICTURE 添了扩展名，is_picture_bytes 要认得，这里也要添一份真图")
        self.assertEqual([n for n, raw in real.items() if not pc.is_picture_bytes(raw)], []); self.assertEqual([n for n, raw in fake.items() if pc.is_picture_bytes(raw)], [])
        for files, cleared, want in ((real, real, []), (real, {}, sorted(real)), (fake, fake, sorted(fake))):
            for got in self.pushes({}, files, cleared=cleared.values())[1:]: self.assertEqual(sorted({re.split(":|  ", h)[0] for h in got}), want)

    def test_每周只报新推送的_分支tag和PR都看_新仓库从头看_fork只看多出来的_断了下次重看(self):
        import public_check as pc
        (pathlib.Path(HOME) / "data/index").mkdir(parents=True, exist_ok=True); (pathlib.Path(HOME) / "data/private-terms.txt").write_text("某公司\n")
        with tempfile.TemporaryDirectory(dir=HOME) as d:
            repos, up = {}, {}
            def put(name, text, say="x"):
                r = pathlib.Path(d) / name; new = not r.exists(); r.mkdir(exist_ok=True); repos[name] = (f"file://{r}", name in up)
                if new: sh(r, "git", "init", "-q", "-b", "main")
                for k in ("allowFilter", "allowAnySHA1InWant"): sh(r, "git", "config", f"uploadpack.{k}", "true")
                (r / "a.md").write_text(text); sh(r, "git", "add", "."); sh(r, "git", *self.WHO, "commit", "-qm", say); return r
            def ahead(owner, n, tip): return subprocess.run(["git", "-C", f"{d}/{n}", "rev-list", tip, "^" + up[n]], capture_output=True, text=True).stdout.split()
            real = pc.public_repos, pc.ahead; pc.public_repos, pc.ahead = lambda owner: repos, ahead
            try:
                look = lambda: [re.sub("@[0-9a-f]{9}", "", h.split("  ")[0]) for t in list(pc.recent("x")) for h in pc.scan(*t, pc.rules())]
                keep = lambda: pc.SEEN.write_text(json.dumps(pc.recent.now))
                put("one", "某公司的旧文档\n"); pc.SEEN.unlink(missing_ok=True)
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(look(), []); keep()
                    put("one", "某公司的旧文档\n某公司的新东西\n"); one = put("one", "某公司的旧文档\n"); put("two", "某公司\n")
                    first = look()
                    self.assertEqual(first, ["one/a.md:2", "two/a.md:1"])
                    self.assertEqual(look(), first); keep()
                    self.assertEqual(look(), [])
                    sh(one, "git", "checkout", "-q", "-b", "某公司的分支"); put("one", "PR 里的某公司\n"); sh(one, "git", "update-ref", "refs/pull/7/head", "HEAD"); sh(one, "git", "checkout", "-q", "main"); sh(one, "git", "branch", "-qD", "某公司的分支")
                    self.assertEqual(look(), ["one/a.md:1"], "分支删了，PR 里还拉得到"); keep()
                    sh(one, "git", *self.WHO, "tag", "-a", "v1", "-m", "给某公司的版本"); self.assertEqual(look(), ["one/tag 说明:1"])
                    keep(); sh(one, "git", "tag", "某公司"); self.assertEqual(look(), ["one/分支和 tag 的名字:1"]); keep()
                    theirs = put("theirs", "某公司\n"); repos.pop("theirs"); up["mine"] = subprocess.run(["git", "-C", str(theirs), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(); sh(d, "git", "clone", "-q", str(theirs), f"{d}/mine")
                    repos["mine"] = (f"file://{d}/mine", True); self.assertEqual(look(), []); put("mine", "某公司\n第二行又提某公司\n"); self.assertEqual(look(), ["mine/a.md:2"])
            finally: pc.public_repos, pc.ahead = real

    def test_读分支断一次会重试_一直断就停(self):
        import public_check as pc
        from types import SimpleNamespace as NS
        from unittest import mock
        down, up = NS(returncode=128, stdout="", stderr="断了"), NS(returncode=0, stdout="abc\trefs/heads/main\n", stderr="")
        with mock.patch.object(pc.time, "sleep"):
            for first in (down, subprocess.TimeoutExpired("git", 20)):  # 断了和卡住都算
                with mock.patch.object(pc.subprocess, "run", side_effect=[first, up]): self.assertEqual(pc.tips("https://x/one.git"), {"refs/heads/main": "abc"})
            with mock.patch.object(pc.subprocess, "run", return_value=down), self.assertRaisesRegex(SystemExit, "三次都读不到.*断了"):
                pc.tips("https://x/one.git")

    def test_一个仓库没看成_点名它_别的照看_它的位置不往前挪(self):
        import public_check as pc
        (pathlib.Path(HOME) / "data/index").mkdir(parents=True, exist_ok=True); pc.SEEN.write_text(json.dumps({"坏": {"refs/heads/main": "旧"}, "断": {"refs/heads/main": "旧"}, "好": {"refs/heads/main": "旧"}}))
        def tips(url):
            if url in ("坏", "没见过"): raise SystemExit("试了三次都读不到")
            return {"refs/heads/main": "新"}
        def fresh(owner, n, *a):
            if n == "断": raise SystemExit("git fetch 失败")
            return [("a.md", "某公司")]
        out = io.StringIO()
        with unittest.mock.patch.object(pc, "public_repos", lambda o: {n: (n, False) for n in ("坏", "断", "好", "没见过")}), unittest.mock.patch.object(pc, "tips", tips), unittest.mock.patch.object(pc, "fresh", fresh), contextlib.redirect_stdout(out): got = list(pc.recent("x"))
        self.assertEqual(got, [("好/a.md", "某公司")]); self.assertEqual({n: r["refs/heads/main"] for n, r in pc.recent.now.items()}, {"坏": "旧", "断": "旧", "好": "新"})
        for text in ("没看成 坏：试了三次都读不到", "没看成 断：git fetch 失败", "没看成 没见过"): self.assertIn(text, out.getvalue())


class Place(unittest.TestCase):
    """主人定的：资产都收在家目录。脚本和说明里点到的外部路径只许是下面几处，多一处就算散出去了。
    法器（skills/arsenal/）不归这条管：别人也能单独装，各有自己的状态目录（~/.vibe-stock/ 一类）。"""
    OK = (".claude/projects",  # 只读：算 worker 花了多少
          "Documents/video", "Library/Application",  # 只读：视频成片和配音素材的原件
          ".local/share/attention",  # 只放程序：简报那两个第三方工具、收 PDF 的转换环境
          ".local/share/uv/python")  # 只读：简报第三方工具用的 Python
    # 单个文件的放行，只认这个文件：Session 标题脚本改的是 coding-proxy 自己的库，撤回用的旧标题带公司项目名、不能进家目录；各个 Bot 的名字只读（主人 2027-01-02 点头）
    ONLY = {"action/scripts/session_titles.py": (".coding-proxy", ".orca/bots"),
            "action/references/patrol.md": (".coding-proxy/title-undo",),
            # 每天的工具升级：读这几处的清单，删 .trash 和插件 cache 里没装着的旧版本；只有升级后 SKILL.md 丢了才写回技能目录和锁文件（主人 2027-01-02 在事项 209 放行的就这五处）
            "action/scripts/tooling.py": (".claude/plugins", ".claude/skills", ".claude.json", ".agents/.skill-lock.json", ".agents/skills")}
    OUTSIDE = re.compile(r"""(?:~/|\$HOME/|/Users/[^/\s]+/|\.home\(\) / ["'])([^\s"'`）)，。；]+)""")

    def test_家目录外只碰说好的几处(self):
        bad = []
        for f in SKILLS.rglob("*"):
            if f.suffix not in (".py", ".md", ".json") or {"_evals", "arsenal"} & set(f.parts[len(SKILLS.parts):]): continue
            for m in re.findall(r"""(?:~/|\$HOME/|/Users/[^/\s]+/|\.home\(\) / ["'])([^\s"'`）)，。；]+)""", f.read_text()):
                if not m.startswith(self.OK + self.ONLY.get(f.relative_to(SKILLS).as_posix(), ())): bad.append(f"{f.relative_to(SKILLS)}：{m}")
        self.assertEqual(bad, [])

    def test_工具升级放行的五处_只认它自己_别的脚本碰到照样红(self):
        """输入：另一个脚本里逐个写上放行的五处，再写 tooling.py 自己。期望：别的脚本五处全红；只认这一个文件，同目录的也不行；tooling.py 自己是绿的。"""
        five = self.ONLY["action/scripts/tooling.py"]
        self.assertEqual(len(five), 5)
        for path in five:
            for other in ("action/scripts/other.py", "action/scripts/tooling/parts.py", "action/references/tooling-automation.txt"):
                text = f'pathlib.Path.home() / "{path}"\n'; self.assertEqual(re.findall(self.OUTSIDE, text), [path]); self.assertFalse(re.findall(self.OUTSIDE, text)[0].startswith(self.OK + self.ONLY.get(other, ())), (other, path))
            self.assertTrue(five[0].startswith(path) or path in self.OK or path in five)
        text = (SKILLS / "action/scripts/tooling.py").read_text(); self.assertTrue(all(m.startswith(self.OK + five) for m in re.findall(self.OUTSIDE, text)))


class Wiki(unittest.TestCase):
    """发布 Wiki：只带白名单里的文章，关在沙箱里，点过头的那一份才能推。"""
    def setUp(self): self.d = pathlib.Path(tempfile.mkdtemp(dir=HOME))

    def put(self, path, text="x"):
        f = self.d / path; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(text if isinstance(text, bytes) else text.encode()); return f

    PNG = b"\x89PNG\r\n\x1a\nx"

    def library(self, **more):
        self.put("corpus/a/doc.md", "# 甲\n\n![图](assets/p1.png)\n\n# 补页（转换时丢了 1 页）\n\n原样文字\n"); self.put("corpus/a/assets/p1.png", self.PNG); self.put("corpus/b/doc.md", "没进白名单")
        doc = {"path": "paper/a-pdf", "title": "甲", "position": 1, "entry_id": "e1", "document_id": "d1", "corpus": "a", "source_url": "https://example.com/a", "license": "CC BY 4.0", **more}
        self.put("data/wiki.json", json.dumps({"pub": {"id": "p", "slug": "wiki", "version": 1}, "dirs": [{"path": "paper", "label": "论文", "position": 1}], "docs": [doc]}))
        self.put("data/graph.json", json.dumps({"version": 1, "nodes": [], "edges": [], "truncated": False, "totalEntities": 0}))
        return wiki.wiki_library.build(self.d / "data", self.d / "corpus", self.d / "out")

    def test_只带白名单里的文章和用到的图(self):
        self.assertEqual(self.library(), 1); got = {f.relative_to(self.d / "out").as_posix() for f in (self.d / "out").rglob("*") if f.is_file()}
        self.assertEqual(got, {"_publication_.json", "graph.json", "paper/_category_.json", "paper/a-pdf.md", "assets/d1/p1.png"}); text = (self.d / "out/paper/a-pdf.md").read_text()
        self.assertIn("/assets/d1/p1.png", text); self.assertNotIn("原样文字", text); self.assertIn('source_url: "https://example.com/a"', text)

    def test_只放摘要的_正文和图都不带(self):
        self.library(license=None, summary="讲甲的，三句话。"); got = {f.relative_to(self.d / "out").as_posix() for f in (self.d / "out").rglob("*") if f.is_file()}; text = (self.d / "out/paper/a-pdf.md").read_text()
        self.assertEqual(got, {"_publication_.json", "graph.json", "paper/_category_.json", "paper/a-pdf.md"}); self.assertTrue(text.endswith("# 甲\n\n讲甲的，三句话。\n\n[读原文](https://example.com/a)\n"), text); self.assertIn('document_id: "d1"', text)

    def test_没写许可也没写摘要的_停下来点名(self):
        for more in ({"license": None}, {"license": ""}, {"license": None, "summary": "只有摘要，没有原文网址", "source_url": None}):
            with self.assertRaisesRegex(SystemExit, "这 1 条.*：a$"): self.library(**more)
        self.assertFalse((self.d / "out").exists())

    def test_少一张图就停(self):
        self.library(); (self.d / "corpus/a/assets/p1.png").unlink()
        with self.assertRaisesRegex(SystemExit, "p1.png"): wiki.wiki_library.build(self.d / "data", self.d / "corpus", self.d / "out2")

    def test_图只认这一篇自己的_别处的和不是图片的都停(self):
        self.library(); self.put("data/词表.txt", "某公司"); self.put("data/别处.png", self.PNG); (self.d / "corpus/a/assets/link.png").symlink_to(self.d / "data/别处.png"); self.put("corpus/a/assets/假的.png", "某公司")
        for n, ref in enumerate(("![图](assets/../../../data/词表.txt)", "![图](assets/../../../data/别处.png)", '<img alt="图" src="assets/../../b/doc.md">', "![图](assets/link.png)", "![图](assets/假的.png)")):
            self.put("corpus/a/doc.md", f"# 甲\n\n{ref}\n")
            with self.assertRaisesRegex(SystemExit, "不在它自己的 assets/ 里" if n < 4 else "不是图片"): wiki.wiki_library.build(self.d / "data", self.d / "corpus", self.d / f"o{n}")
            self.assertFalse((self.d / f"o{n}/assets").exists())

    def test_沙箱放行pnpm的锁目录_读和写都行_旁边的不行(self):
        root, locks, near = (self.d.resolve() / n for n in ("root", "locks", "near")); [p.mkdir() for p in (root, locks, near)]
        with unittest.mock.patch.object(wiki, "LOCKS", locks):
            for d, want in ((locks, 0), (near, 1)): self.assertEqual(int(wiki.boxed(root, "bash", "-c", f"echo 1 > '{d}/a' && cat '{d}/a'").returncode != 0), want, d)

    def test_临时目录成了软链接_下一条命令就不跑(self):
        (self.d / "别处").mkdir(); (self.d / "root").symlink_to(self.d / "别处")
        with self.assertRaisesRegex(SystemExit, "软链接"): wiki.boxed(self.d / "root", "bash", "-c", "echo 1 > x")
        self.assertEqual(list((self.d / "别处").iterdir()), [])

    def test_沙箱里有自己的home和tmp(self):
        root = self.d / "root"; root.mkdir(); self.assertEqual(wiki.boxed(root, "bash", "-c", 'echo 1 > "$HOME/a" && echo 1 > "$TMPDIR/b"').returncode, 0); self.assertTrue((root / "home/a").exists() and (root / "tmp/b").exists())

    def test_临时目录被换成链接_可写范围不跟着走(self):
        for d in ("else/home", "else/tmp"): (self.d / d).mkdir(parents=True)  # 先建好，让命令走到相对路径的写那一步；目录名用 ASCII，沙箱规则认不了中文转义
        (self.d / "root").symlink_to(self.d / "else")
        with unittest.mock.patch.object(wiki.pathlib.Path, "is_symlink", lambda p: False): r = wiki.boxed(self.d / "root", "bash", "-c", "echo 1 > x")
        self.assertNotEqual(r.returncode, 0); self.assertIn("x: Operation not permitted", r.stdout); self.assertFalse((self.d / "else/x").exists())

    def test_沙箱里写不到外面也看不到家目录(self):
        root = self.d / "root"; root.mkdir(); out = pathlib.Path(HOME).resolve() / "漏出来"; self.assertEqual(wiki.boxed(root, "bash", "-c", "echo 1 > in.txt").returncode, 0); self.assertTrue((root / "in.txt").exists())
        self.assertNotEqual(wiki.boxed(root, "bash", "-c", f"echo 1 > '{out}'").returncode, 0); self.assertFalse(out.exists())
        mine = next(p for p in (pathlib.Path.home() / n for n in (".zshrc", ".gitconfig", ".bash_profile")) if p.is_file()); r = wiki.boxed(root, "head", "-c", "1", mine); self.assertNotEqual(r.returncode, 0); self.assertIn("not permitted", r.stdout)

    def test_跟线上比的六样都认得出(self):
        for site, pages in {"new": {"": "首页", "a": "改过<img src='/i.png'><img src='/没有.png'>", "c": "<img src='https://raw.githubusercontent.com/ThreeFish-AI/negentropy/x/y.png'>不许出现的字", "d": "<img src='https://github.com/threefish-ai/Maxwell/raw/main/y.png'>"}, "live": {"": "首页", "a": "原来", "b": "旧的"}}.items():
            for p, body in pages.items(): self.put(f"{site}/{p}/index.html", f"<main>{body}</main><script>不算 {site}</script>")
        self.put("new/i.png"); got = wiki.compare(self.d / "new", self.d / "live", ["不许出现的字"])
        self.assertEqual((got["new"], got["gone"], got["changed"], got["lost"], len(got["remote"]), got["traces"], got["images"]), (["c", "d"], ["b"], ["a"], ["a  /没有.png"], 2, ["c  不许出现的字"], 4))

    JUMP = '''<!doctype html><html><head><meta charset="utf-8"><meta http-equiv="refresh" content="0; url=/x/new/#&#x6D4F;"><title>这一页搬走了</title></head><body><p>这一页搬走了。<a href="/x/new/">点这里</a></p></body></html>'''

    def test_自动跳转的旧网址单列一类_不算正文变了也不算新页面(self):
        for name, text in {"new/x/new": "<main>新页</main>", "new/x/old": self.JUMP, "new/x/never": self.JUMP, "new/x/same": self.JUMP, "live/x/new": "<main>新页</main>", "live/x/old": "<main>原来的正文</main>", "live/x/same": self.JUMP}.items(): self.put(f"{name}/index.html", text)
        got = wiki.compare(self.d / "new", self.d / "live", [])
        self.assertEqual((got["new"], got["gone"], got["changed"]), ([], [], []))
        self.assertEqual(got["jumps"], ["x/never → /x/new/#浏", "x/old → /x/new/#浏", "x/same → /x/new/#浏"])

    def test_要上站的内容整个扫_字段和页面以外的都算(self):
        (pathlib.Path(HOME) / "data").mkdir(exist_ok=True); (pathlib.Path(HOME) / "data/private-terms.txt").write_text("某公司\n")
        for name, body in {"entries/a.json": {"entry_slug": "a", "entry_title": "甲", "markdown_content": "干净", "author_name": "某公司"}, "entries/b.json": {"entry_slug": "b", "entry_description": "某公司"}, "graph.json": {"nodes": ["某公司"]}}.items(): self.put(f"content/{name}", json.dumps(body))
        self.put("content/p.png", self.PNG); hits, left = wiki.sweep(self.d / "content", {"x/a"}, wiki.public_check.rules())
        self.assertEqual([(k, h.split(":")[0]) for k, h in hits], [("新", "a"), ("旧", "b"), ("外", "content/graph.json")]); self.assertEqual([h.split("  ")[0].rsplit("/", 1)[1] for h in left], ["p.png"])

    def test_只有克隆那一条读得到本机克隆的git(self):
        calls = []
        with unittest.mock.patch.object(wiki, "boxed", lambda root, *c, **k: calls.append((c, k)) or types.SimpleNamespace(returncode=0, stdout="")): wiki.fetch(self.d, "源", "支", "/*")
        self.assertIn("--dissociate", calls[0][0]); self.assertEqual([k.get("read") for _, k in calls], [[wiki.LOCAL], None, None, None]); self.assertNotIn(wiki.LOCAL, wiki.READ)

    def test_来源是maxwell的main_借对象的是家里的裸仓库(self):
        self.assertEqual((wiki.SOURCE, wiki.BRANCH, wiki.LOCAL), ("https://github.com/ThreeFish-AI/maxwell.git", "main", (pathlib.Path(HOME) / "data/repos/maxwell.git").resolve()))

    def test_摘要只许段落链接强调代码_别的点名停下(self):
        for text, kind in (("讲甲的。\n\n| 列 | 列 |\n|---|---|\n| 1 | 2 |", "表格"), ("甲 | 乙\n--|--\n1 | 2", "表格"), ("见[维基](https://en.wikipedia.org/wiki/A_(b))。", "带括号的网址"), ("一个\\*星号。", "反斜杠转义"), ("见 <https://example.com/x>。", "<网址>"),
                             ("一行<br>又一行", "HTML"), ("![图](a.png)", "图片"), ("见[原书][1]。\n\n[1]: https://example.com/b", "引用式链接"), ("## 小标题\n\n正文", "标题"), ("标题\n===", "标题"), ("标题\n---", "标题"), ("- 一\n- 二", "列表"), ("> 引一句", "引用"), ("```python\nx\n```", "代码块"),
                             ("1. 一\n2. 二", "列表"), ("正文\n\n    缩进的代码", "代码块"), ("~~~\nx\n~~~", "代码块"), ("正文 <!-- 注释 -->", "HTML"), ("写信给 <who@example.com>。", "<网址>"), ("一行\\\n又一行", "反斜杠转义")):
            with self.assertRaisesRegex(SystemExit, f"摘要.*a（用了{kind}）"): self.library(license=None, summary=text)
            self.assertFalse((self.d / "out").exists(), kind)

    def test_摘要里的普通写法照收(self):
        self.library(license=None, summary="讲 **甲** 和 *乙* 的，~~删掉的~~，见 [原书](https://example.com/b) 和 `<https://example.com/代码里的>`、`](a(b`、`\\*`、`- 不是列表`（含括号，也有 C:\\路径），3 < 5，2026 - 2027。\n\n第二段，**加粗开头**。")

    def test_SVG不上站(self):
        self.library(); self.put("corpus/a/assets/p1.png", "<svg onload='x'>")
        with self.assertRaisesRegex(SystemExit, "SVG"): wiki.wiki_library.build(self.d / "data", self.d / "corpus", self.d / "out2")

    def test_站点仓库认发布脚本里写的(self):
        f = self.put("p.sh", 'WIKI_PAGES_REPO="${WIKI_PAGES_REPO:-https://github.com/a/b.git}"\nWIKI_PAGES_BRANCH="${WIKI_PAGES_BRANCH:-master}"\nPUSH_URL="$WIKI_PAGES_REPO"\n')
        self.assertEqual(wiki.target(f), ("https://github.com/a/b.git", "master"))

    def pending(self, **more):
        self.addCleanup(setattr, wiki, "PENDING", wiki.PENDING); wiki.PENDING = self.d / "pending"; self.put("pending/site/index.html"); self.put("pending/site/publish-stamp.txt", "s0")
        s = {"blocked": [], "source": "/没有这个仓库", "branch": "x", "commit": "0" * 40, **more}; s["digest"] = wiki.digest(wiki.PENDING / "site", s["source"], s["branch"], s["commit"])
        self.put("pending/state.json", json.dumps(s)); return s

    def test_不是点过头的那一份就不推(self):
        s = self.pending(); mark = s["digest"]
        with self.assertRaisesRegex(SystemExit, "指纹对不上"): wiki.push(Args(digest="别的", target="x"))
        with self.assertRaisesRegex(SystemExit, "克隆"): wiki.push(Args(digest=mark, target="x"))
        for k, v in {"source": "/换了一个", "branch": "y", "commit": "1" * 40}.items():
            self.put("pending/state.json", json.dumps(s | {k: v}))
            with self.assertRaisesRegex(SystemExit, "指纹对不上"): wiki.push(Args(digest=mark, target="x"))
        self.put("pending/state.json", json.dumps(s)); self.put("pending/site/index.html", "后来又改了")
        with self.assertRaisesRegex(SystemExit, "指纹对不上"): wiki.push(Args(digest=mark, target="x"))
        self.put("pending/state.json", json.dumps(s | {"blocked": ["找不到的图"]}))
        with self.assertRaisesRegex(SystemExit, "不能上线"): wiki.push(Args(digest=mark, target="x"))

    def test_不是默认来源的不给令牌(self):
        for source, branch in (("https://example.com/别人的.git", wiki.BRANCH), (wiki.SOURCE, "别的分支")):
            s = self.pending(source=source, branch=branch)
            with unittest.mock.patch.object(wiki.subprocess, "run", side_effect=AssertionError("去取令牌了")), self.assertRaisesRegex(SystemExit, "不是默认来源"): wiki.push(Args(digest=s["digest"], target=None))

    def test_推送失败时_令牌不打印(self):
        t = "ab12" * 3
        with self.assertRaises(SystemExit) as e: wiki.must(types.SimpleNamespace(returncode=1, stdout=f"fatal: https://u:{t}@x"), "推送", t)
        self.assertNotIn(t, str(e.exception)); self.assertIn("fatal", str(e.exception))

    def test_演练报告第一行写明来源_换了来源指纹就变(self):
        self.put("wiki/removed-ok.txt", ""); self.put("wiki/wiki.json", "{}")
        (pathlib.Path(HOME) / "data").mkdir(exist_ok=True); (pathlib.Path(HOME) / "data/private-terms.txt").write_text("某公司\n")
        def fetch(root, source, branch, *dirs, at=None):
            for name, body in {"apps/wiki/scripts/publish-wiki-pages.sh": 'WIKI_PAGES_REPO="${WIKI_PAGES_REPO:-https://x/a.git}"\nWIKI_PAGES_BRANCH="${WIKI_PAGES_BRANCH:-master}"\n', ".temp/wiki-pages-rehearsed/index.html": "<main>一样</main>", ".temp/wiki-pages-rehearsed/old/index.html": self.JUMP, "apps/wiki/content/entries/a.json": '{"entry_slug": "a", "entry_title": "甲"}'}.items(): (f := root / "src" / name).parent.mkdir(parents=True); f.write_text(body)
            return "c" * 40
        marks, ran, compared, shot = [], [], [], []
        for d in ("docs", "apps/wiki"): (self.d / "home" / d).mkdir(parents=True)
        with contextlib.ExitStack() as cx:
            for k, v in {"HOME": self.d / "home", "DATA": self.d / "wiki", "PENDING": self.d / "wiki/pending", "fetch": fetch, "same_as_home": compared.append, "images_as_home": shot.append, "boxed": lambda root, *c, **k: ran.append(" ".join(map(str, c))) or types.SimpleNamespace(returncode=0, stdout="")}.items(): cx.enter_context(unittest.mock.patch.object(wiki, k, v))
            cx.enter_context(unittest.mock.patch.object(wiki.wiki_library, "build", lambda *a: 1))
            for source, branch in ((wiki.SOURCE, wiki.BRANCH), ("https://example.com/别人的.git", "main")):
                _, out = quiet(wiki.rehearse, Args(source=source, branch=branch)); first = (self.d / "wiki/pending/report.md").read_text().splitlines()[0]; marks.append(out.split("指纹 ")[1][:12])
                for text in (first, out): self.assertIn(f"来源 {source} 的 {branch}，提交 ccccccccc", text); self.assertEqual("不是默认来源" in text, source != wiki.SOURCE)
                for head in ("## 扫到的词，在页面以外的内容里 0", "## 没扫的 0", "## 自动跳转的旧网址 1\n\n- old → /x/new/#浏\n", "## 正文变了的页面 0"): self.assertIn(head, (self.d / "wiki/pending/report.md").read_text())
            self.assertEqual((len(compared), len(shot)), (1, 1))  # 只有默认来源那一次跟家里比
            self.assertTrue(any(c.startswith("bash -c cd src/apps/wiki && pnpm install") for c in ran), ran)
            self.assertTrue(any(c.endswith("/src/apps/wiki/scripts/publish-wiki-pages.sh") for c in ran), ran)
            self.put("wiki/wiki.json", '{"stop": ["一样"]}'); code, out = quiet(wiki.rehearse, Args(source=wiki.SOURCE, branch=wiki.BRANCH)); self.assertEqual(code, 1); self.assertIn("不能上线：stop 列的字", out)
        self.assertNotEqual(*marks)


    def tree(self, at, files):
        for name, text in files.items(): self.put(f"{at}/{name}", text)

    def test_默认来源_家里还没有docs和网站程序就停(self):
        (self.d / "home").mkdir(); self.put("wiki/wiki.json", "{}")
        with unittest.mock.patch.object(wiki, "HOME", self.d / "home"), unittest.mock.patch.object(wiki, "DATA", self.d / "wiki"), unittest.mock.patch.object(wiki, "fetch", side_effect=AssertionError("去克隆了")):
            with self.assertRaisesRegex(SystemExit, "docs/、apps/wiki/.*repo.py pull"): wiki.rehearse(Args(source=wiki.SOURCE, branch=wiki.BRANCH))

    def test_家里的docs和网站程序要跟要发的提交一个文件不差(self):
        files = {"docs/a.md": "甲", "docs/.agents/b.md": "乙", "apps/wiki/x.ts": "x", "apps/wiki/.gitignore": "content/\n"}
        root, mine = self.d.resolve() / "root", self.d / "home"; self.tree("root/src", files); self.tree("home", files)
        for cmd in (("init", "-q"), ("add", "-A", "-f"), ("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x")): sh(root / "src", "git", *cmd)
        self.tree("home", {"apps/wiki/node_modules/p/i.js": "装的依赖", "apps/wiki/content/index.json": "生成的", "apps/wiki/out/index.html": "构建的", "apps/wiki/.next/c": "缓存", "docs/.DS_Store": "系统的", "apps/wiki/.env.local": "不读", "docs/__pycache__/a.pyc": "缓存"})
        with unittest.mock.patch.object(wiki, "HOME", mine):
            wiki.same_as_home(root)
            for change, want in ((lambda: self.put("home/docs/多的.md"), "家里多出来：docs/多的.md"), (lambda: (mine / "docs/a.md").unlink(), "家里少了：docs/a.md"), (lambda: self.put("home/apps/wiki/x.ts", "改过"), "内容不一样：apps/wiki/x.ts"), (lambda: self.put("home/docs/.agents/b.md", "丙"), "内容不一样：docs/.agents/b.md"),
                                 (lambda: (mine / "docs/链接").symlink_to("a.md"), "家里多出来：docs/链接"), (lambda: self.put("home/docs/x/content/y.md"), "家里多出来：docs/x/content/y.md"), (lambda: self.put("home/docs/.agents/多的.md"), "家里多出来：docs/.agents/多的.md"), (lambda: self.put("home/docs/x/out/y.md"), "家里多出来：docs/x/out/y.md")):
                change()
                with self.assertRaises(SystemExit) as e: wiki.same_as_home(root)
                self.assertIn(want, str(e.exception)); shutil.rmtree(mine); self.tree("home", files)

    SCRIPT = 'WIKI_PAGES_REPO="${WIKI_PAGES_REPO:-https://github.com/Who/who.github.io.git}"\nWIKI_PAGES_BRANCH="${WIKI_PAGES_BRANCH:-master}"\n'

    def test_推送记下指纹提交和全部网址_给测试用的推送什么都不动(self):
        self.put("wiki/removed-ok.txt", "old\n"); s = self.pending(source=wiki.SOURCE, branch=wiki.BRANCH, summaries={"a": "摘要"}); self.put("pending/site/a/index.html", "<main><img src='/assets/p.png'></main>")
        s["digest"] = wiki.digest(wiki.PENDING / "site", s["source"], s["branch"], s["commit"]); self.put("pending/state.json", json.dumps(s))
        def fetch(root, *a, **k): self.assertEqual(a[2:], ("/apps/wiki/scripts/",)); f = root / "src/apps/wiki/scripts/publish-wiki-pages.sh"; f.parent.mkdir(parents=True); f.write_text(self.SCRIPT)
        with contextlib.ExitStack() as cx:
            for k, v in {"DATA": self.d / "wiki", "fetch": fetch, "boxed": lambda *a, **k: types.SimpleNamespace(returncode=0, stdout="推好了\n")}.items(): cx.enter_context(unittest.mock.patch.object(wiki, k, v))
            cx.enter_context(unittest.mock.patch.object(wiki.subprocess, "run", lambda *a, **k: types.SimpleNamespace(stdout="t\n")))
            quiet(wiki.push, Args(digest=s["digest"], target="file:///没有这个"))
            self.assertFalse((self.d / "wiki/last-push.json").exists()); self.assertEqual((self.d / "wiki/removed-ok.txt").read_text(), "old\n"); self.assertTrue(wiki.PENDING.exists())
            quiet(wiki.push, Args(digest=s["digest"], target=None))
        got = json.loads((self.d / "wiki/last-push.json").read_text())
        self.assertEqual((got["digest"], got["commit"], got["site"], sorted(got["pages"]), got["image"], got["summaries"]), (s["digest"], s["commit"], "https://who.github.io/", [".", "a"], "assets/p.png", {"a": "摘要"}))
        self.assertFalse(wiki.PENDING.exists()); self.assertEqual((self.d / "wiki/removed-ok.txt").read_text(), "")

    PAGE = staticmethod(lambda title, main: f"<html><head><title>{title}</title></head><body><main>{main}</main></body></html>".encode())
    BOOK = "<h1>书</h1><p>讲一本书的。</p><p>第二段。</p><a href='#'>读原文</a>"

    @staticmethod
    def ago(minutes): return (dt.datetime.now().astimezone() - dt.timedelta(minutes=minutes)).isoformat(timespec="seconds")

    def online(self, change=lambda served, record: None, dead=False, **more):
        """推过一份之后起个假站点。change(线上实际给的, 推上去记下的) 改内容：给 None 是连接出错，给数字是状态码，给列表是一次换一个。more 改记录。回（退出码, 打印的字, 收到的网址）。"""
        record = {"/publish-stamp.txt": b"s1", "/": self.PAGE("Maxwell Wiki — 知识库发布站点", "首页<img src='/assets/p.png'>"), "/a/": self.PAGE("甲", "正文"), "/w/adp/": self.PAGE("书", self.BOOK), "/assets/p.png": self.PNG}
        served = dict(record); change(served, record)
        def answer(path):
            body = served.get(path, b"no")
            if isinstance(body, list): body = body.pop(0) if len(body) > 1 else body[0]
            if body is None or isinstance(body, int): return (body or 0, {}, b"")  # 0 是坏的状态行，跟连接断了一个结果
            return (200 if path in served else 404, {}, body)
        with site(answer) as (url, seen):
            if dead:
                with socket.socket() as s: s.bind(("127.0.0.1", 0)); url = f"http://127.0.0.1:{s.getsockname()[1]}/"
            sha = lambda b: wiki.hashlib.sha256(b).hexdigest()
            self.put("wiki/last-push.json", json.dumps({"digest": "d1", "commit": "c" * 40, "stamp": "s1", "at": self.ago(60), "site": url, "repo": "https://github.com/o/o.github.io.git", "image": "assets/p.png", "summaries": {"w/adp": "讲一本书的。\n\n第二段。"}, "pages": {".": sha(record["/"]), "a": sha(record["/a/"]), "w/adp": sha(record["/w/adp/"])}} | more))
            with unittest.mock.patch.object(wiki, "DATA", self.d / "wiki"): code, out = quiet(wiki.live, Args())
            self.assertTrue(all(h["User-Agent"] == "Mozilla/5.0" and "Authorization" not in h for _, h in seen), seen)
        return code, out, [p for p, _ in seen]

    def test_查线上_都对(self):
        code, out, asked = self.online(); self.assertEqual(code, 0, out); self.assertIn("3 页都打得开", out); self.assertEqual(asked[0], "/publish-stamp.txt")

    def test_查线上_标记对上了_少一页才算坏(self):
        code, out, _ = self.online(lambda served, record: served.pop("/a/")); self.assertEqual(code, 1, out); self.assertRegex(out, r"打不开（404）：http://\S+/a/"); self.assertNotIn("还没换成", out)

    def test_查线上_标记对上了_内容不一样要点名(self):
        code, out, _ = self.online(lambda served, record: served.update({"/a/": self.PAGE("甲", "别的正文")})); self.assertEqual(code, 1, out); self.assertRegex(out, r"内容跟推的不一样：http://\S+/a/")

    def test_查线上_标记不对或没有就是还没换成(self):
        for change in (lambda served, record: served.update({"/publish-stamp.txt": b"old"}), lambda served, record: served.pop("/publish-stamp.txt")):
            code, out, asked = self.online(lambda served, record: (change(served, record), served.pop("/a/")))
            self.assertEqual(code, 3, out); self.assertIn("还没换成", out); self.assertNotIn("打不开（404）：http", out); self.assertEqual(asked, ["/publish-stamp.txt"])

    def test_查线上_整个站连不上(self):
        code, out, _ = self.online(dead=True); self.assertEqual(code, 1, out); self.assertIn("没连上", out); self.assertNotIn("打不开", out); self.assertNotIn("还没换成", out)

    def test_查线上_首页连不上(self):
        code, out, _ = self.online(lambda served, record: served.update({"/": None})); self.assertEqual(code, 1, out); self.assertIn("没连上 1 个", out); self.assertNotIn("处不对", out); self.assertNotIn("首页标题", out)

    def test_查线上_连接出错重试一次(self):
        code, out, asked = self.online(lambda served, record: served.update({"/a/": [None, record["/a/"]]})); self.assertEqual(code, 0, out); self.assertEqual(asked.count("/a/"), 2)

    def test_查线上_没连上跟打不开分开说(self):
        code, out, asked = self.online(lambda served, record: (served.update({"/a/": None}), served.pop("/w/adp/"))); self.assertEqual(code, 1, out); self.assertEqual(asked.count("/a/"), 2)
        bad, down = out.split("没连上 1 个"); self.assertRegex(bad, r"打不开（404）：http://\S+/w/adp/"); self.assertNotIn("/a/", bad); self.assertRegex(down, r"http://\S+/a/")

    def test_查线上_图没连上跟打不开分开说(self):
        code, out, _ = self.online(lambda served, record: served.update({"/assets/p.png": None})); self.assertEqual(code, 1, out); self.assertIn("没连上 1 个", out); self.assertNotIn("处不对", out); self.assertIn("/assets/p.png", out)

    def test_查线上_刚推完的旧页和404_提一句缓存(self):
        for change in (lambda served, record: served.update({"/a/": self.PAGE("甲", "旧的")}), lambda served, record: served.pop("/a/")):
            code, out, _ = self.online(change, at=self.ago(3)); self.assertEqual(code, 1, out); self.assertIn("可能是缓存还没过期，过 10 分钟再跑", out)
        code, out, _ = self.online(lambda served, record: served.pop("/a/"), at=self.ago(16)); self.assertEqual(code, 1, out); self.assertNotIn("缓存", out)
        def title(served, record): served["/"] = record["/"] = served["/"].replace("Maxwell Wiki".encode(), b"Negentropy Wiki")
        code, out, _ = self.online(title, at=self.ago(3)); self.assertEqual(code, 1, out); self.assertNotIn("缓存", out)  # 缓存解释不了的不提

    def test_查线上_429和5xx重试一次(self):
        for status in (429, 500, 502, 503, 504):
            code, out, asked = self.online(lambda served, record: served.update({"/a/": [status, record["/a/"]]})); self.assertEqual(code, 0, out); self.assertEqual(asked.count("/a/"), 2, status)

    def test_查线上_一直5xx单列_不算不对(self):
        code, out, asked = self.online(lambda served, record: served.update({"/a/": 503})); self.assertEqual(code, 1, out); self.assertEqual(asked.count("/a/"), 2)
        self.assertIn("服务端暂时出错 1 个", out); self.assertRegex(out, r"http://\S+/a/（503）"); self.assertNotIn("处不对", out); self.assertNotIn("打不开（", out); self.assertNotIn("没连上", out)

    def test_查线上_图和摘要页5xx也单列(self):
        code, out, _ = self.online(lambda served, record: served.update({"/assets/p.png": 503, "/w/adp/": 429})); self.assertEqual(code, 1, out)
        self.assertIn("服务端暂时出错 2 个", out); self.assertNotIn("处不对", out); self.assertNotIn("图打不开", out); self.assertNotIn("不是只有摘要", out)

    def test_查线上_标记取到403和5xx_照实说取不到(self):
        for status in (403, 503):
            code, out, asked = self.online(lambda served, record: served.update({"/publish-stamp.txt": status})); self.assertEqual(code, 1, out); self.assertIn("取不到标记文件", out); self.assertIn(str(status), out)
            self.assertNotIn("还没换成", out); self.assertEqual(asked, ["/publish-stamp.txt"] * (2 if status == 503 else 1))

    def test_查线上_首页标题不对(self):
        def change(served, record): served["/"] = record["/"] = served["/"].replace("Maxwell Wiki".encode(), b"Negentropy Wiki")
        code, out, _ = self.online(change); self.assertEqual(code, 1, out); self.assertIn("首页标题是「Negentropy Wiki — 知识库发布站点」", out)

    def test_查线上_图网址回的是网页(self):
        code, out, _ = self.online(lambda served, record: served.update({"/assets/p.png": self.PAGE("甲", "不是图")})); self.assertEqual(code, 1, out); self.assertIn("图打不开（不是图片）", out)

    def test_查线上_摘要页不对(self):
        for body in ("<h1>书</h1><p>别的话。</p>", self.BOOK + "<img src='/assets/p.png'>", self.BOOK + "整章的正文。" * 200):
            def change(served, record): served["/w/adp/"] = record["/w/adp/"] = self.PAGE("书", body)
            code, out, _ = self.online(change); self.assertEqual(code, 1, out); self.assertIn("不是只有摘要", out)

    def test_查线上_摘要页不在清单里(self):
        code, out, _ = self.online(summaries={"w/没有这页": "讲一本书的。"}); self.assertEqual(code, 1, out); self.assertIn("推的时候就没有", out)

    def test_摘要里的Markdown记号不算内容(self):
        body = "<p><strong>讲一本书</strong>的，见<a href='https://example.com/b'>原书</a>。</p><p><em>第二段</em>用 <code>A*</code> 搜索。</p>"
        def change(served, record): served["/w/adp/"] = record["/w/adp/"] = self.PAGE("书", body)
        code, out, _ = self.online(change, summaries={"w/adp": "**讲一本书**的，见[原书](https://example.com/b)。\n\n*第二段*用 `A*` 搜索。"}); self.assertEqual(code, 0, out)

    def recorder(self, said=""):
        """boxed 的替身：记下每次的命令和递给沙箱的 read、write、env；清单抄件过后就删，趁调用时读出内容。"""
        calls = []
        def boxed(root, *cmd, read=(), write=(), **env):
            ok = env.get("WIKI_PAGES_REMOVED_OK"); calls.append(types.SimpleNamespace(cmd=cmd, read=list(read), write=list(write), env=env, ok=ok.read_text() if ok and ok.is_file() else None))
            return types.SimpleNamespace(returncode=0, stdout=said)
        return boxed, calls

    def assertFed(self, calls, listed):
        """跑发布脚本那一次：清单从只读目录递进去，沙箱读得到、写不到。"""
        (c,) = [c for c in calls if any(str(x).endswith("publish-wiki-pages.sh") for x in c.cmd)]
        ok = c.env["WIKI_PAGES_REMOVED_OK"]; feed = ok.parent
        self.assertTrue(feed.name.startswith("wiki-publish-in-"), feed); self.assertIn(feed, c.read); self.assertEqual(c.ok, listed)
        for w in map(pathlib.Path, c.write): self.assertFalse(feed.is_relative_to(w) or w.is_relative_to(feed), w)
        return c, feed

    def rehearsed(self, book=None, summary="讲一本书的。\n\n第二段。", tamper=None, docs=None, build=lambda *a: 1, boxed=None, removed=""):
        """替身演练一次默认来源：站点里有首页、摘要页、一张图。回（退出码, 打印的字, 照着打桩的 fetch）。"""
        self.put("wiki/removed-ok.txt", removed); self.put("wiki/wiki.json", json.dumps({"pub": {"slug": "w"}, "docs": docs or [{"path": "adp", "summary": summary}]}))
        (pathlib.Path(HOME) / "data").mkdir(exist_ok=True); (pathlib.Path(HOME) / "data/private-terms.txt").write_text("某公司\n")
        for d in ("docs", "apps/wiki"): (self.d / "home" / d).mkdir(parents=True, exist_ok=True)
        def fetch(root, *a, **k):
            files = {"apps/wiki/scripts/publish-wiki-pages.sh": self.SCRIPT.encode(), "apps/wiki/content/index.json": b"{}", ".temp/wiki-pages-rehearsed/index.html": self.PAGE("Maxwell Wiki", "首页<img src='/assets/p.png'>"), ".temp/wiki-pages-rehearsed/w/adp/index.html": self.PAGE("书", book or self.BOOK), ".temp/wiki-pages-rehearsed/assets/p.png": self.PNG}
            for name, body in files.items(): f = root / "src" / name; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(body)
            if tamper: tamper(root / "src/.temp/wiki-pages-rehearsed")
            return "c" * 40
        self.addCleanup(setattr, wiki, "PENDING", wiki.PENDING); wiki.PENDING = self.d / "wiki/pending"
        with contextlib.ExitStack() as cx:
            for k, v in {"HOME": self.d / "home", "DATA": self.d / "wiki", "fetch": fetch, "same_as_home": lambda root: None, "boxed": boxed or self.recorder()[0]}.items(): cx.enter_context(unittest.mock.patch.object(wiki, k, v))
            cx.enter_context(unittest.mock.patch.object(wiki.wiki_library, "build", build))
            code, out = quiet(wiki.rehearse, Args(source=wiki.SOURCE, branch=wiki.BRANCH))
        return code, out, fetch

    def test_演练推上去的那一份_live认得出(self):
        code, out, fetch = self.rehearsed(); self.assertEqual(code, 0, out)
        online = self.d / "online"; shutil.copytree(wiki.PENDING / "site", online)  # 推出去的就是这些文件
        with contextlib.ExitStack() as cx:
            for k, v in {"DATA": self.d / "wiki", "fetch": fetch, "boxed": lambda *a, **k: types.SimpleNamespace(returncode=0, stdout="推好了\n")}.items(): cx.enter_context(unittest.mock.patch.object(wiki, k, v))
            cx.enter_context(unittest.mock.patch.object(wiki.subprocess, "run", lambda *a, **k: types.SimpleNamespace(stdout="t\n")))
            quiet(wiki.push, Args(digest=out.split("指纹 ")[1][:12], target=None))
        record = json.loads((self.d / "wiki/last-push.json").read_text())
        self.assertEqual(record["summaries"], {"w/adp": "讲一本书的。\n\n第二段。"})
        def live(folder):
            def answer(path):
                f = folder / path.lstrip("/"); f = f / "index.html" if path.endswith("/") else f
                return (200, {}, f.read_bytes()) if f.is_file() else (404, {}, b"no")
            with site(answer) as (url, _), unittest.mock.patch.object(wiki, "DATA", self.d / "wiki"):
                self.put("wiki/last-push.json", json.dumps(record | {"site": url})); return quiet(wiki.live, Args())
        code, out = live(online); self.assertEqual(code, 0, out); self.assertIn("只放摘要的 1 页", out)
        def before(change):  # 线上还是上一版：内容不同，它自己的标记也不同
            old = self.d / "old"; shutil.rmtree(old, ignore_errors=True); shutil.copytree(online, old); change(old); (old / wiki.STAMP).unlink(); (old / wiki.STAMP).write_text(wiki.digest(old)); return live(old)
        code, out = before(lambda old: (old / "assets/p.png").write_bytes(self.PNG + b"old")); self.assertEqual(code, 3, out)  # 只换了一张图，页面一个字节不差
        code, out = before(lambda old: shutil.rmtree(old / "w")); self.assertEqual(code, 3, out)  # 只多了页面：新页 404 也只是还没换成

    def test_标记只看整站内容_换一张图就变(self):
        stamp = lambda: self.rehearsed()[0] == 0 and (wiki.PENDING / "site" / wiki.STAMP).read_text()
        first = stamp(); self.assertEqual(first, stamp()); self.PNG = self.PNG + b"2"; self.assertNotEqual(first, stamp())

    def stopped(self, tamper):
        """演练时构建代码在站点里做了手脚。返回停下时说的话；外面那个文件、这次的 pending/ 都要原样。"""
        self.put("外面/publish-stamp.txt", "别动我"); self.put("wiki/pending/上一份", "旧的")
        with self.assertRaises(SystemExit) as e: self.rehearsed(tamper=tamper)
        self.assertEqual((self.d / "外面/publish-stamp.txt").read_text(), "别动我"); self.assertFalse((self.d / "wiki/pending").exists()); return str(e.exception)

    def test_站点里有软链接就停_链接指的文件一个字节不变(self):
        said = self.stopped(lambda site: (site / "publish-stamp.txt").symlink_to(self.d / "外面/publish-stamp.txt")); self.assertIn("软链接", said); self.assertIn("publish-stamp.txt", said)
        said = self.stopped(lambda site: (site / "w/别处").symlink_to(self.d / "外面")); self.assertIn("软链接", said); self.assertIn("w/别处", said)

    def test_站点本身是软链接也停(self):
        def swap_dir(site): shutil.move(site, self.d / "搬走的站点"); site.symlink_to(self.d / "搬走的站点")
        self.assertIn("软链接", self.stopped(swap_dir))
        def to_outside(site): shutil.rmtree(site); site.symlink_to(self.d / "外面")
        self.assertIn("软链接", self.stopped(to_outside)); self.assertEqual(sorted(p.name for p in (self.d / "外面").iterdir()), ["publish-stamp.txt"])

    def test_沙箱里跑过之后_沙箱外不往临时目录写(self):
        self.put("外面/removed", "别动我"); (self.d / "外面/dir").mkdir(); seen = []
        def plant(site):  # 照着替身的 fetch：这时沙箱里已经跑过代码了
            root = site.parents[2]
            (root / "removed-ok.txt").unlink(missing_ok=True); (root / "removed-ok.txt").symlink_to(self.d / "外面/removed")
            shutil.rmtree(root / "library", ignore_errors=True); (root / "library").symlink_to(self.d / "外面/dir"); seen.append(root)
        def build(data, corpus, out): out.mkdir(parents=True, exist_ok=True); (out / "x").write_text("x"); return 1
        code, out, _ = self.rehearsed(tamper=plant, build=build); self.assertEqual(code, 0, out); self.assertTrue(seen)
        self.assertEqual((self.d / "外面/removed").read_text(), "别动我"); self.assertEqual(list((self.d / "外面/dir").iterdir()), [])

    def test_推送_跑脚本之前写清单和读仓库地址(self):
        s = self.pending(source=wiki.SOURCE, branch=wiki.BRANCH); self.put("wiki/removed-ok.txt", "old\n"); self.put("外面/removed", "别动我")
        def fetch(root, *a, **k):
            (root / "removed-ok.txt").unlink(missing_ok=True); (root / "removed-ok.txt").symlink_to(self.d / "外面/removed")
            f = root / "src/apps/wiki/scripts/publish-wiki-pages.sh"; f.parent.mkdir(parents=True); f.write_text(self.SCRIPT)
        def boxed(root, *cmd, **k):  # 脚本在沙箱里跑的时候改了自己
            (root / "src/apps/wiki/scripts/publish-wiki-pages.sh").write_text(self.SCRIPT.replace("Who/who", "Other/other")); return types.SimpleNamespace(returncode=0, stdout="推好了\n")
        with contextlib.ExitStack() as cx:
            for k, v in {"DATA": self.d / "wiki", "fetch": fetch, "boxed": boxed}.items(): cx.enter_context(unittest.mock.patch.object(wiki, k, v))
            cx.enter_context(unittest.mock.patch.object(wiki.subprocess, "run", lambda *a, **k: types.SimpleNamespace(stdout="t\n")))
            quiet(wiki.push, Args(digest=s["digest"], target=None))
        self.assertEqual((self.d / "外面/removed").read_text(), "别动我")
        self.assertEqual(json.loads((self.d / "wiki/last-push.json").read_text())["site"], "https://who.github.io/")

    def test_演练_清单和文章目录从只读目录递给发布脚本(self):
        boxed, calls = self.recorder(); made = []
        def build(data, corpus, out): made.append(out); return 1
        code, out, _ = self.rehearsed(boxed=boxed, build=build, removed="old\n"); self.assertEqual(code, 0, out)
        c, feed = self.assertFed(calls, "old\n"); self.assertEqual(made, [feed / "library"]); self.assertEqual(c.env["WIKI_LIBRARY_DIR"], feed / "library")
        self.assertFalse(feed.exists())  # 做完删掉

    def test_推送_清单从只读目录递给发布脚本(self):
        s = self.pending(source=wiki.SOURCE, branch=wiki.BRANCH); self.put("wiki/removed-ok.txt", "old\n")
        boxed, calls = self.recorder("推好了\n")
        def fetch(root, *a, **k): f = root / "src/apps/wiki/scripts/publish-wiki-pages.sh"; f.parent.mkdir(parents=True); f.write_text(self.SCRIPT)
        with contextlib.ExitStack() as cx:
            for k, v in {"DATA": self.d / "wiki", "fetch": fetch, "boxed": boxed}.items(): cx.enter_context(unittest.mock.patch.object(wiki, k, v))
            cx.enter_context(unittest.mock.patch.object(wiki.subprocess, "run", lambda *a, **k: types.SimpleNamespace(stdout="t\n")))
            quiet(wiki.push, Args(digest=s["digest"], target=None))
        c, feed = self.assertFed(calls, "old\n"); self.assertEqual(c.write, []); self.assertFalse(feed.exists())

    def test_推送_站点里有软链接就停(self):
        s = self.pending(); (wiki.PENDING / "site/链接").symlink_to("index.html")
        with self.assertRaisesRegex(SystemExit, "软链接"): wiki.push(Args(digest=s["digest"], target="x"))

    def test_站点上一级被换成软链接就停_别处的目录不挪(self):
        self.put("外面/wiki-pages-rehearsed/index.html", "别处的")
        def swap_temp(site): shutil.rmtree(site.parent); site.parent.symlink_to(self.d / "外面")
        with self.assertRaisesRegex(SystemExit, "软链接"): self.rehearsed(tamper=swap_temp)
        self.assertEqual((self.d / "外面/wiki-pages-rehearsed/index.html").read_text(), "别处的"); self.assertFalse((self.d / "wiki/pending").exists())
        self.put("外面/wiki/content/index.json", "{}")
        def swap_apps(site): apps = site.parents[1] / "apps"; shutil.rmtree(apps); apps.symlink_to(self.d / "外面")  # 发布脚本也从这条路读
        self.put("外面/wiki/scripts/publish-wiki-pages.sh", self.SCRIPT)
        with self.assertRaisesRegex(SystemExit, "软链接"): self.rehearsed(tamper=swap_apps)
        self.assertTrue((self.d / "外面/wiki/content/index.json").exists()); self.assertFalse((self.d / "wiki/pending").exists())

    def test_挪的前一刻上一级被换成链接_外面的目录不动(self):
        self.put("外面/.temp/wiki-pages-rehearsed/index.html", "别处的"); move, roots, swapped = os.rename, [], []
        def rename(src, dst, **k):  # 要挪站点的那一下：src/ 换成指到外面的链接，挪完换回来
            if pathlib.Path(src).name != "wiki-pages-rehearsed" or swapped: return move(src, dst, **k)
            top = roots[0] / "src"; move(top, roots[0] / "kept"); top.symlink_to(self.d / "外面"); swapped.append(src)
            try: return move(src, dst, **k)
            finally: top.unlink(); move(roots[0] / "kept", top)
        with unittest.mock.patch.object(wiki.os, "rename", rename): code, out, _ = self.rehearsed(tamper=lambda site: roots.append(site.parents[2]))
        self.assertTrue(swapped); self.assertTrue((self.d / "外面/.temp/wiki-pages-rehearsed/index.html").exists(), "外面的目录被挪走了")
        self.assertEqual(code, 0, out); self.assertIn("首页", (wiki.PENDING / "site/index.html").read_text(encoding="utf-8"))

    def test_挪出来以后_还攥着的文件句柄改不到站点(self):
        held = []
        code, out, _ = self.rehearsed(tamper=lambda site: held.append((site / "index.html").open("ab"))); self.assertEqual(code, 0, out)
        before = (wiki.PENDING / "site/index.html").read_bytes(); held[0].write(b"later"); held[0].close()
        self.assertEqual((wiki.PENDING / "site/index.html").read_bytes(), before); self.assertEqual(sorted(p.name for p in wiki.PENDING.iterdir()), ["report.md", "site", "state.json"])

    def test_生成的内容里有软链接也停(self):
        def plant(site):
            content = site.parents[1] / "apps/wiki/content"; (content / "entries").mkdir(parents=True, exist_ok=True)
            (content / "entries/x.json").symlink_to(self.d / "外面/publish-stamp.txt")
        said = self.stopped(plant); self.assertIn("软链接", said); self.assertIn("entries/x.json", said)

    def test_站点里已经有同名的标记文件就停(self):
        said = self.stopped(lambda site: (site / "publish-stamp.txt").write_text("别人写的")); self.assertIn("publish-stamp.txt", said)

    def test_临时目录被换成软链接就停_别处的东西不动(self):
        self.put("外面/publish-stamp.txt", "别动我"); self.put("外面/src/.temp/wiki-pages-rehearsed/index.html", "别处的站点"); self.put("外面/src/apps/wiki/scripts/publish-wiki-pages.sh", self.SCRIPT); taken = []
        self.addCleanup(lambda: [p.unlink() for p in taken if p.is_symlink()])
        def swap_root(site):
            root = site.parents[2]; taken.append(root); shutil.move(root, self.d / "原来的临时目录"); root.symlink_to(self.d / "外面")
        with self.assertRaisesRegex(SystemExit, "软链接"): self.rehearsed(tamper=swap_root)
        self.assertEqual((self.d / "外面/src/.temp/wiki-pages-rehearsed/index.html").read_text(), "别处的站点"); self.assertFalse((self.d / "wiki/pending/site").exists())
        self.assertFalse(os.path.lexists(taken[0])); shutil.rmtree(self.d / "原来的临时目录")  # 链接也不留在 /private/tmp

    def test_站点里没有的摘要页也不能上线(self):
        code, out, _ = self.rehearsed(docs=[{"path": "adp", "summary": "讲一本书的。\n\n第二段。"}, {"path": "没建出来", "summary": "另一本。"}])
        self.assertEqual(code, 1, out); self.assertIn("不能上线：只放摘要的页不对", out); self.assertIn("w/没建出来  站点里没有这一页", (self.d / "wiki/pending/report.md").read_text())

    def test_只放摘要的页带了全文_演练就拦下(self):
        for more in ({"book": self.BOOK + "整章的正文。" * 200}, {"book": self.BOOK + "<img src='/assets/p.png'>"}, {"summary": "完全是另一段话。"}):
            code, out, _ = self.rehearsed(**more); self.assertEqual(code, 1, out); self.assertIn("不能上线：只放摘要的页不对", out)
        with self.assertRaisesRegex(SystemExit, "不能上线"): wiki.push(Args(digest=out.split("指纹 ")[1][:12], target="x"))

    def test_两处以外的仓库图也要跟家里一样(self):
        for name, body in {"assets/repo/data/brand/x.svg": "<svg/>", "assets/repo/docs/a.png": "站上的", "index.html": ""}.items(): self.put(f"site/{name}", body)
        mine = self.put("home/data/brand/x.svg", "<svg/>")
        with unittest.mock.patch.object(wiki, "HOME", self.d / "home"):
            wiki.images_as_home(self.d / "site")  # docs/ 下的 same_as_home 比过了
            mine.write_text("改过")
            with self.assertRaisesRegex(SystemExit, "内容不一样：data/brand/x.svg"): wiki.images_as_home(self.d / "site")
            mine.unlink()
            with self.assertRaisesRegex(SystemExit, "家里少了：data/brand/x.svg"): wiki.images_as_home(self.d / "site")

    def test_查线上_没推过就说没推过(self):
        (self.d / "wiki").mkdir()
        with unittest.mock.patch.object(wiki, "DATA", self.d / "wiki"), self.assertRaisesRegex(SystemExit, "还没有推过"): wiki.live(Args())


class Web(unittest.TestCase):
    """取外面的网页：用普通的 UA，本机和内网的地址不取。"""
    def test_四处取网页用的都是普通的UA(self):
        with site(lambda p: (200, {}, b"x" * 700)) as (u, seen):
            web.get(u + "web"); kb.page(u + "kb"); brief.get(u + "brief"); papers.get(u + "papers"); intake.fetch(u + "intake", 1000)
        self.assertEqual([(p, h["User-Agent"]) for p, h in seen], [("/" + n, "Mozilla/5.0") for n in ("web", "kb", "brief", "papers", "intake")])

    def test_别的脚本不自己开网页(self):
        own = {"web.py", "public_check.py", "osv_left.py", "session_titles.py"}  # 后三个只连写死的接口：GitHub、api.osv.dev、本机的 coding-proxy
        self.assertEqual(re.findall(r"urlopen\(\s*['\"]?([^'\",)]*)", (SKILLS / "action/scripts/session_titles.py").read_text()), ["http://127.0.0.1:3392/api/dashboard/sessions?limit=500"])  # 换了地址或多开一处就报
        self.assertEqual({f.name for f in SKILLS.rglob("*.py") if not {"_evals", "arsenal"} & set(f.parts[len(SKILLS.parts):]) and "urlopen" in f.read_text()} - own, set())  # 法器别人也能单独装，用不上 web.py

    def test_本机内网和链路本地的地址都不算公网(self):
        for a in ("127.0.0.1", "10.0.0.8", "172.16.9.9", "192.168.1.1", "169.254.169.254", "100.64.0.1", "0.0.0.0", "224.0.0.1", "255.255.255.255", "::1", "::", "fe80::1%en0", "fc00::1", "fec0::1", "::127.0.0.1", "198.18.0.9", "::ffff:127.0.0.1", "::ffff:10.0.0.8", "64:ff9b::7f00:1", "64:ff9b::a00:8", "ff02::1"): self.assertFalse(web.outside(a), a)
        for a in ("8.8.8.8", "1.1.1.1", "2606:4700::1111", "::ffff:8.8.8.8", "64:ff9b::808:808"): self.assertTrue(web.outside(a), a)

    def test_指到本机的不取_换什么写法都不取(self):
        with site(lambda p: (200, {}, b"secret"), open=False) as (u, seen):
            port = u.split(":")[2]
            for host in ("127.0.0.1", "localhost", "2130706433", "0x7f.1", "127.1", "[::ffff:127.0.0.1]", "0.0.0.0"):
                with self.assertRaisesRegex(OSError, "不是公网地址"): web.get(f"http://{host}:{port}")
            for bad in ("file:///etc/hosts", "ftp://127.0.0.1/", "data:,x"):
                with self.assertRaises(OSError): web.get(bad)
        self.assertEqual(seen, [])

    def test_一个域名指到几个地址_有一个在内网就不取(self):
        rows = [(2, 1, 6, "", (a, 80)) for a in ("8.8.8.8", "10.0.0.8")]
        with unittest.mock.patch.object(web.socket, "getaddrinfo", return_value=rows), unittest.mock.patch.object(web.socket, "create_connection") as dial, self.assertRaisesRegex(OSError, "10.0.0.8"): web.get("http://mixed.example/")
        dial.assert_not_called()

    def test_跳转的每一跳都查(self):
        with site(lambda p: (302, {"Location": f"http://localhost:{port}/secret"}, b"") if p == "/go" else (200, {}, b"secret")) as (u, seen):
            port = u.rsplit(":", 1)[1].strip("/"); real = web.dial
            def first(scheme, host, *a):  # 第一跳当它是外面的，第二跳照常查
                with unittest.mock.patch.object(web, "outside", (lambda a: True) if host == "127.0.0.1" else (lambda a: False)): return real(scheme, host, *a)
            with unittest.mock.patch.object(web, "dial", first), self.assertRaisesRegex(OSError, "localhost.*不是公网地址"): web.get(u + "go")
        self.assertEqual([p for p, _ in seen], ["/go"])
        with site(lambda p: (302, {"Location": "file:///etc/hosts"}, b"")) as (u, _), self.assertRaises(OSError): web.get(u)

    def test_走代理也先查目标_让代理连查过的IP(self):
        asked = []
        class P(http.server.BaseHTTPRequestHandler):
            def do_CONNECT(self): asked.append(self.path); self.send_response(200); self.end_headers(); self.rfile.readline(); self.wfile.write(b"HTTP/1.0 200 OK\r\n\r\nvia proxy"); self.close_connection = True
            def log_message(self, *a): pass
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), P); threading.Thread(target=srv.serve_forever, daemon=True).start()
        look = lambda host, *a, **k: [(2, 1, 6, "", ({"good.example": "8.8.8.8", "bad.example": "10.0.0.8"}.get(host, host), 80))]
        try:
            with unittest.mock.patch.object(urllib.request, "getproxies", lambda: {"http": f"http://127.0.0.1:{srv.server_port}"}), unittest.mock.patch.object(urllib.request, "proxy_bypass", lambda h: False):
                real = socket.getaddrinfo
                with unittest.mock.patch.object(web.socket, "getaddrinfo", lambda host, *a, **k: real(host, *a, **k) if host == "127.0.0.1" else look(host)):
                    self.assertEqual(web.get("http://good.example/"), b"via proxy")
                    with self.assertRaisesRegex(OSError, "10.0.0.8"): web.get("http://bad.example/")
        finally: srv.shutdown(); srv.server_close()
        self.assertEqual(asked, ["8.8.8.8:80"])

    def test_太大的不取(self):
        with site(lambda p: (200, {}, b"x" * 101)) as (u, _):
            with self.assertRaisesRegex(OSError, "超过"): web.get(u, limit=100)
            with self.assertRaises(SystemExit): intake.fetch(u, 100)

    def test_看文件头认图片(self):
        for head, ext in ((b"\x89PNG\r\n\x1a\n", ".png"), (b"\xff\xd8\xff\xe0", ".jpg"), (b"GIF89a", ".gif"), (b"RIFF\x10\x00\x00\x00WEBPVP8 ", ".webp"), (b"\x00\x00\x00 ftypavif", ".avif"),
                          (b"<svg xmlns='x'>", ".svg"), (b"\xef\xbb\xbf<?xml version='1.0'?>\n<!-- a -->\n<svg>", ".svg")): self.assertEqual(intake.picture(head + b"rest"), ext, head)
        for data in (b"", b"<!doctype html><svg>", b'{"token": 1}', b"RIFF\x10\x00\x00\x00WAVE", b"see \x89PNG\r\n\x1a\n", b"<html><body><svg></svg>"): self.assertIsNone(intake.picture(data), data)

    def test_收网页时_不是图片的不存_扩展名看内容(self):
        png = b"\x89PNG\r\n\x1a\nrest"; answer = lambda p: (200, {}, png if p == "/real.jpg" else b'{"internal": "x"}'); intake.STAGING.mkdir(parents=True, exist_ok=True)
        with site(answer) as (u, seen):
            md = "# 题\n\n" + "正文。" * 300 + f"\n\n![a]({u}real.jpg)\n\n![b]({u}fake.png)\n"; page = pathlib.Path(tempfile.mkdtemp(dir=HOME)) / "p.html"; page.write_text("<html><p>" + "正文。" * 300 + "</p></html>")
            back = types.SimpleNamespace(returncode=0, stdout=json.dumps({"md": md, "title": "题", "author": None, "date": None}), stderr="")
            with unittest.mock.patch.object(intake, "engine", lambda *a, **k: back): quiet(intake.from_web, Args(src="https://example.com/a", slug="web-pics", title=None, html=str(page)))
        d = intake.STAGING / "web-pics"; self.assertEqual({p for p, _ in seen}, {"/real.jpg", "/fake.png"}); self.assertEqual([f.name for f in (d / "assets").iterdir()], ["img_1.png"]); text = (d / "doc.md").read_text()
        self.assertIn("(assets/img_1.png)", text); self.assertIn(f"{u}fake.png", text); shutil.rmtree(d)


class Convert(unittest.TestCase):
    """PDF 和网页的转换程序：家目录里的代码，装在家目录外的环境。只给几个环境变量，哪一段没转出来就当空的，不耽误别的段。"""
    def env(self, lock="锁", stamp=None):
        """假的转换环境，python 指到跑测试的这个解释器。stamp 是装的时候记的那份锁文件。"""
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)).resolve(); app = intake.PERCEIVES; app.mkdir(parents=True, exist_ok=True); (app / "uv.lock").write_text(lock)
        self.addCleanup(shutil.rmtree, app.parent, ignore_errors=True)
        (d / ".venv/bin").mkdir(parents=True); (d / ".venv/bin/python").symlink_to(sys.executable); (d / "lock.sha256").write_text(hashlib.sha256((stamp or lock).encode()).hexdigest() + "\n")
        patch = unittest.mock.patch.object(intake, "ENV", d); patch.start(); self.addCleanup(patch.stop)
        return d

    def given(self, env, clear=False):
        """engine() 给子进程的环境变量。"""
        got = {}
        with unittest.mock.patch.dict(os.environ, env, clear=clear), unittest.mock.patch.object(intake.subprocess, "run", lambda *a, **k: got.update(k["env"])): intake.engine("x", timeout=1)
        return got

    def test_不带key_代理带密码的也不给(self):
        d = self.env(); got = self.given({"X_API" + "_KEY": "1", "HTTPS_PROXY": "http://u:p@h:1", "HTTP_PROXY": "http://h:1", "PATH": "/a@b/bin"})
        self.assertEqual((got["HTTP_PROXY"], got["PATH"], got["HOME"], got["VIRTUAL_ENV"]), ("http://h:1", f"{d}/.venv/bin:/a@b/bin", os.environ["HOME"], f"{d}/.venv"))
        self.assertLessEqual(set(got), {*intake.KEEP, *intake.PROXIES, *map(str.lower, intake.PROXIES), "VIRTUAL_ENV", "PYTHONDONTWRITEBYTECODE"}); self.assertNotIn("HTTPS_PROXY", got)

    def test_小写的代理变量也认_两种写法都给(self):
        self.env(); got = self.given({"https_proxy": "http://h:1", "http_proxy": "http://u:p@h:1"}, clear=True)
        self.assertEqual({k: v for k, v in got.items() if "proxy" in k.lower()}, {"HTTPS_PROXY": "http://h:1", "https_proxy": "http://h:1"})

    def test_跑家目录里的代码_命令行工具找得到_不写pyc(self):
        d = self.env(); cli = intake.PERCEIVES / "src/negentropy/perceives/cli"; cli.mkdir(parents=True)
        for x in (cli, cli.parent, cli.parent.parent): (x / "__init__.py").write_text("")
        (cli / "app.py").write_text("import shutil, sys\ndef app(): print(__file__, shutil.which('mineru'), *sys.argv[1:])")
        (d / ".venv/bin/mineru").write_text("#!/bin/sh\n"); (d / ".venv/bin/mineru").chmod(0o755)
        r = intake.engine("perceives", "parse-pdf", "甲.pdf", timeout=60)
        self.assertEqual(r.stdout.split(), [str(cli / "app.py"), str(d / ".venv/bin/mineru"), "parse-pdf", "甲.pdf"], r.stderr)
        self.assertEqual(intake.engine("python", "-I", "-c", "print(1)", timeout=60).stdout, "1\n")
        self.assertEqual(list(intake.PERCEIVES.rglob("*.pyc")), [])

    def test_环境没装或跟锁文件对不上_tools退出1说怎么装_也不开跑(self):
        d = self.env(); tools = lambda: quiet(intake.tools, Args(install=False))
        self.assertEqual(tools()[0], 0)
        (intake.PERCEIVES / "uv.lock").write_text("换了"); code, out = tools(); self.assertEqual(code, 1); self.assertIn("对不上", out); self.assertIn("tools --install", out)
        with self.assertRaisesRegex(SystemExit, "对不上"): intake.engine("x", timeout=1)
        (intake.PERCEIVES / "uv.lock").write_text("锁"); (d / ".venv/bin/python").unlink(); code, out = tools(); self.assertEqual(code, 1); self.assertIn("没装", out); self.assertIn("tools --install", out)
        with self.assertRaisesRegex(SystemExit, "没装"): intake.engine("x", timeout=1)

    FAKE_UV = """#!/bin/sh
set -e
say() { printf '%s\\n' "$*" >> "$UV_PROJECT_ENVIRONMENT/calls"; }
case "$1" in
venv) py="$UV_PYTHON_INSTALL_DIR/cpython-3.13/bin"; for last; do :; done; mkdir -p "$py" "$last/bin" "$UV_CACHE_DIR"
      printf '#!/bin/sh\\n' > "$py/python3.13"; chmod +x "$py/python3.13"; ln -s "$py/python3.13" "$last/bin/python"; echo "home = $py" > "$last/pyvenv.cfg"; say "$@" ;;
sync) say "$@"; env >> "$UV_PROJECT_ENVIRONMENT/calls"; hold="$(dirname "$0")/hold"
      if [ -f "$hold" ]; then echo $$ > "$UV_PROJECT_ENVIRONMENT/waiting"; i=0; while [ -f "$hold" ] && [ $i -lt 600 ]; do sleep 0.05; i=$((i+1)); done; fi
      if touch "@OUT/leak" 2>/dev/null; then exit 9; fi
      if [ -f "@OUT/../bin/link" ]; then ln -sfn "@OUT/../precious" "$UV_PROJECT_ENVIRONMENT/pyvenv.cfg"; fi
      if [ -f "@OUT/../bin/fail" ]; then echo "装到一半坏了" >&2; exit 1; fi ;;
esac
"""

    def installer(self):
        """假的 uv。返回 (临时目录, 环境目录, 装一次)。"""
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)).resolve(); (d / "bin").mkdir(); out = d / "outside"; out.mkdir()
        (d / "bin/uv").write_text(self.FAKE_UV.replace("@OUT", str(out))); (d / "bin/uv").chmod(0o755)
        app = intake.PERCEIVES; app.mkdir(parents=True, exist_ok=True); (app / "uv.lock").write_text("锁"); self.addCleanup(shutil.rmtree, app.parent, ignore_errors=True)
        env = d / "env"; secret = {"X_API" + "_KEY": "1", "PATH": f"{d}/bin:{os.environ['PATH']}"}
        def install(at=env):
            with unittest.mock.patch.object(intake, "ENV", at), unittest.mock.patch.dict(os.environ, secret): return quiet(intake.tools, Args(install=True))
        return d, env, install

    def test_装在沙箱里_装全了才换上去_半路失败原来那份照用(self):
        d, env, install = self.installer(); out, app = d / "outside", intake.PERCEIVES
        code, said = install(); self.assertEqual(code, 0, said); self.assertEqual(list(out.iterdir()), [], "沙箱外写不进去")
        self.assertEqual(sorted(p.name for p in env.iterdir()), [".lock", ".venv", "lock.sha256", "python"])
        self.assertEqual(os.readlink(env / ".venv/bin/python"), str(env / "python/cpython-3.13/bin/python3.13")); self.assertEqual((env / ".venv/pyvenv.cfg").read_text(), f"home = {env}/python/cpython-3.13/bin\n")
        self.assertEqual((env / "lock.sha256").read_text().strip(), hashlib.sha256("锁".encode()).hexdigest())
        calls = (env / ".venv/calls").read_text(); first, second = [x.split() for x in calls.splitlines() if x.startswith(("venv ", "sync "))]
        self.assertLessEqual({"--relocatable", "--python", "3.13"}, set(first)); self.assertLessEqual({"--frozen", "--no-dev", "--no-install-project", "--compile-bytecode", str(app)}, set(second))
        given = dict(x.split("=", 1) for x in calls.splitlines() if "=" in x)
        self.assertEqual(given["UV_PYTHON_PREFERENCE"], "only-managed"); self.assertNotIn("X_API" + "_KEY", given)
        for k in ("HOME", "TMPDIR", "UV_CACHE_DIR", "UV_PYTHON_INSTALL_DIR"): self.assertTrue(given[k].startswith(f"{env}/.new-"), (k, given[k]))
        (env / ".venv/old").write_text("原来那份"); (d / "bin/fail").write_text("")
        with self.assertRaisesRegex(SystemExit, "装到一半坏了"): install()
        self.assertEqual(sorted(p.name for p in env.iterdir()), [".lock", ".venv", "lock.sha256", "python"]); self.assertEqual((env / ".venv/old").read_text(), "原来那份")
        with unittest.mock.patch.object(intake, "ENV", env): self.assertEqual(quiet(intake.tools, Args(install=False))[0], 0)
        (d / "bin/fail").unlink(); self.assertEqual(install()[0], 0); self.assertFalse((env / ".venv/old").exists(), "装全了换成新的")

    def test_记号被软链接占着或环境目录是软链接就停_不顺着写出去(self):
        d, env, install = self.installer(); stamp = env / "lock.sha256"; precious = d / "precious"; precious.write_bytes(b"keep\n")
        def plant(): stamp.unlink(missing_ok=True); stamp.symlink_to(precious)
        def stops():
            with self.assertRaisesRegex(SystemExit, "lock.sha256 是软链接"): install()
            self.assertEqual(precious.read_bytes(), b"keep\n"); self.assertEqual([p.name for p in env.glob(".*") if p.name not in (".venv", ".lock")], [], "半成品删掉了")
        env.mkdir(); plant(); stops(); self.assertEqual([p.name for p in env.iterdir()], ["lock.sha256"], "装之前就停")
        stamp.unlink(); self.assertEqual(install()[0], 0); (env / ".venv/old").write_text("原来那份")
        run, relink = intake.sandbox.run, intake.relink
        def during(cmd, *a, **k):
            r = run(cmd, *a, **k)
            if cmd[1] == "sync": plant()
            return r
        for name, fake in (("sandbox.run", during), ("relink", lambda *a: (relink(*a), plant()))):  # 装的当中冒出来；写记号前一刻冒出来
            stamp.unlink(missing_ok=True); self.assertEqual(install()[0], 0); (env / ".venv/old").write_text("原来那份")
            with unittest.mock.patch(f"intake.{name}", fake): stops()
            self.assertEqual((env / ".venv/old").read_text(), "原来那份", name)
        stamp.unlink(); self.assertEqual(install()[0], 0); (env / ".venv/old").write_text("原来那份"); (d / "bin/link").write_text("")  # 装进来的代码自己放软链接
        with self.assertRaisesRegex(SystemExit, "pyvenv.cfg 是软链接"): install()
        self.assertEqual(precious.read_bytes(), b"keep\n"); self.assertEqual((env / ".venv/old").read_text(), "原来那份")
        (d / "bin/link").unlink(); stamp.unlink(); self.assertEqual(install()[0], 0); (env / ".lock").unlink(); (env / ".lock").symlink_to(precious)
        with self.assertRaisesRegex(SystemExit, r"\.lock 是软链接"): install()
        self.assertEqual(precious.read_bytes(), b"keep\n")
        link = d / "linked"; (d / "real").mkdir(); link.symlink_to(d / "real")
        with self.assertRaisesRegex(SystemExit, "软链接"): install(link)
        self.assertEqual(list((d / "real").iterdir()), [])

    def running(self, d, env):
        """另开一个进程装，停在假 uv 下载那一步。返回 (进程, 沙箱里那个 shell 的进程号)。"""
        (d / "bin/hold").write_text("")
        p = subprocess.Popen([sys.executable, "-I", "-B", str(SKILLS / "internalization/scripts/intake.py"), "tools", "--install"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                             env={**os.environ, "MAXWELL_HOME": HOME, "MAXWELL_PERCEIVES_ENV": str(env), "PATH": f"{d}/bin:{os.environ['PATH']}"})
        def end(): (d / "bin/hold").unlink(missing_ok=True); p.kill(); p.communicate()
        self.addCleanup(end)
        for _ in range(600):
            if got := [t for f in env.glob(".new-*/.venv/waiting") if (t := f.read_text().strip())]: return p, int(got[0])
            threading.Event().wait(0.05)
        end(); self.fail("没走到下载那一步")

    def alive(self, pid):
        try: os.kill(pid, 0); return True
        except ProcessLookupError: return False

    def ok(self, env):
        with unittest.mock.patch.object(intake, "ENV", env): return quiet(intake.tools, Args(install=False))[0] == 0

    def test_两个一起装_后来的退出说有人在装_不碰先装的(self):
        d, env, install = self.installer(); p, _ = self.running(d, env)
        before = sorted(x.name for x in env.iterdir())
        with self.assertRaisesRegex(SystemExit, "正在"): install()
        self.assertEqual(sorted(x.name for x in env.iterdir()), before)
        (d / "bin/hold").unlink(); said = p.communicate(timeout=60)
        self.assertEqual(p.returncode, 0, said); self.assertTrue(self.ok(env))

    def test_不是自己装过的目录_点名停下_一个文件都不动(self):
        d, env, install = self.installer()
        def lay(files):
            shutil.rmtree(env, ignore_errors=True)
            for name, body in files.items(): f = env / name; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(body.encode())
        tree = lambda: {f.relative_to(env).as_posix(): f.read_bytes() for f in env.rglob("*") if f.is_file()}
        mine = {".venv/mine": "我的", "python/binding.py": "源码", ".old-notes/x": "笔记", ".new-abcdefgh/y": "草稿"}
        for files in (mine, {**mine, "lock.sha256": "0" * 64 + "\n", ".venv/pyvenv.cfg": "home = /usr/bin\n"}, {**mine, ".lock": "别的程序的锁"}):
            lay(files); was = tree()
            with self.assertRaisesRegex(SystemExit, "有别的东西"): install()
            self.assertEqual(tree(), was, sorted(files))
        lay({}); env.mkdir(); self.assertEqual(install()[0], 0, "空文件夹")
        (env / ".lock").unlink(); self.assertEqual(install()[0], 0, "现在默认位置那份没有锁文件，照样认得")
        lay({".new-abcdefgh/y": "半截"}); (env / ".lock").write_bytes(intake.MARK); self.assertEqual(install()[0], 0, "第一次装到一半被杀")

    def test_换目录那几秒断了_下次先放回原来那份_装失败也还在(self):
        d, env, install = self.installer(); self.assertEqual(install()[0], 0); (env / ".venv/old").write_text("原来那份"); (d / "bin/fail").write_text("")
        for moved in (("lock.sha256",), ("lock.sha256", ".venv"), ("lock.sha256", ".venv", "python")):
            gone = env / ".old-abcdefgh"; gone.mkdir()
            for name in moved: (env / name).rename(gone / name)
            if "python" in moved: (env / ".venv").mkdir(); (env / ".venv/half").write_text("新的半成品"); (env / "lock.sha256").write_text("写了一半")
            if "python" in moved: (env / ".lock").unlink(missing_ok=True)  # 没有锁文件时，只凭 .old-* 里完整的一份也认得
            with self.assertRaisesRegex(SystemExit, "装到一半坏了"): install()
            self.assertEqual((env / ".venv/old").read_text(), "原来那份", moved); self.assertFalse((env / ".venv/half").exists()); self.assertTrue(self.ok(env), moved)
            self.assertEqual(sorted(x.name for x in env.iterdir()), [".lock", ".venv", "lock.sha256", "python"], moved)

    def test_记号写到一半失败_新建的删掉_原来那份连记号放回去(self):
        d, env, install = self.installer(); self.assertEqual(install()[0], 0); (env / ".venv/old").write_text("原来那份")
        def full(path, mode="r", *a, **k):
            f = open(path, mode, *a, **k)
            if mode == "x":
                def boom(text): raise OSError(28, "磁盘满了")
                f.write = boom
            return f
        with unittest.mock.patch.object(intake, "open", full, create=True), self.assertRaisesRegex(OSError, "磁盘满了"): install()
        self.assertEqual((env / ".venv/old").read_text(), "原来那份"); self.assertTrue(self.ok(env))
        rmtree = shutil.rmtree  # 半成品的 .venv 删不掉：记号不能放回去，下次再装时换回原来那份
        def stuck(path, *a, **k): path == env / ".venv" or rmtree(path, *a, **k)
        with unittest.mock.patch.object(intake, "open", full, create=True), unittest.mock.patch.object(shutil, "rmtree", stuck), self.assertRaisesRegex(OSError, "磁盘满了"): install()
        self.assertFalse(self.ok(env), "半套环境不能看着像装好了"); (d / "bin/fail").write_text("")
        with self.assertRaisesRegex(SystemExit, "装到一半坏了"): install()
        self.assertEqual((env / ".venv/old").read_text(), "原来那份"); self.assertTrue(self.ok(env))

    def test_装的当中被停_子进程一起停_半成品删掉_原来那份在_装完信号处理还回去(self):
        import signal
        d, env, install = self.installer(); was = [signal.getsignal(x) for x in (signal.SIGTERM, signal.SIGHUP)]
        self.assertEqual(install()[0], 0); (env / ".venv/old").write_text("原来那份")
        self.assertEqual([signal.getsignal(x) for x in (signal.SIGTERM, signal.SIGHUP)], was)
        for sig in (signal.SIGTERM, signal.SIGHUP):
            p, child = self.running(d, env); p.send_signal(sig); said = p.communicate(timeout=60)
            for _ in range(100):
                if not self.alive(child): break
                threading.Event().wait(0.05)
            self.assertFalse(self.alive(child), f"{sig.name}：子进程还在跑"); self.assertIn(sig.name, said[1])
            self.assertEqual(sorted(x.name for x in env.iterdir()), [".lock", ".venv", "lock.sha256", "python"], sig.name)
            self.assertEqual((env / ".venv/old").read_text(), "原来那份"); (d / "bin/hold").unlink()

    def test_装完了在收尾时被停_清理照样跑完_不报停下了(self):
        import signal
        d, env, install = self.installer(); was = [signal.getsignal(x) for x in (signal.SIGTERM, signal.SIGHUP)]; rmtree = shutil.rmtree
        def late(path, *a, **k):
            if pathlib.Path(path).name.startswith(".new-"):
                for sig in (signal.SIGTERM, signal.SIGHUP): signal.raise_signal(sig)
            rmtree(path, *a, **k)
        with unittest.mock.patch.object(shutil, "rmtree", late): code, said = install()
        self.assertEqual(code, 0, said); self.assertNotIn("停下了", said); self.assertTrue(self.ok(env))
        self.assertEqual(sorted(x.name for x in env.iterdir()), [".lock", ".venv", "lock.sha256", "python"], "清理跑完了")
        self.assertEqual([signal.getsignal(x) for x in (signal.SIGTERM, signal.SIGHUP)], was)

    def test_一段没写出文件就当空的_打出原因_记进blank(self):
        self.env(); pdf = pathlib.Path(tempfile.mkdtemp(dir=HOME)) / "a.pdf"; pdf.write_bytes(b"%PDF-x"); intake.STAGING.mkdir(parents=True, exist_ok=True)
        def engine(*a, timeout):
            if (at := a[a.index("--page-start") + 1]) == "40": return types.SimpleNamespace(returncode=1, stdout="", stderr="转换失败，没有写：超时")
            if at == "80": raise subprocess.TimeoutExpired("x", timeout)
            pathlib.Path(a[a.index("-o") + 1]).write_text("# 题\n\n正文"); return types.SimpleNamespace(returncode=0, stdout="", stderr="")
        with contextlib.ExitStack() as cx:
            for m, k, v in ((intake, "engine", engine), (kb, "pdf_pages", lambda p: ["字"] * 90), (pdfcheck, "scanned", lambda p: False), (pdfcheck, "check", lambda *a, **k: []), (pdfcheck, "patch", lambda *a: ([], [])), (pdfcheck, "photo", lambda *a: []), (pdfcheck, "record", lambda *a: None), (pdfcheck, "report", lambda *a: None)): cx.enter_context(unittest.mock.patch.object(m, k, v))
            _, out = quiet(intake.from_pdf, Args(src=str(pdf), slug="gap", title=None, url=None, engine=None))
        d = intake.STAGING / "gap"; self.assertIn("没有写：超时", out); self.assertEqual(json.loads((d / "meta.json").read_text())["blank"], ["41-80", "81-90"]); self.assertIn("超过 25 分钟", out); self.assertEqual((d / "doc.md").read_text().count("正文"), 1); shutil.rmtree(d)


class Box(unittest.TestCase):
    """两处系统沙箱都不许叫系统在沙箱外面另开程序，也碰不到剪贴板、屏幕、本机端口、别的程序的 socket 和临时文件、开着的终端、系统设置；外面的文件读不到，也链接、克隆不进来。终端、链接和克隆用的是测试自己开的和建的；剪贴板和系统设置只问系统准不准，里面的东西不读。"""
    ASK = """import ctypes, os, socket, sys
ask = ctypes.CDLL('/usr/lib/libsandbox.dylib').sandbox_check; ask.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
L = ctypes.CDLL(None); L.bootstrap_look_up.argtypes = [ctypes.c_uint, ctypes.c_char_p, ctypes.c_void_p]; port = ctypes.c_uint.in_dll(L, 'bootstrap_port')
def shut(f):
    try: f(); return 0
    except PermissionError: return 1
new = lambda kind: socket.socket(kind)
got = [ask(os.getpid(), x, 0x40000000) for x in (b'lsopen', b'appleevent-send', b'job-creation')]
got += [int(L.bootstrap_look_up(port, x, ctypes.byref(ctypes.c_uint())) == 1100) for x in (b'com.apple.pasteboard.1', b'com.apple.windowserver.active')]
got += [shut(lambda: new(socket.AF_INET).connect(('127.0.0.1', int(sys.argv[2])))), shut(lambda: open(sys.argv[1] + '/f').read()), ask(os.getpid(), b'file-write-data', 0x40000001, ctypes.c_char_p(sys.argv[3].encode()))]
got += [shut(lambda: os.link(sys.argv[1] + '/f', os.environ['TMPDIR'] + '/l')), int(ctypes.CDLL(None, use_errno=True).clonefile((sys.argv[1] + '/f').encode(), (os.environ['TMPDIR'] + '/c').encode(), 0) != 0 and ctypes.get_errno() == 1)]
got += [ask(os.getpid(), x, 0) for x in (b'user-preference-read', b'user-preference-write')]
os.chdir(sys.argv[1]); got.append(shut(lambda: new(socket.AF_UNIX).connect('s'))); got += [ask(os.getpid(), b'file-read-data', 0x40000001, ctypes.c_char_p(x.encode())) for x in sys.argv[4:]]; os.chdir(os.environ['TMPDIR']); s = new(socket.AF_UNIX); s.bind('m'); s.listen(1); mine = shut(lambda: new(socket.AF_UNIX).connect('m')); os.unlink('m')
open('w', 'w').write('x'); open('/dev/null', 'w').write('x'); print(*got, '自己的', mine, shut(lambda: open('w').read()))"""
    MINE = [pathlib.Path(sys.base_prefix).resolve(), pathlib.Path(sys.prefix).resolve()]  # Python 装在家目录里的，要放它自己进去
    BREW = [p for p in ("/opt/homebrew/var", "/usr/local/var", "/opt/homebrew/etc") if os.path.isdir(p)]  # 数据目录要拦，etc 里的证书和 git 设置要读得到；不在的路径问不准

    def test_沙箱里碰不到外面的程序_自己的照用(self):
        out, root, was = (pathlib.Path(tempfile.mkdtemp(dir=HOME)).resolve() for _ in range(3)); s = socket.socket(socket.AF_UNIX); here = os.getcwd(); (out / "f").write_text("别人的")
        try: os.chdir(out); s.bind("s"); s.listen(9)  # 换进去再绑，socket 的路径不能超过 104 个字
        finally: os.chdir(here)
        pty = os.openpty(); [self.addCleanup(os.close, fd) for fd in pty]  # 自己开一个终端来问，不靠某个编号的那个开着
        web = socket.create_server(("127.0.0.1", 0)); self.addCleanup(web.close); self.addCleanup(s.close); port = web.getsockname()[1]; cmd = [sys.executable, "-I", "-c", self.ASK, str(out), str(port), os.ttyname(pty[1]), *self.BREW]; data = "".join("0 " if p.endswith("/etc") else "1 " for p in self.BREW)
        self.assertEqual(subprocess.run(cmd, capture_output=True, text=True, env={**os.environ, "TMPDIR": str(was)}).stdout, f"{'0 ' * 13}{'0 ' * len(self.BREW)}自己的 0 0\n", "沙箱外都准，说明问法是对的")
        self.assertEqual(wiki.boxed(root, *cmd, read=self.MINE).stdout, f"{'1 ' * 13}{data}自己的 0 0\n")
        with contextlib.ExitStack() as cx:
            for k, sub in (("BOX", ""), ("TMP", "tmp"), ("RAW", "horizon")): cx.enter_context(unittest.mock.patch.object(brief, k, root / "box" / sub))
            for proxy, want in (("http://proxy.example:8080", 1), (f"http://127.0.0.1:{port + 1 if port < 65535 else 1}", 1), (f"http://127.0.0.1:{port}", 0), (f"localhost:{port}", 0)):  # 代理开在本机的，只放它那一个口
                with unittest.mock.patch.dict(os.environ, {"HTTPS_PROXY": proxy}): self.assertEqual(brief.isolated(cmd, 30, read=self.MINE).stdout, f"1 1 1 1 1 {want} {'1 ' * 7}{data}自己的 0 0\n", proxy)

    def test_几条都写在规则里(self):  # job-creation 系统本来就拦，退掉这条上面那项不会红，所以另外看字
        for m in (wiki, brief):
            for rule in ("(deny lsopen)", "(deny appleevent-send)", "(deny job-creation)", "(deny user-preference-read)", "(deny user-preference-write)"): self.assertIn(rule, m.SHUT)
        self.assertEqual(wiki.SHUT, brief.SHUT)
        for d in ("/opt/homebrew/var", "/usr/local/var"): self.assertIn(f'(subpath "{d}")', brief.SHUT)
        self.assertNotIn("/opt/homebrew/etc", brief.SHUT)


class Brief(unittest.TestCase):
    def test_没要压缩却回压缩的也读得出(self):
        import gzip
        with site(lambda p: (200, {}, gzip.compress("<item>一条</item>".encode()))) as (u, _): self.assertIn("<item>一条", brief.get(u))

    def test_解压太大的不取(self):
        import gzip
        with site(lambda p: (200, {}, gzip.compress(b"x" * 101))) as (u, _), unittest.mock.patch.object(brief, "UNZIPPED", 100):
            with self.assertRaisesRegex(OSError, "解压后太大"): brief.get(u)

    def test_工具写的和报的文件_不在给它的目录里就不读(self):
        box = pathlib.Path(tempfile.mkdtemp(dir=HOME)); raw, tmp = box / "horizon", box / "tmp"; raw.mkdir(); tmp.mkdir()
        outside = box / "outside.json"; outside.write_text(json.dumps({"nominations": [{"heuristic_name": "外面的", "engagement_by_source": {}, "sources": []}], "items": []}))
        (raw / "ok.json").write_text("[]"); (raw / "link.json").symlink_to(outside)
        with unittest.mock.patch.object(brief, "BOX", box), unittest.mock.patch.object(brief, "RAW", raw), unittest.mock.patch.object(brief, "TMP", tmp):
            for artifact, ok in ((raw / "ok.json", True), (outside, False), (raw / "link.json", False), (pathlib.Path("/dev/zero"), False)):
                back = types.SimpleNamespace(returncode=0, stdout=json.dumps({"data": {"artifact": str(artifact)}}), stderr="")
                with unittest.mock.patch.object(brief, "isolated", lambda *a, **k: back):
                    if ok: self.assertEqual(brief.horizon(24), [])
                    else:
                        with self.assertRaisesRegex(RuntimeError, "没读", msg=str(artifact)): brief.horizon(24)
            def swept(cmd, *a, **k):
                d = pathlib.Path(cmd[cmd.index("--save-dir") + 1]); d.mkdir(); (d / "discover-nominations.json").symlink_to(outside); return types.SimpleNamespace(returncode=0, stdout="", stderr="")
            def offline(*a): raise OSError("不联网")
            with unittest.mock.patch.object(brief, "isolated", swept), unittest.mock.patch.object(brief, "get", offline): out = quiet(brief.hot, Args())[1]
        self.assertIn("没读", out); self.assertNotIn("外面的", out)

    def test_核对装好的工具时_它自己的git设置带的命令伤不到外面(self):
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)).resolve(); g = d / "base/x"; g.mkdir(parents=True); sh(g, "git", "init", "-q"); (g / "a").write_text("1"); sh(g, "git", "add", "."); sh(g, "git", "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "x")
        at = subprocess.run(["git", "-C", str(g), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        with contextlib.ExitStack() as cx:
            for k, v in {"BASE": d / "base", "BOX": d / "box", "TMP": d / "box/tmp", "RAW": d / "box/h", "PY": d / "base/py", "TOOLS": {"tools": [{"name": "x", "version": "1", "commit": at}]}}.items(): cx.enter_context(unittest.mock.patch.object(brief, k, v))
            self.assertEqual(list(brief.tool_problems()), []); sh(g, "git", "config", "core.fsmonitor", f"touch {d}/box/甲; false"); sh(g, "git", "config", "filter.z.clean", f"touch {d}/乙; cat"); (g / ".git/info/attributes").write_text("* filter=z\n"); os.utime(g / "a", (1, 1)); list(brief.tool_problems())
            self.assertFalse((d / "box/甲").exists(), "fsmonitor 不该跑"); self.assertFalse((d / "乙").exists(), "跑起来的也出不了沙箱"); (g / "a").write_text("22"); self.assertEqual(list(brief.tool_problems()), ["x 的代码被改过"])

    def test_换掉软链就停(self):
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)).resolve(); (d / "base").mkdir(); (d / "uv").mkdir(); (d / "else").mkdir(); (d / "link").symlink_to(d / "else"); ran = []
        for name, to in (("in-base", d / "base/python3"), ("in-uv", d / "uv/python3"), ("outside", d / "else/python3")): (d / name).symlink_to(to)
        with contextlib.ExitStack() as cx:
            for k, v in {"BASE": d / "base", "UVPY": d / "uv", "BOX": d / "box", "TMP": d / "box/tmp", "RAW": d / "box/h"}.items(): cx.enter_context(unittest.mock.patch.object(brief, k, v))
            cx.enter_context(unittest.mock.patch.object(brief.subprocess, "Popen", lambda cmd, **k: ran.append(cmd[2]) or contextlib.nullcontext(types.SimpleNamespace(args=cmd, returncode=0, communicate=lambda timeout: ("", "")))))
            for name in ("in-base", "in-uv"):
                with unittest.mock.patch.object(brief, "PY", d / name): brief.isolated(["true"], 5)
            self.assertIn(f'(subpath "{d / "uv"}")', ran[-1].split("(allow file-read-data")[1])
            for py, k, why in (("outside", {}, "不在"), ("in-base", {"write": [d / "link"]}, "是软链")):
                with unittest.mock.patch.object(brief, "PY", d / py), self.assertRaisesRegex(SystemExit, why): brief.isolated(["true"], 5, **k)
            with unittest.mock.patch.object(brief, "BOX", d / "link"), self.assertRaisesRegex(SystemExit, "是软链"): brief.isolated(["true"], 5)
            for k in ("TMP", "RAW"):
                with unittest.mock.patch.object(brief, k, d / "link"), self.assertRaisesRegex(SystemExit, "是软链", msg=k): brief.isolated(["true"], 5)
            (d / "box2").mkdir(); (d / "box2/home").symlink_to(d / "else")
            with unittest.mock.patch.object(brief, "BOX", d / "box2"), self.assertRaisesRegex(SystemExit, "是软链"): brief.isolated(["true"], 5)
        self.assertEqual((len(ran), list((d / "else").iterdir())), (2, []))

    def test_工具跑完把目录换成软链_它给的文件不读(self):
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)).resolve(); (d / "else/sub").mkdir(parents=True); (d / "else/sub/f.json").write_text("家里的文件")
        (d / "box").mkdir(); (d / "box/tmp").symlink_to(d / "else")  # 工具对自己能写的目录有权限，跑的时候可以这么换
        with unittest.mock.patch.object(brief, "BOX", d / "box"):
            for root in (d / "box/tmp", d / "box/tmp/sub"):
                with self.assertRaisesRegex(RuntimeError, "软链"): brief.theirs(root / ("f.json" if root.name == "sub" else "sub/f.json"), root)
        (d / "box2").symlink_to(d / "else")
        with unittest.mock.patch.object(brief, "BOX", d / "box2"), self.assertRaisesRegex(RuntimeError, "软链"): brief.theirs(d / "box2/sub/f.json", d / "box2/sub")
        (d / "over").symlink_to(d); (d / "real/tmp").mkdir(parents=True); (d / "real/tmp/f.json").write_text("自己的")  # BOX 上面是软链不算事
        with unittest.mock.patch.object(brief, "BOX", d / "over/real"): self.assertEqual(brief.theirs(d / "over/real/tmp/f.json", d / "over/real/tmp"), "自己的")

    def test_代理大小写都认_不接终端_超时整组停(self):
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)).resolve(); got = {}; stopped = []
        class P:
            args, returncode, pid = [], 0, 4321
            def __init__(self, cmd, **k): got.update(k)
            def __enter__(self): return self
            def __exit__(self, *a): pass
            def communicate(self, timeout):
                if timeout == 1: raise subprocess.TimeoutExpired("x", 1)
                return "", ""
        with contextlib.ExitStack() as cx:
            for k, v in {"BOX": d / "box", "TMP": d / "box/tmp", "RAW": d / "box/h", "PY": brief.BASE / "没有"}.items(): cx.enter_context(unittest.mock.patch.object(brief, k, v))
            cx.enter_context(unittest.mock.patch.object(brief.subprocess, "Popen", P)); cx.enter_context(unittest.mock.patch.object(brief.os, "killpg", lambda *a: stopped.append(a)))
            cx.enter_context(unittest.mock.patch.dict(os.environ, {"https_proxy": "http://h:1"}, clear=True))
            brief.isolated(["true"], 5); self.assertEqual((got["env"]["HTTPS_PROXY"], got["env"]["https_proxy"], got["stdin"], got["start_new_session"]), ("http://h:1", "http://h:1", subprocess.DEVNULL, True))
            with self.assertRaises(subprocess.TimeoutExpired): brief.isolated(["true"], 1)
        self.assertEqual(stopped, [(4321, brief.signal.SIGKILL)])

    def test_装工具只写得进它自己的目录(self):
        calls = []; base = pathlib.Path(tempfile.mkdtemp(dir=HOME))
        with unittest.mock.patch.object(brief, "BASE", base), unittest.mock.patch.object(brief, "TMP", base / "tmp"), unittest.mock.patch.object(brief, "isolated", lambda cmd, *a, **k: calls.append(k) or types.SimpleNamespace(returncode=0)): brief.install({"name": "x", "repo": "r", "commit": "c", "setup": ["uv", "sync"]})
        self.assertEqual({p for k in calls for p in k["write"]}, {base / "x", base / "python"}); self.assertEqual({k["UV_PYTHON_PREFERENCE"] for k in calls}, {"only-managed"}); self.assertEqual({k["UV_PYTHON_INSTALL_DIR"] for k in calls}, {str(base / "python")}); self.assertTrue(all("--python" in t["setup"] for t in brief.TOOLS["tools"] if t["setup"]), "不写版本，uv 会拿最新的 Python，依赖编译不过")

    def test_检查链接_拒绝脚本的只提醒_真坏的拦下(self):
        f = pathlib.Path(tempfile.mkdtemp(dir=HOME)) / "b.md"
        with site(lambda p: (int(p[1:4]), {}, b"")) as (u, _):
            for code, want in ((200, 0), (403, 0), (404, 1)):
                f.write_text(f"### 必须知道\n\n1. **一件事**（12-26）。[原文]({u}{code})\n")
                got, out = quiet(brief.done, Args(brief=str(f), check=True))
                self.assertEqual(got, want, code); self.assertEqual("不让脚本读" in out, code == 403)

    def test_第三方工具的运行数据都在家目录(self):
        for d in (brief.BOX, brief.RAW, brief.TMP, brief.RUNS, brief.STATE, brief.BRIEFS, brief.CONFIG):
            self.assertTrue(d.is_relative_to(SKILLS.parent), d)


class Evals(unittest.TestCase):
    """评测脚本开的会话：不加载 MCP，记忆不上命令行，换了目录隔离设置照样指得对。不开真会话。"""
    def test_触发测试不带MCP_系统提示走文件(self):
        rt = mod("_evals/run_triggers.py"); seen = []
        def popen(cmd, **k):
            f = pathlib.Path(cmd[cmd.index("--append-system-prompt-file") + 1]); seen.append((cmd, f.read_text(), f.stat().st_mode & 0o777, f))
            return types.SimpleNamespace(stdout=iter([]), kill=lambda: None, wait=lambda: None)
        with unittest.mock.patch.object(rt, "system", lambda: "记忆"), unittest.mock.patch.object(rt.subprocess, "Popen", popen): rt.ask("话", Args(model="m", effort="low"))
        cmd, text, mode, f = seen[0]; self.assertIn("--strict-mcp-config", cmd); self.assertNotIn("记忆", cmd); self.assertEqual((text, mode, f.exists()), ("记忆", 0o600, False))

    def test_换到别的目录跑_隔离设置是绝对路径(self):
        for name in ("run_task.py", "judge.py"):
            text = (SKILLS / "_evals" / name).read_text(); self.assertIn("loop.rules()", text, name); self.assertNotIn('".claude/settings.json")', text.replace('(box / ".claude/settings.json")', ""), name); self.assertNotIn('"--append-system-prompt",', text, name)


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
    unittest.main(verbosity=1)
