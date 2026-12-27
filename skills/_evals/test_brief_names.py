"""简报登记前那道检查：公开扫描和公司项目名。名字和词全是现编的。python3 -I test_brief_names.py"""
import contextlib, importlib.util, io, os, pathlib, re, sys, tempfile, types, unittest, unittest.mock

HOME = pathlib.Path(tempfile.mkdtemp(prefix="maxwell-test-"))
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
        self.assertEqual(len(list(pc.scan("x.md", "还有 **Wicker** 那边", rules))), 1, "原文报过的那一行，洗过的那份不再报")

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

    def test_上一版拦得住的写法_现在一种不少(self):
        """上一版只拿原文比。名字前后换着拼，凡是那样比得上的，现在一样比得上。"""
        def before(name):
            words = name.split()
            body = re.escape(name) if len(words) == 1 else r"(?i:" + r"[\s_-]*".join(map(re.escape, words)) + ")"
            if len(words) > 1 and words[-1].endswith("s"): body = body[:-1] + "?)"
            return re.compile(f"(?<![A-Za-z0-9]){body}(?![A-Za-z0-9])")
        pc, edges, old = brief.scanner(), ["", " ", "™", "①", "¹", "²", "℠", "ª", "½", "`", "*", "**", "_", "\u200b", "\u00ad", "（", "。", "中", "-", "[", "](x)", "> ", "Ａ", "１"], 0
        for name in ("Wicker", "Zorblat Tide Table", "Glim Kilns"):
            was, now = before(name), pc.readings(name)
            for s in (f"{a}{name}{b}" for a in edges for b in edges):
                if was.search(s): old += 1; self.assertTrue(pc.named(now, s, pc.plain(s)), ascii(s))
        self.assertGreater(old, 1000, "对照本身得真的比到东西")

    def test_清单里的项目名一个不漏(self):
        note = "- 公开词：Zorblat Tide Table（潮汐表、养蜂（中蜂））、Wicker(weaving, reeds)、Glim Kilns。后面的话不算。\n别的行。\n"
        self.assertEqual(brief.scanner().project_names(note), ["Zorblat Tide Table", "Wicker", "Glim Kilns"])


if __name__ == "__main__":
    unittest.main()
