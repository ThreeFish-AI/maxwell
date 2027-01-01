#!/usr/bin/env python3
"""qwen-audio-4-tts 引擎（阿里云百炼）：一行发一次请求，边念边收，带逐字时间。只用标准库。

- key 只从环境变量 DASHSCOPE_API_KEY 取；报错、日志、存下的文件里都没有它；
- 录音按「发出去的内容」的摘要存，认内容不认行号：qwen.<摘要>.wav，逐字时间在同名的 .json；
- 音色编号按样本指纹记在 <版本库>/qwenaudio-voices.json，不进仓库、不打印；
- 每次请求在 <版本库>/qwenaudio-log.jsonl 记一行，计费字符从这里加起来，到封顶就不发；
- 声音样本只有 upload-sample 这一条命令会发出去，配音的路上一概不发：
    python3 vibe_tts_engine_qwenaudio.py upload-sample --ref <样本.wav> --said '<主人点头的原话>'
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import os
import random
import re
import struct
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime
from http.client import HTTPException
from pathlib import Path
from xml.sax.saxutils import escape

from vibe_tts_audio import join_spoken, spoken_span, write_atomic
from vibe_tts_profiles import EMO_KEYS

MODEL = "qwen-audio-4-tts"
#: 学声音的方式，主人 2027-01-01 听过三版选的
MODE = "prosody"
RATE = 24000
#: 写死，不收别的地址：key、稿子和样本只发给它
BASE = "https://dashscope.aliyuncs.com"
KEY_ENV = "DASHSCOPE_API_KEY"
#: 两次起发至少隔几秒。文档写 180 次/分，实测一秒放行 3 个左右，再快就回 429
EVERY = 0.34
IN_FLIGHT = 8
#: 429、断网、5xx 隔开再试几次；第一次隔 BACKOFF 秒，后面每次翻倍
RETRY = 4
BACKOFF = 2.0
CHARS_CAP = 9000
YUAN_PER_10K = 1.4
INSTRUCTION_MAX = 100
VOICES, LOG = "qwenaudio-voices.json", "qwenaudio-log.jsonl"
#: 建音色时用的前缀：第一个样本用的是名字，以后的用指纹
PREFIXES = {"54b699cce97f": "mebright"}

MARK = re.compile(r"<([^<>|\n]+)\|([^<>|\n]+)>")
HAN = re.compile("[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\U00020000-\U0003ffff]")


class Stop(Exception):
    """整件事停下来：再发也没用，或者不该再发。"""


class Refused(Exception):
    """这一行配不成，别的行接着配。"""


# ---------------- 稿子 → 请求 ----------------


def to_ssml(raw: str) -> str:
    """`<字|读音>` 标记 → SSML，没有标记的原样返回。拼音个数和汉字对不上就抛 ValueError。"""
    if not MARK.search(raw):
        return raw
    quote = {'"': "&quot;", "'": "&apos;"}
    out, at = [], 0
    for m in MARK.finditer(raw):
        kind, ph = "cmu", m[2].replace(".", " ").split()
        if han := len(HAN.findall(m[1])):
            # 稿子里 j q x y 后面的 ü 写成 V，拼音里是 u
            kind, ph = "py", [re.sub(r"(?<=[jqxy])v", "u", p.lower()) for p in ph]
            if len(ph) != han:
                raise ValueError(f"标记 {m[0]} 有 {han} 个汉字、{len(ph)} 个拼音")
        if not ph:
            raise ValueError(f"标记 {m[0]} 没写读音")
        out += [
            escape(raw[at : m.start()], quote),
            f'<phoneme alphabet="{kind}" ph="{" ".join(ph)}">{escape(m[1], quote)}</phoneme>',
        ]
        at = m.end()
    return f"<speak>{''.join(out)}{escape(raw[at:], quote)}</speak>"


def billed(text: str) -> int:
    """计费字符：汉字算 2，别的算 1，读音标记不算。"""
    text = MARK.sub(r"\1", text)
    return len(text) + len(HAN.findall(text))


#: 情绪 → (当主调怎么说, 像什么样子, 掺进别的情绪里怎么说, 收尾)。说法照主人选中的那版试听
FEEL = {
    "happy": ("高兴", "像一下子松了口气", "带一点笑意", "不夸张"),
    "angry": ("火气", "像在跟朋友说一件憋屈的事", "夹一点火气", "不喊"),
    "sad": ("难过", "像在说一件可惜的事", "带一点惋惜", "不哭"),
    "afraid": ("担心", "像在提醒朋友当心", "带一点担心", "不慌"),
    "disgusted": ("嫌弃", "像碰到一件看不上的事", "带一点嫌弃", "不刻薄"),
    "melancholic": ("疲惫", "像在跟朋友吐槽一件烦事", "带一点疲惫", "不拖"),
    "surprised": ("惊讶", "真心好奇地发问", "带一点意外", "不夸张"),
    "calm": ("语气平静", "像在跟朋友把一件事讲明白", "", "平稳自然"),
}


def instruction(vec: list[float] | None, alpha: float) -> str:
    """情绪向量 → 给模型的一句话。规则写死，同样的向量和强度每次都是同一句；只说最重的两种。"""
    if not vec or sum(vec) <= 0:
        return ""
    order = sorted(range(len(vec)), key=lambda k: -vec[k])
    first, second = EMO_KEYS[order[0]], EMO_KEYS[order[1]]
    if vec[order[1]] < 0.15 * sum(vec):
        second = ""
    much = "稍稍带点" if alpha <= 0.2 else "明显带着" if alpha >= 0.5 else "略带"
    if {first, second} == {"surprised", "happy"}:
        return f"{much}惊喜，像在揭开谜底，语气轻快，不夸张。"
    lead, like = FEEL[first][:2]
    mix, end = FEEL[second][2:] if second else ("", "")
    said = (lead if first == "calm" else much + lead, mix, like, end)
    return "，".join(x for x in said if x) + "。"


def ask_digest(ref_sha1: str, text: str, told: str, take) -> str:
    """录音认的是这几样，行号不在里面。"""
    made = [MODEL, MODE, RATE, ref_sha1, text, told, take]
    return hashlib.sha1(json.dumps(made, ensure_ascii=False).encode()).hexdigest()


# ---------------- 录音和逐字时间 ----------------


def load_clip(home: Path, digest: str) -> dict | None:
    """→ {wav, words, note}。缺一个文件、摘要或长度对不上、读不出，都当没有。"""
    path = home / f"qwen.{digest[:12]}.wav"
    try:
        rec = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
        wav = path.read_bytes()
        if rec["digest"] != digest or rec["bytes"] != len(wav):
            return None
        return {"wav": wav, "words": rec["words"], "note": rec["note"]}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def save_clip(home: Path, digest: str, clip: dict) -> None:
    path = home / f"qwen.{digest[:12]}.wav"
    rec = {"digest": digest, "bytes": len(clip["wav"])}
    rec |= {"note": clip["note"], "words": clip["words"]}
    write_atomic(clip["wav"], path)
    # 后写：有它才算存完整
    body = json.dumps(rec, ensure_ascii=False).encode()
    write_atomic(body, path.with_suffix(".json"))


def finish(clip: dict, pause: float) -> tuple[bytes, list[dict]]:
    """录音 → (一行的 mp3, 对得上这个 mp3 的逐字时间)。掐掉头尾空白，念完接上这一行的停顿。"""
    import soundfile as sf

    pcm, sr = sf.read(io.BytesIO(clip["wav"]), dtype="float32")
    cut = spoken_span(pcm, sr)[0] / sr
    words = [
        {"text": w["text"]} | {k: round(max(0.0, w[k] - cut), 3) for k in ("begin", "end")}
        for w in clip["words"]
    ]  # fmt: skip
    return join_spoken([clip["wav"]], [pause]), words


def _fix_wav(data: bytes) -> bytes:
    """边念边收的 WAV，头里写的长度是假的：声音取到末尾，长度重写。"""
    if data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise ValueError("收到的不是 WAV")
    at, head = 12, b""
    while at + 8 <= len(data):
        name, size = data[at : at + 4], struct.unpack("<I", data[at + 4 : at + 8])[0]
        if name == b"fmt ":
            head = data[at + 8 : at + 24]
            if len(head) < 16 or struct.unpack("<H", head[14:16])[0] != 16:
                raise ValueError("收到的 WAV 不是 16 位")
        if name == b"data" and head:
            pcm = data[at + 8 :]
            pcm = pcm[: len(pcm) // 2 * 2]
            if not pcm:
                raise ValueError("收到的 WAV 里没有声音")
            return (
                b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVEfmt "
                + struct.pack("<I", 16) + head + b"data" + struct.pack("<I", len(pcm)) + pcm
            )  # fmt: skip
        at += 8 + size + size % 2
    raise ValueError("收到的 WAV 里没有声音")


PIECE = re.compile(r"\[[^\[\]]+\]")


def merge_words(got: list[dict], raw: str) -> tuple[list[dict], str]:
    """接口的逐字时间 → (稿子里的一个个字词，秒为单位, 时间靠不住的原因，靠得住就是空的)。

    注音的字，接口按音素一段一段给（「，[h]」「[áng]」），这里按每处该有几段并回原来的字。
    """
    marks, end = [], None
    for m in MARK.finditer(raw):
        size = len(m[2].replace(".", " ").split()) * (2 if HAN.search(m[1]) else 1)
        # 两处标记之间只隔空格的，接口不给这个空格，补在后一个字前面
        gap = raw[end : m.start()] if end is not None else ""
        marks.append((("" if gap.strip() else gap) + m[1], size))
        end = m.end()
    out: list[dict] = []
    k, left = -1, 0
    for w in got:
        text, t0, t1 = w["text"], w["begin_time"] / 1000, w["end_time"] / 1000
        found = PIECE.findall(text)
        if not found:
            out.append({"text": text, "begin": t0, "end": t1})
            continue
        head, tail = text[: text.index("[")], text[text.rindex("]") + 1 :]
        for _ in found:
            if not left:
                k += 1
                if k == len(marks):
                    break
                left = marks[k][1]
                out.append({"text": head + marks[k][0], "begin": t0, "end": t1})
                head = ""
            out[-1]["end"] = t1
            left -= 1
        out[-1]["text"] += tail
    if left or k != len(marks) - 1:
        plain = [(w["text"], w["begin_time"] / 1000, w["end_time"] / 1000) for w in got]
        said = [{"text": t, "begin": a, "end": b} for t, a, b in plain]
        return said, "注音的字没能并回稿子里的字，时间靠不住"
    if MARK.match(raw.lstrip("“‘「『（(《【 ")):
        return out, "这一行开头就是注音字，接口给的是平均分的时间，靠不住"
    took = [w["end_time"] - w["begin_time"] for w in got]
    if len(took) > 4 and max(took) - min(took) <= 2:
        return out, "接口给的是平均分的时间，靠不住"
    return out, ""


# ---------------- 发请求 ----------------


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_a, **_k):  # 跟着跳转会把 key 带到别处去
        return None


_NET = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)


def _key() -> str:
    key = os.environ.get(KEY_ENV, "").strip()
    if not key:
        raise Stop(
            f"环境变量 {KEY_ENV} 是空的，一个请求都没发。"
            "key 设在 ~/.zshrc 里的，整条命令这样起才读得到：zsh -ic '<命令>'"
        )
    if key.startswith("sk-sp-"):
        raise Stop(
            "这把 key 是套餐专用的（sk-sp- 开头），输入输出会被拿去改进服务，"
            "一个请求都没发。换成按量付费的 key（sk- 开头）再跑"
        )
    if not re.fullmatch(r"[\x21-\x7e]+", key):
        raise Stop("key 里有空格或看不见的字符，一个请求都没发，重新设一遍")
    return key


def used(store: Path) -> int:
    """这台机器上累计用掉的计费字符。"""
    try:
        rows = (store / LOG).read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return 0
    total = 0
    for row in rows:
        try:
            total += int(json.loads(row).get("chars") or 0)
        except (ValueError, AttributeError):  # 写到一半断电的那一行
            continue
    return total


def _error(e: urllib.error.HTTPError) -> tuple[str, str]:
    """→ (错误码, message)。边念边收时报错也可能是一条 data:，两种都认。"""
    try:
        text = e.read().decode("utf-8", "replace")
    except (OSError, HTTPException):
        return "", "报错的正文没收全"
    found = re.search(r"(?m)^data:\s*(\{.*\})\s*$", text)
    try:
        d = json.loads(found[1] if found else text)
        return str(d.get("code") or ""), str(d.get("message") or "")
    except (ValueError, AttributeError):
        return "", text[:300]


def _events(stream):
    """SSE → 一个个 (事件名, 状态码, data)。报错的事件带一行 :HTTP_STATUS/429 这样的注释。"""
    data, kind, status = [], "", None
    for raw in stream:
        line = raw.decode("utf-8").rstrip("\r\n")
        if not line:
            if data:
                yield kind, status, json.loads("\n".join(data))
            data, kind, status = [], "", None
        elif line.startswith("data:"):
            data.append(line[5:].lstrip())
        elif line.startswith("event:"):
            kind = line[6:].strip()
        elif line.startswith(":HTTP_STATUS/"):
            status = int(line[13:])
    if data:
        yield kind, status, json.loads("\n".join(data))


class Client:
    """发请求的那一头：排队起发、退避、记账、该停就停。一次配音用一个，可以多线程一起用。"""

    def __init__(self, store: Path, cap: int = CHARS_CAP):
        self._key = _key()
        self.store, self.cap = store, cap
        self.voice = ""
        self.why = ""  # 停下来的原因，有了就不再发
        self._lock = threading.Lock()
        self._next = 0.0
        self._spent, self._held = used(store), 0

    def _hide(self, text: object) -> str:
        text = str(text).replace(self._key, "***")
        return text.replace(self.voice, "<音色>") if self.voice else text

    def _stop(self, why: str) -> None:
        with self._lock:
            self.why = self.why or self._hide(why)
        raise Stop(self.why)

    def _turn(self) -> None:
        """排队：两次起发至少隔 EVERY 秒。"""
        with self._lock:
            at = max(time.monotonic(), self._next)
            self._next = at + EVERY
        time.sleep(max(0.0, at - time.monotonic()))
        if self.why:
            raise Stop(self.why)

    def _log(self, row: dict) -> None:
        now = datetime.now().astimezone().isoformat(timespec="seconds")
        line = self._hide(json.dumps({"t": now, **row}, ensure_ascii=False))
        with self._lock:
            self._spent += row.get("chars") or 0
            self.store.mkdir(parents=True, exist_ok=True)
            with (self.store / LOG).open("a", encoding="utf-8") as f:
                f.write(line + "\n")

    def _post(self, path: str, body: dict, sse: bool = False):
        req = urllib.request.Request(
            f"{BASE}/api/v1/services/audio/tts/{path}",
            data=json.dumps(body, ensure_ascii=False).encode(),
            method="POST",
            headers={"Content-Type": "application/json", "User-Agent": "python-urllib"},
        )
        req.add_unredirected_header("Authorization", f"Bearer {self._key}")
        if sse:
            req.add_header("X-DashScope-SSE", "enable")
        return _NET.open(req, timeout=30)

    def _tries(self, who: str, once) -> dict:
        """429、断网、5xx 隔开再试；额度、鉴权的错马上全停；别的错只算这一行配不成。"""
        row: dict = {}
        for k in range(RETRY + 1):
            self._turn()
            row = {"http": None, "code": "", "message": "", "ok": False}
            began = time.monotonic()
            try:
                once(row)
            except urllib.error.HTTPError as e:
                row["http"] = e.code
                row["code"], row["message"] = _error(e)
            except (OSError, HTTPException, ValueError, KeyError) as e:
                row["ok"], row["message"] = False, f"{type(e).__name__}: {e}"
            row["sec"] = round(time.monotonic() - began, 2)
            keep = {a: b for a, b in row.items() if a not in ("output", "clip")}
            self._log({"id": who, "try": k + 1, **keep})
            if row["ok"]:
                return row
            self._judge(row)
            http = row["http"]
            broke = http == 200 and not row["code"]  # 念到一半断了
            if not (broke or http in (None, 429) or http >= 500):
                break
            if k < RETRY:
                wait = BACKOFF * 2**k * (1 + random.random() / 4)
                if http == 429:  # 限流是一起被限的，大家一起等
                    with self._lock:
                        self._next = max(self._next, time.monotonic() + wait)
                else:
                    time.sleep(wait)
        said = self._hide(f"HTTP {row['http']} {row['code']}：{row['message']}")
        if row["http"] == 429:
            self._stop(
                f"一直被限流，隔开试了 {RETRY} 次还是不行（{said}）。过几分钟重跑"
            )
        if row["http"] is None:
            self._stop(
                f"连不上阿里，试了 {RETRY + 1} 次（{row['message']}）。网好了重跑"
            )
        raise Refused(said)

    def _judge(self, row: dict) -> None:
        code, msg = row["code"], row["message"]
        if "FreeTierOnly" in code or "free tier" in msg.lower():
            self._stop(
                f"免费额度用完了（{code}）。要接着配先问主人：在百炼控制台关掉这个模型的"
                f"「免费额度用完即停」，以后按量付费，{YUAN_PER_10K} 元/万字符；"
                "不付费就把 pipeline.toml 的 engine 改回原来的，加 --allow-voice-switch"
            )
        if row["http"] in (401, 403) or "Arrearage" in code:
            self._stop(
                f"阿里不让用：HTTP {row['http']} {code}：{msg}。"
                "多半是 key 不对、欠费或没开通，再试也一样"
            )

    # ---- 音色 ----

    def _enroll(self, action: str, **args) -> dict:
        def once(row: dict) -> None:
            body = {"model": "voice-enrollment", "input": {"action": action, **args}}
            with self._post("customization", body) as r:
                row |= {"http": r.status, "output": json.load(r)["output"], "ok": True}

        return self._tries(action, once)["output"]

    def find_voice(self, ref_sha1: str) -> bool:
        """这个样本的音色：先看本机记着的，没有就按前缀查一次。找到了记下来。"""
        book = self.store / VOICES
        try:
            rec = json.loads(book.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            rec = {}
        if voice := rec.get(f"{ref_sha1}|{MODEL}", {}).get("voice_id"):
            self.voice = voice
            return True
        found = self._enroll(
            "list_voice", prefix=prefix_of(ref_sha1), page_size=100, page_index=0
        )
        ready = [
            v["voice_id"]
            for v in found.get("voice_list") or []
            if v.get("target_model") == MODEL and v.get("status") == "OK"
        ]
        if len(ready) > 1:
            raise Stop(
                f"这个样本在阿里有 {len(ready)} 个音色，不猜用哪个，去控制台留一个"
            )
        if ready:
            self.remember(ref_sha1, ready[0])
        return bool(ready)

    def remember(self, ref_sha1: str, voice_id: str, said: str = "") -> None:
        book = self.store / VOICES
        try:
            rec = json.loads(book.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            rec = {}
        day = datetime.now().astimezone().date().isoformat()
        rec[f"{ref_sha1}|{MODEL}"] = {"voice_id": voice_id, "date": day, "said": said}
        write_atomic(json.dumps(rec, ensure_ascii=False, indent=1).encode(), book)
        os.chmod(book, 0o600)
        self.voice = voice_id

    def create_voice(self, sample: bytes, said: str) -> None:
        """把样本发出去建音色。断网时不知道建没建成，重发可能建出两个，所以只发一次。"""
        sha = hashlib.sha1(sample).hexdigest()[:12]
        body = {
            "action": "create_voice",
            "target_model": MODEL,
            "prefix": prefix_of(sha),
        }
        body["audio"] = f"data:audio/wav;base64,{base64.b64encode(sample).decode()}"
        try:
            with self._post(
                "customization", {"model": "voice-enrollment", "input": body}
            ) as r:
                voice = self.voice = json.load(r)["output"]["voice_id"]  # 报错里抹掉它
        except urllib.error.HTTPError as e:
            code, msg = _error(e)
            raise Stop(self._hide(f"音色没建成：HTTP {e.code} {code}：{msg}")) from None
        except (OSError, HTTPException, ValueError, KeyError) as e:
            raise Stop(
                f"不知道建没建成（{type(e).__name__}）。先别重传，"
                "过几分钟照常配音，它会按前缀去查"
            ) from None
        for _ in range(120):
            state = self._enroll("query_voice", voice_id=voice).get("status")
            if state == "OK":
                return self.remember(sha, voice, said)
            if state != "DEPLOYING":
                raise Stop(f"音色审核没过，状态 {state}")
            time.sleep(BACKOFF * 2)
        raise Stop("音色还在审核，过几分钟照常配音，它会按前缀去查")

    # ---- 配一行 ----

    def speak(self, sid: str, raw: str, told: str, take: int) -> dict:
        """配一行 → {wav, words, note}。raw 是带 `<字|读音>` 标记的原文。"""
        text, want = to_ssml(raw), billed(raw)
        ask = {"text": text, "voice": self.voice, "format": "wav", "sample_rate": RATE}
        ask |= {"speech_mode": MODE, "word_timestamp_enabled": True}
        if text != raw:
            ask["enable_ssml"] = True
        if told:
            ask["instruction"] = told
        if take:  # 换一条：相同的 seed 只保证相近，录音以存下的为准
            ask["seed"] = take % 65536

        def once(row: dict) -> None:
            with self._lock:
                full = self._spent + self._held + want > self.cap
                self._held += 0 if full else want
            if full:
                self._stop(over_cap(self._spent, want, self.cap))
            sound, words, usage = bytearray(), {}, {}
            try:
                body = {"model": MODEL, "input": ask}
                with self._post("SpeechSynthesizer", body, sse=True) as r:
                    row["http"] = r.status
                    for kind, status, d in _events(r):
                        if kind == "error" or (d.get("code") and "output" not in d):
                            slow = str(d.get("code")).startswith("Throttling")
                            row["http"] = status or (429 if slow else 200)
                            row["code"] = str(d.get("code") or "")
                            row["message"] = str(d.get("message") or "")
                            return
                        out = d.get("output") or {}
                        usage = d.get("usage") or usage  # 是累计值，留最后一个
                        sound += base64.b64decode(
                            (out.get("audio") or {}).get("data") or ""
                        )
                        said = out.get("sentence") or {}
                        for w in (
                            said.get("words") or []
                        ):  # 同一个字会再来一遍，以最后那次为准
                            at = w.get("begin_index", len(words))
                            words[said.get("index", 0), at] = w
                        if out.get("finish_reason") == "stop":
                            row["ok"] = True
                            break
                if not row["ok"]:
                    row["message"] = "念到一半断了"
                    return
                # 声音收全了就是花过钱了，下面这些读不懂也不重发
                try:
                    wav = _fix_wav(bytes(sound))
                except (ValueError, struct.error) as e:
                    row |= {"ok": False, "code": "BadAudio", "message": str(e)}
                    return
                try:
                    got = merge_words([w for _, w in sorted(words.items())], raw)
                except (LookupError, TypeError, ValueError):
                    got = [], "逐字时间的格式跟以前不一样，没读出来"
                row["clip"] = {"wav": wav, "words": got[0], "note": got[1]}
            finally:
                row["chars"] = usage.get("characters")
                if row["chars"] is None and (sound or row["ok"] or row["http"] == 200 and not row["code"]):  # fmt: skip
                    row["chars"], row["guess"] = want, True  # 不知道收没收钱，按收了算
                with self._lock:
                    self._held -= want

        return self._tries(sid, once)["clip"]


def prefix_of(ref_sha1: str) -> str:
    return PREFIXES.get(ref_sha1, f"v{ref_sha1[:8]}")


def over_cap(spent: int, want: int, cap: int) -> str:
    return (
        f"计费字符已经用了 {spent}，再发 {want} 就过封顶 {cap} 了，没发。"
        f"先问主人，点了头加 --chars-cap {spent + want}"
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="qwen-audio-4-tts：把声音样本传给阿里建音色"
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    up = sub.add_parser(
        "upload-sample", help="样本会离开这台机器。每传一次都要主人点头"
    )
    up.add_argument("--ref", required=True, type=Path, help="声音样本 wav")
    up.add_argument("--said", required=True, help="主人点头的原话，记在本机")
    up.add_argument(
        "--store",
        type=Path,
        default=os.environ.get("VIBE_VIDEO_TTS_STORE")
        or "~/Library/Application Support/vibe-video/tts-store",
        help="版本库目录，音色编号记在这里",
    )
    args = ap.parse_args(argv)
    if not args.said.strip():
        ap.error("--said 要写主人点头的原话")
    try:
        sample = args.ref.expanduser().read_bytes()
        client = Client(Path(args.store).expanduser())
        if client.find_voice(hashlib.sha1(sample).hexdigest()[:12]):
            print("这个样本的音色已经有了，没有再传。直接配音就行")
            return 0
        client.create_voice(sample, args.said.strip())
    except (Stop, Refused, OSError) as e:
        print(f"❌ {e}", file=sys.stderr)
        return 1
    print(f"音色建好了，编号记在 {client.store / VOICES}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
