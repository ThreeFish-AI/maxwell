import pathlib, re, subprocess, difflib
NEG = "/Users/cm.huang/orca/workspaces/negentropy/converter-mineru"
a = subprocess.run(["git", "-C", NEG, "show", "72782cdb8:docs/.agents/issue.md"], capture_output=True, text=True, check=True).stdout
b = pathlib.Path("docs/.agents/issue.md").read_text()
strip = lambda t: re.sub(r"\]\(<?(?:[^()\s>]|\([^()\s]*\))+>?\)", "]()", t).split("\n")
x, y = strip(a), strip(b)
def entry(lines, i):
    for l in reversed(lines[:i + 1]):
        if m := re.match(r"## (I-\d+)", l):
            return m[1]
    return "开头"
tok = re.compile(r"[A-Za-z0-9_./-]+|.")
sm = difflib.SequenceMatcher(None, x, y, autojunk=False)
out = []
for op, i1, i2, j1, j2 in sm.get_opcodes():
    if op == "equal":
        continue
    if op == "replace" and i2 - i1 == j2 - j1:
        for k in range(i2 - i1):
            p, q = tok.findall(x[i1 + k]), tok.findall(y[j1 + k])
            parts = []
            for o, a1, a2, b1, b2 in difflib.SequenceMatcher(None, p, q, autojunk=False).get_opcodes():
                if o != "equal":
                    parts.append(("".join(p[a1:a2]), "".join(q[b1:b2])))
            out.append((entry(y, j1 + k), j1 + k + 1, parts))
    else:
        out.append((entry(y, max(j1, 0)), j1 + 1, [("\n".join(x[i1:i2]), "\n".join(y[j1:j2]))]))
print("旧行数", len(x), "新行数", len(y), "差异行/块", len(out))
for e, n, parts in out:
    print(f"--- {e} 新第 {n} 行, {len(parts)} 处")
    for old, new in parts:
        print(f"    [{old[:150]}] -> [{new[:150]}]")
