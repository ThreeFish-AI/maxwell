"""量配音落点，生成 video/src/design/voice.ts：每句的 [起句静音秒, 发声秒]。

场景里的词级落点（look/clock.ts 的 word）查的是这份表。`pipeline.py tts` 配完音会自己跑一次，只量刚配的那种语言，
另一种语言的那一半逐字留着。手动跑（在工作区内，$P 是本集目录，不写语言就是有配音的都量）：

    uv run --no-project python $P/script/voice-onsets.py [zh|en]

量法：对 public/audio 里逐句 mp3 跑 ffmpeg silencedetect（-38dB，静音段 ≥60ms）。
起句静音 = 片头第一段静音；片尾静音 = 一直延续到片尾的那段静音；发声秒 = 片长 − 起句静音 − 片尾静音。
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
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VIDEO = ROOT / "video"
OUT = VIDEO / "src" / "design" / "voice.ts"
#: 主语言的配音目录没有后缀，其余语言落同名子目录（与 src/i18n.tsx 的 audioDir 同口径）。
AUDIO_DIRS = {"zh": "public/audio", "en": "public/audio/en"}
NOISE_DB = -38
MIN_SILENCE_SEC = 0.06


def ffmpeg() -> list[str]:
    if exe := shutil.which("ffmpeg"):
        return [exe]
    # Remotion 自带的那份直接调，库就在它旁边；经 remotion ffmpeg 转一道，一条要多等两三秒
    own = next(VIDEO.glob("node_modules/.pnpm/@remotion+compositor-*/node_modules/@remotion/compositor-*/ffmpeg"), None)
    if own:
        return ["env", *(f"{x}_LIBRARY_PATH={own.parent}" for x in ("DYLD", "LD")), str(own)]
    return [str(VIDEO / "node_modules/.bin/remotion"), "ffmpeg"]


def measure(mp3: Path) -> dict[str, float]:
    """→ {id, dur, lead, tail}：一条配音的片长、起句静音、片尾静音（秒，三位小数）。"""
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
    return {"id": mp3.stem, "dur": round(dur, 3), "lead": round(lead, 3), "tail": round(tail, 3)}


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
        half[lang] = "".join(f"    '{r['id']}': [{r['lead']:.3f}, {r['dur'] - r['lead'] - r['tail']:.3f}],\n" for r in rows)
        print(f"{lang}：{len(rows)} 句，片长合计 {sum(r['dur'] for r in rows):.2f} 秒，"
              f"起句静音中位 {median([r['lead'] for r in rows]):.2f} 秒，片尾静音中位 {median([r['tail'] for r in rows]):.2f} 秒")
    head = [
        "/** 配音落点数据：每句的 [起句静音秒, 发声秒]，按句 id 查。由 script/voice-onsets.py 生成，不手改。",
        " *",
        f" * 量法：对 public/audio 里逐句 mp3 跑 ffmpeg silencedetect（{NOISE_DB}dB，静音段 ≥{int(MIN_SILENCE_SEC * 1000)}ms），",
        " * 起句静音 = 片头第一段静音，发声秒 = 片长 − 起句静音 − 片尾静音。",
        " * 按片长比例估的话，句末的词会落晚 0.6 到 0.9 秒（差在片尾静音），所以词级落点一律走 look/clock.ts 的 word。",
        " * 配完音（pipeline.py tts）会自己重量一次。",
        " */",
        "export const VOICE: Record<'zh' | 'en', Record<string, [number, number]>> = {",
    ]
    body = "".join(f"  {lang}: {{\n{half.get(lang, '')}  }},\n" for lang in AUDIO_DIRS)
    part = OUT.with_name(f".{OUT.name}.part")  # 先写在旁边再换名，写到一半断了，原来那份还在
    part.write_text("\n".join(head) + f"\n{body}}};\n", encoding="utf-8")
    os.replace(part, OUT)
    print(f"已写入 {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
