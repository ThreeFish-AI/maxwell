import subprocess, tomllib, re
NEG = "/Users/cm.huang/orca/workspaces/negentropy/converter-mineru"
VV = ".temp/vibe-video.git"
def show(repo, spec):
    return subprocess.run(["git", "-C", repo, "show", spec], capture_output=True, text=True).stdout
def frozen(text):
    d = tomllib.loads(text)
    for k, v in d.items():
        if k == "frozen":
            return v if isinstance(v, list) else v.get("files")
        if isinstance(v, dict) and "frozen" in v:
            x = v["frozen"]
            return x if isinstance(x, list) else x.get("files")
    return None
P = "apps/negentropy-influence/pipeline/templates/video-skeleton/skeleton.toml"
prev = None
for l in subprocess.run(["git", "-C", NEG, "log", "--remotes", "--date-order", "--reverse", "--format=%h %ad", "--date=short", "--abbrev=10", "--", P], capture_output=True, text=True).stdout.split("\n"):
    if not l:
        continue
    c, d = l.split()
    t = show(NEG, f"{c}:{P}")
    f = frozen(t) if t else None
    if f is not None:
        print("neg", c, d, "frozen", len(f), "含 workspace.yaml" if any("pnpm-workspace" in x for x in f) else "")
t = show(VV, "b3ad0acce4:pipeline/templates/video-skeleton/skeleton.toml")
f = frozen(t)
print("vv b3ad0acce4 frozen", len(f), "含 workspace.yaml" if any("pnpm-workspace" in x for x in f) else "")
