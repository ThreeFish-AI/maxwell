"""画面上的词几时出来：行里停过的（两句之间、逗号后面、念到一半换气），词按它那一段算，不被停顿带早；没停过的行跟以前一帧不差。

录音用的是假的：直接给量到的静音。算落点用的是 look/clock.ts 本身，要 node 22.18 以上，低了就跳过。
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SKELETON = Path(__file__).resolve().parents[1] / "skeleton"
ONSETS, CLOCK, EMPTY = (SKELETON / x for x in ("script/voice-onsets.py", "video/src/look/clock.ts", "video/src/design/voice.ts"))
FPS = 30
#: 直接跑 .ts：引进来的路径没写后缀，补上
WORD = """
import {registerHooks} from 'node:module';
registerHooks({resolve: (s, c, next) => next(/^\\.\\.?\\//.test(s) && !/\\.\\w+$/.test(s) ? s + '.ts' : s, c)});
const {makeClock} = await import(process.argv[1]);
const {lang, line, words} = JSON.parse(process.argv[2]);
const c = makeClock([line], 0, lang);
console.log(JSON.stringify(words.map((w) => c.word(line.id, w, w))));
"""


def frames(lang: str, text: str, words: list[str], dur: float, gaps: list[tuple[float, float]], lead: float = 0.0, tail: float = 0.3) -> list[float]:
    """一行录音长 dur 秒，中间静音在 gaps：先用 voice-onsets.py 写表，再用 clock.ts 读 → 每个词在第几秒出来。"""
    spec = importlib.util.spec_from_file_location("onsets", ONSETS)
    onsets = importlib.util.module_from_spec(spec)
    with mock.patch.object(sys, "dont_write_bytecode", True):
        spec.loader.exec_module(onsets)
    row = {"id": "p0-01", "dur": dur, "lead": lead, "tail": tail, "gaps": gaps}
    with tempfile.TemporaryDirectory() as tmp:
        video = Path(tmp) / "video"
        home = video / ("public/audio" if lang == "zh" else f"public/audio/{lang}")
        for d in (video / "src/look", video / "src/design", home):
            d.mkdir(parents=True)
        shutil.copy(CLOCK, video / "src/look")
        shutil.copy(EMPTY, video / "src/design")
        (video / "src/timing.ts").write_text(f"export const FPS = {FPS};\n", encoding="utf-8")
        (home / "manifest.json").write_text(json.dumps([{"id": "p0-01", "text": text}]), encoding="utf-8")
        with contextlib.ExitStack() as on:
            on.enter_context(mock.patch.multiple(onsets, ROOT=Path(tmp), VIDEO=video, OUT=video / "src/design/voice.ts"))
            on.enter_context(mock.patch.object(onsets, "measure", return_value=row))
            on.enter_context(mock.patch.object(sys, "argv", ["voice-onsets.py", lang]))
            on.enter_context(contextlib.redirect_stdout(io.StringIO()))
            onsets.main()
        line = {"id": "p0-01", "text": text, "from": 0, "durationSec": dur}
        code = ["node", "--no-warnings", "--input-type=module", "-e", WORD, (video / "src/look/clock.ts").as_uri()]
        run = subprocess.run([*code, json.dumps({"lang": lang, "line": line, "words": words})], capture_output=True, text=True, timeout=30)
    if run.returncode:
        raise AssertionError(f"没过：落点没算出来\n{run.stderr[-800:]}")
    return [x / FPS for x in json.loads(run.stdout)]


class Onsets(unittest.TestCase):
    def setUp(self) -> None:
        version = subprocess.run(["node", "--version"], capture_output=True, text=True).stdout if shutil.which("node") else ""
        if tuple(map(int, re.findall(r"\d+", version)[:2])) < (22, 18):
            self.skipTest("node 要 22.18 以上才能直接跑 .ts")

    def near(self, got: list[float], want: list[float], off: float, why: str) -> None:
        self.assertTrue(all(abs(g - w) <= off for g, w in zip(got, want, strict=True)), f"没过：{why}，该在 {want} 秒，算成 {[round(x, 2) for x in got]} 秒")

    def test_second_sentence_is_not_early(self) -> None:
        """一行两句，中间停 0.6 秒：第二句里的词等停完才出来，第一句里的也不被停顿拖晚。"""
        # 一个字念 0.2 秒：前一句 5 个字念到 1.0 秒，停到 1.6 秒，后一句 5 个字念到 2.6 秒
        got = frames("zh", "手上留两样。一样是点头。", ["两样", "一样", "点头"], 2.9, [(1.0, 1.6)])
        self.near(got, [0.6, 1.6, 2.2], 0.1, "两句之间停了，词还按整行匀着算")

    def test_pause_at_a_comma(self) -> None:
        """一行一句，逗号后面停了：后半句的词等停完才出来。句中的短静音不抢逗号的位置。"""
        # 一个字念 0.2 秒：前半句 4 个字念到 0.8 秒，停到 1.4 秒，后半句 5 个字念到 2.4 秒
        got = frames("zh", "这门手艺，叫行当工程。", ["手艺", "叫", "工程"], 2.7, [(0.45, 0.52), (0.8, 1.4)])
        self.near(got, [0.4, 1.4, 2.0], 0.1, "逗号后面停了，词还按整句匀着算")

    def test_breath_without_a_mark(self) -> None:
        """没有标点的地方换了口气，也认得出来：停顿两边各按自己那一段算。"""
        # 一个字母念 0.065 秒：The difference 念到 0.9 秒，停到 1.4 秒，后面 30 个字母念到 3.35 秒
        got = frames("en", "The difference is everything around the model.", ["is", "model"], 3.65, [(0.9, 1.4)])
        self.near(got, [1.4, 3.03], 0.1, "换气的地方没认出来")

    def test_long_pause_goes_to_the_full_stop(self) -> None:
        """一行又有逗号又有句号，只停了一次长的：停在句号那里，不停在逗号那里。"""
        # 一个字母念 0.065 秒：前一句念到 1.9 秒，停到 2.45 秒；If not 念到 2.85 秒，停到 3.0 秒；stop 念到 3.3 秒
        got = frames("en", "If there's a call, keep going. If not, stop.", ["keep", "If not", "stop"], 3.6, [(1.9, 2.45), (2.85, 3.0)])
        self.near(got, [1.24, 2.45, 3.0], 0.1, "长停顿配错了标点")

    def test_lines_without_a_pause_do_not_move(self) -> None:
        """行里没停过的，落点跟以前一帧不差：开口静音，加上字序占整行的比例。很短的闭口音不算停。"""
        for gaps in ([], [(0.9, 0.97)]):
            with self.subTest(gaps=gaps):
                text, lead, said = "它把三十多行代码一口气念完了", 0.25, 2.8
                words = ["它把", "三十", "代码", "念完"]
                got = frames("zh", text, words, lead + said + 0.3, gaps, lead=lead)
                self.assertEqual([round(x * FPS, 6) for x in got], [round((lead + text.index(w) / len(text) * said) * FPS, 6) for w in words], "没过：没停过的行，落点动了")


if __name__ == "__main__":
    unittest.main()
