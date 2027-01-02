#!/usr/bin/env python3
"""爆款科普共用件的验收：一条一行，打「过」或「没过：看到了什么」，有一条没过就退出 1。

  uv run --no-project --offline --with numpy --with pillow python check.py <工作区根目录> [--base <提交>] [--only 3,4] [-v]

工作区只读，每条都在临时目录里的拷贝上做，做完删掉。拿来比的老版本是工作区跟 origin/main 分叉的那个提交
（不是 git 工作区就用主仓的 origin/main），--base 可以另指。替身在 shim.py：只有配音、渲染、装依赖是假的。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

sys.dont_write_bytecode = True  # 这个文件夹里不留 __pycache__
from launch import PREFIX, Job, ask, clone  # noqa: E402

HERE = Path(__file__).resolve().parent
MAIN = Path.home() / "Documents/projects/aurelius/maxwell"
SRC, SKILL, SERIES, FIRST = "data/videos/source", "skills/arsenal/vibe-video", "claude-code-viral", "s01-agent-loop"
OLD = ("agent-infra/agent-skills", "claude-code-harness/chapters-01-loop")  # 一集 edge 配音，all 走得通；一集克隆声，all 会拒绝
LOCK, BROWSER = "look.lock.json", ".srt .vtt .ass .sbv"
CACHE: dict[tuple, bytes] = {}
SKIP = {"node_modules", "out", "__pycache__", ".git", ".DS_Store", ".pytest_cache", ".ruff_cache"}

#: uv 的替身：配音、渲染交给 shim.py；内容门、信源、抽帧要真稿子真片子，这里不判；别的脚本照真的跑。
UV = """[ "$1" = run ] || exit 0
shift
while :; do case "$1" in --with|--python|-p|--extra|--directory) shift 2;; -*) shift;; *) break;; esac; done
case "${1##*/}" in python|python3) shift;; esac
case "${1##*/}" in
  check_script.py|check_archify_coverage.py|source_ledger.py|qa_frames.py|frames.py) exit 0;;
  tts.py|render_reuse.py) exec PY SHIM uv "$@";;
esac
exec PY "$@\""""


class Seen:
    """一条里看到的毛病。want 不成立就记一笔；also 是不算分、但该让人知道的。"""

    def __init__(self) -> None:
        self.bad: list[str] = []
        self.also: list[str] = []
        self.log: list[str] = []

    def want(self, ok: object, what: str, said: str = "") -> bool:
        self.log.append(f"{'过  ' if ok else '没过'} {what}")
        if not ok:
            self.bad.append(what + (f"（它说：{tail(said)}）" if said.strip() else ""))
        return bool(ok)


def tail(text: str, n: int = 160) -> str:
    lines = [x.strip() for x in text.strip().splitlines() if x.strip()]
    return " / ".join(lines[-3:])[-n:]


def brief(names, n: int = 5) -> str:
    names = [re.sub(r"^.* (?=v\d+\.)", "…", str(x)) for x in names]  # 成片的名字很长，只留版本号
    return "、".join(names[:n]) + (f" 等 {len(names)} 个" if len(names) > n else "")


# ── 工作区的拷贝 ─────────────────────────────────────────────────────


def leave(folder: str, names: list[str]) -> list[str]:
    return [n for n in names if n in SKIP or n.endswith((".mp4", ".mp3", ".wav", ".pyc")) or (n == "audio" and Path(folder).name == "public")]


def files(root: Path) -> dict[str, bytes]:
    """目录里的每个文件，产物和依赖不算。"""
    out = {}
    for folder, dirs, names in os.walk(root):
        gone = set(leave(folder, dirs + names))
        dirs[:] = sorted(d for d in dirs if d not in gone)
        for n in sorted(set(names) - gone):
            p = Path(folder) / n
            st = p.lstat()
            key = (str(p), st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
            if key not in CACHE:  # 没动过的不重读
                CACHE[key] = os.readlink(p).encode() if p.is_symlink() else p.read_bytes()
            out[p.relative_to(root).as_posix()] = CACHE[key]
    return out


def take(src: Path, dst: Path) -> None:
    """从工作区拿一份干净的，产物和依赖不要。里头没有这些的目录整个分过来，省得一个个开文件。"""
    if not src.is_dir() or src.is_symlink() or not any(leave(folder, dirs + names) for folder, dirs, names in os.walk(src)):
        clone(src, dst)
        return
    dst.mkdir()
    names = os.listdir(src)
    for n in set(names) - set(leave(str(src), names)):
        take(src / n, dst / n)


def differ(a: dict[str, bytes], b: dict[str, bytes]) -> list[str]:
    return sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))


class Space:
    """一份可以随便改的工作区。"""

    def __init__(self, tmp: Path, origin: Path, *episodes: str) -> None:
        self.tmp, self.ws, self.skill = tmp, tmp / "repo" / SRC, tmp / "repo" / SKILL
        self.ws.parent.mkdir(parents=True)
        self.skill.parent.mkdir(parents=True)
        clone(origin / SKILL, self.skill)
        clone(origin / SRC, self.ws)
        for e in episodes:
            if not (self.ws / "episodes" / e).exists():
                (self.ws / "episodes" / e).parent.mkdir(parents=True, exist_ok=True)
                clone(origin / "episodes" / e, self.ws / "episodes" / e)
        self.home, self.eps, self.archive = self.ws / "series-assets" / SERIES, self.ws / "episodes" / SERIES, tmp / "归档"
        self.skeleton = self.home / "skeleton"
        self.eps.mkdir(parents=True, exist_ok=True)
        (tmp / "home").mkdir()
        (tmp / "bin").mkdir()
        for name, text in (("uv", UV), ("pnpm", 'exec PY SHIM pnpm "$@"')):
            (tmp / "bin" / name).write_text("#!/bin/sh\n" + text.replace("PY", f'"{sys.executable}"').replace("SHIM", f'"{HERE / "shim.py"}"') + "\n")
            (tmp / "bin" / name).chmod(0o755)

    def run(self, *argv: object, cwd: Path | None = None, **more: str) -> tuple[int, str]:
        env = {k: v for k, v in os.environ.items() if not k.startswith(("VIBE_VIDEO_", "PYTHON", "UV_", "VIRTUAL_ENV", "FAKE_"))}
        env |= {
            "PATH": f"{self.tmp / 'bin'}:{env.get('PATH', '')}", "HOME": str(self.tmp / "home"), "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1",
            "VIBE_VIDEO_WORKSPACE": str(self.ws), "VIBE_VIDEO_HOME": str(self.skill), "VIBE_VIDEO_DELIVER_ROOT": str(self.archive),
        }  # fmt: skip
        rc, said = ask([str(x) for x in argv], cwd or self.ws, env | more, 45)
        if rc == 124:  # 卡死了就不往下试了，不然每一步都要等满
            raise TimeoutError(f"{' '.join(Path(str(x)).name for x in argv[1:4])} 45 秒没跑完")
        return rc, said

    def look(self, *argv: object) -> tuple[int, str]:
        return self.run(sys.executable, self.home / "look.py", *argv)

    def pipe(self, ep: Path, *argv: object, **more: str) -> tuple[int, str]:
        return self.run(sys.executable, self.skill / "scripts/pipeline.py", "--project", ep, *argv, **more)

    def scaffold(self, slug: str, title: str, series: str | None = SERIES) -> tuple[Path, int, str]:
        rc, out = self.run(sys.executable, self.skill / "scripts/scaffold.py", slug, "--title", title, *(["--series", series] if series else []))
        return self.ws / "episodes" / (series or "") / slug, rc, out

    def new(self, slug: str, title: str = "多一个工具，循环一行不改") -> Path:
        """建一集，登记上，写三句稿子。建不出来就抛，这一条算没过。"""
        ep, rc, out = self.scaffold(slug, title)
        if rc or not (ep / LOCK).is_file():
            raise RuntimeError(f"scaffold.py --series {SERIES} 建不出新集，退出码 {rc}：{tail(out)}")
        path = self.ws / "series.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        mine = next(s for s in data["seriesList"] if s["id"] == SERIES)["episodes"]
        mine.append(mine[0] | {"episode": len(mine) + 1, "slug": slug, "title": title, "path": f"episodes/{SERIES}/{slug}"})
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        said = "# 逐字稿\n\n## P0 开头\n\n- [p0-01] 先说清楚今天要做什么。\n- [p0-02] 接着往下讲。\n\n## P1 收尾\n\n- [p1-01] 讲完就收尾。\n"
        (ep / "script/narration.md").write_text(said, encoding="utf-8")
        plan = ep / "script/planning.md"
        plan.write_text(plan.read_text(encoding="utf-8").rstrip() + "\n\n成本档位: 草集\n", encoding="utf-8")  # 草集不用主人点头，才走得到终渲
        return ep

    def delivered(self) -> dict[str, bytes]:
        return {p.relative_to(self.archive).as_posix(): p.read_bytes() for p in sorted(self.archive.rglob("*")) if p.is_file()} if self.archive.is_dir() else {}


def beside(names) -> list[str]:
    """名单里的字幕文件。"""
    return [x for x in names if Path(x).suffix.lower() in BROWSER.split()]


def captions(ep: Path, lang: str = "") -> None:
    """假的字幕，比成片和配音都新。"""
    (ep / "out").mkdir(exist_ok=True)
    for fmt in ("srt", "vtt"):
        (ep / f"out/captions{lang}.{fmt}").write_text("1\n00:00:00,000 --> 00:00:01,000\n假字幕\n", encoding="utf-8")


# ── 1、2 交付 ────────────────────────────────────────────────────────


def no_subtitles(s: Seen, w: Callable[..., Space], **_) -> None:
    """新集走到交付，旁边没有字幕文件"""
    box = w(f"{SERIES}/{FIRST}")
    ep = box.new("s02-tool-use")
    out = ep / "out"

    # all：先在渲染那一步停掉，再跑一次
    box.pipe(ep, "all", FAKE_STOP="render")
    rc, said = box.pipe(ep, "all")
    if s.want(rc == 0 and (out / "draft.mp4").is_file(), "pipeline.py all 走不到草渲", said):
        s.want(not beside(x.name for x in out.iterdir()), f"pipeline.py all 在成片旁边放了 {brief(sorted(beside(x.name for x in out.iterdir())))}")

    # README：提没提；前几步 all 走过了，这里照着走最后交付那一串
    readme = (ep / "README.md").read_text(encoding="utf-8")
    told = [(n, x.strip()) for n, x in enumerate(readme.splitlines(), 1) if re.search(r"导出字幕|外挂字幕|\bcaptions\b|\b(?:srt|vtt)\b", x, re.I)]
    asks = [(n, x) for n, x in told if not re.search(r"[不别没无]", x)]
    s.want(not asks, f"README 第 {'、'.join(str(n) for n, _ in asks)} 行还叫人弄字幕文件：{asks[0][1][-40:] if asks else ''}")
    if len(told) > len(asks):
        s.also.append(f"README 第 {'、'.join(str(n) for n, x in told if (n, x) not in asks)} 行提到字幕文件，说的是不带")
    for old in out.glob("captions*"):
        old.unlink()
    code = "\n".join(re.findall(r"^```(?:bash|sh|shell)?\n(.*?)^```", readme, re.S | re.M))
    steps = re.sub(r"(&&|\\)[ \t]*\n\s*", lambda m: "&& " if m[1] == "&&" else " ", code).splitlines()  # 一串命令接成一行
    chain = next((x for x in steps if " deliver" in x and not x.lstrip().startswith("#")), "")
    names = {"T": str(box.skill), "W": str(box.ws)}

    def filled(text: str) -> str:
        return re.sub(r"\$\{?(\w+)\}?", lambda m: names.get(m[1], m[0]), text)

    for x in steps:
        if m := re.match(r"([A-Z]\w*)=(\S+)", x):
            names[m[1]] = filled(m[2].strip("'\""))
    names["P"] = names.get("P", "") if Path(names.get("P", "-")).is_dir() else str(ep)
    rc, said = 0, "README 里没有带 deliver 的命令"
    for part in re.split(r"&&|;", re.sub(r"\s#.*", "", chain)) if chain else []:
        rc, said = box.run(*shlex.split(filled(part)))
        if rc:
            break
    got = box.delivered()
    if s.want(any(x.endswith(".mp4") for x in got), "照 README 走完，交付目录里没有成片", said):
        s.want(not beside(got), f"照 README 走到交付，交付目录里有 {brief(beside(got))}")

    # 手上正好有新鲜的字幕：换了一版成片、同一版再交付一遍、字幕原样重写以后再交付一遍
    shutil.rmtree(box.archive, ignore_errors=True)
    for what, film in (("交付一版", b"A"), ("同一版再交付一遍", b"A"), ("字幕原样重写再交付一遍", b"A"), ("换一版成片再交付", b"B")):
        if not (out / "final.mp4").is_file() or (out / "final.mp4").read_bytes() != film:
            (out / "final.mp4").write_bytes(film)
        captions(ep)
        rc, said = box.pipe(ep, "deliver")
        s.want(rc == 0 and not beside(box.delivered()), f"out/ 里有字幕时{what}，交付目录里有 {brief(beside(box.delivered())) or '成片都没有'}", "" if beside(box.delivered()) else said)
    s.want(sorted(box.delivered().values()) == [b"A", b"B"], f"两版成片没交付对：{brief(box.delivered()) or '空的'}")

    # 英文版
    toml = ep / "pipeline.toml"
    toml.write_text(re.sub(r"^\[narration\]$", '[narration]\nlangs = ["zh", "en"]', toml.read_text(encoding="utf-8"), count=1, flags=re.M), encoding="utf-8")
    shutil.rmtree(box.archive, ignore_errors=True)
    (out / "final.en.mp4").write_bytes(b"EN")
    captions(ep, ".en")
    rc, said = box.pipe(ep, "deliver", "--lang", "en")
    got = box.delivered()
    s.want(rc == 0 and len(got) == 1 and not beside(got), f"英文版的交付目录里是 {brief(got) or '空的'}", "" if got else said)


def others_untouched(s: Seen, w: Callable[..., Space], old: Callable[..., Space], before: Path, **_) -> None:
    """别的系列照旧，跟老版本跑出来一样"""

    def walk(make: Callable[..., Space]) -> tuple[dict, list[dict[str, bytes]]]:
        box, seen = make(*OLD), {}
        for slug in OLD:
            ep = box.ws / "episodes" / slug
            out = ep / "out"
            codes = [box.pipe(ep, "all")[0]]
            out.mkdir(exist_ok=True)
            after = {p.name: p.read_bytes() for p in out.iterdir() if p.suffix in (".mp4", ".srt", ".vtt")}
            shutil.rmtree(box.archive, ignore_errors=True)
            for film in (b"A", b"A", b"B") if slug == OLD[0] else (b"A", b"B"):
                (out / "final.mp4").write_bytes(film)
                captions(ep)
                codes.append(box.pipe(ep, "deliver")[0])
            seen[slug] = (codes, after, box.delivered())
        return seen, [files(box.scaffold("zz-new", "试一集", series)[0]) for series in (None, "agent-infra")]

    other = Job(lambda: walk(old), before.parent / "老版本跑出来的")
    (now, made), (was, made0) = walk(w), other.result()
    for slug in OLD:
        (codes, after, got), (codes0, after0, got0) = now[slug], was[slug]
        s.want(beside(got0) and len(got0) == 6, f"{slug} 在老版本上就没交付出两版成片带字幕，这条等于没测：{brief(got0) or '空的'}")
        s.want(codes == codes0, f"{slug} 各步退出码是 {codes}，原来是 {codes0}")
        s.want(after == after0, f"{slug} 跑完 all，out/ 里跟原来不一样：{brief(differ(after, after0))}")
        s.want(got == got0, f"{slug} 交付出来跟原来不一样：{brief(differ(got, got0))}")
    for how, a, b in zip(("不写系列", "写 agent-infra"), made, made0):
        s.want(b and a == b, f"{how}建的新集跟原来不一样：{brief(differ(a, b))}")


# ── 3、4 扫代码 ──────────────────────────────────────────────────────

#: 场景文件 → 哪一种写法、几句样本。同一种多写几句，是怕只认死一句。
MISSED = {
    "P1Multiply": ("multiplyScalar", ["o.material.color.multiplyScalar(0.3);", "lamp.color.multiplyScalar(dim);"]),
    "P2Hsl": ("offsetHSL", ["o.material.color.offsetHSL(0.5, 0, 0);", "lamp.color.offsetHSL(a, b, d);"]),
    "P3Bracket": ("方括号取属性", ["o['color'].set(tint);", 'o.material["color"].copy(tint);']),
    "P4Rgb": ("rgb() 里全是变量", ["const pen = `rgb(${r}, ${g}, ${b})`;", "const wash = `rgba(${r}, ${g}, ${b}, ${k})`;"]),
    "P5Gradient": ("少见的渐变词", [
        "const halo = {backgroundImage: 'radial-gradient(closest-side, red, transparent)'};",
        "const wheel = {backgroundImage: 'conic-gradient(in oklch, red, blue)'};",
        "const tape = {backgroundImage: 'repeating-linear-gradient(45deg in oklch, red, blue 10px)'};",
    ]),
    "P6Decimal": ("十进制整数当颜色", ["const skin = {color: 16711680};", "const wall = {at: 1, color: 65280};"]),
}  # fmt: skip
#: 看着像、其实没问题的。前五种是任务书里点名的，最后一句防的是补 multiplyScalar 时把挪位置也算上。
FINE = [
    ("课号", "const lesson = '#133';"),
    ("课号", "text(q, c.t({zh: '第 #133 课', en: 'Lesson #133'}), 1, 2, 1.2);"),
    ("red.txt", "export const LIST = ['red.txt', 'notes.txt'];"),
    ("Gold", "text(q, 'Gold', 1, 2, 1.2);"),
    ("类型", "type Light = 'red' | 'green';"),
    ("类型", "const lamp = (light: 'red' | 'green') => light;"),
    ("transparent", "o.material.transparent = true;"),
    ("挪位置的 multiplyScalar", "const away = new THREE.Vector3(1, 0, 0).multiplyScalar(2);"),
]
REAL = ["const hot = {color: 'red'};", "const hot = {background: 'gold'};", "const hot = {color: '#f00'};", "export const HOT = 'orange';"]
CLEAN = "const n = 1;"


def scene(ep: Path, name: str, lines: list[str], top: int = 0) -> dict[int, str]:
    """写一个场景文件，登记上。返回每句在第几行。"""
    head = ["import * as THREE from 'three';", "import {text} from '../look';", "", "// 下面几句是样本"]
    body = [""] * top + head + lines + ["export const done = 1;"]
    (ep / f"video/src/scenes/{name}.tsx").write_text("\n".join(body) + "\n", encoding="utf-8")
    index = ep / "video/src/scenes/index.ts"
    text = index.read_text(encoding="utf-8")
    if f"'./{name}'" not in text:
        index.write_text(f"import {{done as {name}}} from './{name}';\n{text}", encoding="utf-8")
    return {top + len(head) + 1 + i: x for i, x in enumerate(lines)}


def reported(said: str, name: str) -> dict[int, str]:
    """检查点了这个文件的哪几行，各说了什么。"""
    hits: dict[int, str] = {}
    for m in re.finditer(rf"video/src/scenes/{name}\.tsx:(\d+)\s*(.*)", said):
        hits.setdefault(int(m[1]), m[2].strip())
    return hits


def misses_caught(s: Seen, w: Callable[..., Space], **_) -> None:
    """六种漏报的写法都报，文件和行号对"""
    box = w()
    ep = box.new("s02-tool-use")
    shapes = {
        "": lambda x: (x, 0),
        "前面多两行空行以后，": lambda x: (x, 2),
        "中间插一句没毛病的、换个次序以后，": lambda x: ([x[-1], CLEAN, *x[:-1]], 0),
        "删掉第一句以后，": lambda x: (x[1:], 0),
    }
    lost: dict[str, list[str]] = {}
    for how, shape in shapes.items():
        where = {name: scene(ep, name, *shape(lines)) for name, (_, lines) in MISSED.items()}
        rc, said = box.look("check", ep.name)
        for name, (kind, _) in MISSED.items():
            want, got = {n for n, x in where[name].items() if x != CLEAN}, reported(said, name)
            missing, extra = sorted(want - got.keys()), sorted(got.keys() - want)
            s.log.append(f"{'没过' if missing or extra else '过  '} {kind}：{how or '原样，'}该报第 {sorted(want)} 行，报了第 {sorted(got)} 行")
            if missing:
                lost.setdefault(kind, []).append(f"{how}{name}.tsx 第 {missing[0]} 行没报「{where[name][missing[0]]}」")
            if extra:
                lost.setdefault(kind, []).append(f"{how}{name}.tsx 第 {extra[0]} 行没毛病却报了「{got[extra[0]]}」")
        if any(name + ".tsx" in said for name in MISSED):
            s.want(rc == 1, f"{how}点了名，退出码却是 {rc}")
    s.bad += [f"{kind}：{x[0]}" for kind, x in lost.items()]


def no_false_alarms(s: Seen, w: Callable[..., Space], **_) -> None:
    """五种正常写法不报，混进一句真的只报那一句"""
    box = w()
    ep = box.new("s02-tool-use")
    kinds, lines = {line: kind for kind, line in FINE}, [line for _, line in FINE]
    where = scene(ep, "P1Fine", lines)
    rc, said = box.look("check", ep.name)
    got = reported(said, "P1Fine")
    s.want(not got, "没毛病的写法报了：" + brief((f"{kinds.get(where.get(n, ''), f'第 {n} 行')}「{got[n].split('  ')[0]}」" for n in sorted(got)), 8))
    s.want(rc == 0 or got, "一句违规都没有，check 还是红的", said)
    mixed = {f"P{i}Mixed": real for i, real in enumerate(REAL, 2)}
    spots = {name: scene(ep, name, [*lines[:3], real, *lines[3:]]) for name, real in mixed.items()}  # 插在中间
    rc, said = box.look("check", ep.name)
    for name, real in mixed.items():
        got = reported(said, name)
        s.want(any(spots[name].get(n) == real for n in got), f"混进去的「{real}」没报")
        wrong = sorted({kinds.get(spots[name].get(n, ""), f"第 {n} 行") for n in got if spots[name].get(n) != real})
        s.log.append(f"{'没过' if wrong else '过  '} 混进「{real}」，只报这一句")
        if wrong and not s.bad:
            s.bad.append(f"混进「{real}」以后，没毛病的也报了：{brief(wrong)}")


# ── 5、6 同步和锁 ────────────────────────────────────────────────────


def same_as_shared(box: Space, ep: Path) -> list[str]:
    """集里哪几个共用件跟共用那份不一样。每集自己的名字、种子文件不算。"""
    seeds = {"script/planning.md", "video/src/scenes/index.ts", "video/src/design/voice.ts", "video/package.json"}
    return [k for k, v in files(box.skeleton).items() if k not in seeds and (not (ep / k).is_file() or (ep / k).read_bytes() != v)]


def sync_asks_first(s: Seen, w: Callable[..., Space], **_) -> None:
    """集里改过的共用件，sync 先点名，--force 才盖"""
    box = w(f"{SERIES}/{FIRST}")
    look, main, kit = "video/src/look", "video/src/Main.tsx", "video/src/look/kit.ts"

    def touched(ep: Path, how: str, rels: tuple[str, ...]) -> None:
        """改了这几个再 sync：都点名，都没盖；加 --force 才换成共用的。"""
        mine = {r: (ep / r).read_text(encoding="utf-8") + "\n// 这一集自己加的一行\n" for r in rels}
        for r, text in mine.items():
            (ep / r).write_text(text, encoding="utf-8")
        rc, said = box.look("sync", ep.name)
        silent = [r for r in rels if r not in said and Path(r).name not in said]
        lost = [r for r in rels if (ep / r).read_text(encoding="utf-8") != mine[r]]
        s.want(not lost, f"{how}，sync 闷头盖掉了 {brief(lost)}")
        s.want(not silent, f"{how}，sync 没点名 {brief(silent)}", said)
        for r, text in mine.items():
            (ep / r).write_text(text, encoding="utf-8")
        rc, said = box.look("sync", "--force", ep.name)
        left = [r for r in rels if (ep / r).read_bytes() != (box.skeleton / r).read_bytes()]
        s.want(rc == 0 and not left, f"{how}，写了 --force 还是没盖 {brief(left)}", said)

    # 没改过的集，sync 两遍；共用件原样重写一遍，再 sync
    ep = box.new("s02-tool-use")
    box.look("sync", ep.name)
    once = files(ep)
    rc, said = box.look("sync", ep.name)  # 第二遍
    s.want(rc == 0 and files(ep) == once, f"没改过的集 sync 第二遍，动了 {brief(differ(files(ep), once))}", said if rc else "")
    for rel in files(box.skeleton):
        (ep / rel).write_bytes((ep / rel).read_bytes())
    rc, said = box.look("sync", ep.name)
    s.want(rc == 0 and files(ep) == once, f"共用件原样重写一遍再 sync，动了 {brief(differ(files(ep), once)) or '不了'}", said if rc else "")

    touched(ep, "Main.tsx 和 kit.ts 都改过", (main, kit))

    # 没有锁单的两种：锁单丢了；先照通用骨架建的集，自己写过 Main.tsx，后来才套画风
    lost = box.new("s03-permission")
    (lost / LOCK).unlink()
    touched(lost, "自己写过 Main.tsx、没有锁单的集", (main,))
    plain, _, _ = box.scaffold("s04-hooks", "挂在循环外面", None)
    shutil.move(plain, box.eps / "s04-hooks")
    touched(box.eps / "s04-hooks", "照通用骨架建的、自己写过 Main.tsx 的集", (main,))

    # 共用的单子中间插一个、删一个、改两个；sync 做到一半停掉，再跑一次
    ep = box.new("s05-todowrite")
    shelf = box.skeleton / look
    gone = next(x for x in ("steady.ts", "spare.ts", "move.ts") if (shelf / x).is_file())
    (shelf / gone).unlink()
    (shelf / "extra.ts").write_text("export const EXTRA = 1;\n", encoding="utf-8")
    for name in ("camera.ts", "subtitle.ts"):
        with (shelf / name).open("a", encoding="utf-8") as f:
            f.write("\n// 共用的改了一行\n")
    (ep / look).chmod(0o555)  # 新文件写不进去，就停在这
    box.look("sync", ep.name)
    (ep / look).chmod(0o755)
    rc, said = box.look("sync", ep.name)
    s.want(rc == 0 and not same_as_shared(box, ep) and not (ep / look / gone).exists(), f"sync 停在一半再跑，没换齐：{brief([*same_as_shared(box, ep), *([gone] if (ep / look / gone).exists() else [])])}", said if rc else "")
    lock = json.loads((ep / LOCK).read_text(encoding="utf-8"))
    (ep / LOCK).write_text(json.dumps(lock | {"files": dict(reversed(lock["files"].items()))}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    before = {k: v for k, v in files(ep).items() if k != LOCK}
    rc, said = box.look("sync", ep.name)
    s.want(rc == 0 and {k: v for k, v in files(ep).items() if k != LOCK} == before and box.look("check", ep.name)[0] == 0, "锁单换个次序以后 sync 不认了", said)

    # 锁住的集，--force 也不许盖
    box.look("pin", ep.name, "v1")
    with (shelf / "camera.ts").open("a", encoding="utf-8") as f:
        f.write("\n// 又改一行\n")
    for one in (ep, box.eps / FIRST):
        was = files(one)
        box.look("sync", "--force", one.name)
        s.want(files(one) == was, f"{one.name} 锁着，sync --force 还是动了 {brief(differ(files(one), was))}")


def pin_locks_all(s: Seen, w: Callable[..., Space], **_) -> None:
    """锁住以后，通用骨架的文件谁动了都报"""
    box = w(f"{SERIES}/{FIRST}")
    ep = box.new("s02-tool-use")
    box.pipe(ep, "build")
    rc, said = box.look("pin", ep.name, "v1")
    if not s.want(rc == 0, "新集锁不住", said):
        return
    template = box.skill / "assets/video-skeleton"
    brought = sorted(re.sub(r"\.tmpl$", "", p.relative_to(template).as_posix()) for p in template.rglob("*") if p.is_file())
    brought = [r for r in brought if (ep / r).is_file() and not Path(r).name.startswith(".") and r not in ("README.md", "video/package.json")]  # README 交付以后还要写状态；package.json 归共用件管，只比内容
    inside = [r for r in brought if r.startswith("video/src/")]
    was = {r: (ep / r).read_bytes() for r in brought}

    def turn(rels: list[str]) -> str:
        for r in rels:
            (ep / r).write_bytes(was[r] + b"\n")
        rc, said = box.look("check", ep.name)
        for r in rels:
            (ep / r).write_bytes(was[r])
        return said if rc else ""

    said = turn(brought)
    quiet = [r for r in brought if r not in said]
    must = [r for r in quiet if r in inside]
    s.want(len(inside) > 15 and not must, f"锁住以后改了 {len(inside)} 个，{len(must)} 个没报：{brief(must, 4)}")
    if outside := [r for r in quiet if r not in inside]:
        s.also.append(f"src 以外的改了不报：{brief(outside, 8)}（这几个 verify_skeleton.py 在管）")
    one = "video/src/components/Subtitle.tsx"
    s.want(one in turn([one]), f"单改 {one} 一个，没报")
    rc, said = box.look("check", ep.name)
    s.want(rc == 0, "改回去以后还是红的", said)
    gone, extra = ep / "video/src/timing.ts", ep / "video/src/components/Extra.tsx"
    gone.unlink()
    extra.write_text("export const extra = 1;\n", encoding="utf-8")
    rc, said = box.look("check", ep.name)
    s.want(rc == 1 and "src/timing.ts" in said, "删掉 timing.ts，没报")
    s.want(rc == 1 and "Extra.tsx" in said, "components/ 里多一个文件，没报")
    gone.write_bytes(was["video/src/timing.ts"])
    extra.unlink()

    # 锁单换个次序；别处加一集以后重跑 build，生成的文件原样重写：都不算动过
    lock = json.loads((ep / LOCK).read_text(encoding="utf-8"))
    flip = {k: dict(reversed(v.items())) if isinstance(v, dict) else v for k, v in reversed(lock.items())}
    (ep / LOCK).write_text(json.dumps(flip, ensure_ascii=False), encoding="utf-8")
    box.new("s03-permission", "动手之前先过三道闸")
    rc, built = box.pipe(ep, "build")
    s.want(rc == 0, "锁住以后 build 跑不了", built)
    rc, said = box.look("check", ep.name)
    s.want(rc == 0, "稿子没动，只是锁单换了次序、别处加了一集再重跑 build，锁住的这一集就红了", said)


# ── 7、8、9 ──────────────────────────────────────────────────────────


def pictures(s: Seen, w: Callable[..., Space], **_) -> None:
    """frames.py：细深线、快镜头里的空帧、开头几个小字"""
    box = w()
    rc, said = box.run(sys.executable, HERE / "pictures.py", box.home, cwd=box.tmp)
    line = next((x for x in said.splitlines() if x.startswith("图 ")), None)
    if not s.want(line, "frames.py 引不进来", said):
        return
    for name, got in json.loads(line[2:]).items():
        kind, what = name.split("/")
        if isinstance(got, str):
            s.want(False, f"{what}：{got}")
        elif "好·" in what:
            s.want(not got, f"{what.removeprefix('好·')}（没毛病的）却报了「{got[0][1] if got else ''}」")
        elif kind == "线":
            s.want(any("对比度" in x for _, x in got), f"浅字旁边有{what}，没报对比度")
        elif kind == "小":
            s.want(any("像素" in x and "Learn" in x for _, x in got), f"小字是某句话的开头（{what}），没报字号")
        else:
            at = {"横移": 20, "横移前面多两帧": 22, "推拉": 11}[what]
            s.want(got and min(f for f, _ in got) == at and max(f for f, _ in got) <= at + 1, f"镜头{what}时第 {at} 帧是空的，{f'报成了第 {got[0][0]} 帧' if got else '没报'}")


def exports(path: Path) -> dict[str, str]:
    """一个文件放出来的值 → 它那一段代码，连同它在这个文件里用到的别的段。从别的文件转手放出来的也跟过去找。"""
    src, found = path.read_text(encoding="utf-8"), {}
    heads = [(h.start(), h[1], re.findall(r"\w+", h[2])) for h in re.finditer(r"^(export\s+)?(?:async\s+)?(?:const|let|function|class)\s+(\[[^\]]*\]|\w+)", src, re.M)]
    parts = {n: (bool(out), src[at : heads[i + 1][0] if i + 1 < len(heads) else len(src)]) for i, (at, out, names) in enumerate(heads) for n in names}

    def whole(name: str, seen: set[str]) -> str:
        seen.add(name)
        body = parts[name][1]
        return body + "".join(whole(x, seen) for x in parts if x not in seen and re.search(rf"\b{x}\b", body))

    found |= {n: whole(n, set()) for n, (out, _) in parts.items() if out}
    for m in re.finditer(r"^export\s+(?:\{([^}]*)\}|\*)(?:\s*from\s*['\"]\./([\w/.-]+)['\"])?", src, re.M):
        there = parts.keys() and {n: whole(n, set()) for n in parts}
        if m[2]:
            to = next((x for x in (path.parent / m[2], *(path.parent / f"{m[2]}{e}" for e in (".ts", ".tsx", "/index.ts"))) if x.is_file()), None)
            there = exports(to) if to else {}
        names = [x.strip() for x in m[1].split(",") if x.strip() and not x.strip().startswith("type ")] if m[1] is not None else list(there)
        found |= {x.split(" as ")[-1].strip(): there[x.split(" as ")[0].strip()] for x in names if x.split(" as ")[0].strip() in there}
    return found


def node_modules(root: Path) -> Path | None:
    """装好的依赖：先找被测的工作区，再找主仓和旁边别的工作区。只读。"""
    spots = [root, MAIN, *sorted(p for p in (Path.home() / "orca/workspaces/maxwell").glob("*") if p.name != "viral-kit")]
    hits = (d for r in spots for d in sorted((r / SRC / "episodes" / SERIES).glob("*/video/node_modules")))
    return next((d for d in hits if (d / "typescript/bin/tsc").is_file() and (d / "@types/three").exists() and (d / "remotion").exists()), None)


def kit_is_shared(s: Seen, w: Callable[..., Space], root: Path, base: tuple[Path, str], **_) -> None:
    """布景、工具单子、拨片、记忆卡片盒都能从 look/ 引"""
    box = w()
    got = exports(box.skeleton / "video/src/look/index.ts")
    names = ["fall", "rise", "hop", "pop", "nods", "roster"]
    s.want(not (lost := [n for n in names if n not in got]), f"look/index.ts 没放出 {brief(lost, 8)}")

    def pick(what: str, usual: str, alike: str, *marks: str) -> None:
        """名字没写死在任务书里的：先看原名，再看哪个放出来的东西里头画着这几样，再看名字像不像。"""
        hit = usual if usual in got else next((n for n, body in got.items() if all(re.search(x, body) for x in marks)), None) or next((n for n in got if re.search(alike, n, re.I)), None)
        if s.want(hit, f"look/index.ts 放出来的名字里找不到{what}（第一集里叫 {usual}）"):
            names.append(hit)

    pick("布景", "bench", "bench|desk|table", r"new Chat\(", r"new Laptop\(", r"new Ask\(")
    pick("机位", "EYE", "^eyes?$|^views?$|^cams$", r"\bwhole\b", r"\bgate\b")
    pick("「自动｜先问我」拨片", "dial", "dial|switch|toggle|slider|knob", "先问我")
    pick("记忆卡片盒", "memory", "memory|memo|cardbox", "记忆")

    book = f"{SRC}/series-assets/{SERIES}/README.md"
    now, was = ({m[1]: x for x in text.splitlines() if (m := re.match(r'\| <a id="(s\d\d)">', x))} for text in ((box.home / "README.md").read_text(encoding="utf-8"), git(base[0], "show", f"{base[1]}:{book}")))
    same = [i for i in ("s03", "s09") if now.get(i) == was.get(i)]
    s.want(not same, f"手册第 3 节 {'、'.join(same)} 那一行没改，还写着「抄进共用」")

    have = [n for n in names if n in got]
    if not have:
        return
    deps = node_modules(root)
    if deps is None or not shutil.which("node"):
        s.also.append("没找到装好的 node_modules，tsc 那一步跳过了")
        return
    ep = box.new("s02-tool-use")
    box.pipe(ep, "build")
    (ep / "video/node_modules").symlink_to(deps)
    (ep / "video/src/scenes/P0Kit.tsx").write_text(
        f"import {{{', '.join(['stage', 'cam', *have])}}} from '../look';\nimport type {{Act, Build}} from '../look';\n\n"
        f"export const kit = [{', '.join(have)}];\n"
        "const empty: Build = () => ({scene: stage(), pose: () => cam({p: [0, 0, 0], k: 30})});\n"
        "export const P0Kit: Act = ({w}) => [[w('p0-01'), empty]];\n",
        encoding="utf-8",
    )
    (ep / "video/src/scenes/index.ts").write_text("import type {Acts} from '../look';\nimport {P0Kit} from './P0Kit';\n\nexport const SCENES: Acts = {P0: P0Kit};\n", encoding="utf-8")
    rc, said = box.run("node", deps.resolve() / "typescript/bin/tsc", "--noEmit", "--preserveSymlinks", "false", "-p", ep / "video", cwd=ep / "video")
    wrong = [x for x in said.splitlines() if "error TS" in x]
    s.want(rc == 0, f"只用这几样的空场景 tsc 编不过，{len(wrong)} 处：{wrong[0][:160] if wrong else tail(said)}")


def first_untouched(s: Seen, w: Callable[..., Space], root: Path, base: tuple[Path, str], **_) -> None:
    """第一集一个字节没动，check 过"""
    rel = f"{SRC}/episodes/{SERIES}/{FIRST}"
    was = {m[2]: m[1] for m in re.finditer(r"^\d+ blob (\w+)\t(.+)$", git(base[0], "-c", "core.quotePath=false", "ls-tree", "-r", f"{base[1]}:{rel}"), re.M)}
    now = {k: hashlib.sha1(b"blob %d\0" % len(v) + v).hexdigest() for k, v in files(root / rel).items()}
    if mine := git(root, "-c", "core.quotePath=false", "ls-files", "-co", "--exclude-standard", "--full-name", "--", rel).splitlines():
        now = {k: v for k, v in now.items() if f"{rel}/{k}" in mine}  # git 不管的产物不算
    s.want(len(was) > 50, f"老版本里第一集只有 {len(was)} 个文件，比错地方了")
    s.want(now == was, f"第一集动过 {brief(differ(now, was))}")
    rc, said = w(f"{SERIES}/{FIRST}").look("check", FIRST)
    s.want(rc == 0 and FIRST in said, "look.py check 第一集是红的", said)


CHECKS = [no_subtitles, others_untouched, misses_caught, no_false_alarms, sync_asks_first, pin_locks_all, pictures, kit_is_shared, first_untouched]


# ── 命令行 ───────────────────────────────────────────────────────────


def git(repo: Path, *argv: str) -> str:
    p = subprocess.run(["git", "-C", str(repo), *argv], capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else ""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", type=Path)
    ap.add_argument("--base", help="跟哪个提交比，默认是跟 origin/main 分叉的那个")
    ap.add_argument("--only", help="只跑哪几条，逗号分开")
    ap.add_argument("-v", action="store_true", help="每一小步都打出来")
    a = ap.parse_args()
    root, began = a.root.resolve(), time.time()
    if not (root / SRC / "series-assets" / SERIES / "look.py").is_file() or not (root / SKILL / "scripts/scaffold.py").is_file():
        print(f"{root} 不是 maxwell 的工作区根目录：里面没有 {SRC}/series-assets/{SERIES}/look.py 或 {SKILL}/")
        return 2
    repo = root if git(root, "rev-parse", "--verify", "origin/main") else MAIN
    base = git(repo, "rev-parse", a.base or "origin/main") if a.base or repo == MAIN else git(repo, "merge-base", "HEAD", "origin/main")
    only = {int(x) for x in a.only.split(",")} if a.only else set(range(1, len(CHECKS) + 1))

    print(f"被测 {root}\n跟 {base[:8]} 比", flush=True)
    with tempfile.TemporaryDirectory(prefix=PREFIX, ignore_cleanup_errors=True) as tmp_:
        tmp = Path(tmp_).resolve()
        mine, before = tmp / "被测", tmp / "老版本"

        (mine / SKILL).mkdir(parents=True)
        (mine / SRC).mkdir(parents=True)
        for x in ("SKILL.md", "scripts", "assets", "references"):
            take(root / SKILL / x, mine / SKILL / x)
        for x in (root / SRC).iterdir():
            if x.name not in SKIP | {"episodes", "live"}:
                take(x, mine / SRC / x.name)
        for e in (*OLD, f"{SERIES}/{FIRST}"):
            if (root / SRC / "episodes" / e).is_dir():
                (mine / "episodes" / e).parent.mkdir(parents=True, exist_ok=True)
                take(root / SRC / "episodes" / e, mine / "episodes" / e)
        if 2 in only:
            before.mkdir()
            want = [f"{SKILL}/{x}" for x in ("SKILL.md", "scripts", "assets", "references")] + [f"{SRC}/{x}" for x in ("series-assets", "series.json", "vibe-video.toml", ".vibe-video-root", *(f"episodes/{e}" for e in OLD))]
            tar = subprocess.run(["git", "-C", str(repo), "archive", base, *want], capture_output=True)
            if tar.returncode or subprocess.run(["tar", "-x", "-C", str(before)], input=tar.stdout).returncode:
                print(f"取不出老版本 {base or a.base}：{tail(tar.stderr.decode(errors='replace'))}")
                return 2
        ready = time.time() - began

        def one(n: int) -> tuple[Seen, float]:
            s, t0, count = Seen(), time.time(), iter(range(99))

            def space(origin: Path, tag: str) -> Callable[..., Space]:
                def make(*episodes: str) -> Space:
                    home = tmp / f"{n}{tag}{next(count)}"
                    home.mkdir()
                    return Space(home, origin, *episodes)

                return make

            try:
                CHECKS[n - 1](s, w=space(mine, "-"), old=space(before, "-老"), root=root, before=before, base=(repo, base))
            except (Exception, SystemExit) as e:  # noqa: BLE001 - 被测的崩了算没过，不能把脚本带倒
                s.bad.append(f"走不下去，{type(e).__name__}: {str(e)[:300]}")
            return s, time.time() - t0

        failed = 0
        for n, job in [(n, Job(lambda n=n: one(n), tmp / f"{n}.结果")) for n in sorted(only)]:
            try:
                s, took = job.result()
            except Exception as e:  # noqa: BLE001
                s, took = Seen(), 0.0
                s.bad.append(f"这一条的进程{e}")
            failed += bool(s.bad)
            also = f"（另外：{'；'.join(s.also)}）" if s.also else ""
            print(f"{n} {CHECKS[n - 1].__doc__}　{'没过：' + '；'.join(s.bad) if s.bad else '过'}{also}".replace("\n", " "), flush=True)
            if a.v:
                print(f"    用了 {took:.1f} 秒\n" + "\n".join(f"    {x}" for x in s.log), flush=True)
    print(f"{len(only)} 条，{f'{failed} 条没过' if failed else '都过'}，{time.time() - began:.0f} 秒（摆样子用了 {ready:.0f} 秒）")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
