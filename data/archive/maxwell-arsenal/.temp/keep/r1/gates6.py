"""第 1 轮评审改到的函数过四关：touched、quick、Arsenal.one、VibeVideo.pile、home.arsenal。只在临时目录里写。用法：gates6.py"""
import importlib.util, os, pathlib, shutil, subprocess, sys, tempfile, unittest.mock as M
sys.dont_write_bytecode = True
R = pathlib.Path(__file__).resolve().parents[3]; spec = importlib.util.spec_from_file_location("test_arsenal", R / "skills/_evals/test_arsenal.py"); T = importlib.util.module_from_spec(spec); sys.modules[spec.name] = T; spec.loader.exec_module(T)
D = pathlib.Path(os.path.realpath(tempfile.mkdtemp(prefix="gates6-"))); A = T.AT; home = T.home
def show(fn, gate, what, f):
    try: got = f()
    except BaseException as e: got = f"{type(e).__name__}: {e}"
    print(f"{fn} | {gate} | {what} | {str(got).replace(str(D), '…')[:420]}".replace("\n", " / "), flush=True)
def put(d, files):
    for n, t in files.items(): (d / n).parent.mkdir(parents=True, exist_ok=True); (d / n).write_bytes(t if isinstance(t, bytes) else t.encode())
    return d
git = lambda d, *a: subprocess.run(["git", "-C", str(d), "-c", "user.name=a", "-c", "user.email=a@b.c", "-c", "commit.gpgsign=false", *a], check=True, capture_output=True, text=True).stdout.strip()
def save(d): git(d, "add", "-A"); git(d, "commit", "-q", "--no-verify", "--allow-empty", "-m", "x"); return git(d, "rev-parse", "HEAD")
names = lambda r: (sorted(r[0]), r[1])
def err(f):
    try: return f() and None
    except (Exception, SystemExit) as e: return e
try:
    # touched：每种状态 × 每种触发
    d = put(D / "库", {T.SELF: "", "docs/a.md": "x", **{f"{A}/{n}/SKILL.md": n for n in "ab"}}); git(d, "init", "-q", "-b", "main"); base = save(d); git(d, "update-ref", "refs/remotes/origin/main", base)
    ci = lambda by: {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": by}; envs = {"本机": {}, "pull_request": ci("pull_request"), "push": ci("push"), "workflow_dispatch": ci("workflow_dispatch")}
    for state, files in (("没碰法器", {"docs/a.md": "改"}), ("改了 a", {f"{A}/a/SKILL.md": "改"}), ("改了测试自己", {T.SELF: "改"})):
        git(d, "checkout", "-q", "--detach", base); put(d, files); save(d)
        for by, env in envs.items(): show("touched", "状态×事件", f"{state}，{by}", lambda: names(T.touched(d, env)))
    git(d, "checkout", "-q", "--detach", base); put(d, {f"{A}/a/SKILL.md": "第一笔改 a"}); save(d); put(d, {"docs/a.md": "第二笔"}); save(d)
    for by in ("pull_request", "workflow_dispatch"): show("touched", "状态×事件", f"两笔，前一笔改 a、后一笔没碰，{by}", lambda: names(T.touched(d, envs[by])))
    for what, env in (("在 CI 上，没有 GITHUB_EVENT_NAME", {"GITHUB_ACTIONS": "true"}), ("GITHUB_EVENT_NAME 是空的", ci("")), ("GITHUB_EVENT_NAME=schedule", ci("schedule")), ("GITHUB_EVENT_NAME 大小写不对", ci("Pull_Request")), ("GITHUB_ACTIONS=1（不是 GitHub 写的 true），当本机", {"GITHUB_ACTIONS": "1", "GITHUB_EVENT_NAME": "schedule"})): show("touched", "离谱输入", what, lambda: names(T.touched(d, env)))
    git(D, "clone", "-q", "--depth", "1", f"file://{d}", str(D / "浅")); show("touched", "某一步报错", "CI 上只检出一笔，HEAD^1 取不到", lambda: names(T.touched(D / "浅", ci("pull_request"))))
    show("touched", "缓存", "没有缓存：改了 b 不提交，紧接着再问一次就算上", lambda: (names(T.touched(d, {})), put(d, {f"{A}/b/SKILL.md": "刚改的"}) and names(T.touched(d, {}))))
    # quick
    lint = T.OWN["guided-learn"][0].split()[0]; q = put(D / "快", {f"{A}/{n}/SKILL.md": f"---\nname: {n}\n---\n" for n in T.NAMES} | {f"{A}/guided-learn/{lint}": "import sys; print('查过一遍'); sys.exit(3)\n"})
    with M.patch.object(home, "HOME", q), M.patch.dict(T.START, {n: [] for n in T.NAMES}):
        show("quick", "状态×事件", "guided-learn 没改到：规约检查在这里跑", lambda: T.quick("guided-learn", set())); show("quick", "状态×事件", "guided-learn 改到了：整套里有这一条，这里不重跑", lambda: T.quick("guided-learn", {"guided-learn"}))
        s = f"{A}/vibe-stock"; put(q, {f"{s}/g.md": "中文".encode("gbk"), f"{s}/g.py": "# 中文".encode("gbk"), f"{s}/ok.py": '# -*- coding: gbk -*-\nx = "中文"\n'.encode("gbk"), f"{s}/nul.py": b"x = 1\0"}); show("quick", "离谱输入", "GBK 的 .md 和 .py、写明 gbk 的 .py、带空字节的 .py", lambda: T.quick("vibe-stock"))
        shutil.rmtree(q / s); show("quick", "离谱输入", "整个目录没了", lambda: T.quick("vibe-stock")); put(q, {f"{s}/SKILL.md": "---\nname: vibe-stock\n---\n"}); (q / s / "断.md").symlink_to("没有"); show("quick", "某一步报错", "里面有一条断了的软链", lambda: T.quick("vibe-stock")); (q / s / "断.md").unlink()
        show("quick", "缓存", "没有缓存：修好马上就过", lambda: T.quick("vibe-stock"))
        # one
        def one(hit, quick, whole, name="vibe-stock"):
            with M.patch.object(T, "touched", lambda root: (hit, "")), M.patch.object(T, "quick", quick), M.patch.object(T, "whole", whole), M.patch.object(T, "say") as said: T.Arsenal("test_清单4_vibe_stock").one(name); return "绿：" + said.call_args[0][0]
        ok, no, wok, wno = lambda *a: [], lambda *a: ["快检的毛病"], lambda n: ([], "9 条都过"), lambda n: (["整套的毛病"], "")
        for hit, h in ((set(), "没改到"), ({"vibe-stock"}, "改到了")):
            for a, x in ((ok, "快检过"), (no, "快检不过")):
                for b, y in ((wok, "整套过"), (wno, "整套不过")): show("one", "状态×事件", f"{h}，{x}，{y}", lambda: one(hit, a, b))
        show("one", "状态×事件", "vibe-video 改到了、快检不过：整套在别的几条里跑，这里照样红", lambda: one({"vibe-video"}, no, wok, "vibe-video"))
        def boom(*a): raise OSError("磁盘满了")
        show("one", "某一步报错", "快检自己抛异常", lambda: one({"vibe-stock"}, boom, wok)); show("one", "某一步报错", "整套自己抛异常", lambda: one({"vibe-stock"}, ok, boom)); show("one", "离谱输入", "快检一口气报 500 条：打出来的长度", lambda: len(str(err(lambda: one({"vibe-stock"}, lambda *a: ["断链" * 9] * 500, wok)))))
        show("one", "缓存", "快检回的那串不是共用的：连跑两遍，毛病不翻倍", lambda: [str(err(lambda: one({"vibe-stock"}, no, wno))) for _ in range(2)])
        # pile
        v = f"{A}/vibe-video"; put(q, {f"{v}/{f}": "" for f in ("tests/test_a.py", "tests/unit/test_b.py", "tests/test_tts_a.py", "tests/test_tts_b-c.py", "tests/test_vibe_tts_delegation.py", "tests/test_tts.py", "tests/conftest.py", "scripts/test_tts_no.py", "tests/.venv/test_tts_x.py")})
        def piles(hit, fail=()):
            got = []
            def fake(name, what, *a): got.extend(what); return 1, 0, f"{what[0]} 退出码 1" if what[0] in fail else ""
            with M.patch.object(T, "touched", lambda root: (hit, "")), M.patch.object(T, "pytest", fake), M.patch.object(T, "say") as said: bad = [e for k in range(1, T.PILES + 1) for e in [err(lambda: T.VibeVideo("test_清单4_第01摞").pile(k))] if e]
            return sorted(got), f"打了 {said.call_count} 行", [str(b) for b in bad]
        for hit in (set(), {"vibe-tts"}, {"vibe-video"}, {"vibe-video", "vibe-tts"}, {"guided-learn", "vibe-stock"}): show("pile", "状态×事件", f"改到了 {sorted(hit) or '没有'}，24 摞合起来跑了", lambda: piles(hit))
        show("pile", "某一步报错", "只改 vibe-tts，靠它的一份没过", lambda: piles({"vibe-tts"}, ("tests/test_tts_a.py",))[1:]); shutil.rmtree(q / v); show("pile", "离谱输入", "vibe-video 整个没了", lambda: piles({"vibe-tts", "vibe-video"}))
    # home.arsenal
    h, u = D / "家", D / "主"; put(h, {f"skills/arsenal/{n}/SKILL.md": f"---\nname: {n}\n---\n" for n in ("alpha", "beta")}); at = h / "skills/arsenal"; L = u / ".claude/skills"; L.mkdir(parents=True); [(L / n).symlink_to(at / n) for n in ("alpha", "beta")]
    with M.patch.object(home, "HOME", h), M.patch.object(home, "real_home", lambda: u):
        def with_(link, to, then=lambda: None): (L / link).unlink(missing_ok=True); (L / link).symlink_to(to); then(); r = home.arsenal(); (L / link).unlink(); return r
        show("home.arsenal", "状态×事件", "都在、都链着", home.arsenal); show("home.arsenal", "状态×事件", "多一个目录没有 SKILL.md、主目录也没链接：不算毛病", lambda: ((at / "草稿").mkdir(), home.arsenal())[1])
        for what, link, to in (("链接指着没有 SKILL.md 的目录", "草稿", at / "草稿"), ("链接指进家里、那里什么都没有", "没了", at / "没了"), ("链接指着某个法器里面的子目录", "子", at / "alpha/references"), ("链接指着 skills/arsenal 本身", "整个", at), ("指到别处的断链", "别家", D / "没有这个目录"), ("换个名字、指的是好的法器", "小名", at / "alpha"), ("链接自己指自己", "圈", L / "圈"), ("名字像前缀：skills/arsenal-old 下面没了的", "旧", h / "skills/arsenal-old/x")): show("home.arsenal", "离谱输入", what, lambda: with_(link, to))
        (D / "绕").symlink_to(h); show("home.arsenal", "离谱输入", "链接绕了一道软链才进家里，那里没了", lambda: with_("绕路", D / "绕/skills/arsenal/没了")); (L / "真目录").mkdir(); (L / "散文件").write_text("x"); show("home.arsenal", "离谱输入", "放链接的地方有真目录和散文件", home.arsenal)
        L.chmod(0o300); show("home.arsenal", "某一步报错", "放链接的目录列不出来（没有读权限）", home.arsenal); L.chmod(0o755)
        with M.patch.object(home, "CHECKS", [home.arsenal]): L.chmod(0o300); import contextlib, io; out = io.StringIO(); ctx = contextlib.redirect_stdout(out); ctx.__enter__(); code = err(home.doctor); ctx.__exit__(None, None, None); L.chmod(0o755); show("home.arsenal", "某一步报错", "同上，从 doctor 跑", lambda: (code, out.getvalue()))
        show("home.arsenal", "缓存", "没有缓存：删了 beta 再问就点名，放回来就报好", lambda: ((at / "beta").rename(D / "挪开"), home.arsenal(), (D / "挪开").rename(at / "beta"), home.arsenal())[1::2])
finally: shutil.rmtree(D, ignore_errors=True)
