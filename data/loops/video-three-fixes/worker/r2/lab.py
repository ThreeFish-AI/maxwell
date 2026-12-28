"""真 tts.main()（HTTP 换成桩）+ 真 tempo_audio：配一集、提速、弄坏，再看报错和照做的结果。用法：lab.py <仓库>"""
import asyncio, base64, json, os, pathlib, sys, tempfile, io, contextlib
R = pathlib.Path(sys.argv[1]); sys.path.insert(0, str(R / "scripts"))
import tempo_audio as ta, tts
JUNK = b"not an mp3 " * 40
class Ep:
    def __init__(s, style, d):
        s.d = pathlib.Path(d); s.style = style; s.p = s.d / "ep"; s.audio = s.p / "video/public/audio"; s.store = s.d / "store"; s.frames = 100; s.new = []
        (s.p / "script").mkdir(parents=True); s.audio.mkdir(parents=True); (s.p / "video/src").mkdir(); (s.d / "ref.wav").write_bytes(b"RIFF")
        (s.p / "video/src/timing.json").write_text(json.dumps({"narrationTempo": 1.25, "sentenceGapSec": 0.32}))
        s.items = [{"id": f"p{b}-0{k}", "scene": f"P{b}", "text": f"第{b}幕第{k}句。"} for b in (4, 5) for k in (1, 2)]
        (s.p / "script/narration.json").write_text(json.dumps(s.items, ensure_ascii=False)); os.environ["VIBE_VIDEO_TTS_STORE"] = str(s.store)
        s.stub()
    def stub(s):
        clip = lambda: (b"\xff\xf3\x80\xc0" + b"\0" * 204) * s.frames
        tts.http_json = lambda *a, **k: {"ok": True, "supports_seed": True, "supports_blocks": True}
        tts.http_synthesize = lambda srv, text, *a, **k: (s.new.append(text), (clip(), "mp3"))[1]
        def block(srv, text, ref, vec, alpha, df, lang, beams, weights, *a, **k): s.new.append(text); return {"split": "ok", "clips": [{"format": "mp3", "audio": base64.b64encode(clip()).decode()} for _ in weights]}
        tts.http_synthesize_block = block
    def dub(s, *flags):
        sys.argv = ["tts.py", "--project", str(s.p), "--engine", "indextts", "--ref", str(s.d / "ref.wav"), "--style", s.style, *(flags or ["--final-voice"])]
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()): asyncio.run(tts.main())
        return out.getvalue()
    def tempo(s):
        cut = lambda src, dst, rate, _: dst.write_bytes(src.read_bytes()[: round(src.stat().st_size / 208 / rate) * 208])
        try: ta.apply_tempo(s.p, 1.25, ta.store_root(), [], stretch_fn=cut); return ""
        except ta.TempoError as e: return str(e)
    def check(s):
        try: return ta.check_tempo(s.p, 1.25, ta.store_root())
        except ta.TempoError as e: return str(e)
    def raw(s, sid): return next((s.store / "ep").glob(f"{sid}.*.mp3"))
    def look(s): return {q.name[:5]: (q.stat().st_size // 208) for q in sorted((s.store / "ep").glob("*.mp3"))}, {q.name[:5]: q.stat().st_size // 208 for q in sorted(s.audio.glob("*.mp3"))}
if __name__ == "__main__":
    say = lambda m, e: m.replace(str(e.d), "…")
    for title, harm in (("乱码加乱码", {"p4-01": JUNK, "p4-03": JUNK}), ("缺加乱码", {"p4-01": None, "p4-03": JUNK})):
        with tempfile.TemporaryDirectory() as d:
            e = Ep("neutral", d); e.dub(); assert e.tempo() == "" and e.check() == []
            for sid, v in harm.items(): r = e.raw(sid); r.unlink() if v is None else r.write_bytes(v)
            m = e.tempo(); print(f"== {title}\n报错：", say(m, e))
            if "删掉它" in m: e.raw("p4-01").unlink()
            for t in e.audio.glob("*.tempo"): t.with_suffix(".mp3").unlink(); t.unlink()
            try: e.dub(); print("tts 跑完了")
            except Exception as x: print("照做后 tts：", type(x).__name__, x)
            print("再跑提速：", say(e.tempo(), e)[:120])
    with tempfile.TemporaryDirectory() as d:
        e = Ep("neutral", d); e.dub(); e.tempo(); (e.store / "ep").rename(e.store / "old-name"); print("== 集目录改过名\n报错：", say(e.tempo(), e))
