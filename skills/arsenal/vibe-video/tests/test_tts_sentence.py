"""按句配：一句话一次合成请求，按内容存、按内容认，一行的 mp3 是拼出来的。

全程对着一个假的合成服务跑真的 tts.py：假服务记下每次请求，回一段「前面空半秒、后面空
七百毫秒」的单音。版本库指到临时目录，不连真服务，不碰真的声音样本和配音库。
「清单 N」是派活时列的第 N 条，第 8 条在系列自己的 tests/test_s01.py。
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import io
import json
import os
import re
import sys
import threading
import tomllib
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

# 两个技能一起改、一起发，测的是同一个仓库里的那份，不是本机装着的
os.environ["VIBE_TTS_HOME"] = str(Path(__file__).resolve().parents[2] / "vibe-tts")

import tts  # noqa: E402 - conftest 已把 scripts/ 注入 sys.path

from helpers import approve_as_is  # noqa: E402

SR = 22050
HEAD, TAIL, GAP = 0.5, 0.7, 0.32
LIMIT = 240  # 一次配音最多等几秒，卡住就算没过；机器忙的时候一分钟不够


def tone(text: str) -> bytes:
    """假录音：字越多越长，音高跟着字走，所以两句不同的话字节一定不同。"""
    t = np.arange(int(SR * (0.3 + 0.05 * len(text)))) / SR
    hz = 180 + int(hashlib.sha1(text.encode()).hexdigest()[:4], 16) % 200
    said = 0.4 * np.sin(2 * np.pi * hz * t)
    pcm = np.concatenate([np.zeros(int(HEAD * SR)), said, np.zeros(int(TAIL * SR))])
    buf = io.BytesIO()
    sf.write(buf, pcm.astype(np.float32), SR, format="MP3")
    return buf.getvalue()


@contextmanager
def service(down_after: int | None = None):
    """起一个假的合成服务 → (地址, 收到的请求体)。down_after 是配完几句以后断线。"""
    asked: list[bytes] = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def reply(self, body: bytes, kind: str, **headers: str) -> None:
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            for k, v in headers.items():
                self.send_header(k.replace("_", "-"), v)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            able = ("duration_factor", "sampling_params", "seed", "blocks")
            health = {"ok": True, "version": "2.5"}
            health |= {f"supports_{x}": True for x in able}
            self.reply(json.dumps(health).encode(), "application/json")

        def do_POST(self) -> None:
            body = self.rfile.read(int(self.headers["Content-Length"]))
            if down_after is not None and len(asked) >= down_after:
                self.close_connection = True
                self.connection.close()
                return
            asked.append(body)
            req = json.loads(body)
            if "block" not in req:
                self.reply(tone(req["text"]), "audio/mpeg", X_Audio_Format="mp3")
                return
            clips = [
                {
                    "audio": base64.b64encode(tone(f"{req['text']}{k}")).decode(),
                    "durationSec": 1,
                    "format": "mp3",
                }
                for k in range(len(req["block"]["weights"]))
            ]
            reply = {"split": "ok", "clips": clips, "cuts": [], "seams": []}
            self.reply(json.dumps(reply).encode(), "application/json")

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_port}", asked
    finally:
        server.shutdown()
        server.server_close()


class Episode:
    """一集最小的工程：改稿、配音、看它问了服务什么、看声音文件变没变。"""

    def __init__(self, tmp: Path, monkeypatch):
        self.root = tmp / "ep"
        self.audio = self.root / "video" / "public" / "audio"
        self.store = tmp / "store"
        self.ref = tmp / "me.wav"
        self.ref.write_bytes(b"RIFF-not-a-real-voice")
        self.patch = monkeypatch
        (self.root / "script").mkdir(parents=True)
        (self.root / "video" / "src").mkdir(parents=True)
        (self.root / "video" / "src" / "timing.json").write_text(
            json.dumps({"sentenceGapSec": GAP}), encoding="utf-8"
        )
        monkeypatch.setenv("VIBE_VIDEO_TTS_STORE", str(self.store))
        monkeypatch.setattr(tts, "RETRIES", 1)

    def write(self, *rows: str | dict) -> None:
        """写稿。一行一个字符串，或者 {text, cue, take}；编号按顺序排。"""
        items = [
            {"id": f"p0-{n:02d}", "scene": "P0"}
            | ({"text": r} if isinstance(r, str) else r)
            for n, r in enumerate(rows, 1)
        ]
        (self.root / "script" / "narration.json").write_text(
            json.dumps(items, ensure_ascii=False), encoding="utf-8"
        )
        approve_as_is(self.root)

    def run(
        self,
        *more: str,
        style: str = "story",
        unit: str | None = "sentence",
        down_after: int | None = None,
    ) -> list[bytes]:
        """跑一遍 tts.py → 这一遍发出去的请求体。"""
        if unit and '"--unit"' not in Path(tts.__file__).read_text(encoding="utf-8"):
            pytest.fail("没过：tts.py 还没有 --unit sentence 这个开关")
        with service(down_after) as (url, asked):
            argv = ["tts.py", "--engine", "indextts", "--project", str(self.root)]
            argv += ["--ref", str(self.ref), "--server", url, "--style", style]
            argv += ["--unit", unit] if unit else []
            argv += more if "--plan" in more else ["--final-voice", *more]
            self.patch.setattr(sys, "argv", argv)
            asyncio.run(asyncio.wait_for(tts.main(), LIMIT))
        return asked

    def said(self, *more: str) -> list[str]:
        """跑一遍，只看问了服务哪几句。"""
        return [json.loads(x)["text"] for x in self.run(*more)]

    def files(self) -> dict[str, tuple[bytes, int]]:
        """集里和库里所有声音文件：路径 → (字节, 修改时间)。"""
        every = [*self.audio.rglob("*.mp3"), *self.store.rglob("*.mp3")]
        return {str(p): (p.read_bytes(), p.stat().st_mtime_ns) for p in every}

    def manifest(self) -> list[dict]:
        return json.loads((self.audio / "manifest.json").read_text(encoding="utf-8"))


@pytest.fixture()
def ep(tmp_path, monkeypatch) -> Episode:
    return Episode(tmp_path, monkeypatch)


#: 第一集 p4-05 到 p4-07。中间那行两句话。
THREE = (
    "回车不用你按了，你可以看着，也可以走开。",
    "手上留两样。一样是点头：要紧的事，记得设成先问过你。",
    "它跑偏了，按一下就停，换个方向再来。",
)


def silences(mp3: bytes) -> tuple[float, list[float], float]:
    """→ (开头空多久, 中间每一段空多久, 结尾空多久)，秒。"""
    pcm, sr = sf.read(io.BytesIO(mp3), dtype="float32")
    loud = np.flatnonzero(np.abs(pcm) > 0.02)
    holes = np.diff(loud) / sr
    return loud[0] / sr, [x for x in holes if x > 0.1], (len(pcm) - loud[-1]) / sr


# ---------------- 改哪句只配哪句 ----------------


def test_only_the_changed_sentence_is_dubbed_again(ep):
    """清单 1：一行里有两句，只改后一句 → 只问服务这一句；前一句和别的行的声音文件一个字节不变。"""
    ep.write(*THREE)
    first = ep.said()
    assert first == [
        THREE[0],
        "手上留两样。",
        "一样是点头：要紧的事，记得设成先问过你。",
        THREE[2],
    ]
    before = ep.files()
    line = str(ep.audio / "p0-02.mp3")

    ep.write(THREE[0], "手上留两样。一样是点头：要紧的事，先问过你。", THREE[2])
    assert ep.said() == ["一样是点头：要紧的事，先问过你。"]
    after = ep.files()
    assert after[line][0] != before[line][0], "改过的那一行没有重新拼"
    assert {k: v for k, v in after.items() if k in before and k != line} == {
        k: v for k, v in before.items() if k != line
    }, "没改的声音文件被动过"
    assert len(before) < len(after), "改之前那一句的录音应该还在库里，改回去不用重配"


def test_take_of_one_sentence_leaves_the_other_alone(ep):
    """清单 1：一行两句里只有后一句念坏了，[take] 写 [0, 2] 只换后一句。"""
    ep.write(*THREE)
    ep.said()
    ep.write(THREE[0], {"text": THREE[1], "take": [0, 2]}, THREE[2])
    asked = [json.loads(x) for x in ep.run()]
    assert [(x["text"], x["seed"]) for x in asked] == [
        ("一样是点头：要紧的事，记得设成先问过你。", 4244)
    ]


def test_take_count_must_match_the_sentences(ep, capsys):
    """写了三个数，这一行只有两句：不猜哪个对哪个，开跑之前就说清楚。"""
    ep.write({"text": THREE[1], "take": [0, 1, 2]})
    with pytest.raises(SystemExit):
        ep.run()
    assert "p0-01 写了 3 个数，这一行有 2 句" in capsys.readouterr().err


def test_second_run_asks_nothing(ep):
    """清单 2：一个字没改，再跑一遍 → 一次请求都不发，文件也没重写。"""
    ep.write(*THREE)
    assert len(ep.said()) == 4
    before = ep.files()
    assert ep.said() == []
    assert ep.files() == before


def test_fresh_checkout_recovers_from_the_store(ep):
    """清单 2：换一个工作区，集里的声音文件没了 → 从库里拿回来，不问服务，字节也一样。"""
    ep.write(*THREE)
    ep.said()
    before = {p.name: p.read_bytes() for p in ep.audio.glob("*.mp3")}
    for p in ep.audio.iterdir():
        p.unlink()
    assert ep.said() == []
    assert {p.name: p.read_bytes() for p in ep.audio.glob("*.mp3")} == before


def test_no_store_keeps_the_clips_in_the_episode(ep):
    """清单 1：不用版本库也认得出没改的那句，录音落在集里。"""
    ep.write(*THREE)
    assert len(ep.said("--no-store")) == 4
    assert not ep.store.exists()
    ep.write(THREE[0], "手上留两样。另一句。", THREE[2])
    assert ep.said("--no-store") == ["另一句。"]


def test_inserted_line_renumbers_the_rest(ep):
    """清单 3：中间插一句，后面的编号全部顺延 → 只配新插的那句。情绪跟着自己那行走，也不受影响。"""
    happy, calm = (
        {"cue": {"emo": x}, "blockStart": True} for x in ("happy:1", "calm:1")
    )
    a, b, c = THREE
    ep.write({"text": a} | happy, {"text": b}, {"text": c} | calm)
    ep.said()
    old = {r["id"]: r["durationSec"] for r in ep.manifest()}

    ep.write(
        {"text": a} | happy,
        {"text": "中间多说一句。"} | calm,
        {"text": b},
        {"text": c} | calm,
    )
    assert ep.said() == ["中间多说一句。"]
    new = {r["id"]: r["durationSec"] for r in ep.manifest()}
    assert [new["p0-01"], new["p0-03"], new["p0-04"]] == list(old.values())


def test_same_sentence_twice_is_dubbed_once(ep):
    """清单 3：同一句话在两行里都有，认的是内容，只配一次。"""
    ep.write("再来一遍。", "再来一遍。", "先停。再来一遍。")
    assert sorted(ep.said()) == ["先停。", "再来一遍。"]


def test_resumes_where_the_service_died(ep):
    """清单 4：配到一半服务断了 → 这一遍报错；再跑，配好的不重配，接着配剩下的。"""
    ep.write(*THREE)
    with pytest.raises(RuntimeError, match="合成失败"):
        ep.run(down_after=2)
    kept = ep.files()
    assert ep.said() == ["一样是点头：要紧的事，记得设成先问过你。", THREE[2]]
    assert {k: v for k, v in ep.files().items() if k in kept} == kept
    assert [r["id"] for r in ep.manifest()] == ["p0-01", "p0-02", "p0-03"]


# ---------------- 在哪里切 ----------------


@pytest.mark.parametrize(
    ("line", "want"),
    [
        ("速度快了 3.5 倍。你再看。", ["速度快了 3.5 倍。", "你再看。"]),
        ("先打开 notes.txt 看一眼。对吧？", ["先打开 notes.txt 看一眼。", "对吧？"]),
        ("再想想……算了。走吧。", ["再想想…算了。", "走吧。"]),
        ("等等...还没完。好了。", ["等等...还没完。", "好了。"]),
        ("它说：“跑通了。没报错。”你信吗？", ["它说：“跑通了。没报错。”你信吗？"]),
        ("他问「停吗？停。」然后停了。", ["他问「停吗？停。」然后停了。"]),
        ("用 e.g. 这样的缩写，别切。好。", ["用 e.g. 这样的缩写，别切。", "好。"]),
        (
            "找 Mr. Smith 问，No. 5 那份。行。",
            ["找 Mr. Smith 问，No. 5 那份。", "行。"],
        ),
        ("有调用，接着转；没有，就停。", ["有调用，接着转；没有，就停。"]),
        ("真的？！那就试试", ["真的？！", "那就试试"]),
        (
            "<行|HANG2>话叫 <Hi|HH AY1>。记住。",
            ["<行|HANG2>话叫 <Hi|HH AY1>。", "记住。"],
        ),
        (
            "他没写完的引号“一直开着。后面的话。",
            ["他没写完的引号“一直开着。后面的话。"],
        ),
    ],
)
def test_where_a_sentence_ends(ep, line, want):
    """清单 5：小数、文件名、省略号、引号里的句号、英文缩写都不切；真说完了才切。"""
    ep.write(line)
    assert ep.said() == want


@pytest.mark.parametrize(
    ("line", "want"),
    [
        (
            "It took 3.5 hours, e.g. on a Mac. Dr. Lee saw it at 5 a.m. today. Done?",
            [
                "It took 3.5 hours, e.g. on a Mac.",
                "Dr. Lee saw it at 5 a.m. today.",
                "Done?",
            ],
        ),
        # 前一句拿文件名收尾
        ("Open notes.txt. Then run it.", ["Open notes.txt.", "Then run it."]),
        ("It reads main.c. Nothing else.", ["It reads main.c.", "Nothing else."]),
        # 前一句拿单个字母收尾；人名里的缩写还是一句
        ("Pick option A. Then run it.", ["Pick option A.", "Then run it."]),
        ("Type y. It starts.", ["Type y.", "It starts."]),
        ("Ask George W. Bush. He knows.", ["Ask George W. Bush.", "He knows."]),
        ("It was Roe v. Wade. Yes.", ["It was Roe v. Wade.", "Yes."]),
        ("Dr. Who left at 5 p.m. Then?", ["Dr. Who left at 5 p.m.", "Then?"]),
        # 后一句小写开头
        ("Open notes.txt. python runs it.", ["Open notes.txt.", "python runs it."]),
        ("Use the shell. ls comes first.", ["Use the shell.", "ls comes first."]),
        ("It took approx. five hours. OK.", ["It took approx. five hours.", "OK."]),
        ("Files, tools, etc. and a loop.", ["Files, tools, etc. and a loop."]),
    ],
)
def test_english_lines_split_the_same_way(ep, line, want):
    """清单 5：英文句点后面空一格才算完，缩写、小数和人名里的单个字母不算；文件名收尾算。"""
    ep.write("占位。")
    for name in ("narration.json", "approvals.json"):
        text = (ep.root / "script" / name).read_text(encoding="utf-8")
        out = ep.root / "script" / name.replace(".json", ".en.json")
        out.write_text(text.replace("占位。", line), encoding="utf-8")
    approve_as_is(ep.root, "en")
    assert ep.said("--narration-lang", "en") == want


#: 「|」是该切的地方。
ENGLISH = """
Go with Plan B. | You can watch.
Go with Plan B. | Run the tests.
Go with Plan B. | So it works.
Go with Plan B. | Two things stay.
Go with Plan B. | Nothing else changes.
Go with Plan B. | Don't wait.
Go with Plan B. | Claude takes over.
It stops at 5 p.m. | You start again.
Is it done? | No. | Hand it back.
Ask J. Smith. | You will see.
It was J. Smith who ran it.
It was Dr. Who who ran it.
Look at Fig. 3 and No. 5 again.
Use it esp. on a Mac.
It shipped in Sept. of last year.
It shipped in Sept. | You got it in Oct. | Then it broke.
Acme Corp. makes it.
It took one hr. or so.
It weighs one lb. at most.
Pick one, e.g. The Terminal app.
Pick one, i.e. The Terminal app.
It is humans vs. The Machine.
It sits on the var. side of things.
No, it can't. | You can.
Don't. | Ever.
It won't. | Claude stops.
The job is Claude's. | You watch.
It’s what they don’t. | Tools do.
Run it. | npm does the rest.
Open it. | hello.py is next.
It looks around. | read_file comes first.
"""


def test_english_sentence_ends():
    """清单 5：字母、缩写收尾，后一句是常见开头才切；缩写后面跟小写词不切，撇号不算断开。"""
    import tts  # noqa: F401 - 切句归 vibe-tts，借它找到那个目录

    from vibe_tts_textprep import split_spoken

    wrong = []
    for row in ENGLISH.strip().splitlines():
        want = row.split(" | ")
        if (got := split_spoken(" ".join(want))) != want:
            wrong.append(f"{row}  切成了 {got}")
    if wrong:
        pytest.fail("没过：\n" + "\n".join(wrong))


# ---------------- 拼回一行 ----------------


def test_a_line_is_one_file_with_natural_pauses(ep):
    """清单 6：清单一行一条，时长是拼好以后量的；两句之间留一个自然停顿，首尾没有大段空白。"""
    from mutagen.mp3 import MP3

    ep.write(*THREE)
    ep.said()
    rows = ep.manifest()
    assert [(r["id"], r["text"]) for r in rows] == [
        (f"p0-{n:02d}", t) for n, t in enumerate(THREE, 1)
    ]
    for r in rows:
        mp3 = ep.audio / f"{r['id']}.mp3"
        assert r["durationSec"] == round(MP3(mp3).info.length, 3)
        head, holes, tail = silences(mp3.read_bytes())
        assert head < 0.1, f"{r['id']} 开头空了 {head:.2f} 秒"
        assert tail < 0.4, f"{r['id']} 结尾空了 {tail:.2f} 秒"
        assert len(holes) == (1 if r["id"] == "p0-02" else 0)
        assert all(0.3 <= x <= 0.8 for x in holes), holes


def test_pauses_are_not_all_alike(ep):
    """清单 6：停顿看标点和长短，不是每句一个样；台本写了 pause 就照写的来。"""
    rest = {"emo": "calm:1", "pause": 0.9}
    ep.write("然后呢？", "停。", THREE[0], "他说：", {"text": "停。", "cue": rest})
    ep.said()
    ends = [silences((ep.audio / f"p0-0{n}.mp3").read_bytes())[2] for n in range(1, 6)]
    ask, short, long, colon, told = ends
    assert colon < short < long < ask < told
    assert told - short > 0.7


def test_changing_only_a_pause_dubs_nothing(ep):
    """清单 2：只改停顿，录音不变，重新拼一遍就行。"""
    ep.write({"text": "停。", "cue": {"emo": "calm:1"}})
    ep.said()
    before = ep.manifest()[0]["durationSec"]
    ep.write({"text": "停。", "cue": {"emo": "calm:1", "pause": 1.0}})
    assert ep.said() == []
    assert ep.manifest()[0]["durationSec"] > before + 0.5


# ---------------- 开关 ----------------

#: 改之前的代码对同一份稿子发出去的请求、写下的缓存键和签名（2027-01-01 在 1435ec4b 上量的）
BEFORE = {
    "story": "fde945b8a6ee167c83915d011b1884d857d3beb9",
    "sunny": "6fedf58c028662affed306eb5fbe0e20a1773e82",
}


@pytest.mark.parametrize("style", sorted(BEFORE))
def test_switch_off_is_byte_for_byte_the_same(ep, style):
    """清单 7：不开开关，分块、缓存键、请求跟改之前逐字节一样；再跑一遍也还认得老缓存。"""
    cue = {"cue": {"emo": "calm:0.6,happy:0.4"}, "blockStart": True}
    rows = [
        *THREE,
        {"text": "第四句……接着说。", "take": 3},
        {"text": "换个情绪。"} | cue,
        *THREE,
    ]
    ep.write(*rows)
    asked = ep.run(style=style, unit=None)
    assert len(asked) == {"story": 4, "sunny": 8}[style]
    seen = [x.replace(str(ep.ref).encode(), b"REF") for x in asked]
    seen += [p.name.encode() + p.read_bytes() for p in sorted(ep.audio.glob("*.sha"))]
    seen += [(ep.audio / ".engine").read_bytes()]
    seen += [p.name.encode() for p in sorted(ep.store.rglob("*.mp3"))]
    assert hashlib.sha1(b"\n".join(seen)).hexdigest() == BEFORE[style]
    assert ep.run(style=style, unit=None) == []


def episode(tmp_path, monkeypatch, extra: str) -> tuple[Path, dict]:
    """只有 pipeline.toml 的一集 → (集目录, 配置)。"""
    import config

    root = tmp_path / "ep"
    root.mkdir()
    (root / "pipeline.toml").write_text(
        '[episode]\nslug = "ep"\n[narration]\ntarget_minutes = [3.0, 5.0]\n'
        '[tts]\nengine = "indextts"\nref = "me.wav"\nref_sha1 = "54b699cce97f"\n'
        f'style = "story"\n{extra}',
        encoding="utf-8",
    )
    (tmp_path / ".vibe-video-root").touch()
    monkeypatch.setenv("VIBE_VIDEO_WORKSPACE", str(tmp_path))
    return root, config.load(root, required=True)[0]


def command(tmp_path, monkeypatch, extra: str) -> list[str]:
    """pipeline.py tts 实际起的那条命令。"""
    import pipeline

    root, cfg = episode(tmp_path, monkeypatch, extra)
    got: list[list[str]] = []
    monkeypatch.setattr(pipeline, "run", lambda cmd, cwd=None: got.append(cmd) or 0)
    args = (root, cfg, False, False, None, None)
    assert pipeline.cmd_tts(*args, skip_pre_tts=True, final_voice=True) == 0
    return [str(x) for x in got[0]]


@pytest.mark.parametrize(
    "how, codes, want",
    [
        ("配完了", [0, 0], (0, ["tts.py", "voice-onsets.py"])),
        ("只对账", [0], (0, ["tts.py"])),
        ("没配成", [3], (3, ["tts.py"])),
        ("没量成", [0, 1], (1, ["tts.py", "voice-onsets.py"])),
    ],
)
def test_dubbing_measures_the_beats(tmp_path, monkeypatch, capsys, how, codes, want):
    """配完音自己重量落点，只量刚配的这种语言；对账、没配成不量，没量成要说清楚。"""
    import pipeline

    root, cfg = episode(tmp_path, monkeypatch, "")
    (root / "script").mkdir()
    (root / "script/voice-onsets.py").touch()
    left, ran = list(codes), []
    monkeypatch.setattr(
        pipeline, "run", lambda cmd, cwd=None: ran.append(cmd) or left.pop(0)
    )
    args = (root, cfg, how == "只对账", False, None, None)
    rc = pipeline.cmd_tts(*args, skip_pre_tts=True, final_voice=True, langs=["en"])
    names = [Path(next(x for x in cmd if x.endswith(".py"))).name for cmd in ran]
    if (rc, names) != want:
        pytest.fail(f"没过：{how}，退出码 {rc}，跑了 {names}")
    if len(ran) == 2:
        assert ran[1][-1] == "en"
    assert ("落点没量成" in capsys.readouterr().out) == (how == "没量成")


@pytest.mark.parametrize(
    "how, codes, want",
    [
        ("配完了", [0, 0], (0, ["tts", "en"])),
        ("断过一次", [3, 0, 0], (0, ["tts", "tts", "en"])),
        ("只对账", [0], (0, ["tts"])),
        ("没量成", [0, 1], (1, ["tts", "en"])),
    ],
)
def test_long_dubbing_measures_too(tmp_path, monkeypatch, capsys, how, codes, want):
    """走 tts_resume.py 配的，配完一样自己重量落点：跟 pipeline.py tts 用同一个函数。"""
    import pipeline
    import tts_resume

    (tmp_path / "script").mkdir()
    (tmp_path / "script/voice-onsets.py").touch()
    left, ran = list(codes), []
    monkeypatch.setattr(tts_resume, "server_healthy", lambda *a, **k: True)
    monkeypatch.setattr(tts_resume, "cold_restart", lambda **k: True)
    for name in ("script_approval", "client_deps"):
        monkeypatch.setattr(tts_resume, f"require_{name}", lambda *a: None)
    monkeypatch.setattr(
        tts_resume, "run_tts", lambda argv: ran.append("tts") or left.pop(0)
    )
    monkeypatch.setattr(
        pipeline, "run", lambda cmd, cwd=None: ran.append(cmd[-1]) or left.pop(0)
    )
    argv = ["--index-tts-root", str(tmp_path), "--", "--engine", "indextts"]
    argv += ["--project", str(tmp_path), "--narration-lang", "en"]
    argv += ["--plan" if how == "只对账" else "--final-voice"]
    rc = tts_resume.main(argv)
    if (rc, ran) != want:
        pytest.fail(f"没过：{how}，退出码 {rc}，跑了 {ran}")
    assert ("落点没量成" in capsys.readouterr().out) == (how == "没量成")


def test_the_switch_lives_in_pipeline_toml(tmp_path, monkeypatch):
    """清单 7：开关写在集的 pipeline.toml 里；写了才带参数和拼声音要的库，不写命令跟原来一样。"""
    (tmp_path / "on").mkdir()
    (tmp_path / "off").mkdir()
    on = command(tmp_path / "on", monkeypatch, 'unit = "sentence"\n')
    off = command(tmp_path / "off", monkeypatch, "")
    if "--unit" not in on:
        pytest.fail("没过：pipeline.toml 里写了 unit，命令里没带上")
    assert on[on.index("--unit") + 1] == "sentence"
    assert {"numpy", "soundfile"} <= set(on)
    assert not {"--unit", "numpy", "soundfile"} & set(off)


def test_bad_unit_is_refused(tmp_path):
    """写错的值（sentance）不能当没写：那会按块配完一整集才发现。"""
    import config

    (tmp_path / "pipeline.toml").write_text(
        f'[episode]\nslug = "{tmp_path.name}"\n[narration]\ntarget_minutes = [3.0, 5.0]\n'
        '[tts]\nengine = "edge"\nunit = "sentance"\n',
        encoding="utf-8",
    )
    _, _, fails, _ = config.load(tmp_path, required=True)
    assert [x for x in fails if "tts.unit" in x], "没过：tts.unit 写错了也放行"


def test_switching_an_old_episode_needs_a_yes(ep):
    """清单 7：老集中途换成按句配＝整集重录，先拦下来，明说了才放行。"""
    ep.write(*THREE)
    ep.run(unit=None)
    with pytest.raises(SystemExit, match="音色签名与上次合成不一致"):
        ep.run()
    assert len(ep.said("--allow-voice-switch")) == 4


def test_edge_refuses_the_switch(ep, capsys):
    """edge 本来就是改哪行配哪行，带了这个参数多半是漏写 --engine indextts。"""
    ep.write(*THREE)
    argv = ["tts.py", "--project", str(ep.root), "--unit", "sentence"]
    ep.patch.setattr(sys, "argv", argv)
    with pytest.raises(SystemExit):
        asyncio.run(tts.main())
    err = capsys.readouterr().err
    if "unrecognized" in err:
        pytest.fail("没过：tts.py 还没有 --unit sentence 这个开关")
    assert "仅对 --engine indextts 生效: --unit" in err


def test_block_mode_refuses_sentence_only_cues(ep, capsys):
    """pause 和一行几个数的 take 只有按句配才认，别的配法直接说，不悄悄忽略。"""
    for extra in ({"cue": {"emo": "calm:1", "pause": 0.5}}, {"take": [0, 2]}):
        ep.write({"text": THREE[1]} | extra)
        try:
            ep.run(unit=None)
        except SystemExit:
            assert "只有按句配才认（p0-01）" in capsys.readouterr().err
        except TypeError:
            pytest.fail("没过：一行几个数的 take 让按块配崩了")
        else:
            pytest.fail("没过：按块配悄悄忽略了 pause")


def test_plan_names_what_will_be_dubbed(ep, capsys):
    """清单 1：--plan 不连服务，说得出要配哪一句，跟真跑的时候问的一样。"""
    ep.write(*THREE)
    ep.said()
    ep.write(THREE[0], "手上留两样。换一句新的。", THREE[2])
    capsys.readouterr()
    assert ep.run("--plan") == []
    out = capsys.readouterr().out
    assert re.findall(r"要配 (.+)", out) == ["p0-02「换一句新的。」"]
    assert ">> 待合成合计 1 句" in out
    assert ep.said() == ["换一句新的。"]


# ---------------- 台本 ----------------


def cues(tmp_path, text: str) -> tuple[list[dict], list[str]]:
    import build_narration

    (tmp_path / "script").mkdir(exist_ok=True)
    (tmp_path / "script" / "narration.cues.toml").write_text(text, encoding="utf-8")
    items = [{"id": "p0-01", "scene": "P0", "text": THREE[1]}]
    _, _, errors = build_narration.apply_cues(tmp_path, items)
    return items, errors


def test_cues_carry_pause_and_takes(tmp_path):
    """台本里的 pause 和一行几个数的 take，build 认得，原样交给 tts.py。"""
    text = '[block.p0-01]\nemo = "calm:1"\npause = 0.4\n[take]\np0-01 = [0, 2]\n'
    items, errors = cues(tmp_path, text)
    if errors:
        pytest.fail(f"没过：{errors}")
    assert items[0]["cue"] == {"emo": "calm:1", "pause": 0.4}
    assert items[0]["take"] == [0, 2]


@pytest.mark.parametrize(
    "text",
    [
        '[block.p0-01]\nemo = "calm:1"\npause = -1',
        '[block.p0-01]\nemo = "calm:1"\npause = 30',
        '[block.p0-01]\nemo = "calm:1"\npause = true',
        "[take]\np0-01 = [0, 0]",
        "[take]\np0-01 = []",
        "[take]\np0-01 = [1, -1]",
        '[take]\np0-01 = [1, "2"]',
    ],
)
def test_cues_refuse_typos(tmp_path, text):
    """人手会写错的几种：停顿写成负的、几十秒、真假值，take 全是 0、空的、负的、带引号的。"""
    _, errors = cues(tmp_path, text)
    assert len(errors) == 1 and "p0-01" in errors[0]


def test_english_has_its_own_cues(tmp_path, monkeypatch):
    """清单 6：英文也能一行一条给情绪和停顿，写在 narration.en.cues.toml；没有这个文件就跟原来一样，中文那份管不到英文。"""
    import build_narration
    import pipeline

    root, script = tmp_path / "ep", tmp_path / "ep" / "script"
    script.mkdir(parents=True)
    for name, text in {
        "narration.md": "## P0 开场\n- [p0-01] 手上留两样。一样是点头。\n",
        "narration.en.md": "## P0 Opening\n- [p0-01] Two things stay. One is approval.\n",
        "narration.cues.toml": '[block.p0-01]\nemo = "calm:1"\n',
    }.items():
        (script / name).write_text(text, encoding="utf-8")

    def built() -> dict:
        argv = ["build_narration.py", "--project", str(root), "--lang", "en"]
        monkeypatch.setattr(sys, "argv", argv)
        build_narration.main()
        return json.loads((script / "narration.en.json").read_text("utf-8"))[0]

    assert set(built()) == {"id", "scene", "text", "beatStart"}
    mine = script / "narration.en.cues.toml"
    mine.write_text(
        '[block.p0-01]\nemo = "happy:1"\npause = 0.4\n[take]\np0-01 = [0, 1]\n',
        encoding="utf-8",
    )
    row = built()
    if "cue" not in row:
        pytest.fail("没过：英文还不认自己的台本")
    assert row["cue"] == {"emo": "happy:1", "pause": 0.4} and row["take"] == [0, 1]
    assert mine in pipeline.narration_inputs(root, "en"), (
        "改了英文台本没 build，看不出来"
    )


def test_english_cues_need_the_switch(ep, capsys):
    """英文不按块配，台本只有按句配才用得上：没开开关就直说，不悄悄忽略。"""
    ep.write({"text": "Two things stay.", "cue": {"emo": "calm:1"}})
    for name in ("narration", "approvals"):
        path = ep.root / "script" / f"{name}.json"
        path.with_suffix(".en.json").write_text(path.read_text("utf-8"), "utf-8")
    approve_as_is(ep.root, "en")
    try:
        ep.run("--narration-lang", "en", unit=None)
    except SystemExit:
        assert "只有按句配才认（p0-01）" in capsys.readouterr().err
    else:
        pytest.fail("没过：英文台本写了不生效，也不说")


# ---------------- 台本跟着句子走 ----------------
#
# 从人真正改的两个文件走起：改 narration.md，跑 build，再数服务收到几次请求。

ACTS = (
    ("它给命令，你来跑。", "差别全在模型外面。"),
    (
        "先把那一套拿掉。",
        "它回你一条命令，然后就停了。",
        "命令没写错。可它自己跑不了，也看不见结果。",
        "只好你来：去终端里跑一遍。",
    ),
    ("现在，把中间人换成程序。",),
)
FEEL = ("happy:1", "calm:1", "surprised:1", "afraid:1", "melancholic:1", "angry:1")
CUES = """# 开头这句单独定
[block.p0-01]
emo = "happy:1"
alpha = 0.32

[block.p0-02]
emo = "calm:1"

# ── 第二幕：落空 ──
[block.p1-01]
emo = "surprised:1"
[block.p1-02]
emo = "afraid:1"
pause = 0.3
[block.p1-03]
emo = "melancholic:1"
[block.p1-04]
emo = "angry:1"

[block.p2-01]
emo = "happy:0.5,calm:0.5"

# ── 听过以后换掉的 ──
[take]
p1-02 = 1
p1-03 = [0, 2]   # 后半句念坏了
"""


class Script:
    """一集的逐字稿和台本。开关写在 pipeline.toml，跟真的集一样。"""

    def __init__(self, ep: Episode, lang: str = "zh", on: bool = True):
        self.ep, self.lang, self.home = ep, lang, ep.root / "script"
        tail = "" if lang == "zh" else f".{lang}"
        self.md, self.cues, self.json = (
            self.home / f"narration{tail}{x}" for x in (".md", ".cues.toml", ".json")
        )
        self.record = self.home / f"approvals{tail}.json"
        unit = 'unit = "sentence"\n' if on else ""
        (ep.root / "pipeline.toml").write_text(
            '[episode]\nslug = "ep"\n[narration]\ntarget_minutes = [3.0, 5.0]\n'
            f'[tts]\nengine = "indextts"\nstyle = "story"\n{unit}',
            encoding="utf-8",
        )

    def write(self, acts) -> None:
        """写逐字稿，编号按顺序排：中间插一句，后面的全顺延。"""
        text = "".join(
            f"## P{a} 第 {a} 幕\n\n"
            + "".join(f"- [p{a}-{n:02d}] {t}\n" for n, t in enumerate(lines, 1))
            + "\n"
            for a, lines in enumerate(acts)
        )
        self.md.write_text(text, encoding="utf-8")
        if self.lang != "zh":  # 译稿的编号跟主稿一一对应
            (self.home / "narration.md").write_text(text, encoding="utf-8")

    def build(self) -> dict[str, tuple]:
        """跑 build → {这句话: (情绪, take)}。"""
        import build_narration

        argv = ["build_narration.py", "--project", str(self.ep.root)]
        self.ep.patch.setattr(sys, "argv", [*argv, "--lang", self.lang])
        build_narration.main()
        rows = json.loads(self.json.read_text(encoding="utf-8"))
        return {r["text"]: (r.get("cue"), r.get("take")) for r in rows}

    def dub(self) -> list[str]:
        approve_as_is(self.ep.root, self.lang)
        return self.ep.said("--narration-lang", self.lang)


@pytest.fixture()
def script(ep) -> Script:
    return Script(ep)


def edited(how: str) -> list[list[str]]:
    """主人会怎么动这份稿子。"""
    acts = [list(x) for x in ACTS]
    a = acts[1]
    if how == "中间插一句":
        a.insert(1, "你先别急。")
    elif how == "一幕开头插一句":
        a.insert(0, "你先别急。")
    elif how == "删一句":
        del a[1]
    elif how == "两句对调":
        a[1], a[2] = a[2], a[1]
    elif how == "挪到别的幕":
        acts[2].append(a.pop(1))
    elif how == "改一句":
        a[1] = "它回你一条命令，接着就停了。"
    elif how == "重写一句":
        a[3] = "换你上。"
    elif how == "插一句，旁边那句也改了几个字":
        a[1:2] = ["你先别急。", "它回你一条命令，接着就停了。"]
    elif how == "两句对调，有一句改了几个字":
        a[1:3] = [a[2], "它回你一条命令，接着就停了。"]
    elif how == "删一句，旁边那句也改了几个字":
        a[1:3] = ["命令没写错。可它自己跑不了，也看不到结果。"]
    return acts


@pytest.mark.parametrize(
    ("how", "new", "was"),
    [
        ("中间插一句", ["你先别急。"], {}),
        ("一幕开头插一句", ["你先别急。"], {}),
        ("删一句", [], {}),
        ("两句对调", [], {}),
        ("挪到别的幕", [], {}),
        ("改一句", ["它回你一条命令，接着就停了。"], {0: ACTS[1][1]}),
        ("重写一句", ["换你上。"], {0: ACTS[1][3]}),
        (
            "插一句，旁边那句也改了几个字",
            ["你先别急。", "它回你一条命令，接着就停了。"],
            {1: ACTS[1][1]},
        ),
        (
            "两句对调，有一句改了几个字",
            ["它回你一条命令，接着就停了。"],
            {0: ACTS[1][1]},
        ),
        (
            "删一句，旁边那句也改了几个字",
            ["可它自己跑不了，也看不到结果。"],
            {},
        ),
    ],
)
def test_cues_follow_their_sentence(script, how, new, was):
    """清单 3：只改 narration.md，别的都不动 → 只配新的那句；每句拿回自己原来的情绪和 take，改过字的也是。"""
    script.write(ACTS)
    script.cues.write_text(CUES, encoding="utf-8")
    first = script.build()
    assert len(script.dub()) == 8
    acts = edited(how)
    script.write(acts)
    now = script.build()
    assert script.dub() == new
    assert {k: v for k, v in now.items() if k in first} == {
        k: v for k, v in first.items() if k in now
    }, "有的句子拿到了别人的情绪或 take"
    assert {new[n]: now[new[n]] for n in was} == {
        new[n]: first[x] for n, x in was.items()
    }
    assert script.build() == now and script.dub() == []


def test_undo_gives_the_same_cues_back(script):
    """清单 3：插一句又删掉，台本一个字节不差地回来；人写的注释都在，旧编号不留。"""
    script.write(ACTS)
    script.cues.write_text(CUES, encoding="utf-8")
    script.build()
    before = script.cues.read_text(encoding="utf-8")
    assert [x for x in CUES.splitlines() if x not in before.splitlines()] == []

    script.write(edited("中间插一句"))
    script.build()
    moved = script.cues.read_text(encoding="utf-8")
    if moved == before:
        pytest.fail("没过：编号顺延了，台本还是老编号")
    assert "p1-03 = 1\np1-04 = [0, 2]   # 后半句念坏了" in moved
    script.write(ACTS)
    script.build()
    assert script.cues.read_text(encoding="utf-8") == before


def test_unsure_stops_and_names_it(script, capsys):
    """清单 3：认不准是哪句就停下来点名，两个文件都不动；照提示写清楚再跑就过。"""
    script.write(ACTS)
    script.cues.write_text(CUES, encoding="utf-8")
    script.build()
    kept = script.cues.read_bytes(), script.json.read_bytes()
    acts = edited("")
    acts[1][1:2] = ["你先别急。", "换你上。"]
    script.write(acts)
    capsys.readouterr()
    try:
        script.build()
    except SystemExit as e:
        assert e.code not in (0, None)
    else:
        pytest.fail("没过：认不准是哪句，build 也放行了")
    err = capsys.readouterr().err
    for word in ("block.p1-02", ACTS[1][1], "p1-02「你先别急。」", "p1-03「换你上。」"):
        assert word in err, err
    assert (script.cues.read_bytes(), script.json.read_bytes()) == kept

    text = script.cues.read_text(encoding="utf-8")
    script.cues.write_text(text.replace(ACTS[1][1], "换你上。"), encoding="utf-8")
    now = script.build()
    assert now["换你上。"] == ({"emo": "afraid:1", "pause": 0.3}, 1)
    assert now["你先别急。"] == (None, None)


def test_same_words_twice_keep_their_own_cue(script):
    """清单 3：两句字一样、情绪不一样，前面插一句也不串。"""
    script.write([["再来一遍。", "先停。", "再来一遍。"]])
    text = "".join(f'[block.p0-0{n}]\nemo = "{e}"\n' for n, e in enumerate(FEEL[:3], 1))
    script.cues.write_text(text, encoding="utf-8")
    script.build()
    script.write([["你先别急。", "再来一遍。", "先停。", "再来一遍。"]])
    script.build()
    rows = json.loads(script.json.read_text(encoding="utf-8"))
    got = [r.get("cue", {}).get("emo") for r in rows]
    if got[1:] != list(FEEL[:3]):
        pytest.fail(f"没过：情绪串了 {got}")
    assert got[0] is None


def test_hand_renumbered_cues_are_left_alone(script):
    """清单 3：有人插一句的同时自己把台本编号顺延好、给新句写了情绪，build 不再多挪一次。"""
    script.write(ACTS)
    script.cues.write_text(CUES, encoding="utf-8")
    first = script.build()
    text = script.cues.read_text(encoding="utf-8")
    for n in (4, 3, 2):
        text = text.replace(f"p1-0{n}", f"p1-0{n + 1}")
    mine = '[block.p1-02]\nemo = "calm:0.5,happy:0.5"\n'
    script.cues.write_text(text + mine.join(["\n", ""]), encoding="utf-8")
    script.write(edited("中间插一句"))
    now = script.build()
    assert now.pop("你先别急。") == ({"emo": "calm:0.5,happy:0.5"}, None)
    assert now == first


def test_take_without_a_mood_follows_too(script):
    """清单 3：只写了 [take]、没写情绪的句子，也跟着走。"""
    script.write(ACTS)
    script.cues.write_text("[take]\np1-03 = [0, 2]\n", encoding="utf-8")
    first = script.build()
    script.dub()
    script.write(edited("中间插一句"))
    now = script.build()
    assert script.dub() == ["你先别急。"]
    assert {k: v for k, v in now.items() if k in first} == first


@pytest.mark.parametrize(
    "how, line, asks, take",
    [
        ("两句对调", "可它自己跑不了，也看不见结果。命令没写错。", 0, [2, 0]),
        ("删了前一句", "可它自己跑不了，也看不见结果。", 0, 2),
        ("删了换过的那句", "命令没写错。", 0, None),
        (
            "前面添一句",
            "你看。命令没写错。可它自己跑不了，也看不见结果。",
            1,
            [0, 0, 2],
        ),
        ("换过的那句改了字", "命令没写错。可它自己跑不了，也看不到结果。", 1, [0, 2]),
        ("对调又改了字", "可它自己跑不了，也看不见结果。命令没有错。", 1, [2, 0]),
    ],
)
def test_take_stays_with_its_sentence(script, how, line, asks, take):
    """清单 1、3：一行里的句子换了先后、多了少了，换过的那条录音还跟着自己那句话。"""
    script.write(ACTS)
    script.cues.write_text(CUES, encoding="utf-8")
    script.build()
    script.dub()
    acts = [list(x) for x in ACTS]
    acts[1][2] = line
    script.write(acts)
    try:
        now = script.build()[line][1]
        said = script.dub()
    except (Exception, SystemExit) as e:
        pytest.fail(f"没过：{how}，走不下去 {e}")
    if (len(said), now) != (asks, take):
        pytest.fail(f"没过：{how}，重配了 {said}，take 成了 {now}")
    if take and "# 后半句念坏了" not in script.cues.read_text(encoding="utf-8"):
        pytest.fail("没过：那一行的注释丢了")


@pytest.mark.parametrize(
    "how, before, after, asks",
    [
        ("take 也跟着对调好了", "[0, 2]", "[2, 0]", []),
        ("对调时新写的", "", "[1, 0]", ["可它自己跑不了，也看不见结果。"]),
        (
            "对调时两句都换了",
            "[0, 2]",
            "[1, 3]",
            ["可它自己跑不了，也看不见结果。", "命令没写错。"],
        ),
    ],
)
def test_take_changed_by_hand_is_left_alone(script, how, before, after, asks):
    """清单 1：人改稿子的时候把 take 也改好了，build 照写的来，不再替他换一遍。"""

    def takes(value: str) -> str:
        line = f"p1-03 = {value}" if value else "# 还没换过"
        return CUES.replace("p1-03 = [0, 2]", line)

    script.write(ACTS)
    script.cues.write_text(takes(before), encoding="utf-8")
    script.build()
    script.dub()
    told = script.cues.read_text(encoding="utf-8")
    was, now = takes(before).split("[take]")[1], takes(after).split("[take]")[1]
    script.cues.write_text(told.replace(was, now), encoding="utf-8")
    acts = [list(x) for x in ACTS]
    acts[1][2] = line = "可它自己跑不了，也看不见结果。命令没写错。"
    script.write(acts)
    take = script.build()[line][1]
    said = script.dub()
    if (take, said) != (json.loads(after), asks):
        pytest.fail(f"没过：{how}，写的是 {after}，build 成了 {take}，重配了 {said}")
    assert script.build()[line][1] == take, "再 build 一次又变了"


def test_added_entries_come_in_script_order(script):
    """台本里补上的几条照稿子的先后写，同一份输入每次写出来都一样。"""
    script.write(ACTS)
    ids = [f"p{a}-{n:02d}" for a, x in enumerate(ACTS) for n in range(1, len(x) + 1)]
    takes = "".join(f"{i} = 1\n" for i in reversed(ids))
    script.cues.write_text(f"[take]\n{takes}", encoding="utf-8")
    script.build()
    now = list(tomllib.loads(script.cues.read_text(encoding="utf-8")).get("block", {}))
    if now != ids:
        pytest.fail(f"没过：补出来的先后是 {now}")


def test_new_cue_before_build_says_what_to_do(script, capsys):
    """刚插一句就给它写情绪，编号跟还没顺延的那条撞上：报错里说先跑一次 build。"""
    script.write(edited("中间插一句"))
    mine = '\n[block.p1-02]\nemo = "calm:1"\n'
    script.cues.write_text(CUES + mine, encoding="utf-8")
    with pytest.raises(SystemExit):
        script.build()
    err = capsys.readouterr().err
    if "先跑一次 build" not in err:
        pytest.fail(f"没过：没说怎么办 {err}")


def test_english_cues_follow_too(ep):
    """清单 3：英文台本一样跟着句子走。"""
    script = Script(ep, "en")
    en = [["It hands you a command.", "You run it. Then you paste it back."], ["Stop."]]
    script.write(en)
    text = '[block.p0-01]\nemo = "calm:1"\n[block.p0-02]\nemo = "happy:1"\n'
    script.cues.write_text(
        text + '[block.p1-01]\nemo = "angry:1"\n[take]\np0-02 = [0, 1]\n',
        encoding="utf-8",
    )
    first = script.build()
    assert len(script.dub()) == 4
    en[0].insert(1, "Here it comes.")
    script.write(en)
    now = script.build()
    assert script.dub() == ["Here it comes."]
    assert {k: v for k, v in now.items() if k in first} == first


def test_old_episode_keeps_its_cues_file(ep):
    """清单 7：没开开关的老集，台本还是按编号认，build 不往里写一个字。"""
    script = Script(ep, on=False)
    script.write(ACTS)
    script.cues.write_text(CUES.split("# ── 听过")[0], encoding="utf-8")
    kept = script.cues.read_bytes(), script.cues.stat().st_mtime_ns
    first = script.build()
    script.write(edited("中间插一句"))
    now = script.build()
    assert (script.cues.read_bytes(), script.cues.stat().st_mtime_ns) == kept
    assert now["你先别急。"] == first[ACTS[1][1]]


S01 = (
    Path(__file__).resolve().parents[4]
    / "data/videos/source/episodes/claude-code-viral/s01-agent-loop/script"
)


@pytest.mark.skipif(not S01.is_dir(), reason="只装了技能，没有第一集的稿子")
def test_first_episode_takes_an_extra_line_anywhere(script):
    """清单 3：拿第一集的真稿子，每幕中间各插一句、编号顺延 → 每次只配新插的那句。"""
    md = (S01 / "narration.md").read_text(encoding="utf-8")
    script.cues.write_bytes((S01 / "narration.cues.toml").read_bytes())
    acts = [
        re.findall(r"^- \[p\d-\d\d\] (.+)$", x, re.M)
        for x in re.split(r"^## P\d", md, flags=re.M)[1:]
    ]
    assert sum(map(len, acts)) == 44
    script.write(acts)
    script.build()
    assert len(script.dub()) == 47
    for a, lines in enumerate(acts):
        lines.insert(len(lines) // 2, f"第 {a} 幕多说这一句。")
        script.write(acts)
        script.build()
        assert script.dub() == [f"第 {a} 幕多说这一句。"]
