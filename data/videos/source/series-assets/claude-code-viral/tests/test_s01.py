"""第一集：中英两份稿子、配音、字幕和时间轴对不对得上。「清单 8」。

中英都是主人本人的克隆声音，一句话配一次。
配音不进仓库，没有配音的机器上跳过后三条；成片的帧数由 frames.py 拿同一条时间轴去比。
"""

from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

HOME = Path(__file__).resolve().parents[1]
EP = HOME.parents[1] / "episodes" / HOME.name / "s01-agent-loop"
AUDIO = EP / "video/public/audio"
SCRIPTS = next((p / "skills/arsenal/vibe-video/scripts" for p in HOME.parents if (p / "skills/arsenal/vibe-video/scripts/timeline.py").is_file()), None)
#: 语言 → 稿子、build 出来的那份、配音目录
LANGS = {"zh": ("narration.md", "narration.json", AUDIO), "en": ("narration.en.md", "narration.en.json", AUDIO / "en")}
#: 两半落点表在 v3（中英都是 edge）时的指纹。换了声音就得重量，量过就跟它不一样。
V3 = {"zh": "bc8b94a26310", "en": "4f5a5dd6139c"}
#: 用这一集的断句把每一句拆成几屏。一屏放得下 36 个汉字宽，英文字母算半个。
SPLIT = """
import {screens, shown} from %s;
const fits = (t) => [...t].reduce((n, c) => n + (c > '\\xff' ? 1 : 0.5), 0) <= 36;
const said = JSON.parse(process.argv[1]);
console.log(JSON.stringify(Object.fromEntries(Object.entries(said).map(([lang, list]) => [lang, list.map((s) => screens(shown(s, lang), lang, fits).map((x) => x.t))]))));
"""


#: ffmpeg 量一条克隆声音的真记录：文件头写 8.18 秒，解出来只有 8.12 秒，7.74 秒以后没声音。
PADDED = """  Duration: 00:00:08.18, start: 0.046042, bitrate: 67 kb/s
[silencedetect @ 0x1] silence_start: 6.066893
[silencedetect @ 0x1] silence_end: 6.449751 | silence_duration: 0.382857
[silencedetect @ 0x1] silence_start: 7.737642
[silencedetect @ 0x1] silence_end: 8.12 | silence_duration: 0.382358
size=N/A time=00:00:08.12 bitrate=N/A speed=2.6e+03x
"""


def script(lang: str) -> list[tuple[str, str]]:
    """稿子里的每一句：编号和字。读音标注 <行|HANG2>、<Code|K OW1 D> 只给配音看，去掉。"""
    lines = re.findall(r"^- \[(p\d-\d\d)\] (.+)$", (EP / "script" / LANGS[lang][0]).read_text(encoding="utf-8"), re.M)
    return [(i, re.sub(r"<([^|<>]+)\|[A-Z0-9 ]+>", r"\1", s)) for i, s in lines]


def beats(lang: str) -> str:
    """落点表里这种语言的那一半，原样的字。"""
    src = (EP / "video/src/design/voice.ts").read_text(encoding="utf-8")
    part = src[src.index(f"\n  {lang}: {{") :]
    return part[: part.index("\n  }")]


def load(path: Path):
    """把 voice-onsets.py 当模块读进来，不在它旁边留下 .pyc。"""
    spec = importlib.util.spec_from_file_location("onsets", path)
    onsets = importlib.util.module_from_spec(spec)
    with mock.patch.object(sys, "dont_write_bytecode", True):
        spec.loader.exec_module(onsets)
    return onsets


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
        for lang in LANGS:
            self.assertEqual(re.findall(r"'(p\d-\d\d)':", beats(lang)), [i for i, _ in script(lang)], lang)

    def test_voices(self) -> None:
        """清单 8：中英都用主人本人的声音，样本和风格一样，一句话配一次。"""
        tts = tomllib.loads((EP / "pipeline.toml").read_text(encoding="utf-8"))["tts"]
        for lang in LANGS:
            now = {k: {**tts, **tts.get(lang, {})}.get(k) for k in ("engine", "ref_sha1", "style", "unit")}
            self.assertEqual(now, {"engine": "indextts", "ref_sha1": "54b699cce97f", "style": "story", "unit": "sentence"}, f"没过：{lang} 还没换成按句配的本人声音")

    def test_beats_are_measured_again(self) -> None:
        """清单 8：换了声音，两半落点都是照新配音重新量的。"""
        for lang in LANGS:
            now = hashlib.sha1(beats(lang).encode()).hexdigest()[:12]
            self.assertNotEqual(now, V3[lang], f"没过：{lang} 换了声音，落点表还是旧的，跑一次 pipeline.py tts --lang {lang}")

    def test_measuring_one_language_keeps_the_other(self) -> None:
        """清单 8：重配一种语言只重量它那一半，另一半逐字留着，没有那种语言的配音也照样量。"""
        for src in (EP / "script/voice-onsets.py", HOME / "skeleton/script/voice-onsets.py"):
            with tempfile.TemporaryDirectory() as tmp:
                ep = Path(tmp)
                table, home = ep / "video/src/design/voice.ts", ep / "video/public/audio/en"
                for d in (ep / "script", table.parent, home):
                    d.mkdir(parents=True)
                shutil.copy(src, ep / "script")
                shutil.copy(EP / "video/src/design/voice.ts", table)
                (home / "manifest.json").write_text('[{"id": "p0-01"}]', encoding="utf-8")
                onsets, was = load(ep / "script/voice-onsets.py"), beats("zh")
                row = {"id": "p0-01", "dur": 3.0, "lead": 0.5, "tail": 0.25}
                with mock.patch.object(onsets, "measure", return_value=row), mock.patch.object(sys, "argv", ["voice-onsets.py", "en"]), contextlib.redirect_stdout(io.StringIO()):
                    try:
                        onsets.main()
                    except (OSError, SystemExit) as e:
                        self.fail(f"没过：只有英文配音时量不了，{e}")
                now = table.read_text(encoding="utf-8")
                self.assertIn(was + "\n  },", now, "没过：重量英文，把中文那一半也动了")
                self.assertIn("\n  en: {\n    'p0-01': [0.500, 2.250],\n  },\n", now)

    def test_a_torn_table_is_never_written_over(self) -> None:
        """清单 8：落点表写到一半断了，原来那份还在；表已经残了，就停下来，不拿空的盖掉另一种语言。"""

        def half(path: Path, text: str, **_: object) -> None:
            path.write_bytes(text.encode()[: len(text) // 2])
            raise OSError("磁盘满了")

        good = (EP / "video/src/design/voice.ts").read_text(encoding="utf-8")
        torn = "\n".join(good.splitlines()[:30]) + "\n"
        empty = (HOME / "skeleton/video/src/design/voice.ts").read_text(encoding="utf-8")
        for src in (EP / "script/voice-onsets.py", HOME / "skeleton/script/voice-onsets.py"):
            for how, was, broken, kept in (("写到一半断了", good, True, True), ("表是残的", torn, False, True), ("还没量过", empty, False, False)):
                with self.subTest(how), tempfile.TemporaryDirectory() as tmp:
                    ep = Path(tmp)
                    table, home = ep / "video/src/design/voice.ts", ep / "video/public/audio/en"
                    for d in (ep / "script", table.parent, home):
                        d.mkdir(parents=True)
                    shutil.copy(src, ep / "script")
                    table.write_text(was, encoding="utf-8")
                    (home / "manifest.json").write_text('[{"id": "p0-01"}]', encoding="utf-8")
                    onsets, stopped = load(ep / "script/voice-onsets.py"), False
                    row = {"id": "p0-01", "dur": 3.0, "lead": 0.5, "tail": 0.25}
                    with contextlib.ExitStack() as on:
                        on.enter_context(mock.patch.object(onsets, "measure", return_value=row))
                        on.enter_context(mock.patch.object(sys, "argv", ["voice-onsets.py", "en"]))
                        on.enter_context(contextlib.redirect_stdout(io.StringIO()))
                        if broken:
                            on.enter_context(mock.patch.object(Path, "write_text", half))
                        try:
                            onsets.main()
                        except (OSError, SystemExit):
                            stopped = True
                    now = table.read_text(encoding="utf-8")
                    self.assertEqual((stopped, now == was), (kept, kept), f"没过：{how}，落点表被盖掉了")

    def test_beats_match_the_voice(self) -> None:
        """清单 8：落点表量的就是这台机器上的这版配音：开口加发声不超过片长，剩下的只有一小段收尾。"""
        for lang in LANGS:
            long = {x["id"]: x["durationSec"] for x in self.manifest(lang)}
            rest = {i: long[i] - float(a) - float(b) for i, a, b in re.findall(r"'(p\d-\d\d)': \[([\d.]+), ([\d.]+)\]", beats(lang))}
            self.assertEqual([(i, round(x, 2)) for i, x in rest.items() if not -0.03 <= x <= 1.2], [], f"{lang} 换过配音没重量落点")

    def test_tail_of_a_padded_mp3(self) -> None:
        """清单 8：克隆声音的 mp3 文件头比真放出来的多写几十毫秒，句末那段静音照样要认出来，不然句末的词全落晚。"""
        for path in (EP / "script/voice-onsets.py", HOME / "skeleton/script/voice-onsets.py"):
            onsets = load(path)
            with mock.patch.object(onsets, "ffmpeg", return_value=["ffmpeg"]), mock.patch.object(onsets.subprocess, "run", return_value=mock.Mock(stderr=PADDED)):
                got = onsets.measure(Path("p0-01.mp3"))
            self.assertAlmostEqual(got["dur"] - got["tail"], 7.738, 2, f"没过：{path.parts[-4]} 的 voice-onsets.py 没认出句末的静音")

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
