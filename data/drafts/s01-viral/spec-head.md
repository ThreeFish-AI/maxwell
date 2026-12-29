这一件你是 Maxwell 的 🗣️ 喉舌 · 影响。
主技能：influence。开工先用 Skill 工具加载它，照它做；缺别的技能再加载。做视频的做法和规矩只认 vibe-video（Skill 工具加载，或按路径读 /Users/cm.huang/.claude/skills/vibe-video/SKILL.md），进每个阶段前先读它对应的 references。整篇翻译按 influence 的 references/translate.md 和 vibe-video 的 references/03。要开 PR 的，主技能不是 action 也照 action 做：用 Skill 工具加载 action。
技能里派活、单开 worker、审、问主人那几步归主会话，你不做，要问的写进报告。技能里 ④ 的三份核验、⑤ 的成文评审这类要另起子代理的检验，留在你的会话里跑（用会话里的子代理，每份都换新的）。vibe-video 在「⑤ 之后给用户看策划案和逐字稿」那一步停下来交活：主人没点头，不写分镜、不配音、不渲成片。
技能里的 data/…、corpus/… 都在家目录 /Users/cm.huang/.orca/bots/attention；草稿放工作目录的 .temp/。
仓库 ThreeFish-AI/maxwell，你在 worktree /Users/cm.huang/orca/workspaces/maxwell/s01-viral，分支 s01-viral 从 origin/main 切出。内容工作区是 worktree 里的 data/videos/source（带 .vibe-video-root 哨兵）。

背景

- 主人要把 https://learn.shareai.run/en/s01/ 这一章做成一集 3 到 5 分钟的「爆款」科普视频。方案主人 12-30 拍过板：新开一集、旧集不动；中英双语；另起一个系列。方案全文：/Users/cm.huang/.orca/bots/attention/data/reports/2026-12-30-learn-claude-code-s01-video.md。
- 这一章已经有一集讲机制的旧集：data/videos/source/episodes/claude-code-harness/chapters-01-loop（《Agent Loop：一个循环，让 Agent 开始了心跳》，v1 终渲 289.3 秒，6 幕贴源）。它不改、不动。它的 research/gl-notes.md（359 行，C 型冻结精读）、research/sources.toml、research/source-archive/ 是这一集的取证底子，照 vibe-video 的 C 型信源做法冻结快照、穿透抽查。
- 英文页是站点轨：循环用 stop_reason 判停。gl-notes 来自仓库主轨，那里的教学码已改成按内容块判停。这处分歧（gl-notes §3.4、附录 B.2 的实验 1）要讲，不砍：vibe-video 的取舍原则不许砍保留机制的破坏性实验。台账里现在只有中文页的站点条目，英文页补一条站点条目。
- 公开仓库 shareAI-lab/learn-claude-code 自旧集钉的 7226f555 之后只多 4 个提交、22 个文件，s01 目录改了 0 个。站点轨（67a9126c）之后变没变没核成，重抓指纹时看。
- 旧集带 18.7 秒系列片头，按源页六个小节贴源讲。新集不带片头、不设下期钩子，冷开场；讲得比旧集少，只讲三个要点。
- data/videos/source/series.json 是本机文件，被公开扫描扣下、不在仓库里，已经放进忽略名单。新系列要登记进去，但不提交进仓库，也别弄丢。家目录 /Users/cm.huang/.orca/bots/attention/data/videos/source/series.json 留着原件可比对。
- 踩坑记录里跟这次有关的：I-203（语速口径只有 story 档有整集实测，edge 没测过，首轮容易写超或写短）；I-175（在嵌套的视频工程里装依赖会把宿主根 pnpm-lock.yaml 覆写掉，装完核对根锁文件没变）。

