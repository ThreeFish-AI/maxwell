import pathlib, re, subprocess
NEG = "/Users/cm.huang/orca/workspaces/negentropy/converter-mineru"
a = subprocess.run(["git", "-C", NEG, "show", "72782cdb8:docs/.agents/issue.md"], capture_output=True, text=True, check=True).stdout.split("\n")
b = pathlib.Path("docs/.agents/issue.md").read_text().split("\n")
txt = lambda s: re.sub(r"\]\((?:[^()\s]|\([^()\s]*\))+\)", "", s).replace("[", "").replace("]", "")
link = re.compile(r"!?\[(?:[^\[\]]|\[[^\]]*\])*\]\(((?:[^()\s]|\([^()\s]*\))+)\)")
for n in (1735, 2036, 2975, 5269, 5271):
    new = b[n - 1]
    olds = [l for l in a if l[:40] == new[:40]]
    if not olds:
        print(n, "旧行未匹配"); continue
    kept = len(link.findall(new))
    gone = [m for m in link.findall(olds[0])]
    print(n, f"旧链接 {len(gone)} 新链接 {kept}:", [g.split("#")[0][-70:] for g in gone if g not in new][:4])
