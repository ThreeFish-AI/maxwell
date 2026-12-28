"""改钉之后逐条复核: 被引的那几行里有没有句子说的东西。"""
import importlib.util, pathlib
here = pathlib.Path(__file__).resolve().parent
def load(name):
    spec = importlib.util.spec_from_file_location(name, here / f"{name}.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
P = load("pick"); L = P.L
hits = {}
for i, m, p, rng in L.links():
    hits.setdefault((i - 1, p, rng), m[2])
for row in P.WANT:
    line, name, a, b, words = row
    found = [(p, ref) for (i, p, rng), ref in hits.items() if i == line and p.endswith(name) and rng == (a, b)]
    if not found:
        print("缺链接", line, name, a, b); continue
    p, ref = found[0]
    body = L.git("show", f"{ref}:{p}").split("\n")
    seg = "\n".join(body[max(0, a - 3):b + 2])
    miss = [w for w in words if w not in seg]
    mark = "ok " if not miss and len(body) >= b else "差 "
    if mark != "ok ":
        print(f"{mark}{line} {name}:{a}-{b} @{ref} 共{len(body)}行 缺={miss}")
print("核了", len(P.WANT), "条")
