"""阿里的配音（--engine qwenaudio）：一行发一次请求，认内容不认行号，旁边存逐字时间。

全程对着一个假的阿里接口跑真的 tts.py：返回格式照真接口录下来的样子，注音的字一样按音素给时间。
版本库指到临时目录，key 是假的，不连外网，不碰真的样本和配音库。「清单 N」是派活时列的第 N 条。
"""

from __future__ import annotations

import asyncio
import base64
import html
import itertools
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

# 两个技能一起改、一起发，测的是同一个仓库里的那份，不是本机装着的
VIBE_TTS = Path(__file__).resolve().parents[2] / "vibe-tts"
os.environ["VIBE_TTS_HOME"] = str(VIBE_TTS)

import tts  # noqa: E402 - conftest 已把 scripts/ 注入 sys.path

from helpers import approve_as_is  # noqa: E402

#: 假 key，拼出来的：写成一整串，推送前的扫描会当成真的
KEY = "sk-" + "fake" * 6
SAMPLE = "54b699cce97f"
VOICE = "qwen-audio-4-tts-mebright-fake0voice"
LIMIT = 120  # 一次配音最多等几秒，卡住就算没过
RATE, HEAD, TAIL = 24000, 0.2, 0.3
SAY, ENROLL = "SpeechSynthesizer", "customization"

#: 第一集 p0-01 到 p0-04，情绪和读音标记照抄
LINES = [
    {
        "text": "这是你写代码时最烦的一步：它给命令，你复制、粘贴、回车。",
        "cue": {"emo": "melancholic:0.5,angry:0.3,surprised:0.2", "alpha": 0.32, "pause": 0.3},
    },
    {
        "text": "换成 Claude Code，你说一句话，来回搬的活就不用你了。",
        "ttsText": "换成 <Claude|K L AO1 D> <Code|K OW1 D>，你说一句话，来回搬的活就不用你了。",
        "cue": {"emo": "happy:0.8,calm:0.2"},
    },
    {"text": "为什么这回就能自己跑完？", "cue": {"emo": "surprised:1", "pause": 0.4}},
    {
        "text": "全在外面那一整套东西，行话叫 Harness。",
        "ttsText": "全在外面那一整套东西，<行|HANG2>话叫 <Harness|HH AA1 R N AH0 S>。",
        "cue": {"emo": "surprised:0.5,happy:0.5", "pause": 0.35},
    },
]  # fmt: skip
#: 主人选中的那版试听，这四行发出去的 instruction
TOLD = [
    "略带疲惫，夹一点火气，像在跟朋友吐槽一件烦事，不喊。",
    "略带高兴，像一下子松了口气，平稳自然。",
    "略带惊讶，真心好奇地发问。",
    "略带惊喜，像在揭开谜底，语气轻快，不夸张。",
]


def width(text: str) -> int:
    """接口数字符的办法：汉字算 2，别的算 1。"""
    return sum(2 if "\u4e00" <= c <= "\u9fff" else 1 for c in text)


def timed(text: str) -> list[dict]:
    """接口给的逐字时间：标点跟着后面的字，注音的字一个音素一段；注音字开头的整行是平均分。"""
    parts, carry = [], ""
    for tag in re.split(r"(<phoneme .*?</phoneme>)", re.sub(r"</?speak>", "", text)):
        if m := re.match(r'<phoneme alphabet="(\w+)" ph="(.+?)">', tag):
            sounds = m[2].split()
            if m[1] == "py":
                cut = [re.match(r"([b-df-hj-np-tv-z]*)(\w+)\d", x) for x in sounds]
                sounds = [y for x in cut for y in (x[1], x[2])]
            parts += [carry + f"[{sounds[0]}]", *(f"[{x}]" for x in sounds[1:])]
            carry = ""
            continue
        seen = html.unescape(tag)
        parts += re.findall(r"\W*(?:[A-Za-z0-9']+|\w)", seen)
        carry = re.search(r"\W*$", seen)[0]
        if seen.isspace():
            carry = ""  # 两处注音中间的空格，真接口也不给
    parts[-1] += carry
    even = re.match(r"(<speak>)?\W*<phoneme", text)
    took = [100 if even else 90 + 15 * (k % 3) for k in range(len(parts))]
    ends = list(itertools.accumulate(took, initial=int(HEAD * 1000)))
    return [
        {"text": p, "begin_index": k, "end_index": k + 1, "begin_time": a, "end_time": b}
        for k, (p, a, b) in enumerate(zip(parts, ends, ends[1:]))
    ]  # fmt: skip


def sound(text: str, sec: float) -> bytes:
    """假录音：前后有空白，音高跟着字走，头里的长度是假的，跟真接口一样。"""
    hz = 180 + sum(map(ord, text)) % 200
    said = [
        int(9000 * math.sin(6.2832 * hz * i / RATE)) for i in range(int(sec * RATE))
    ]
    pcm = [0] * int(HEAD * RATE) + said + [0] * int(TAIL * RATE)
    head = b"RIFF\xbf\xff\xff\x7fWAVEfmt " + struct.pack(
        "<IHHIIHH", 16, 1, 1, RATE, RATE * 2, 2, 16
    )
    return head + b"data\xbf\xff\xff\x7f" + struct.pack(f"<{len(pcm)}h", *pcm)


class Ali:
    """假的阿里：记下每个请求。answer(第几个配音请求, 发来的字) 返回 None 就照常配，
    返回 (状态码, 错误码, 说明) 就报错；"断" 是掐线，"半" 是念到一半掐线，"乱" 是声音读不出来，
    "怪" 是逐字时间换了格式。"""

    def __init__(self, url: str):
        self.url = url
        self.asked: list[tuple[str, dict, dict, float]] = []
        self.voices = [VOICE]
        self.answer = lambda n, text: None

    def said(self) -> list[str]:
        """收到的配音请求，只看字。"""
        return [plain(b["input"]["text"]) for p, b, *_ in self.asked if p == SAY]

    def bodies(self, what: str) -> list[dict]:
        return [b["input"] for p, b, *_ in self.asked if p == what]


def plain(text: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", text))


@contextmanager
def fake_ali():
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def out(self, status: int, body: dict) -> None:
            data = json.dumps(body, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def event(self, output: dict, **more) -> None:
            body = json.dumps({"output": output, **more}, ensure_ascii=False)
            self.wfile.write(f"event:result\ndata:{body}\n\n".encode())
            self.wfile.flush()

        def do_POST(self) -> None:
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            path, ask = self.path.rsplit("/", 1)[1], body["input"]
            with lock:
                ali.asked.append((path, body, dict(self.headers), time.monotonic()))
                n = sum(p == SAY for p, *_ in ali.asked)
            if path == ENROLL:
                return self.out(200, {"output": self.voice(ask)})
            how = ali.answer(n, plain(ask["text"]))
            if how == "断":
                self.close_connection = True
                return self.connection.close()
            if isinstance(how, tuple):
                return self.out(how[0], {"code": how[1], "message": how[2]})
            words = timed(ask["text"])
            sec = (words[-1]["end_time"] - words[0]["begin_time"]) / 1000
            wav = b"not a wav at all" if how == "乱" else sound(ask["text"], sec)
            if how == "怪":
                words = [{"text": "[?]", "begin_time": 0, "end_time": 9}]
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream;charset=UTF-8")
            self.end_headers()
            self.event(
                {"type": "sentence-begin", "sentence": {"index": 0, "words": []}}
            )
            half = len(wav) // 2
            for k, part in enumerate((wav[:half], wav[half:])):
                if how == "半" and k:
                    self.close_connection = True
                    return self.connection.close()
                chunk = {"data": base64.b64encode(part).decode()}
                got = {"index": 0, "words": words if k else words[:2]}
                self.event({"audio": chunk, "sentence": got, "finish_reason": "null"})
            usage = {"characters": width(plain(ask["text"]))}
            self.event({"audio": {"data": ""}, "finish_reason": "stop"}, usage=usage)
            self.close_connection = True

        def voice(self, ask: dict) -> dict:
            if ask["action"] == "create_voice":
                ali.voices.append(VOICE)
            if ask["action"] != "list_voice":
                return {"voice_id": VOICE, "status": "OK"}
            row = {"target_model": "qwen-audio-4-tts", "status": "OK"}
            return {"voice_list": [row | {"voice_id": v} for v in ali.voices]}

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    ali = Ali(f"http://127.0.0.1:{server.server_port}")
    threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True).start()
    try:
        yield ali
    finally:
        server.shutdown()
        server.server_close()


class Episode:
    """一集最小的工程：改稿、配音，看它问了阿里什么、留下了什么文件。"""

    def __init__(self, tmp: Path, patch, capsys, ali: Ali):
        self.tmp, self.patch, self.capsys, self.ali = tmp, patch, capsys, ali
        self.root, self.store = tmp / "ep", tmp / "store"
        self.audio = self.root / "video" / "public" / "audio"
        self.shown = ""  # 到现在打印过的全部
        (self.root / "script").mkdir(parents=True)
        (self.root / "video" / "src").mkdir(parents=True)
        timing = self.root / "video" / "src" / "timing.json"
        timing.write_text('{"sentenceGapSec": 0.32}', encoding="utf-8")
        patch.setenv("VIBE_VIDEO_TTS_STORE", str(self.store))
        patch.setenv("DASHSCOPE_API_KEY", KEY)

    def write(self, *rows: dict | str) -> None:
        items = [
            {"id": f"p0-{n:02d}", "scene": "P0"} | ({"text": r} if isinstance(r, str) else r)
            for n, r in enumerate(rows, 1)
        ]  # fmt: skip
        path = self.root / "script" / "narration.json"
        path.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
        approve_as_is(self.root)

    def run(self, *more: str, engine: str = "qwenaudio") -> str:
        """跑一遍 → 打印的字。退出码不是 0 就抛 SystemExit。"""
        argv = ["tts.py", "--project", str(self.root), "--engine", engine, *more]
        if engine == "qwenaudio":
            argv += ["--expect-ref-sha1", SAMPLE, "--style", "story"]
        if "--plan" not in more and "没点名" not in more:
            argv.append("--final-voice")
        self.patch.setattr(sys, "argv", [x for x in argv if x != "没点名"])
        try:
            asyncio.run(asyncio.wait_for(tts.main(), LIMIT))
        except SystemExit as e:
            out = self.heard() + (e.code if isinstance(e.code, str) else "")
            self.shown += out
            raise SystemExit(out) from None
        return self.heard()

    def heard(self) -> str:
        got = self.capsys.readouterr()
        self.shown += got.out + got.err
        return got.out + got.err

    def sent(self, *more: str) -> list[str]:
        """跑一遍，只看这一遍问了阿里哪几行。起发有先后，按字排好再比。"""
        before = len(self.ali.said())
        self.run(*more)
        return sorted(self.ali.said()[before:])

    def stops(self, *more: str, **how) -> tuple[str, list[str]]:
        """跑一遍，必须停 → (打印的字, 这一遍问了阿里哪几行)。"""
        before = len(self.ali.said())
        with pytest.raises(SystemExit) as e:
            self.run(*more, **how)
        assert e.value.code, "停是停了，没说为什么"
        return str(e.value.code), self.ali.said()[before:]

    def mp3s(self) -> dict[str, bytes]:
        return {p.name: p.read_bytes() for p in sorted(self.audio.glob("*.mp3"))}

    def words(self, sid: str) -> dict:
        return json.loads((self.audio / f"{sid}.words.json").read_text("utf-8"))

    def log(self) -> list[dict]:
        text = (self.store / "qwenaudio-log.jsonl").read_text("utf-8")
        return [json.loads(x) for x in text.splitlines()]


@pytest.fixture()
def qwen(monkeypatch):
    """引擎模块：地址换成假的，不用真等退避。旧代码没有它，在这里说没过。"""
    if not (VIBE_TTS / "scripts" / "vibe_tts_engine_qwenaudio.py").is_file():
        pytest.fail("没过：还没有阿里的配音引擎 vibe_tts_engine_qwenaudio.py")
    if '"qwenaudio"' not in Path(tts.__file__).read_text(encoding="utf-8"):
        pytest.fail("没过：tts.py 还不认 --engine qwenaudio")
    import vibe_tts_engine_qwenaudio as mod

    assert mod.BASE == "https://dashscope.aliyuncs.com"
    monkeypatch.setattr(mod, "EVERY", 0.0)
    monkeypatch.setattr(mod, "BACKOFF", 0.02)
    return mod


@pytest.fixture()
def ep(tmp_path, monkeypatch, capsys, qwen):
    with fake_ali() as ali:
        monkeypatch.setattr(qwen, "BASE", ali.url)
        yield Episode(tmp_path, monkeypatch, capsys, ali)


# ---------------- 清单 1：发出去的是什么，旁边存下什么 ----------------


def test_what_goes_out_and_what_is_kept(ep):
    """清单 1：注音走 SSML，情绪走一句 instruction，用主人选中的那种学法；每行存下 mp3 和逐字时间。"""
    ep.write(*LINES)
    ep.run()
    got = {plain(b["text"]): b for b in ep.ali.bodies(SAY)}
    assert set(got) == {r["text"] for r in LINES}, "一行应该正好发一次"
    marked = got[LINES[1]["text"]]
    assert marked["text"] == (
        '<speak>换成 <phoneme alphabet="cmu" ph="K L AO1 D">Claude</phoneme> '
        '<phoneme alphabet="cmu" ph="K OW1 D">Code</phoneme>'
        "，你说一句话，来回搬的活就不用你了。</speak>"
    )
    assert marked["enable_ssml"] is True
    assert 'alphabet="py" ph="hang2">行</phoneme>话叫' in got[LINES[3]["text"]]["text"]
    assert "enable_ssml" not in got[LINES[0]["text"]], "没注音的行不用 SSML"
    for row, told in zip(LINES, TOLD):
        b = got[row["text"]]
        assert b["instruction"] == told, "说法要跟主人选中的那版一样"
        assert (b["speech_mode"], b["voice"]) == ("prosody", VOICE)
        assert b["word_timestamp_enabled"] is True
    heads = next(h for p, _, h, _ in ep.ali.asked if p == SAY)
    assert heads["X-Dashscope-Sse"] == "enable", "要边念边收，才有逐字时间"

    manifest = json.loads((ep.audio / "manifest.json").read_text("utf-8"))
    for row, item in zip(LINES, manifest):
        note = ep.words(item["id"])
        spoken = "".join(w["text"] for w in note["words"])
        assert re.sub(r"\s", "", spoken) == re.sub(r"\s", "", row["text"])
        assert note["sha"] == (ep.audio / f"{item['id']}.sha").read_text()
        assert note["reliable"] is True and note["note"] == ""
        times = [t for w in note["words"] for t in (w["begin"], w["end"])]
        assert times == sorted(times)
        # 掐掉了开头的空白，时间要跟着挪，对得上 mp3 里真出声的地方；念完接上这一行自己的停顿
        pcm, rate = sf.read(ep.audio / f"{item['id']}.mp3")
        loud = np.flatnonzero(np.abs(pcm) > 0.02) / rate
        assert times[0] == pytest.approx(loud[0], abs=0.03) and loud[0] < 0.1
        assert times[-1] == pytest.approx(loud[-1], abs=0.03)
        if pause := row["cue"].get("pause"):
            assert len(pcm) / rate - loud[-1] == pytest.approx(pause + 0.06, abs=0.06)


def test_every_feeling_fits_and_never_changes(qwen):
    """清单 1：哪两种情绪配在一起，都在 100 字符以内；同样的向量，每次同一句。"""
    from vibe_tts_profiles import EMO_KEYS

    for a, b in itertools.product(range(8), repeat=2):
        for alpha in (0.1, 0.28, 0.6):
            vec = [0.0] * 8
            vec[a] += 0.6
            vec[b] += 0.4
            said = qwen.instruction(vec, alpha)
            assert 0 < width(said) <= 100, (EMO_KEYS[a], EMO_KEYS[b], said)
            assert said == qwen.instruction(list(vec), alpha)
    assert qwen.instruction(None, 0.3) == ""


@pytest.mark.parametrize(
    "marked", ["去<银行|HANG2>取钱。", "<行|HANG2 HUA4>话。", "叫 <行| >话。"]
)
def test_pinyin_count_must_match(ep, marked):
    """清单 1：拼音个数跟汉字对不上，发之前就停，点名是哪一行；--plan 时也说。"""
    ep.write(
        "前面一行没事。",
        {"text": re.sub(r"<(.+?)\|.*?>", r"\1", marked), "ttsText": marked},
    )
    for more in ((), ("--plan",)):
        said, _ = ep.stops(*more)
        assert "p0-02" in said and ("拼音" in said or "没写读音" in said)
        assert "p0-01" not in said
    assert ep.ali.asked == []


def test_marked_word_first_is_flagged(ep):
    """清单 1：注音字打头的行，接口给的是平均分的时间，存下来标上靠不住，也打印出来。"""
    ep.write(
        "前面一行没事。",
        {"text": "Claude 停了。", "ttsText": "<Claude|K L AO1 D> 停了。"},
    )
    out = ep.run()
    note = ep.words("p0-02")
    assert note["reliable"] is False and "平均分" in note["note"]
    assert [w["text"] for w in note["words"]] == ["Claude", " 停", "了。"]
    assert ep.words("p0-01")["reliable"] is True
    assert "逐字时间靠不住的 1 行：p0-02" in out


def test_needs_the_owner_and_plan_shows_the_bill(ep):
    """清单 1：没写 --final-voice 不发；--plan 说要发几行、多少计费字符、多少钱，不要 key 也不连网。"""
    ep.write(*LINES)
    said, sent = ep.stops("没点名")
    assert "--final-voice" in said and sent == []
    ep.patch.delenv("DASHSCOPE_API_KEY")
    out = ep.run("--plan")
    want = sum(width(r["text"]) for r in LINES)
    assert f"要发 4 行，{want} 计费字符，约 0.0" in out and "元" in out
    assert ep.ali.asked == [] and not ep.mp3s()


# ---------------- 清单 2：改哪行只发哪行 ----------------


def test_only_the_changed_line_goes_out(ep):
    """清单 2：改一行、中间插一行、删一行、两行对调，各跑一次，只有字变了的那行重新发。"""
    a, b, c, d = LINES
    ep.write(a, b, c, d)
    assert len(ep.sent()) == 4
    first = ep.mp3s()

    changed = {**c, "text": "为什么这回能自己跑完？"}
    ep.write(a, b, changed, d)
    assert ep.sent() == [changed["text"]], "改一行"
    now = ep.mp3s()
    assert now["p0-03.mp3"] != first["p0-03.mp3"]
    assert {k: v for k, v in now.items() if k != "p0-03.mp3"} == {
        k: v for k, v in first.items() if k != "p0-03.mp3"
    }, "没改的行被动过"

    extra = {"text": "中间多说一句。", "cue": {"emo": "calm:1"}}
    ep.write(a, extra, b, changed, d)
    assert ep.sent() == [extra["text"]], "插一行"
    assert ep.mp3s()["p0-05.mp3"] == first["p0-04.mp3"], "顺延的行应该直接用存着的"

    ep.write(a, b, changed, d)
    assert ep.sent() == [], "删一行"
    ep.write(b, a, changed, d)
    assert ep.sent() == [], "两行对调"
    assert ep.mp3s()["p0-01.mp3"] == first["p0-02.mp3"]
    assert ep.words("p0-01")["words"][0]["text"] == "换"


def test_nothing_changed_nothing_sent(ep):
    """清单 2：什么都没改再跑一遍，一个请求都不发（查音色的也不发），文件不重写，没有 key 也行。"""
    ep.write(*LINES)
    ep.run()
    asked = len(ep.ali.asked)
    before = {p: p.stat().st_mtime_ns for p in ep.audio.glob("p0-*")}
    ep.patch.delenv("DASHSCOPE_API_KEY")
    assert "发了 0 个请求" in ep.run()
    assert len(ep.ali.asked) == asked
    assert {p: p.stat().st_mtime_ns for p in ep.audio.glob("p0-*")} == before


def test_same_line_twice_and_pause_only(ep):
    """清单 2：一样的两行只发一次；只改停顿不用再发，声音长短跟着变；换一条（take）才重新发。"""
    ep.write("再来一遍。", "再来一遍。")
    assert ep.sent() == ["再来一遍。"]
    long = {"text": "再来一遍。", "cue": {"emo": "surprised:2,happy:1", "pause": 0.9}}
    ep.write("再来一遍。", long)
    assert ep.sent() == []
    secs = [
        r["durationSec"] for r in json.loads((ep.audio / "manifest.json").read_text())
    ]
    assert secs[1] - secs[0] > 0.5
    ep.write("再来一遍。", {"text": "再来一遍。", "take": 2})
    assert ep.sent() == ["再来一遍。"]
    assert ep.ali.bodies(SAY)[-1]["seed"] == 2


def test_fresh_checkout_uses_the_store(ep):
    """清单 2：换一个工作区，集里的声音没了，从库里拿回来，不发请求，字节也一样。"""
    ep.write(*LINES)
    ep.run()
    before = ep.mp3s()
    for p in ep.audio.iterdir():
        p.unlink()
    assert ep.sent() == []
    assert ep.mp3s() == before


# ---------------- 清单 3：断在半路 ----------------


def old_voice(ep) -> dict[str, bytes]:
    """集里先放一份旧声音，看它会不会被半路停下的那一遍弄坏。"""
    ep.audio.mkdir(parents=True, exist_ok=True)
    for n in range(1, 5):
        (ep.audio / f"p0-{n:02d}.mp3").write_bytes(b"old voice %d" % n)
    return ep.mp3s()


@pytest.mark.parametrize("how", ["断", "半"])
def test_network_dies_halfway(ep, how):
    """清单 3：配到一半断网，配好的存着，说清楚还差哪几行；再跑只补那几行。旧声音没被弄坏。"""
    old = old_voice(ep)
    ep.write(*LINES)
    ep.ali.answer = lambda n, text: how if n > 2 else None
    said, sent = ep.stops()
    assert "还差 2 行" in said and "配好的 2 行存着" in said
    kept = set(sent[:2])
    assert ep.mp3s() == old
    ep.ali.answer = lambda n, text: None
    assert ep.sent() == sorted({r["text"] for r in LINES} - kept)
    assert len(ep.mp3s()) == 4 and ep.mp3s() != old


def test_rate_limited_waits_then_goes_on(ep, qwen, monkeypatch):
    """清单 3：被限流的自己隔开再试，不用人管；隔开的那段时间谁都不发。"""
    monkeypatch.setattr(qwen, "BACKOFF", 0.6)
    slow = (429, "Throttling.RateQuota", "Requests rate limit exceeded")
    ep.ali.answer = lambda n, text: slow if n == 1 else None
    ep.write(*LINES[:2])
    monkeypatch.setattr(qwen, "IN_FLIGHT", 1)
    ep.run()
    at = [t for p, _, _, t in ep.ali.asked if p == SAY]
    assert len(at) == 3, "两行，被限流的那行多发一次"
    assert at[1] - at[0] >= 0.55
    assert [r["http"] for r in ep.log() if r["id"].startswith("p0")] == [429, 200, 200]


def test_requests_are_spaced(ep, qwen, monkeypatch):
    """清单 3：实测一秒放行 3 个左右，所以起发排队，不一窝蜂发出去。"""
    assert qwen.IN_FLIGHT == 8
    monkeypatch.setattr(qwen, "EVERY", 0.15)
    ep.write(*(f"第{n}行。" for n in "一二三四五"))
    ep.run()
    at = sorted(t for p, _, _, t in ep.ali.asked if p == SAY)
    assert at[-1] - at[0] >= 0.15 * 4 * 0.85


def test_always_rate_limited_gives_up(ep):
    """清单 3：一直被限流就停，不会没完没了地发。"""
    ep.ali.answer = lambda n, text: (429, "Throttling.RateQuota", "slow down")
    ep.write(*LINES)
    said, sent = ep.stops()
    assert "一直被限流" in said and len(sent) <= 4 * 5


def test_one_line_keeps_failing(ep):
    """清单 3：有一行一直失败，点名是哪一行；别的配好的不重配。"""
    bad = LINES[2]["text"]
    err = (400, "InvalidParameter", "Engine error [499]")
    ep.ali.answer = lambda n, text: err if text == bad else None
    ep.write(*LINES)
    said, sent = ep.stops()
    assert "p0-03 没配成" in said and "InvalidParameter" in said
    assert "还差 1 行：p0-03" in said and sent.count(bad) == 1
    assert ep.stops()[1] == [bad], "再跑只该发失败的那行"
    ep.ali.answer = lambda n, text: None
    assert ep.sent() == [bad]


def test_bad_audio_is_not_paid_for_twice(ep):
    """清单 3：声音收全了却读不出来，再发也一样，还要再花一遍钱：只发一次，点名是哪一行。"""
    bad = LINES[1]["text"]
    ep.ali.answer = lambda n, text: "乱" if text == bad else None
    ep.write(*LINES)
    said, sent = ep.stops()
    assert "p0-02 没配成" in said and sent.count(bad) == 1
    assert sum(r["chars"] or 0 for r in ep.log() if r["id"] == "p0-02") == width(bad)


def test_odd_word_times_keep_the_sound(ep):
    """清单 3：逐字时间换了格式，声音照样存下，不再花一遍钱，时间标上靠不住。"""
    ep.ali.answer = lambda n, text: "怪"
    ep.write("前面一行没事。")
    assert ep.sent() == ["前面一行没事。"]
    note = ep.words("p0-01")
    assert note["reliable"] is False and "没读出来" in note["note"]
    assert ep.sent() == []


def test_free_quota_is_gone(ep, qwen, monkeypatch):
    """清单 3：免费额度用完（403）马上停，说清怎么办；配好的留着。"""
    monkeypatch.setattr(qwen, "IN_FLIGHT", 1)
    gone = (
        403,
        "AllocationQuota.FreeTierOnly",
        "The free tier of the model has been exhausted.",
    )
    ep.ali.answer = lambda n, text: gone if n > 1 else None
    ep.write(*LINES)
    said, sent = ep.stops()
    assert len(sent) == 2, "403 以后不该再发"
    assert "免费额度用完了" in said and "问主人" in said and "控制台" in said
    ep.ali.answer = lambda n, text: None
    assert len(ep.sent()) == 3


def test_stops_at_the_cap(ep):
    """清单 3：累计计费字符要过封顶，一个都不发，说清怎么放开。"""
    ep.store.mkdir()
    spent = json.dumps({"id": "试听", "chars": 8950})
    (ep.store / "qwenaudio-log.jsonl").write_text(spent + "\n", encoding="utf-8")
    ep.write(*LINES)
    said, sent = ep.stops()
    assert "封顶 9000" in said and "--chars-cap" in said and sent == []
    assert ep.ali.asked == []
    assert len(ep.sent("--chars-cap", "12000")) == 4
    total = 8950 + sum(width(r["text"]) for r in LINES)
    assert f"累计用了 {total}" in ep.run("--plan")


# ---------------- 清单 4：不该发的时候一个都不发 ----------------


def nothing_sent(ali: Ali) -> bool:
    return not ali.said() and all(
        b["action"] == "list_voice" for b in ali.bodies(ENROLL)
    )


@pytest.mark.parametrize(
    ("key", "want"),
    [
        (None, "DASHSCOPE_API_KEY 是空的"),
        ("", "DASHSCOPE_API_KEY 是空的"),
        ("sk-sp-" + "fake" * 5, "套餐专用"),
        ("sk-has a space", "重新设一遍"),
    ],
)
def test_no_usable_key(ep, key, want):
    """清单 4：没有 key、key 是套餐专用的，一个请求都不发，说清怎么办，key 不出现在任何地方。"""
    ep.write(*LINES)
    if key is None:
        ep.patch.delenv("DASHSCOPE_API_KEY")
    else:
        ep.patch.setenv("DASHSCOPE_API_KEY", key)
    said, _ = ep.stops()
    assert want in said and ep.ali.asked == []
    if key:
        assert key not in ep.shown


def test_no_voice_for_this_sample(ep):
    """清单 4：本机没记着、阿里那边也没有这个样本的音色：只查一次，不配，也不自己传样本。"""
    ep.ali.voices = []
    ep.write(*LINES)
    said, _ = ep.stops()
    assert SAMPLE in said and "问主人" in said and "upload-sample" in said
    assert nothing_sent(ep.ali) and len(ep.ali.asked) == 1


def test_voice_is_looked_up_once_and_never_shown(ep):
    """清单 4：本机没记着就按前缀查一次，记在版本库里；下回不再查。编号不打印，不进集里。"""
    ep.write(*LINES[:1])
    ep.run()
    ep.write(*LINES[:2])
    ep.run()
    looks = ep.ali.bodies(ENROLL)
    assert [x["action"] for x in looks] == ["list_voice"]
    assert looks[0]["prefix"] == "mebright"
    assert VOICE not in ep.shown
    book = ep.store / "qwenaudio-voices.json"
    assert VOICE in book.read_text("utf-8")
    assert all(
        VOICE.encode() not in p.read_bytes() for p in ep.root.rglob("*") if p.is_file()
    )


def test_two_voices_no_guess(ep):
    """清单 4：同一个前缀有两个音色，不猜用哪个。"""
    ep.ali.voices = [VOICE, VOICE + "2"]
    ep.write(*LINES)
    assert "不猜" in ep.stops()[0] and nothing_sent(ep.ali)


def test_key_is_nowhere(ep):
    """清单 4：阿里把 key 和音色编号原样写进报错里，打印、日志、存下的文件里也都搜不到。"""
    bad = LINES[2]["text"]
    echo = (400, "InvalidParameter", f"Bearer {KEY} cannot use {VOICE}")
    ep.ali.answer = lambda n, text: echo if text == bad else None
    ep.write(*LINES)
    said, _ = ep.stops()
    assert "cannot use" in said, "报错的原话要留着"
    assert KEY not in ep.shown and VOICE not in ep.shown
    for p in ep.tmp.rglob("*"):
        if p.is_file():
            assert KEY.encode() not in p.read_bytes(), p
    assert any("cannot use" in r["message"] for r in ep.log())


def test_sample_goes_out_only_by_its_own_command(ep, qwen, capsys):
    """清单 4：传样本是单独一条命令，要写主人点头的原话；有了音色就不再传第二次。"""
    wav = ep.tmp / "me.wav"
    wav.write_bytes(b"RIFF-not-a-real-voice")
    ep.ali.voices = []
    argv = ["upload-sample", "--ref", str(wav), "--store", str(ep.store)]
    with pytest.raises(SystemExit):
        qwen.main(argv)
    with pytest.raises(SystemExit):
        qwen.main([*argv, "--said", " "])
    assert ep.ali.asked == []
    assert qwen.main([*argv, "--said", "可以传"]) == 0
    sent = [b for b in ep.ali.bodies(ENROLL) if b["action"] == "create_voice"]
    assert len(sent) == 1
    assert base64.b64decode(sent[0]["audio"].split(",")[1]) == wav.read_bytes()
    assert "可以传" in (ep.store / "qwenaudio-voices.json").read_text("utf-8")
    assert qwen.main([*argv, "--said", "再传"]) == 0
    assert sum(b["action"] == "create_voice" for b in ep.ali.bodies(ENROLL)) == 1
    got = capsys.readouterr()
    assert VOICE not in got.out + got.err


# ---------------- 清单 5：换引擎、换回去 ----------------


def test_older_vibe_tts_still_serves_the_others(ep):
    """清单 5：本机装着的 vibe-tts 还没有阿里的引擎：别的引擎照常能用，要用阿里的说清怎么办。"""
    old = ep.tmp / "old-vibe-tts"
    skip = shutil.ignore_patterns("*qwenaudio*", "tests", "__pycache__")
    shutil.copytree(VIBE_TTS, old, ignore=skip)

    def start(*more: str) -> subprocess.CompletedProcess:
        cmd = [sys.executable, tts.__file__, "--project", str(ep.root), *more]
        env = {**os.environ, "VIBE_TTS_HOME": str(old)}
        return subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=60)

    assert start("--list-styles").returncode == 0
    r = start("--engine", "qwenaudio", "--plan", "--expect-ref-sha1", SAMPLE)
    assert r.returncode == 2 and "VIBE_TTS_HOME" in r.stderr
    assert "Traceback" not in r.stderr


@pytest.mark.parametrize("stored", [True, False])
def test_switch_to_ali_and_back(ep, stored):
    """清单 5：没加 --allow-voice-switch 就停；换回去以后，以前本机配的一行都不用重配。"""
    from test_tts_sentence import service

    ref = ep.tmp / "me.wav"
    ref.write_bytes(b"RIFF-not-a-real-voice")
    ep.write(*LINES)
    with service() as (url, asked):
        local = [
            "--ref",
            str(ref),
            "--server",
            url,
            "--style",
            "story",
            "--unit",
            "sentence",
        ]
        # 当初没用版本库配的，换引擎之前也要先收进库
        ep.run(*local, *([] if stored else ["--no-store"]), engine="indextts")
        mine, n = ep.mp3s(), len(asked)
        assert n >= 4

        said, sent = ep.stops()
        assert "--allow-voice-switch" in said and sent == []
        assert ep.ali.asked == [] and ep.mp3s() == mine
        assert len(ep.sent("--allow-voice-switch")) == 4
        assert ep.mp3s() != mine

        said, _ = ep.stops(*local, engine="indextts")
        assert "--allow-voice-switch" in said
        ep.run(*local, "--allow-voice-switch", engine="indextts")
        assert len(asked) == n, "本机配过的又配了一遍"
        assert ep.mp3s() == mine
        # 阿里的逐字时间对不上本机的声音，sha 不一样，用的人认得出来
        assert ep.words("p0-01")["sha"] != (ep.audio / "p0-01.sha").read_text()
        assert ep.sent("--allow-voice-switch") == [], "再换到阿里，也直接用存着的"


# ---------------- 一条命令配完一集 ----------------


def own_voice_toml(root: Path, *more: str) -> None:
    rows = [
        "[episode]",
        f'slug = "{root.name}"',
        "[narration]",
        "target_minutes = [1, 2]",
    ]
    rows += ['langs = ["zh", "en"]', "[tts]", 'engine = "qwenaudio"', *more]
    (root / "pipeline.toml").write_text("\n".join(rows), encoding="utf-8")


def test_one_command_for_the_whole_episode(ep, monkeypatch):
    """清单 1：pipeline.py tts 一条命令配中英两版，该带的参数都带上，本机引擎才有的不带。"""
    import config
    import pipeline

    sample = [f'ref_sha1 = "{SAMPLE}"', 'style = "story"', 'unit = "sentence"']
    own_voice_toml(ep.root, *sample)
    missing = config.load(ep.root, required=True)[2]
    assert any("tts.ref" in x for x in missing), "没写样本要在开工前就说"
    own_voice_toml(
        ep.root, 'ref = "voices/me-bright.wav"', "duration_factor = 1.1", *sample
    )
    cfg, _, fails, _ = config.load(ep.root, required=True)
    assert fails == []

    ran: list[list[str]] = []
    (ep.tmp / ".vibe-video-root").touch()
    monkeypatch.setenv("VIBE_VIDEO_WORKSPACE", str(ep.tmp))
    monkeypatch.setattr(pipeline, "stale_inputs", lambda *_: [])
    monkeypatch.setattr(
        pipeline, "run", lambda cmd, cwd=None, env=None: ran.append(cmd) or 0
    )
    line = f"pipeline.py --project {ep.root} tts --lang all --final-voice"
    line += " --chars-cap 12000 --skip-pre-tts"
    monkeypatch.setattr(sys, "argv", line.split())
    with pytest.raises(SystemExit) as e:
        pipeline.main()
    assert not e.value.code
    assert [c[c.index("--narration-lang") + 1] for c in ran] == ["zh", "en"]
    for cmd in ran:
        text = " ".join(cmd)
        assert "--engine qwenaudio" in text and f"--expect-ref-sha1 {SAMPLE}" in text
        assert "--with numpy --with soundfile" in text and "--final-voice" in text
        assert "--chars-cap 12000" in text
        assert "--unit" not in cmd and "--duration-factor" not in cmd
    assert pipeline.cmd_all(ep.root, cfg) == 2, "一键链不该顺手花钱配音"


#: 爆款系列的说明，在同一个仓库的内容工作区里；技能单独拿出去用的时候没有它
GUIDE = next(
    (
        d / "data/videos/source/series.md"
        for d in Path(__file__).resolve().parents
        if (d / "data/videos/source/series.md").is_file()
    ),
    None,
)
ZH = """# 逐字稿：试一集

## P0 开头

- [p0-01] 第二集也用同一个声音。
- [p0-02] 照着说明换几行，就能配。

## P1 结尾

- [p1-01] 中文配完，接着配英文。
"""
EN = """# Script: a trial episode

## P0 Opening

- [p0-01] Episode two keeps the same voice.
- [p0-02] Change a few lines, and it just works.

## P1 Ending

- [p1-01] Chinese first, then English.
"""


def table(text: str, name: str) -> str:
    """toml 里的一整段，从 [name] 到下一段之前。"""
    found = re.search(rf"(?ms)^\[{re.escape(name)}\]\n.*?(?=^\[|\Z)", text)
    return found[0].rstrip() + "\n\n" if found else ""


@pytest.mark.skipif(GUIDE is None, reason="旁边没有内容工作区 data/videos/source")
def test_new_episode_by_the_series_guide(ep, monkeypatch):
    """清单 1：照 series.md 新建一集，换上它给的那几行，跑它给的那条命令，中英一次配完。

    没换之前跑，停下来的那句话两个引擎都写着，不把人只指到 indextts。"""
    import pipeline

    guide = GUIDE.read_text("utf-8").split("## Claude Code 爆款科普")[1]
    lines = re.search(r"(?ms)^```toml\n(\[tts\]\n.*?)^```", guide)
    line = re.search(r"pipeline\.py (--project \$P tts [^\"\n]+)", guide)
    if not (lines and line):
        pytest.fail(
            "没过：series.md 没写第 2 集起要往 pipeline.toml 里换哪几行、跑哪条命令"
        )
    how = re.search(r"`scaffold\.py <slug> ([^`]+)`", guide)[1].split()

    ws, series = ep.tmp / "ws", "claude-code-viral"
    skip = shutil.ignore_patterns("tests", "scripts", "node_modules", "__pycache__")
    home = GUIDE.parent / "series-assets" / series
    shutil.copytree(home, ws / "series-assets" / series, ignore=skip)
    (ws / ".vibe-video-root").touch()
    monkeypatch.setenv("VIBE_VIDEO_WORKSPACE", str(ws))
    tool = Path(pipeline.__file__).with_name("scaffold.py")
    cmd = [sys.executable, tool, "s02-trial", "--title", "试一集", *how]
    r = subprocess.run(cmd, cwd=ws, capture_output=True, text=True, timeout=LIMIT)
    assert r.returncode == 0, r.stdout + r.stderr
    root = ws / "episodes" / series / "s02-trial"
    (root / "script" / "narration.md").write_text(ZH, encoding="utf-8")
    (root / "script" / "narration.en.md").write_text(EN, encoding="utf-8")

    def here(cmd: list) -> list[str]:
        """uv run … 某脚本 → 就用这里的 python 跑，不联网装东西。"""
        at = next(k for k, x in enumerate(cmd) if str(x).endswith(".py"))
        return [sys.executable, *map(str, cmd[at:])]

    def run(cmd: list, cwd: Path | None = None, env: dict | None = None) -> int:
        cmd = here(cmd)
        if cmd[1].endswith("voice-onsets.py") and not shutil.which("ffmpeg"):
            return 0
        if cmd[1] != str(root / "scripts" / "tts.py"):
            return subprocess.run(cmd, cwd=cwd, env=env, timeout=LIMIT).returncode
        # 薄包装只补一个 --project；在这个进程里跑，请求才到得了假接口
        argv = ["tts.py", "--project", str(root), *cmd[2:]]
        monkeypatch.setattr(sys, "argv", argv)
        try:
            asyncio.run(asyncio.wait_for(tts.main(), LIMIT))
        except SystemExit as e:
            print(e.code)
            return 1
        return 0

    real = pipeline.run_capture
    monkeypatch.setattr(pipeline, "run", run)
    monkeypatch.setattr(pipeline, "run_capture", lambda c, cwd=None: real(here(c), cwd))

    def do(args: str) -> tuple[int, str]:
        argv = ["pipeline.py", *args.replace("$P", str(root)).split()]
        monkeypatch.setattr(sys, "argv", argv)
        with pytest.raises(SystemExit) as e:
            pipeline.main()
        return e.value.code or 0, ep.heard()

    # 别的几段照第一集抄，时长按本集填；[tts] 先留着脚手架给的
    toml = root / "pipeline.toml"
    made = toml.read_text("utf-8")
    first = (GUIDE.parent / "episodes" / series / "s01-agent-loop/pipeline.toml").read_text("utf-8")  # fmt: skip
    rest = "".join(table(first, x) for x in ("narration", "narration.en", "render"))
    rest = re.sub(r"(?m)^(chars|words)_per_min.*\n", "", rest)
    rest = re.sub(r"target_minutes = .*", "target_minutes = [0.01, 5.0]", rest)
    toml.write_text(table(made, "episode") + rest + table(made, "tts"), "utf-8")
    code, said = do("--project $P build")
    assert code == 0, said
    for lang in ("zh", "en"):
        approve_as_is(root, lang)
    code, said = do(line[1])
    why = said.split("error:")[-1]  # 前面是用法说明，那里什么引擎都列着
    assert code and "indextts" in why and "qwenaudio" in why, said
    assert ep.ali.asked == []

    toml.write_text(table(made, "episode") + rest + lines[1], "utf-8")
    code, said = do(line[1])
    assert code == 0, said
    assert len(ep.ali.said()) == 6
    audio = root / "video" / "public" / "audio"
    for where in (audio, audio / "en"):
        for sid in ("p0-01", "p0-02", "p1-01"):
            assert (where / f"{sid}.mp3").stat().st_size
            assert json.loads((where / f"{sid}.words.json").read_text("utf-8"))["words"]


def test_draft_gate_knows_the_voice(ep):
    """清单 5：音频是阿里配的，终渲那道门按本人的声音算，不当成草声放过去。"""
    import approvals

    ep.write(*LINES)
    ep.run()
    assert approvals._voice_of(ep.root, "zh", "edge") == "qwenaudio"
