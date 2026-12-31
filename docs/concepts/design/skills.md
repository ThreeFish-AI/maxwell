---
title: 技能怎么写
description: 一个技能由路由、触发、带过关条件的步骤和按需加载的细则组成，以及怎么量它有没有用。
sidebar_position: 1
---

# 技能怎么写

这一页讲 Maxwell 的技能按什么结构写、怎么判断某个技能值不值得留。要给自己的 Agent 写技能的人看。

## 一个技能长什么样

本地技能一个文件夹，六个公用的见 [skills](../../../skills/) 目录：

- `SKILL.md`：开头写名字和描述，正文写步骤。
- `references/`：细则和模板，用到才读。
- `scripts/`：能让程序判的部分。

[skills/arsenal](../../../skills/arsenal/) 下另有四个，叫法器：[`vibe-video`](../../../skills/arsenal/vibe-video/README.md) 做科普视频，[`vibe-tts`](../../../skills/arsenal/vibe-tts/README.md) 配音，[`guided-learn`](../../../skills/arsenal/guided-learn/README.md) 精读，[`vibe-stock`](../../../skills/arsenal/vibe-stock/README.md) 诊股。它们也在这个仓库里改，但不装 Maxwell 的人能单独装，所以各带自己的说明、测试和知识索引。Claude Code 只在 `.claude/skills/<名字>/` 这一层找技能，多一层 `arsenal/` 就找不到（2.1.358 实测），所以法器靠 `~/.claude/skills/<名字>` 的链接加载；缺了、断了、指错了，[自检](../operations/maintenance.md#自检)会点名。

外部技能单独安装，不拷进仓库。**安全提醒**：外部技能等于给 Bot 的指令，升级前先看改了什么。作者自己的五个技能和全局规约 `agents.md` 钉在哪一版，见 [external-skills.json](../../../skills/action/references/external-skills.json)；别人的（如 `archify`、`humanizer`）看各自的仓库。

## 路由表和触发

`SOUL.md` 里有一张路由表：你说的事对应加载哪个技能。技能描述可能被截掉，以这张表为准。描述里写两件事：什么时候用、什么时候不用（指到另一个技能），这样相邻技能不抢活。比如 [perception](../../../skills/perception/SKILL.md) 的描述写明「查资料、核实说法、问语料库、找论文」时用，「不用于每日简报和近 30 天讨论（`daily-brief`），也不用于收录或通读一份材料（`internalization`）」。

改了描述或路由表，跑触发测试：

```bash
python3 skills/_evals/run_triggers.py --only <题号>
```

题号用逗号分开，不带就全跑。

## 步骤和过关条件

步骤编号写，要紧的步骤以「过关：」结束，写成别人能验的样子。比如收录的过关是命令打印「排第几」，记忆的过关是搜得回来并排在前三。说不清怎么算过的步骤，执行时就会被跳过。

能让脚本判的不写在步骤里靠模型自觉：引用对原文、长任务的验收、PDF 逐页核对、公开前扫描、简报发出前的检查都有脚本。

## 细则按需加载

`SKILL.md` 只放决定怎么做的那些话，每个都不长。救火手册、命令模板、预设契约放进 `references/`，并在步骤里写明什么时候读，例如「第 2 步之前读它」。这样平时占用的上下文少，需要时又读得到。

## 怎么量一个技能有没有用

对比测试会开新会话、不问就执行，还会用额度。跑之前先按 [权限和隔离](../user-guide/admin.md) 配好隔离设置，任务别碰信不过的网页。改了脚本先跑不花钱的脚本测试 `python3 -I skills/_evals/run.py`。

同一个任务，带技能跑一遍、不带技能跑一遍，对比：

```bash
python3 skills/_evals/run_task.py <任务名> --say '<你会怎么说>'
python3 skills/_evals/run_task.py <任务名> --say '<你会怎么说>' --base
python3 skills/_evals/judge.py <任务名> --ask '<当时让做的事>'
```

`judge.py` 找没参与的评审盲评，甲乙对调评两次；分数差在 5 分以内当作打平，再自己核一遍两边的关键数字。带技能的没有比不带的好，就删掉这个技能或那一步。见 [测试说明](../../../skills/_evals/README.md)。六个技能里，`perception`、`contemplation`、`influence` 各有一项带上更好；找根因和挑毛病四道题打平，语料库问答不带也全对；`internalization`、`daily-brief`、`action` 三个还没做过「带技能」和「不带技能」的对照，比不用技能强在哪目前没有数据（逐项记录见 [迁移方案](../../../data/plan/replace-negentropy.md)）。
