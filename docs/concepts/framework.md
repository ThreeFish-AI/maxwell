---
title: 整体架构
description: Maxwell 是一个会话加六个技能，资料存成文件；这页讲各部分管什么、技能怎么串，以及为什么不用后端和数据库。
sidebar_position: 1
---

# 整体架构

这一页讲 Maxwell 由哪几块组成、各管什么、怎么串起来。想照着做一个、或者想弄懂它为什么长这样的人看这页。

![Maxwell 整体架构：你在 Orca 里跟主会话说话，主会话按规矩分派六个技能，干活交给单开的 worker，资料以文件存在家目录，GitHub 仓库存历史和备份](../assets/architecture/maxwell/maxwell--framework-dark.png)

## 四样东西各管什么

| 东西 | 管什么 |
|---|---|
| 家目录 | 正本。规矩、技能、语料库、记忆、账本和隔离设置都在这里，命令也从这里跑 |
| GitHub 仓库 `ThreeFish-AI/maxwell` | 历史和备份。按清单推上去，推上去就是公开 |
| Orca | 开会话和 worker，侧栏里看得见、插得上话；定时、事项和 Bot 记忆 |
| Claude Code | 跑模型、读技能和隔离设置 |

家目录之外只留这几样，都不算它的资产：简报用的两个第三方工具的程序、收 PDF 用的转换环境（这两项删了能重装），和要改的仓库。模型这一层按 [SOUL.md](../../SOUL.md) 现在的写法：主会话用 Claude Code、Opus 5.6、max，worker 用 Sonnet 5.6、max。照搬时换成你自己的选择。

怎么读这张表：改了家目录里的规矩，之后的会话就照新的做；GitHub 上的那一份要靠同步才跟上，见 [改它自己](operations/development.md)。

## 一个会话加六个技能

主会话读 `SOUL.md`：它是谁、什么话走哪个技能、哪些事能直接做。技能平时只露一行描述，用到才读正文和细则。六个技能分工是：

- `perception` 查资料、核实说法、问语料库。
- `internalization` 收录、精读、记住。
- `contemplation` 选型、出方案、找根因。
- `action` 改代码、跑长任务、建定时。
- `influence` 报告、配图、视频、翻译、发布。
- `daily-brief` 每日简报和近期讨论。

技能里能让程序判的就交给脚本：引用对原文、长任务的验收、公开前扫描、PDF 逐页核对。一步能做完的主会话自己做，别的活一律派给 worker，见 [主会话、worker 和评审](subsystems/040-routine-multi-agent-faculty.md)。

## 三条常用流水线

| 流水线 | 怎么走 | 典型的话 |
|---|---|---|
| 攒知识 | `perception` → `internalization` | 「查一下这个，值得留就收进语料库」 |
| 解决问题 | `perception` → `contemplation` → 你批准 → `action` → `internalization` | 「这个为什么总出错，出个方案」 |
| 对外讲 | `perception` → `contemplation` → `influence` | 「把这件事写成一份报告」 |

中间的「你批准」不能省：方案没点头，不会动手改东西。一步能做完的事直接做，不套流水线。

## 从一核五翼到现在

前身是 negentropy 里的「一核五翼」：一个主 Agent 带五个专职 Agent。现在收成一个会话加六个技能：

| 前身 | 现在 |
|---|---|
| 主 Agent，只编排 | 主会话和 `SOUL.md` 的路由表 |
| 感知 | `perception` |
| 内化 | `internalization` |
| 沉思（坐照） | `contemplation` |
| 行动（知行） | `action` |
| 影响 | `influence` |
| 没有对应 | `daily-brief`，新加的 |

原来固化在代码里的三条流水线（知识获取、问题解决、价值交付），对应上面表里的三条，现在是技能之间的约定。问题解决那条在动手前多了一步：等你批准。

## 为什么不再要常驻后端和数据库

它只给一个人用，活分成两类：一步能做完的在主会话里做，别的派给单开的 worker 会话。两类都不需要一个一直开着的服务。替代办法是文件：

- 资料一篇一个文件夹，人和脚本都能直接读，改了什么用 diff 看得见，整份拷走就是备份。
- 检索靠本机一个 SQLite 索引文件，随时能删掉重建（`kb.py index`）。
- 记忆和账本都是纯文本文件。
- 排期、事项和看进度用 Orca 现成的，不另写调度器。

代价是检索只按词面匹配，认不出近义词，所以搜的时候中英各给一组词，搜不到就换说法，见 [知识库怎么设计](subsystems/035-the-knowledge-base.md)。
