"""第 7 条的图：现画几张、几串，喂给 frames.py，把看到的毛病打成 JSON。单独一个进程跑，它崩了不连累别的条。

python pictures.py <series-assets/claude-code-viral 目录>
"""

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HOME = Path(sys.argv[1])
sys.path.insert(0, str(HOME))
LOOK = json.loads((HOME / "skeleton/video/src/look/look.json").read_text(encoding="utf-8"))
GROUND, INK, PALE = LOOK["ground"], LOOK["color"]["ink"], "#93aaa2"  # PALE 压在桌面上只有 1.5 上下
SAY, HEAD, TYPED = "Learn Claude Code", "Learn", "$ python hello.py"


def sheet() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    """640 × 360 的桌面，左边一块深色东西，免得算成空帧。"""
    img = Image.new("RGB", (640, 360), GROUND)
    d = ImageDraw.Draw(img)
    d.rectangle((40, 100, 170, 280), fill="#30302e")
    return img, d


def write(d: ImageDraw.ImageDraw, s: str, at: tuple[int, int], size: int, ink: str = INK) -> list[int]:
    font = ImageFont.load_default(size)
    d.text(at, s, font=font, fill=ink)
    return [round(x) for x in d.textbbox(at, s, font=font)]


def word(s: str, px: float, box: list[int], kind: str = "read") -> dict:
    return {"s": s, "kind": kind, "px": px, "box": box, "ok": True}


def row(f: int, words: list[dict]) -> dict:
    return {"f": f, "total": 900, "cuts": [], "words": words, "icons": [], "from": max(0, f - 1), "moves": []}


def small(img: Image.Image) -> np.ndarray:
    return np.asarray(img.resize((192, 108)))


def lined(ink: str, way: str) -> tuple[list[dict], dict, np.ndarray]:
    """一个词，旁边一条两三个像素的深线：竖在右边，或者横在底下。"""
    img, d = sheet()
    said = "Go" if way == "竖线" else HEAD  # 竖线短，配个短词才盖得过去
    x0, y0, x1, y1 = write(d, said, (300, 150), 44, ink)
    if way == "竖线":
        d.rectangle((x1 + 5, y0, x1 + 7, y1), fill=INK)
        box = [x0, y0, x1 + 10, y1]
    else:
        d.rectangle((x0, y1 + 4, x1, y1 + 5), fill=INK)
        box = [x0, y0, x1, y1 + 8]
    return [row(0, [word(said, 44, box)])], {0: np.asarray(img)}, np.stack([small(img)] * 30)


def moving(way: str, blank: int | None = None, lead: int = 0) -> tuple[list[dict], dict, np.ndarray]:
    """镜头快速横移或者推拉，画面上全是东西；blank 那一帧换成空桌子；lead 是开头多垫几帧。"""
    wide = Image.new("RGB", (2400, 1080), GROUND)
    d = ImageDraw.Draw(wide)
    for i in range(0, 2400, 120):
        d.rectangle((i, 0, i + 62, 1080), fill=("#30302e", "#fbfaf6", "#3a3936")[i // 120 % 3])
    for j in range(0, 1080, 180):
        d.rectangle((0, j, 2400, j + 40), fill="#dedbd1")
    film = []
    for i in range(lead + 34):
        if way == "横移":
            x = 40 + i * 34
            film.append(wide.crop((x, 100, x + 960, 640)))
        else:
            k = 1.06**i
            w, h = 2000 / k, 1125 / k * 0.9
            film.append(wide.crop((int(1200 - w / 2), int(540 - h / 2), int(1200 + w / 2), int(540 + h / 2))))
    thumbs = np.stack([small(x) for x in film])
    if blank is not None:
        thumbs[blank + lead] = [int(GROUND[i : i + 2], 16) for i in (1, 3, 5)]
    img, _ = sheet()
    big = {f: np.asarray(img) for f in range(0, len(film), 15)}
    return [row(f, []) for f in big], big, thumbs


def titled(rows: list[list[tuple[str, int, tuple[int, int], str]]]) -> tuple[list[dict], dict, np.ndarray]:
    """每 15 帧一张，写上给的字：(字, 多大, 在哪, 哪一类)。"""
    out, big = [], {}
    for n, words in enumerate(rows):
        img, d = sheet()
        out.append(row(n * 15, [word(s, px, write(d, s, at, px), kind) for s, px, at, kind in words]))
        big[n * 15] = np.asarray(img)
    return out, big, np.stack([small(Image.fromarray(big[0]))] * (15 * len(rows)))


A, B = (220, 110), (420, 230)
BIG, LABEL = (SAY, 44, A, "read"), (HEAD, 20, B, "read")
CASES = {
    "线/竖线": lambda: lined(PALE, "竖线"),
    "线/横线": lambda: lined(PALE, "横线"),
    "线/好·竖线": lambda: lined(INK, "竖线"),
    "线/好·横线": lambda: lined(INK, "横线"),
    "空/横移": lambda: moving("横移", 20),
    "空/横移前面多两帧": lambda: moving("横移", 20, 2),
    "空/推拉": lambda: moving("推拉", 11),
    "空/好·横移": lambda: moving("横移"),
    "空/好·推拉": lambda: moving("推拉"),
    "小/整句也在画面上": lambda: titled([[BIG], [BIG, LABEL], [BIG, LABEL], [BIG, LABEL]]),
    "小/整句早就过去了": lambda: titled([[BIG], [LABEL], [LABEL], [LABEL]]),
    "小/好·整句放大读过": lambda: titled([[BIG], [(SAY, 20, B, "read")], [(SAY, 20, B, "read")]]),
    "小/好·终端里正敲着": lambda: titled([[(TYPED, 30, A, "code")], *([(TYPED[:n], 20, B, "code")] for n in (6, 12, 17))]),
}


def main() -> None:
    spec = importlib.util.spec_from_file_location("frames_under_test", HOME / "frames.py")
    frames = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(frames)
    seen = {}
    for name, make in CASES.items():
        try:
            rows, big, thumbs = make()
            seen[name] = [[int(f), str(what)] for f, what in frames.judge(LOOK, rows, big.__getitem__, thumbs)]
        except (Exception, SystemExit) as e:  # noqa: BLE001 - 一张图崩了照样看下一张
            seen[name] = f"frames.judge 崩了：{type(e).__name__}: {e}"
    print("\n图 " + json.dumps(seen, ensure_ascii=False))


if __name__ == "__main__":
    main()
