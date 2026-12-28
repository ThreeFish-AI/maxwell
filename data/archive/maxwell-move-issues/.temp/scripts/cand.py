import subprocess, re
NEG = "/Users/cm.huang/orca/workspaces/negentropy/converter-mineru"
VV = ".temp/vibe-video.git"
def show(repo, spec):
    return subprocess.run(["git", "-C", repo, "show", spec], capture_output=True, text=True).stdout.split("\n")
t = show(VV, "d11db38546:pipeline/README.md")
print("4460 d11db38546:", [(i + 1, l[:90]) for i, l in enumerate(t) if "装完检查" in l])
print(" 下一行:", t[183][:90])
t = show(NEG, "c9f8d70236:apps/negentropy-influence/pipeline/templates/video-skeleton/skeleton.toml")
print("4429 c9f8d70236 总行数", len(t), "| frozen 段:", next(i + 1 for i, l in enumerate(t) if l.startswith("frozen")), "-", next(i + 1 for i, l in enumerate(t) if i > 58 and l.startswith("]")))
