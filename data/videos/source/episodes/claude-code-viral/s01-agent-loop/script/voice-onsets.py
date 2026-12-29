"""量配音落点，生成 video/src/design/voice.ts：每句的 [起句静音秒, 发声秒]。

场景里的词级落点（useAnchors 的 land 和 word）查的是这份表。换配音（pipeline.py tts）之后跑一次，
用法（在工作区内，$P 是本集目录）：

    uv run --no-project python $P/script/voice-onsets.py

量法：对 public/audio 里逐句 mp3 跑 ffmpeg silencedetect（-38dB，静音段 ≥60ms）。
起句静音 = 片头第一段静音；片尾静音 = 一直延续到片尾的那段静音；发声秒 = 片长 − 起句静音 − 片尾静音。
ffmpeg 取 PATH 上的，没有就用 video/node_modules 里 Remotion 自带的那一份。只用标准库。
"""

from __future__ import annotations

import datetime as dt
import json
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VIDEO = ROOT / "video"
OUT = VIDEO / "src" / "design" / "voice.ts"
#: 主语言的配音目录没有后缀，其余语言落同名子目录（与 src/i18n.tsx 的 audioDir 同口径）。
AUDIO_DIRS = {"zh": "public/audio", "en": "public/audio/en"}
NOISE_DB = -38
MIN_SILENCE_SEC = 0.06


def ffmpeg() -> list[str]:
    exe = shutil.which("ffmpeg")
    return [exe] if exe else [str(VIDEO / "node_modules" / ".bin" / "remotion"), "ffmpeg"]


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
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", log)
    if not m:
        raise SystemExit(f"{mp3.name}: 读不到片长")
    dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    # 片头：第一段静音从 0 附近开始才算起句静音；片尾：最后一段静音没有对应的 silence_end，或者一直响到片尾。
    lead = ends[0] if starts and ends and starts[0] < 0.02 else 0.0
    tail = dur - starts[-1] if starts and (len(ends) < len(starts) or ends[-1] >= dur - 0.01) else 0.0
    return {"id": mp3.stem, "dur": round(dur, 3), "lead": round(lead, 3), "tail": round(tail, 3)}


def median(xs: list[float]) -> float:
    return sorted(xs)[len(xs) // 2]


def main() -> None:
    rows: dict[str, list[dict[str, float]]] = {}
    for lang, rel in AUDIO_DIRS.items():
        items = json.loads((VIDEO / rel / "manifest.json").read_text(encoding="utf-8"))
        items = items if isinstance(items, list) else items["sentences"]
        rows[lang] = [measure(VIDEO / rel / f"{it['id']}.mp3") for it in items]
        print(f"{lang}：{len(rows[lang])} 句，片长合计 {sum(r['dur'] for r in rows[lang]):.2f} 秒，"
              f"起句静音中位 {median([r['lead'] for r in rows[lang]]):.2f} 秒，片尾静音中位 {median([r['tail'] for r in rows[lang]]):.2f} 秒")
    zh, en = rows["zh"], rows["en"]
    stat = lambda rs: f"起句静音中位 {median([r['lead'] for r in rs]):.2f} 秒、片尾静音中位 {median([r['tail'] for r in rs]):.2f} 秒"
    out = [
        "/** 配音落点数据：每句的 [起句静音秒, 发声秒]，按句 id 查。由 script/voice-onsets.py 生成，不手改。",
        " *",
        f" * 量法：对 public/audio 里逐句 mp3 跑 ffmpeg silencedetect（{NOISE_DB}dB，静音段 ≥{int(MIN_SILENCE_SEC * 1000)}ms），",
        " * 起句静音 = 片头第一段静音，发声秒 = 片长 − 起句静音 − 片尾静音。",
        f" * {dt.date.today().isoformat()} 量的两版：zh {stat(zh)}；en {stat(en)}。",
        " * 按片长比例估的话，句末的词会落晚 0.6 到 0.9 秒（差在片尾静音），所以词级落点一律走 useAnchors 的 land。",
        " * 换配音后重量一次（命令见集内 README 的「词级落点」）。",
        " */",
        "export const VOICE: Record<'zh' | 'en', Record<string, [number, number]>> = {",
    ]
    for lang in ("zh", "en"):
        out.append(f"  {lang}: {{")
        out += [f"    '{r['id']}': [{r['lead']:.3f}, {r['dur'] - r['lead'] - r['tail']:.3f}]," for r in rows[lang]]
        out.append("  },")
    out.append("};")
    OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"已写入 {OUT.relative_to(ROOT)}")
    for r in (zh[0], en[0]):
        print(r)


if __name__ == "__main__":
    main()
