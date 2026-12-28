---
title: 说明总览
description: Maxwell 的说明从哪一页看起：按你是在用它、想照着做一个、还是从别处点链接过来，给出顺序和每一页讲什么。
sidebar_position: 0
---

# 说明总览

这里是 Maxwell 的说明。Maxwell 是一个跑在 [Orca](https://github.com/stablyai/orca) 里的个人 Bot，一个会话加六个技能，资料存成文件。这一页帮你找到该看哪一页。

## 按你是谁看

- **已经在用它**：先看 [怎么跟它配合](user-guide/chat-essentials.md)，再按手上要做的事挑一页。
- **想照着做一个**：先看 [整体架构](framework.md) 和 [认识 Maxwell](user-guide/overview.md)，再照 [快速上手](user-guide/quickstart.md) 装，装完看 [权限和隔离](user-guide/admin.md)。
- **从别处点链接过来**：下面每一页都有一句话，挑最接近的那页。

## 整体和入门

- [整体架构](framework.md)：一个会话和六个技能怎么分工，家目录、GitHub、Orca、Claude Code 各管什么。想看全貌时看。
- [认识 Maxwell](user-guide/overview.md)：它管什么、不管什么，六个技能和三条流水线。第一次听说时看。
- [快速上手](user-guide/quickstart.md)：要准备什么，第一次说什么，怎么算装好。要装时看。
- [怎么跟它配合](user-guide/chat-essentials.md)：怎么提需求，一件事怎么走完，哪些要先问。开始用时看。
- [六个技能速查](user-guide/skills-basics.md)：每个技能怎么叫、交什么、什么时候不用。想找对词时看。

## 用它做事

- [收资料、问资料、精读](user-guide/knowledge-management.md)：收 PDF 和网页、转坏了怎么办、怎么问收过的资料。
- [让它记住](user-guide/memory-basics.md)：说什么它会记、记在哪、怎么改和忘。
- [每日简报和找论文](user-guide/papers-curation.md)：简报出什么、怎么多看少看、近期论文和引用关系。
- [改代码和五类常见活](user-guide/routine-presets.md)：依赖升级、补测试、清规则、结构熵减、整理文档。
- [定时和巡检](user-guide/skills-scheduling.md)：三条定时各做什么，怎么加和停，巡检表怎么读。
- [报告、配图、视频、翻译、发布](user-guide/reports-and-publishing.md)：成品用什么做、公开前过哪几道。
- [权限和隔离](user-guide/admin.md)：三档权限、隔离设置、浏览器和密钥。
- [常见问题](user-guide/faq.md)：搜不到、转坏了、额度不够、检查红了先看哪里。

## 它是怎么设计的

- [记忆怎么设计](subsystems/025-the-memory-system.md)：东西分几处放，写之前过哪几关，每周怎么整理。
- [知识库怎么设计](subsystems/035-the-knowledge-base.md)：从收一份材料到引用核对的整条线。
- [长任务怎么跑](subsystems/039-the-routine-system.md)：先红后绿的验收、评审和账本。
- [主会话、worker 和评审](subsystems/040-routine-multi-agent-faculty.md)：谁分析、谁动手、谁评。
- [技能怎么写](design/skills.md)：路由、触发、过关条件，以及怎么量一个技能有没有用。
- [怎么越用越准](design/self-evolving-agents.md)：你说过的话怎么变成规矩。
- [把关和公开](design/qa-delivery-pipeline.md)：公开前扫描、沙箱，推送和合并由谁定。

## 维护它

- [改它自己](operations/development.md)：家目录是正本，改完跑哪些测试、怎么推和拿回来。
- [日常维护](operations/maintenance.md)：自检、留底、花费额度、换电脑怎么恢复。

## 规矩以哪份为准

这些页解释做法，真正生效的规矩是 [SOUL.md](../../SOUL.md) 和 [skills](../../skills/) 下各技能的 `SKILL.md`。两边说法不一时，以规矩为准。装法和目录总览见 [README](../../README.md)。
