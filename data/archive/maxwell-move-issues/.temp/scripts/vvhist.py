import subprocess, tomllib
VV = ".temp/vibe-video.git"
def git(*a):
    return subprocess.run(["git", "-C", VV, *a], capture_output=True, text=True).stdout
for rel, probe in (("pipeline/templates/video-skeleton/skeleton.toml", "gate"), ("pipeline/README.md", "line")):
    res = {}
    cs = [l for l in git("log", "--all", "--format=%h", "--abbrev=10", "--", rel).split("\n") if l]
    for c in cs:
        t = git("show", f"{c}:{rel}")
        if not t:
            continue
        if probe == "gate":
            d = tomllib.loads(t)["classes"]
            k = sum(len(v) if isinstance(v, list) else len(v.get("files", v)) for n, v in d.items() if n != "seeded")
        else:
            l = next((x for x in t.split("\n") if "装完检查" in x), "")
            k = "勿加" if "勿加" in l else ("带--ignore-workspace" if "--ignore-workspace`（必须" in l else l[:40])
        res.setdefault(k, []).append(c)
    print(rel.rsplit("/", 1)[-1], len(cs), "版:", {k: (len(v), v[-1]) for k, v in res.items()})
