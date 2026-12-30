---
title: 常见问题
description: 搜不到、转坏了、记忆打架、额度不够、worker 停了、检查红了时，先看什么、怎么办。
sidebar_position: 12
---

# 常见问题

这一页按症状查：先看哪里，再怎么办。用了一阵、遇到卡点的人看。

## 收录和搜索

### 搜不到刚收的资料

先查索引，再换中英文词搜：

1. 跑 `python3 skills/perception/scripts/kb.py status`；说索引旧了，就跑 `python3 skills/perception/scripts/kb.py index`。
2. 中英各给一组关键词搜，因为资料多半是英文。
3. 看输出结尾列出的、库里一次都没出现过的词：核心词在里面，就换同义词、上位词或英文原名再试。
4. 还没有，就当库里没收，查入库那次有没有打印「排第几」。

### PDF 或网页转坏了

先看入库时打印的核对结果，确认哪几页缺了、丢了图，再只重跑那几页：`python3 skills/internalization/scripts/intake.py redo <名字> --pages <起-止>`。扫描版、登录墙和只剩外壳的网页各有办法，见 [fidelity.md](../../../skills/internalization/references/fidelity.md)。

### 网页读不到

遇到登录墙、付费墙、403 或验证码，它会停下来告诉你，不会换身份硬闯。你自己把页面存成 PDF 或 HTML 交给它。

## 记忆和规矩

### 两条记忆说法打架

先找出来、定哪条对，再让它对齐别处：用 `python3 skills/internalization/scripts/memo.py find <词>` 找到冲突行，告诉它哪条对。它替换旧行，并搜一遍 `SOUL.md`、记忆和技能里的旧说法一起对齐。想顺手清理，跑 `python3 skills/internalization/scripts/memo.py weekly`，能列出互相重复、路径失效、太久没更新的行。

### 它没照你说过的做

先查那句话到底写进规矩没有：跑 `python3 skills/internalization/scripts/memo.py said --days 7` 列出你近几天亲口说过的话，跟 `SOUL.md`、`MEMORY.md` 和技能对一下。

- **没写进去**：再说一遍并加一句「记住」。
- **写了还没照做**：指出那一行；光写字不管用，让它换成脚本或设置去拦。

## 额度和模型

### 额度不够了

- **你怎么查**：看 `orca account list --json` 里 `result.rateLimits.claude` 的 5 小时和周用量。
- **它会怎么做**：把手上的事做完，先开快完和便宜的，剩下的等清零，并告诉你几点清零。按 [SOUL.md](../../../SOUL.md) 的总规矩，周额度可以用到 100%，不自己降档；97% 只是巡检自己跳过的阈值。

### 花费记录里出现没见过的模型

先跑 `python3 skills/action/scripts/loop.py cost <任务名> --worktree <路径>`，看有没有报「没有价格」的模型。再看它是不是价目表里还没有的正常新模型；不是的话，按请求被换了模型处理：评审混了就重派，写代码的混了要看写没写进 diff。

## worker 和检查

### worker 停了，没交报告

先用 `orca orchestration worker-show` 确认它真的停了，再决定续着做还是换一个。巡检也会把这类活列出来。

### 验收命令红了

先看判定留下的检查日志，分清是缺依赖、命令本身错了，还是活没做完。同一个问题两轮都没过，它会停下来说清楚卡在哪。验收命令真错了，由主会话核实后改，再重记指纹，轮次和花费接着算，不让干活的那个改。

### 这一轮被判作废

说明契约或受保护的文件被动过。不会替它圆场，会原样告诉你改了什么，再重新决定怎么做。规则见 [长任务怎么跑](../subsystems/039-the-routine-system.md)。

## 定时和交付

### 定时没跑

先跑 `python3 skills/internalization/scripts/home.py doctor`，定时停了或过点会点名；再看 `orca automations list` 和 `orca automations runs`。

### PR 开了，没人问你合不合

说一句「看看手上停着的」。巡检表里「要你定」的排最前，每条附建议和理由。
