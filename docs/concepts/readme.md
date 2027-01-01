---
title: 说明总览
description: Maxwell 的说明从哪一页看起：按你是在用它、想照着做一个、还是从别处点链接过来，给出顺序和每一页讲什么。
sidebar_position: 0
---

# 说明总览

这里是 Maxwell 的说明入口。Maxwell 是跑在 [Orca](https://github.com/stablyai/orca) 里的个人 Bot：本体是一个家目录，会话是它的化身，六个技能公用。这里解释做法；真正生效的规矩是 [SOUL.md](../../SOUL.md) 和 [skills](../../skills/) 下各技能的 `SKILL.md`，两边说法不一时以规矩为准。装法和目录总览见 [README](../../README.md)。

## 按你的目的挑第一页

- **已经在用**：先看 [怎么跟它配合](user-guide/chat-essentials.md)，再按手上要做的事跳到「日常使用」。
- **想照着做一个**：按顺序看 [整体架构](framework.md) 和 [认识 Maxwell](user-guide/overview.md)，照 [快速上手](user-guide/quickstart.md) 装，装完看 [权限和隔离](user-guide/admin.md)。
- **从别处点过来**：直接在下面找对应的分组和一句话说明。

## 整体架构与入门

- [整体架构](framework.md)：本体和会话怎么分、五条原理、一核五翼角色对照和一件活的流程。想看全貌时看。
- [认识 Maxwell](user-guide/overview.md)：管什么、不管什么，六个公用技能和三条流水线。第一次听说时看。
- [快速上手](user-guide/quickstart.md)：装之前准备什么、第一次说什么、怎么确认装好。要装时看。
- [安装步骤](user-guide/install.md)：搬到自己 Bot 上的 12 步完整命令、依赖和隔离配置。动手装时照着跑。
- [怎么跟它配合](user-guide/chat-essentials.md)：怎么提需求、一件事怎么走完、哪些直接做和哪些先问。开始用时看。
- [六个技能速查](user-guide/skills-basics.md)：每个技能怎么叫、交什么、什么时候别用它。想找对词时看。

## 日常使用

- [收资料、问资料、精读](user-guide/knowledge-management.md)：收 PDF 和网页、转坏了怎么救、怎么问收过的资料。要收材料或搭知识库时看。
- [让它记住](user-guide/memory-basics.md)：说什么会记、记在哪、怎么查、怎么改和忘。开始长期用、或想改记忆时看。
- [日报、周报和找论文](user-guide/papers-curation.md)：日报和周报写什么、怎么要月报，简报怎么调偏好和来源，怎么查近期论文和引用关系。想知道它干了什么、要跟进 AI 动态或查论文时看。
- [改代码和五类常见活](user-guide/routine-presets.md)：依赖升级、补测试、清规则、结构熵减和整理文档的验收与坑点。要交给它改代码或整理文档时看。
- [定时和巡检](user-guide/skills-scheduling.md)：三条定时各做什么、怎么增减，以及巡检表怎么读。要加停定时或看懂巡检表时看。
- [报告、配图、视频、翻译、发布](user-guide/reports-and-publishing.md)：各类成品用什么做，公开前过哪几道。需要它出成品或发布前看。
- [权限和隔离](user-guide/admin.md)：三档权限、隔离设置、浏览器和密钥边界。照着搭或想确认安全边界时看。
- [常见问题](user-guide/faq.md)：搜不到、转坏了、额度不够、检查红了时先查哪里。遇到卡点时按症状查。

## 机制与设计取舍

- [记忆怎么设计](subsystems/025-the-memory-system.md)：四处存放分工、写前七条准入和每周整理流程。想搭自己的记忆规矩时看。
- [知识库怎么设计](subsystems/035-the-knowledge-base.md)：从收录材料到引用核对的整条线。想了解检索和引文怎么保真时看。
- [长任务怎么跑](subsystems/039-the-routine-system.md)：先红后绿的验收、评审和账本。想搞懂它凭什么算做完时看。
- [主会话、worker 和评审](subsystems/040-routine-multi-agent-faculty.md)：谁分析、谁动手、谁评，以及什么时候单开会话。想用多 Agent 又怕互相放水时看。
- [技能怎么写](design/skills.md)：路由、触发、过关条件，以及怎么量一个技能有没有用。想给自己的 Agent 写技能时看。
- [怎么越用越准](design/self-evolving-agents.md)：你的纠正怎么变成规矩，怎么避免越改越乱。想看纠正和踩坑怎么回流时看。
- [把关和公开](design/qa-delivery-pipeline.md)：公开前扫描、沙箱隔离，以及推送和合并的拍板人。要把个人项目公开时看。

## 开发与日常维护

- [改它自己](operations/development.md)：家目录是正本，改完跑哪些测试、怎么推到 GitHub 和拿回家。要改规矩、技能或脚本时看。
- [日常维护](operations/maintenance.md)：自检、留底、花费额度、磁盘和换电脑恢复。长期跑着或准备换电脑时看。
