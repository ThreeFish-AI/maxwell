import subprocess, re
VV = ".temp/vibe-video.git"
def git(*a):
    return subprocess.run(["git", "-C", VV, *a], capture_output=True, text=True).stdout
for c in [l for l in git("log", "--all", "--date-order", "--format=%h %ad", "--date=iso", "--abbrev=10", "--", "pipeline/README.md").split("\n") if l]:
    h = c.split()[0]
    t = git("show", f"{h}:pipeline/README.md").split("\n")
    hit = next(((i + 1, x) for i, x in enumerate(t) if "装完检查" in x), (0, ""))
    print(c[:27], "行", hit[0], "旧写法" if "`cd video && pnpm install --ignore-workspace`（必须" in hit[1] else "勿加", "| main 上" if subprocess.run(["git", "-C", VV, "merge-base", "--is-ancestor", h, "main"]).returncode == 0 else "| 不在 main")
