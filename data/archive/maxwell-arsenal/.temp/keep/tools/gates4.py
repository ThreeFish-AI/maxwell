"""改过的函数逐个过四关，打出真跑过的输入和输出。用法：gates4.py <工作区>。只在临时目录里写。"""
import importlib.util, json, os, pathlib, re, shutil, subprocess, sys, tempfile, unittest.mock
sys.dont_write_bytecode = True
ROOT = pathlib.Path(sys.argv[1]).resolve(); S = ROOT / "skills"; AT = "skills/arsenal"
sys.path[:0] = [str(S / "influence/scripts"), str(S / "internalization/scripts")]
D = pathlib.Path(os.path.realpath(tempfile.mkdtemp(prefix="gates4-")))


def mod(p, name=None):
    spec = importlib.util.spec_from_file_location(name or pathlib.Path(p).stem, p); m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = m; spec.loader.exec_module(m); return m


def show(fn, gate, what, f):
    try: got = f()
    except BaseException as e: got = f"{type(e).__name__}: {e}"
    print(f"{fn} | {gate} | {what} | {str(got).replace(str(D), '…').replace(str(ROOT), '<仓库>')[:330]}")


def put(at, files):
    for n, t in files.items(): (at / n).parent.mkdir(parents=True, exist_ok=True); (at / n).write_text(t)
    return at


git = lambda d, *a: subprocess.run(["git", "-C", str(d), "-c", "user.name=a", "-c", "user.email=a@b.c", "-c", "commit.gpgsign=false", *a], check=True, capture_output=True, text=True).stdout.strip()
home = mod(S / "internalization/scripts/home.py"); repo = mod(S / "internalization/scripts/repo.py"); ta = mod(S / "_evals/test_arsenal.py")
try:
    h = put(D / "家", {f"{AT}/a/SKILL.md": "---\nname: a\n---\n", f"{AT}/a/x.png": "图", f"{AT}/a/.venv/y.py": "", f"{AT}/a/docs/.agents/issue.md": "坑", "skills/b/.temp/z": "", "SOUL.md": "s"}); home.HOME = h
    rel = lambda fs: sorted(f.relative_to(h).as_posix() for f in fs)
    # walk / files
    show("home.walk", "离谱输入", "目录不存在", lambda: list(home.walk(h / "没有")))
    show("home.walk", "离谱输入", "给的是文件", lambda: list(home.walk(h / "SOUL.md")))
    show("home.walk", "状态×事件", "skills/ 下有 .venv、.temp、图", lambda: rel(home.walk(h / "skills")))
    (h / "skills/锁").mkdir(); (h / "skills/锁/a.md").write_text(""); os.chmod(h / "skills/锁", 0)
    show("home.walk", "某一步报错", "一个目录没有读的权限：跳过它，别的照列（改之前的 rglob 也这样）", lambda: rel(home.walk(h / "skills"))); os.chmod(h / "skills/锁", 0o755); shutil.rmtree(h / "skills/锁")
    show("home.files", "状态×事件", "留底收哪几份：图不收，文字收", lambda: sorted(n for n in (f.relative_to(h).as_posix() if isinstance(f, pathlib.Path) else str(f) for f in home.files())))
    # frontmatter_name
    for what, text in (("空文件", ""), ("没有开头那段", "name: a\n"), ("name 加引号", '---\nname: "a"\n---\n'), ("name 写在正文里", "---\ndescription: x\n---\nname: a\n"), ("二进制", "\x00\x01")):
        show("home.frontmatter_name", "离谱输入", what, lambda t=text: repr(home.frontmatter_name(put(D / "fm", {"SKILL.md": t}) / "SKILL.md")))
    show("home.frontmatter_name", "某一步报错", "文件不存在", lambda: repr(home.frontmatter_name(D / "没有.md")))
    # arsenal
    u = D / "用户"; (u / ".claude/skills").mkdir(parents=True); home.real_home = lambda: u; link = u / ".claude/skills/a"; at = h / AT / "a"
    show("home.arsenal", "状态×事件", "没有链接", home.arsenal)
    link.symlink_to(at); show("home.arsenal", "状态×事件", "链接对", home.arsenal)
    (u / ".agents/skills").mkdir(parents=True); show("home.arsenal", "状态×事件", "多了一个 .agents/skills 目录、里面没链", home.arsenal); shutil.rmtree(u / ".agents")
    link.unlink(); link.symlink_to(D / "老克隆"); show("home.arsenal", "状态×事件", "指着已经删掉的老克隆", home.arsenal); link.unlink(); link.symlink_to(link); show("home.arsenal", "离谱输入", "链接指着自己", home.arsenal); link.unlink(); link.symlink_to(at)
    (u / ".claude/skills").chmod(0); show("home.arsenal", "某一步报错", "放链接的目录没有权限", home.arsenal); (u / ".claude/skills").chmod(0o755)
    shutil.rmtree(h / AT); show("home.arsenal", "离谱输入", "skills/arsenal 整个没有", home.arsenal)
    # repo.never
    for n in (f"{AT}/a/docs/.agents/issue.md", f"{AT}/a/.agents/x", f"{AT}/a/b/docs/.agents/x", "docs/.agents/issue.md", "skills/a/docs/.agents/x", f"{AT}/a/AGENTS.md", f"{AT}/a/.venv/x.py", f"{AT}/a/out/x.md", f"{AT}/a/scripts/out.py", ""):
        show("repo.never", "离谱输入" if not n else "状态×事件", repr(n), lambda n=n: "不带" if repo.never(n) else "带")
    # test_arsenal
    home2 = ta.home; w = put(D / "库", {f"{AT}/{n}/SKILL.md": f"---\nname: {n}\n---\n" for n in ("x", "y")}); put(w, {ta.SELF: ""}); git(w, "init", "-q", "-b", "main"); git(w, "add", "-A"); git(w, "commit", "-qm", "x"); git(w, "update-ref", "refs/remotes/origin/main", "HEAD")
    show("touched", "状态×事件", "什么都没改", lambda: ta.touched(w, False))
    (w / AT / "x/新 文件.md").write_text("1"); show("touched", "状态×事件", "多了一份没 add 的、名字带空格", lambda: ta.touched(w, False)); (w / AT / "x/新 文件.md").unlink()
    show("touched", "离谱输入", "CI 上检出的不是合并提交（没有第一父提交）", lambda: ta.touched(w, True))
    (w / ".git/HEAD").rename(w / ".git/HEAD.x"); show("touched", "某一步报错", ".git 坏了", lambda: ta.touched(w, False)); (w / ".git/HEAD.x").rename(w / ".git/HEAD")
    show("piles", "离谱输入", "一份测试都没有", lambda: f"{len(ta.piles([]))} 摞，都是空的：{not any(ta.piles([]))}")
    env = {**os.environ, "HOME": str(D)}
    show("ran", "离谱输入", "命令不存在", lambda: ta.ran(["没有这个命令"], D, env))
    show("ran", "某一步报错", "跑不完，2 秒后掐", lambda: ta.ran([sys.executable, "-c", "import time; print('开始', flush=True); time.sleep(60)"], D, env, __import__("time").time() + 2))
    show("ran", "缓存或状态被改脏", "期限已经过了：还给 1 秒，不会一上来就当没跑完", lambda: ta.ran([sys.executable, "-c", "print(1)"], D, env, 1))
finally: shutil.rmtree(D, ignore_errors=True)
