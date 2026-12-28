import subprocess, sys, re
NEG = "/Users/cm.huang/orca/workspaces/negentropy/converter-mineru"
VV = ".temp/vibe-video.git"
ROOT = {"neg": (NEG, "apps/negentropy-influence/pipeline/"), "vv": (VV, "pipeline/")}
def git(repo, *a):
    return subprocess.run(["git", "-C", repo, "-c", "core.quotePath=false", *a], capture_output=True, text=True, errors="replace").stdout
def versions(which, rel):
    repo, pre = ROOT[which]
    refs = ["--remotes"] if which == "neg" else ["--all"]
    seen = []
    for l in git(repo, "log", *refs, "--date-order", "--reverse", "--format=%h %ad", "--date=short", "--abbrev=10", "--", pre + rel).split("\n"):
        if l:
            c, d = l.split()
            t = git(repo, "show", f"{c}:{pre}{rel}")
            if t:
                seen.append((c, d, t))
    return seen
def probe(rel, pats, which=("neg", "vv")):
    for w in which:
        vs = versions(w, rel)
        rows = []
        for c, d, t in vs:
            rows.append((c, d, tuple(bool(re.search(p, t, re.M)) for p in pats)))
        print(f"[{w}] {rel}: {len(vs)} 版")
        prev = None
        for i, (c, d, k) in enumerate(rows):
            if k != prev or i == len(rows) - 1:
                print("    ", c, d, "".join("1" if x else "0" for x in k))
                prev = k
if __name__ == "__main__":
    probe(sys.argv[1], sys.argv[2:])
