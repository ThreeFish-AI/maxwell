"""系列自己的画风：认出哪些集套了、哪些文件归它管。

一个系列要有自己的画风，就在工作区的 `series-assets/<系列>/` 里放一份共用的 `skeleton/` 和一个 `look.py`
（`sync` 把共用件盖到集上并写锁单，`check` 查有没有走样）；`<系列>` 就是 `episodes/` 下那一级目录名。

集里有没有锁单 `look.lock.json` 是唯一的判据。有：锁单里列的文件归 `look.py` 查，骨架门不再拿通用模板去比，
颜色和对比度认 `look.json`。没有：各脚本照原来的路走，输出一个字都不变。这里只读不写，锁单格式归 `look.py` 定。

系列还可以放两样，不放就照通用的走：`series.toml` 写全系列的开关，眼下只有 `captions`；
`episode-README.md.tmpl` 是新集的 README 模板，认 `{{SLUG}}`、`{{TITLE}}`。
"""

from __future__ import annotations

import json
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paths  # noqa: E402

LOCK = "look.lock.json"
LOOK = "video/src/look/look.json"
SETTINGS = "series.toml"
README = "episode-README.md.tmpl"


def home(series: str) -> Path:
    """这个系列放共用件的目录。"""
    return paths.WORKSPACE / "series-assets" / series


def styled() -> list[str]:
    """工作区里自带画风的系列。"""
    return sorted(p.parent.name for p in home("").glob("*/skeleton") if p.is_dir())


def _read(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        sys.exit(f"FAIL: {path} 读不了：{e}\n  —— 跑一次系列的 look.py sync 重新套上")


def owned(root: Path) -> frozenset[str]:
    """锁单里列的共用件；没套画风的集是空的。"""
    lock = root / LOCK
    return frozenset(_read(lock)["files"]) if lock.is_file() else frozenset()


def look(root: Path) -> dict | None:
    """这一集的 `look.json`；没套画风的集是 None。"""
    return _read(root / LOOK) if (root / LOCK).is_file() else None


def checker(root: Path) -> Path | None:
    """查这一集画风的 `look.py`；没套画风的集是 None。"""
    return (
        home(root.resolve().parent.name) / "look.py"
        if (root / LOCK).is_file()
        else None
    )


def readme(series: str) -> Path | None:
    """这个系列给新集用的 README 模板；没有就是 None，用通用骨架那份。"""
    path = home(series) / README
    return path if path.is_file() else None


def captions(root: Path) -> bool:
    """成片旁边放不放字幕文件（srt、vtt）。系列写了 `captions = false` 才不放。"""
    if not (root / LOCK).is_file():
        return True
    path = home(root.resolve().parent.name) / SETTINGS
    if not path.is_file():
        return True
    try:
        said = tomllib.loads(path.read_text(encoding="utf-8")).get("captions", True)
    except (OSError, ValueError) as e:
        sys.exit(f"FAIL: {path} 读不了：{e}")
    if not isinstance(said, bool):
        sys.exit(f"FAIL: {path} 的 captions 只认 true、false，现在写的是 {said!r}")
    return said
