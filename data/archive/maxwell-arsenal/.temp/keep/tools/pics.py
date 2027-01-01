"""约定里点名的 17 张图和 10 份图页，从老仓库的临时克隆原样拷过来。"""
import pathlib, shutil, sys
src, dst = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
both = lambda base, names: [f"{base.format(n=n)}-{side}.png" for n in names for side in ("dark", "light")]
dark = lambda base, names: [f"{base.format(n=n)}-dark.png" for n in names]
D, A = "docs/diagrams/{n}/{n}", "assets/architecture/{n}"
want = {"vibe-video": ["assets/quickstart/hello-video.gif", *both(D, ["anatomy--workflow", "modeling-experience--loop", "pipeline-layers", "prose-refinement--passes"]), *dark(D, ["indextts--reference-audio", "indextts--synthesis-flow", "voice-cloning--architecture"]),
                       *(D.format(n=n) + ".html" for n in ["anatomy--workflow", "modeling-experience--loop", "pipeline-layers", "prose-refinement--passes", "indextts--reference-audio", "indextts--synthesis-flow", "voice-cloning--architecture"])],
        "guided-learn": [*both(A, ["dual-agent-adversarial-protocol", "six-phase-autonomous-pipeline"]), *dark(A, ["rsi-self-improvement-hook"]), *(A.format(n=n) + ".html" for n in ["dual-agent-adversarial-protocol", "six-phase-autonomous-pipeline", "rsi-self-improvement-hook"])]}
got = []
for name, paths in want.items():
    for p in paths:
        to = dst / "skills/arsenal" / name / p; to.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(src / name / p, to); got.append(to)
print(sum(p.suffix != ".html" for p in got), "张图", sum(p.suffix == ".html" for p in got), "份图页"); print("\n".join(str(p.relative_to(dst)) for p in got))
