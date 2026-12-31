---
title: 六个技能速查
description: 六个技能各自怎么叫、交什么、什么时候不该用它。
sidebar_position: 4
---

# 六个技能速查

这一页让你快速找到该说什么话。每个技能讲四件事：你怎么说、它交什么、怎么知道成了、什么时候别用它。具体步骤在各自的 `SKILL.md` 里，不在这里重抄。

正常情况你不用点名技能：主会话照 [SOUL.md](../../../SOUL.md) 的路由表认出该用哪个，一步能做完的自己做，别的派给 worker，让它拿那个技能当主技能。技能是公用的，谁都用得上。想强制走某个技能，直接说技能名，或下面各节标题里的系部名。名字是比喻，不涉及宗教。

| 技能 | 系部 | 管什么 | 别用它（去哪） |
|---|---|---|---|
| `perception` | 慧眼 · 感知 | 查资料和核实 | 每日简报和近 30 天讨论 → `daily-brief`；收录或通读 → `internalization` |
| `internalization` | 本心 · 内化 | 收录、精读、记住 | 临时查资料 → `perception`；简报 → `daily-brief` |
| `contemplation` | 元神 · 坐照 | 选型、出方案、找根因 | 改代码 → `action`；单纯查资料 → `perception` |
| `action` | 妙手 · 知行 | 改代码和长任务 | 出方案 → `contemplation`；报告、图、视频 → `influence` |
| `influence` | 喉舌 · 影响 | 做成品 | 查资料 → `perception`；出方案 → `contemplation`；每日简报 → `daily-brief` |
| `daily-brief` | 听潮亭 · 简报 | 每日简报、日报和周报 | 深度调研报告 → `perception` 和 `influence`；改代码 → `action` |

## ![](../../../data/brand/faculties/perception.svg)&nbsp;慧眼 · 感知（perception）：查资料和核实

- **你怎么说**：「查一下」「有没有依据」「我收过的资料里怎么说」「最近有哪些论文」。
- **交什么**：一份答复，结论在前，每条关键事实点得回原文，没查到和没读到的点名。
- **怎么知道成了**：引用核对 0 处不对。
- **别用它**：每日简报和「近 30 天大家怎么说」归 `daily-brief`；要收录或通读一份材料归 `internalization`。

步骤见 [perception](../../../skills/perception/SKILL.md)，查哪里、怎么取见 [sources.md](../../../skills/perception/references/sources.md)。

## ![](../../../data/brand/faculties/internalization.svg)&nbsp;本心 · 内化（internalization）：收录、精读、记住

- **你怎么说**：「收一下这篇」「精读」「记住」「以后都这样」，或者直接纠正它。
- **交什么**：用你平时的问法搜得到的材料，或一条写好并能查回来的记忆。
- **怎么知道成了**：收录打印「入库了，用这个问法排第几」；记忆用你的词查排在前三。
- **别用它**：临时查个资料归 `perception`，简报归 `daily-brief`。

步骤见 [internalization](../../../skills/internalization/SKILL.md)，实际用法见 [收资料、问资料、精读](knowledge-management.md) 和 [让它记住](memory-basics.md)。

## ![](../../../data/brand/faculties/contemplation.svg)&nbsp;元神 · 坐照（contemplation）：选型、出方案、找根因

- **你怎么说**：「怎么选」「出个方案」「为什么会这样」「这个设计有什么问题」。三步以上、动手前要先定做法时也走它。诊股、复盘上次的建议、看持仓该不该加仓时，点名 [`vibe-stock`](../../../skills/arsenal/vibe-stock/README.md)。
- **交什么**：能拍板的结论：推荐什么、代价是什么、出现什么情况该改主意。诊股的台账和报告留在家目录外（`~/.vibe-stock/`），不进仓库。
- **怎么知道成了**：评审指出的致命问题，每条要么改了，要么写了为什么不改。找根因的，根因能解释看到的全部现象，包括「为什么以前没事」；解释不全的，开头那句就写「最可能」。
- **别用它**：要动手改代码归 `action`，单纯查资料归 `perception`。

步骤见 [contemplation](../../../skills/contemplation/SKILL.md)。

## ![](../../../data/brand/faculties/action.svg)&nbsp;妙手 · 知行（action）：改代码和长任务

- **你怎么说**：「修一下」「实现」「跑到测试全过」「每周跑一次」，或方案已经点头要动手。
- **交什么**：验收过、等你合并的 PR。
- **怎么知道成了**：同一条验收命令在旧代码上不通过、改后通过，且你合了。
- **别用它**：出方案归 `contemplation`，写报告、出图、做视频归 `influence`。

主会话照 [lead.md](../../../skills/action/references/lead.md) 派活、审、问你合不合，worker 照 [SKILL.md](../../../skills/action/SKILL.md)；五类常见活见 [改代码和五类常见活](routine-presets.md)。

## ![](../../../data/brand/faculties/influence.svg)&nbsp;喉舌 · 影响（influence）：做成品

- **你怎么说**：「写份报告」「画张图」「做成视频」「翻成中文」「发布」「帮我拟条消息」。
- **交什么**：报告、图、视频、译文等成品；离开这台电脑的先过扫描。消息和帖子只出草稿，你自己发。
- **怎么知道成了**：随便指一个数字都说得出出处；发布后打开线上地址看到了。
- **别用它**：查资料归 `perception`，出方案归 `contemplation`，每日简报归 `daily-brief`。

步骤见 [influence](../../../skills/influence/SKILL.md)，用法见 [报告、配图、视频、翻译、发布](reports-and-publishing.md)。

## ![](../../../data/brand/faculties/daily-brief.svg)&nbsp;听潮亭 · 简报（daily-brief）：每日简报、日报和周报

- **你怎么说**：工作日早上和周日定时触发，或者问「今天、这周做了什么」「接下来做什么」「出一份月报」「近 30 天大家怎么说 `<话题>`」。
- **交什么**：最多 10 条、每条带一手链接的简报；日报、周报、月报、季报、年报，只留本机，聊天里给结论和一张能点开的网页。
- **怎么知道成了**：简报看 `brief.py done` 显示「可以发了」；日报和周报要 `report.py save` 存得进，少交代一条上次的计划、结果没有凭据都存不了。
- **别用它**：深度调研报告归 `perception` 和 `influence`，改代码归 `action`。

步骤见 [daily-brief](../../../skills/daily-brief/SKILL.md)，用法见 [日报、周报和找论文](papers-curation.md)。
