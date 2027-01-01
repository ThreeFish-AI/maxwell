"""改哪里只渲哪里（render_reuse.py、mp4.py）。清单 1 到 10 各至少一条。

不开显卡，也不用 node_modules：`Fake` 顶替打包、算指纹、渲、拼那一头。它拿一部用字典写的小片子当真，
「渲」出来的每一帧就是那一帧该有的内容，所以用错一段旧的，拼出来的整片跟从头渲的马上对不上。
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import shutil
import struct
import subprocess
import time
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
FPS = 30
#: 会算指纹的那份共用画风。技能单独装在别处时旁边没有它，用到真目录的几条就跳过。
LOOK = next(
    (
        d
        for p in SCRIPTS.parents
        if (
            d := p / "data/videos/source/series-assets/claude-code-viral/skeleton/video"
        ).is_dir()
    ),
    None,
)
real = pytest.mark.skipif(LOOK is None, reason="旁边没有 claude-code-viral 的画风骨架")


@pytest.fixture
def rr():
    """旧代码里还没有这份脚本：接住，明说没过。"""
    try:
        import render_reuse
    except ImportError as e:
        pytest.fail(f"没过：还不会只渲变了的段（{e}）", pytrace=False)
    return render_reuse


# ── 假的片子和假的渲染 ───────────────────────────────────────────────


def box(kind: bytes, *body: bytes) -> bytes:
    data = b"".join(body)
    return struct.pack(">I4s", len(data) + 8, kind) + data


def table(kind: bytes, rows: list[tuple], head: bytes = b"\0" * 4) -> bytes:
    return box(
        kind,
        head,
        struct.pack(">I", len(rows)),
        *(struct.pack(f">{len(r)}I", *r) for r in rows),
    )


def track(
    kind: bytes,
    scale: int,
    step: int,
    samples: list[bytes],
    at: int,
    setup: bytes,
    skip: int = 0,
) -> bytes:
    n = len(samples)
    stsd = (
        table(b"stsd", [])
        if not setup
        else box(b"stsd", b"\0" * 8, box(b"avc1", box(b"avcC", setup)))
    )
    stbl = box(b"stbl", stsd, table(b"stts", [(n, step)]), table(b"stsc", [(1, n, 1)]), box(b"stsz", b"\0" * 8, struct.pack(">I", n), *(struct.pack(">I", len(s)) for s in samples)), table(b"stco", [(at,)]))  # fmt: skip
    mdhd = box(b"mdhd", struct.pack(">IIIII", 0, 0, 0, scale, n * step), b"\0" * 4)
    edit = (
        box(b"edts", table(b"elst", [(n * step * 1000 // scale, skip, 65536)]))
        if skip
        else b""
    )
    return box(
        b"trak",
        edit,
        box(
            b"mdia", mdhd, box(b"hdlr", b"\0" * 8, kind, b"\0" * 13), box(b"minf", stbl)
        ),
    )


def film_file(
    path: Path,
    pics: list[bytes] | None,
    ears: list[bytes] | None,
    setup: bytes = b"\1same",
    step: int = 3000,
) -> Path:
    """写一个真能读的 mp4，每帧是一个带长度的 h264 单元。"""
    units = [struct.pack(">I", len(p) + 1) + b"\x65" + p for p in pics or []]
    head = box(b"ftyp", b"isom")
    first = len(head) + 8
    traks = [] if pics is None else [track(b"vide", 90000, step, units, first, setup)]
    if ears is not None:
        traks.append(
            track(b"soun", 48000, 1024, ears, first + sum(map(len, units)), b"", 2048)
        )
    mvhd = box(b"mvhd", struct.pack(">IIIII", 0, 0, 0, 1000, 0), b"\0" * 80)
    path.write_bytes(
        head + box(b"mdat", *units, *(ears or [])) + box(b"moov", mvhd, *traks)
    )
    return path


def hum(total: int, tone: str = "") -> list[bytes]:
    """跟画面一样长的声音：前面 2048 个采样是编码器垫的，最后一包补满。"""
    return [
        f"{tone}{i}".encode() for i in range(-(-(total * 48000 // FPS + 2048) // 1024))
    ]


#: 一部小片子：三镜五句。每镜里的东西各在哪一句露面，写的是从镜头头一帧算起的样子。
FILM = {
    "lang": "zh",
    "wide": {
        "studio.ts": "1",
        "look.json": "1",
        "three": "0.188.0",
        "remotion": "4.0.552",
        "截图质量": "90",
    },
    "lines": [
        ["p0-01", "先看这张桌子", 40],
        ["p0-02", "它要问过你", 30],
        ["p1-01", "再看这把钥匙", 50],
        ["p1-02", "钥匙交给谁", 35],
        ["p2-01", "最后关灯", 45],
    ],
    "shots": [["p0-01", "p0-02"], ["p1-01", "p1-02"], ["p2-01"]],
    "things": {
        "杯子": {"p0-01": 3},
        "钥匙": {"p1-01": 7, "p1-02": 7},
        "台灯": {"p2-01": 1},
    },
}


class Fake:
    """照字典算每一帧。calls 记下真渲了哪几段。"""

    def __init__(self, film: dict):
        self.f, self.calls, self.stop_after, self.hurt, self.now = (
            film,
            [],
            None,
            None,
            None,
        )
        self.at, self.cuts, a = [], [], 12  # 开头 12 帧没有话
        for shot in film["shots"]:
            self.cuts.append(a if self.cuts else 0)
            for sid, text, n in film["lines"]:
                if sid in shot:
                    self.at.append((sid, a, n, text, self.cuts[-1]))
                    a += n
        self.total = a + 20  # 片尾 20 帧

    def frame(self, f: int) -> tuple[str, str, str]:
        """→ 机位、桌上的东西、字。位置只跟着镜头头一帧走。"""
        sid, a, _, text, cut = next(
            (x for x in self.at if x[1] <= f < x[1] + x[2]),
            ("", 0, 0, "", self.cuts[-1] if f > 12 else 0),
        )
        things = {k: v[sid] + (f - a) for k, v in self.f["things"].items() if sid in v}
        return (
            f"机位{f - cut}",
            json.dumps(things, ensure_ascii=False, sort_keys=True),
            text,
        )

    def pixels(self, f: int) -> bytes:
        return json.dumps(
            [self.f["lang"], self.f["wide"], *self.frame(f)],
            ensure_ascii=False,
            sort_keys=True,
        ).encode()

    def whole(self) -> list[bytes]:
        return [self.pixels(f) for f in range(self.total)]

    def film(self) -> dict:
        def code(x: str) -> str:
            return hashlib.sha1(x.encode()).hexdigest()[:16]

        return {
            "total": self.total,
            "cuts": self.cuts,
            "lines": [[sid, a, n] for sid, a, n, *_ in self.at],
            "size": [1920, 1080, FPS],
            "strange": [],
            "firm": list(range(self.total)),
            "loose": [],
            "rows": [[code(x) for x in self.frame(f)] for f in range(self.total)],
        }

    def key(self) -> dict[str, str]:
        return {**self.f["wide"], "语言": self.f["lang"]}

    def sound_key(self) -> str:
        return hashlib.sha256(
            json.dumps(self.f["lines"], ensure_ascii=False).encode()
        ).hexdigest()

    def render(self, a: int, b: int, out: Path) -> None:
        if self.stop_after is not None and len(self.calls) >= self.stop_after:
            raise OSError("断电了")
        self.calls.append((a, b))
        film_file(out, [self.pixels(f) for f in range(a, b)], None)

    def sound(self, out: Path) -> None:
        film_file(out, None, hum(self.total))

    def join(self, files: list[Path], sound: Path, out: Path) -> None:
        pics = [p for f in files for p in body(f)]
        ears = hum(self.total)
        film_file(out, *(self.hurt(pics, ears) if self.hurt else (pics, ears)))

    def differ(self, film: Path, frames: list[int]) -> dict[int, float]:
        now, then = (self.now or self).whole(), body(film)
        return {f: 0.5 if now[f] == then[f] else 80.0 for f in frames}


def body(path: Path) -> list[bytes]:
    """→ 每一帧的内容，去掉长度和单元头。"""
    import mp4

    data = path.read_bytes()
    return [data[s.at + 5 : s.at + s.size] for s in mp4.picture(path).samples]


def edit(film: dict = FILM, **change) -> dict:
    """→ 改过的一份片子。say 改一句的字，long 改一句的长短，move 挪一件东西，wide 改管全片的。"""
    f = copy.deepcopy(film)
    for line in f["lines"]:
        line[1] = change.get("say", {}).get(line[0], line[1])
        line[2] = change.get("long", {}).get(line[0], line[2])
    for (thing, sid), x in change.get("move", {}).items():
        f["things"][thing][sid] = x
    f["wide"] |= change.get("wide", {})
    f["lang"] = change.get("lang", f["lang"])
    return f


@pytest.fixture
def shop(rr, tmp_path):
    """→ run(片子, 摆弄 Fake 的函数) → (Fake, 账, 屏幕上的话)。整片出在 out/draft.mp4。"""

    def run(film: dict = FILM, tweak=None):
        cam, said = Fake(film), []
        if tweak:
            tweak(cam)
        store = rr.Store(tmp_path / "store", "s01-demo", film["lang"])
        got = rr.reuse(cam, store, run.out, said.append)
        assert body(run.out) == cam.whole(), "拼出来的跟从头渲的不一样"
        return cam, got, "\n".join(said)

    run.out = tmp_path / "out" / "draft.mp4"
    run.segs = lambda lang="zh": {
        p.name: (p.read_bytes(), p.stat().st_ino)
        for p in (tmp_path / "store/s01-demo" / lang).glob("*.mp4")
    }
    return run


# ── 清单 ─────────────────────────────────────────────────────────────


def test_nothing_changed_renders_nothing(shop):
    """清单 1：什么都没改，一段都不重渲，整片跟上一版一个字节不差。"""
    first, *_ = shop()
    assert len(first.calls) == 7  # 片头、五句、片尾
    before = shop.out.read_bytes()
    again, got, said = shop()
    assert again.calls == [] and got["made"] == []
    assert shop.out.read_bytes() == before
    assert "0 段新渲" in said


def test_longer_line_renders_only_what_it_touches(shop):
    """清单 2：一句配音变长，只渲这一句；后面整体挪了位置、画面没变的用旧的。"""
    shop()
    cam, got, _ = shop(edit(long={"p1-01": 57}))
    # 机位从镜头头一帧算起：同一镜里排在后面的 p1-02 跟着变，下一镜 p2-01 和片尾只是挪了 7 帧
    assert got["made"] == ["p1-01", "p1-02"]
    assert "50 帧变成 57 帧" in got["why"]["p1-01"]
    assert got["why"]["p1-02"] == "机位变了"
    assert sum(b - a for a, b in cam.calls) == 57 + 35


def test_moved_thing_renders_only_where_it_shows(shop):
    """清单 3：挪一件东西，只渲它露面的那几段，别的段的文件没动。"""
    shop()
    before = shop.segs()
    _, got, _ = shop(edit(move={("钥匙", "p1-01"): 9, ("钥匙", "p1-02"): 9}))
    assert got["made"] == ["p1-01", "p1-02"] and set(got["why"].values()) == {
        "桌上的东西变了"
    }
    after = shop.segs()
    assert {k: after[k] for k in before} == before and len(after) == len(before) + 2


def test_one_subtitle_letter_renders_one_line(shop):
    """清单 4：字幕改一个字，只渲念到这一句的那一段。"""
    shop()
    _, got, _ = shop(edit(say={"p0-02": "它要问过我"}))
    assert got["made"] == ["p0-02"] and got["why"]["p0-02"] == "画面上的字变了"


@pytest.mark.parametrize(
    "what", ["studio.ts", "look.json", "three", "remotion", "截图质量"]
)
def test_film_wide_change_drops_every_segment(shop, what):
    """清单 5：灯光、颜色表、three 和 Remotion 的版本、渲染参数，改了哪一样旧段都一段不用。"""
    shop()
    cam, got, _ = shop(edit(wide={what: "换了"}))
    assert len(cam.calls) == 7
    assert set(got["why"].values()) == {f"管全片的变了：{what}"}


def test_interrupted_render_goes_on(rr, shop):
    """清单 6：渲到一半断了，渲好的留着，再跑只渲剩下的；断的那次不交片。"""

    def cut(cam):
        cam.stop_after = 3

    with pytest.raises(rr.Stop, match="断电了"):
        shop(tweak=cut)
    kept = shop.segs()
    assert len(kept) == 3 and not shop.out.exists()
    cam, *_ = shop()
    assert len(cam.calls) == 4
    assert {k: shop.segs()[k] for k in kept} == kept


@pytest.mark.parametrize(
    ("harm", "word"),
    [
        (lambda p: p.write_bytes(p.read_bytes()[:-40]), "字节"),
        (lambda p: p.write_bytes(b""), "字节"),
        (lambda p: film_file(p, [b"x"] * 3, None), "字节"),
        (lambda p: p.write_bytes(p.read_bytes()[:-1] + b"?"), "内容跟入库时不一样"),
        (lambda p: p.with_suffix(".json").unlink(), "记录读不了"),
        (lambda p: p.with_suffix(".json").write_text("[]"), "记录读不了"),
    ],
    ids=["截断", "空的", "换成三帧的", "改了一个字节", "记录没了", "记录写坏了"],
)
def test_broken_segment_is_found_and_rendered_again(shop, harm, word):
    """清单 7：库里有一段坏了，认得出来，只重渲这一段，别的不动。"""
    shop()
    before = shop.segs()
    bad = shop.out.parents[1] / "store/s01-demo/zh" / sorted(before)[2]
    harm(bad)
    cam, got, _ = shop()
    assert len(cam.calls) == 1 and word in next(iter(got["why"].values()))
    assert {k: v[0] for k, v in shop.segs().items()} == {
        k: v[0] for k, v in before.items()
    }


def test_wrong_frame_count_never_enters_the_store(rr, shop):
    """清单 7：渲出来的段少了一帧，不入库、不交片；记录跟着错的文件一起错，照样认得出来。"""

    def short(cam):
        real = cam.render
        cam.render = lambda a, b, out: (
            real(a, b - 1, out) if a == 12 else real(a, b, out)
        )

    with pytest.raises(rr.Stop, match="应该有 40 帧，实际 39 帧"):
        shop(tweak=short)
    shop()
    store = rr.Store(shop.out.parents[1] / "store", "s01-demo", "zh")
    name = next(iter(shop.segs())).removesuffix(".mp4")
    p = film_file(store.dir / f"{name}.mp4", [b"x"] * 3, None)
    p.with_suffix(".json").write_text(
        json.dumps(
            {
                "size": p.stat().st_size,
                "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                "frames": 3,
            }
        )
    )
    assert store.get(name, 40) == (None, "应该有 40 帧，实际 3 帧")


def test_languages_never_mix(shop):
    """清单 8：画面上的字都一样，中文的段英文也不用，各渲各的。"""
    shop()
    zh = shop.segs()
    en, *_ = shop(edit(lang="en"))
    assert len(en.calls) == 7 and shop.segs() == zh
    assert not set(zh) & set(shop.segs("en"))
    assert shop()[0].calls == []


@pytest.mark.parametrize(
    ("hurt", "word"),
    [
        (lambda v, a: (v[:52] + v[53:], a), "帧"),
        (lambda v, a: (v[:52] + v[51:], a), "帧"),
        (lambda v, a: (v[:52] + [v[51]] + v[53:], a), "第 52 帧"),
        (lambda v, a: (v[:52] + [b"black"] + v[53:], a), "第 52 帧"),
        (lambda v, a: (v[:82] + v[132:] + v[82:132], a), "对不上"),
        (lambda v, a: (v, a[:-9]), "声音"),
        (lambda v, a: (v, a + [b"more"] * 9), "声音"),
        (lambda v, a: (v, None), "一条声音"),
    ],
    ids=[
        "丢一帧",
        "多一帧",
        "重复帧",
        "黑帧",
        "两段接反",
        "声音短了",
        "声音长了",
        "没有声音",
    ],
)
def test_bad_seam_is_never_delivered(rr, shop, hurt, word):
    """清单 9：接缝处丢帧、重复、黑帧、接反，声音短了长了没了，都查得出来；上一版成片原样留着。"""
    shop()
    before = shop.out.read_bytes()

    def spoil(cam):
        cam.hurt = hurt

    with pytest.raises(rr.Stop, match=word):
        shop(edit(say={"p0-02": "改了"}), spoil)
    assert shop.out.read_bytes() == before
    assert not list(shop.out.parent.glob(".*part*"))


def test_film_has_the_same_length_and_timing(rr, shop, tmp_path):
    """清单 9：总帧数、每帧的时刻、时长、声音的头尾，跟从头渲的一样；放的时刻不匀也拦。"""
    import mp4

    cam, *_ = shop(edit(long={"p0-01": 41}))
    pic, ear = mp4.tracks(shop.out)
    assert len(pic.samples) == cam.total == 233 and pic.seconds() == pytest.approx(
        233 / 30
    )
    assert [s.when for s in pic.samples] == [i * 3000 for i in range(233)]
    assert ear.samples[0].when == -2048  # 编码器垫的那两包，播放时跳过
    seg = film_file(tmp_path / "seg.mp4", cam.whole(), None)
    tune = film_file(tmp_path / "ear.mp4", None, hum(233))
    slow = film_file(tmp_path / "slow.mp4", cam.whole(), hum(233), step=3003)
    with pytest.raises(rr.Stop, match="时刻不对"):
        rr.check_film(slow, [seg], tune, 233, FPS)
    brief = film_file(tmp_path / "brief.mp4", None, hum(200))
    with pytest.raises(rr.Stop, match="声画对不齐"):
        rr.check_film(
            film_file(tmp_path / "x.mp4", cam.whole(), hum(200)), [seg], brief, 233, FPS
        )


@pytest.mark.parametrize("final", [False, True])
@pytest.mark.parametrize("lang", ["zh", "en"])
def test_old_episode_keeps_its_command(monkeypatch, tmp_path, final, lang):
    """清单 10：没开这个功能的老集，渲染命令跟改之前逐字一样。"""
    import approvals
    import pipeline

    (tmp_path / "video/node_modules").mkdir(parents=True)
    ran = []
    monkeypatch.setattr(
        pipeline, "run", lambda cmd, cwd=None, env=None: ran.append((cmd, cwd)) or 0
    )
    monkeypatch.setattr(pipeline, "check_skeleton_for_lang", lambda root, lang: 0)
    monkeypatch.setattr(approvals, "render_draft", lambda root, lang, go: go())
    assert (
        pipeline.render_remotion(
            tmp_path, {"render": {"draft_scale": 0.5}}, final, lang
        )
        == 0
    )
    out = f"../out/{'final' if final else 'draft'}{'' if lang == 'zh' else '.en'}.mp4"
    want = ["./node_modules/.bin/remotion", "render", "Main", out]
    want += [] if final else ["--scale", "0.5", "--jpeg-quality", "60"]
    want += [] if lang == "zh" else ["--props", '{"lang":"en"}']
    assert ran == [(want, tmp_path / "video")]


def test_switch_sends_the_render_to_the_reuse_script(rr, monkeypatch, tmp_path, capsys):
    """开关：toml 里打开或者带 --reuse 才走段库；--no-reuse 压过 toml；集里不会算指纹就照旧整片渲，并且说一声。"""
    import approvals
    import pipeline

    (tmp_path / "video/node_modules").mkdir(parents=True)
    ran = []
    monkeypatch.setattr(
        pipeline, "run", lambda cmd, cwd=None, env=None: ran.append(cmd) or 0
    )
    monkeypatch.setattr(approvals, "render_draft", lambda root, lang, go: go())
    on, whole = {"render": {"reuse": True}}, "./node_modules/.bin/remotion"
    pipeline.render_remotion(tmp_path, on, True, "zh")
    assert ran.pop()[0] == whole and "还不会算指纹" in capsys.readouterr().out
    (tmp_path / "video/src/look").mkdir(parents=True)
    (tmp_path / "video/src" / rr.SEEN).write_text('{"seen": []}')
    for cfg, flag, reused in [
        (on, None, True),
        (on, False, False),
        ({}, True, True),
        ({}, None, False),
    ]:
        pipeline.render_remotion(tmp_path, cfg, False, "zh", flag)
        assert (ran[-1][0] == "uv") is reused
    pipeline.render_remotion(tmp_path, on, False, "zh")
    draft = ran[-1]
    assert draft[draft.index("--lang") + 1] == "zh" and draft[-4:] == [
        "--scale",
        "0.5",
        "--jpeg-quality",
        "60",
    ]
    pipeline.render_remotion(tmp_path, on, True, "zh")
    assert "--scale" not in ran[-1] and ran[-1][-1].endswith("out/final.mp4")


def test_new_episode_has_it_on_and_old_ones_do_not(rr):
    """新集的模板里是开着的；老集的 toml 没写这一项，缺省是关的。"""
    import tomllib

    import config

    text = (SCRIPTS.parent / "assets/video-skeleton/pipeline.toml.tmpl").read_text(
        encoding="utf-8"
    )
    assert tomllib.loads(text)["render"]["reuse"] is True
    assert config.default("render.reuse") is False


def test_old_segment_that_no_longer_matches_stops_the_delivery(rr, shop):
    """指纹漏算了什么：抽出来重渲的那几帧跟旧段对不上，报错，点出是哪一段，上一版原样留着。"""
    shop()
    before = shop.out.read_bytes()

    def leak(cam):  # 指纹没变，真渲出来的却变了
        cam.now = Fake(edit(wide={"studio.ts": "漏了"}))

    with pytest.raises(rr.Stop, match="旧段跟现在渲出来的不一样：片头") as e:
        shop(tweak=leak)
    assert "--no-reuse" in str(e.value) and shop.out.read_bytes() == before


def test_missing_prints_are_never_trusted(rr, shop):
    """拿不准就当变了：有一帧的指纹没收到，那一段每次都重渲，别的照旧复用。"""

    def lose(cam):
        real = cam.film
        cam.film = lambda: (
            (f := real())
            | {"rows": [None if i == 60 else r for i, r in enumerate(f["rows"])]}
        )

    shop(tweak=lose)
    _, got, _ = shop(tweak=lose)
    assert got["made"] == ["p0-02"]


def test_report_says_how_much_was_saved(shop):
    """跑完说清楚：渲了哪几段、为什么、省了多少、段库多大。"""
    shop()
    _, _, said = shop(edit(say={"p0-02": "改了一句"}))
    assert "渲 p0-02（第 52 到 81 帧）：画面上的字变了" in said
    assert "1 段新渲、6 段用旧的" in said and "少渲 202 帧" in said and "段库" in said


def test_store_forgets_what_nobody_used_for_a_month(rr, tmp_path):
    """段库：30 天没用过的清掉，用过的续上；没写完的留一天；别人的文件不碰。"""
    store = rr.Store(tmp_path, "s01", "zh")
    now = time.time()
    names = {k: k[0] * 32 for k in ("a", "b", "c")}
    for k in names.values():
        store.put(k, film_file(store.part(k), [b"x"], None), 1)
    note = store.dir / "说明.mp4"
    note.write_bytes(b"mine")
    half = store.part("d" * 32)
    half.write_bytes(b"half")
    for p in store.dir.iterdir():
        os.utime(p, (now - 40 * 86400,) * 2)
    assert store.get(names["a"], 1)[0]  # 用一次就续上
    gone, left = store.prune(now)
    assert gone == 3 and left > 0
    assert sorted(p.name for p in store.dir.iterdir()) == sorted(
        [f"{names['a']}.mp4", f"{names['a']}.json", note.name]
    )


def test_two_shots_that_look_the_same_share_one_segment(shop):
    """两镜从头到尾一模一样：只渲一次，接两次。"""
    twin = edit()
    twin["lines"] = [
        *twin["lines"][:2],
        ["p1-01", "又是这张桌子", 45],
        ["p2-01", "又是这张桌子", 45],
    ]
    twin["shots"], twin["things"] = [["p0-01", "p0-02"], ["p1-01"], ["p2-01"]], {}
    cam, got, _ = shop(twin)
    assert len(got["segs"]) == 6 and len(cam.calls) == 5


def test_frames_that_depend_on_the_last_one_are_called_out(shop):
    """换个次序算就不一样的帧：点出是哪一段、第几帧，抽查时绕开；一段都没法抽查要说出来。"""

    def shaky(firm):
        def tweak(cam):
            real = cam.film
            cam.film = lambda: real() | {"loose": [55, 56, 60], "firm": firm}

        return tweak

    shop(tweak=shaky([0]))
    asked = []

    def spy(cam):
        shaky([0])(cam)
        real = cam.differ
        cam.differ = lambda film, frames: asked.extend(frames) or real(film, frames)

    _, _, said = shop(tweak=spy)
    assert "p0-02 第 55 到 60 帧画成什么样要看上一帧渲的是谁" in said
    assert asked == [6]  # 只有片头那一段能单独抽
    assert "这次没抽查" in shop(tweak=shaky([]))[2]


def test_sound_that_fails_stops_the_delivery(rr, shop):
    """声音没混成：不交片，上一版原样留着；渲好的画面照样入库，再跑一段都不用重渲。"""
    shop()
    before = shop.out.read_bytes()

    def mute(cam):
        def sound(out: Path) -> None:
            raise rr.Stop("磁盘满了")

        cam.sound = sound

    longer = edit(long={"p2-01": 50})
    with pytest.raises(rr.Stop, match="声音没混成：磁盘满了"):
        shop(longer, mute)
    assert shop.out.read_bytes() == before
    assert shop(longer)[0].calls == []


# ── 真目录：哪些文件管全片，屏幕上的字怎么算 ─────────────────────────


@pytest.fixture
def episode(rr, tmp_path):
    """→ (集里的 video/src, 现在的 key())。通用骨架盖上画风骨架，跟真建出来的一集一样；依赖只摆版本号。"""
    video = tmp_path / "ep/video"
    for src in (SCRIPTS.parent / "assets/video-skeleton/video", LOOK):
        shutil.copytree(
            src,
            video,
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns("node_modules", "public"),
        )
    for name in json.loads((video / "package.json").read_text())["dependencies"]:
        home = video / "node_modules" / name
        home.mkdir(parents=True)
        (home / "package.json").write_text('{"version": "1.0.0"}')
    cam = rr.Remotion(video.parent, "zh", 1.0, 90, tmp_path)
    cam.got = {"size": [1920, 1080, FPS]}
    return video, cam.key


@real
@pytest.mark.parametrize(
    "rel", ["design/voice.ts", "chapters.json", "series-layers.json", "timing.json"]
)
def test_files_rewritten_after_a_new_take_do_not_drop_the_film(episode, rel):
    """清单 2：改稿、重配音以后脚本会自动重写这几份（build 写章节名和系列身份，voice-onsets.py 写落点，
    文件头还带当天日期），它们一变就整片重渲的话，改一句配音等于白做。真的 key() 不许跟着变。"""
    video, key = episode
    before = key()
    path = video / "src" / rel
    path.parent.mkdir(exist_ok=True)
    path.write_text("// 2027-01-02 重新量的\n", encoding="utf-8")
    assert key() == before


@real
@pytest.mark.parametrize(
    "rel",
    [
        "src/look/look.json",
        "src/look/studio.ts",
        "src/look/Film.tsx",
        "src/look/prints.tsx",
        "src/Main.tsx",
        "remotion.config.ts",
        "node_modules/three/package.json",
        "node_modules/remotion/package.json",
    ],
)
def test_real_key_moves_with_light_colour_and_versions(episode, rel):
    """清单 5：真的 key()，灯光代码、颜色表、算指纹的代码、依赖版本，动了哪一样都得变。"""
    video, key = episode
    before = key()
    path = video / rel
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("1.0.0", "1.0.1") + "\n", encoding="utf-8")
    assert key() != before


@real
def test_numbers_on_screen_are_never_rounded_away(rr):
    """清单 4：屏幕上只改一个小数，指纹也得变；标签里的小数（位置、透明度）差在浮点尾数上才算没变。"""
    node = shutil.which("node")
    assert node, "这一条要 node 22.18 以上（直接跑 .ts），不要 node_modules"
    page = '<div style="opacity:{};left:12.25px">{}</div>'
    pages = [
        page.format(o, text)
        for o, text in [
            ("0.5", "每次 0.0003 美元"),
            ("0.5", "每次 0.0004 美元"),
            ("0.5", "3.1415"),
            ("0.5", "3.1416"),
            ("0.5", "4.10 版"),
            ("0.5", "4.1 版"),
            ("0.50000001", "4.1 版"),
            ("0.6", "4.1 版"),
        ]
    ]
    code = (
        "const {steady} = await import(process.argv[1]);"
        "console.log(JSON.stringify(JSON.parse(process.argv[2]).map(steady)))"
    )
    url = (LOOK / "src/look/steady.ts").as_uri()
    run = subprocess.run(
        [
            node,
            "--no-warnings",
            "--input-type=module",
            "-e",
            code,
            url,
            json.dumps(pages),
        ],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert run.returncode == 0, run.stderr[-800:]
    *texts, tail, far = json.loads(run.stdout)
    assert len(set(texts)) == 6, "屏幕上的字改了，指纹没变"
    assert tail == texts[-1] and far != texts[-1]


def test_hyperframes_says_it_renders_the_whole_film(rr, monkeypatch, tmp_path, capsys):
    """HyperFrames 的集还不会算指纹：开着开关照旧整片渲，得说一声。"""
    import hf_compile
    import pipeline

    (tmp_path / "video/node_modules").mkdir(parents=True)
    (tmp_path / "pipeline.toml").write_text('[render]\nengine = "hyperframes"\n')
    ran = []
    monkeypatch.setattr(
        pipeline, "run", lambda cmd, cwd=None, env=None: ran.append(cmd) or 0
    )
    monkeypatch.setattr(pipeline, "hf_env", dict)
    monkeypatch.setattr(hf_compile, "write_index", lambda root: 0)
    for cfg, flag, told in [
        ({}, True, True),
        ({"render": {"reuse": True}}, None, True),
        ({}, None, False),
    ]:
        pipeline.cmd_render(tmp_path, cfg, False, ["zh"], flag)
        assert ("照旧整片渲" in capsys.readouterr().out) is told
    assert "render" in ran[-1]


# ── 快片：几分钟出一版先看 ───────────────────────────────────────────


@pytest.fixture
def quick(rr, monkeypatch, tmp_path):
    """→ (集, 跑过的命令, 渲)。命令都不真跑。旧代码里没有快片这一档：接住，明说没过。"""
    import inspect

    import pipeline

    if "quick" not in inspect.signature(pipeline.cmd_render).parameters:
        pytest.fail("没过：render 还没有快片这一档", pytrace=False)
    (tmp_path / "video/node_modules").mkdir(parents=True)
    (tmp_path / "video/src/look").mkdir(parents=True)
    ran = []
    monkeypatch.setattr(
        pipeline, "run", lambda cmd, cwd=None, env=None: ran.append(cmd) or 0
    )
    monkeypatch.setattr(pipeline, "check_skeleton_for_lang", lambda root, lang: 0)

    def go(*lang_list: str) -> int:
        cfg = {"render": {"reuse": True}}
        return pipeline.cmd_render(tmp_path, cfg, False, [*lang_list], quick=True)

    return tmp_path, ran, go


def test_quick_film_never_passes_for_the_draft(quick):
    """快片有自己的文件名，不碰草渲，也不记草渲的账：拿它点不了头。"""
    root, ran, go = quick
    (root / "video/src/look/quick.json").write_text('{"lamps": 8, "res": 0.5}')
    assert go("zh", "en") == 0
    zh, en = ran
    for cmd, name, props in [
        (zh, "../out/quick.mp4", {"quick": True}),
        (en, "../out/quick.en.mp4", {"quick": True, "lang": "en"}),
    ]:
        assert cmd[:4] == ["./node_modules/.bin/remotion", "render", "Main", name]
        assert cmd[cmd.index("--scale") + 1] == "0.5"
        assert json.loads(cmd[cmd.index("--props") + 1]) == props
    assert not (root / "out").exists()


def test_quick_film_says_so_where_the_look_has_none(quick, capsys):
    """画面代码里没有这一档的集：说清楚，不拿草渲顶替。"""
    root, ran, go = quick
    assert go("zh") and ran == []
    assert "没有快片这一档" in capsys.readouterr().out
    (root / "pipeline.toml").write_text('[render]\nengine = "hyperframes"\n')
    assert go("zh") and ran == []
    assert "没有快片这一档" in capsys.readouterr().out


@real
def test_quick_film_settings_do_not_drop_the_real_one(episode):
    """快片调灯数、换角上那句话，正片的段照用；真骨架里这一档写全了，正片默认不带它。"""
    video, key = episode
    spec = video / "src/look/quick.json"
    if not spec.is_file():
        pytest.fail("没过：画风骨架里还没有快片这一档", pytrace=False)
    got, before = json.loads(spec.read_text(encoding="utf-8")), key()
    assert 0 < got["res"] < 1 and got["lamps"] < 128 and got["mark"]["zh"]
    assert "quick = false" in (video / "src/Main.tsx").read_text(encoding="utf-8")
    spec.write_text('{"lamps": 4, "res": 0.25}')
    assert key() == before


@real
def test_picture_only_change_keeps_the_sound(rr, episode, tmp_path):
    """只改了场景、道具、快片：声音不重混。换一条配音、改句间停顿、改放声音的组件，都得重混。"""
    video, key = episode
    voice = video / "public/audio"
    voice.mkdir(parents=True)
    (voice / "p0-01.mp3").write_bytes(b"1")
    cam = key.__self__
    sound = cam.sound_key()
    for rel in ("scenes/P0.tsx", "look/props.ts", "design/voice.ts"):
        path = video / "src" / rel
        path.parent.mkdir(exist_ok=True)
        path.write_text("// 改过", encoding="utf-8")
        assert cam.sound_key() == sound, f"没过：改 {rel} 也要重混一遍声音"
    for path in (
        voice / "p0-01.mp3",
        video / "src/timing.json",
        video / "src/components/NarrationAudio.tsx",
        video / "src/look/Film.tsx",
    ):
        path.write_bytes(path.read_bytes() + b"\n")
        assert cam.sound_key() != sound, path
        sound = cam.sound_key()


@real
def test_quick_film_settings_do_not_void_the_approval(episode, capsys):
    """看过草渲、点了头，再调快片的灯数或者换角上那句话：终渲照放，不用再请人点一次头。
    点头时记的账里已经有这两份文件的也一样。正片的灯光代码动了，照旧拦。"""
    import approvals

    video, _ = episode
    root, look = video.parent, video / "src/look"
    (root / "out").mkdir()
    (root / "out/draft.mp4").write_bytes(b"draft")
    assert approvals.render_draft(root, "zh", lambda: 0) == 0
    approvals.approve_draft(root, "zh", "可以，出终版")
    (look / "quick.json").write_text('{"lamps": 12, "res": 0.25}', encoding="utf-8")
    (look / "quick.tsx").write_text("// 换了句话\n", encoding="utf-8")
    ok = approvals.require_draft(root, "zh", "edge") == 0
    assert ok, f"没过：只动了快片，点过的头就作废了\n{capsys.readouterr().out}"
    rec = approvals.load(root, "zh")
    rec["draft"]["files"] |= {"video/src/look/quick.json": "旧", "video/src/look/quick.tsx": "旧"}  # fmt: skip
    approvals._save(root, "zh", rec)
    assert approvals.require_draft(root, "zh", "edge") == 0
    (look / "studio.ts").write_text("// 换了灯\n", encoding="utf-8")
    assert approvals.require_draft(root, "zh", "edge") == 1
    told = capsys.readouterr().out
    assert "look/studio.ts" in told and "look/quick" not in told
    for junk in ("[]", "null", "{"):  # 草渲旁边那份来源记录坏了：拦下来说清楚，不是崩掉
        approvals.draft_stamp(root, "zh").write_text(junk, encoding="utf-8")
        with pytest.raises(approvals.Refused, match="认不出|比来源旧"):
            approvals.approve_draft(root, "zh", "行")


@real
def test_only_the_quick_film_carries_the_mark(episode):
    """角上那句话只在 quick 打开时画，正片上没有；快片每一帧都有，中英都写了。"""
    look = episode[0] / "src/look"
    main = (episode[0] / "src/Main.tsx").read_text(encoding="utf-8")
    assert main.count("<QuickMark") == 1
    assert "{quick ? <QuickMark /> : null}" in main and "quick = false" in main
    mark = (look / "quick.tsx").read_text(encoding="utf-8")
    assert "useCurrentFrame" not in mark and "{quick.mark[useLang()]}" in mark
    words = json.loads((look / "quick.json").read_text(encoding="utf-8"))["mark"]
    assert "快片" in words["zh"] and "Quick look" in words["en"]


@real
def test_qa_measures_the_quick_film_at_its_own_size(episode):
    """拿快片跑体检，按它自己的尺寸折算；草渲、终渲照旧。"""
    import pipeline

    video, _ = episode
    cfg = {"render": {"draft_scale": 1.0}}
    (video / "src/look/quick.json").write_text('{"lamps": 8, "res": 0.4}')
    size = lambda name: pipeline.qa_scale(video.parent, cfg, f"out/{name}")  # noqa: E731
    got = [size("quick.mp4"), size("quick.en.mp4")]
    assert got == [0.4, 0.4], "没过：快片还按全尺寸体检"
    assert [size("draft.mp4"), size("final.mp4")] == [1.0, None]


@pytest.mark.parametrize(
    "text",
    [
        '{"lamps": 8, "res": 0.5,}',
        '{"lamps": 8}',
        '{"lamps": 8, "res": 0}',
        '{"lamps": "8", "res": 0.5}',
        "[]",
        "",
    ],
)
def test_broken_quick_settings_name_the_file(quick, text):
    """quick.json 手写坏了：点名是哪个文件，什么都不渲。"""
    root, ran, go = quick
    (root / "video/src/look/quick.json").write_text(text, encoding="utf-8")
    try:
        go("zh")
        why = "没有报错"
    except SystemExit as e:
        why = str(e.code)
    except Exception as e:  # noqa: BLE001 - 旧代码直接抛 JSON、KeyError，不说是哪个文件
        why = repr(e)
    assert "look/quick.json 写坏了" in why, f"没过：{why}"
    assert ran == []
