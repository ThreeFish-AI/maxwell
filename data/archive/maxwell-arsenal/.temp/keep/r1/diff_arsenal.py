"""home.arsenal() 新旧对照：同一种摆法各问一遍，只该在「链接指进家里、那里没有 SKILL.md」时不一样。用法：diff_arsenal.py"""
import collections, importlib.util, itertools, os, pathlib, shutil, subprocess, sys, tempfile
sys.dont_write_bytecode = True
R = pathlib.Path(__file__).resolve().parents[3]; D = pathlib.Path(os.path.realpath(tempfile.mkdtemp(prefix="arsenal-diff-"))); sys.path[:0] = [str(R / "skills/influence/scripts"), str(R / "skills/internalization/scripts")]
def load(name, text): p = D / f"{name}.py"; p.write_text(text); s = importlib.util.spec_from_file_location(name, p); m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m); return m
F = "skills/internalization/scripts/home.py"; old = load("old_home", subprocess.run(["git", "-C", str(R), "show", f"fbcb5faf:{F}"], capture_output=True, text=True, check=True).stdout); new = load("new_home", (R / F).read_text())
LINKS = ("对", "没有", "断在别处", "指到老克隆", "拷贝", "指错成另一个"); HOMES = ("在", "没 SKILL.md", "整个没了"); SPOTS = (("在", "对"), ("在", "没有这个目录"))
n = collections.Counter(); odd = []
try:
    for i, (h, l1, l2) in enumerate(itertools.product(HOMES, LINKS, ("不建", *LINKS))):
        d = D / str(i); at = d / "home/skills/arsenal"; user = d / "user"
        for s in ("alpha", "beta"): (at / s).mkdir(parents=True); (at / s / "SKILL.md").write_text(f"---\nname: {s}\n---\n")
        clone = d / "老克隆/alpha"; clone.mkdir(parents=True); (clone / "SKILL.md").write_text("---\nname: alpha\n---\n")
        for place, how in ((".claude/skills", l1), (".agents/skills", l2)):
            if how == "不建": continue
            p = user / place; p.mkdir(parents=True); (p / "beta").symlink_to(at / "beta"); a = p / "alpha"
            if how == "拷贝": shutil.copytree(at / "alpha", a)
            elif how != "没有": a.symlink_to({"对": at / "alpha", "断在别处": d / "没有", "指到老克隆": clone, "指错成另一个": at / "beta"}[how])
        if h == "没 SKILL.md": (at / "alpha/SKILL.md").unlink()
        if h == "整个没了": shutil.rmtree(at / "alpha")
        got = []
        for m in (old, new): m.HOME, m.real_home = d / "home", lambda: user; got.append(m.arsenal())
        want = h != "在" and "对" in (l1, l2); n["不一样" if got[0] != got[1] else "一样"] += 1
        if (got[0] != got[1]) != want: odd.append((h, l1, l2, got))
        if want and (got[1][0] or got[1][1].count("那里读不到 SKILL.md") != (l1, l2).count("对")): odd.append(("点名不对", h, l1, l2, got[1]))
finally: shutil.rmtree(D, ignore_errors=True)
print(f"{sum(n.values())} 种摆法，新旧{dict(n)}；跟预期对不上的 {len(odd)} 种", *odd[:5], sep="\n")
