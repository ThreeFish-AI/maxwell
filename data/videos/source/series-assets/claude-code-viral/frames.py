#!/usr/bin/env python3
"""要看画面才查得了的几条：只有图标是橙色、字够大、字够清楚、没有空帧和闪帧、东西不跳、图标没变形、同一帧渲几次都一样。

  uv run --no-project --with numpy --with pillow --with av python frames.py <集> <zh|en> <成片.mp4>

先让 look-probe.mjs 不打灯快跑一遍，报出每块字多大、在哪、停稳没有，每样东西怎么走；再拿成片的画面量。有一条不过就退出 1。
判断都写成吃图片的函数，图片是 numpy 数组（高 × 宽 × RGB），测试用现画的小图喂。
"""

from __future__ import annotations

import json
import math
import re
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from itertools import groupby
from pathlib import Path

import numpy as np

HOME = Path(__file__).resolve().parent
STEP = 15  # 每几帧细看一次
THUMB = (192, 108)  # 查闪帧用的小图
FADE = 24  # 片尾淡到底色的帧数，这一段不看字也不算空帧
Box = list[int]
Bad = tuple[int, str]  # 第几帧，怎么不对


# ── 一张图上的判断 ───────────────────────────────────────────────────


def orange(img: np.ndarray) -> np.ndarray:
    """哪些像素算橙色：色相 8 到 28 度，够艳，够亮。"""
    c = img.astype(np.float32) / 255
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    hi, lo = c.max(-1), c.min(-1)
    d = hi - lo
    hue = 60 * (g - b) / np.where(d > 0, d, 1)
    return (r == hi) & (hue > 8) & (hue < 28) & (d > 0.45 * hi) & (hi > 0.5)


def crop(img: np.ndarray, box: Box, pad: int = 0) -> np.ndarray:
    x0, y0, x1, y1 = box
    return img[max(0, y0 - pad) : max(0, y1 + pad), max(0, x0 - pad) : max(0, x1 + pad)]


def strays(img: np.ndarray, icons: list[dict]) -> int:
    """图标框外还有多少橙色像素。动得快的图标有拖影，框放宽一些。"""
    rest = orange(img)
    for x in icons:
        crop(rest, x["box"], 6 if x["ok"] else 40)[...] = False
    return int(rest.sum())


def tone(img: np.ndarray, box: Box, want: str) -> int:
    """图标自己的颜色跟官方的差几级，取三个通道里最大的。笔画边上的像素掺了底色，只看最艳的四分之一。"""
    part = crop(img, box)
    dots = part[orange(part)].astype(np.float32)
    if not len(dots):
        return 255
    vivid = 1 - dots.min(-1) / dots.max(-1)
    core = dots[vivid >= np.quantile(vivid, 0.75)]
    official = [int(want[i : i + 2], 16) for i in (1, 3, 5)]
    return int(np.abs(np.median(core, axis=0) - official).max())


def light(rgb: np.ndarray) -> np.ndarray:
    """相对亮度，WCAG 的算法。"""
    c = np.asarray(rgb, np.float64) / 255
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return c @ np.array([0.2126, 0.7152, 0.0722])


def contrast(img: np.ndarray, box: Box) -> float:
    """框里的字跟它的底差多少。大多数像素是底。字在大半的行和列里都露得出来，旁边的细线只占几行或者几列，
    所以每行、每列各取最清楚的一点，从高往低数到四分之一处，横着竖着两个数取小的。"""
    y = light(crop(img, box))
    if not y.size:
        return 1.0
    ground = np.median(y)
    clear = (np.maximum(y, ground) + 0.05) / (np.minimum(y, ground) + 0.05)
    found = []
    for way in (0, 1):
        peak = clear.max(way)
        peak = np.sort(peak[peak > 1.1])[::-1]  # 没有笔画的不数，「一」就占那么两三行
        found.append(peak[len(peak) // 4] if len(peak) else 1.0)
    return float(min(found))


def empty(img: np.ndarray, look: dict) -> bool:
    """去掉字幕和章节那两条，剩下的全是桌面底色，就是空帧。"""
    k = img.shape[0] / look["size"][1]
    ground = np.array([int(look["ground"][i : i + 2], 16) for i in (1, 3, 5)])
    top, low = int(look["band"]["chapter"][1] * k), int(look["band"]["subtitle"][0] * k)
    return bool((np.abs(img[top:low].astype(int) - ground).max(-1) > 12).mean() < 0.001)


def flashes(thumbs: np.ndarray, cuts: set[int], jump: float = 6.0) -> list[Bad]:
    """一串小图里哪里闪了、哪里没登记就突然换了画面。thumbs 是 帧 × 高 × 宽 × RGB。
    镜头快速拉开时帧间差也能到 15，但它是一路大过去的；硬切是单独一帧比前后都大一倍以上。"""

    def gap(a: int, b: int) -> float:
        return float(np.abs(thumbs[a].astype(np.int16) - thumbs[b]).mean())

    n = len(thumbs)
    step = [0.0] + [gap(i - 1, i) for i in range(1, n)]
    bad: list[Bad] = []
    i = 1
    while i < n:
        # 突然冒出来、不到四帧又变回去，就是闪。东西落下来弹一下也会回到原处，可它前一帧就在动
        sudden = step[i] > 2 * step[i - 1] or i - 1 in cuts
        back = next((k for k in range(1, 4) if sudden and i + k < n and step[i] > 2 and step[i + k] > 2 and gap(i - 1, i + k) < 0.4 * min(step[i], step[i + k])), 0)
        if back:
            bad.append((i, f"闪了 {back} 帧"))
            i += back + 1
            continue
        near = max((step[j] for j in range(max(1, i - 3), min(n, i + 4)) if j != i), default=0.0)
        if step[i] > max(jump, 2 * near) and not cuts & {i - 1, i, i + 1}:
            bad.append((i, f"没登记的硬切，跟前一帧差 {step[i]:.1f}"))
        i += 1
    return bad


# ── 一部片子 ─────────────────────────────────────────────────────────


def jumps(row: dict, cuts: set[int], least: float = 10) -> list[Bad]:
    """每样东西这一步要是跨得比前后两步都大一倍还多，就是跳过去的，不是走过去的。单位是像素。"""
    bad = []
    for name, at in row["moves"]:
        step = {
            row["from"] + k: math.dist(at[k - 1], at[k])
            for k in range(1, len(at))
            if at[k - 1] and at[k] and row["from"] + k not in cuts
        }
        for f in range(row["f"] + 1, row["f"] + STEP + 1):
            near = [step[x] for x in (f - 1, f + 1) if x in step]
            if near and step.get(f, 0) > max(least, 2 * max(near)):
                bad.append((f, f"「{name}」一帧跳了 {step[f]:.0f} 像素"))
    return bad


def unsure(row: dict) -> list[Bad]:
    """去别的时刻转一圈再回来就变了样的东西。几个页面轮着渲，它会一帧有一帧没有地闪，整片看不一定看得出是哪一帧。"""
    return [(row["f"], f"「{x}」同一帧渲两次不一样，有个状态只在别的帧里写过") for x in row.get("unsure", [])]


def big_enough(w: dict, look: dict) -> bool:
    return w["px"] >= look["type"]["min"][w["kind"]] - 0.5


def first_read(rows: list[dict], look: dict) -> dict[tuple[str, str], int]:
    """每行字头一回停稳又够大是在第几帧。给人读过一遍，后面镜头拉远了可以小。"""
    seen: dict[tuple[str, str], int] = {}
    for r in rows:
        for w in r["words"]:
            if w["ok"] and big_enough(w, look):
                seen.setdefault((w["kind"], w["s"]), r["f"])
    return seen


def beside(x: dict, w: dict) -> bool:
    """跟 w 在同一列、一样大，当它俩在同一块屏幕上。镜头刚起步会歪一点，左右放一个字。"""
    return x["kind"] == w["kind"] and bool(x["s"].strip()) and abs(x["box"][0] - w["box"][0]) <= w["px"] and abs(x["px"] - w["px"]) <= w["px"] / 10


def moved(w: dict, now: dict, then: dict) -> bool:
    """两次细看之间镜头动没动：w 那一列以外的字，一半以上挪了地方或者不见了，就是动了。"""
    far = []
    for x in now["words"]:
        if x["s"].strip() and x["kind"] != "subtitle" and not beside(x, w):
            at = [math.dist(x["box"][:2], y["box"][:2]) for y in then["words"] if (y["kind"], y["s"]) == (x["kind"], x["s"])]
            far.append(min(at, default=math.inf) > w["px"] / 4)
    return bool(far) and sum(far) * 2 >= len(far)


def typing(w: dict, f: int, read: dict[tuple[str, str], int], rows: Sequence[dict]) -> bool:
    """这几个字是正敲着的半行：整行前面读过，前后几次细看，这一行就是它多敲几个字的样子。停在那里不变的，是另外写的一块小字。

    行会挪地方。终端往上滚，原地换成了别的行，它在上面；镜头动了，位置作不得数，只看紧挨着的下一次画面上有没有。挪完还是那几个字的，不是在敲。
    """
    lines = [s for (kind, s), at in read.items() if kind == w["kind"] and at <= f and s.startswith(w["s"])]
    now = next((r for r in rows if r["f"] == f), None)
    for later, side in ((False, [r for r in reversed(rows) if r["f"] < f]), (True, [r for r in rows if r["f"] > f])):
        for r in side:
            same = [x for x in r["words"] if x["kind"] == w["kind"] and x["s"].strip()]
            here = [x["s"] for x in same if abs(x["box"][0] - w["box"][0]) <= w["px"] and abs(x["box"][1] - w["box"][1]) <= w["px"] / 2]
            if w["s"] in here:
                continue
            if later and now and moved(w, now, r):
                here = [x["s"] for x in same if r["f"] - f <= STEP]
            elif later and here:
                here += [x["s"] for x in same if beside(x, w) and x["box"][1] < w["box"][1]]
            if w["s"] not in here and any(s.startswith(w["s"]) and any(x.startswith(s) for x in lines) for s in here):
                return True
            break
    return False


def judge_row(img: np.ndarray, row: dict, look: dict, read: dict[tuple[str, str], int], rows: Sequence[dict] = ()) -> list[str]:
    """细看一帧。row 是 look-probe.mjs 报的那一行，read 是每行字头一回读得清的帧，rows 是整部片子的各行。"""
    bad = []
    least, need, last = look["type"]["min"], look["contrast"], row["f"] >= row["total"] - FADE
    if (n := strays(img, row["icons"])) > look["icon"]["stray"]:
        bad.append(f"图标以外有 {n} 个橙色像素")
    for x in row["icons"]:
        if not 0.99 < x["ratio"] < 1.01:
            bad.append(f"图标被拉歪了，宽高比 {x['ratio']}")
        elif x["ok"] and x["px"] >= 40 and (d := tone(img, x["box"], look["icon"]["color"])) > look["icon"]["tolerance"]:
            bad.append(f"图标的颜色跟官方差 {d} 级")
    for w in row["words"]:
        if last or not w["ok"] or not re.search(r"\w", w["s"]):  # 光是标点的不算字
            continue
        if not big_enough(w, look) and read.get((w["kind"], w["s"]), math.inf) > row["f"] and not typing(w, row["f"], read, rows):
            bad.append(f"「{w['s']}」只有 {w['px']:g} 像素，最小 {least[w['kind']]}")
        want = need["large"] if w["px"] >= need["largePx"] else need["text"]
        if (c := contrast(img, w["box"])) < want:
            bad.append(f"「{w['s']}」的对比度只有 {c:.1f}，要 {want}")
    if not last and empty(img, look):
        bad.append("空帧，桌上什么都没有")
    return bad


def blanks(look: dict, rows: list[dict], thumbs: np.ndarray) -> list[Bad]:
    """两次细看中间夹着的空帧。镜头快的时候前后帧本来就差很多，从帧间差看不出来，得一张张看画面。"""
    bad, seen = [], {r["f"] for r in rows}  # 细看过的那几帧，judge_row 已经报了
    end = min([len(thumbs), *(r["total"] - FADE for r in rows)])
    for void, part in groupby(range(end), lambda i: empty(thumbs[i], look)):
        run = list(part)
        if void and seen.isdisjoint(run):
            bad.append((run[0], "空帧，桌上什么都没有"))
    return bad


def judge(look: dict, rows: list[dict], frame: Callable[[int], np.ndarray], thumbs: np.ndarray) -> list[Bad]:
    """整部片子。frame(f) 给第 f 帧的画面，thumbs 是每一帧的小图。"""
    # 布景里自己切的那几刀，只有放到那一镜时才报，所以要把各行的合起来；切点照念到的词算，会落在两帧中间，从后一帧起换
    cuts, read = {math.ceil(c) for r in rows for c in r["cuts"]}, first_read(rows, look)
    with ThreadPoolExecutor(6) as pool:
        seen = pool.map(lambda r: [(r["f"], x) for x in judge_row(frame(r["f"]), r, look, read, rows)], rows)
        bad = [x for part in seen for x in part]
    return sorted(bad + [x for r in rows for x in [*jumps(r, cuts), *unsure(r)]] + flashes(thumbs, cuts) + blanks(look, rows, thumbs))


def tell(bad: list[Bad], fps: int = 30) -> Iterator[str]:
    """同一个毛病连着出现，只说头一次和一共几次。"""
    first: dict[str, list[int]] = {}
    for f, what in bad:
        first.setdefault(what, []).append(f)
    for what, fs in first.items():
        yield f"第 {fs[0] / fps:.1f} 秒  {what}{f'（共 {len(fs)} 处，最后一处第 {fs[-1] / fps:.1f} 秒）' if len(fs) > 1 else ''}"


# ── 命令行 ───────────────────────────────────────────────────────────


def read(mp4: Path) -> tuple[dict[int, np.ndarray], np.ndarray]:
    """成片拆开：每 STEP 帧留一张原大的，每一帧留一张小图。"""
    import av

    big: dict[int, np.ndarray] = {}
    small = []
    with av.open(str(mp4)) as film:
        video = film.streams.video[0]
        video.codec_context.thread_type = "AUTO"
        for i, x in enumerate(film.decode(video)):
            if i % STEP == 0:
                big[i] = x.to_ndarray(format="rgb24")
            small.append(x.reformat(*THUMB, format="rgb24").to_ndarray())
    return big, np.stack(small)


def main(argv: list[str]) -> int:
    if len(argv) not in (3, 4) or argv[1] not in ("zh", "en"):
        print(__doc__)
        return 2
    ep = next((p for p in (HOME.parents[1] / "episodes" / HOME.name / argv[0], Path(argv[0])) if p.is_dir()), None)
    if ep is None or not Path(argv[2]).is_file():
        print(f"找不到 {argv[0] if ep is None else argv[2]}", file=sys.stderr)
        return 2
    look = json.loads((ep / "video/src/look/look.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(1) as side:
        film = side.submit(read, Path(argv[2]))
        report = Path(tmp) / "report.jsonl"
        subprocess.run(["node", str(ep / "video/scripts/look-probe.mjs"), argv[1], str(report), str(STEP), *argv[3:]], check=True)
        rows = [json.loads(x) for x in report.read_text(encoding="utf-8").splitlines()]
        big, thumbs = film.result()
    bad = []
    if len(thumbs) != rows[0]["total"]:
        bad.append((0, f"成片 {len(thumbs)} 帧，时间轴是 {rows[0]['total']} 帧，不是同一版"))
        rows = [r for r in rows if r["f"] in big]
    bad += judge(look, rows, big.__getitem__, thumbs)
    for line in tell(bad):
        print(f"✗ {line}")
    icons, words = sum(len(r["icons"]) for r in rows), sum(w["ok"] for r in rows for w in r["words"])
    print(f"{ep.name} {argv[1]}：{len(thumbs)} 帧，细看 {len(rows)} 帧、{words} 处字、{icons} 次图标，{f'{len(bad)} 处不对' if bad else '都过'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
