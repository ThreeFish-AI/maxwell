---
title: 主会话、worker 和评审
description: 谁分析、谁动手、谁评，worker 怎么拿到技能，为什么评的不能是写的，什么时候单开、什么时候自己做。
sidebar_position: 4
---

# 主会话、worker 和评审

这一页讲一件活在几个会话之间怎么分。想用多个 Agent 干活、又怕它们互相放水的人看。

## 角色分工

| 角色 | 做什么 | 拿到什么 | 技能或角色卡 |
|---|---|---|---|
| 主会话（![](../../../data/brand/faculties/core.svg) 本我 · 调度核心） | 分析、派活、审，问你合不合 | 你的需求和全部上下文 | 照 `SOUL.md` 的路由表加载技能；派活、审、问你合不合照 [action 的 lead.md](../../../skills/action/references/lead.md) 里「派 worker」「审 PR」「请主人定」三节 |
| 干活的 worker | 查原因、落地、验过、开好 PR | 目标、不做什么、清单、验收命令、不能动的文件、主技能 | 一个主技能，对照见 [角色对照](../framework.md#角色对照)，缺什么再读别的 |
| 评审 worker（![](../../../data/brand/faculties/reviewer.svg) 护道人 · 评审） | 只读，一件活只评一次，限时 8 分钟（代码改动超过 1000 行的 20 分钟）；迁移、删除、发布开两个同时评；只报必改，最多 5 条，每条带复现 | 目标、清单、改动补丁、验收输出 | 不拿主技能，照角色卡 [reviewer.md](../../../.claude/agents/reviewer.md) |
| 查资料的 worker（![](../../../data/brand/faculties/perception.svg) 慧眼 · 感知派出去的化身） | 只读，一个子问题一个，交一份一两千 token 的摘要 | 单个子问题 | 工具只有 `WebSearch`、`WebFetch`，照角色卡 [scout.md](../../../.claude/agents/scout.md) |

五个系部不是常驻的 Agent：干活的 worker 按任务说明拿其中一个主技能，做完会话就散。系部和技能的对照见 [角色对照](../framework.md#角色对照)。

模型按 [SOUL.md](../../../SOUL.md) 现在的写法：默认 Claude Code 加 Sonnet 5.6 加 xhigh，思考级别不超过 xhigh，Opus 你点名才用；两个文件以内的小活先用 high 试三件。Orca 里能调用的别的本地 Agent 也能派，派活时写明。

## 什么时候自己做，什么时候单开

答问题、查一下、记一笔，一步能做完的主会话自己做；要查几处才答得了的也自己做，先给判断。其余的都派出去，包括写验收脚本、更新方案；验收清单主会话在任务书里自己列。没有前后依赖的几件同时开。

下面这几种也单开：

- **大范围查资料**：要读的原文超过 8 篇，或有三个以上互不相干的子问题。一次最多 4 个。
- **评审**：代码改动、方案、文章都一样。小改不评，主会话自己看改动；别的一件活只评一次，代码改动要不要评按风险定，见 [长任务怎么跑](039-the-routine-system.md#评审和账本)。
- **大篇幅翻译**：超过 10 块时分给几个 worker 并行。

单开 worker 而不用会话里的子代理，是为了让你在侧栏里看得见、插得上话。

技能自带的检验例外，留在干活那个 worker 的会话里跑：

- `guided-learn` 的外行读者
- `preening-substrate` 的核验
- `vibe-video` 的双重校验和成文评审
- `review-once` 要派的子代理

PR 的评审照旧单开 worker；`rsi` 不在这个例外里，改为 1 个执行 worker 加 1 个只读评审 worker 接管，非阻断同仓攒批 3 到 5 条。

## 一个 worker 从头做到尾

一件事尽量由一个 worker 从头做到尾，不拆成几件。审出问题打回给同一个 worker，只打回三种（主线走不通；悄悄出错、丢数据或泄露；弄坏原来好的），改完推到同一个 PR。实在关不掉的问题，最多留一条后续待办，写清卡在哪、从哪接着做，原来那件照样结案。

仓库里的测试也归它写：主会话在任务书里列 3 到 5 条清单，它照着写成仓库里的测试，先提交测试、再提交改动。题是主会话出的，判的时候还会把别的改动换回旧代码再跑一遍，照样绿就不算过。只有退不回去的活（迁移、删除、发布），验收脚本另派一个 worker 单写，跟动手的同时开工，照同一份任务书，动手的看不到。

## 为什么评的不能是写的

写代码的那个会相信自己。所以评审另开一个全新上下文的会话，不告诉它作者偏向哪边，只给目标、清单、补丁和验收输出。它专门留意几件事：只把症状盖住、把测试改松、写死返回值、顺手改了无关的东西。代码评审只报「必改」，改动之前就有、又会造成实际损失的另记「原来就有」；必改没处理完就不达标，改完跑它给的复现，不再评第二次，见 [长任务怎么跑](039-the-routine-system.md#评审和账本)。审的一方不沿用写的一方的上下文，这跟 [Cognition 的做法](https://cognition.com/blog/multi-agents-working)一致。

主会话也不是最后一道。它读完 diff 后把评审结论贴到 PR 上，合不合由你决定。

## worker 怎么拿到技能

在家目录里开工的会话直接加载得到六个技能，但 Claude Code 按工作目录找技能，别的仓库的工作区里本来看不见。

- **放链接**：派活前 `loop.py fence` 放隔离设置时，还在工作区的 `.claude/skills/` 下给六个技能各放一条指到家目录的链接（记进本机忽略名单，不进提交）。`skills/arsenal/` 下的不用放：它们靠主目录 `~/.claude/skills/` 里的链接，在哪个工作区都加载得到。
- **遇冲突就停**：那里已经有同名的东西就停下。
- **加载和降级**：任务说明第一段写明主技能，worker 开工先用 Skill 工具加载它；加载不了的按路径读家目录里那份 `SKILL.md`。

## 派活的命令和出岔子

派活前先 `loop.py fence --worktree <路径>` 放隔离设置和技能链接，小改也要；没放好不派，也别用 `worker-start --worktree new-child` 直接起。派活用 Orca 的编排命令，完整模板在 [worker.md](../../../skills/action/references/worker.md)：

```bash
orca orchestration worker-start --environment local --worktree path:<路径> --agent claude --model <模型> --effort xhigh --item <编号> --task-title '<角色>：<目的>' --spec-file <说明文件>
orca orchestration send --to dispatch:<id> --subject '<标题>' --body-file <文件>
```

常见的几种岔子：

- 启动时带着 `failedStage` 失败：别重跑，先看 Orca 的恢复文档。
- 额度快见底：让 worker 把做到哪、下一步做什么写进工作目录的 `.temp/resume.md` 再停。
- 没交报告就停了：先 `orca orchestration worker-show` 确认，再决定续还是换。
- 它说验收命令错了：主会话核实，不让它改。
