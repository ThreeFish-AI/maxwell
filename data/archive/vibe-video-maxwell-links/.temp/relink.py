import pathlib, sys

N = "https://github.com/ThreeFish-AI/negentropy"
M = "https://github.com/ThreeFish-AI/maxwell"
L = M + "/blob/main/docs/.agents/issue.md"
OM = N + "/blob/master/docs/.agents/issue.md"
OF = N + "/blob/feature/1.x.x/docs/.agents/issue.md"
R160 = "/docs/research/video-production/160-video-motion-modeling-web-visual-tooling.md"
R257 = "/docs/research/video-production/257-moneyprinterturbo.md"
PIN208 = "c7e59d5e35bc4430c535d944cf988fa1b2f26ee3"

E = []  # (file, line, old, new, count)
def e(f, line, old, new, count=1):
    E.append((f, line, old, new, count))

I = "docs/.agents/issue.md"
e(I, 3, f"[negentropy 的台账]({OM})", f"[negentropy 的台账]({L})")
e(I, 268, f"[negentropy#1173]({N}/pull/1173)", "negentropy 的 PR #1173")
e(I, 268, "negentropy 的 PR #1173 处理", "negentropy 的 PR #1173 处理")
e(I, 268, "（内容侧记录见 negentropy ISSUE-199）", f"（内容侧记录见 [negentropy ISSUE-199]({L}#I-199)）")
e(I, 306, f"[ISSUE-200]({N}/pull/1174)，PR [#1174]({N}/pull/1174)", f"[ISSUE-200]({L}#I-200)，PR #1174")
e(I, 396, f"[negentropy#1176]({N}/pull/1176)", "negentropy 的 PR #1176")
e(I, 466, f"[negentropy ISSUE-201]({OM})", f"[negentropy ISSUE-201]({L}#I-201)")
e(I, 485, f"[negentropy ISSUE-202]({OM})", f"[negentropy ISSUE-202]({L}#I-202)")
e(I, 500, f"上游台账 {OM} ）", f"上游台账 {L} ）")
e(I, 964, f"<{N}/blob/28eb49ee98251a1853fe5803e0414b9a47591d27/docs/.agents/issue.md#I-208>",
  f"<{M}/blob/{PIN208}/docs/.agents/issue.md#I-208>")
e(I, 985, f"ISSUE-179 活数据教训：<{OM}>", f"ISSUE-179 活数据教训：<{L}#I-179>")
e(I, 994, f"<{OF}>（分支 feature/1.x.x）", f"<{L}#I-207>（原分支 feature/1.x.x）")
e(I, 1009, f"<{OF}>（分支 feature/1.x.x）", f"<{L}#I-204>（原分支 feature/1.x.x）")
e(I, 1026, f"<{OM}>（分支 master）", f"<{L}#I-181>（原分支 master）")
e(I, 1041, f"<{OF}>（分支 feature/1.x.x）", f"<{L}#I-205>（原分支 feature/1.x.x）")
e(I, 1056, f"<{OF}>（分支 feature/1.x.x）", f"<{L}#I-206>（原分支 feature/1.x.x）")
e(I, 2347, OF + "#", L + "#", 3)

F = "references/01-source-extraction.md"
e(F, 74, f"[claude-code-explained-video]({N}/blob/1998183a7a23e32f9ae69d1ef392f0e7e66309ef/apps/negentropy-influence/episodes/claude-code-explained-video/research/source-notes.md)",
  "claude-code-explained-video")
e(F, 81, f"[ISSUE-162]({OM})", f"[ISSUE-162]({L}#I-162)")
e(F, 282, f"> 规格落地：[source-map/]({N}/blob/master/apps/negentropy-influence/source-map/)（首例 [claude-code-explained]({N}/blob/master/apps/negentropy-influence/source-map/claude-code-explained.md)；工作区落点 `$W/source-map/`）。",
  "> 规格落地：工作区落点 `$W/source-map/`，每个系列一对同名文件（首例是 claude-code-explained 系列）：机器读的 `<series-id>.toml` 和人读的 `<series-id>.md`。TOML 顶层写 `seriesId` / `repo` / `rawBase` / `siteBase` / `license`；每个钉一条 `[[pin]]`（`ref`、`readmeFile`、可选 `codeFile`、覆盖的集号 `episodes`），每章一条 `[[chapter]]`（目录名 `id`、台账名前缀 `slug`、归属集 `episode`、站点路径 `sitePaths`，没有站点页的章用 `note` 写明原因）。")

for line, n in ((227, "I-217"), (229, "I-234"), (231, "I-256")):
    e("references/05-prose-refinement.md", line, f"{OF}#{n}", f"{L}#{n}")

e("references/08-remotion-implementation.md", 70,
  f"[claude-code-memory-video]({N}/blob/feature/1.x.x/apps/negentropy-influence/episodes/claude-code-memory-video/video/src/components/motifs.tsx) `Terminal`",
  "claude-code-memory-video 的 motifs.tsx `Terminal`（暂无公开链接；打字机逐字流出本仓有 [useReveal](../assets/video-skeleton/video/src/motion/hooks.ts)）")

F = "references/INDEXTTS-2.5-ADVANCED.md"
e(F, 99, f"[issue.md ISSUE-164]({OM})", f"[issue.md ISSUE-164]({L}#I-164)")
e(F, 147, f"[ISSUE-192]({OM})", f"[ISSUE-192]({L}#I-192)")

F = "references/PIPELINE.md"
e(F, 272, f"[ISSUE-175]({OM})", f"[ISSUE-175]({L}#I-175)")
e(F, 274, f"[ISSUE-076]({OM})", f"[ISSUE-076]({L}#I-076)")
e(F, 282, f"{N}/blob/master{R160}", f"{M}/blob/main{R160}")

e("references/VOICE-CLONING.md", 479, f"[ISSUE-192]({OM})", f"[ISSUE-192]({L}#I-192)")
e("docs/research/dependency-policy-and-asset-tools.md", 79, f"{N}/blob/master{R160}", f"{M}/blob/main{R160}")

F = "docs/research/moneyprinterturbo-mapping.md"
e(F, 3, f"[精读 257]({N}/pull/1253)", f"[精读 257]({M}/blob/main{R257})")
e(F, 97, f"[MoneyPrinterTurbo 精读与通俗拆解]({N}/pull/1253)", f"[MoneyPrinterTurbo 精读与通俗拆解]({M}/blob/main{R257})")
e(F, 97, "合并后位于该仓 `", "位于 maxwell 仓 `")

e("README.md", 181, f"[ThreeFish-AI/negentropy]({N})", "ThreeFish-AI/negentropy")
e("CHANGELOG.md", 72, f"[#1226]({N}/pull/1226)", f"[#1226]({L}#I-246)")
e("CHANGELOG.md", 239, f"[ThreeFish-AI/negentropy]({N})", "ThreeFish-AI/negentropy")

files = {}
bad = []
for f, line, old, new, count in E:
    lines = files.setdefault(f, pathlib.Path(f).read_text(encoding="utf-8").split("\n"))
    got = lines[line - 1].count(old)
    if got != count:
        bad.append(f"{f}:{line} expected {count} got {got}: {old[:80]}")
        continue
    lines[line - 1] = lines[line - 1].replace(old, new)
if bad:
    sys.exit("\n".join(bad))
for f, lines in files.items():
    pathlib.Path(f).write_text("\n".join(lines), encoding="utf-8")
print(len(E), "edits in", len(files), "files")
