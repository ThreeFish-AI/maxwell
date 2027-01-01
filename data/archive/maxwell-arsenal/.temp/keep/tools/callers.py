"""改过的函数，拿它们的调用方跟基线对照：callers.py <工作区> <临时目录>。基线是 origin/main 的脚本，两边喂同一份文件树（origin/main 的全部文件），只读。"""
import contextlib, importlib.util, io, os, pathlib, subprocess, sys
sys.dont_write_bytecode = True
ROOT, D = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve()
def export(ref, to):
    to.mkdir(parents=True); p = subprocess.Popen(["git", "-C", str(ROOT), "archive", ref], stdout=subprocess.PIPE); subprocess.run(["tar", "-x", "-C", str(to)], stdin=p.stdout, check=True); assert not p.wait(); return to
def mods(tree, tag):
    out = {}
    for n in ("home", "repo", "memo"):
        for k in ("home", "repo", "memo"): sys.modules.pop(k, None)
        sys.path[:0] = [str(tree / "skills/internalization/scripts"), str(tree / "skills/influence/scripts")]
        spec = importlib.util.spec_from_file_location(n, tree / f"skills/internalization/scripts/{n}.py"); m = importlib.util.module_from_spec(spec); sys.modules[n] = m; spec.loader.exec_module(m); out[n] = m
        del sys.path[:2]
    return out
old, new = export("origin/main", D / "old"), export("HEAD", D / "new")
tracked = {"origin/main": old, "HEAD": new}
res = {}
for tag, tree in (("老脚本", old), ("新脚本", new)):
    for data, at in tracked.items():
        m = mods(tree, tag)
        for x in m.values():
            if hasattr(x, "HOME"): x.HOME = at
            if hasattr(x, "home"): x.home.HOME = at
        names = subprocess.run(["git", "-C", str(ROOT), "ls-tree", "-rz", "--name-only", data], capture_output=True, text=True).stdout.split("\0")[:-1]
        with contextlib.redirect_stdout(io.StringIO()):
            res[tag, data] = {"留底收的（home.files）": {str(n) if not isinstance(n, pathlib.Path) else n.relative_to(at).as_posix() for n in m["home"].files()}, "查语法（home.scripts）": {str(m["home"].scripts()).replace(str(at), "<家>")},
                              "不推的（repo.never）": {n for n in names if m["repo"].never(n)}, "对不上的命令（memo.stale）": set(m["memo"].stale())}
for data in tracked:
    print(f"== 喂 {data} 的文件树")
    for k in res["新脚本", data]:
        a, b = res["老脚本", data][k], res["新脚本", data][k]; gone, more = sorted(a - b), sorted(b - a)
        print(f"{k}：老 {len(a)}，新 {len(b)}，" + ("一样" if a == b else f"只有老的有 {len(gone)}：{gone[:3]}；只有新的有 {len(more)}：{more[:3]}")[:600])
