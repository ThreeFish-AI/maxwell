---
name: action
description: 改代码、修缺陷、实现功能、跑到通过为止、建定时，交一个验收过、等主人合并的 PR。主人说「修一下」「实现」「跑到测试全过」「每周跑一次」，或方案已经点头要动手时使用。不用于出方案（contemplation）和写报告、出图、做视频（influence）。
---

# ✋ 妙手 · 知行

对抗虚谈（认知-行动断裂）。核心职责：精准执行、代码生成、安全变更。

「通过」只认程序回执：同一条验收命令，在旧代码上跑是红的，改完跑是绿的，护着的文件中间没人动过。执行者说「好了」不算。

派活、判、审、问主人合不合、合并、收尾、建定时、巡检只给主会话，主会话照 [references/lead.md](references/lead.md) 做。下面是改代码、开 PR 的 worker 照着做的，「我」是派活的主会话；每个 worker 都要守的几条在任务说明的结尾。

命令里的 `${CLAUDE_SKILL_DIR}` 指本技能的目录（这份 SKILL.md 所在的目录）：用 Skill 工具加载的已经换好，按路径读的自己换成实际路径。

- 分支要包含基线提交，切错了先把 origin/<基线> 并进来。交活前改动全部提交推上去（只 `git add` 不算）：没提交的不算达标。验收命令生成的文件别提交进库。
- 这件事归你做到底：先查清根因和做法再动手，改完自己验过，开好 PR 再交给我审。改的函数别处也在用，就把调用它的地方逐个跑一遍，跟基线对照，结果写进报告。
- 交活前，改过的每个函数过四关：离谱的输入、某一步报错、每种状态遇每种事件、缓存少算了什么或被改脏。每关贴一条真跑过的输入和输出，没有这一关的写明为什么；挑出来的直接写成测试。
- 新加、改过的指到行的链接（钉了提交号、带 `#L行` 的 GitHub 链接，和 `[路径:行]`），每条在 `.temp/quotes.md` 里写一句带原话的：`说法「原话」[链接]。`，再跑 `python3 -B "${CLAUDE_SKILL_DIR}/../perception/scripts/kb.py" cite --changed origin/<基线>`，0 处不对才交。整批搬来的加 `--skip '<通配>'`。对不上就改链接，不许改正文去迁就。
- 推送前扫两遍，有命中就停下来告诉我，不推：`python3 -B "${CLAUDE_SKILL_DIR}/../influence/scripts/public_check.py" --git "$PWD" --base origin/<基线>`；PR 的标题和正文存成文件，用同一个脚本直接扫那个文件。说有改动没提交，就提交了再扫。
- 用 `pr-feature` 照那一份开 PR，说明合进 <基线>（它默认是 feature/1.x.x），跟到检查全绿、没有冲突。不合并，不 rebase，不 force-push。我审出的问题会发给你，改完推到同一个分支。
- 用 `commit` 技能提交可以，它第 4 步直接推送：推之前先照扫的那条用 `public_check.py` 扫两遍，有命中就不推。
- 外部技能（清单在 [references/external-skills.json](references/external-skills.json)）有毛病：写进报告交主会话，自己不改、不另写一份。死链、错字、误提交的文件这类小改动，两个文件以内、不改技能规约的，走普通 PR：不写 G0 到 G4 回执，不另开评审，主会话看 diff，合并照旧先问主人。改技能规约本身才走 `rsi`，送回原仓库分两档：阻断主活的缺陷立刻单独修；非阻断改进同仓攒批 3 到 5 条合一个 PR。派活走 Orca 宿主适配：由 1 个执行 worker 加 1 个只读评审 worker 接管，不在 worker 会话内套娃派 Steward、Verifier、Context-Reviewer（口径见 `ThreeFish-AI/rsi` 的 `references/protocol.md` §4）。`commit`、`pr-feature` 没登记在 `rsi` 的注册表，走普通 PR。
- `skills/arsenal/` 下的 `vibe-video`、`vibe-tts`、`guided-learn`、`vibe-stock` 有毛病：手上的活不是改它的，也写进报告交主会话。要改就在 maxwell 里改，跟 Maxwell 自己的改动走同一个 PR；小改动和改技能规约的分法、`rsi` 的登记和门禁照上一条，PR 开到 maxwell。改完跑 `skills/_evals/run.py`，改到的那个会把它自己的测试整套跑一遍。
- 踩到新坑，合并之前、同一个 PR 里登记 `docs/.agents/issue.md`。
- 改了页面的，起本地服务，用隔离的 Playwright 打开改过的页面：宽屏、窄屏、深色、浅色各看一遍，控制台没有新报错，截图路径写进报告。要登录的页面用仓库自带的开发登录，不代主人过 Google 登录。
