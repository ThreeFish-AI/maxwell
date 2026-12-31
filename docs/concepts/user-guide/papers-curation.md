---
title: 日报、周报和找论文
description: 日报和周报写什么、存在哪、怎么要月报，简报怎么多看少看某个来源，怎么找近期论文、看版本和撤稿、查谁引了它。
sidebar_position: 7
---

# 日报、周报和找论文

这一页讲三件事：它自己的日报和周报，日报里那份外面的简报，和按需查论文。想知道它干了什么、接下来做什么，看第一节；想跟进 AI 动态，看简报那几节；想按主题查论文、版本和引用关系，看后面的找论文。

## 日报和周报

写的是它和它派的 worker 做的事，不是你的。

| 哪一份 | 什么时候 | 多什么 |
|---|---|---|
| 日报 | 工作日 09:00 | 外面的消息，就是下面说的简报 |
| 周报 | 周日 10:00，固定算到那一刻 | 论文、体检、复盘、返工和花费 |
| 月报、季报、年报 | 你说「出一份月报」 | 几份周报里同名的指标接成一条，数字重新数 |

- **聊天里**：结论、关键结果、要你定的、一张项目表，日报再加「必须知道」的那几条。周报里泄露和严重告警排在最前。
- **网页里**：分几个页签，默认是「总览」，左右键能换。项目、计划（接下来做什么、上次说的兑现没有、卡着的）、数据各一个，日报另有外面的消息，周报另有论文和体检。
- **不凭记忆写**：做完几件、合了几个 PR、手上几件、最久的一件做了多久，都由脚本从事项和 GitHub 的记录里数。读不到就写「没读到」，不拿 0 当数。
- **存不进去的**：结果没有凭据、没有数字又没说为什么，上次的计划少交代一条，计划没写日子，都要补齐才能存。
- **放在哪**：`data/private-reports/`，只留本机，不进公开仓库，因为里面会写到没修的漏洞。简报和每周例行的记录照旧公开。

平时直接问「今天做了什么」「这周做了什么」「接下来做什么」就行。想自己翻最近一份：

```bash
python3 -I skills/daily-brief/scripts/report.py last daily
python3 -I skills/daily-brief/scripts/report.py last weekly
```

某件事分错了项目，改 [projects.json](../../../data/brief/config/projects.json)：仓库和标题里的词各对到哪个项目，都在那里。字段和写法见 [report.md](../../../skills/daily-brief/references/report.md)，为什么这样设计见 [report-design.md](../../../skills/daily-brief/references/report-design.md)。

## 简报出什么

- **频率和体量**：工作日早上的定时出一份，收进当天日报的「外面的消息」，最多 10 条；每条带一手链接、点明跟你的关系，不超过 110 字。
- **分三档**：「必须知道」「值得看」「GitHub 新上榜」。周一多一节「近 30 天大家在讨论什么」。
- **时间窗口和去重**：从上次简报的时间接着采，最长往回 7 天；今天已经出过就不重做。
- **来源兜底**：聚合站和转载只当线索，找不到一手来源的不收。某个来源读不到，简报照出，最后一行写明。

格式和挑选规则见 [daily-brief](../../../skills/daily-brief/SKILL.md)。想手动看一眼今天要出什么、采一遍候选：

```bash
python3 -I skills/daily-brief/scripts/brief.py status
python3 -I skills/daily-brief/scripts/brief.py collect
```

两个第三方采集工具装在家目录之外、关在系统沙箱里跑，版本钉在提交号上。出简报前可以用 `python3 -I skills/daily-brief/scripts/brief.py tools` 核对。

## 怎么多看或少看某个来源

两种办法：

- **改偏好**：直接说「以后多看 `<主题>`、少看 `<主题>`」，它记进记忆，挑条目时对照。
- **改来源**：新闻来源列在 [horizon.json](../../../data/brief/config/horizon.json)。加一个订阅源、把某个关掉，都改这里；它是公开文件，改完按 [改它自己](../operations/development.md) 那页同步到仓库，推的时候要用 `--new` 点名。

## 问近 30 天大家怎么说

说「近 30 天大家怎么说 `<话题>`」。话题用英文公开词，2 到 4 个，别带公司内部的项目名，因为搜索词会发到外部网站。

```bash
python3 -I skills/daily-brief/scripts/brief.py ask "<话题>"
```

要更细加 `--deep`。样本少它会直说，比如「只有两个帖子」。眼下主要靠 Hacker News。

## 找近期论文

```bash
python3 skills/perception/scripts/papers.py "<英文词>" --days 30
```

合并 Hugging Face 论文搜索和 arXiv 搜索页，去重后按日期倒排。关键词用 2 到 4 个英文词。日期是首次提交日，不是最新版的日期。

## 版本、撤稿和引用关系

引论文之前先看版本。带上你读的那一版编号，它会说旧没旧、撤没撤稿，末尾给 IEEE 格式的参考文献：

```bash
python3 skills/perception/scripts/papers.py --about <编号带版本>
python3 skills/perception/scripts/papers.py --links <编号>
```

第二条列它引了谁、谁引了它，加 `--days 30` 只看新引用它的。引用数据来自 OpenAlex，收录有延迟，「被引 0」不等于没人引。

## 怎么知道成了

- **简报**：以登记那一步为准。`brief.py done` 先过公开扫描，再查条数、字数和链接，显示「可以发了」才算过。
- **论文**：以链接和版本为准。答复里没标版本的数字，不要直接拿去用。
