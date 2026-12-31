"""第一集 v3 跟 v2 比：只换了画面，口播、字幕文字、配音、总帧数都没动。「清单 8」。

V2 里的数是从 v2 交付那次提交（8b442829）和它的配音算出来的。以后真要改口播，先改这里，让人看得出是故意的。
配音不进仓库，没有配音的机器上跳过那两条。
"""

from __future__ import annotations

import hashlib
import json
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
V2 = {
    "files": {
        "script/narration.md": "b3f0a5cb08ca2beb",
        "script/narration.en.md": "35ef3ccb3741d93f",
        "script/narration.json": "7e9ec9affa157fc2",
        "script/narration.en.json": "6575802f7eb71bd6",
        "video/src/timing.json": "6302868e28cc88fc",
        "video/src/chapters.json": "1404bc7a31a2c79a",
    },
    "onsets": "2c0a1e8db0e8b8f5",
    "subtitles": {"zh": "150f3fff78c4d90c", "en": "518da93587501764"},
    "audio": (232, "09df256cf0db4df261c034e15454b3604711a2ccd30960249b5a3ad404225c77"),
    "frames": {"zh": 8064, "en": 7624},
}
#: 用 v3 的断句把每一句拆成几屏。一屏放得下 36 个汉字宽，英文字母算半个。
SPLIT = """
import {screens, shown} from %s;
const {zh, en} = JSON.parse(process.argv[1]);
const fits = (t) => [...t].reduce((n, c) => n + (c > '\\xff' ? 1 : 0.5), 0) <= 36;
const cut = (list, lang) => list.map((s) => screens(shown(s, lang), lang, fits).map((x) => x.t));
console.log(JSON.stringify({zh: cut(zh, 'zh'), en: cut(en, 'en')}));
"""


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:16]


class SameAsV2(unittest.TestCase):
    def setUp(self) -> None:
        if not (EP / "look.lock.json").is_file():
            self.fail("没过：第一集还没换成 v3")

    def words(self, lang: str) -> list[str]:
        name = "narration.json" if lang == "zh" else f"narration.{lang}.json"
        return [x["text"] for x in json.loads((EP / "script" / name).read_text(encoding="utf-8"))]

    def test_narration_and_timing(self) -> None:
        """清单 8：口播两版、时间轴常数、章节名，一个字节没动。"""
        self.assertEqual({rel: sha((EP / rel).read_bytes()) for rel in V2["files"]}, V2["files"])

    def test_voice_onsets(self) -> None:
        """清单 8：每句的起句静音和发声秒没变，词还落在原来的帧上。"""
        src = (EP / "video/src/design/voice.ts").read_text(encoding="utf-8")
        table = re.findall(r"'p\d-\d\d'|\d+\.\d{3}", src[src.index("export const") :])
        self.assertEqual(sha(" ".join(table).encode()), V2["onsets"])

    def test_subtitles(self) -> None:
        """清单 8：上屏的字跟 v2 一样，拆成两屏的接起来一字不差。"""
        version = subprocess.run(["node", "--version"], capture_output=True, text=True).stdout.strip("v\n").split(".") if shutil.which("node") else [0]
        if tuple(map(int, version[:2])) < (22, 18):
            self.skipTest("node 要 22.18 以上才能直接跑 .ts")
        code = SPLIT % json.dumps((EP / "video/src/look/subtitle.ts").as_uri())
        said = json.dumps({x: self.words(x) for x in ("zh", "en")})
        run = subprocess.run(["node", "--no-warnings", "--input-type=module", "-e", code, said], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        for lang, rows in json.loads(run.stdout).items():
            self.assertTrue(any(len(x) > 1 for x in rows), f"{lang} 一句都没拆，这条等于没测")
            self.assertEqual(sha("\n".join("".join(x) for x in rows).encode()), V2["subtitles"][lang], lang)

    def test_audio_files(self) -> None:
        """清单 8：配音文件一个没换。"""
        if not AUDIO.is_dir():
            self.skipTest("这台机器上没有第一集的配音")
        files = sorted((p.relative_to(AUDIO).as_posix(), p) for p in AUDIO.rglob("*") if p.is_file() and p.name != ".DS_Store")
        total = "".join(f"{rel}\0{hashlib.sha256(p.read_bytes()).hexdigest()}\n" for rel, p in files)
        self.assertEqual((len(files), hashlib.sha256(total.encode()).hexdigest()), V2["audio"])

    def test_total_frames(self) -> None:
        """清单 8：中英两版的总帧数没变。"""
        if not AUDIO.is_dir() or not SCRIPTS:
            self.skipTest("这台机器上没有第一集的配音，或者没有 vibe-video")
        sys.path.insert(0, str(SCRIPTS))
        import timeline

        c = timeline.load_constants(EP)
        got = {x: timeline.total_duration_in_frames(json.loads((AUDIO / d / "manifest.json").read_text(encoding="utf-8")), c) for x, d in (("zh", ""), ("en", "en"))}
        self.assertEqual(got, V2["frames"])


if __name__ == "__main__":
    unittest.main()
