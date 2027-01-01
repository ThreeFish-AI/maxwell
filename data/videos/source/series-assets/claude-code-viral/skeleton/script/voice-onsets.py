"""量配音落点，生成 video/src/design/voice.ts：每行的 [起句静音秒, 发声秒]，行里停过的再记停在哪几个字、哪几秒。

场景里的词级落点（look/clock.ts 的 word）查的是这份表。`pipeline.py tts` 配完音会自己跑一次，只量刚配的那种语言，
另一种语言的那一半逐字留着。手动跑（在工作区内，$P 是本集目录，不写语言就是有配音的都量）：

    uv run --no-project python $P/script/voice-onsets.py [zh|en]

量法：对 public/audio 里逐句 mp3 跑 ffmpeg silencedetect（-38dB，静音段 ≥60ms）。
起句静音 = 片头第一段静音；片尾静音 = 一直延续到片尾的那段静音；发声秒 = 片长 − 起句静音 − 片尾静音。
剩下的静音是行里的停顿：两句之间、逗号后面，或者念到一半换气。每段停在哪两个词中间由 stops 认。
ffmpeg 取 PATH 上的，没有就用 video/node_modules 里 Remotion 自带的那一份。只用标准库。
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from itertools import accumulate, pairwise
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VIDEO = ROOT / "video"
OUT = VIDEO / "src" / "design" / "voice.ts"
#: 主语言的配音目录没有后缀，其余语言落同名子目录（与 src/i18n.tsx 的 audioDir 同口径）。
AUDIO_DIRS = {"zh": "public/audio", "en": "public/audio/en"}
NOISE_DB = -38
MIN_SILENCE_SEC = 0.06
#: 这么长的静音才算两句之间的停顿，或者没有标点的地方换的气；再短的多半是字里的闭口音，只许配逗号一类
LONG_SEC = 0.25
#: 一个词：一个汉字，或者一串字母数字（3.5、notes.txt、don't 不拆开）
WORD = re.compile(r"[一-鿿]|[^\W一-鿿]+(?:['’.,:\-][^\W一-鿿]+)*")
#: 念到会停的标点：句末的，逗号一类的。引号、括号不算
FULL, HALF = re.compile(r"[。！？….!?]"), re.compile(r"[，、：；,:;—]")


def ffmpeg() -> list[str]:
    if exe := shutil.which("ffmpeg"):
        return [exe]
    # Remotion 自带的那份直接调，库就在它旁边；经 remotion ffmpeg 转一道，一条要多等两三秒
    own = next(VIDEO.glob("node_modules/.pnpm/@remotion+compositor-*/node_modules/@remotion/compositor-*/ffmpeg"), None)
    if own:
        return ["env", *(f"{x}_LIBRARY_PATH={own.parent}" for x in ("DYLD", "LD")), str(own)]
    return [str(VIDEO / "node_modules/.bin/remotion"), "ffmpeg"]


def measure(mp3: Path) -> dict:
    """→ {id, dur, lead, tail, gaps}：一条配音的片长、起句静音、片尾静音，和中间每段静音的起止（秒，三位小数）。"""
    cmd = ffmpeg() + [
        "-hide_banner",
        "-i",
        str(mp3),
        "-af",
        f"silencedetect=noise={NOISE_DB}dB:d={MIN_SILENCE_SEC}",
        "-f",
        "null",
        "-",
    ]
    log = subprocess.run(cmd, check=True, capture_output=True, text=True).stderr
    # 片长看真解出来多长：文件头里写的，克隆声音那种 mp3 会多几十毫秒，句末的静音就对不上片尾
    m = re.findall(r"time=(\d+):(\d+):([\d.]+)", log)
    if not m:
        raise SystemExit(f"{mp3.name}: 读不到片长")
    dur = int(m[-1][0]) * 3600 + int(m[-1][1]) * 60 + float(m[-1][2])
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    # 片头：第一段静音从 0 附近开始才算起句静音；片尾：最后一段静音没有对应的 silence_end，或者一直响到片尾。
    lead = ends[0] if starts and ends and starts[0] < 0.02 else 0.0
    tail = dur - starts[-1] if starts and (len(ends) < len(starts) or ends[-1] >= dur - 0.01) else 0.0
    gaps = [(round(a, 3), round(b, 3)) for a, b in zip(starts, ends) if a > lead and b < dur - tail]
    return {"id": mp3.stem, "dur": round(dur, 3), "lead": round(lead, 3), "tail": round(tail, 3), "gaps": gaps}


def stops(text: str, a: float, b: float, gaps: list[tuple[float, float]]) -> list[tuple[int, float]]:
    """行里停过的，→ 折点 [(第几个字, 第几秒)]：每一段从头一个字开口，到末一个字收声。没停过是空的（I-340）。

    a、b 是开口和收声，gaps 是中间量到的静音。哪段静音停在哪两个词中间，挑罚得最少的一种配法：
    每段念的时间跟字数对不上要罚；有标点没停，罚 1；没标点却停了，罚 1；静音没用上，一秒罚 3。
    """
    words = list(WORD.finditer(text))
    if not words or not gaps:
        return []
    # 每个字占多久：汉字和标点算 1，字母、数字、空格、撇号算三分之一
    upto = [0.0, *accumulate(1 / 3 if c in " '’" or (c.isalnum() and not "一" <= c <= "鿿") else 1.0 for c in text)]
    cuts = []  # 两个词中间：前一个词收在哪、后一个词从哪起、有没有标点、是不是只有逗号一类
    for x, y in pairwise(words):
        full, half = (bool(r.search(text, x.end(), y.start())) for r in (FULL, HALF))
        cuts.append((x.end(), y.start(), full or half, half and not full))

    def talk(t: float) -> float:
        return t - a - sum(max(0.0, min(t, q) - p) for p, q in gaps)

    pace = talk(b) / (upto[words[-1].end()] - upto[words[0].start()])

    def off(c0: int, t0: float, c1: int, t1: float) -> float:
        want = (upto[c1] - upto[c0]) * pace
        return (talk(t1) - talk(t0) - want) ** 2 / (0.03 + 0.1 * want)

    silent = [0, *accumulate(mark for *_, mark, _ in cuts)]
    unused = [0.0, *accumulate(3 * (q - p) for p, q in gaps)]
    start = [words[0].start(), *(c for _, c, *_ in cuts)]
    ends = [a, *(q for _, q in gaps)]
    best = {(0, 0): (0.0, (0, 0))}  # (停在第几处, 用第几段静音) → (罚了多少, 上一处)；都从 1 数，0 是开头

    def reach(c: int, t: float, i: int, j: int) -> tuple[float, tuple[int, int]]:
        return min(
            (cost + off(start[x], ends[y], c, t) + silent[i] - silent[x] + unused[j] - unused[y], (x, y))
            for (x, y), (cost, _) in best.items()
            if x <= i and y <= j
        )

    for j, (p, q) in enumerate(gaps, 1):
        for i, (end, _, mark, soft) in enumerate(cuts, 1):
            if soft or q - p >= LONG_SEC:
                cost, before = reach(end, p, i - 1, j - 1)
                best[i, j] = (cost + (not mark), before)
    _, at = reach(words[-1].end(), b, len(cuts), len(gaps))
    knots: list[tuple[int, float]] = []
    while at != (0, 0):
        i, j = at
        knots[:0] = [(cuts[i - 1][0], gaps[j - 1][0]), (cuts[i - 1][1], gaps[j - 1][1])]
        at = best[at][1]
    return [(words[0].start(), a), *knots, (words[-1].end(), b)] if knots else []


def row(r: dict, text: str) -> str:
    """→ 表里的一行。行里没停过的只有头两个数。"""
    knots = stops(text, r["lead"], r["dur"] - r["tail"], r.get("gaps", []))
    more = "".join(f", [{i}, {t:.3f}]" for i, t in knots)
    return f"    '{r['id']}': [{r['lead']:.3f}, {r['dur'] - r['lead'] - r['tail']:.3f}{more}],\n"


def median(xs: list[float]) -> float:
    return sorted(xs)[len(xs) // 2]


def halves(langs: list[str]) -> dict[str, str]:
    """→ {语言: 表里现在那一半，原样的字}。这次不量的那种读不出来就停，不拿空的盖掉它。"""
    if not OUT.is_file():
        return {}
    old = re.findall(r"(?ms)\b(\w+): \{(?:\n(.*?)^  )?\}", OUT.read_text(encoding="utf-8"))
    if lost := set(AUDIO_DIRS) - set(langs) - {x for x, _ in old}:
        raise SystemExit(f"{OUT.relative_to(ROOT)} 是残的，读不出 {'、'.join(lost)} 那一半，没往里写。"
                         "用 git 找回来再量，或者不写语言，有配音的都重量一遍")
    return dict(old)


def main() -> None:
    langs = sys.argv[1:] or [x for x, rel in AUDIO_DIRS.items() if (VIDEO / rel / "manifest.json").is_file()]
    if not langs or not set(langs) <= set(AUDIO_DIRS):
        raise SystemExit(f"要量哪种语言：{'、'.join(AUDIO_DIRS)}。还没配音的先配：pipeline.py tts --lang <语言>")
    half = halves(langs)
    for lang in langs:
        home = VIDEO / AUDIO_DIRS[lang]
        items = json.loads((home / "manifest.json").read_text(encoding="utf-8"))
        with ThreadPoolExecutor(6) as pool:
            rows = list(pool.map(lambda it: measure(home / f"{it['id']}.mp3"), items))
        lines = [row(r, it.get("text", "")) for r, it in zip(rows, items)]
        half[lang] = "".join(lines)
        print(f"{lang}：{len(rows)} 行，{sum(x.count('[') > 1 for x in lines)} 行中间停过，片长合计 {sum(r['dur'] for r in rows):.2f} 秒，"
              f"起句静音中位 {median([r['lead'] for r in rows]):.2f} 秒，片尾静音中位 {median([r['tail'] for r in rows]):.2f} 秒")
    head = [
        "/** 配音落点数据：每行的 [起句静音秒, 发声秒]，按句 id 查。由 script/voice-onsets.py 生成，不手改。",
        " * 行里停过的，后面跟着折点 [第几个字, 第几秒]：每一段从头一个字开口，到末一个字收声。",
        " *",
        f" * 量法：对 public/audio 里逐句 mp3 跑 ffmpeg silencedetect（{NOISE_DB}dB，静音段 ≥{int(MIN_SILENCE_SEC * 1000)}ms），",
        " * 起句静音 = 片头第一段静音，发声秒 = 片长 − 起句静音 − 片尾静音。",
        " * 按片长比例估的话，句末的词会落晚 0.6 到 0.9 秒（差在片尾静音），所以词级落点一律走 look/clock.ts 的 word。",
        " * 配完音（pipeline.py tts）会自己重量一次。",
        " */",
        "export const VOICE: Record<'zh' | 'en', Record<string, [number, number, ...[number, number][]]>> = {",
    ]
    body = "".join(f"  {lang}: {{\n{half.get(lang, '')}  }},\n" for lang in AUDIO_DIRS)
    part = OUT.with_name(f".{OUT.name}.part")  # 先写在旁边再换名，写到一半断了，原来那份还在
    part.write_text("\n".join(head) + f"\n{body}}};\n", encoding="utf-8")
    os.replace(part, OUT)
    print(f"已写入 {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
