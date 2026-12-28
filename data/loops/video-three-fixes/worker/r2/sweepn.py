"""四句各自随机取一种坏法（raw 7 种 × 集里 9 种），照报错里写的真做，看能不能修好；整集真找不到时只许叫人核对。
用法：sweepn.py <仓库> <组数> <种子>"""
import collections, contextlib, io, os, pathlib, random, re, shutil, sys, tempfile, time, multiprocessing as mp
sys.path.insert(0, str(pathlib.Path(__file__).parent)); from sweep import RAW, LOC, follow, Ep, ta
IDS = ("p4-01", "p4-02", "p5-01", "p5-02")
def case(job):
    seed, style, mode, pick = job
    with tempfile.TemporaryDirectory(dir="/private/tmp", prefix="vvs-") as d:
        raw_only = mode == "还没加过速"
        shutil.copytree(f"{seed}/{style}{'-raw' if raw_only else ''}", f"{d}/x", symlinks=True); e = Ep.__new__(Ep); e.d = pathlib.Path(d) / "x"; e.style = style; e.p = e.d / "ep"
        e.audio = e.p / "video/public/audio"; e.store = e.d / "store"; e.new = []; e.frames = 120; e.stub(); os.environ["VIBE_VIDEO_TTS_STORE"] = str(e.store)
        raws = {q.name[:5]: q for q in (e.store / "ep").glob("*.mp3")}
        if mode == "标记全删了": [t.unlink() for t in e.audio.glob("*.tempo")]
        label = f"{style} {mode} " + " ".join(f"{s}:{r}/{l}" for s, (r, l) in zip(IDS, pick)); need = set()
        for sid, (r, l) in zip(IDS, pick):
            if mode != "加过速" and "标记" in l: l = "已加速"
            if LOC[l]: LOC[l](e.audio / f"{sid}.mp3")
            if RAW[r]: RAW[r](raws[sid])
            if r != "好" and l.startswith(".sha") or r in ("乱码", "空", "缺") and not (l.startswith("1.0×") or raw_only and l == "已加速"): need.add(sid)
        if style == "story": need = {f"p{s[1]}-0{k}" for s in need for k in (1, 2)}
        rounds = 0; first = ""
        try:
            while True:
                with contextlib.redirect_stderr(io.StringIO()): chk = e.check(); msg = e.tempo()
                if isinstance(chk, str) and chk != msg: return label, "check 和提速说的不一样", f"{chk}\n{msg}"
                if not msg: break
                first = first or msg; rounds += 1
                if rounds > 3: return label, "超过三轮", msg
                if "找不到这一集的 raw" in msg:
                    if list((e.store / "ep").glob("*.mp3")) and all((e.audio / f"{s}.sha").exists() is False for s in IDS): return label, "库里有却说找不到", msg
                    if "删" in msg: return label, "整集找不到还叫人删", msg
                    for name in (re.search(r"集里的 (\S+) 读不出", msg) or ["", ""])[1].split("、"):
                        if name: (e.audio / name).rename(pathlib.Path(d) / name)
                    with contextlib.redirect_stderr(io.StringIO()): e.dub("--plan")
                    if "跑一遍 tts 就会补上" not in msg: return label, "整集真没了，只叫核对", ""
                    with contextlib.redirect_stderr(io.StringIO()): e.dub()
                    continue
                follow(e, msg)
                if "重跑 tts" in msg:
                    with contextlib.redirect_stderr(io.StringIO()): e.dub()
            left = e.check()
        except Exception as x: return label, f"崩了 {type(x).__name__}: {x}", first
        raw, loc = e.look(); bad = [s for s in raw if raw[s] not in (100, 120) or loc[s] != raw[s] * 4 // 5]
        if left or bad: return label, f"修完不对 {left} {bad}", first
        redone = {s for s in raw if raw[s] == 120}
        return label, f"通过，{rounds} 轮" + ("，多重录了" if redone - need else "") + ("，该重录没重录" if need - redone else ""), first if rounds != 1 or redone != need else ""
def main():
    t = time.time(); n, rnd, narrow = int(sys.argv[2]), random.Random(int(sys.argv[3])), len(sys.argv) > 4   # 先取：配音会改写 sys.argv
    with tempfile.TemporaryDirectory(dir="/private/tmp", prefix="vvs-") as seed:
        for style in ("neutral", "story"):
            e = Ep(style, pathlib.Path(seed) / style); e.dub(); shutil.copytree(e.audio, e.d / "clean"); shutil.copytree(e.d, f"{e.d}-raw"); assert e.tempo() == "" and e.check() == [], e.check()
        if narrow:   # 偏向整集都缺：只留最容易凑成「库里一句都没有」的坏法
            for d, keep in ((RAW, ("好", "缺", "乱码")), (LOC, ("已加速", "缺", ".sha缺", ".sha乱码"))): [d.pop(k) for k in list(d) if k not in keep]
        half = lambda d: rnd.choice(list(d)[1:]) if rnd.random() < (0.9 if narrow else 0.6) else next(iter(d))   # 六成坏、四成好
        jobs = [(seed, rnd.choice(("neutral", "story")), rnd.choice(("加过速", "加过速", "标记全删了", "还没加过速")), [(half(RAW), half(LOC)) for _ in IDS]) for _ in range(n)]
        with mp.Pool(7) as pool: got = list(pool.imap_unordered(case, jobs, 10))
    c = collections.Counter(r[1].split("[")[0][:60] for r in got); print(f"{len(got)} 组，{time.time() - t:.0f} 秒")
    for k, v in c.most_common(): print(f"{v:6} {k}")
    seen = collections.Counter()
    for label, res, first in got:
        k = res.split("[")[0][:30]
        if first and seen[k] < 3: seen[k] += 1; print("--", label, "→", res, "\n    ", first.replace("\n", "\n     ")[:900])
if __name__ == "__main__": main()
