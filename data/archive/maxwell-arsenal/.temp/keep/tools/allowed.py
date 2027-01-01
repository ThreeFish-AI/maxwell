"""公开扫描的输出跟约定写死的名单逐条对：allowed.py <扫描输出> [ci]。多一条、少一条都退出 1。ci 时再多 17 张图。"""
import re, sys
text = open(sys.argv[1], encoding="utf-8").read(); ci = "ci" in sys.argv[2:]
V, G = "skills/arsenal/vibe-video", "skills/arsenal/guided-learn/assets/architecture"
nest = lambda names, ext: {f"{V}/docs/diagrams/{n}/{n}{e}" for n in names for e in ext}
both, dark = ["anatomy--workflow", "modeling-experience--loop", "pipeline-layers", "prose-refinement--passes"], ["indextts--reference-audio", "indextts--synthesis-flow", "voice-cloning--architecture"]
pages = nest(both + dark, [".html"]) | {f"{G}/{n}.html" for n in ("dual-agent-adversarial-protocol", "rsi-self-improvement-hook", "six-phase-autonomous-pipeline")}
pics = nest(both, ["-dark.png", "-light.png"]) | nest(dark, ["-dark.png"]) | {f"{V}/assets/quickstart/hello-video.gif", *(f"{G}/{n}-{t}.png" for n in ("dual-agent-adversarial-protocol", "six-phase-autonomous-pipeline") for t in ("dark", "light")), f"{G}/rsi-self-improvement-hook-dark.png"}
assert (len(pages), len(pics)) == (10, 17)
want = {(p, "没扫") for p in pages | (pics if ci else set())} | {("skills/arsenal/guided-learn/evals/outcome/injection/paper/claims_clean.json:182", "不该公开的措辞")}
got = [(m[1] + (m[2] or ""), m[3]) for m in re.finditer(r"(?m)^(?:.*?Z )?(\S+?)@[0-9a-f]{7,40}(:\d+)?  (\S+)  ", text)]
got += [(m[1], "没扫") for m in re.finditer(r"(?m)^(?:.*?Z )?([^\s@]+)  没扫  图片、音视频", text)]  # CI 上的图片行不带提交号
said = re.search(r"有 (\d+) 份没扫", text); unread = sum(k == "没扫" for _, k in got)
if said and int(said[1]) != unread: sys.exit(f"它自己说 {said[1]} 份没扫，这里只认出 {unread} 份")
print(f"扫出 {len(got)} 条，约定 {len(want)} 条"); more, less = [g for g in got if g not in want], sorted(want - set(got))
[print("多出来：", *g) for g in more]; [print("没看到：", *g) for g in less]; print("一条不多，一条不少" if not more and not less and len(got) == len(want) else "对不上"); sys.exit(bool(more or less or len(got) != len(want)))
