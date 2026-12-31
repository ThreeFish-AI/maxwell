---
title: 认识 Maxwell
description: Maxwell 是什么、管什么和不管什么，六个技能各干什么，三条常用流水线怎么串。
sidebar_position: 1
---

# 认识 Maxwell

这一页给第一次听说 Maxwell、或想判断要不要照搬一套的人看：讲它是什么、管什么和不管什么、能靠哪些技能和流水线干活。

## 它是什么

Maxwell 是一个跑在 [Orca](https://github.com/stablyai/orca) 里的个人 Bot，用 Orca 里能调用的本地 Agent 干活，把散的信息变成查得到的知识、讲得清的内容、验收过的代码。到现在为止，多数活是 Claude Code 干的（主会话和三条定时跑的也都是它），文档调优这一件派过 Antigravity 上的 Gemini；别的 Agent 还没在 Maxwell 的活上验过。

它的行为写在下面几处，改它们就改了它：

- [SOUL.md](../../../SOUL.md)：身份、什么话走哪个技能、哪些事能直接做、哪些要先问。
- [skills](../../../skills/)：六个公用技能，每个一份 `SKILL.md`，细则在 `references/`，脚本在 `scripts/`。`arsenal/` 下另有四个能单独装的，叫法器，见 [技能怎么写](../design/skills.md#一个技能长什么样)。
- `MEMORY.md` 和 `memory/`：偏好、事实和决定。

这几份分别放在哪、谁管什么，见 [整体架构](../framework.md)。

## 它管什么，不管什么

按现在的规矩，它只管一条个人的开源和知识主线：个人 GitHub 账号下的公开仓库、精读、科普视频、技能仓库，还有每日简报和它自己的日报、周报。别的事它会说一声，不自己做；照搬时把 `SOUL.md` 里的账号和主线换成你自己的。

下面这些线它不越过：不直推主分支，不做 force-push 和 rebase，不绕过网站限制，不碰公司仓库、Slack、日历和公司数据；Notion 你点名才碰。完整分档见 [权限和隔离](admin.md)。

## 六个技能

技能是公用的，主会话、干活的 worker 和定时的固定对话用同一份。派出去的一件活由一个 worker 拿一个主技能做到底，缺什么再加载。

| 谁上场 | 技能 | 你大概会怎么说 | 交什么 |
|---|---|---|---|
| ![](../../../data/brand/faculties/perception.svg) 慧眼 · 感知 | `perception` | 查一下、核实一下、我收过的资料怎么说 | 每条关键事实都点得回原文的答复 |
| ![](../../../data/brand/faculties/internalization.svg) 本心 · 内化 | `internalization` | 收一下这篇、精读、记住 | 用平时的问法搜得到的材料和记忆 |
| ![](../../../data/brand/faculties/contemplation.svg) 元神 · 坐照 | `contemplation` | 怎么选、出个方案、为什么会这样 | 能直接拍板的结论 |
| ![](../../../data/brand/faculties/action.svg) 妙手 · 知行 | `action` | 修一下、实现、每周跑一次 | 验收过、等你合并的 PR |
| ![](../../../data/brand/faculties/influence.svg) 喉舌 · 影响 | `influence` | 写份报告、画张图、翻成中文、发布 | 成品，公开前扫过密钥和自定义的词 |
| ![](../../../data/brand/faculties/daily-brief.svg) 听潮亭 · 简报 | `daily-brief` | 今天有什么新闻、近 30 天大家怎么说、这周做了什么、出一份月报 | 最多 10 条、每条带一手链接的简报；每条结果带凭据和数字的日报、周报 |

也可以直接按名字叫它，比如「让慧眼查一下」「叫妙手修一下」。这些名字沿用前身的一核五翼：本我是跟你说话的主会话，五个系部各拿一个技能；名字只是比喻，不涉及宗教，分工对照见 [整体架构](../framework.md#角色对照)。每个技能什么时候用、什么时候不用，见 [六个技能速查](skills-basics.md)。

## 三条常用流水线

技能之间是串着用的：

- **攒知识**：`perception` 查到并核过的材料，交给 `internalization` 收进语料库。
- **解决问题**：`perception` 查清现状，`contemplation` 出方案，你批准后 `action` 动手，踩到的坑由 `internalization` 记下来。
- **对外讲**：`perception` 找依据，`contemplation` 理清要讲什么，`influence` 做成品。

一步能做完的事就一步做完，不会为了走流程多绕一圈。

## 怎么知道它做完了

它不把「说好了」当「做完了」：没有命令输出、链接或 diff，不会说「完成」。改代码的活更严，同一条验收命令必须改前不通过、改后通过，再由你认可、把 PR 合进基线才算完。细节见 [长任务怎么跑](../subsystems/039-the-routine-system.md)。

## 还没做到的

目前有几处已知边界（从前身 negentropy 迁移时的逐条对账见 [迁移方案](../../../data/plan/replace-negentropy.md)）：

- 六个技能里，`internalization`、`daily-brief`、`action` 三个还没做过「带技能」和「不带技能」的对照，比不用技能强在哪没有数据；另外三个有，见 [技能怎么写](../design/skills.md#怎么量一个技能有没有用)。
- 79 篇精读和 30 集视频工程从前身搬来；搬进 Maxwell 以后还没新写过一篇精读，新片工程已从头交付 1 集（`claude-code-viral/s01-agent-loop`）。
- 检索按词匹配，认不出近义词，换个说法才搜得到，见 [知识库怎么设计](../subsystems/035-the-knowledge-base.md#索引和检索)。
- 只在作者的一台 Mac 上跑过，别的系统没试，见 [安装步骤](install.md)。

下一步：

- 想装一个，看 [快速上手](quickstart.md) 和 [安装步骤](install.md)。
- 已经装好，看 [怎么跟它配合](chat-essentials.md)。
