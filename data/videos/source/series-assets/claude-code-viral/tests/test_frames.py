"""frames.py 的测试：判断都吃图片，这里现画几张小图喂给它，不用起浏览器，也不用成片。「清单 N」同 test_look.py。"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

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


def draw(*, ground: str = GROUND, icon: str | None = ORANGE, blob: str | None = None, ink: str = INK, desk: bool = True) -> np.ndarray:
    """一张桌子：左边图标，中间一块深色东西，右边一个词。"""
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


if __name__ == "__main__":
    unittest.main()
