"""第一集 v3：中英两份稿子、配音、字幕和时间轴对不对得上。「清单 8」。

配音不进仓库，没有配音的机器上跳过后三条；成片的帧数由 frames.py 拿同一条时间轴去比。
"""

from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
EP = HOME.parents[1] / "episodes" / HOME.name / "s01-agent-loop"
AUDIO = EP / "video/public/audio"
SCRIPTS = next((p / "skills/arsenal/vibe-video/scripts" for p in HOME.parents if (p / "skills/arsenal/vibe-video/scripts/timeline.py").is_file()), None)
#: 语言 → 稿子、build 出来的那份、配音目录
LANGS = {"zh": ("narration.md", "narration.json", AUDIO), "en": ("narration.en.md", "narration.en.json", AUDIO / "en")}
#: 用这一集的断句把每一句拆成几屏。一屏放得下 36 个汉字宽，英文字母算半个。
SPLIT = """
import {screens, shown} from %s;
const fits = (t) => [...t].reduce((n, c) => n + (c > '\\xff' ? 1 : 0.5), 0) <= 36;
const said = JSON.parse(process.argv[1]);
console.log(JSON.stringify(Object.fromEntries(Object.entries(said).map(([lang, list]) => [lang, list.map((s) => screens(shown(s, lang), lang, fits).map((x) => x.t))]))));
"""


def script(lang: str) -> list[tuple[str, str]]:
    """稿子里的每一句：编号和字。读音标注 <行|HANG2> 只给配音看，去掉。"""
    lines = re.findall(r"^- \[(p\d-\d\d)\] (.+)$", (EP / "script" / LANGS[lang][0]).read_text(encoding="utf-8"), re.M)
    return [(i, re.sub(r"<([^|<>]+)\|[A-Z0-9]+>", r"\1", s)) for i, s in lines]


class InStep(unittest.TestCase):
    maxDiff = None

    def setUp(self) -> None:
        if not (EP / "look.lock.json").is_file():
            self.fail("没过：第一集还没换成 v3")

    def manifest(self, lang: str) -> list[dict]:
        path = LANGS[lang][2] / "manifest.json"
        if not path.is_file():
            self.skipTest("这台机器上没有第一集的配音")
        return json.loads(path.read_text(encoding="utf-8"))

    def test_sentence_ids(self) -> None:
        """清单 8：中英两份稿子的句子编号一一对上，不重不漏；build 出来的那份跟稿子一字不差。"""
        zh, en = ([i for i, _ in script(x)] for x in LANGS)
        self.assertTrue(zh, "稿子里一句都没读出来")
        self.assertEqual(zh, en)
        self.assertEqual(zh, sorted(set(zh)))
        for lang, (_, built, _) in LANGS.items():
            rows = json.loads((EP / "script" / built).read_text(encoding="utf-8"))
            self.assertEqual([(x["id"], x["text"]) for x in rows], script(lang), f"{lang} 改了稿子没 build")

    def test_every_sentence_has_a_beat(self) -> None:
        """清单 8：量过的落点表里每句都有，少一句，那句的动作就是估出来的。"""
        src = (EP / "video/src/design/voice.ts").read_text(encoding="utf-8")
        for lang in LANGS:
            part = src[src.index(f"\n  {lang}: {{") :]
            self.assertEqual(re.findall(r"'(p\d-\d\d)':", part[: part.index("\n  }")]), [i for i, _ in script(lang)], lang)

    def test_subtitles(self) -> None:
        """清单 8：一句拆成几屏，接起来跟稿子一字不差，只少句末那一个句号。"""
        version = subprocess.run(["node", "--version"], capture_output=True, text=True).stdout.strip("v\n").split(".") if shutil.which("node") else [0]
        if tuple(map(int, version[:2])) < (22, 18):
            self.skipTest("node 要 22.18 以上才能直接跑 .ts")
        code = SPLIT % json.dumps((EP / "video/src/look/subtitle.ts").as_uri())
        said = {x: [s for _, s in script(x)] for x in LANGS}
        run = subprocess.run(["node", "--no-warnings", "--input-type=module", "-e", code, json.dumps(said)], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        for lang, rows in json.loads(run.stdout).items():
            self.assertTrue(any(len(x) > 1 for x in rows), f"{lang} 一句都没拆，这条等于没测")
            self.assertEqual(["".join(x) for x in rows], [re.sub(r"[。.]$", "", s) for s in said[lang]], lang)

    def test_every_sentence_is_voiced(self) -> None:
        """清单 8：每句都有配音，配音清单里的字跟稿子逐字一样。"""
        for lang, (_, _, home) in LANGS.items():
            rows = self.manifest(lang)
            self.assertEqual([(x["id"], x["text"]) for x in rows], script(lang), f"{lang} 改了稿子没重新配音")
            self.assertEqual([x["id"] for x in rows if x["durationSec"] <= 0 or not (home / f"{x['id']}.mp3").is_file() or not (home / f"{x['id']}.mp3").stat().st_size], [], f"{lang} 这几句没有配音")

    def test_total_frames(self) -> None:
        """清单 8：总帧数等于片头、每句的时长加停顿、片尾加起来。"""
        if not SCRIPTS:
            self.skipTest("这里没有 vibe-video")
        rows = {x: self.manifest(x) for x in LANGS}
        sys.path.insert(0, str(SCRIPTS))
        import timeline

        c = json.loads((EP / "video/src/timing.json").read_text(encoding="utf-8"))
        for lang, m in rows.items():
            pause = [c["sentenceGapSec"] + (c["sceneGapSec"] if b and b["scene"] != a["scene"] else 0) for a, b in zip(m, [*m[1:], None])]
            parts = [c["leadInSec"], *(x["durationSec"] + p for x, p in zip(m, pause)), c["tailSec"]]
            self.assertEqual(timeline.total_duration_in_frames(m, c), sum(math.floor(s * c["fps"] + 0.5) for s in parts), lang)


if __name__ == "__main__":
    unittest.main()
