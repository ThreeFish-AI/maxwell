---
title: 认识 Maxwell
description: Maxwell 是什么、管什么和不管什么，六个技能各干什么，三条常用流水线怎么串。
sidebar_position: 1
---

# 认识 Maxwell

这一页讲 Maxwell 是什么、能替你做什么、不替你做什么。第一次听说它，或者想判断要不要照着做一个，从这里看起。

## 它是什么

Maxwell 是一个跑在 [Orca](https://github.com/stablyai/orca) 里的个人 Bot，用 Claude Code 干活。它把散的信息变成查得到的知识、讲得清的内容、验收过的代码。

它的行为写在几份文件里，改文件就改了它：

- [SOUL.md](../../../SOUL.md)：身份、什么话走哪个技能、哪些事能直接做、哪些要先问。
- [skills](../../../skills/)：六个公用技能，每个一份 `SKILL.md`，细则在 `references/`，脚本在 `scripts/`。
- `MEMORY.md` 和 `memory/`：偏好、事实和决定。

想知道这几份分别放在哪、谁管什么，看 [整体架构](../framework.md)。

## 它管什么，不管什么

按现在的规矩，它管一条个人的开源和知识主线：个人 GitHub 账号下的公开仓库、精读、科普视频、技能仓库，还有每日简报。别的事它会说一声，不自己做。照搬这套时，把 `SOUL.md` 里的账号和主线换成你自己的。

有几条线它不越过：不直推主分支，不做 force-push 和 rebase，不绕过网站的限制，不碰公司仓库、Slack、日历和公司数据。Notion 你点名才碰。完整的分档见 [权限和隔离](admin.md)。

## 六个技能

技能是公用的：主会话、干活的 worker、定时的固定对话用同一份，谁开工谁加载。派出去的一件活，由一个 worker 拿一个主技能做到底，缺什么再加载。

| 技能 | 你大概会怎么说 | 交什么 |
|---|---|---|
| `perception` | 查一下、核实一下、我收过的资料怎么说 | 每条关键事实都点得回原文的答复 |
| `internalization` | 收一下这篇、精读、记住 | 用平时的问法搜得到的材料和记忆 |
| `contemplation` | 怎么选、出个方案、为什么会这样 | 能直接拍板的结论 |
| `action` | 修一下、实现、每周跑一次 | 验收过、等你合并的 PR |
| `influence` | 写份报告、画张图、翻成中文、发布 | 成品，公开前扫过密钥和自定义的词 |
| `daily-brief` | 今天有什么新闻、近 30 天大家怎么说 | 最多 10 条、每条带一手链接的简报 |

每个技能什么时候用、什么时候不用，看 [六个技能速查](skills-basics.md)。

## 三条常用流水线

技能之间是串着用的：

- **攒知识**：`perception` 查到并核过的材料，交给 `internalization` 收进语料库。
- **解决问题**：`perception` 查清现状，`contemplation` 出方案，你批准后 `action` 动手，踩到的坑由 `internalization` 记下来。
- **对外讲**：`perception` 找依据，`contemplation` 理清要讲什么，`influence` 做成品。

一步能做完的事就一步做完，不会为了走流程多绕一圈。

## 怎么知道它做完了

它不把「说好了」当「做完了」。没有命令输出、链接或 diff，不会说「完成」。改代码的活更严：同一条验收命令，动手前不通过，动手后通过，你认可并且 PR 合进基线，才算完。细节见 [长任务怎么跑](../subsystems/039-the-routine-system.md)。

接下来：想装一个，看 [快速上手](quickstart.md)；已经装好，看 [怎么跟它配合](chat-essentials.md)。
