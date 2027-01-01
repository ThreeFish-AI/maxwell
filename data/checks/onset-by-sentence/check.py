#!/usr/bin/env python3
"""验收：一行里有几句话时，画面上的词跟着真开口的时刻出来（onset-by-sentence）。

    python3 check.py <工作区根目录> [--audio <第一集的录音目录>] [--only 2,3]

十一条，一条一行打「过」或「没过：看到了什么」，有一条没过退出 1。只认被测代码的两头：`script/voice-onsets.py` 量，
`look/clock.ts` 的 `makeClock(...).word` 给帧号；中间那张表怎么存不管。

做法：每条搭一集临时的（第一集的 src 打底，盖上被测那棵树的共用件，跟 `look.py sync` 做的一样），录音放进去，量，问落点。
被测的树、录音目录都只读，临时的那几集跑完就删。第 1 条的真值在 truth.json：带逐词时间的转写加波形量的，跟被测程序无关，标「核过」的是看着声谱图定的。
第 11 条的在 pauses.json：停顿是自己量的静音，停完念的是哪个词拿转写的词边界定。
第 2 到 8 条和第 10 条的录音是现造的纯音，一句一个音高，长短写死在这里，所以每句几秒开口是准的；第 4 条另从第一集的真录音里剪几段。

要 node 22.15 以上。ffmpeg 用 PATH 上的，没有就用录音那一集 node_modules 里 Remotion 自带的。不联网，不装东西，不用显卡。
"""

from __future__ import annotations

import argparse
import array
import datetime
import functools
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import wave
import zlib
from concurrent.futures import ThreadPoolExecutor
from operator import mul
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SERIES = "claude-code-viral"
SOURCE = Path("data/videos/source")
S01 = SOURCE / "episodes" / SERIES / "s01-agent-loop"
KIT = SOURCE / "series-assets" / SERIES / "skeleton"
PLAIN = Path("skills/arsenal/vibe-video/assets/video-skeleton/video/src")
AUDIO = Path.home() / "orca/workspaces/maxwell/s01-own-voice" / S01 / "video/public/audio"
#: 第 9 条跟谁比：落点那条分支就是从这个提交切的，钉死，那条分支再往前走也不变
BRANCH, BASE = "origin/s01-own-voice-en", "e427c1a6"
#: 第二集的中文录音，只读；它还会重配，哪条跟 pauses.json 里的指纹对不上就跳过哪条
S02 = Path.home() / "orca/workspaces/maxwell/viral-s02" / SOURCE / "episodes" / SERIES / "s02-tool-use/video/public/audio"
LANGS = ("zh", "en")
FPS, SR = 30, 22050
#: 「逐帧一样」容多少帧：表里的秒数只留三位小数，换一种存法会差零点零几帧
SAME = 0.1
#: 一句的录音修到开口前 30 毫秒、收声后 60 毫秒再拼（vibe-tts 的 join_spoken）
HEAD, TAIL = 0.03, 0.06
#: 句中静多久算停顿（秒）。第一集一句的行里，停顿最短 0.25；塞音闭着嘴那一下最长 0.08
PAUSE = 0.1
#: 差几秒算错。开口那个词的时刻是准的（声音从那里起）；句子中间的词只能按字数摊，标点算不算时间说法不一，放宽一倍
STARTS, INSIDE = 0.1, 0.2


class Miss(Exception):
    """这一条没过，话就是看到了什么。"""


# ── 改之前的算法，冻在这里当对照（提交 625a8b61 的 voice-onsets.py 和 clock.ts） ─────────────


def old_row(mp3: Path, ffmpeg: list[str]) -> tuple[float, float]:
    """→ (起句静音, 发声秒)。"""
    cmd = [*ffmpeg, "-hide_banner", "-i", str(mp3), "-af", "silencedetect=noise=-38dB:d=0.06", "-f", "null", "-"]
    log = subprocess.run(cmd, check=True, capture_output=True, text=True).stderr
    m = re.findall(r"time=(\d+):(\d+):([\d.]+)", log)
    dur = int(m[-1][0]) * 3600 + int(m[-1][1]) * 60 + float(m[-1][2])
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    lead = ends[0] if starts and ends and starts[0] < 0.02 else 0.0
    tail = dur - starts[-1] if starts and (len(ends) < len(starts) or ends[-1] >= dur - 0.01) else 0.0
    dur, lead, tail = round(dur, 3), round(lead, 3), round(tail, 3)
    return float(f"{lead:.3f}"), float(f"{dur - lead - tail:.3f}")


def old_word(row: tuple[float, float], text: str, word: str) -> float:
    """→ 从这一行开头算起第几秒。"""
    return row[0] + text.index(word) / len(text) * row[1]


# ── 问落点：node 里照 Film.tsx 的样子搭时钟，叫 word ─────────────────────────────

ASK = r"""
import {registerHooks, stripTypeScriptTypes, createRequire} from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
const {video, asks} = JSON.parse(fs.readFileSync(0, 'utf8'));
const tsx = (src) => {
  const pnpm = path.join(video, 'node_modules/.pnpm');
  const home = fs.readdirSync(pnpm).find((x) => x.startsWith('esbuild@'));
  return createRequire(path.join(pnpm, home, 'node_modules/x.js'))('esbuild').transformSync(src, {loader: 'tsx', jsx: 'automatic'}).code;
};
registerHooks({
  resolve(spec, ctx, next) {
    if (spec.startsWith('file:') || (spec.startsWith('.') && ctx.parentURL?.startsWith('file:'))) {
      const base = fileURLToPath(new URL(spec, ctx.parentURL));
      const hit = ['', '.ts', '.tsx', '.json', '/index.ts', '/index.tsx'].map((x) => base + x).find((x) => fs.existsSync(x) && fs.statSync(x).isFile());
      if (hit) return {url: pathToFileURL(hit).href, shortCircuit: true};
    }
    return next(spec, ctx);
  },
  load(url, ctx, next) {
    const m = url.startsWith('file:') && !url.includes('/node_modules/') && url.match(/\.(tsx?|json)$/);
    if (!m) return next(url, ctx);
    const src = fs.readFileSync(fileURLToPath(url), 'utf8');
    const source = m[1] === 'json' ? `export default ${src}` : m[1] === 'tsx' ? tsx(src) : stripTypeScriptTypes(src, {mode: 'transform'});
    return {format: 'module', shortCircuit: true, source};
  },
});
const src = (x) => pathToFileURL(path.join(video, 'src', x)).href;
const {makeClock} = await import(src('look/clock.ts'));
const {computeTimeline, FPS} = await import(src('timing.ts'));
const out = {};
for (const [lang, list] of Object.entries(asks)) {
  const home = path.join(video, 'public/audio', lang === 'zh' ? '' : lang);
  const {timed, totalDurationInFrames} = computeTimeline(JSON.parse(fs.readFileSync(path.join(home, 'manifest.json'), 'utf8')));
  const clock = makeClock(timed, totalDurationInFrames, lang);
  out[lang] = list.map(([id, zh, en]) => {
    try {
      const at = (clock.word(id, zh, en) - timed.find((x) => x.id === id).from) / FPS;
      return Number.isFinite(at) ? at : `word 给的不是数：${at}`;
    } catch (e) {
      return String(e?.message ?? e).split('\n')[0];
    }
  });
}
console.log('\n@@' + JSON.stringify(out));
"""


# ── 临时的一集 ────────────────────────────────────────────────────────


class Bench:
    """被测的树、工具、临时目录。"""

    def __init__(self, root: Path, audio: Path, tmp: Path):
        self.root, self.audio, self.tmp = root, audio, tmp
        self.ws = tmp / "ws"
        self.modules = self.find_modules()
        #: 第一集每条录音的指纹，和改之前的脚本量出来的 [起句静音, 发声秒]
        self.takes = json.loads((HERE / "recordings.json").read_text(encoding="utf-8"))
        self._mirror()

    def find_modules(self) -> Path | None:
        """录音那一集的 node_modules；没有就找旁边工作区里同系列的。里面有 ffmpeg 和 esbuild。"""
        own = [self.audio.parents[1] / "node_modules", self.root / S01 / "video/node_modules"]
        near = self.root.parent.glob(f"*/{SOURCE}/episodes/{SERIES}/*/video/node_modules")
        return next((p for p in [*own, *near] if (p / ".pnpm").is_dir()), None)

    def _mirror(self) -> None:
        """照着工作区搭个架子，别的都是链接，只有 episodes/ 是真目录：被测脚本往上找 skills/ 也找得到。"""
        def link(src: Path, dst: Path, skip: set[str]) -> None:
            dst.mkdir(parents=True, exist_ok=True)
            for p in src.iterdir():
                if p.name not in skip and not (dst / p.name).exists():
                    (dst / p.name).symlink_to(p)

        link(self.root, self.ws, {".git", "data"})
        link(self.root / "data", self.ws / "data", {"videos"})
        link(self.root / "data/videos", self.ws / "data/videos", {"source"})
        link(self.root / SOURCE, self.ws / SOURCE, {"episodes"})
        # 共用件只拷一份，各集链过来：一集几十个文件，逐个拷要好几秒
        self.look = self.tmp / "look"
        shutil.copytree(self.root / KIT / "video/src/look", self.look)

    @functools.cached_property
    def ffmpeg(self) -> list[str]:
        if exe := shutil.which("ffmpeg"):
            return [exe]
        own = self.modules and next(self.modules.glob(".pnpm/@remotion+compositor-*/node_modules/@remotion/compositor-*/ffmpeg"), None)
        if not own:
            raise Miss("这台机器上找不到 ffmpeg：PATH 上没有，录音那一集的 node_modules 里也没有，量不了")
        return ["env", *(f"{x}_LIBRARY_PATH={own.parent}" for x in ("DYLD", "LD")), str(own)]


class Ep:
    """临时的一集：第一集的 src 打底，盖上被测那棵树的共用件。"""

    def __init__(self, b: Bench, name: str, toml: str | None = None):
        self.b = b
        self.root = b.ws / SOURCE / "episodes" / SERIES / name
        self.video = self.root / "video"
        self.table = self.video / "src/design/voice.ts"
        kit, src = b.root / KIT, self.video / "src"
        (src / "design").mkdir(parents=True)
        (src / "look").symlink_to(b.look)
        for name in ("timing.ts", "types.ts", "i18n.tsx", "timing.json"):
            plain = b.root / PLAIN / name
            shutil.copyfile(plain if plain.is_file() else b.root / S01 / "video/src" / name, src / name)
        for p in kit.rglob("*"):  # 布景用不上，锁着依赖版本的那几份也用不上
            rel = p.relative_to(kit)
            if p.is_file() and not rel.is_relative_to("video/src/look") and not {"node_modules", "__pycache__", "scenes"} & set(rel.parts) and p.suffix in (".ts", ".tsx", ".py", ".json", ".toml"):
                (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(p, self.root / rel)
        if b.modules:
            (self.video / "node_modules").symlink_to(b.modules)
        (self.root / "script").mkdir(exist_ok=True)
        if toml is None:  # 第一集：稿子和参数也照搬
            shutil.copytree(b.root / S01 / "script", self.root / "script", dirs_exist_ok=True, ignore=lambda d, xs: [x for x in xs if x == "voice-onsets.py" or x == "review"])
            shutil.copyfile(b.root / S01 / "pipeline.toml", self.root / "pipeline.toml")
        else:
            (self.root / "pipeline.toml").write_text(toml, encoding="utf-8")
        self.rows: dict[str, dict[str, Line]] = {x: {} for x in LANGS}
        self.old: dict[str, dict[str, tuple[float, float]]] = {x: {} for x in LANGS}

    def home(self, lang: str) -> Path:
        return self.video / "public/audio" / ("" if lang == "zh" else lang)

    def dub(self, lang: str, *lines: "Line") -> None:
        """换上这种语言的稿子和录音，编号按顺序排。"""
        home = self.home(lang)
        home.mkdir(parents=True, exist_ok=True)
        for p in home.glob("*.mp3"):
            p.unlink()
        self.rows[lang] = {f"p0-{n:02d}": x for n, x in enumerate(lines, 1)}
        said = [{"id": i, "scene": "P0", "text": x.text, "blockStart": True} for i, x in self.rows[lang].items()]
        tail = "" if lang == "zh" else f".{lang}"
        (self.root / f"script/narration{tail}.json").write_text(json.dumps(said, ensure_ascii=False, indent=1), encoding="utf-8")
        md = "# 探针\n\n## P0 探针\n\n" + "".join(f"- [{x['id']}] {x['text']}\n" for x in said)
        (self.root / f"script/narration{tail}.md").write_text(md, encoding="utf-8")
        mp3 = [home / f"{i}.mp3" for i in self.rows[lang]]
        wav = [self.b.tmp / f"{self.root.name}-{lang}-{p.stem}.wav" for p in mp3]
        for x, p in zip(lines, wav):
            x.record(p)
        inputs = [a for p in wav for a in ("-i", str(p))]
        outputs = [a for k, p in enumerate(mp3) for a in ("-map", str(k), "-c:a", "libmp3lame", "-q:a", "0", str(p))]
        subprocess.run([*self.b.ffmpeg, "-hide_banner", "-loglevel", "error", "-y", *inputs, *outputs], check=True, capture_output=True)
        self.old[lang] = {}
        made = [{**x, "durationSec": round(self.rows[lang][x["id"]].secs, 3)} for x in said]
        (home / "manifest.json").write_text(json.dumps(made, ensure_ascii=False, indent=1), encoding="utf-8")

    def measure(self, *langs: str) -> tuple[int, str]:
        """跑被测的 voice-onsets.py → (退出码, 它最后说的那句话)。"""
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        run = subprocess.run([sys.executable, "script/voice-onsets.py", *langs], cwd=self.root, env=env, capture_output=True, text=True, errors="replace", timeout=300)
        said = (run.stderr.strip() or run.stdout.strip()).splitlines()
        return run.returncode, said[-1][:200] if said else "什么都没说"

    def must(self, *langs: str) -> "Ep":
        rc, said = self.measure(*langs)
        if rc:
            raise Miss(f"voice-onsets.py {' '.join(langs)} 报错退出 {rc}：{said}")
        return self

    def ask(self, asks: dict[str, list]) -> dict[str, list]:
        """{语言: [(行, 中文词, 英文词)]} → {语言: [从这一行开头算起第几秒，或者报错的话]}。"""
        run = subprocess.run(["node", "--no-warnings", "--input-type=module", "-e", ASK], input=json.dumps({"video": str(self.video), "asks": asks}), capture_output=True, text=True, timeout=120)
        hit = re.search(r"^@@(.+)$", run.stdout, re.M)
        if not hit:
            why = [x for x in run.stderr.splitlines() if re.match(r"\s*(\w*Error|.*不)", x)] or run.stderr.strip().splitlines()[-1:] or ["什么都没说"]
            raise Miss(f"makeClock 调不动：{why[0].strip()[:200]}")
        return json.loads(hit[1])

    def where(self, lang: str, pairs: list[tuple[str, str]]) -> list[float]:
        """一种语言里的 (行, 词) → 秒；有一处给不出来就算没过。"""
        got = self.ask({lang: [(i, w, w) for i, w in pairs]})[lang]
        for (i, w), x in zip(pairs, got):
            if isinstance(x, str):
                raise Miss(f"{lang} {i}「{w}」给不出落点：{x}")
        return got

    def drift(self, lang: str, pairs: list[tuple[str, str]]) -> list[tuple[float, str]]:
        """跟改之前的算法差几帧。"""
        rows = self.rows[lang]
        old = self.old[lang]
        with ThreadPoolExecutor(4) as pool:  # 要比的时候才量，量过的不再量
            todo = [i for i in dict.fromkeys(i for i, _ in pairs) if i not in old]
            old.update(zip(todo, pool.map(lambda i: old_row(self.home(lang) / f"{i}.mp3", self.b.ffmpeg), todo)))
        was = [old_word(old[i], rows[i].text, w) for i, w in pairs]
        return [(abs(a - b) * FPS, f"{lang}「{rows[i].text}」里的「{w}」") for a, b, (i, w) in zip(self.where(lang, pairs), was, pairs)]

    def files(self) -> dict[str, bytes]:
        """这一集里除了录音和 node_modules，每个文件的字节。"""
        out = {}
        for d, subs, names in os.walk(self.root):
            subs[:] = [x for x in subs if x != "node_modules" and not (Path(d).name == "public" and x == "audio")]
            out |= {str((Path(d) / n).relative_to(self.root)): (Path(d) / n).read_bytes() for n in names}
        return out


class Line:
    """一行口播：几句话，每句一段纯音，中间真的没声音。

    bits 里 (字, 秒) 是出声的一段，数是停几秒。中文直接接，英文两段之间加空格。
    """

    def __init__(self, lang: str, *bits):
        self.lang, self.text, self.spans, self.sound = lang, "", [], []
        at = HEAD
        for bit in bits:
            if isinstance(bit, tuple):
                words, secs = bit
                self.text += " " if lang == "en" and self.text else ""
                self.spans.append((len(self.text), words, at, secs))
                self.text += words
                self.sound.append((at, secs))
                at += secs
            else:
                at += bit
        self.secs = at + TAIL + 0.15

    def truth(self, word: str) -> tuple[float, float, float, float]:
        """→ (这个词最早该在第几秒, 最晚第几秒, 它那句几秒开口, 几秒收声)。

        开口收声是准的；句子里头的词只能按字数摊，一个英文字母、一个标点算几个字说法不一，几种摊法之间的都算对。"""
        i = self.text.index(word)
        k, words, at, secs = next(x for x in reversed(self.spans) if x[0] <= i)
        spots = []
        for letter, mark in ((1, 1), (0.35, 1), (0.35, 0)):
            w = [(letter if self.lang == "zh" and c.isascii() and c.isalpha() else 1) if c.isalnum() else mark for c in words]
            spots.append(at + sum(w[: i - k]) / sum(w) * secs)
        return min(spots), max(spots), at, at + secs

    def room(self, word: str) -> float:
        """这个词许差几秒：一段话的头一个词严，中间的词宽。"""
        i = self.text.index(word)
        return STARTS if any(x[0] == i for x in self.spans) else INSIDE

    def off(self, word: str, at: float) -> float:
        """落在 at 秒，离该在的地方差几秒；负的是早。"""
        lo, hi, *_ = self.truth(word)
        return min(0.0, at - lo) + max(0.0, at - hi)

    def record(self, wav: Path) -> None:
        pcm = array.array("h", bytes(2 * round(self.secs * SR)))
        fade = round(0.005 * SR)
        for n, (at, secs) in enumerate(self.sound):
            wave_len, a, size = (100, 84, 70, 60)[n % 4], round(at * SR), round(secs * SR)
            one = [round(13000 * math.sin(2 * math.pi * k / wave_len)) for k in range(wave_len)]
            tone = array.array("h", (one * (size // wave_len + 1))[:size])
            for k in range(fade):
                tone[k] = tone[k] * k // fade
                tone[-1 - k] = tone[-1 - k] * k // fade
            pcm[a : a + size] = tone
        with wave.open(str(wav), "wb") as w:
            w.setparams((1, 2, SR, 0, "NONE", ""))
            w.writeframes(pcm.tobytes())


class Cut:
    """从真录音里剪出来的一段，当一行用。"""

    def __init__(self, text: str, pcm: array.array):
        self.text, self.pcm, self.secs = text, pcm + array.array("h", bytes(2 * round(0.15 * SR))), len(pcm) / SR + 0.15

    def record(self, wav: Path) -> None:
        with wave.open(str(wav), "wb") as w:
            w.setparams((1, 2, SR, 0, "NONE", ""))
            w.writeframes(self.pcm.tobytes())


def listen(b: Bench, lang: str) -> dict[str, tuple[str, array.array, list[tuple[float, float, float]]]]:
    """自己听第一集的录音，不用被测的量法 → {行: (字, 声音, [一段话的 (起, 止, 里头最长静多久)])}。

    5 毫秒一格，响度低于 -45 dB 算没声，静够 PAUSE 就断成两段。"""
    home = b.audio / ("" if lang == "zh" else lang)
    rows = json.loads((home / "manifest.json").read_text(encoding="utf-8"))
    wav = {r["id"]: b.tmp / f"listen-{lang}-{r['id']}.wav" for r in rows}
    inputs = [a for i in wav for a in ("-i", str(home / f"{i}.mp3"))]
    outputs = [a for k, p in enumerate(wav.values()) for a in ("-map", str(k), "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", str(p))]
    subprocess.run([*b.ffmpeg, "-hide_banner", "-loglevel", "error", "-y", *inputs, *outputs], check=True, capture_output=True)
    out, n, floor = {}, SR // 200, 32768**2 * 10**-4.5
    for r in rows:
        with wave.open(str(wav[r["id"]])) as w:
            pcm = array.array("h", w.readframes(w.getnframes()))
        loud = [k for k in range(len(pcm) // n) if sum(map(mul, x := pcm[k * n : k * n + n], x)) / n >= floor]
        segs = [[loud[0], loud[0], 0]]
        for k in loud[1:]:
            if (k - segs[-1][1] - 1) * n / SR >= PAUSE:
                segs.append([k, k, 0])
            segs[-1][1:] = k, max(segs[-1][2], k - segs[-1][1] - 1)
        out[r["id"]] = r["text"], pcm, [(a * n / SR, (z + 1) * n / SR, hush * n / SR) for a, z, hush in segs]
    return out


def even(lang: str, first: str, second: str, rate: float, pause: float = 0.6) -> Line:
    """两句话，第一句的语速刚好等于整行的平均语速。这样第一句里的词，旧算法本来就是准的，改完该一样；第二句旧算法早一个停顿。"""
    gap = lang == "en"  # 英文两句之间那个空格也占一个字
    return Line(lang, (first, rate * len(first)), pause, (second, rate * (len(second) + gap) - pause))


TOML = """[episode]
slug = "probe"

[narration]
langs = ["zh", "en"]

[tts]
engine = "%s"
ref = "voices/me-bright.wav"
style = "story"
%s"""
BY_SENTENCE = TOML % ("indextts", 'unit = "sentence"\n')
NOT_BY_SENTENCE = TOML % ("edge", "")

# ── 十一条 ─────────────────────────────────────────────────────────────

STR = r"""'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*\""""
CALL = re.compile(rf"\bword\(\s*'(p\d-\d\d)'\s*,\s*(?:({STR})\s*,\s*({STR})|\{{\s*zh:\s*({STR})\s*,\s*en:\s*({STR})\s*,?\s*\}})\s*\)")


def scene_words(scenes: Path) -> list[tuple[str, str, str]]:
    """场景里写的每一处 word：(行, 中文词, 英文词)，同一处写两遍的算一处。"""
    out, seen = {}, 0
    for p in sorted(scenes.glob("*.ts*")):
        src = p.read_text(encoding="utf-8")
        seen += len(re.findall(r"\bword\(", src))
        found = CALL.findall(src)
        seen -= len(found)
        for i, a, b, c, d in found:
            out[i, (a or c)[1:-1].replace("\\'", "'"), (b or d)[1:-1].replace("\\'", "'")] = None
    if seen:
        raise Miss(f"场景里有 {seen} 处 word 的写法认不出来，真值表对不全")
    return list(out)


def first_episode(b: Bench) -> dict:
    """第一集的真录音：新旧两套算法各算一遍每一处 word。1 和 4 共用。"""
    if not (b.audio / "manifest.json").is_file():
        raise Miss(f"没有第一集的录音：{b.audio}")
    ep = Ep(b, "s01-agent-loop")
    for lang in LANGS:
        src, dst = b.audio / ("" if lang == "zh" else lang), ep.home(lang)
        dst.mkdir(parents=True, exist_ok=True)
        for p in src.iterdir():
            if p.suffix in (".mp3", ".json", ".sha"):
                shutil.copyfile(p, dst / p.name)
    ep.must()
    spots = scene_words(b.root / S01 / "video/src/scenes")
    got, out = ep.ask({x: spots for x in LANGS}), {}
    for k, lang in enumerate(LANGS):
        text = {r["id"]: r["text"] for r in json.loads((ep.home(lang) / "manifest.json").read_text(encoding="utf-8"))}
        ids = sorted({s[0] for s in spots})
        crc = {i: f"{zlib.crc32((ep.home(lang) / f'{i}.mp3').read_bytes()):08x}" for i in ids}
        rows = {i: tuple(x[1:]) for i, x in b.takes[lang].items() if x[0] == crc.get(i)}
        with ThreadPoolExecutor(6) as pool:
            todo = [i for i in ids if i not in rows]
            rows |= dict(zip(todo, pool.map(lambda i: old_row(ep.home(lang) / f"{i}.mp3", b.ffmpeg), todo)))
        out[lang] = [(s[0], s[1 + k], new, old_word(rows[s[0]], text[s[0]], s[1 + k]), text[s[0]]) for s, new in zip(spots, got[lang])]
        out[lang, "crc"] = crc
    out["ep"] = ep
    return out


def multi(text: str) -> bool:
    """这一行写着不止一句：拿它最后那个句号以外的句末标点来认。"""
    return bool(re.search(r"[。！？]|[.!?](?=\s)", text.rstrip()[:-1]))


def median(xs: list[float]) -> float:
    xs = sorted(xs)
    return (xs[(len(xs) - 1) // 2] + xs[len(xs) // 2]) / 2


def c1(b: Bench) -> tuple[str, list[str]]:
    first = b.first()
    truth = json.loads((HERE / "truth.json").read_text(encoding="utf-8"))
    bad, notes, rows, far, n_many = [], [], [], [], 0
    said = {lang: {r["id"]: r["text"] for r in json.loads((b.tmp / "ws" / SOURCE / "episodes" / SERIES / "s01-agent-loop" / "video/public/audio" / ("" if lang == "zh" else lang) / "manifest.json").read_text(encoding="utf-8"))} for lang in LANGS}
    for lang in LANGS:
        text = said[lang]
        want = {(x[0], x[1]): x[2] for x in truth[lang]}
        swapped = sorted(i for i, c in first[lang, "crc"].items() if b.takes[lang].get(i, [""])[0] != c)
        if swapped:
            bad.append(f"{lang} 这几行的录音跟量真值时不是同一条，真值得重量：{'、'.join(swapped[:8])}{'…' if len(swapped) > 8 else ''}")
        lost = [f"{i}「{w}」" for i, w, *_ in first[lang] if (i, w) not in want]
        if lost:
            bad.append(f"{lang} 有 {len(lost)} 处没有真值：{'、'.join(lost[:3])}")
        broken = [f"{i}「{w}」{new}" for i, w, new, *_ in first[lang] if isinstance(new, str)]
        if broken:
            bad.append(f"{lang} 有 {len(broken)} 处给不出落点：{broken[0]}")
        mine = [(new - want[i, w], old - want[i, w], f"{lang} {i}「{w}」") for i, w, new, old, _ in first[lang] if (i, w) in want and not isinstance(new, str)]
        if not mine:
            continue
        rows += mine
        many = {i for i, t in text.items() if multi(t)}
        far = [(n, s) for n, _, s in mine if abs(n) > 0.5]
        was_far = sum(abs(o) > 0.5 for _, o, _ in mine)
        n_many = sum(s.split(" ", 1)[1].split("「")[0] in many for _, s in far)
        for what, keep in (("多句的行里", True), ("一句的行里", False)):
            if hits := [(n, s) for n, s in far if (s.split(" ", 1)[1].split("「")[0] in many) == keep]:
                notes.append(f"{lang} 差超过半秒、在{what}的 {len(hits)} 处：" + "，".join(f"{s.split(' ', 1)[1]} {'早' if n < 0 else '晚'} {abs(n):.2f} 秒" for n, s in hits))
        now, was = (median([abs(x[k]) for x in mine]) for k in (0, 1))
        notes.append(f"{lang}：{len(mine)} 处，差超过半秒 {len(far)} 处（改之前 {was_far}），中位数 {now:.3f} 秒（改之前 {was:.3f}）")
        if far:
            bad.append(f"{lang} 有 {len(far)} 处差超过半秒（多句的行里 {n_many}，一句的行里 {len(far) - n_many}）")
        if now > was + 0.002:
            bad.append(f"{lang} 的中位数从 {was:.3f} 秒涨到 {now:.3f} 秒")
    worst = sorted(rows, key=lambda x: -abs(x[0]))[:5]
    if rows:
        notes.append(f"合起来 {len(rows)} 处，中位数 {median([abs(x[0]) for x in rows]):.3f} 秒（改之前 {median([abs(x[1]) for x in rows]):.3f}）")
    notes.append("最差五处：" + "；".join(f"{s} {'早' if n < 0 else '晚'} {abs(n):.2f} 秒" for n, _, s in worst))
    if bad:
        raise Miss("；".join(bad), notes)
    return f"{len(rows)} 处都在半秒以内", notes


def two(lang: str) -> list[tuple[Line, list[str], list[str]]]:
    """一行两句：(录音, 第一句里的词, 第二句里的词)。"""
    if lang == "zh":
        return [
            (even("zh", "先把桌上那一堆旧文件全部收进左边的柜子里。", "然后打开窗户让外面的新鲜空气慢慢吹进来吧。", 0.15), ["桌上", "旧文件", "左边"], ["然后", "打开", "外面"]),
            (even("zh", "这回比上回整整快了 3.5 倍还多出来一点。", "你把 notes.txt 从头到尾再看一遍就会明白了。", 0.14), ["上回", "3.5", "还多"], ["你把", "notes.txt", "从头"]),
        ]
    return [
        (even("en", "Put every old file on the desk into the left drawer.", "Then open the window and let some fresh air come in.", 0.065), ["every", "old file", "the desk"], ["Then", "open", "window"]),
        (even("en", "This run came out 3.5 times faster than the last one did.", "Now read notes.txt again and you will see why it works.", 0.065), ["came", "3.5", "faster"], ["Now", "notes.txt", "again"]),
    ]


def c2(b: Bench) -> tuple[str, list[str]]:
    ep = Ep(b, "c2", BY_SENTENCE)
    for lang in LANGS:
        ep.dub(lang, *(x[0] for x in two(lang)))
    ep.must()
    bad, late, moved = [], [], []
    for lang in LANGS:
        for n, (line, one, other) in enumerate(two(lang), 1):
            i = f"p0-{n:02d}"
            for w, at in zip(one + other, ep.where(lang, [(i, w) for w in one + other])):
                off, mine = line.off(w, at), w in one
                (moved if mine else late).append(abs(off))
                if abs(off) > line.room(w):
                    bad.append(f"{lang} 第{'一' if mine else '二'}句的「{w}」{'早' if off < 0 else '晚'}了 {abs(off):.2f} 秒")
    if bad:
        raise Miss(f"{len(bad)} 处：" + "；".join(bad[:6]))
    return f"第二句里的词最多差 {max(late):.3f} 秒，第一句里的词最多差 {max(moved):.3f} 秒", []


#: 第 3 条的四句话：(字, 几秒, 念完停多久, 拿哪几个词去问)。停顿照按句配真拼出来的长短。
SAY = {
    "zh": {
        "长": ("先把要改的文件一个一个列清楚。", 2.4, 0.54, ["先把", "一个"]),
        "短": ("停。", 0.35, 0.47, ["停"]),
        "尾": ("再按顺序从头到尾跑一遍看看结果。", 2.5, 0.55, ["再按", "从头"]),
        "新": ("这里临时多加一句别的话。", 2.0, 0.53, ["这里", "多加"]),
    },
    "en": {
        "长": ("Write down every file you want to change.", 2.7, 0.54, ["Write", "file"]),
        "短": ("Stop.", 0.35, 0.47, ["Stop"]),
        "尾": ("Then run the whole thing from the top.", 2.5, 0.54, ["Then", "whole"]),
        "新": ("One more line goes right here.", 1.9, 0.52, ["One", "goes"]),
    },
}


def c3(b: Bench) -> tuple[str, list[str]]:
    """同一集接着走四步，前一步留下的东西都在。"""
    ep, bad, asked = Ep(b, "c3", BY_SENTENCE), [], 0
    for step, order in (("三句", "长短尾"), ("头尾两句对调", "尾短长"), ("中间插一句", "尾短新长"), ("删掉一句", "尾新长")):
        lines = {}
        for lang in LANGS:
            bits = [x for k in order for x in (SAY[lang][k][:2], SAY[lang][k][2])]
            lines[lang] = Line(lang, *bits[:-1])
            ep.dub(lang, lines[lang])
        ep.must()
        for lang in LANGS:
            words = [w for k in order for w in SAY[lang][k][3]]
            for w, at in zip(words, ep.where(lang, [("p0-01", w) for w in words])):
                *_, a, z = lines[lang].truth(w)
                asked += 1
                if not a - 0.05 <= at <= z + 0.05:
                    bad.append(f"{step}，{lang}「{w}」落在 {at:.2f} 秒，它那句是 {a:.2f} 到 {z:.2f} 秒")
    if bad:
        raise Miss(f"{asked} 处里 {len(bad)} 处落到别句或停顿里：" + "；".join(bad[:4]))
    return f"四步 {asked} 处都落在自己那句里", []


def spots(text: str, lang: str) -> list[str]:
    """一行里挑两个词去问，一个靠前一个靠后，都只在这行里出现一次。"""
    words = re.findall(r"[A-Za-z']{2,}", text)
    found = words[1:] if lang == "en" else [text[i : i + 2] for i in range(1, len(text) - 2) if not re.search(r"[\W\x00-\x7f]", text[i : i + 2])] + words
    once = [w for w in sorted(found, key=text.index) if text.count(w) == 1 and text.index(w)]
    return [once[len(once) // 3], once[-1]]


def c4(b: Bench) -> tuple[str, list[str]]:
    """只有一句、句中也没停顿的行。句中有停顿的归第 1 条，对真值判。"""
    first, moved, alone, still = b.first(), [], 0, 0
    ep = Ep(b, "c4", BY_SENTENCE)
    made = {
        "zh": [Line("zh", ("再把刚才那条命令原样跑一遍。", 2.3)), Line("zh", ("先打开终端，再跑一遍 notes.txt 里的命令。", 3.4))],
        "en": [Line("en", ("Then run that same command once again.", 2.2)), Line("en", ("Open the terminal first, then read notes.txt again.", 3.1))],
    }
    for lang in LANGS:
        heard, cuts = listen(b, lang), []
        calm = {i for i, (text, _, segs) in heard.items() if len(segs) == 1 and not multi(text)}
        alone += sum(not multi(text) for text, *_ in heard.values())
        still += len(calm)
        for i, w, new, old, _ in first[lang]:
            if i in calm:
                if isinstance(new, str):
                    raise Miss(f"第一集 {lang} {i}「{w}」给不出落点：{new}")
                moved.append((abs(new - old) * FPS, f"第一集 {lang} {i}「{w}」"))
        for text, pcm, segs in heard.values():  # 停顿跟标点一样多的行，一段对一截字；挑里头静得最久的，最容易被错当成停顿
            bits = re.findall(r"[^，。：；？！]+[，。：；？！]" if lang == "zh" else r"\S.*?[,.:;?!](?=\s|$)", text)
            if len(bits) == len(segs):
                cuts += [(hush, t[:-1] + ("。" if lang == "zh" else "."), pcm[max(0, round((a - HEAD) * SR)) : round((z + TAIL) * SR)]) for t, (a, z, hush) in zip(bits, segs) if len(t) >= (9 if lang == "zh" else 24)]
        made[lang] += [Cut(t, pcm) for _, t, pcm in sorted(cuts, key=lambda x: -x[0])[:10]]
        ep.dub(lang, *made[lang])
    ep.must()
    for lang in LANGS:
        moved += ep.drift(lang, [(i, w) for i, x in ep.rows[lang].items() for w in spots(x.text, lang)])
    bad = [f"{what} 动了 {x:.1f} 帧" for x, what in moved if x > SAME]
    if bad:
        raise Miss(f"{len(moved)} 处里 {len(bad)} 处跟改之前不一样：" + "；".join(bad[:5]))
    n = sum(len(x) for x in made.values())
    return f"{n} 行 {len(moved)} 处跟改之前逐帧一样（{n - 4} 行剪自第一集真录音，4 行纯音）；第一集只有一句的 {alone} 行里，句中没停顿的有 {still} 行", []


def c5(b: Bench) -> tuple[str, list[str]]:
    """每行都只有一句，中间停半秒多：在小数点、文件名那里切错了，词就落到停顿另一头去。对真值判，容差同第 2 条。"""
    zh = [
        (("这一版快了 3.5 倍，", 1.6), 0.55, ("你再看一遍。", 0.9), ["3.5", "5 倍", "你再", "一遍"]),
        (("先打开 notes.txt，", 1.5), 0.55, ("再一行一行往下看。", 1.4), ["notes.txt", "txt", "再一行", "往下"]),
        (("用 e.g. 这样的缩写，", 1.5), 0.55, ("别把它从中间切开。", 1.3), ["e.g.", "这样", "别把", "切开"]),
        (("它说：“跑通了。", 1.2), 0.55, ("没报错。”你信吗？", 1.3), ["跑通", "没报错", "你信"]),
    ]
    en = [
        (("This build is 3.5 times faster,", 1.9), 0.55, ("so run it again.", 1.0), ["3.5", "times", "so run", "again"]),
        (("Open notes.txt,", 1.1), 0.55, ("then read it line by line.", 1.5), ["notes.txt", "txt", "then", "by line"]),
        (("Use a short form, e.g. this one,", 1.9), 0.55, ("and move on.", 0.8), ["e.g.", "this one", "and move"]),
        (('It said "All good.', 1.1), 0.55, ('No errors." and then it stopped.', 1.9), ["All good", "No errors", "and then", "stopped"]),
    ]
    ep = Ep(b, "c5", BY_SENTENCE)
    ep.dub("zh", *(Line("zh", *x[:3]) for x in zh))
    ep.dub("en", *(Line("en", *x[:3]) for x in en))
    ep.must()
    bad, late = [], []
    for lang, rows in (("zh", zh), ("en", en)):
        asks = [(f"p0-{n:02d}", w) for n, r in enumerate(rows, 1) for w in r[3]]
        for (i, w), at in zip(asks, ep.where(lang, asks)):
            off = ep.rows[lang][i].off(w, at)
            late.append(abs(off))
            if abs(off) > ep.rows[lang][i].room(w):
                bad.append(f"{lang}「{ep.rows[lang][i].text}」里的「{w}」{'早' if off < 0 else '晚'}了 {abs(off):.2f} 秒")
    if bad:
        raise Miss(f"{len(late)} 处里 {len(bad)} 处：" + "；".join(bad[:4]))
    return f"小数、文件名、缩写、引号里的句号，{len(late)} 处最多差 {max(late):.3f} 秒", []


def c6(b: Bench) -> tuple[str, list[str]]:
    bad, n = [], 0
    plain = Ep(b, "c6-plain", NOT_BY_SENTENCE)  # 没按句配，行里照样有两句、有停顿
    whole = Ep(b, "c6-whole", BY_SENTENCE)  # 按句配，可这一行从头响到尾，听不出哪里分句
    for lang in LANGS:
        plain.dub(lang, *(x[0] for x in two(lang)))
        whole.dub(lang, *(Line(lang, (x[0].text, 5.0)) for x in two(lang)))
    for ep, what in ((plain, "没按句配的集"), (whole, "只有整行录音、分不出句的")):
        try:
            ep.must()
            for lang in LANGS:
                asks = [(f"p0-{k:02d}", w) for k, x in enumerate(two(lang), 1) for w in x[1] + x[2]]
                if ep is plain:  # 怎么配的不要紧，停过的就该等停完：跟第 2 条一样对真值判
                    for (i, w), at in zip(asks, ep.where(lang, asks)):
                        off, n = ep.rows[lang][i].off(w, at), n + 1
                        if abs(off) > ep.rows[lang][i].room(w):
                            bad.append(f"{what}：{lang}「{w}」{'早' if off < 0 else '晚'}了 {abs(off):.2f} 秒")
                    continue
                moved = ep.drift(lang, asks)
                n += len(moved)
                bad += [f"{what}：{w} 动了 {x / FPS:.2f} 秒" for x, w in sorted(moved, reverse=True) if x > SAME][:2]
        except Miss as e:
            bad.append(f"{what}：{e.args[0]}")
    if bad:
        raise Miss("；".join(bad[:4]))
    return f"没按句配的也等停完才出来，从头响到尾的跟改之前逐帧一样，共 {n} 处", []


def half(text: str, lang: str) -> str | None:
    """现在这种写法里，表的一半；换了写法就是 None，靠落点和来回一趟去比。"""
    m = re.search(rf"(?ms)^  {lang}: \{{\n(.*?)^  \}},$", text)
    return m and m[1]


def c7(b: Bench) -> tuple[str, list[str]]:
    ep, bad, name = Ep(b, "c7", BY_SENTENCE), [], {"zh": "中文", "en": "英文"}
    fresh = {
        "zh": Line("zh", ("换了一条新的录音。", 1.9), 0.6, ("这回念得比上次慢一些。", 2.4)),
        "en": Line("en", ("A new voice reads this line.", 2.2), 0.6, ("It is slower than before.", 2.6)),
    }
    asks = {}
    for lang in LANGS:
        ep.dub(lang, *(x[0] for x in two(lang)), Line(lang, ({"zh": "就这一句。", "en": "Just this one."}[lang], 1.0)))
        asks[lang] = [(f"p0-{k:02d}", w) for k, x in enumerate(two(lang), 1) for w in x[1] + x[2]] + [("p0-03", {"zh": "一句", "en": "this"}[lang])]
    was = ep.files()
    once = ep.must().files()
    made = {k for k in once if once[k] != was.get(k)}
    if not made:
        raise Miss("量完了什么文件都没写")
    at = {lang: ep.where(lang, asks[lang]) for lang in LANGS}
    again = ep.must().files()
    if diff := sorted(k for k in once.keys() | again.keys() if once.get(k) != again.get(k)):
        bad.append(f"同一批录音量两遍，{'、'.join(diff)} 变了")
    day = datetime.date.today()
    dated = [k for k in sorted(made) if re.search(rf"{day.year}-{day.month:02d}-{day.day:02d}|{day.year} ?年 ?{day.month} ?月 ?{day.day} ?日|{day:%Y%m%d}", once[k].decode("utf-8", "replace"))]
    if dated:
        bad.append(f"{dated[0]} 里写了今天的日期，明天再量就不一样")
    for lang, other in (("en", "zh"), ("zh", "en")):  # 只重配一种，另一种一点不许动；录音和稿子换回来，文件也要回到原样
        mine = lambda: [p for p in [*ep.home(lang).iterdir(), *(ep.root / "script").glob("narration.[jm]*" if lang == "zh" else f"narration.{lang}.*")] if p.is_file()]
        keep = {p: p.read_bytes() for p in mine()}
        ep.dub(lang, fresh[lang], *(x[0] for x in two(lang)))
        now = ep.must(lang).files()
        if all(now.get(k) == again.get(k) for k in made):
            bad.append(f"{name[lang]}重配了再量，表没跟着变")
        try:
            if (got := ep.where(other, asks[other])) != at[other]:
                bad.append(f"只重配了{name[lang]}，{name[other]}的落点动了：「{next(a[1] for a, x, y in zip(asks[other], got, at[other]) if x != y)}」")
        except Miss as e:
            bad.append(f"只重配了{name[lang]}，{e.args[0]}")
        for k in sorted(made):
            a, z = (half(x.get(k, b"").decode("utf-8", "replace"), other) for x in (again, now))
            if a is not None and a != z:
                bad.append(f"只重配了{name[lang]}，{k} 里{name[other]}那一半的字变了")
        for p in mine():
            p.unlink()
        for p, data in keep.items():
            p.write_bytes(data)
        if diff := sorted(k for k, v in ep.must(lang).files().items() if k in made and v != once[k]):
            bad.append(f"{name[lang]}换回原来的录音再量，{'、'.join(diff)} 回不到原样")
    if bad:
        raise Miss("；".join(bad))
    return "量两遍一个字节不变；只重配英文、只重配中文，另一半都原样；换回旧录音，文件也回到原样", []


def c8(b: Bench) -> tuple[str, list[str]]:
    ep, bad, said = Ep(b, "c8", BY_SENTENCE), [], []
    for lang in LANGS:
        ep.dub(lang, *(x[0] for x in two(lang)), Line(lang, ({"zh": "就这一句。", "en": "Just this one."}[lang], 1.0)))
    good = ep.must().files()
    for lang, gone, run in (("en", "p0-02", ("en",)), ("en", "p0-03", ()), ("zh", "p0-01", ("zh",))):
        # 抽掉一条之前先把这种语言换一版录音：表要是写了半张，字节一定不一样
        ep.dub(lang, *(Line(lang, (x[0].text, 3.0 + n)) for n, x in enumerate(two(lang))), Line(lang, ({"zh": "就这一句。", "en": "Just this one."}[lang], 1.4)))
        (ep.home(lang) / f"{gone}.mp3").unlink()
        rc, last = ep.measure(*run)
        what = f"抽掉 {lang} 的 {gone} 再跑 {' '.join(run) or '两种语言'}"
        if not rc:
            bad.append(f"{what}，没报错")
        now = ep.files()
        if diff := sorted(k for k in good if now.get(k) != good[k] and not k.startswith("script/narration")):
            bad.append(f"{what}，{'、'.join(diff)} 已经不是断之前那张")
        said.append(last)
    if bad:
        raise Miss("；".join(bad))
    return f"三种抽法都报错退出，表一个字节没动。它说的是：{said[0][:90]}", []


def git(root: Path, *cmd: str) -> str:
    run = subprocess.run(["git", "-C", str(root), *cmd], capture_output=True, text=True, env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"}, timeout=60)
    if run.returncode:
        raise Miss(f"git {cmd[0]} 没跑成：{(run.stderr.strip().splitlines() or ['什么都没说'])[-1][:160]}")
    return run.stdout.strip()


def c9(b: Bench) -> tuple[str, list[str]]:
    ref, base = BRANCH, git(b.root, "rev-parse", "--verify", BASE + "^{commit}")
    diff = git(b.root, "diff", "--name-only", base, "--", str(S01)).splitlines()
    diff += git(b.root, "ls-files", "--others", "--exclude-standard", "--", str(S01)).splitlines()
    if not git(b.root, "ls-tree", base, str(S01) + "/"):
        raise Miss(f"{ref}（{base[:8]}）里没有第一集")
    if diff:
        raise Miss(f"跟 {ref}（{base[:8]}）比，第一集里动了 {len(diff)} 个文件：" + "、".join(str(Path(x).relative_to(S01)) for x in diff[:5]))
    return f"跟 {ref}（{base[:8]}）比，第一集一个字节不差", []


#: 第 10 条：没标点的地方停一下。(停之前, 停几秒, 停之后, 问哪个词)。停顿两头语速一样，按字数一摊，离得最近的词界就是停的地方
MID = {
    "zh": [
        ("把昨天写好的那个脚本", 0.3, "再从头到尾跑一遍。", "再从头"),
        ("每回程序碰到空着的行", 0.35, "就会自己停下来等着。", "就会"),
        ("靠墙那边的第三个柜子", 0.4, "里面放着全部旧录音。", "里面"),
        ("这一段录音用的工具叫作 ", 0.3, "Voice Studio。", "Voice"),
        ("先让 Claude Code ", 0.35, "把整个文件夹看一遍。", "把整个"),
        ("内容整理自开源课程 ", 0.4, "Learn Claude Code。", "Learn"),
    ],
    "en": [
        ("The old script we wrote", 0.3, "runs again every morning.", "runs"),
        ("All the files in that folder", 0.35, "belong to the first episode.", "belong"),
        ("Most of the people here", 0.4, "never press the button twice.", "never"),
    ],
}


def spoken(lang: str, words: str) -> float:
    """几秒念完，照第一集的真语速：中文一个字 0.19 秒，夹在里头的英文一个字母算三分之一个字；英文一个字母 0.075 秒。"""
    if lang == "en":
        return 0.075 * sum(c.isalnum() for c in words)
    return 0.19 * sum(0.35 if c.isascii() and c.isalpha() else 1 for c in words if c.isalnum())


def c10(b: Bench) -> tuple[str, list[str]]:
    ep = Ep(b, "c10", BY_SENTENCE)
    for lang in LANGS:
        ep.dub(lang, *(Line(lang, (x, spoken(lang, x)), stop, (y, spoken(lang, y))) for x, stop, y, _ in MID[lang]))
    ep.must()
    notes, late = [], []
    for lang in LANGS:
        asks = [(f"p0-{n:02d}", x[3]) for n, x in enumerate(MID[lang], 1)]
        for (i, w), at, x in zip(asks, ep.where(lang, asks), MID[lang]):
            off = ep.rows[lang][i].off(w, at)
            late.append(abs(off))
            if abs(off) > STARTS:
                notes.append(f"{lang} 停 {x[1]} 秒，「{x[0].strip()}｜{x[2]}」里的「{w}」{'早' if off < 0 else '晚'}了 {abs(off):.2f} 秒")
    if notes:
        raise Miss(f"{len(late)} 处里 {len(notes)} 处离开口超过 {STARTS} 秒，最多差 {max(late):.2f} 秒", notes)
    return f"{len(late)} 处最多差 {max(late):.3f} 秒", []


def second_episode(b: Bench, crc: dict[str, str]) -> tuple[Ep | None, set[str], str]:
    """第二集的中文录音 → (量好的一集, 能问的行, 跳过了什么)。"""
    if not (S02 / "manifest.json").is_file():
        return None, set(), f"第二集整集跳过了：没有录音 {S02.relative_to(Path.home())}"
    rows = json.loads((S02 / "manifest.json").read_text(encoding="utf-8"))
    data = {r["id"]: p.read_bytes() for r in rows if (p := S02 / f"{r['id']}.mp3").is_file()}
    same = {i for i, x in data.items() if crc.get(i) == f"{zlib.crc32(x):08x}"}
    gone = sorted(crc.keys() - same)
    skip = f"第二集跳过 {len(gone)} 行，录音跟量真值时不是同一条：{'、'.join(gone[:8])}{'…' if len(gone) > 8 else ''}" if gone else ""
    if not same:
        return None, same, skip
    ep, rows = Ep(b, "s02-tool-use", BY_SENTENCE), [r for r in rows if r["id"] in same]
    ep.dub("en", Line("en", ("Just this one.", 1.0)))  # 英文还没配，垫一条
    ep.home("zh").mkdir(parents=True, exist_ok=True)
    for i in same:
        (ep.home("zh") / f"{i}.mp3").write_bytes(data[i])
    (ep.home("zh") / "manifest.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    (ep.root / "script/narration.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    (ep.root / "script/narration.md").write_text("# 探针\n\n## P0 探针\n\n" + "".join(f"- [{r['id']}] {r['text']}\n" for r in rows), encoding="utf-8")
    return ep.must(), same, skip


def c11(b: Bench) -> tuple[str, list[str]]:
    """每段停顿问一处：停完念的头一个词，该在声音又起来的那一刻。"""
    truth = json.loads((HERE / "pauses.json").read_text(encoding="utf-8"))
    first, bad, notes, n = b.first(), [], [], 0
    other, same, skip = second_episode(b, truth["s02"]["crc"])
    todo = [("第一集中文", first["ep"], "zh", truth["zh"]), ("第一集英文", first["ep"], "en", truth["en"])]
    if other:
        todo.append(("第二集中文", other, "zh", [x for x in truth["s02"]["rows"] if x[0] in same]))
    for what, ep, lang, rows in todo:
        if ep is first["ep"]:
            swapped = {i for i, *_ in rows if b.takes[lang].get(i, [""])[0] != f"{zlib.crc32((ep.home(lang) / f'{i}.mp3').read_bytes()):08x}"}
            if swapped:
                bad.append(f"{what}有 {len(swapped)} 行的录音跟量真值时不是同一条，真值得重量：{'、'.join(sorted(swapped)[:8])}")
                rows = [x for x in rows if x[0] not in swapped]
        if not rows:
            continue
        off = [(at - y, i, w, stop) for at, (i, w, y, stop) in zip(ep.where(lang, [(i, w) for i, w, *_ in rows]), rows)]
        far = [x for x in off if abs(x[0]) > INSIDE]
        n += len(off)
        notes.append(f"{what}：{len(off)} 段，差超过 {INSIDE} 秒 {len(far)} 段，中位数 {median([abs(x[0]) for x in off]):.3f} 秒，最多差 {max(abs(x[0]) for x in off):.2f} 秒")
        notes += [f"  {what} {i}「{w}」{'早' if x < 0 else '晚'} {abs(x):.2f} 秒，前面停了 {stop:.2f} 秒" for x, i, w, stop in sorted(far, key=lambda x: -abs(x[0]))]
        if far:
            bad.append(f"{what} {len(off)} 段里 {len(far)} 段差超过 {INSIDE} 秒")
    if skip:
        notes.append(skip)
    if bad:
        raise Miss("；".join(bad), notes)
    return f"{n} 段停顿，停完的头一个词都在 {INSIDE} 秒以内{'；' + skip if skip else ''}", notes


ITEMS = (
    (1, "第一集中英真录音，每处 c.word 都在半秒以内", c1),
    (2, "一行两句、中间停 0.6 秒", c2),
    (3, "一行三句、中间很短；对调、插一句、删一句", c3),
    (4, "一行只有一句、句中也没停顿的，跟改之前逐帧一样", c4),
    (5, "小数、文件名、缩写、引号里的句号不算两句，词落在真开口的地方", c5),
    (6, "没按句配的也等停完，从头响到尾的照旧", c6),
    (7, "量两遍不变，只重配一种语言不动另一种", c7),
    (8, "量到一半断了，报错，表不动", c8),
    (9, "第一集自己的文件夹没动", c9),
    (10, "没标点的地方停 0.3 到 0.4 秒，停完的头一个词跟着开口出来", c10),
    (11, "真录音里停 0.25 秒以上的，停完的头一个词跟着开口出来", c11),
)


def judge(b: Bench, fn) -> tuple[bool, str, list[str]]:
    try:
        said, notes = fn(b)
        return True, said, notes
    except Miss as e:
        return False, str(e.args[0]), e.args[1] if len(e.args) > 1 else []
    except subprocess.TimeoutExpired as e:
        return False, f"跑了 {e.timeout:.0f} 秒没结束", []
    except Exception as e:  # 被测的东西换了样子，也是没过，不是脚本崩
        return False, f"{type(e).__name__}：{str(e).splitlines()[0][:200] if str(e) else '没有说明'}", []


def main() -> int:
    ap = argparse.ArgumentParser(description="画面落点按句分段，做到了没有")
    ap.add_argument("root", type=Path, help="工作区根目录")
    ap.add_argument("--audio", type=Path, default=AUDIO, help="第一集的录音目录，中文在这一层，英文在 en/")
    ap.add_argument("--only", default="", help="只跑哪几条，逗号隔开")
    args = ap.parse_args()
    root, t0 = args.root.expanduser().resolve(), time.time()
    if not (root / KIT / "script/voice-onsets.py").is_file():
        print(f"没过：{root} 里没有 {KIT}/script/voice-onsets.py，这不是要判的工作区")
        return 1
    only = {int(x) for x in re.findall(r"\d+", args.only)}
    todo = [x for x in ITEMS if not only or x[0] in only]
    with tempfile.TemporaryDirectory(prefix="onset-check-") as tmp:
        b = Bench(root, args.audio.expanduser().resolve(), Path(tmp).resolve())
        with ThreadPoolExecutor(5) as pool:
            first = pool.submit(first_episode, b) if {x[0] for x in todo} & {1, 4, 11} else None
            b.first = lambda: first.result()
            jobs = [(n, title, pool.submit(judge, b, fn)) for n, title, fn in todo]
            fails = 0
            for n, title, job in jobs:
                ok, said, notes = job.result()
                fails += not ok
                print(f"{n} {title} | {'过' if ok else '没过'}：{said}", flush=True)
                for x in notes:
                    print(f"    {x}", flush=True)
    print(f"{len(todo) - fails} 条过，{fails} 条没过，用了 {time.time() - t0:.0f} 秒")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
