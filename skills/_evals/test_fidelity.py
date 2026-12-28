"""转换救法的自测：python3 -I test_fidelity.py。全用临时目录，不起转换引擎，约 1 秒。"""
import atexit, contextlib, importlib.util, io, json, os, pathlib, shutil, sys, tempfile, types, unittest

HOME = tempfile.mkdtemp(prefix="neg-fid-")
atexit.register(shutil.rmtree, HOME, ignore_errors=True)  # 临时家目录跑完就删
os.environ["MAXWELL_HOME"] = HOME
sys.dont_write_bytecode = True
SKILLS = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SKILLS / "internalization/scripts"), str(SKILLS / "perception/scripts")]
import intake, kb, pdfcheck
intake.STAGING.mkdir(parents=True, exist_ok=True)

HEAD = "Journal of Careful Tests, Volume Seven, December 2026"
LINES = {n: [f"Page {n} sentence {k} says something that no other page in this little paper ever says." for k in ("one", "two", "three", "four", "five", "six")] for n in range(1, 6)}


def paper(slug, body, root=None, tail="", check=None):
    """一篇 5 页的假论文。source.txt 比 source.pdf 新，就不会真去跑 pdftotext。"""
    d = (root or kb.CORPUS) / slug; (d / "assets").mkdir(parents=True)
    (d / "source.pdf").write_bytes(b"%PDF-fake"); (d / "source.txt").write_text("\f".join("\n".join([HEAD, *LINES[n]]) for n in range(1, 6)) + "\f")
    (d / "doc.md").write_text(body + (f"\n\n{pdfcheck.PATCH}\n{tail}" if tail else "") + "\n")
    (d / "meta.json").write_text(json.dumps({"slug": slug, "title": slug, "pages": 5, "source_url": f"https://example.com/{slug}", "sha256": {"source": slug}, "check": check or {}}))
    return d


def md(*pages, head=True):
    return "\n\n".join(p for n in pages for p in ([HEAD] if head else []) + [" ".join(LINES[n][:3]), " ".join(LINES[n][3:])])


def run(engines, **kw):
    """引擎换成现成的答案：{引擎名: 正文}，没列的当作没转出来。"""
    def fake(pdf, start, end, assets, method="auto"):
        return engines.get(method, "")
    real, intake.convert = intake.convert, fake; out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out): code = intake.redo(types.SimpleNamespace(**{"engine": None, **kw}))
    finally: intake.convert = real
    return code or 0, out.getvalue()


class Seam(unittest.TestCase):
    pages = ["\n".join([HEAD, *LINES[n]]) for n in range(1, 6)]

    def test_整页丢了_插回前后两页中间_剩下的页眉一起换掉(self):
        lines = (md(1, 2) + f"\n\n{HEAD}\n\n" + md(5)).split("\n"); i, j = pdfcheck.seam(lines, self.pages, 3, 4)
        self.assertIn("Page 2 sentence four", "\n".join(lines[:i])); self.assertIn("Page 5 sentence one", "\n".join(lines[j:]))
        self.assertNotIn(HEAD, "\n".join(lines[i - 1:i])); self.assertNotIn("Page", "\n".join(lines[i:j]))

    def test_转坏的那页在_只换那一页(self):
        lines = md(1, 2, 3, 4, 5).split("\n"); i, j = pdfcheck.seam(lines, self.pages, 3, 3); cut = "\n".join(lines[i:j])
        self.assertIn("Page 3 sentence one", cut); self.assertIn("Page 3 sentence six", cut)
        self.assertNotIn("Page 2", cut); self.assertNotIn("Page 4", cut)

    def test_头尾两页(self):
        lines = md(2, 3, 4, 5).split("\n"); i, j = pdfcheck.seam(lines, self.pages, 1, 1); self.assertEqual(i, 0); self.assertIn("Page 2 sentence one", "\n".join(lines[j:]))
        lines = md(1, 2, 3, 4).split("\n"); i, j = pdfcheck.seam(lines, self.pages, 5, 5); self.assertEqual(j, len(lines)); self.assertIn("Page 4 sentence six", "\n".join(lines[:i]))

    def test_紧挨着的公式留给隔壁页(self):
        lines = (md(1, 2, head=False) + "\n\n$$ E = mc^2 $$\n\n" + md(5, head=False)).split("\n"); i, j = pdfcheck.seam(lines, self.pages, 3, 4)
        self.assertNotIn("$$ E = mc^2 $$", lines[i:j])

    def test_顺序和扫描版认得出(self):
        flat = pdfcheck.squeeze(md(1, 2)); page = "\n".join(LINES[1] + LINES[2])
        self.assertEqual(pdfcheck.order(page, flat), 1.0); self.assertLess(pdfcheck.order("\n".join(LINES[2] + LINES[1]), flat), 0.6)
        self.assertTrue(pdfcheck.scanned(["", "3", "", "words " * 40])); self.assertFalse(pdfcheck.scanned(["words " * 40, ""]))


class Redo(unittest.TestCase):
    TAIL = "\n## 第 1 页缺的段落\n\n别的页的补丁\n\n## 第 3 页\n\n" + "\n".join(LINES[3]) + "\n"

    def test_挑最好的引擎_接回原位_补页区只去掉这一页(self):
        live = paper("good", md(1, 2, 4, 5), tail=self.TAIL, check={"patched": [3], "gone": []}); was = (live / "doc.md").read_text()
        code, out = run({"docling": "half " + LINES[3][0], "auto": md(3, head=False)}, slug="good", pages="3")
        d = intake.STAGING / "good"; text, _, tail = (d / "doc.md").read_text().partition(pdfcheck.PATCH); meta = json.loads((d / "meta.json").read_text())
        self.assertEqual(code, 0, out); self.assertEqual(meta["redo"][0]["engine"], "auto"); self.assertEqual(meta["check"]["patched"], [])
        self.assertLess(text.index("Page 2 sentence six"), text.index("Page 3 sentence one")); self.assertLess(text.index("Page 3 sentence six"), text.index("Page 4 sentence one"))
        self.assertIn("别的页的补丁", tail); self.assertNotIn("## 第 3 页", tail)
        self.assertEqual((live / "doc.md").read_text(), was); self.assertEqual([p.name for p in intake.STAGING.glob(".good*")], [])

    def test_图名统一成带页码的_旧图扔掉_语料库里的还在(self):
        live = paper("pics", md(1, 2) + "\n\n![](assets/fig_p3_1.png)\n\n" + md(4, 5)); (live / "assets/fig_p3_1.png").write_bytes(b"old"); (live / "assets/fig_p5_1.png").write_bytes(b"other page")
        def run_engine(*args, **_):
            out = pathlib.Path(args[-1]); (out.parent / "images").mkdir(); (out.parent / "images/img_p2_0.png").write_bytes(b"new"); out.write_text(md(3, head=False) + '\n\n<img src="./images/img_p2_0.png" alt="img_p2_0.png" />\n')
            return types.SimpleNamespace(stdout="", stderr="", returncode=0)
        real, intake.engine = intake.engine, run_engine
        try:
            with contextlib.redirect_stdout(io.StringIO()): code = intake.redo(types.SimpleNamespace(slug="pics", pages="3", engine="docling"))
        finally: intake.engine = real
        d = intake.STAGING / "pics"; self.assertFalse(code); self.assertEqual(sorted(p.name for p in (d / "assets").iterdir()), ["fig_p3_d0.png", "fig_p5_1.png"])
        self.assertIn('src="assets/fig_p3_d0.png"', (d / "doc.md").read_text()); self.assertEqual((live / "assets/fig_p3_1.png").read_bytes(), b"old")

    def test_没有更好的_正文不动(self):
        live = paper("same", md(1, 2, 3, 4, 5)); code, out = run({"docling": "nothing useful"}, slug="same", pages="3")
        self.assertEqual(code, 1); self.assertIn("正文没动", out); self.assertEqual((intake.STAGING / "same/doc.md").read_text(), (live / "doc.md").read_text())

    def test_伤到别的页就不换(self):
        paper("hurt", md(1, 2, 4, 5)); real = pdfcheck.seam; pdfcheck.seam = lambda lines, *_: (0, len(lines))  # 假装接缝认错，把整篇都换掉了
        try: code, out = run({"docling": md(3)}, slug="hurt", pages="3")
        finally: pdfcheck.seam = real
        self.assertEqual(code, 1); self.assertIn("会伤到第 [1, 2, 4, 5] 页", out)

    def test_页码写错(self):
        paper("bad", md(1))
        for pages in ("0", "4-9", "3-2", "abc", "3,4"):
            with self.assertRaises(SystemExit): run({}, slug="bad", pages=pages)

    def test_换掉语料库里的_旧版挪进存档(self):
        paper("swap", md(1, 2, 4, 5)); run({"docling": md(3, head=False)}, slug="swap", pages="3"); args = dict(slug="swap", ask=["sentence three"], force=None)
        with self.assertRaises(SystemExit), contextlib.redirect_stdout(io.StringIO()): intake.add(types.SimpleNamespace(**args, replace=False))
        with contextlib.redirect_stdout(io.StringIO()): intake.add(types.SimpleNamespace(**args, replace=True))
        self.assertIn("Page 3 sentence one", (kb.CORPUS / "swap/doc.md").read_text())
        old = list((kb.DATA / "archive/replaced").glob("swap-*")); self.assertEqual(len(old), 1); self.assertNotIn("Page 3 sentence one", (old[0] / "doc.md").read_text())


class Mineru(unittest.TestCase):
    """MinerU 的结束页算在内，转换器没减一；一段给 600 秒，超时就是空的。"""

    def test_先切出那几页再转_图的页码照原文_没交出来的图不留死链(self):
        calls, box = [], pathlib.Path(tempfile.mkdtemp(dir=HOME)); intake.STAGING.mkdir(parents=True, exist_ok=True)
        def run_engine(*args, **_):
            calls.append(args)
            if "parse-pdf" in args:
                out = pathlib.Path(args[-1]); (out.parent / "images").mkdir(); (out.parent / "images/img_p0_1.png").write_bytes(b"x"); out.write_text("![](images/img_p0_1.png)\n\n![](images/lost.jpg)\n<img src=\"./images/lost2.png\" alt=\"x\" />")
            return types.SimpleNamespace(stdout="", stderr="", returncode=0)
        real, intake.engine = intake.engine, run_engine
        try: text = intake.convert(pathlib.Path("whole.pdf"), 7, 8, box, "mineru")
        finally: intake.engine = real
        self.assertEqual(text, "![](assets/fig_p8_m1.png)"); self.assertEqual(calls[0][-2:], ("7", "8")); self.assertEqual(calls[1][2], calls[0][-3])
        self.assertEqual([calls[1][calls[1].index(k) + 1] for k in ("--page-start", "--page-end")], ["0", "1"])

    def test_十五页一段_空的那段报出来_入库拦下(self):
        pdf, seen = pathlib.Path(HOME) / "long.pdf", []; pdf.write_bytes(b"%PDF-fake"); out = io.StringIO()
        def fake(_, start, end, assets, method): seen.append((start, end)); return "" if start else "# Long\n\nwords"
        real = kb.pdf_pages, pdfcheck.pdf_pages, intake.convert; kb.pdf_pages = pdfcheck.pdf_pages = lambda p: [""] * 20; intake.convert = fake
        try:
            with contextlib.redirect_stdout(out): intake.from_pdf(types.SimpleNamespace(src=str(pdf), slug="long-scan", title=None, url=None, engine="mineru"))
        finally: kb.pdf_pages, pdfcheck.pdf_pages, intake.convert = real
        self.assertEqual(seen, [(0, 15), (15, 20)]); self.assertIn("第 16 到 20 页转出来是空的", out.getvalue())
        self.assertIn("16-20", intake.failed(json.loads((intake.STAGING / "long-scan/meta.json").read_text())))


class Guard(unittest.TestCase):
    def test_扫描版拦下_认出字了就放行(self):
        self.assertIn("扫描版", intake.failed({"pages": 30, "chars": 900, "check": {"scanned": True}}))
        self.assertIsNone(intake.failed({"pages": 30, "chars": 60000, "check": {"scanned": True}}))

    def test_扫描版不加引擎就停_暂存区里原来的东西不动(self):
        old = intake.STAGING / "scan-doc"; old.mkdir(parents=True); (old / "doc.md").write_text("上次转的")
        pdf = pathlib.Path(HOME) / "scan.pdf"; pdf.write_bytes(b"%PDF-fake"); real, kb.pdf_pages = kb.pdf_pages, lambda p: ["", "", ""]
        try:
            with self.assertRaisesRegex(SystemExit, "扫描版"): intake.from_pdf(types.SimpleNamespace(src=str(pdf), slug="scan-doc", title=None, url=None, engine=None))
        finally: kb.pdf_pages = real
        self.assertEqual((old / "doc.md").read_text(), "上次转的")

    def test_扫描版没法只重跑几页(self):
        d = paper("scan-redo", "一张图"); (d / "source.txt").write_text("\f" * 5)
        with self.assertRaisesRegex(SystemExit, "没有原文可比"): run({"docling": "x"}, slug="scan-redo", pages="1")

    def test_粘成一串的英文拦下_补好空格再核一次就放行(self):
        d = paper("scan-glue", "Inrecentyearstherapidrise oflargelanguagemodelsandagents " * 60); (d / "source.txt").write_text("\f" * 5)
        def verdict():
            with contextlib.redirect_stdout(io.StringIO()): pdfcheck.record(d, pdfcheck.check(d))
            return intake.failed(json.loads((d / "meta.json").read_text()))
        self.assertIn("粘成了一串", verdict()); (d / "doc.md").write_text("In recent years the rapid rise of large language models and agents " * 60); self.assertIsNone(verdict())

    def test_验收只认转换器自己转的_补页和乱序都不算过(self):
        d = paper("gate", md(1, 2, 4, 5), tail="\n## 第 3 页\n\n" + "\n".join(LINES[3]) + "\n")
        bad, _ = pdfcheck.gate(d, 1, 5); self.assertEqual([r[0] for r in bad], [3])
        (d / "doc.md").write_text(md(1, 2, 3, 4, 5)); bad, tidy = pdfcheck.gate(d, 1, 5); self.assertEqual((bad, tidy), ([], 1.0))
        (d / "doc.md").write_text(md(4, 5, 1, 2, 3)); bad, tidy = pdfcheck.gate(d, 1, 5); self.assertEqual(bad, []); self.assertLess(tidy, 0.85)

    def test_浏览器存下来的网页(self):
        page = "<html><body><article>" + "".join(f"<p>{' '.join(v)}</p>" for v in LINES.values()) + "</article></body></html>"
        got = {"md": "\n\n".join(" ".join(v) for v in LINES.values()), "title": "渲染后的页面", "author": None, "date": None}
        fetch, engine = intake.fetch, intake.engine; intake.fetch = lambda *a: self.fail("给了 --html 就不该再去抓"); intake.engine = lambda *a, **k: types.SimpleNamespace(returncode=0, stdout=json.dumps(got), stderr="")
        try:
            for slug, raw in (("plain-html", page), ("json-html", json.dumps(page))):
                f = pathlib.Path(HOME) / f"{slug}.html"; f.write_text(raw)
                with contextlib.redirect_stdout(io.StringIO()): intake.from_web(types.SimpleNamespace(src="https://example.com/spa", slug=slug, title=None, html=str(f)))
                self.assertTrue((intake.STAGING / slug / "source.html").read_text().startswith("<html>")); self.assertEqual(json.loads((intake.STAGING / slug / "meta.json").read_text())["check"]["kept"], 1.0)
        finally: intake.fetch, intake.engine = fetch, engine


if __name__ == "__main__":
    unittest.main()
