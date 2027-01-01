"""gates4.py 没盖到的几处：guided-learn 取提交号、vibe-video 的 _md_files、memo.stale、run.py 打「法器」行。用法：gates5.py <工作区>。只在临时目录里写。"""
import argparse, importlib.util, os, pathlib, shutil, subprocess, sys, tempfile, unittest.mock
sys.dont_write_bytecode = True
ROOT = pathlib.Path(sys.argv[1]).resolve(); S = ROOT / "skills"; A = S / "arsenal"
sys.path[:0] = [str(S / "influence/scripts"), str(S / "internalization/scripts"), str(A / "vibe-video/tests"), str(A / "vibe-video/scripts")]
D = pathlib.Path(os.path.realpath(tempfile.mkdtemp(prefix="gates5-")))
os.environ["GIT_CEILING_DIRECTORIES"] = str(D)


def mod(p):
    spec = importlib.util.spec_from_file_location(pathlib.Path(p).stem, p); m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = m; spec.loader.exec_module(m); return m


def show(fn, gate, what, f):
    try: got = f()
    except BaseException as e: got = f"{type(e).__name__}: {e}"
    print(f"{fn} | {gate} | {what} | {str(got).replace(str(D), '…').replace(str(ROOT), '<仓库>')[:330]}")


def put(at, files):
    for n, t in files.items(): (at / n).parent.mkdir(parents=True, exist_ok=True); (at / n).write_text(t)
    return at


git = lambda d, *a: subprocess.run(["git", "-C", str(d), "-c", "user.name=a", "-c", "user.email=a@b.c", "-c", "commit.gpgsign=false", *a], check=True, capture_output=True, text=True).stdout.strip()
try:
    # 一、三处取提交号：库里两笔，后一笔没动这个技能
    w = put(D / "库", {"skills/g/SKILL.md": "---\nname: g\ndescription: 试\n---\n", "别处.md": "1"}); git(w, "init", "-q", "-b", "main"); git(w, "add", "-A"); git(w, "commit", "-qm", "一"); first = git(w, "rev-parse", "HEAD")
    (w / "别处.md").write_text("2"); git(w, "commit", "-qam", "二"); last = git(w, "rev-parse", "HEAD"); at = w / "skills/g"; bare = put(D / "没有仓库/g", {"SKILL.md": "---\nname: g\ndescription: 试\n---\n"})
    gr, ls, rt = (mod(A / f"guided-learn/evals/scripts/{n}.py") for n in ("gate_regression", "lint_skill", "run_trigger_eval"))
    label = lambda h: {first: "动过它的那一笔", first[:7]: "动过它的那一笔", last: "仓库的 HEAD", last[:7]: "仓库的 HEAD"}.get(h, {None: "None"}.get(h, repr(h)))
    def lint(p): r = ls.run_lint(str(p), [], with_git=True); return next(v for k, v in (r if isinstance(r, dict) else r[0] if isinstance(r, tuple) else vars(r)).items() if "head" in k or "commit" in k)
    def trig(p):
        names = ("installed_copies", "claude_version", "masked_copy_info", "build_settings", "extra_args", "selection", "modes", "norm_label", "positive_controls")
        with unittest.mock.patch.multiple(rt, **{n: (lambda *a, **k: ((), ())) for n in names}):
            args = argparse.Namespace(skill_dir=str(p), skill_name="g", keep_hooks=0, budget_fraction=0, timeout=1, workers=1, runs=1, no_auto_memory=0, label="")
            return rt.prepare_context(args, {"claude_bin": "", "env": {}, "debug_controls": 0, "debug_all": 0})["skill"]["source_git_head"]
    for name, f in (("gate_regression.git_head", gr.git_head), ("lint_skill.run_lint", lint), ("run_trigger_eval.prepare_context", trig)):
        show(name, "状态×事件", "后一笔没动它：报动过它的那一笔，不报 HEAD", lambda: label(f(at)))
        show(name, "离谱输入", "不在 Git 仓库里", lambda: label(f(bare)))
        (w / ".git/HEAD").rename(w / ".git/x"); show(name, "某一步报错", ".git 坏了", lambda: label(f(at))); (w / ".git/x").rename(w / ".git/HEAD")
        with unittest.mock.patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired("git", 1)): show(name, "某一步报错", "git 超时", lambda: label(f(at)))
    # 二、_md_files
    km = mod(A / "vibe-video/tests/test_knowledge_map.py"); v = put(D / "v", {n: "x" for n in (km.KM_REL, "SKILL.md", "references/带 空格.md", "references/node_modules/p/a.md", ".temp/a.md", "assets/t.md")}); km.skill_root = lambda: v
    show("_md_files", "状态×事件", "没有 .git：照目录找", km._md_files)
    git(v, "init", "-q"); show("_md_files", "状态×事件", "有 .git、一份都没 add：也照目录找", km._md_files)
    git(v, "add", "SKILL.md", km.KM_REL, "references/带 空格.md"); show("_md_files", "状态×事件", "有 .git、加了三份：名字带中文和空格的不走样", km._md_files)
    (v / ".git/HEAD").unlink(); show("_md_files", "某一步报错", ".git 坏了：照目录找", km._md_files)
    with unittest.mock.patch.dict(os.environ, {"PATH": "/没有"}): show("_md_files", "某一步报错", "机器上没装 git：报错退出，跟以前一样，不会当成 0 份混过去", km._md_files)
    # 三、memo.stale
    memo = mod(S / "internalization/scripts/memo.py"); cmd = 'python3 "${CLAUDE_SKILL_DIR}/scripts/%s.py"\n'
    h = put(D / "家", {"SOUL.md": "", "skills/甲/SKILL.md": cmd % "a", "skills/甲/scripts/a.py": "", "skills/arsenal/乙/SKILL.md": cmd % "a", "skills/arsenal/乙/scripts/a.py": "", "skills/arsenal/乙/references/深/r.md": cmd % "a" + cmd % "b", "skills/arsenal/README.md": cmd % "a", "skills/README.md": cmd % "a"}); memo.HOME = h
    show("memo.stale", "状态×事件", "系部和法器各有好命令；乙里有一条坏的；两份不在技能里的说明也写了", lambda: list(memo.stale()))
    show("memo.stale", "离谱输入", "家里什么都没有", lambda: (setattr(memo, "HOME", D / "空"), list(memo.stale()))[1])
    # 四、run.py
    for what, body in (("过了、写了两行，一行不是法器的", "print('法器 x 没跑整套', file=sys.stderr); print('别的', file=sys.stderr)"), ("没换行就完了", "sys.stderr.write('法器 x 没跑整套')"), ("一行都没写", "pass"), ("打完就没过", "print('法器 x 跑了整套', file=sys.stderr); self.fail('x 没过')")):
        e = put(D / f"跑{len(what)}", {"test_x.py": f"import sys, unittest\nclass A(unittest.TestCase):\n    def test_a(self): {body}\nif __name__ == '__main__': unittest.main()\n"}); shutil.copy(S / "_evals/run.py", e)
        show("run.py", "状态×事件", what, lambda: (lambda r: (r.returncode, r.stdout.split("Traceback")[0][:150]))(subprocess.run([sys.executable, "-I", str(e / "run.py")], capture_output=True, text=True)))
finally: shutil.rmtree(D, ignore_errors=True)
