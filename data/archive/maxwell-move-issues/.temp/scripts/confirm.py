import subprocess, re
NEG = "/Users/cm.huang/orca/workspaces/negentropy/converter-mineru"
P = "apps/negentropy-influence/pipeline"
def show(c, f):
    return subprocess.run(["git", "-C", NEG, "show", f"{c}:{P}/{f}"], capture_output=True, text=True).stdout.split("\n")
def out(title, c, f, idx=None, pat=None, w=170, limit=8):
    print(f"== {title} [{c}]")
    L = show(c, f)
    hits = [(i + 1, l) for i, l in enumerate(L) if (idx and i + 1 in idx) or (pat and re.search(pat, l))]
    for n, l in hits[:limit]:
        print(f"  {n}: {l[:w]}")
out("4460", "c9f8d70236", "README.md", idx=range(160, 162))
out("4429 frozen 段", "c9f8d70236", "templates/video-skeleton/skeleton.toml", idx=range(56, 67), limit=12)
out("4093", "12ddf1f4f", "README.md", idx=(73, 108, 124), w=200)
out("4091", "12ddf1f4f", "VOICE-CLONING.md", pat=r"^## |推荐位|推荐档|me-bright\.wav", limit=12, w=140)
