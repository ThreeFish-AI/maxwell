"""简报登记前那道检查：公开扫描和公司项目名。名字和词全是现编的。python3 -I test_brief_names.py"""
import atexit, contextlib, importlib.util, io, os, pathlib, re, shutil, sys, tempfile, types, unicodedata, unittest, unittest.mock

HOME = pathlib.Path(tempfile.mkdtemp(prefix="maxwell-test-"))
atexit.register(shutil.rmtree, HOME, ignore_errors=True)  # 临时家目录跑完就删
os.environ["MAXWELL_HOME"] = str(HOME)
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("brief", pathlib.Path(__file__).resolve().parents[1] / "daily-brief/scripts/brief.py")
brief = importlib.util.module_from_spec(spec); spec.loader.exec_module(brief)

NOTES, TERMS = HOME / "data/private-notes.md", HOME / "data/private-terms.txt"
NOTE = "- 2026-01-01 现编的清单，公开词：Zorblat Tide Table（潮汐表、养蜂）、Wicker（藤编）、Glim Kilns（制陶）。\n"
WORD = "vexillo"  # 现编的词表词


class BriefNames(unittest.TestCase):
    def setUp(self):
        NOTES.parent.mkdir(exist_ok=True); NOTES.write_text(NOTE); TERMS.write_text(WORD + "\n")
        self.box = pathlib.Path(tempfile.mkdtemp(dir=HOME)); (self.box / "runs/daily").mkdir(parents=True); (self.box / "runs/daily/latest.json").write_text('{"urls": [], "seen": []}')
        for k, v in {"STATE": self.box / "state", "RUNS": self.box / "runs", "RAW": self.box / "raw", "get": lambda *a: ""}.items():  # 不联网，不碰真的登记
            p = unittest.mock.patch.object(brief, k, v); p.start(); self.addCleanup(p.stop)

    def done(self, body, check=True):
        f = self.box / "b.md"; f.write_text(f"**1 月 1 日**：现编。\n\n### 必须知道\n\n1. **一件事**（01-01）。{body}[原文](https://example.org/a)\n")
        out = io.StringIO()
        with contextlib.redirect_stdout(out): code = brief.done(types.SimpleNamespace(brief=str(f), check=check))
        return code or 0, out.getvalue()

    def test_带项目名的拦下_点行号和类别_不打印名字_不登记(self):
        code, out = self.done("跟你的关系：Zorblat Tide Table 可以试试。" + "很" * 200, check=False)
        self.assertEqual(code, 1, out); self.assertIn("第 5 行：公司项目名", out); self.assertNotIn("zorblat", out.lower())
        self.assertFalse((self.box / "state").exists(), "不该登记")

    def test_几个词的名字_大小写和连接写法都认(self):
        for s in ("zorblat tide table", "ZORBLAT TIDE TABLE", "Zorblat-Tide-Table", "zorblat_tide_table", "ZorblatTideTable", "Zorblat&nbsp;Tide&nbsp;Table", "Glim Kiln"):
            self.assertEqual(self.done(f"跟 {s} 有关。")[0], 1, s)

    def test_单独一个词的名字_大小写一致整词才拦(self):
        for s in ("Wicker", "跟Wicker有关", "(Wicker)"): self.assertEqual(self.done(s)[0], 1, s)
        for s in ("wicker 满天飞", "WICKER", "Wickerwork 出新版", "BoxWicker", "Wicker2"): self.assertEqual(self.done(s)[0], 0, s)

    def test_链接地址里的不查项目名_词表照查(self):
        self.assertEqual(self.done("[帖子](https://example.org/zorblat-tide-table/Wicker) 和 https://example.org/Zorblat%20Tide%20Table ")[0], 0)
        code, out = self.done(f"[帖子](https://example.org/{WORD}) ")
        self.assertEqual(code, 1); self.assertIn("词表里的词", out)

    def test_词表里的词和密钥_拦下也不打印(self):
        for bad, kind in ((WORD, "词表里的词"), ("ghp_" + "a1b2" * 10, "GitHub 或 GitLab token")):
            code, out = self.done(f"跟 {bad} 有关。")
            self.assertEqual(code, 1, out); self.assertIn(f"第 5 行：{kind}", out); self.assertNotIn(bad, out)

    def test_换成公开说法的照常登记(self):
        code, out = self.done("跟你的关系：养蜂和制陶那边可以试试。", check=False)
        self.assertEqual(code, 0, out); self.assertNotIn("没查", out); self.assertTrue((self.box / "state/reported.json").exists())

    def test_没有这两份本机文件的克隆照样能跑_说一声没查(self):
        NOTES.unlink(); TERMS.unlink()
        code, out = self.done("跟 Zorblat Tide Table 有关。")
        self.assertEqual(code, 0, out); self.assertIn("没查项目名", out); self.assertIn("没查词表", out)
        self.assertEqual(self.done("ghp_" + "a1b2" * 10)[0], 1, "密钥在克隆里也要拦")

    def test_家目录里词表没了就停(self):
        TERMS.unlink()
        with self.assertRaisesRegex(SystemExit, "没有词表"): self.done("一句话。", check=False)
        self.assertFalse((self.box / "state").exists())

    def test_笔记里认不出项目清单就停(self):
        NOTES.write_text("清单挪到别处了。\n")
        with self.assertRaisesRegex(SystemExit, "没认出项目清单"): self.done("一句话。", check=False)
        self.assertFalse((self.box / "state").exists())

    def test_全仓扫描也认项目名_算自己配的写法_单个词的大小写一致整词才认(self):
        NOTES.write_text(NOTE); pc = brief.scanner()
        rules = pc.rules(); find = lambda t: [h for h in pc.scan("x.md", t, rules)]
        for s in ("跟 Zorblat Tide Table 有关", "zorblat_tide_table 接口", "Glim Kilns 那边"):
            got = find(s); self.assertEqual(len(got), 1, (s, got)); self.assertIn("自己配的写法", got[0]); self.assertNotIn(s.split()[1], got[0]); self.assertNotIn("zorblat", got[0].lower().replace("x.md", ""))
        self.assertEqual(len(find("Wicker 满天飞")), 1)
        for s in ("wicker", "养蜂"): self.assertEqual(find(s), [], s)

    def test_两份本机文件都没有的克隆_全仓扫描照样能跑(self):
        NOTES.unlink(); TERMS.unlink(); pc = brief.scanner()
        self.assertEqual([k for k, rx in pc.secrets() if rx.search("跟 Zorblat Tide Table 有关")], [])

    def test_复数和加粗在简报里也拦(self):
        for s in ("Zorblat Tide Tables", "Wickers", "Zorblat **Tide** Table", "Ｗｉｃｋｅｒ"): self.assertEqual(self.done(f"跟 {s} 有关。")[0], 1, s)

    def test_记号把名字和旁边的字粘住也拦_简报和全仓一样(self):
        """上一版拦得住的一种不少；每一种都是洗过以后会跟旁边粘成一个词的。"""
        pc = brief.scanner(); rules = pc.rules()
        stuck = ["Zorblat Tide Table™ 上线", "①Wicker 上线", "接入 Wicker¹ 了", "Wicker² 版", "Wicker℠ 服务", "Wickerª 版", "½Wicker", "the`Wicker` 接口", "Wicker`api` 接口",
                 "the\u200bWicker", "Wicker\u200bapi", "v2**Wicker**", "**Wicker**v2"]
        for s in stuck:
            with self.subTest(s):
                self.assertEqual(self.done(f"跟 {s} 有关。")[0], 1); got = list(pc.scan("x.md", s, rules)); self.assertEqual(len(got), 1, got); self.assertIn("自己配的写法", got[0])
        self.assertEqual(len(list(pc.scan("x.md", "还有 **Wicker** 那边", rules))), 1, "原文报过的那一处，洗过的那份不再报")

    def test_名字中间的长短横_链接和引用折行也认(self):
        pc = brief.scanner(); rules = pc.rules()
        for s in ("Zorblat\u2013Tide\u2013Table", "Zorblat\u2011Tide Table", "Zorblat\u2014Tide Table", "Zorblat [Tide](https://example.org/x) Table", "> Zorblat Tide\n> Table", "> > Zorblat Tide\n> > Table"):
            with self.subTest(s):
                self.assertEqual(len(list(pc.scan("x.md", s, rules))), 1); self.assertEqual(self.done(f"跟 {s} 有关。")[0], 1)

    def test_清单里的名字自带全角或兼容字符_原样和半角都对得上(self):
        NOTES.write_text("- 公开词：云帆系统Ⅱ、潮汐平台²、ＡＢ中台、Kiln！X。\n"); pc = brief.scanner(); rules = pc.rules()
        for s in ("云帆系统Ⅱ", "云帆系统II", "潮汐平台²", "潮汐平台2", "ＡＢ中台", "AB中台", "Kiln！X", "Kiln!X"):
            with self.subTest(s):
                self.assertEqual(self.done(f"跟 {s} 有关。")[0], 1); self.assertTrue(list(pc.scan("x.md", f"跟 {s} 有关", rules)))

    def test_前两版拦得住的写法_现在一种不少(self):
        """两版对照：原名直接比原文的，和原名比洗过的正文的（不拆链接）。名字前后换着拼，它们比得上的现在一样比得上。"""
        def rx(name):
            words = name.split()
            if len(words) > 1: words[-1] = re.sub(r"(?<=..)[sS]$", "", words[-1])
            body = r"[\s_-]*".join(map(re.escape, words))
            return re.compile(f"(?<![A-Za-z0-9])(?:{body if len(words) == 1 else f'(?i:{body})'})(?i:s)?(?![A-Za-z0-9])")
        def washed(text):
            return re.sub(r"[*`\u00ad\u200b-\u200f\u2060\ufeff]|(?<![A-Za-z0-9])_+|_+(?![A-Za-z0-9])", "", unicodedata.normalize("NFKC", text))
        pc, old = brief.scanner(), 0
        edges = ["", " ", "™", "①", "¹", "℠", "½", "`", "**", "_", "\u200b", "中", "-", "> ", "１", "[v2](u)", "[API](u)", "[文](u)", "[", "](x)"]
        for name, spelled in (("Wicker", ["Wicker", "Wick**er**", "Wick\u200ber", "Ｗｉｃｋｅｒ"]), ("Zorblat Tide Table", ["Zorblat Tide Table", "Zorblat **Tide** Table"]), ("Glim Kilns", ["Glim Kilns", "Glim Kiln"])):
            was, now = rx(name), pc.readings(name)
            for s in (f"{a}{body}{b}" for body in spelled for a in edges for b in edges):
                if was.search(s) or was.search(washed(s)): old += 1; self.assertTrue(pc.named(now, pc.passes(s)), ascii(s))
        self.assertGreater(old, 1000, "对照本身得真的比到东西")

    def test_同一行两处_放行一处带不过另一处(self):
        pc = brief.scanner(); rules = pc.rules()
        for s in ("Wicker 一处，另一处 Wick**er**", "Wick**er** 一处，另一处 Wicker", "Wicker 一处，另一处 Wick\u200ber", "Wicker 一处，另一处 Ｗｉｃｋｅｒ",
                  "Zorblat Tide Table 一处，另一处 Zorblat [Tide](u) Table", "[API](u)Zorblat **Tide** Table，还有 Zorblat Tide Table", "Wicker，[x](docs/Wick*er.md)", "**Wicker** Wick**er**"):
            with self.subTest(s):
                got = list(pc.scan("x.md", s, rules)); self.assertEqual(len(got), 2, got); self.assertEqual(len(set(got)), 2, "两处打出来的行不能一样，放行才认得出是哪一处")

    def test_打码按路径段_哪段命中整段换掉_盖不住就整个不打(self):
        TERMS.write_text("zorb\nzorblatium\n甲/乙\n"); pc = brief.scanner(); rs = pc.rules()
        for name, want in (("docs/zorblatium.md", "docs/＊"), ("docs/Glim Kilns/plan.md", "docs/＊/plan.md"), ("docs/甲/乙.md", "…")):
            self.assertRegex(pc.cover(name, rs), f"^{want} #[0-9a-f]{{12}}$")
        self.assertRegex(pc.cover("docs/Wicker.md@0123456ab", rs), r"^docs/＊ #[0-9a-f]{12}@0123456ab$"); self.assertEqual(pc.cover("docs/plain.md", rs), "docs/plain.md")

    def test_下划线紧挨着链接_先拆链接那一遍认得出_报过的不重报(self):
        pc = brief.scanner(); rs = pc.rules(); long = "a_[b](http://x.io/abcdefghijk) "  # 链接长，几份里的位置差得远
        for s in ("snake_[W](u)icker", "x_[Zorblat](u) Tide Table", "- [a](u)_Wick[er](u)", "x_[Zorblat](u) Tide\nTable 在这", "x_[y](u) 一行\n另一行 Wick**er**", "x_[y](u)\n[a](u) Wick**er**",
                  long + "Wick**er**", long + "Zorblat [Tide](u) Table", "`a` `b` `c` `d` " + long + "Wick**er**"):  # 同一行：前两份里只有一份报过的
            with self.subTest(s): self.assertEqual(len(list(pc.scan("x.md", s, rs))), 1)
        self.assertEqual(len(list(pc.scan("x.md", "Wick**er** - [a](u)_Wick[er](u)", rs))), 2, "只有第四份认得出的那处照报")
        self.assertEqual(len(list(pc.scan("x.md", "x_[Glim](http://w.io/Glim*Kilns) Kilns", rs))), 2, "两处首尾交叠、配到的字不重，是两处")

    def test_原文里就有的先编号_列号照原文_去掉记号才认出的写明(self):
        pc = brief.scanner(); rs = pc.rules()
        got = lambda s: [re.search(r"本行第 (\d+) 处，(去掉记号后)?第 (\d+) 列", x).groups("") for x in pc.scan("x.md", s, rs)]
        self.assertEqual(got("Wicker Wicker Wick*er"), [("1", "", "1"), ("2", "", "8"), ("3", "去掉记号后", "15")])
        self.assertEqual(got("Wick**er** 和 Wicker"), [("1", "", "14"), ("2", "去掉记号后", "1")])
        self.assertEqual(got("[a](http://x.io/abcdefghijk) Wicker")[0], ("1", "", "30"))

    def test_清单里的项目名一个不漏(self):
        note = "- 公开词：Zorblat Tide Table（潮汐表、养蜂（中蜂））、Wicker(weaving, reeds)、Glim Kilns。后面的话不算。\n别的行。\n"
        self.assertEqual(brief.scanner().project_names(note), ["Zorblat Tide Table", "Wicker", "Glim Kilns"])


if __name__ == "__main__":
    unittest.main()
