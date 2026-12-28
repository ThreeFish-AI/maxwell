import subprocess, re
NEG = "/Users/cm.huang/orca/workspaces/negentropy/converter-mineru"
VV = ".temp/vibe-video.git"
def show(repo, spec):
    return subprocess.run(["git", "-C", repo, "show", spec], capture_output=True, text=True).stdout
for c in ("f4189503ed", "d6f85304e6", "b3ad0acce4"):
    t = show(VV, f"{c}:pipeline/README.md")
    print("vv", c, "README 配置节:", sorted(set(re.findall(r"^\| `([a-z]+)\.[a-z_0-9]+", t, re.M))))
for repo, spec in ((VV, "b3ad0acce4:pipeline/PRON-GLOSSARY.md"), (NEG, "03459b74d6:apps/negentropy-influence/pipeline/PRON-GLOSSARY.md")):
    t = show(repo, spec)
    i = t.find("## 候选清单")
    print("==", spec.split(":")[0], "HANG2" in t, "候选清单:", " / ".join(l[:70] for l in t[i:].split("\n")[1:10] if l.strip()))
