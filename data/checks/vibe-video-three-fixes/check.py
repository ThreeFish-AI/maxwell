"""验收：vibe-video 三样小毛病。在它的工作目录里跑，约一分钟半，第一次要下载依赖。
1 视频骨架补上安全地板，新建的集装得上、类型对、打得了包；2 mp3 坏了说得出是哪一句；3 提速脚本六处行为改坏了测试会红。"""
import concurrent.futures as cf, hashlib, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time

T = pathlib.Path.cwd(); HERE = pathlib.Path(__file__).resolve().parent; bad = []
OSV = HERE.parents[2] / "skills/action/scripts/osv_left.py"
SKEL = T / "assets/video-skeleton/video"
UV = ["uv", "run", "--no-project"]
DEPS = [x for p in ("pytest", "pytest-xdist", "numpy", "pillow", "mutagen", "soundfile") for x in ("--with", p)]
DIG = "0123456789abcdef" * 2 + "01234567"


def ok(cond, what, detail=""):
    print(("通过  " if cond else "不通过  ") + what + ("" if cond or not detail else "\n        " + detail.strip().replace("\n", "\n        ")), flush=True)
    if not cond: bad.append(what)


def run(*cmd, cwd=None, timeout=600, **env):
    e = {k: v for k, v in os.environ.items() if not k.startswith("VIBE_VIDEO_")} | {k: str(v) for k, v in env.items()}
    try: p = subprocess.run([str(c) for c in cmd], cwd=cwd, env=e, capture_output=True, text=True, timeout=timeout); return p.returncode, p.stdout + p.stderr
    except subprocess.TimeoutExpired: return 124, f"超过 {timeout} 秒"


def skeleton(root):
    """新建一集，照骨架的锁文件原样装，查类型、打包。回这一集的 video 目录，后面借它自带的 ffmpeg。"""
    ws = root / "ws"
    for cmd in ([*UV, T / "scripts/scaffold.py", "--init-workspace", ws], [*UV, T / "scripts/scaffold.py", "ep1", "--title", "测试集"]):
        code, out = run(*cmd, cwd=ws if ws.exists() else root)
        if code: raise SystemExit("环境问题，脚手架没跑通：" + out[-400:])
    v = ws / "episodes/ep1/video"
    return v, run("pnpm", "install", "--frozen-lockfile", "--prefer-offline", cwd=v)


def mp3(frames):
    """手写的 MPEG-2 Layer III 静音：64 kbps、22.05 kHz、单声道，每帧 208 字节。"""
    return (b"\xff\xf3\x80\xc0" + b"\0" * 204) * frames


def tempo_case(root, name, broken, check):
    """三句话的一集，速率 1.25。broken 是坏掉的那份：audio 是集里的，raw 是素材库里的，空是都好。"""
    p, store = root / name / "ep1", root / name / "store"; audio = p / "video/public/audio"; (p / "video/src").mkdir(parents=True); audio.mkdir(parents=True); (store / "ep1").mkdir(parents=True)
    (p / "video/src/timing.json").write_text(json.dumps({"fps": 30, "narrationTempo": 1.25})); items = []
    for i, sid in enumerate(("p0-01", "p0-02", "p0-03")):
        hit = i == 1; raw = store / "ep1" / f"{sid}.{DIG[:12]}.mp3"
        raw.write_bytes(b"not an mp3 " * 40 if hit and broken == "raw" else mp3(100)); raw.with_suffix(".sha").write_text(DIG)
        (audio / f"{sid}.mp3").write_bytes(b"not an mp3 " * 40 if hit and broken == "audio" else mp3(80)); (audio / f"{sid}.sha").write_text(DIG)
        if check: (audio / f"{sid}.tempo").write_text(f"1.25:{DIG[:12]}")
        items.append({"id": sid, "scene": "P0", "text": "句。", "durationSec": 2.08})
    (audio / "manifest.json").write_text(json.dumps(items, ensure_ascii=False))
    fake = root / name / "ffmpeg"; fake.write_text('#!/bin/bash\nwhile [ $# -gt 1 ]; do [ "$1" = -i ] && src=$2; shift; done\ncp "$src" "$1"\n'); fake.chmod(0o755)
    snap = lambda: {f.name: hashlib.md5(f.read_bytes()).hexdigest() for f in audio.iterdir()}
    before = snap(); code, out = run(*UV, "--with", "mutagen", T / "scripts/tempo_audio.py", "--project", p, *(["--check"] if check else ["--ffmpeg", fake]), VIBE_VIDEO_TTS_STORE=store)
    return code, out, snap() == before


def broken(root):
    code, out, _ = tempo_case(root, "good", "", True)
    if code: raise SystemExit("验收脚本自己的样本不对，三句都好时也没过：" + out[-400:])
    for name, which, check, word, what in (("a", "audio", True, "p0-02.mp3", "--check 时集里那句坏了"), ("b", "raw", True, "p0-02", "--check 时素材库里那句坏了"), ("c", "raw", False, "p0-02", "提速时素材库里那句坏了")):
        code, out, same = tempo_case(root, name, which, check); err = [l for l in out.splitlines() if l.startswith("ERROR")]
        ok(code == 1 and "Traceback" not in out and any(word in l for l in err) and same, f"{what}：报一行 ERROR 点名是哪个文件，什么都没动", f"退出码 {code}，文件{'没动' if same else '动过了'}\n{out[-500:]}")


BREAK = {
    "换速率后重算": (r'and mark\.read_text\(encoding="utf-8"\) == want', 'and mark.read_text(encoding="utf-8").split(":")[-1] == want.split(":")[-1]'),
    "重算用的是原始素材": (r"stretch_fn\(raw, tmp, rate, ffmpeg\)", "stretch_fn(mp3 if mp3.is_file() else raw, tmp, rate, ffmpeg)"),
    "缺标记时 --check 报错": (r"if got != want:", "if got is not None and got != want:"),
    "manifest 其余字段保留": (r"json\.dumps\(items, ensure_ascii=False, indent=1\)", 'json.dumps([{"id": i["id"], "durationSec": i["durationSec"]} for i in items], ensure_ascii=False, indent=1)'),
    "不留临时文件": (r"tmp\.unlink\(missing_ok=True\)", "pass"),
    "路径越界拦截": (r"if p\.parent != audio_dir\.resolve\(\):", "if False:"),
    "真 ffmpeg 变速不变调": (r'f"atempo=\{rate:g\}"', 'f"asetrate={22050 * rate:g},aresample=22050"'),
}


def behaviours(root, ff):
    """每处改坏一份副本，只跑提速那个测试文件，应该红。"""
    def one(name):
        d = root / ("m-" + hashlib.md5(name.encode()).hexdigest()[:6]); shutil.copytree(T, d, ignore=shutil.ignore_patterns(".git", ".claude", "node_modules", ".venv", "__pycache__"))
        if name != "没改坏":
            f = d / "scripts/tempo_audio.py"; text, n = re.subn(BREAK[name][0], lambda _: BREAK[name][1], f.read_text())
            if n != 1: return name, None, f"要改坏的那一行找到 {n} 处，验收脚本跟代码对不上了，停下来告诉我"
            f.write_text(text)
        return name, *run(*UV, *DEPS, "python", "-m", "pytest", "tests/test_tempo_audio.py", "-rs", "-p", "no:cacheprovider", cwd=d, VIBE_VIDEO_FFMPEG=ff, PATH=f"{ff.parent}:{os.environ['PATH']}")
    with cf.ThreadPoolExecutor(4) as ex: got = {n: (c, o) for n, c, o in ex.map(one, ["没改坏", *BREAK])}
    code, out = got.pop("没改坏"); last = next((l for l in reversed(out.splitlines()) if "passed" in l or "failed" in l), out[-200:])
    ok(code == 0 and "SKIPPED" not in out and "passed" in last, "提速脚本的测试全过，给了 ffmpeg 就一条不跳过", last)
    for n, (code, out) in got.items(): ok(code == 1 and re.search(r"\d+ failed", out), f"改坏会红：{n}", "改坏之后测试照样全过，没人盯着这处" if code == 0 else out[-300:])


if __name__ == "__main__":
    t = time.time(); root = pathlib.Path(tempfile.mkdtemp(prefix="vv-three-", dir="/private/tmp"))
    try:
        with cf.ThreadPoolExecutor(3) as ex:
            suite = ex.submit(run, *UV, *DEPS, "python", "-m", "pytest", "tests", "-n", "4", cwd=T); osv = ex.submit(run, sys.executable, "-I", OSV, "high", cwd=T); v, (code, out) = skeleton(root)
            ok((SKEL / "pnpm-workspace.yaml").read_bytes() == (HERE / "pnpm-workspace.yaml").read_bytes(), "骨架的 pnpm-workspace.yaml 跟标准文本逐字节一致")
            ok(code == 0, "新建一集，照骨架的锁文件原样装得上", out[-600:])
            with cf.ThreadPoolExecutor(2) as px: tsc, pack = (px.submit(run, *c, cwd=v) for c in (["./node_modules/.bin/tsc", "--noEmit"], ["./node_modules/.bin/remotion", "bundle", "--log=error"]))
            ok(tsc.result()[0] == 0, "新建的集类型检查通过", tsc.result()[1][-500:]); ok(pack.result()[0] == 0, "新建的集打得了包", pack.result()[1][-500:])
            code, out = osv.result(); ok(code == 0, "两套骨架的锁文件里没有高危以上的漏洞", "\n".join(out.splitlines()[-9:]))
            ff = root / "bin/ffmpeg"; ff.parent.mkdir(); ff.write_text(f'#!/bin/bash\nexec "{v}/node_modules/.bin/remotion" ffmpeg "$@"\n'); ff.chmod(0o755)
            broken(root); behaviours(root, ff); code, out = suite.result()
        ok(code == 0, "仓库自己的测试全过", out[-900:]); print("        " + next((x for x in reversed(out.splitlines()) if "passed" in x or "failed" in x), ""))
    finally: shutil.rmtree(root, ignore_errors=True)
    print(f"{'不通过：' + '；'.join(bad) if bad else '全部通过'}（{time.time() - t:.0f} 秒）"); sys.exit(bool(bad))
