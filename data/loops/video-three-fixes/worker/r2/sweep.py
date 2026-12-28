"""穷举：两句各取一种坏法（raw 7 种 × 集里 9 种），两种档、同块与不同块、标记在与不在，照报错里的话真做，看能不能修好。
用法：sweep.py <仓库> 第几份/共几份（先打乱，各份不重叠）"""
import collections, contextlib, io, itertools, json, multiprocessing as mp, os, pathlib, re, shutil, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).parent)); from lab import Ep, JUNK, ta, tts
BIN = b"\xff\xfe\x00\x80" * 8
RAW = {"好": None, "乱码": lambda r: r.write_bytes(JUNK), "空": lambda r: r.write_bytes(b""), "缺": lambda r: r.unlink(),
       "邻档缺": lambda r: r.with_suffix(".sha").unlink(), "邻档乱码": lambda r: r.with_suffix(".sha").write_bytes(BIN), "邻档不符": lambda r: r.with_suffix(".sha").write_text("0" * 40)}
def one_x(m):   # 换回 1.0× 的那份，跟 tts 一样先写 mp3 再写 .sha
    sha = m.with_suffix(".sha"); text = sha.read_text(); shutil.copyfile(m.parents[4] / "clean" / m.name, m); sha.write_text(text)
LOC = {"已加速": None, "乱码": lambda m: m.write_bytes(JUNK), "空": lambda m: m.write_bytes(b""), "缺": lambda m: m.unlink(),
       "1.0×无标记": lambda m: (one_x(m), m.with_suffix(".tempo").unlink()), "1.0×旧摘要标记": lambda m: (one_x(m), m.with_suffix(".tempo").write_text("1.25:" + "a" * 12)),
       "1.0×标记写1": lambda m: (one_x(m), m.with_suffix(".tempo").write_text("1:" + m.with_suffix(".sha").read_text()[:12])),
       ".sha缺": lambda m: m.with_suffix(".sha").unlink(), ".sha乱码": lambda m: m.with_suffix(".sha").write_bytes(BIN)}
def follow(e, msg):
    """只做报错里写的：删它点名的、抄它叫抄的。回删掉的 mp3。"""
    gone = set()
    for line in msg.splitlines() if "\n" in msg else [msg]:
        m = re.match(r"(?:坏了|缺了)：(.+?\.(?:mp3|sha))(?=（|。|$)", line); it = pathlib.Path(m[1]) if m else None
        for todo in re.findall(r"删掉([^。，]+)", line):
            if "全部 .tempo" in todo: [t.unlink() for t in e.audio.glob("*.tempo")]; continue
            names = [e.p / "video" / n for n in re.findall(r"public/audio/\S+?\.mp3", todo)] + ([it] if "它" in todo else [])
            assert names, line
            for n in names: n.unlink(); gone.add(n)
        for sha in re.findall(r"把 (public/audio/\S+?\.sha) 抄过去", line): shutil.copyfile(e.p / "video" / sha, it)
    return gone
def case(job):
    seed, style, mode, (a, b), (ra, la), (rb, lb) = job
    with tempfile.TemporaryDirectory(dir="/private/tmp", prefix="vvs-") as d:
        wipe = mode == "标记全删了"; raw_only = mode == "还没加过速"
        shutil.copytree(f"{seed}/{style}{'-raw' if raw_only else ''}", f"{d}/x", symlinks=True); e = Ep.__new__(Ep); e.d = pathlib.Path(d) / "x"; e.style = style; e.p = e.d / "ep"
        e.audio = e.p / "video/public/audio"; e.store = e.d / "store"; e.new = []; e.frames = 120; e.stub(); os.environ["VIBE_VIDEO_TTS_STORE"] = str(e.store)
        raws = {q.name[:5]: q for q in (e.store / "ep").glob("*.mp3")}
        if wipe: [t.unlink() for t in e.audio.glob("*.tempo")]
        for sid, r, l in ((a, ra, la), (b, rb, lb)):
            m = e.audio / f"{sid}.mp3"
            if mode != "加过速" and "标记" in l: return None
            if LOC[l]: LOC[l](m)
            if RAW[r]: RAW[r](raws[sid])
        need = set()   # 非重录不可：库里没有认得出的，集里也没有 1.0× 的
        for sid, r, l in ((a, ra, la), (b, rb, lb)):
            if r != "好" and l.startswith(".sha") or r in ("乱码", "空", "缺") and not (l.startswith("1.0×") or raw_only and l == "已加速"): need.add(sid)
        if style == "story": need = {f"p{s[1]}-0{k}" for s in need for k in (1, 2)}
        rounds = 0; label = f"{style} {mode} {a}:{ra}/{la} {b}:{rb}/{lb}"; first = ""
        try:
            while True:
                with contextlib.redirect_stderr(io.StringIO()): chk = e.check(); msg = e.tempo()
                if isinstance(chk, str) and chk != msg: return label, "check 和提速说的不一样", f"{chk}\n{msg}"
                if not msg: break
                first = first or msg; rounds += 1
                if rounds > 3: return label, "超过三轮", msg
                gone = follow(e, msg)
                if "重跑 tts" in msg or "先跑 tts" in msg:
                    with contextlib.redirect_stderr(io.StringIO()): e.dub()
            left = e.check()
        except Exception as x: return label, f"崩了 {type(x).__name__}: {x}", first
        raw, loc = e.look(); bad = [s for s in raw if raw[s] not in (100, 120) or loc[s] != raw[s] * 4 // 5]
        if left or bad: return label, f"修完不对 {left} {bad}", first
        redone = {s for s in raw if raw[s] == 120}
        return label, f"通过，{rounds} 轮" + ("，多重录了" if redone - need else "") + ("，该重录没重录" if need - redone else ""), first if rounds != 1 or redone != need else ""
def main():
    t = time.time(); part, step = map(int, sys.argv[2].split("/"))
    with tempfile.TemporaryDirectory(dir="/private/tmp", prefix="vvs-") as seed:
        for style in ("neutral", "story"):
            e = Ep(style, pathlib.Path(seed) / style); e.dub(); shutil.copytree(e.audio, e.d / "clean"); shutil.copytree(e.d, f"{e.d}-raw"); assert e.tempo() == "" and e.check() == [], e.check()
        states = list(itertools.product(RAW, LOC))
        jobs = [(seed, style, mode, pos, x, y) for style in ("neutral", "story") for mode in ("加过速", "标记全删了", "还没加过速") for pos in (("p4-01", "p4-02"), ("p4-02", "p5-01")) for x in states for y in states]
        import random; random.Random(7).shuffle(jobs); jobs = jobs[part - 1::step]
        with mp.Pool(8) as pool: got = [r for r in pool.imap_unordered(case, jobs, 50) if r]
    n = collections.Counter(r[1].split("[")[0][:60] for r in got); print(f"{len(got)} 组，{time.time() - t:.0f} 秒")
    for k, v in n.most_common(): print(f"{v:6} {k}")
    seen = collections.Counter()
    for label, res, first in got:
        k = res.split("[")[0][:30]
        if res != "通过，1 轮" and res != "通过，0 轮" and seen[k] < 4: seen[k] += 1; print("--", label, "→", res, "\n    ", first.replace("\n", "\n     ")[:600])
if __name__ == "__main__": main()
