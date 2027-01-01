"""系列自带画风（series_look.py）接进了哪几处：建集、骨架门、check、英文预检、抽帧体检。

「清单 N」对着 2026-12-31 定的验收清单。画风本身（锁单、扫代码、图标、手册）的测试在工作区
series-assets/<系列>/tests/。这里用一份临时摆的小画风，装在哪都能跑；标了 real 的要旁边有内容工作区。
退回还没有这一支的旧代码上，每条都得报没过，所以 series_look 在用例里才引。
"""

from __future__ import annotations

import importlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from helpers import vibe_video_stripped_env

SKILL = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL / "scripts"
TEMPLATES = {
    "remotion": SKILL / "assets" / "video-skeleton",
    "hyperframes": SKILL / "assets" / "hyperframes-skeleton",
}
SERIES = "claude-code-viral"
#: 真的内容工作区：环境变量指过来的，或者跟本技能同在一个仓库里的那份。
_ENV = os.environ.get("VIBE_VIDEO_TEST_WORKSPACE")
_NEAR = [p / "data/videos/source" for p in SKILL.parents]
WS = Path(_ENV) if _ENV else next((p for p in _NEAR if (p / "episodes").is_dir()), None)
real = pytest.mark.skipif(WS is None, reason="旁边没有内容工作区（data/videos/source）")

#: 小画风的 look.py：sync 盖共用件、写锁单，check 比一遍字节。真的那份在工作区，另有测试。
LOOK_PY = """
import json, pathlib, shutil, sys
home = pathlib.Path(__file__).resolve().parent
skel = home / "skeleton"
ep = home.parents[1] / "episodes" / home.name / pathlib.Path(sys.argv[2]).name
files = [p.relative_to(skel).as_posix() for p in sorted(skel.rglob("*")) if p.is_file()]
if sys.argv[1] == "sync":
    for rel in files:
        (ep / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(skel / rel, ep / rel)
    (ep / "look.lock.json").write_text(json.dumps({"files": dict.fromkeys(files, "")}))
    print(f"{ep.name} 换了 {len(files)} 个文件")
else:
    bad = [rel for rel in files if (ep / rel).read_bytes() != (skel / rel).read_bytes()]
    sys.exit("走样了：" + "、".join(bad) if bad else 0)
"""
LOOK = {
    "ground": "#bcd1ca",
    "color": {"ink": "#141413", "mute": "#5e5d59"},
    "on": {"ink": ["ground"]},
    "contrast": {"text": 4.5},
}
#: 小画风盖掉的共用件：两个受骨架门管的，一个它自己的。
SHARED = {
    "video/remotion.config.ts": "// 画风自己的渲染参数\n",
    "video/src/Main.tsx": "// 画风自己的总装\n",
    "video/src/look/look.json": json.dumps(LOOK),
}


def mod(name: str):
    try:
        return importlib.import_module(name)
    except ImportError as e:
        pytest.fail(f"没过：这里还没有系列画风这一支（{e}）")


def workspace(root: Path, *styled: str) -> Path:
    """→ 一个空工作区；styled 里的系列各带一份小画风。"""
    (root / "episodes").mkdir(parents=True)
    (root / ".vibe-video-root").touch()
    (root / "series.json").write_text('{"seriesList": []}', encoding="utf-8")
    for series in styled:
        home = root / "series-assets" / series
        for rel, text in SHARED.items():
            (home / "skeleton" / rel).parent.mkdir(parents=True, exist_ok=True)
            (home / "skeleton" / rel).write_text(text, encoding="utf-8")
        (home / "look.py").write_text(LOOK_PY, encoding="utf-8")
    return root


def run(script: Path | str, *args: str, ws: Path) -> subprocess.CompletedProcess:
    cmd = [sys.executable, str(SCRIPTS / script), *args]
    env = vibe_video_stripped_env()
    return subprocess.run(cmd, cwd=ws, env=env, capture_output=True, text=True)


def scaffold(ws: Path, slug: str, *args: str) -> subprocess.CompletedProcess:
    return run("scaffold.py", slug, "--title", "标题", *args, ws=ws)


def tree(root: Path) -> dict[str, bytes]:
    return {
        p.relative_to(root).as_posix(): p.read_bytes()
        for p in root.rglob("*")
        if p.is_file()
    }


def from_template(engine: str, slug: str) -> dict[str, bytes]:
    """不认画风的脚手架该建出什么：模板原样拷，.tmpl 填空。照旧代码的做法另算一遍，不问 scaffold。"""
    fill = {"SLUG": slug, "TITLE": "标题", "REF": "me-bright", "STYLE": "story"}
    fill["REF_SHA1"] = "TODOTODOTODO"
    out = {}
    for rel, data in tree(TEMPLATES[engine]).items():
        if Path(rel).name == "skeleton.toml" or "-EXAMPLE." in rel:
            continue
        if rel.endswith(".tmpl"):
            text = data.decode("utf-8")
            for key, value in fill.items():
                text = text.replace("{{" + key + "}}", value)
            rel, data = rel.removesuffix(".tmpl"), text.encode("utf-8")
        out[rel] = data
    return out


def register(ws: Path, **series: list[str]) -> None:
    """登记集；series 的键是系列目录名，"" 写成 flat（直接在 episodes/ 下）。"""
    rows = []
    for sid, slugs in series.items():
        home = "episodes" if sid == "flat" else f"episodes/{sid}"
        eps = [
            {"episode": i, "slug": s, "path": f"{home}/{s}", "title": s}
            for i, s in enumerate(slugs, 1)
        ]
        rows.append({"id": sid, "title": sid, "rule": "", "episodes": eps})
    (ws / "series.json").write_text(json.dumps({"seriesList": rows}), encoding="utf-8")


# ── 建集 ──────────────────────────────────────────────────────────────


def test_series_flag_builds_and_dresses(tmp_path):
    """清单 1：带 --series 建在系列目录下，共用件盖好、锁单写好，别的文件还是通用模板那份。"""
    ws = workspace(tmp_path, "demo")
    r = scaffold(ws, "s02-x", "--series", "demo")
    assert r.returncode == 0, r.stdout + r.stderr
    ep = ws / "episodes/demo/s02-x"
    lock = json.loads((ep / "look.lock.json").read_text(encoding="utf-8"))
    assert set(lock["files"]) == set(SHARED)
    want = from_template("remotion", "s02-x")
    want |= {rel: text.encode("utf-8") for rel, text in SHARED.items()}
    got = tree(ep)
    del got["look.lock.json"]
    assert got == want
    assert str(ws / "series-assets/demo/README.md") in r.stdout, "先读手册"
    assert '"path": "episodes/demo/s02-x"' in r.stdout, "登记时要写 path"


@real
def test_real_series_passes_its_own_check(tmp_path):
    """清单 1：真的那套画风，建完就过它自己的 look.py check，锁单跟共用那份对得上。"""
    home = WS / "series-assets" / SERIES
    assert (home / "look.py").is_file(), f"没过：{home} 里还没有共用的画风"
    ws = workspace(tmp_path)
    skip = shutil.ignore_patterns("tests", "node_modules", "__pycache__")
    shutil.copytree(home, ws / "series-assets" / SERIES, ignore=skip)
    r = scaffold(ws, "s02-tool-use", "--series", SERIES)
    assert r.returncode == 0, r.stdout + r.stderr
    look = ws / "series-assets" / SERIES / "look.py"
    r = subprocess.run([sys.executable, look, "check"], capture_output=True, text=True)
    assert r.returncode == 0 and "1 集，都对" in r.stdout, r.stdout + r.stderr
    ep = ws / "episodes" / SERIES / "s02-tool-use"
    lock = json.loads((ep / "look.lock.json").read_text(encoding="utf-8"))
    skel = home / "skeleton"
    same = {rel for rel in lock["files"] if rel != "video/package.json"}
    assert len(same) > 10
    assert all((ep / rel).read_bytes() == (skel / rel).read_bytes() for rel in same)


def test_series_can_bring_its_own_readme(tmp_path):
    """系列给了 README 模板，新集的 README 照它写，别的文件不受影响。"""
    ws = workspace(tmp_path, "demo")
    (ws / "series-assets/demo/episode-README.md.tmpl").write_text(
        "# {{TITLE}}\nP=$W/episodes/demo/{{SLUG}}\n", encoding="utf-8"
    )
    r = scaffold(ws, "s02-x", "--series", "demo")
    assert r.returncode == 0, r.stdout + r.stderr
    got = tree(ws / "episodes/demo/s02-x")
    del got["look.lock.json"]
    want = from_template("remotion", "s02-x")
    want |= {rel: text.encode("utf-8") for rel, text in SHARED.items()}
    assert got == {**want, "README.md": "# 标题\nP=$W/episodes/demo/s02-x\n".encode()}


# ── 成片旁边不放字幕文件 ──────────────────────────────────────────────


def film(ws: Path, ep: str) -> Path:
    """→ 集的工程根，out/ 里有一版成片，也有导出过的字幕。"""
    out = ws / "episodes" / ep / "out"
    out.mkdir(parents=True, exist_ok=True)
    for name in ("captions.srt", "captions.vtt", "final.mp4"):
        (out / name).write_bytes(name.encode())
    return out.parent


def archived(ws: Path) -> list[str]:
    return sorted(p.name for p in (ws / "done").rglob("*") if p.is_file())


@pytest.fixture()
def quiet(tmp_path) -> Path:
    """→ 工作区：demo 说了不要字幕文件，loud 没说；各一集，都套了画风，都有成片。"""
    ws = workspace(tmp_path, "demo", "loud")
    (ws / "series-assets/demo/series.toml").write_text("captions = false\n")
    for series in ("demo", "loud"):
        r = scaffold(ws, "ep", "--series", series)
        assert r.returncode == 0, r.stdout + r.stderr
        film(ws, f"{series}/ep")
    register(ws, demo=["ep"], loud=["ep"])
    return ws


@pytest.mark.parametrize("dry", [(), ("--dry-run",)], ids=["real", "dry"])
def test_deliver_ships_the_film_alone(quiet, dry):
    """out/ 里有字幕也不带、不补、不提醒；同一版再跑一次、换一版再跑，都一样。"""
    args = ("--project", "episodes/demo/ep", "--root", "done", *dry)
    for version in (1, 1, 2):
        (quiet / "episodes/demo/ep/out/final.mp4").write_bytes(b"v%d" % version)
        r = run("deliver.py", *args, ws=quiet)
        assert r.returncode == 0, r.stdout + r.stderr
        assert "字幕" not in r.stdout and "captions" not in r.stdout, r.stdout
    assert archived(quiet) == ([] if dry else ["ep v1.mp4", "ep v2.mp4"])


def test_other_series_still_get_captions(quiet):
    """没说不要的系列，还有没套画风的集，照旧带字幕。"""
    run("deliver.py", "--project", "episodes/loud/ep", "--root", "done", ws=quiet)
    assert archived(quiet) == ["ep v1.mp4", "ep v1.srt", "ep v1.vtt"]
    film(quiet, "demo/bare")  # 在 demo 下面，没有锁单
    register(quiet, demo=["bare"])
    run("deliver.py", "--project", "episodes/demo/bare", "--root", "done", ws=quiet)
    assert "bare v1.srt" in archived(quiet)


@pytest.mark.parametrize("series, runs", [("demo", False), ("loud", True)])
def test_all_skips_captions(quiet, monkeypatch, series, runs):
    """pipeline.py all：不要字幕文件的系列跳过 captions，别的系列照跑，其余几步都在。"""
    pipeline = mod("pipeline")
    monkeypatch.setenv("VIBE_VIDEO_WORKSPACE", str(quiet))
    did = []
    for step in ("build", "check", "tts", "captions", "render"):
        monkeypatch.setattr(
            pipeline, f"cmd_{step}", lambda *a, _s=step, **k: did.append(_s) or 0
        )
    assert pipeline.cmd_all(quiet / f"episodes/{series}/ep", {}, ["zh"]) == 0
    want = ["build", "check", "tts", "captions", "render"]
    assert did == [s for s in want if runs or s != "captions"]


@pytest.mark.parametrize("text", ["captions = ", 'captions = "no"'])
def test_broken_series_settings_stop_the_delivery(quiet, text):
    """开关写坏了就停下说清楚，不猜，也不先把成片放过去。"""
    (quiet / "series-assets/demo/series.toml").write_text(text)
    args = ("--project", "episodes/demo/ep", "--root", "done")
    r = run("deliver.py", *args, ws=quiet)
    assert r.returncode != 0 and "series.toml" in r.stderr, r.stdout + r.stderr
    assert "Traceback" not in r.stderr and archived(quiet) == []


@real
def test_real_series_ships_the_film_alone(tmp_path):
    """真的那个系列：新集的 README 一个字不提字幕文件，路径照着就能用，交付只有成片。"""
    ws = workspace(tmp_path)
    skip = shutil.ignore_patterns("tests", "node_modules", "__pycache__")
    home = WS / "series-assets" / SERIES
    shutil.copytree(home, ws / "series-assets" / SERIES, ignore=skip)
    r = scaffold(ws, "s02-tool-use", "--series", SERIES)
    assert r.returncode == 0, r.stdout + r.stderr
    readme = (film(ws, f"{SERIES}/s02-tool-use") / "README.md").read_text("utf-8")
    assert not re.search(r"字幕|srt|vtt|caption", readme, re.I)
    home_of = re.search(r"^P=\$W/(\S+)$", readme, re.M)[1]
    assert (ws / home_of / "pipeline.toml").is_file()
    register(ws, **{SERIES: ["s02-tool-use"]})
    r = run("deliver.py", "--project", home_of, "--root", "done", ws=ws)
    assert r.returncode == 0, r.stdout + r.stderr
    assert archived(ws) == ["s02-tool-use v1.mp4"]


@pytest.mark.parametrize("engine", TEMPLATES)
def test_without_series_nothing_changes_but_one_line(tmp_path, engine):
    """清单 1：不带 --series，建出来的逐字节是模板那份；有自带画风的系列时，只在末尾多一行点名。"""
    plain, styled = (
        workspace(tmp_path / "a"),
        workspace(tmp_path / "b", "demo", "other"),
    )
    said = {}
    for ws in (plain, styled):
        r = scaffold(ws, "ep", "--engine", engine)
        assert r.returncode == 0, r.stdout + r.stderr
        assert tree(ws / "episodes/ep") == from_template(engine, "ep")
        said[ws] = r.stdout.replace(str(ws), "工作区").splitlines()
    assert said[styled][:-1] == said[plain]
    assert "demo、other" in said[styled][-1] and "--series" in said[styled][-1]


def test_series_without_its_own_look(tmp_path):
    """指到的系列没有画风：照通用骨架建在系列目录下，说一声，免得名字打错了看不出来。"""
    ws = workspace(tmp_path, "demo")
    r = scaffold(ws, "ep", "--series", "dmeo")
    assert r.returncode == 0, r.stdout + r.stderr
    assert tree(ws / "episodes/dmeo/ep") == from_template("remotion", "ep")
    assert "dmeo 没有自己的画风" in r.stdout and "自带画风的系列：demo" in r.stdout


@pytest.mark.parametrize(
    "args, why",
    [
        (("--series", "../demo"), "--series 须为非空单段目录名"),
        (("--series", ""), "--series 须为非空单段目录名"),
        (("--series", ".."), "--series 须为非空单段目录名"),
        (("--series", "demo", "--engine", "hyperframes"), "demo 自带画风，套不到"),
    ],
    ids=["slash", "empty", "dots", "engine"],
)
def test_refuses_before_writing_anything(tmp_path, args, why):
    ws = workspace(tmp_path, "demo")
    r = scaffold(ws, "ep", *args)
    assert r.returncode != 0 and why in r.stderr, r.stdout + r.stderr
    assert not any((ws / "episodes").iterdir())


def test_force_does_not_undress_an_episode(tmp_path):
    """--force 会拿通用模板盖回去，套过画风的集不许这么重建。"""
    ws = workspace(tmp_path, "demo")
    assert scaffold(ws, "ep", "--series", "demo").returncode == 0, "没过：建不出来"
    before = tree(ws / "episodes/demo/ep")
    r = scaffold(ws, "ep", "--series", "demo", "--force")
    assert r.returncode != 0 and "已经套过画风" in r.stderr, r.stdout + r.stderr
    assert tree(ws / "episodes/demo/ep") == before


def test_failed_sync_is_not_reported_as_done(tmp_path):
    """画风没套上就退非零，不接着打「接下来」那张清单。"""
    ws = workspace(tmp_path, "demo")
    (ws / "series-assets/demo/look.py").write_text("raise SystemExit('缺字体')\n")
    r = scaffold(ws, "ep", "--series", "demo")
    assert r.returncode == 1 and "画风没套上" in r.stdout, r.stdout + r.stderr
    assert "缺字体" in r.stderr and "接下来" not in r.stdout


# ── 骨架门、check、英文预检 ───────────────────────────────────────────


@pytest.fixture()
def mixed(tmp_path) -> Path:
    """→ 工作区：一集通用骨架的 plain，一集套了画风的 demo/ep。建不出来的话留给用例去报。"""
    ws = workspace(tmp_path, "demo")
    scaffold(ws, "plain")
    scaffold(ws, "ep", "--series", "demo")
    register(ws, flat=["plain"], demo=["ep"])
    return ws


def test_skeleton_gate_leaves_shared_files_to_the_look(mixed):
    """锁单里列的不跟通用模板比，没列的照查；没套画风的集一点没松。"""
    r = run("verify_skeleton.py", "--strict", ws=mixed)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "ep 有 2 个文件归系列画风管" in r.stdout
    for rel in (
        "episodes/demo/ep/video/src/types.ts",
        "episodes/plain/video/src/Main.tsx",
    ):
        with (mixed / rel).open("a", encoding="utf-8") as f:
            f.write("// 改过\n")
    r = run("verify_skeleton.py", "--strict", ws=mixed)
    assert r.returncode == 1
    red = [x for x in r.stdout.splitlines() if re.match(r" +(DRIFT|STALE)", x)]
    assert len(red) == 2 and "Main.tsx" in red[0] and "types.ts" in red[1], r.stdout


def test_skeleton_gate_reads_the_lock_not_the_place(mixed):
    """认锁单，不认目录：锁单没了，盖过的文件就又归通用骨架门管。"""
    lock = mixed / "episodes/demo/ep/look.lock.json"
    assert lock.is_file(), "没过：建集没写锁单"
    lock.unlink()
    r = run("verify_skeleton.py", "--strict", ws=mixed)
    assert r.returncode == 1 and "video/remotion.config.ts" in r.stdout


def test_check_also_runs_the_look(mixed, monkeypatch):
    """pipeline.py check 套了画风的集多跑一步 look.py check，前面没过就不往下；别的集命令跟原来一样。"""
    pipeline = mod("pipeline")
    monkeypatch.setenv("VIBE_VIDEO_WORKSPACE", str(mixed))

    def steps(root: Path, broken: str = "没有这个脚本") -> tuple[int, list[str]]:
        """→ 退出码，和依次跑了哪些命令（工程根写成 $P）；broken 是假装没过的那一步。"""
        seen: list[str] = []

        def fake(cmd: list[str], *_a, **_k) -> int:
            seen.append(" ".join(cmd).replace(str(root), "$P"))
            return int(broken in seen[-1])

        monkeypatch.setattr(pipeline, "run", fake)
        return pipeline.cmd_check(root, {}), seen

    rc, old = steps(mixed / "episodes/plain")
    assert rc == 0 and not any("look.py" in x for x in old)
    look = f"{sys.executable} {mixed / 'series-assets/demo/look.py'} check $P"
    assert steps(mixed / "episodes/demo/ep") == (0, [*old, look])
    assert steps(mixed / "episodes/demo/ep", "check_archify_coverage") == (1, old)


def test_look_check_really_goes_red(mixed):
    """接到的是真命令：共用件动一个字节，那条命令退非零、点名文件。"""
    root = mixed / "episodes/demo/ep"
    looker = mixed / "series-assets/demo/look.py"
    cmd = [sys.executable, str(looker), "check", str(root)]
    assert (root / "look.lock.json").is_file(), "没过：建集没写锁单"
    assert subprocess.run(cmd, capture_output=True).returncode == 0
    (root / "video/src/Main.tsx").write_text("x", encoding="utf-8")
    r = subprocess.run(cmd, capture_output=True, text=True)
    assert r.returncode == 1 and "video/src/Main.tsx" in r.stderr


def test_english_preflight_skips_shared_files(mixed, monkeypatch, capsys):
    """渲英文前的骨架预检：共用件归 look.py 查，其余照拿模板比。"""
    pipeline = mod("pipeline")
    monkeypatch.setenv("VIBE_VIDEO_WORKSPACE", str(mixed))
    root = mixed / "episodes/demo/ep"
    assert (root / "look.lock.json").is_file(), "没过：建集没写锁单"
    rows = json.dumps([{"id": "p0-01"}])
    for path in (
        pipeline.langs.manifest(root, "en"),
        pipeline.langs.narration_json(root, "en"),
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(rows, encoding="utf-8")
    assert pipeline.check_skeleton_for_lang(root, "en") == 0, capsys.readouterr().out
    (root / "video/src/Root.tsx").write_text("旧的", encoding="utf-8")
    assert pipeline.check_skeleton_for_lang(root, "en") == 1
    out = capsys.readouterr().out
    assert "video/src/Root.tsx 指纹" in out and "Main.tsx 指纹" not in out


# ── 抽帧体检 ──────────────────────────────────────────────────────────

GROUND = (188, 209, 202)
INK = (20, 20, 19)
IDS = [f"p1-{n:02d}" for n in range(1, 4)]
TIMES = {**{s: (i * 5.0, 5.0) for i, s in enumerate(IDS)}, "p2-01": (15.0, 5.0)}


def desk(out: Path, sid: str, thing=INK, text=INK, at: int = 350) -> None:
    """画半尺寸的一帧：绿桌面，中间一样东西挨到字幕带上沿，字幕带里一行深色的字；None 就是没有。"""
    img = np.full((540, 960, 3), GROUND, np.uint8)
    if thing:
        img[150:460, at : at + 200] = thing
    if text:
        img[475:495, 300:650:5] = text
    Image.fromarray(img).save(out / f"{sid}.png")


def said(out: Path) -> list[str]:
    qa, msgs = mod("qa_frames"), []
    qa.check_frames(out, IDS, 0.5, False, msgs, timeline=TIMES, look=LOOK)
    return msgs


def test_light_desk_is_clean(tmp_path):
    """浅底深字的正常画面零提醒；亮的东西挨着字幕带也不算侵入。"""
    mod("series_look")
    for i, sid in enumerate(IDS):
        desk(tmp_path, sid, thing=(250, 249, 245), at=150 + i * 200)
    assert said(tmp_path) == []


def test_light_desk_faults(tmp_path):
    """清单 6 的抽帧这一侧：没字幕、整段只有桌面、黑帧，各自点名。"""
    mod("series_look")
    for i, sid in enumerate(IDS):
        desk(tmp_path, sid, text=None if i == 1 else INK, at=150 + i * 200)
    assert said(tmp_path) == ["WARN p1-02: 字幕带内无文字亮度像素（字幕缺失？）"]
    for sid in IDS:
        desk(tmp_path, sid, thing=None)
    assert any(m.startswith("FAIL 纯底色段: p1-01..p1-03") for m in said(tmp_path))
    Image.new("RGB", (960, 540)).save(tmp_path / "p1-01.png")
    assert any(m.startswith("FAIL p1-01: 帧平均亮度") for m in said(tmp_path))


def test_theme_check_reads_the_look(mixed, monkeypatch, capsys):
    """--check-theme 按 look.json 的 on 表逐对算；一对不够就点名退 1。"""
    monkeypatch.setenv("VIBE_VIDEO_WORKSPACE", str(mixed))
    qa, root = mod("qa_frames"), mixed / "episodes/demo/ep"
    look = root / "video/src/look/look.json"
    assert look.is_file(), "没过：建集没盖共用件"
    msgs: list[str] = []
    qa.check_theme(root, msgs)
    assert (
        msgs == [] and "ink #141413 写在 ground #bcd1ca 上" in capsys.readouterr().out
    )
    look.write_text(json.dumps(LOOK | {"on": {"mute": ["ground"]}}), encoding="utf-8")
    qa.check_theme(root, msgs)
    assert len(msgs) == 1 and msgs[0].startswith("FAIL mute #5e5d59 写在 ground")


# ── 别的集一点没变 ────────────────────────────────────────────────────


@real
def test_other_episodes_take_the_old_path(monkeypatch, capsys):
    """清单 7：没锁单的集，三个入口都给空，走的就是原来的代码；骨架门和主题检查把画风这一支关掉再跑，输出逐行一样。"""
    series_look, qa, gate = mod("series_look"), mod("qa_frames"), mod("verify_skeleton")
    book = WS / "series.json"
    assert book.is_file(), f"没过：{book} 不在，不知道有哪些集"
    monkeypatch.setenv("VIBE_VIDEO_WORKSPACE", str(WS))
    monkeypatch.setattr(sys, "argv", ["verify_skeleton.py"])
    eps = {
        e["slug"]: WS / e["path"]
        for s in json.loads(book.read_text(encoding="utf-8"))["seriesList"]
        for e in s["episodes"]
    }
    dressed = {slug for slug, root in eps.items() if series_look.look(root)}
    others = {slug: root for slug, root in eps.items() if slug not in dressed}
    assert len(others) >= 30 and dressed, "两种集都得有，不然等于没比"
    for root in others.values():
        assert not series_look.owned(root) and series_look.checker(root) is None

    def look_at_all() -> tuple[list[str], list[str]]:
        gate.main()
        report = capsys.readouterr().out.splitlines()
        for root in others.values():
            msgs: list[str] = []
            qa.check_theme(root, msgs)
            print(*msgs, sep="\n")
        mine = re.compile("|".join(map(re.escape, dressed)) + "|^>> 未登记漂移")
        return [
            x for x in report if not mine.search(x)
        ], capsys.readouterr().out.splitlines()

    on = look_at_all()
    monkeypatch.setattr(series_look, "owned", lambda root: frozenset())
    monkeypatch.setattr(series_look, "look", lambda root: None)
    assert look_at_all() == on
    assert len(on[0]) > 100 and len(on[1]) > 100
