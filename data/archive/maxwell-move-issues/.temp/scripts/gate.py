import subprocess, tomllib
NEG = "/Users/cm.huang/orca/workspaces/negentropy/converter-mineru"
P = "apps/negentropy-influence/pipeline/templates/video-skeleton/skeleton.toml"
def show(repo, spec):
    return subprocess.run(["git", "-C", repo, "show", spec], capture_output=True, text=True).stdout
for name, repo, spec in (("改前 c9f8d70236~1", NEG, f"c9f8d70236~1:{P}"), ("修复 c9f8d70236", NEG, f"c9f8d70236:{P}"), ("现钉 vv b3ad0acce4", ".temp/vibe-video.git", "b3ad0acce4:pipeline/templates/video-skeleton/skeleton.toml")):
    d = tomllib.loads(show(repo, spec))["classes"]
    n = {k: len(v) if isinstance(v, list) else len(v.get("files", v)) for k, v in d.items()}
    gated = sum(v for k, v in n.items() if k != "seeded")
    fz = d["frozen"] if isinstance(d["frozen"], list) else d["frozen"].get("files", [])
    print(name, n, "受门(非 seeded)", gated, "| workspace.yaml 在 frozen:", "video/pnpm-workspace.yaml" in fz)
