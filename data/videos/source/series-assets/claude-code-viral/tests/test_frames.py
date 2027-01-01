"""frames.py 的测试：判断都吃图片，这里现画几张小图喂给它，不用起浏览器，也不用成片。「清单 N」同 test_look.py。"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HOME = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HOME))
try:
    import frames

    #: 数值用真的那份，画面缩成 640 × 360，字幕和章节的位置跟着缩。
    LOOK = json.loads((HOME / "skeleton/video/src/look/look.json").read_text(encoding="utf-8"))
except (ImportError, OSError) as e:  # 同 test_look.py：旧代码上要报没过
    frames, WHY = None, e
    LOOK = {"ground": "#ffffff", "color": {"ink": "#000000"}, "icon": {"color": "#d97757"}}
SIZE = (640, 360)
GROUND, INK, ORANGE = LOOK["ground"], LOOK["color"]["ink"], LOOK["icon"]["color"]
ICON = [60, 120, 120, 180]
WORD = "Learn"


def draw(*, ground: str = GROUND, icon: str | None = ORANGE, blob: str | None = None, ink: str = INK, desk: bool = True, line: tuple[int, ...] = ()) -> np.ndarray:
    """一张桌子：左边图标，中间一块深色东西，右边一个词，要的话词旁边再画一条细深线。"""
    img = Image.new("RGB", SIZE, ground)
    d = ImageDraw.Draw(img)
    if not desk:
        return np.asarray(img)
    if icon:
        d.ellipse(ICON, fill=icon)
    d.rectangle((250, 100, 380, 260), fill="#30302e")
    d.text((440, 130), WORD, font=ImageFont.load_default(44), fill=ink)
    if blob:
        d.rectangle((260, 110, 300, 130), fill=blob)
    if line:
        d.line(line, fill=INK, width=4)
    return np.asarray(img)


def row(f: int = 0, *, px: float = 44, kind: str = "read", ratio: float = 1.0, ok: bool = True, xs: tuple[int | None, ...] = ()) -> dict:
    """look-probe.mjs 报的一行。"""
    return {
        "f": f,
        "total": 900,
        "cuts": [],
        "words": [{"s": WORD, "kind": kind, "px": px, "box": [440, 134, 552, 176], "ok": ok}],
        "icons": [{"box": ICON, "px": 60, "ok": True, "ratio": ratio}],
        "from": max(0, f - 1),
        "moves": [["你", [x if x is None else [x, 200] for x in xs]]],
    }


def film(*shots: tuple[int, np.ndarray]) -> tuple[list[dict], dict[int, np.ndarray], np.ndarray]:
    """几段静止的画面接成一部小片子，每 15 帧细看一次。"""
    all_ = [img for n, img in shots for _ in range(n)]
    big = {i: all_[i] for i in range(0, len(all_), frames.STEP)}
    thumbs = np.stack([np.asarray(Image.fromarray(x).resize(frames.THUMB)) for x in all_])
    return [row(i) for i in big], big, thumbs


def terminal(f: int, runs: list[tuple[str, str, int]], low: bool) -> list[str]:
    """终端第 f 帧是哪几行，照 bench.ts 的 shape() 算：命令一个个敲，十二帧后回车，再过五帧出字，只留最后五行。low 贴着下沿排，每多一行都滚。"""
    rows: list[str] = []
    for cmd, out, at in runs:
        if f >= at:
            rows.append("$ " + cmd[: int(len(cmd) * min(1, (f - at) / min(16, len(cmd) * 2.2)) + 0.5)])
        if f >= at + 17:
            rows.append(out)
    return ([""] * 5 * low + (rows or ["$"]))[-5:]


class Judge(unittest.TestCase):
    def setUp(self) -> None:
        if frames is None:
            self.fail(f"没过：这里没有 frames.py（{WHY}）")

    def judge(self, rows: list[dict], big: dict[int, np.ndarray], thumbs: np.ndarray) -> list[str]:
        return list(frames.tell(frames.judge(LOOK, rows, big.__getitem__, thumbs)))

    def red(self, want: str, lines: list[str]) -> None:
        self.assertTrue(any(want in x for x in lines), lines)

    def test_clean_film_passes(self) -> None:
        self.assertEqual(self.judge(*film((60, draw()))), [])

    def test_orange_outside_icon(self) -> None:
        """清单 6：图标以外有橙色，说得出第几秒。"""
        lines = self.judge(*film((45, draw()), (45, draw(blob="#d97757"))))
        self.red("第 1.5 秒  图标以外有", lines)

    def test_blank_frame(self) -> None:
        """清单 6：插了一张空帧。单独一张的从帧间差看出来，停在空桌子上的从画面看出来。"""
        self.red("第 0.7 秒  闪了 1 帧", self.judge(*film((20, draw()), (1, draw(desk=False)), (39, draw()))))
        rows, big, thumbs = film((60, draw(desk=False)))
        for r in rows:
            r["words"], r["icons"] = [], []
        self.red("第 0.0 秒  空帧", self.judge(rows, big, thumbs))
        for r in rows:
            r["total"] = 20  # 片尾淡到底色，不算
        self.assertFalse(any("空帧" in x and "第 0.5" in x for x in self.judge(rows, big, thumbs)))

    def test_pale_words(self) -> None:
        """清单 6：字色太浅。"""
        self.red(f"第 0.0 秒  「{WORD}」的对比度只有", self.judge(*film((30, draw(ink="#8fa8a0")))))

    def test_thin_line_does_not_stand_in_for_pale_words(self) -> None:
        """浅字旁边有一条细深线，竖的、横的、斜着擦过去的，照样报字太浅；字够深的，有没有线都不报。"""
        lines = {"竖": (549, 130, 549, 180), "横": (436, 173, 556, 173), "斜": (436, 176, 556, 168), "一左一右": (442, 130, 442, 180, 442, 176, 549, 176)}
        for way, line in lines.items():
            with self.subTest(way):
                self.assertEqual(self.judge(*film((30, draw(line=line)))), [])
                if way != "一左一右":  # 横竖都有线的认不出来，见 frames.contrast
                    self.red("的对比度只有 1", self.judge(*film((30, draw(ink="#93aaa2", line=line)))))

    def test_word_of_one_stroke(self) -> None:
        """「一」只占两三行，剩下的行都是空的，不能当成没有字。"""
        for ink, want in ((INK, True), ("#93aaa2", False)):
            img = draw(ground=GROUND, desk=False).copy()
            img[150:154, 445:480] = [int(ink[i : i + 2], 16) for i in (1, 3, 5)]
            self.assertEqual(frames.contrast(img, [440, 130, 485, 176]) > 4.5, want)
        self.assertEqual(frames.contrast(draw(desk=False), [440, 130, 485, 176]), 1.0)
        self.assertEqual(frames.contrast(draw(), [700, 400, 720, 420]), 1.0)  # 框在画面外头

    def test_small_words(self) -> None:
        """清单 6：字号低于下限。还在动的字不算，光是标点的不算，前面放大给人读过的也不算。"""
        rows, big, thumbs = film((30, draw()))
        self.red("只有 30 像素，最小 32", self.judge([row(0, px=30)], big, thumbs))
        self.red("只有 24 像素，最小 26", self.judge([row(0, px=24, kind="code")], big, thumbs))
        self.assertEqual(self.judge([row(0, px=30, kind="code")], big, thumbs), [])
        self.assertEqual(self.judge([row(0, px=10, ok=False)], big, thumbs), [])
        self.assertEqual(self.judge([row(0), row(15, px=20)], big, thumbs), [])
        self.assertEqual(len(self.judge([row(0, px=20), row(15)], big, thumbs)), 1)
        half = row(15, px=20)
        half["words"][0]["s"] = WORD[:3]  # 敲到一半的字，整个词前面读过
        self.assertEqual(self.judge([row(0), half], big, thumbs), [])
        self.assertEqual(len(self.judge([half, row(30)], big | {30: big[0]}, thumbs)), 1)
        dots = row(0, px=10)
        dots["words"][0]["s"] = "    …"
        self.assertEqual(self.judge([dots], big, thumbs), [])

    def test_small_label_is_not_a_line_being_typed(self) -> None:
        """整行前面读过，也只放过正敲着的半行：同一个地方后来敲全了，或者刚才是全的、正在删。另一处写一块小字，碰巧是那行的开头，照样报。"""
        whole, place = "python hello.py", [440, 134, 552, 176]

        def shot(*words: tuple[str, float, list[int]]) -> dict:
            r = row(px=44)
            r["words"] = [{"s": s, "kind": "read", "px": px, "box": box, "ok": True} for s, px, box in words]
            return r

        def small(*rows: dict) -> list[str]:
            _, big, thumbs = film((15 * len(rows), draw()))
            return [x for x in self.judge([r | {"f": i * 15} for i, r in enumerate(rows)], big, thumbs) if "像素，最小" in x]

        said = (whole, 44, place)
        there = [300, 134, 340, 160]
        label = ("python", 20, there)
        self.red("「python」只有 20 像素", small(shot(said), shot(said, label), shot(said, label)))  # 整行也在画面上
        self.red("「python」只有 20 像素", small(shot(said), shot(label), shot(label)))  # 整行早就过去了
        self.red("「python」只有 20 像素", small(shot(said), shot(label), shot(("python3 -V", 44, there))))  # 换成了别的一行
        for n in ((6, 9, 15), (15, 9, 6), (6, 6, 15)):  # 敲着、删着、敲到一半停了一下；字一边多一边挪两个像素
            typed = [shot((whole[:k], 20, [300 + 2 * i, 134, 340, 160])) for i, k in enumerate(n)]
            self.assertEqual(small(shot(said), *typed), [])
        self.red("「pyth」只有 20 像素", small(shot(("pyth", 20, there)), shot((whole, 20, there)), shot(said)))  # 整行还没读过
        sign, near = ("对话记录", 44, [40, 40, 200, 84]), ("对话记录", 60, [80, 80, 300, 140])  # 镜头推近前后
        late, big = ("python", 30, [400, 180, 460, 215]), (whole, 44, [300, 250, 500, 290])
        self.red("「python」只有 20 像素", small(shot(said), shot(sign, label), shot(near, late, big)))  # 推近以后还是那几个字
        self.red("「python」只有 20 像素", small(shot(said), shot(sign, label), shot(sign, label), shot(near, big)))  # 停了两次，推近时撤了
        self.assertEqual(small(shot(said), shot(sign, label), shot(near, big)), [])  # 推近时敲全了

    def scrolled(self, *, low: bool = False, push: int = 999, labels: dict[str, int] | None = None) -> list[set[str]]:
        """远景里挨着敲三条命令，第三条敲到一半终端滚一行，再过 push 帧镜头推近。跟细看的那几帧有 15 种错位，各跑一遍，看点了哪几行小字的名。

        labels 是终端那一列里另外写着的小字，在第几行的位置上，不跟着滚。第二条命令的输出没有放大给人读过。
        """
        got = []
        for late in range(15):
            runs = [("ls", "hello.py  notes.txt", 20 + late), ("ls *.py", "hello.py", 65 + late), ("python hello.py", "Hello, World!", 110 + late)]
            rows = [row() | {"words": [{"s": s, "kind": "code", "px": 44, "box": [0, 0, 9, 9], "ok": True} for cmd, out, _ in runs for s in (f"$ {cmd}", out) if s != "hello.py"]}]
            for f in range(15, 200, 15):
                k = 1 + 0.0005 * f + 0.02 * min(25, max(0, f - runs[2][2] - push))  # 平时慢慢往前漂
                lines = [*enumerate(terminal(f, runs, low)), *((i, s) for s, i in (labels or {}).items())]
                texts = [("对话记录", "read", 40, 300, 200), *((s, "code", 22.3, 1100, 400 + i * 36) for i, s in lines)]
                rows.append(row(f) | {"words": [{"s": s, "kind": kind, "px": px * k if s else None, "box": [round(960 + (x - 960) * k), round(540 + (y - 540) * k), 0, 0], "ok": s != ""} for s, kind, px, x, y in texts]})
            read = frames.first_read(rows, LOOK)
            with mock.patch.object(frames, "contrast", return_value=21):
                bad = [x for r in rows for x in frames.judge_row(np.zeros((9, 16, 3), np.uint8), r, LOOK, read, rows)]
            got.append({x.split("「")[1].split("」")[0] for x in bad if "像素，最小" in x})
        return got

    def test_line_being_typed_moves(self) -> None:
        """终端往上滚、镜头推近，正敲着的半行都会挪地方，还是那一行，不报。low 档头一条命令就滚，旁边没有别的行可以对照。"""
        for how in ({}, {"low": True}, {"push": 9}, {"push": 9, "low": True}):
            with self.subTest(how):
                self.assertEqual(self.scrolled(**how), [{"hello.py"}] * 15)

    def test_small_text_in_the_same_column(self) -> None:
        """跟终端同一列、一样大，可是不跟着滚的小字，照样报；紧贴在上面、下面都一样。滚上去还是那几个字的输出也报。"""
        labels = {"$ pyth": -1, "$ python": 5}
        for how in ({}, {"low": True}, {"push": 9}):
            with self.subTest(how):
                self.assertEqual(self.scrolled(labels=labels, **how), [{"hello.py", *labels}] * 15)

    def test_icon_stretched_or_recoloured(self) -> None:
        """清单 5：上场时宽高不等比，或者颜色不是官方那个。"""
        _, big, thumbs = film((30, draw()))
        self.red("第 0.0 秒  图标被拉歪了，宽高比 1.2", self.judge([row(0, ratio=1.2)], big, thumbs))
        self.red("图标的颜色跟官方差", self.judge(*film((30, draw(icon="#c96442")))))

    def test_cut_must_be_registered(self) -> None:
        """换布景的那一帧登记过就不算突变，没登记就红。"""
        rows, big, thumbs = film((30, draw()), (30, draw(ground="#30302e", ink="#ffffff")))
        self.red("第 1.0 秒  没登记的硬切", self.judge(rows, big, thumbs))
        for cut in (30, 29.2):  # 哪一行报的都算；落在两帧中间的，从后一帧起换
            rows[-1]["cuts"] = [cut]
            self.assertEqual(self.judge(rows, big, thumbs), [])

    def test_things_must_not_jump(self) -> None:
        """东西一帧跨一大步就红；快跑、忽然露面、切镜头都不算。"""
        _, big, thumbs = film((30, draw()))
        slow = tuple(range(0, 64, 4))
        self.red("第 0.3 秒  「你」一帧跳了 120 像素", self.judge([row(0, xs=(*slow[:9], *(x + 116 for x in slow[9:])))], big, thumbs))
        for fine in (slow, tuple(x * x for x in range(16)), (*[None] * 8, *(300 + x for x in slow[:8]))):
            self.assertEqual(self.judge([row(0, xs=fine)], big, thumbs), [])
        cut = row(0, xs=(*slow[:9], *(x + 116 for x in slow[9:])))
        cut["cuts"] = [9]
        self.assertEqual(self.judge([cut], big, thumbs), [])

    def test_same_frame_twice(self) -> None:
        """指针的影子只在它自己走的那几帧里开关，别的帧就看上一帧渲的是谁：三个页面轮着渲，每三帧闪一下。"""
        rows, big, thumbs = film((60, draw()))
        rows[2]["unsure"] = ["你"]
        bad = frames.judge(LOOK, rows, big.__getitem__, thumbs)
        self.assertEqual(bad, [(30, "「你」同一帧渲两次不一样，有个状态只在别的帧里写过")], "没过：同一帧渲两次不一样，没有报")

    def test_bounce_is_not_a_flash(self) -> None:
        """落下来弹一下，几帧以后回到原处，不是闪；正动着的时候真闪一帧，或者刚切完就闪，照样要红。"""

        def card(ys: list[int]) -> np.ndarray:
            film = np.full((len(ys), *frames.THUMB[::-1], 3), 200, np.uint8)
            for img, y in zip(film, ys):
                img[y : y + 40, 50:150] = 40
            return film

        self.assertEqual(frames.flashes(card([0, 12, 24, 36, 48, 44, 40, 36, 36, 36]), set()), [])
        moving = card(list(range(0, 45, 3)))
        moving[8] = 200
        self.assertEqual(frames.flashes(moving, set()), [(8, "闪了 1 帧")])
        after = card([0] * 5 + [60] * 8)
        after[6] = 200
        self.assertEqual(frames.flashes(after, {5}), [(6, "闪了 1 帧")])

    def test_fast_camera_is_not_a_cut(self) -> None:
        """镜头快速推拉时每一帧都差很多，但前后差不多大，不算。"""
        base = np.asarray(Image.fromarray(draw()).resize((960, 540)))
        thumbs = np.stack([np.asarray(Image.fromarray(base[i * 9 : i * 9 + 270, i * 16 : i * 16 + 480]).resize(frames.THUMB)) for i in range(30)])
        self.assertEqual(frames.flashes(thumbs, set()), [])

    def test_blank_frame_while_camera_flies(self) -> None:
        """镜头横着飞、推近的时候，帧帧都差很多；夹在里头的空帧照样点名是第几帧，空了几帧都只报一次。没有空帧的不报。"""
        wide = Image.new("RGB", (2400, 1080), GROUND)
        d = ImageDraw.Draw(wide)
        for i in range(0, 2400, 120):
            d.rectangle((i, 0, i + 62, 1080), fill=("#30302e", "#fbfaf6", "#3a3936")[i // 120 % 3])
        across = [(40 + i * 34, 100, 1000 + i * 34, 640) for i in range(34)]
        closer = [(1200 - 1000 / 1.06**i, 540 - 506 / 1.06**i, 1200 + 1000 / 1.06**i, 540 + 506 / 1.06**i) for i in range(34)]
        for way, boxes in (("横着飞", across), ("推近", closer)):
            thumbs = np.stack([np.asarray(wide.crop([round(x) for x in box]).resize(frames.THUMB)) for box in boxes])
            rows = [row(f) for f in range(0, len(boxes), frames.STEP)]
            big = {r["f"]: draw() for r in rows}
            for n in (0, 1, 3, 6):
                with self.subTest(way, n=n):
                    shown = thumbs.copy()
                    shown[20 : 20 + n] = np.asarray(Image.new("RGB", frames.THUMB, GROUND))
                    bad = frames.judge(LOOK, rows, big.__getitem__, shown)
                    self.assertEqual([f for f, what in bad if what.startswith("空帧")], [20] if n else [], bad)
                    self.assertTrue(n or not bad, bad)


if __name__ == "__main__":
    unittest.main()
