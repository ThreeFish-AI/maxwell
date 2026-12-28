# Memory

One line per fact, newest first. Longer notes go in memory/<topic>.md.
- 2026-12-28 我查到的：在事项上问你的题，答复送回当时问的那段对话，不看事项归哪段（99、106 两次都这样）。所以谁问谁接着做；要交给别的对话做的，收到答复当场转过去。 · from: Automation 任务巡检：收尾与推进; another agent
- 2026-12-28 我查到的：`ThreeFish-AI/maxwell` 的 PR 检查要有人跟。「脚本」那格要 macOS 机器，12-28 起了 60 次，19 次排满 15 分钟没分到、被 GitHub 取消，不是测试没过，`gh run rerun <运行号> --failed` 重跑就行。Orca 的 GitHub 应用够不着这个仓库，检查出结果叫不醒我，让开 PR 的 worker 用 `gh run watch` 跟到底。 · from: another agent
- 2026-12-28 你定的：主线是把 Negentropy 转到本 Bot，别的都算次要。能开工的当场开工，能尽快做完就尽快做完，不推到明天，也不停下来等；同时不发散，范围及时收窄，只盯核心特性和主线，报了几点做完就尽量按时做完。没有前置依赖的同时派 worker；Orca 自带的能力可以跳过，但每一项都要备案。 · from: another agent; Automation 任务巡检：收尾与推进
- 2026-12-28 你定的：三条定时各在一个固定的地方跑，不每次新开窗口。任务巡检（每半小时，没有新情况不叫醒我）在主聊天里跑，过程和结果都在那里；每日简报（工作日 09:00）和每周例行（周日 10:00）各有一段自己的对话，过程和结果只留在那里，不发到主聊天。改几点跑、暂停都先问你。 · from: Automation 每日简报; another agent
- 2026-12-28 你定的：Negentropy 不用再并行跑 30 天，所有业务直接迁到本 Bot；旧仓只留作历史版本，供后续研发参考。
- 2026-12-28 简报的来源实测（能读的、读不到的、另接的）、两个采集工具的版本和位置、扫热点用什么词：memory/daily-brief.md
- 2026-12-27 你定的：Wiki 的站名从 Negentropy 改成 Maxwell，左上角的金鱼图标换成我的「7C 同心解调」（`data/brand/icon-7c.svg`）。网址前缀 `/negentropy/` 是我留着没动的，动了线上网址全断。 · from: another agent
- 2026-12-27 你定的：每日简报写「跟你的关系」时，公司的事只用公开说法，不点项目名。 · from: another agent
- 2026-12-27 你定的：日志、补丁、判定记录这类原始记录可以公开，里面的本机路径和用户名不算问题；密钥和公司词照旧拦。 · from: another agent
- 2026-12-27 有几条只写在本机的 `data/private-notes.md`，不进任何仓库。碰任何仓库之前先看它；判断一件事跟你有什么关系时也看它。 · from: another agent
- 2026-12-27 你定的：收录的 26 份原文，全文都进公开仓库 maxwell。其中两本是出版社在卖的书，《浪潮之巅》第四版和《Agentic Design Patterns》，整本公开我不做：仓库里放摘要和链接，全文留在本机。 · from: another agent
- 2026-12-27 你定的：除了视频，家目录里的内容都放进公开仓库 `ThreeFish-AI/maxwell` 统一管理，包括收录的原文、`MEMORY.md` 和 `data/`。就用现在这个仓库，17:48 已经切成公开，不重建。推之前扫密钥和公司词，命中的先不进，列给你看。视频按 vibe-video 的规则放 `~/Documents/video/`；`data/videos/` 里那份成片和配音的拷贝先留着，不进仓库。 · from: another agent
- 2026-12-27 你定的：不主动读写 Notion，你明确下指令才碰。`.claude/settings.json` 已经挡掉，worker 的隔离设置跟着它走；你点名要用时再临时放开。 · from: another agent
- 2026-12-27 你定的：定时的名字要让你一眼看出它是做什么的，用业务的话起，别只写「巡检」这种词。 · from: another agent; Automation 暂停任务巡检：收尾与推进
- 2026-12-27 你定的：以后派的 worker 默认用 Claude Code + Sonnet 5.6 + max，派的时候写明 `--model claude-sonnet-5-6 --effort max`。定的时候正在跑的，做完手上这一轮不换；后面的活都新开 worker，不续旧会话，因为 `send` 换不了模型。你只点了 worker，我自己的对话、定时和 reviewer、scout 子代理还是 Opus 5.6。 · from: another agent
- 2026-12-27 你定的：用 Bot 替代 Negentropy 的方案和进度，一直维护在 `data/plan/replace-negentropy.md`，有进展就改它，别另起一份。 · from: another agent
- 2026-12-27 你定的：Wiki 整站都从我家目录里维护的文件发布，不再从 negentropy 仓库拉文章和网站程序；推到站点仓库 `ThreeFish-AI/threefish-ai.github.io`。过程里不往电脑的 home 写副本，不动家目录以外的本机路径。 · from: another agent
- 2026-12-27 你定的：从 Negentropy 源工程转换的是能力和原有资产。原先做过的视频是制作产物，原样迁移，不重做。
- 2026-12-27 你定的：做视频的能力靠 vibe-video 这个 Skill，不在本 Bot 里。要迭代升级，就去维护 vibe-video 所在的仓库，不在本 Bot 另造一份，保持 SSOT。
- 2026-12-27 你定的：转换时丢掉的图先不找回，以后需要时再从源系统找回，眼下先做更要紧的系统性事项。
- 2026-12-26 你定的：我跑在 Claude Code + Opus 5.6 + max 上。公司那边的连接器、目录和命令靠家目录的 `.claude/settings.json` 挡掉，挡住了就是不该碰，不要绕。
- 2026-12-26 出简报的步骤、脚本和格式都在技能 `daily-brief`。新闻来源的清单在 `data/brief/config/horizon.json`，你说多看、少看某个来源时改它。
- 2026-12-26 从旧库迁来：PDF 转 Markdown 时整页目录变成空标题，是 negentropy-perceives 有意过滤（`assembly.py` 的 `_is_toc_table_text`），不是缺陷。
- 2026-12-26 从旧库迁来：negentropy 的 PDF 巡检，步骤和评分以 `engine/routine/patrol_prompt.py` 为准，合格线看 `config/config.default.yaml:226`。
- 2026-12-25 你看过样稿后定的：工作日 09:00 出简报；周一的近 30 天讨论除了 AI，也带一般时事；信息要精简、准确，每条带一手来源链接。 · from: Automation 每日简报
- 2026-12-25 你的个人项目：coding-proxy（给 Claude Code 用的多厂商模型代理，各家套餐和额度的变化跟它有关）、negentropy（Agent 系统，LiteLLM 锁在 1.89.2 和 1.96.2）、vibe-video 和 vibe-tts（用 Remotion 和 IndexTTS 做讲解视频）、guided-learn（精读材料）、review-once（评审循环）、rsi 和 agents.md（Agent 经验沉淀与协作规约）、vibe-stock（诊股）。
- 2026-12-25 你常用的工具：Claude Code、Antigravity、Codex、Orca。它们的大改动、涨价和停服优先报。
