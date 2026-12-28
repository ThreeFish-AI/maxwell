"""两种会出事的拆法：页面放到包外面、页面放进 static。看快照能不能照出来。"""
import pathlib, re, subprocess, sys, tempfile
G = pathlib.Path.cwd(); C = str(pathlib.Path(__file__).resolve().parents[4] / "checks/trial-split"); F = G / "src/coding/proxy/server/dashboard.py"
run = lambda *a: subprocess.run(["bash", f"{C}/box.sh", *a], cwd=G, capture_output=True, text=True); page = pathlib.Path(C, "page.html").read_bytes(); src = F.read_text()
i = src.index("_DASHBOARD_HTML"); j = src.index('"""', src.index('"""', i) + 3) + 3
for name, dest, expr in [("页面放到包外面", G / "assets/dashboard.html", "parents[4] / 'assets/dashboard.html'"), ("页面放进 static", F.parent / "static/dashboard.html", "parent / 'static/dashboard.html'")]:
    dest.parent.mkdir(exist_ok=True); dest.write_bytes(page); F.write_text(src[:i] + f"_DASHBOARD_HTML = (__import__('pathlib').Path(__file__).resolve().{expr}).read_text('utf-8')" + src[j:])
    a = run(".venv/bin/python", f"{C}/snapshot.py"); d = tempfile.mkdtemp(dir=G.parent / "scratch"); b = run("uv", "build", "--offline", "--wheel", "-q", "-o", d); w = next(pathlib.Path(d).glob("*.whl"), None); b = run(".venv/bin/python", f"{C}/snapshot.py", "--wheel", str(w)) if w else b
    print("==", name); [print("  ", t, "退出码", r.returncode, "|", ((r.stdout.strip() or r.stderr.strip()).splitlines() or ["没有输出"])[-1][:200]) for t, r in (("工作目录", a), ("wheel  ", b))]
    dest.unlink(); F.write_text(src)
