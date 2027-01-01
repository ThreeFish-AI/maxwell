"""文案的检查：现在的稿子过；套话、问句、点别的集、画面上的英文、英文口播，弄坏一处就红。

稿子拷到临时目录里弄坏，仓库里那份不动。材料不进仓库，--material 那一条用稿子自己的出处拼一份假的。
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
SCRIPTS = HOME / "scripts"


def load(root: Path):
    spec = importlib.util.spec_from_file_location("check_scripts", root / "check.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


check = load(SCRIPTS)


def run(root: Path, *argv: str) -> tuple[int, str]:
    """在 root 那份稿子上跑它自己的 check.py。不另起进程，机器忙的时候也快。"""
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try:
            code = load(root).main(list(argv))
        except SystemExit as e:  # 参数写错
            code = e.code
    return code, out.getvalue()


class Broken(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.top = top = Path(tmp.name).resolve()
        self.home = top / "series-assets" / HOME.name / "scripts"
        self.home.mkdir(parents=True)
        for name in ("check.py", "course-words.txt"):
            shutil.copy(SCRIPTS / name, self.home)
        self.eps = {}
        for ep, d in check.find()[0].items():
            to = top / d.relative_to(HOME.parents[1])
            to.mkdir(parents=True)
            for name in ("narration.md", "directing.md", "narration.en.md"):
                if (d / name).is_file():
                    shutil.copy(d / name, to)
            self.eps[ep] = to
        self.drafts = {ep: d for ep, d in self.eps.items() if (d / "directing.md").is_file()}

    def edit(self, ep: str, pat: str, new: str, name: str = "narration.md") -> None:
        p = self.eps[ep] / name
        text, n = re.subn(pat, new, p.read_text(encoding="utf-8"), count=1, flags=re.M)
        self.assertEqual(n, 1, f"{p} 里没有要弄坏的那一处：{pat}")
        p.write_text(text, encoding="utf-8")

    def red(self, want: str, *argv: str) -> None:
        code, out = run(self.home, *argv)
        self.assertIn(want, out)
        self.assertEqual(code, 1, out)

    def green(self, *argv: str) -> str:
        code, out = run(self.home, *argv)
        self.assertEqual(code, 0, out)
        return out

    def test_now(self) -> None:
        """仓库里现在的稿子，照 README 那条命令跑一遍。"""
        done = subprocess.run([sys.executable, str(SCRIPTS / "check.py")], capture_output=True, text=True)
        out = done.stdout + done.stderr
        self.assertEqual(done.returncode, 0, out)
        self.assertIn("跳过了：没给 --material", out)
        self.assertEqual(out.count("✓ s"), len(self.drafts), "有一集没查到")

    def test_stock_phrase(self) -> None:
        """「……走一遍」的报幕句：加到刚好上限还过，再多一集就红。"""
        name = "「……走一遍」开场的报幕句"
        had, most = map(int, re.search(name + r"：(\d+) 集，最多 (\d+) 集", self.green()).groups())
        free = [ep for ep, d in self.drafts.items() if not re.search(r"走一[遍趟]|试一回", (d / "narration.md").read_text(encoding="utf-8"))]
        for ep in free[: most - had]:
            self.edit(ep, r"^(- \[p3-02\] )", r"\1拿它走一遍。")
        self.assertIn(f"✓ {name}：{most} 集", self.green())
        self.edit(free[most - had], r"^(- \[p3-02\] )", r"\1拿它走一遍。")
        self.red(f"✗ {name}：{most + 1} 集，最多 {most} 集")

    def test_late_question(self) -> None:
        ep = next(iter(self.drafts))
        self.edit(ep, r"^(- \[p0-02\] )", r"\1" + "这件事说来话长，" * 15)
        self.red("个字才问完")

    def test_other_episode(self) -> None:
        for word in ("上一集说过", "第三集会讲"):
            with self.subTest(word):
                ep = next(iter(self.drafts))
                self.edit(ep, r"^(- \[p1-01\] )", rf"\1{word}，")
                self.red("p1-01 提到了别的集或顺序")
                self.edit(ep, rf"{word}，", "")
        self.green()

    def test_english_on_screen(self) -> None:
        ep = next(iter(self.drafts))
        for name, pat in (("narration.md", r"^(> 画面：.*)$"), ("directing.md", r"^(\| p\d-\d\d.*\|)$")):
            with self.subTest(name):
                self.edit(ep, pat, r"\1 `FooBarBaz`", name)
                self.red("的字 FooBarBaz 口播没说")
                self.edit(ep, r" `FooBarBaz`", "", name)
        self.green()

    def english(self) -> str:
        """找一集有英文稿的。"""
        ep = next((ep for ep, d in self.drafts.items() if (d / "narration.en.md").is_file()), None)
        return ep or self.skipTest("还没有英文稿")

    def test_english_sentence_missing(self) -> None:
        ep = self.english()
        self.edit(ep, r"^- \[p1-02\] .*\n", "", "narration.en.md")
        self.red("英文 句号跟中文对不上：少 ['p1-02']，多 []")

    def test_english_with_chinese(self) -> None:
        ep = self.english()
        self.edit(ep, r"^(- \[p1-02\] .*)$", r"\1 托盘", "narration.en.md")
        self.red("英文 p1-02 里有中文「托」")

    def test_english_absent(self) -> None:
        """还没写英文的集跳过，说一声，不算错。"""
        ep = self.english()
        (self.eps[ep] / "narration.en.md").unlink()
        self.assertRegex(self.green(), rf"✓ {ep}-.*英文稿还没有，跳过")

    def test_moved_episode(self) -> None:
        """照 README 搬走一集，还查得到，跟隔壁那集撞了也数得出；两处都留就红。"""
        here = {ep: d for ep, d in self.drafts.items() if d.parent == self.home}
        if not here:
            self.skipTest("稿子都搬走了")
        ep, old = next(iter(here.items()))
        new = self.top / "episodes" / HOME.name / old.name / "script"
        new.mkdir(parents=True)
        for p in old.glob("*.md"):
            p.rename(new / p.name)
        self.assertIn(f"✓ {old.name} ", self.green(ep))
        self.eps[ep] = new
        every = sorted(self.eps)
        at = min(every.index(ep), len(every) - 2)  # 跟后一集配对，最后一集就跟前一集
        pair = every[at : at + 2]
        for x in pair:
            self.edit(x, r"^(- \[p4-02\] )", r"\1你不用再盯着，")
        self.red(" 和 ".join(pair))
        shutil.copytree(new, old, dirs_exist_ok=True)
        self.red(f"FAIL {ep} 有两份稿子")

    def test_material(self) -> None:
        """出处的原话对得上就过，对不上就红；单子上的词材料里没有也红。"""
        mat = self.top / "material"
        (mat / "course").mkdir(parents=True)
        (mat / "docs").mkdir()

        def put(name: str, text: str) -> None:
            p = mat / name
            p.parent.mkdir(parents=True, exist_ok=True)
            with p.open("a", encoding="utf-8") as f:
                f.write(text + "\n")

        for word, name in check.read_words().values():
            put(name, word)
        quotes = []
        for ep, d in self.drafts.items():
            for r in (d / "directing.md").read_text(encoding="utf-8").split("## 出处", 1)[1].splitlines():
                c = check.cells(r)
                if r.startswith("| p") and len(c) >= 4:
                    put(re.sub(r"[`\s]", "", c[3]), c[2])
                    quotes.append((ep, c[2]))
        self.assertNotIn("跳过了", self.green("--material", str(mat)))
        ep, quote = next(q for q in quotes if "..." not in q[1] and len(q[1]) > 10)
        self.edit(ep, re.escape(f"| {quote} |"), f"| 压根没这句{quote} |", "directing.md")
        self.red("的原话在", "--material", str(mat))
        self.edit(ep, re.escape(f"压根没这句{quote}"), quote.replace("\\", r"\\"), "directing.md")
        (self.home / "course-words.txt").write_text((SCRIPTS / "course-words.txt").read_text(encoding="utf-8") + "FooBarBaz\tcourse/README-zh.md\n", encoding="utf-8")
        self.red("FooBarBaz 在 course/README-zh.md 里搜不到", "--material", str(mat))


if __name__ == "__main__":
    unittest.main()
