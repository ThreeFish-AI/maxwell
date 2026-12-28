"""验收：vibe-video 补上的 5 处。在 vibe-video 的工作目录里跑，约一分钟。两处停顿由 gates.py 真跑脚本来验；其余给 Agent 看的规矩，机器只查在不在，写得好不好由评审看。"""
import concurrent.futures as cf, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time, tomllib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); sys.dont_write_bytecode = True
import gates

T = pathlib.Path.cwd(); bad = []
UV = ["uv", "run", "--no-project"]


def ok(cond, what, detail=""):
    print(("通过  " if cond else "不通过  ") + what + ("" if cond or not detail else "\n        " + detail.replace("\n", "\n        ")), flush=True)
    if not cond: bad.append(what)


def run(*cmd, cwd=None, **env):
    e = {k: v for k, v in os.environ.items() if not k.startswith("VIBE_VIDEO_")} | {k: str(v) for k, v in env.items()}
    p = subprocess.run([str(c) for c in cmd], cwd=cwd, env=e, capture_output=True, text=True); return p.returncode, p.stdout + p.stderr


def status(ws, **env):
    return run(*UV, T / "scripts/pipeline.py", "--project", ws / "episodes/demo/ep1", "status", cwd=ws, **env)


def workspace(root):
    """一个最小的内容工作区：一集、三句旁白、归档过 v1、v2 和 v10，归档之后改了一句、加了一句。"""
    ws, arc = root / "ws", root / "archive"
    for cmd in ([*UV, T / "scripts/scaffold.py", "--init-workspace", ws], [*UV, T / "scripts/scaffold.py", "ep1", "--title", "测试集"]):
        code, out = run(*cmd, cwd=ws if ws.exists() else root)
        if code: raise SystemExit("环境问题，脚手架没跑通：" + out[-400:])
    (ws / "episodes/demo").mkdir(); shutil.move(ws / "episodes/ep1", ws / "episodes/demo/ep1")
    (ws / "series.json").write_text(json.dumps({"seriesList": [{"id": "demo", "title": "示例", "episodes": [{"order": 1, "slug": "ep1", "path": "episodes/demo/ep1", "title": "测试集", "status": "delivered"}]}]}, ensure_ascii=False))
    md = ws / "episodes/demo/ep1/script/narration.md"; md.parent.mkdir(exist_ok=True)
    git = lambda day, *a: run("git", "-c", "user.name=x", "-c", "user.email=x@example.com", *a, cwd=ws, GIT_AUTHOR_DATE=f"{day}T12:00:00", GIT_COMMITTER_DATE=f"{day}T12:00:00")
    git("2026-03-01", "init", "-q")
    md.write_text("# 旁白\n\n- [p0-01] 这是第一句。\n- [p0-02] 这是第二句。\n- [p0-03] 这是第三句。\n"); git("2026-03-01", "add", "-A"); git("2026-03-01", "commit", "-qm", "一稿")
    (arc / "demo").mkdir(parents=True)
    for v, day in ((1, "2026-03-02"), (2, "2026-03-05"), (10, "2026-03-07")):
        f = arc / "demo" / f"测试集 v{v}.mp4"; f.write_bytes(b"x"); s = time.mktime(time.strptime(day, "%Y-%m-%d")); os.utime(f, (s, s))
    srt = lambda *said: "\n".join(f"{i}\n00:00:0{i},000 --> 00:00:0{i},900\n{t}\n" for i, t in enumerate(said, 1))  # 归档随成片带出的字幕，句尾的。已经剥掉
    (arc / "demo/测试集 v2.srt").write_text(srt("旧版第一句", "旧版第二句")); (arc / "demo/测试集 v10.srt").write_text(srt("这是第一句", "这是第二句", "这是第三句"))
    md.write_text("# 旁白\n\n- [p0-01] 这是第一句。\n- [p0-02] 第二句改过了。\n- [p0-03] 这是第三句。\n- [p0-04] 新加的第四句。\n"); git("2026-03-09", "commit", "-qam", "二稿")
    return ws, arc


def statuses(root):
    ws, arc = workspace(root)
    code, out = status(ws, VIBE_VIDEO_DELIVER_ROOT=arc); line = next((x for x in out.splitlines() if "归档" in x), "")
    ok(code == 0 and re.search(r"v10\b", line), "status 说得出归档到第几版（v10 排在 v2 后面）", out[-500:])
    ok("2026-03-07" in line, "status 说得出那一版是哪天的", line or "没有「归档」这一行")
    ok(bool(re.search(r"2\s*句", out)), "status 说得出那之后旁白改了 2 句", out[-500:])
    md = ws / "episodes/demo/ep1/script/narration.md"; now = md.read_text(); md.write_text("# 旁白\n\n- [p0-01] 这是第一句。\n- [p0-02] 这是第二句。\n- [p0-03] 这是第三句。\n")
    code, out = status(ws, VIBE_VIDEO_DELIVER_ROOT=arc); line = next((x for x in out.splitlines() if "归档" in x), "")
    ok(code == 0 and "没改" in line and not re.search(r"\d+\s*句", line), "跟归档那版的字幕一字不差时，说没改", line)
    md.write_text(now); (arc / "demo/测试集 v10.srt").unlink(); code, out = status(ws, VIBE_VIDEO_DELIVER_ROOT=arc); line = next((x for x in out.splitlines() if "归档" in x), "")
    ok(code == 0 and "2026-03-07" in line and "字幕" in line and not re.search(r"\d+\s*句", line), "那一版没带字幕时，照实说比不出，不拿别的凑数", line)
    empty = root / "empty"; empty.mkdir(); code, out = status(ws, VIBE_VIDEO_DELIVER_ROOT=empty); line = next((x for x in out.splitlines() if "归档" in x), "")
    ok(code == 0 and line and not re.search(r"\bv\d", line), "没归档过的，照实说没有", out[-300:])
    code, out = status(ws); ok(code == 0 and "归档" in out, "没配归档目录时 status 不报错，也不假装没归档过", out[-300:])
    (ws / "series.json").write_text('{"seriesList": []}'); code, out = status(ws, VIBE_VIDEO_DELIVER_ROOT=arc)
    ok(code == 0 and "③" in out and "归档" in out, "没登记进分集表的，status 照样跑完", out[-300:])
    shutil.rmtree(ws / ".git"); code, out = status(ws, VIBE_VIDEO_DELIVER_ROOT=arc); ok(code == 0 and "③" in out, "不在 Git 仓库里也跑得完", out[-300:])


def words():
    gate = {s["id"]: s["gate"] for s in tomllib.loads((T / "references/stages.toml").read_text())["stage"]}; ref = lambda n: (T / "references" / n).read_text()
    ok("用户" in gate["prose-refinement"], "⑤ 的过关条件里有「用户审过文案」", gate["prose-refinement"])
    ok("用户" in gate["render-qa"] and "草渲" in gate["render-qa"], "⑨ 的过关条件里有「用户看过草渲」", gate["render-qa"])
    ok(re.search(r"原理图|官方图|原图", ref("02-planning.md") + ref("06-storyboard.md")), "策划或分镜里写了先找信源的原理图")
    ok(all(w in ref("05-prose-refinement.md") for w in ("生造", "黑话", "方言")), "成文优化里写了不用生造词、黑话和方言")


def suite():
    return run(*UV, *(x for p in ("pytest", "pytest-xdist", "numpy", "pillow", "mutagen", "soundfile") for x in ("--with", p)), "python", "-m", "pytest", "tests", "-q", "-n", "4", cwd=T)


if __name__ == "__main__":
    t = time.time(); root = pathlib.Path(tempfile.mkdtemp(prefix="vv-gaps-", dir="/private/tmp"))
    try:
        (root / "gates").mkdir()
        with cf.ThreadPoolExecutor(2) as ex:
            s = ex.submit(suite); g = ex.submit(gates.main, T, root / "gates", ok, "82bfe177"); statuses(root); words(); g.result(); code, out = s.result()
        ok(code == 0, "仓库自己的测试全过", out[-900:]); print("        " + next((x for x in reversed(out.splitlines()) if "passed" in x or "failed" in x), ""))
    finally: shutil.rmtree(root, ignore_errors=True)
    print(f"{'不通过：' + '；'.join(bad) if bad else '全部通过'}（{time.time() - t:.0f} 秒）"); sys.exit(bool(bad))
