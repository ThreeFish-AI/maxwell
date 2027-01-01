"""替身：验收时顶替 uv、pnpm、remotion、tsc。只有要联网、要显卡、要装东西的几步是假的，别的脚本照真的跑。

第一个参数是自己顶替谁。FAKE_STOP=render 时渲染那一步中途退出，FAKE_FILM 换一个值就是换了一版成片。
"""

import json
import os
import subprocess
import sys
from pathlib import Path


def film(out: Path) -> None:
    if os.environ.get("FAKE_STOP") == "render":
        print("（替身）渲到一半被停掉")
        sys.exit(130)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(f"假成片 {out.name} {os.environ.get('FAKE_FILM', '1')}".encode())


def after(args: list[str], flag: str, other: str = "") -> str:
    joined = next((a.split("=", 1)[1] for a in args if a.startswith(flag + "=")), None)
    return joined or (args[args.index(flag) + 1] if flag in args else other)


def voice(script: Path, args: list[str]) -> None:
    """假配音：每句一秒。"""
    if "--plan" in args:
        return
    project = Path(after(args, "--project") or script.resolve().parents[1])
    lang = after(args, "--narration-lang", "zh")
    sfx, sub = ("", "") if lang == "zh" else (f".{lang}", lang)
    items = json.loads((project / f"script/narration{sfx}.json").read_text(encoding="utf-8"))
    home = project / "video/public/audio" / sub
    home.mkdir(parents=True, exist_ok=True)
    for x in items:
        (home / f"{x['id']}.mp3").write_bytes(b"mp3")
    rows = [{k: x[k] for k in ("id", "scene", "text")} | {"durationSec": 1.0} for x in items]
    (home / "manifest.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")


def main(me: str, args: list[str]) -> int:
    if me == "pnpm":
        home = Path("node_modules/.bin")
        if args[:1] == ["install"]:
            home.mkdir(parents=True, exist_ok=True)
            for name in ("remotion", "tsc"):
                (home / name).write_text(f'#!/bin/sh\nexec "{sys.executable}" "{__file__}" {name} "$@"\n')
                (home / name).chmod(0o755)
        return 0
    if me == "remotion":
        if args[:1] == ["render"]:
            film(Path(args[2]))
        if args[:1] == ["ffmpeg"]:  # 配完音会自动量落点，片长是向它问的
            print("size=N/A time=00:00:01.00 bitrate=N/A", file=sys.stderr)
        return 0
    if me != "uv" or args[:1] != ["run"]:
        return 0
    rest = args[1:]
    while rest and rest[0].startswith("-"):
        rest = rest[2 if rest[0] in ("--with", "--python", "-p", "--extra", "--directory") else 1 :]
    if rest and Path(rest[0]).name.startswith("python"):
        rest = rest[1:]
    if not rest:
        return 0
    script = Path(rest[0])
    if script.name == "tts.py":
        voice(script, rest[1:])
        return 0
    if script.name == "render_reuse.py":
        film(Path(after(rest, "--out")))
        return 0
    # 内容门、信源核验、抽帧体检都要真稿子、真片子，这里不判
    if script.name in ("check_script.py", "check_archify_coverage.py", "source_ledger.py", "qa_frames.py", "frames.py"):
        return 0
    return subprocess.run([sys.executable, *rest], check=False).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2:]))
