"""改哪里只渲哪里：没变的段从段库里拿，变了的才渲，最后接成整片。

`pipeline.py render` 在 render.reuse 打开时调它，不单独用。五步：
  1. 不打灯把全片跑一遍，每一帧算出三个短码：机位、桌上的东西、画面上的字（集里的 look/prints.tsx 算，frame_prints.mjs 收）。
  2. 照镜头和句子切段，一段里各帧的短码合起来就是这段的名字；灯光、颜色表、版本、渲染参数也算在名字里，改了就谁也对不上。
  3. 段库里有同名的直接用，没有的才渲。一段渲好就入库，断了接着渲。
  4. 按顺序接起来，画面不重新编码；声音整条另混。总帧数、每帧的时刻、每帧的字节、声音的长短都核过才算。
  5. 抽几帧旧段重渲，跟接好的整片比，对不上就不交片。

段库在 ~/Library/Application Support/vibe-video/render-store，环境变量 VIBE_VIDEO_RENDER_STORE 可以换地方。
整个删掉也没事，下次全渲一遍就又有了；30 天没用过的段自己会清。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import NamedTuple, Protocol

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engines
import langs
import mp4

STORE_ENV = "VIBE_VIDEO_RENDER_STORE"
DEFAULT_STORE = "~/Library/Application Support/vibe-video/render-store"
#: 一段这么多天没用过就清掉
KEEP_DAYS = 30
#: 同时渲几段，每段开一个页面。显卡是瓶颈，再多也不会更快，只是把开页面的那几秒藏起来。
WORKERS = 3
#: 抽几帧旧段重渲来比
PROBES = 4
#: 16×16 的小块里平均差到这么多级（满分 255），就不是编码的误差了
TOO_FAR = 12.0
#: 一帧三个短码各管什么，顺序跟 prints.tsx 里的一样
PARTS = ("机位", "桌上的东西", "画面上的字")
#: 集里写着「哪些源码改了看得出来」的那张单子
SEEN = "look/prints.json"


class Stop(Exception):
    """做不下去，说清楚原因就退，不交片。"""


class Seg(NamedTuple):
    label: str  # p1-06；一句里切了镜头，第二段起是 p1-06·2
    a: int
    b: int  # 不含
    name: str  # 段库里的文件名
    parts: tuple[str, str, str]  # 三个短码各自合起来

    @property
    def n(self) -> int:
        return self.b - self.a


class Camera(Protocol):
    """真正干活的那一头：打包、算指纹、渲、拼。测试里换成假的。"""

    def film(self) -> dict: ...
    def key(self) -> dict[str, str]: ...
    def sound_key(self) -> str: ...
    def render(self, a: int, b: int, out: Path) -> None: ...
    def sound(self, out: Path) -> None: ...
    def join(self, files: list[Path], sound: Path, out: Path) -> None: ...
    def differ(self, film: Path, frames: list[int]) -> dict[int, float]: ...


def sha(*parts: object) -> str:
    return hashlib.sha256(
        json.dumps(parts, ensure_ascii=False, sort_keys=True).encode()
    ).hexdigest()


# ── 切段 ─────────────────────────────────────────────────────────────


def split(film: dict, key: dict[str, str]) -> list[Seg]:
    """照镜头和句子切段。哪一帧的短码没收到，就给它一个谁也对不上的，那一段照渲。"""
    total, rows = film["total"], film["rows"]
    rows = [
        tuple(r) if r else (secrets.token_hex(8),) * 3
        for r in (rows + [None] * total)[:total]
    ]
    heads = {a: sid for sid, a, n in film["lines"]}
    tail = max((a + n for _, a, n in film["lines"]), default=0)
    marks = sorted(x for x in {0, *heads, tail, *film["cuts"]} if 0 <= x < total)
    out: list[Seg] = []
    label, nth = "片头", 1
    for a, b in zip(marks, [*marks[1:], total], strict=True):
        if a in heads or a == tail:
            label, nth = heads.get(a, "片尾"), 1
        else:
            nth += bool(out)
        parts = tuple(sha([r[i] for r in rows[a:b]])[:16] for i in range(3))
        out.append(
            Seg(
                label if nth == 1 else f"{label}·{nth}",
                a,
                b,
                sha(key, rows[a:b])[:32],
                parts,
            )
        )
    return out


# ── 段库 ─────────────────────────────────────────────────────────────


def store_root() -> Path:
    return Path(os.environ.get(STORE_ENV) or DEFAULT_STORE).expanduser()


class Store:
    """一集一种语言一个文件夹，一段一个 mp4，旁边一份 json 记着它多大、几帧、内容的指纹。"""

    def __init__(self, root: Path, slug: str, lang: str):
        self.root, self.dir = root, root / slug / lang
        self.dir.mkdir(parents=True, exist_ok=True)

    def part(self, name: str, ext: str = "mp4") -> Path:
        return self.dir / f"{name}.{os.getpid()}.part.{ext}"

    def put(self, name: str, tmp: Path, frames: int | None) -> Path:
        """验过才入库。先写旁边那份记录再改名：断在中间，记录跟文件对不上，下次认得出来。"""
        self._check(tmp, frames)
        out = self.dir / f"{name}{tmp.suffix}"
        side = {"size": tmp.stat().st_size, "sha256": _hash(tmp), "frames": frames}
        _write(out.with_suffix(".json"), side)
        os.replace(tmp, out)
        return out

    def get(
        self, name: str, frames: int | None, ext: str = "mp4"
    ) -> tuple[Path | None, str]:
        """→ (文件, '')；没有是 (None, '')；有但不能用是 (None, 坏在哪)。"""
        out = self.dir / f"{name}.{ext}"
        if not out.exists():
            return None, ""
        try:
            side = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
            if out.stat().st_size != side["size"]:
                raise mp4.Broken(
                    f"应该是 {side['size']} 字节，只有 {out.stat().st_size}"
                )
            if _hash(out) != side["sha256"]:
                raise mp4.Broken("内容跟入库时不一样")
            self._check(out, frames)
        except (OSError, ValueError, KeyError, TypeError) as e:
            return None, f"{e}" if isinstance(
                e, mp4.Broken
            ) else f"旁边那份记录读不了（{type(e).__name__}）"
        os.utime(out)
        return out, ""

    @staticmethod
    def _check(path: Path, frames: int | None) -> None:
        if frames is None:
            if [t.kind for t in mp4.tracks(path)] != ["soun"]:
                raise mp4.Broken("声音文件里不是只有一条声音")
        elif (got := len(mp4.picture(path).samples)) != frames:
            raise mp4.Broken(f"应该有 {frames} 帧，实际 {got} 帧")

    def last(self, film: str) -> dict:
        """→ 上一次渲这个文件时的账：管全片的各是什么样，每段几帧、三个短码。草渲和终渲各记各的。"""
        try:
            got = json.loads(
                (self.dir / f"last-{film}.json").read_text(encoding="utf-8")
            )
            return got if isinstance(got, dict) else {}
        except (OSError, ValueError):
            return {}

    def prune(self, now: float) -> tuple[int, int]:
        """清掉全库里 30 天没用过的段和一天前没写完的。只认自己起的名字。→ (清了几份, 还占多少字节)"""
        gone = left = 0
        for p in self.root.glob("*/*/*"):
            if not re.fullmatch(r"[0-9a-f]{32}(\.\d+\.part)?\.(mp4|m4a)", p.name):
                continue
            try:
                old = (
                    now - p.stat().st_mtime
                    > (1 if ".part." in p.name else KEEP_DAYS) * 86400
                )
                if old:
                    p.unlink()
                    p.with_suffix(".json").unlink(missing_ok=True)
                    gone += 1
                else:
                    left += p.stat().st_size
            except OSError:
                continue  # 别的渲染正好也在清
        return gone, left


def _hash(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _write(path: Path, data: dict) -> None:
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


# ── 为什么要渲 ───────────────────────────────────────────────────────


def why(seg: Seg, bad: str, key: dict[str, str], last: dict) -> str:
    """→ 这一段为什么要渲，跟上一次的记录比出来的。"""
    if bad:
        return f"库里那份坏了：{bad}"
    if not last.get("segs"):
        return "第一次渲"
    if moved := changed(key, last.get("key", {})):
        return f"管全片的变了：{'、'.join(moved)}"
    old = last["segs"].get(seg.label)
    if old is None:
        return "上一次没有这一段"
    n, *parts = old
    if n != seg.n:
        return f"长短变了，{n} 帧变成 {seg.n} 帧"
    diff = [w for w, x, y in zip(PARTS, seg.parts, parts, strict=False) if x != y]
    return f"{'、'.join(diff)}变了" if diff else "库里没有了"


def changed(key: dict[str, str], old: dict[str, str]) -> list[str]:
    return [k for k in {**key, **old} if key.get(k) != old.get(k)]


# ── 核整片 ───────────────────────────────────────────────────────────


def check_film(
    film: Path, files: list[Path], sound: Path, total: int, fps: float
) -> None:
    """接好的整片跟各段逐帧对：一帧不多、一帧不少、时刻均匀、声音从头到尾。不过就抛 Stop。"""
    try:
        pic, *more = [t for t in mp4.tracks(film) if t.kind == "vide"]
        want = [x for f in files for x in mp4.frames(f)]
        got = mp4.frames(film)
        ears = [t for t in mp4.tracks(film) if t.kind == "soun"]
        (ear,) = mp4.tracks(sound)
    except ValueError as e:
        raise Stop(f"接好的整片读不通：{e}") from e
    if more or len(ears) != 1:
        raise Stop(
            f"整片应该是一条画面、一条声音，实际 {1 + len(more)} 条、{len(ears)} 条"
        )
    if len(got) != total or len(want) != total:
        raise Stop(
            f"整片应该有 {total} 帧，接出来 {len(got)} 帧，各段加起来 {len(want)} 帧"
        )
    if got != want:
        i = next(i for i, (x, y) in enumerate(zip(got, want, strict=True)) if x != y)
        raise Stop(f"整片第 {i} 帧附近跟段里的对不上")
    step = pic.scale / fps
    whens = sorted(s.when for s in pic.samples)
    off = [i for i, t in enumerate(whens) if abs(t - i * step) > step / 100]
    if off:
        raise Stop(
            f"第 {off[0]} 帧放的时刻不对：该在 {off[0] / fps:.3f} 秒，写的是 {whens[off[0]] / pic.scale:.3f} 秒"
        )
    said = ears[0]
    if [s.size for s in said.samples] != [s.size for s in ear.samples]:
        raise Stop(
            f"声音封进去变了样：原来 {len(ear.samples)} 包，现在 {len(said.samples)} 包"
        )
    first, end = (
        (
            said.samples[0].when / said.scale,
            (said.samples[0].when + said.length) / said.scale,
        )
        if said.samples
        else (0, 0)
    )
    slack = 2 * 1024 / said.scale
    if (
        abs(first) > slack + 1e-6
        or not -1e-6 <= end - total / fps + 1 / fps <= 1 / fps + slack
    ):
        raise Stop(
            f"声画对不齐：画面 {total / fps:.3f} 秒，声音从 {first:.3f} 秒到 {end:.3f} 秒"
        )


def probes(old: list[Seg], k: int = PROBES) -> list[int]:
    """从用了旧的那些段里抽几帧：沿整片均匀挑，段里取当中那一帧。"""
    if not old:
        return []
    k = min(k, len(old))
    pick = {old[round(i * (len(old) - 1) / max(k - 1, 1))] for i in range(k)}
    return sorted((s.a + s.b) // 2 for s in pick)


def wobbly(loose: list[int], segs: list[Seg]) -> list[str]:
    """→ 哪几段里有「换个次序算就不一样」的帧，写成「p4-05 第 6605 到 6659 帧」。"""
    hit = [(s, [f for f in loose if s.a <= f < s.b]) for s in segs]
    return [f"{s.label} 第 {min(f)} 到 {max(f)} 帧" for s, f in hit if f]


# ── 一次渲染 ─────────────────────────────────────────────────────────


def reuse(cam: Camera, store: Store, out: Path, say=print) -> dict:
    """→ 这次的账：切成哪些段、渲了哪几段、各是为什么。任何一步不对都抛 Stop，out 不动。"""
    began = time.monotonic()
    film, key, last = cam.film(), cam.key(), store.last(out.stem)
    segs, fps = split(film, key), film["size"][2]
    for what in film.get("strange", []):
        say(
            f"⚠️  指纹认不出{what}，用到它的段每次都重渲；要省这几段，就教 prints.tsx 认它"
        )
    have: dict[str, Path] = {}
    todo: dict[str, tuple[Seg, str]] = {}
    for s in segs:
        if s.name in have or s.name in todo:
            continue
        path, bad = store.get(s.name, s.n)
        if path:
            have[s.name] = path
        else:
            todo[s.name] = (s, why(s, bad, key, last))
    old = [s for s in segs if s.name in have]
    for line in wobbly(film.get("loose", []), segs):
        say(
            f"⚠️  {line}画成什么样要看上一帧渲的是谁，整片渲会闪：场景里有东西不是每帧都写"
        )
    need = sum(s.n for s, _ in todo.values())
    say(
        f"全片 {film['total']} 帧切成 {len(segs)} 段：{len(segs) - len(old)} 段要渲（{need} 帧），{len(old)} 段用旧的"
    )
    for s, reason in todo.values():
        say(f"  渲 {s.label}（第 {s.a} 到 {s.b - 1} 帧）：{reason}")

    tune, _ = store.get(name := cam.sound_key()[:32], None, "m4a")
    spent = time.monotonic()

    def one(s: Seg) -> Path:
        tmp = store.part(s.name)
        try:
            cam.render(s.a, s.b, tmp)
            return store.put(s.name, tmp, s.n)
        except (Stop, OSError, ValueError, subprocess.SubprocessError) as e:
            raise Stop(f"{s.label} 没渲成：{e}") from e
        finally:
            tmp.unlink(missing_ok=True)

    def voice() -> Path:
        tmp = store.part(name, "m4a")
        try:
            cam.sound(tmp)
            return store.put(name, tmp, None)
        except (Stop, OSError, ValueError, subprocess.SubprocessError) as e:
            raise Stop(f"声音没混成：{e}") from e
        finally:
            tmp.unlink(missing_ok=True)

    rate = last.get("rate")
    with ThreadPoolExecutor(1) as side, ThreadPoolExecutor(WORKERS) as pool:
        # 声音只费处理器，跟画面一起跑；长的段先渲，最后不会只剩一段在渲
        ear = None if tune else side.submit(voice)
        order = sorted((s for s, _ in todo.values()), key=lambda s: -s.n)
        jobs = {pool.submit(one, s): s for s in order}
        done = 0
        try:
            for job in as_completed(jobs):
                s = jobs[job]
                have[s.name] = job.result()
                done += s.n
                pace = done / (time.monotonic() - spent)
                left = (need - done) / pace / 60
                say(f"  好了 {s.label}，{done}/{need} 帧，大约还要 {left:.1f} 分钟")
            if need >= 200:  # 太少的话，大半时间在开页面，算不准
                rate = pace
            tune = tune or ear.result()
        except BaseException:
            pool.shutdown(cancel_futures=True)  # 正在渲的让它渲完入库，下次接着用
            raise

    part = out.with_name(f".{out.stem}.{os.getpid()}.part.mp4")
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        files = [have[s.name] for s in segs]
        if len({mp4.picture(f).setup for f in set(files)}) > 1:
            raise Stop("几段的编码参数不一样，接起来有的放不出来")
        cam.join(files, tune, part)
        check_film(part, files, tune, film["total"], fps)
        # 单独重渲一帧，得跟挨着渲出来的一样才能比；不一样的段上面已经点过名
        look = probes([s for s in old if s.a in film["firm"]])
        far = cam.differ(part, look) if look else {}
        if wrong := [f for f in look if not far.get(f, math.inf) <= TOO_FAR]:
            named = "、".join(
                next(f"{s.label}（第 {f} 帧）" for s in segs if s.a <= f < s.b)
                for f in wrong
            )
            raise Stop(
                f"旧段跟现在渲出来的不一样：{named}。指纹漏算了什么，这一版不交。先整片渲：加 --no-reuse；段库在 {store.dir}，删掉就全部重来"
            )
        os.replace(part, out)
    finally:
        part.unlink(missing_ok=True)

    _write(
        store.dir / f"last-{out.stem}.json",
        {"key": key, "rate": rate, "segs": {s.label: [s.n, *s.parts] for s in segs}},
    )
    gone, size = store.prune(time.time())
    spare = film["total"] - sum(s.n for s in segs if s.name in todo)
    took = (time.monotonic() - began) / 60
    saved = f"，少渲 {spare} 帧" + (
        f"，省了约 {spare / rate / 60:.0f} 分钟（每秒渲 {rate:.1f} 帧）"
        if rate and spare
        else ""
    )
    say(
        f"✅ {out.name}：{len(todo)} 段新渲、{len(old)} 段用旧的，{took:.1f} 分钟{saved}"
    )
    if old and not look:
        say("⚠️  用旧的那几段都没法单独抽一帧来比，这次没抽查")
    if look:
        say(
            f"   抽了 {len(look)} 帧旧段重渲来比，最大差 {max(far.values()):.1f} 级（{TOO_FAR:.0f} 级以上不交片）"
        )
    say(
        f"   段库 {size / 1e6:.0f} MB，在 {store.root}"
        + (f"，这次清了 {gone} 份 {KEEP_DAYS} 天没用过的" if gone else "")
    )
    return {
        "segs": segs,
        "made": [s.label for s, _ in todo.values()],
        "why": {s.label: w for s, w in todo.values()},
    }


# ── Remotion ─────────────────────────────────────────────────────────


def supports(video: Path) -> bool:
    """这一集的画面代码会不会算指纹：src 里有那张单子就算会。"""
    return (video / "src" / SEEN).is_file()


class Remotion:
    """Camera 的真身。渲染一律走 remotion 的命令行：集里的 remotion.config.ts 只有命令行认。"""

    def __init__(
        self,
        root: Path,
        lang: str,
        scale: float | None,
        jpeg: int | None,
        temp: Path,
        props: dict | None = None,
    ):
        self.root, self.video, self.lang, self.temp = root, root / "video", lang, temp
        self.scale, self.jpeg = scale, jpeg
        self.props = {
            **({} if lang == langs.PRIMARY else {"lang": lang}),
            **(props or {}),
        }
        self.pack = temp / "bundle"

    def _run(self, *args: object) -> None:
        cmd = ["./node_modules/.bin/remotion", *map(str, args)]
        r = subprocess.run(
            cmd,
            cwd=self.video,
            capture_output=True,
            check=False,
            text=True,
            stdin=subprocess.DEVNULL,
        )
        if r.returncode:
            raise Stop(
                f"remotion {args[0]} 退出 {r.returncode}：\n{(r.stderr or r.stdout)[-1500:]}"
            )

    def _render(
        self, out: Path, *args: object, look: bool = True, **props: object
    ) -> None:
        both = {**self.props, **props}
        size = (
            (["--scale", self.scale] if self.scale else [])
            + (["--jpeg-quality", self.jpeg] if self.jpeg else [])
            if look
            else []
        )
        self._run(
            "render",
            self.pack,
            "Main",
            out,
            *size,
            *(["--props", json.dumps(both)] if both else []),
            "--log=error",
            *args,
        )

    def film(self) -> dict:
        self._run("bundle", "--out-dir", self.pack, "--log=error")
        out = self.temp / "prints.json"
        parts = max(2, min(4, (os.cpu_count() or 4) - 2))
        cmd = [
            "node",
            str(Path(__file__).with_name("frame_prints.mjs")),
            str(self.video),
            str(self.pack),
            str(out),
            str(parts),
            json.dumps(self.props),
        ]
        r = subprocess.run(
            cmd, capture_output=True, check=False, text=True, stdin=subprocess.DEVNULL
        )
        if r.returncode or not out.is_file():
            raise Stop(f"指纹没算成：\n{(r.stderr or r.stdout)[-1500:]}")
        self.got = json.loads(out.read_text(encoding="utf-8"))
        if "total" not in self.got:
            raise Stop("指纹没算成：画面代码一行也没报")
        return self.got

    def _versions(self) -> dict[str, str]:
        """装着的依赖各是哪一版，按 node_modules 里的算，不按 package.json 写的算。"""
        pkg = json.loads((self.video / "package.json").read_text(encoding="utf-8"))
        out = {}
        for name in sorted(pkg.get("dependencies", {})):
            path = self.video / "node_modules" / name / "package.json"
            out[name] = (
                json.loads(path.read_text(encoding="utf-8"))["version"]
                if path.is_file()
                else "没装"
            )
        chrome = self.video / "node_modules/.remotion/chrome-headless-shell/VERSION"
        out["chrome"] = (
            chrome.read_text(encoding="utf-8").strip() if chrome.is_file() else "不知道"
        )
        return out

    def _sources(self) -> dict[str, str]:
        src = self.video / "src"
        files = [
            *(p for p in src.rglob("*") if p.is_file() and not p.name.startswith(".")),
            self.video / "remotion.config.ts",
        ]
        return {
            p.relative_to(
                src if p.is_relative_to(src) else self.video
            ).as_posix(): _hash(p)[:16]
            for p in sorted(files)
        }

    def _common(self) -> dict[str, str]:
        """src 里管全片的那些文件：去掉 seen 里的，它们画出来什么逐帧都算得到。"""
        seen = tuple(
            json.loads((self.video / "src" / SEEN).read_text(encoding="utf-8"))["seen"]
        )
        return {k: v for k, v in self._sources().items() if not k.startswith(seen)}

    def key(self) -> dict[str, str]:
        """管全片的东西，各是什么样。哪一样变了，所有旧段都不再用。"""
        conf = (self.video / "remotion.config.ts").read_text(encoding="utf-8")
        jpeg = self.jpeg or next(
            iter(
                re.findall(r"^\s*Config\.setJpegQuality\((\d+)\)", conf, re.MULTILINE)
            ),
            "缺省",
        )
        return {
            **self._common(),
            **self._versions(),
            "算指纹的脚本": _hash(Path(__file__).with_name("frame_prints.mjs"))[:16],
            "语言": self.lang,
            "画面大小和帧率": "×".join(map(str, self.got["size"])),
            "缩放": f"{float(self.scale or 1):g}",
            "截图质量": str(jpeg),
            "灯数和清晰度": json.dumps(
                {k: v for k, v in self.props.items() if k != "lang"}
            ),
            "系统和芯片": f"{platform.system()} {platform.mac_ver()[0] or platform.release()} {platform.machine()}",
        }

    def sound_key(self) -> str:
        """声音由配音、时间轴和管全片的代码定。场景和道具不算：只要声音时布景不搭，它们出不了声。"""
        voice, pace = self.video / "public/audio", self.video / "src/timing.json"
        files = {
            p.relative_to(self.video).as_posix(): _hash(p)
            for p in [*sorted(voice.rglob("*")), pace]
            if p.is_file()
        }
        return sha(files, self._common(), self._versions(), self.lang)

    def render(self, a: int, b: int, out: Path) -> None:
        self._render(out, f"--frames={a}-{b - 1}", "--muted", "--concurrency=1")

    def sound(self, out: Path) -> None:
        self._render(out, "--codec=aac", "--concurrency=4", look=False, sound=True)

    def _ffmpeg(self, *args: object) -> None:
        t = engines.tool(self.root)
        r = subprocess.run(
            [*t.argv, "-v", "error", "-y", *map(str, args)],
            cwd=t.cwd,
            capture_output=True,
            check=False,
            text=True,
            stdin=subprocess.DEVNULL,
        )
        if r.returncode:
            raise Stop(f"ffmpeg 退出 {r.returncode}：\n{r.stderr[-1500:]}")

    def join(self, files: list[Path], sound: Path, out: Path) -> None:
        room = self.temp / "join"
        shutil.rmtree(room, ignore_errors=True)
        room.mkdir()
        for i, f in enumerate(files):
            # 段库的路径里有空格，单子里只写不带怪字的短名
            (room / f"{i:05d}.mp4").symlink_to(f)
        names = "".join(f"file '{i:05d}.mp4'\n" for i in range(len(files)))
        (room / "list.txt").write_text(names, encoding="utf-8")
        both = ["-f", "concat", "-i", room / "list.txt", "-i", sound]
        # 「Made with Remotion」那句从声音文件里带过来，跟整片渲的一样
        keep = ["-map", "0:v:0", "-map", "1:a:0", "-map_metadata", 1, "-c", "copy"]
        like = ["-video_track_timescale", 90000, "-movflags", "+faststart"]
        self._ffmpeg(*both, *keep, *like, out)

    def differ(self, film: Path, frames: list[int]) -> dict[int, float]:
        """这几帧现在重渲一遍，跟整片里的比 → {帧: 差得最多的那个小块平均差几级}。"""
        now, then = self.temp / "now", self.temp / "then"
        for d in (now, then):
            shutil.rmtree(d, ignore_errors=True)
            d.mkdir()
        self._render(now, "--sequence", "--muted", "--concurrency=1", "--image-format=jpeg", "--image-sequence-pattern=[frame].[ext]",
                     f"--frames={','.join(f'{f}-{f}' for f in frames)}")  # fmt: skip
        fps, out = self.got["size"][2], {}
        for f in frames:
            self._ffmpeg(
                "-ss",
                f"{max(0, f - 0.5) / fps:.6f}",
                "-i",
                film,
                "-frames:v",
                1,
                then / f"{f}.png",
            )
            fresh = [p for p in now.iterdir() if p.stem.isdigit() and int(p.stem) == f]
            out[f] = gap(fresh[0], then / f"{f}.png") if fresh else math.inf
        return out


def gap(a: Path, b: Path, cell: int = 16) -> float:
    """两张图差得最多的那个小块，平均差几级。编码的误差散在各处，东西动了会堆在一块里。"""
    import numpy as np
    from PIL import Image

    x, y = (np.asarray(Image.open(p).convert("RGB"), np.float32) for p in (a, b))
    if x.shape != y.shape:
        return math.inf
    d = np.abs(x - y).mean(2)
    h, w = (n // cell * cell for n in d.shape)
    return float(d[:h, :w].reshape(h // cell, cell, w // cell, cell).mean((1, 3)).max())


def main() -> int:
    ap = argparse.ArgumentParser(
        description="改哪里只渲哪里（pipeline.py render 调它）"
    )
    ap.add_argument("--project", type=Path, required=True)
    ap.add_argument("--lang", type=langs.validate, default=langs.PRIMARY)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--scale", type=float)
    ap.add_argument("--jpeg-quality", type=int)
    ap.add_argument(
        "--props",
        type=json.loads,
        default={},
        help="试的时候用：灯数 lamps、清晰度 res",
    )
    a = ap.parse_args()
    root = a.project.resolve()
    temp = Path(tempfile.mkdtemp(prefix="vibe-video-render-"))
    try:
        cam = Remotion(root, a.lang, a.scale, a.jpeg_quality, temp, a.props)
        reuse(
            cam,
            Store(store_root(), root.name, a.lang),
            a.out.resolve(),
            lambda x: print(x, flush=True),
        )
    except (Stop, OSError, mp4.Broken) as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 1
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
