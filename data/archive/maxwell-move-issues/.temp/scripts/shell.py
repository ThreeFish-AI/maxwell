"""无行号的旧仓链接：钉住版本比条目完成日版本缩水太多的，或链接文字点名的符号不在里面的。"""
import importlib.util, pathlib, re, urllib.parse
spec = importlib.util.spec_from_file_location("L", pathlib.Path(__file__).with_name("aim_lib.py"))
L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L)
size = {}
def body(ref, p):
    if (ref, p) not in size:
        size[ref, p] = L.git("show", f"{ref}:{p}")
    return size[ref, p]
for book in ("docs/.agents/issue.md", "docs/.agents/pdf-harness-engineering-parity.md"):
    lines = pathlib.Path(book).read_text().split("\n")
    info = L.entries(lines)
    for i, l in enumerate(lines, 1):
        for m in L.LINK.finditer(l):
            text, ref, p, a, b = m.groups(); p = urllib.parse.unquote(p)
            if L.cited(text, l[m.end():m.end() + 40], a, b) or p.endswith((".md", ".json", ".yml", ".yaml", ".toml", ".lock", ".png", ".mmd", ".html")):
                continue
            src = body(ref, p); n = src.count("\n")
            entry, date = info.get(i, ("head", None))
            then = L.git("log", "291b2f864c", f"--before={date}T23:59:59+08:00", "-1", "--format=%h", "--", p).strip() if date else ""
            fresh = not then
            if fresh and date:
                after = L.git("log", "291b2f864c", f"--after={date}T23:59:59+08:00", "--format=%h", "--", p).split()
                then = after[-1] if after else ""
            m_then = body(then, p).count("\n") if then else 0
            words = set(re.findall(r"`([A-Za-z_]\w{4,})(?:\(\))?`", text)) | set(re.findall(r"::([A-Za-z_]\w+)", text))
            gone = [w for w in words if not re.search(rf"\b{re.escape(w)}\b", src)]
            if fresh and ((n < 0.6 * m_then and n < 150) or n < 30 or gone):
                print(f"{book[-9:]}:{i} {entry} {date} {p.rsplit('/', 1)[-1]} 钉={ref[:9]}({n}行) 当时={then}({m_then}行) 缺={gone}\n    {l[max(0, m.start()-60):m.start()]}【{text[:60]}】{l[m.end():m.end()+90]}")
