---
title: 每日简报和找论文
description: 每日简报出什么、怎么多看少看某个来源，怎么找近期论文、看版本和撤稿、查谁引了它。
sidebar_position: 7
---

# 每日简报和找论文

这一页讲两件「看外面」的事：每天自动出的简报，和按需查论文。想自动跟进 AI 动态用每日简报，想按主题主动查论文、版本和引用关系用后面的找论文。

## 简报出什么

- **频率和体量**：工作日早上的定时出一份，最多 10 条；每条带一手链接、点明跟你的关系，不超过 110 字。
- **分三档**：「必须知道」「值得看」「GitHub 新上榜」。周一多一节「近 30 天大家在讨论什么」。
- **时间窗口和去重**：从上次简报的时间接着采，最长往回 7 天；今天已经出过就什么也不发。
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
