"""端到端：五种坏法各照报错做一遍。真 tts.py、真 tempo_audio.py、真 ffmpeg，配音服务是本地假的。用法：e2e.py <仓库> <video 目录> <工作目录>"""
import base64, concurrent.futures as cf, http.server, json, os, pathlib, re, shutil, subprocess, sys, threading, wave, time
import numpy as np
R, V, D = map(pathlib.Path, sys.argv[1:4]); P = V.parent; A = V / "public/audio"; STORE = D / "store"; SHELF = STORE / P.name
JUNK = b"not an mp3 " * 40; FF = [str(V / "node_modules/.bin/remotion"), "ffmpeg", "-y", "-v", "error"]; asked = []
def take():
    """第 n 次请求回一段 (300+20n) Hz 的正弦，长 2.4+0.1n 秒：音高和时长就是它的身份。"""
    n = len(asked); out = D / f"take-{n}.mp3"; asked.append(n)
    if not out.exists(): 
        sec = 2.4 + n % 7 * 0.1; x = (np.sin(2 * np.pi * (300 + 20 * n) * np.arange(int(22050 * sec)) / 22050) * 12000).astype("<i2")
        with wave.open(str(D / f"take-{n}.wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(22050); w.writeframes(x.tobytes())
        subprocess.run([*FF, "-i", str(D / f"take-{n}.wav"), "-c:a", "libmp3lame", "-b:a", "64k", str(out)], check=True, capture_output=True)
    return out.read_bytes()
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def reply(self, body, ctype, **h): self.send_response(200); self.send_header("Content-Type", ctype); [self.send_header(k.replace("_", "-"), v) for k, v in h.items()]; self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self): self.reply(json.dumps({"ok": True, "supports_seed": True, "supports_blocks": True, "supports_duration_factor": True, "supports_sampling_params": True}).encode(), "application/json")
    def do_POST(self):
        q = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if "block" in q: self.reply(json.dumps({"split": "ok", "cuts": [], "seams": [], "clips": [{"format": "mp3", "audio": base64.b64encode(take()).decode()} for _ in q["block"]["weights"]]}).encode(), "application/json")
        else: self.reply(take(), "audio/mpeg", X_Audio_Format="mp3")
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start(); URL = f"http://127.0.0.1:{srv.server_port}"
ENV = {k: v for k, v in os.environ.items() if not k.startswith("VIBE_")} | {"VIBE_TTS_HOME": os.path.realpath(os.path.expanduser("~/.claude/skills/vibe-tts")), "VIBE_VIDEO_TTS_STORE": str(STORE), "PYTHONDONTWRITEBYTECODE": "1"}
def run(script, *a, env=ENV): p = subprocess.run([sys.executable, str(R / "scripts" / script), "--project", str(P), *a], env=env, capture_output=True, text=True); return p.returncode, p.stdout, p.stderr
def tts(*a, style): return run("tts.py", "--engine", "indextts", "--ref", str(D / "me.wav"), "--server", URL, "--style", style, *(a or ["--final-voice"]))
def short(t): return t.replace(str(STORE), "$STORE").replace(str(A), "$P/video/public/audio").replace(str(D), "…")
def measure(p):
    out = D / f"m-{threading.get_ident()}.wav"; subprocess.run([*FF, "-i", str(p), "-ac", "1", "-ar", "22050", "-f", "wav", str(out)], capture_output=True, check=True)
    with wave.open(str(out)) as w: x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float)
    return len(x) / 22050, round(np.argmax(np.abs(np.fft.rfft(x * np.hanning(len(x))))) * 22050 / len(x))
def raws(): return {q.name[:5]: q for q in sorted(SHELF.glob("*.mp3"))}
def verify():
    pairs = [(sid, q, A / f"{sid}.mp3") for sid, q in raws().items()]
    with cf.ThreadPoolExecutor(8) as ex: got = list(ex.map(measure, [p for _, q, n in pairs for p in (q, n)]))
    return [f"{sid} 库里 {rs:.2f}s {rf}Hz，集里 {ns:.2f}s {nf}Hz" for (sid, *_), (rs, rf), (ns, nf) in zip(pairs, got[::2], got[1::2]) if abs(rs / ns - 1.25) > 0.03 or abs(rf - nf) > 4]
def follow(err):
    done = []
    for line in err.splitlines():
        it = re.match(r"ERROR (?:坏了|缺了)：(.+?\.(?:mp3|sha))(?=（|。|$)", line)
        for what in re.findall(r"删掉([^。，]+)", line):
            files = [P / "video" / n for n in re.findall(r"public/audio/\S+\.mp3", what)] + ([pathlib.Path(it[1])] if "它" in what else []) + (list(A.glob("*.tempo")) if "全部 .tempo" in what else [])
            for f in files: f.unlink()
            done += ["全部 .tempo"] if "全部 .tempo" in what else [short(str(f)) for f in files]
    return done
def scene(title, style, harm, repair=None, env=None):
    for live, kept in ((A, D / f"{style}-audio"), (STORE, D / f"{style}-store")): shutil.rmtree(live, ignore_errors=True); shutil.copytree(kept, live)
    before = {s: q.read_bytes() for s, q in raws().items()}; harm(); e = ENV | {"HOME": str(D / "home")} if env else ENV
    if env: e.pop("VIBE_VIDEO_TTS_STORE")
    snap = {f.name: f.read_bytes() for f in A.iterdir()}; c1, _, err = run("tempo_audio.py", "--check", env=e); c2, _, err2 = run("tempo_audio.py", env=e)
    assert c1 == c2 == 1 and err == err2 and "Traceback" not in err, (c1, c2, err, err2); assert snap == {f.name: f.read_bytes() for f in A.iterdir()}
    print(f"\n### {title}（{style}）\n提速和 --check 报的一样，public/audio 没动：\n{short(err).strip()}"); n = len(asked)
    if repair:
        assert "删" not in err; repair(); c, out, _ = tts("--plan", style=style); plan = re.search(r"待合成合计 \d+ 句(（其中 \d+ 句由版本库直收)?", out)[0]; print(f"照做：找对地方；tts --plan：{plan}{'）' if '（' in plan else ''}")
        c, _, x = run("tempo_audio.py")
        if c: print(f"再跑本脚本：\n{short(x).strip()}\n照做：删", "、".join(follow(x)) or "无", "，跑 tts"); c, out, x = tts(style=style); assert c == 0, x[-600:]
    else:
        print("照做：删", "、".join(follow(err))); c, out, x = tts(style=style); assert c == 0, x[-600:]
    c, out, x = run("tempo_audio.py"); assert c == 0, x; print("提速：", out.strip()); c, out, x = run("tempo_audio.py", "--check"); after = {s: q.read_bytes() for s, q in raws().items()}
    print(f"--check：退出码 {c}，{out.strip()}{x.strip()}"); off = verify(); print(f"重录 {len(asked) - n} 句（raw 换了的：{'、'.join(s for s in after if after[s] != before.get(s)) or '无'}）；每句时长恰好除以 1.25、音高不变：{off or '是'}")
    return c == 0 and not off
if __name__ == "__main__":
    t = time.time(); (D / "me.wav").write_bytes(b"RIFF"); (V / "src/timing.json").write_text(json.dumps(json.loads((V / "src/timing.json").read_text()) | {"narrationTempo": 1.25}))
    ids = ("p4-01", "p4-02", "p4-03", "p5-01"); (P / "script").mkdir(exist_ok=True); (P / "script/narration.json").write_text(json.dumps([{"id": i, "scene": i[:2].upper(), "text": f"这是{i}这一句。"} for i in ids], ensure_ascii=False))
    for style in ("neutral", "story"):
        shutil.rmtree(A, ignore_errors=True); A.mkdir(parents=True); shutil.rmtree(STORE, ignore_errors=True)
        c, out, x = tts(style=style); assert c == 0, x[-800:]; c, out, x = run("tempo_audio.py"); assert c == 0, x; assert run("tempo_audio.py", "--check")[0] == 0 and not verify(), verify()
        shutil.copytree(A, D / f"{style}-audio", dirs_exist_ok=True); shutil.copytree(STORE, D / f"{style}-store", dirs_exist_ok=True)
    r = lambda s: raws()[s]; junk = lambda *s: [r(i).write_bytes(JUNK) for i in s]; gone = lambda *s: [r(i).unlink() for i in s]; res = []
    if sys.argv[4] == "bad":
        res.append(scene("乱码加乱码", "neutral", lambda: junk("p4-01", "p4-03"))); res.append(scene("乱码加乱码", "story", lambda: junk("p4-01", "p4-03")))
        res.append(scene("先缺后乱码", "neutral", lambda: (gone("p4-01"), junk("p4-03")))); res.append(scene("先乱码后缺", "story", lambda: (junk("p4-01"), gone("p4-03"))))
        res.append(scene("故事块里坏一句", "story", lambda: junk("p4-02")))
    else:
        away = lambda: SHELF.rename(STORE / "old-name"); back = lambda: (STORE / "old-name").rename(SHELF); fresh = lambda: [f.unlink() for f in A.glob("p*")]
        res.append(scene("整集都缺：集目录改过名", "story", away, back)); res.append(scene("整集都缺：没设环境变量", "neutral", lambda: None, lambda: None, env=True))
        res.append(scene("整集都缺：新 worktree，没设环境变量", "story", fresh, lambda: None, env=True))
        res.append(scene("整集都缺：集目录改过名，集里也没有 .sha", "neutral", lambda: (away(), [f.unlink() for f in A.glob("*.sha")]), back))
        res.append(scene("库目录读不了", "story", lambda: SHELF.chmod(0), lambda: SHELF.chmod(0o755))); res.append(scene("库根目录读不了", "neutral", lambda: STORE.chmod(0), lambda: STORE.chmod(0o755)))
    print(f"\n{sum(res)}/{len(res)} 种照做后 --check 通过，{time.time() - t:.0f} 秒"); sys.exit(not all(res))
