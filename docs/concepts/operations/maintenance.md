---
title: 日常维护
description: 自检、留底和退回、花费和额度、用哪个模型、磁盘，以及换电脑怎么恢复。
sidebar_position: 2
---

# 日常维护

这一页讲让 Maxwell 一直好用要盯哪几样。长期跑着它、或准备换电脑的人看。

## 自检

```bash
python3 skills/internalization/scripts/home.py doctor
```

逐样打「好」或「要看」，有要看的退出码 1。平时一两秒，网络慢时半分钟。它查这些：

| 项 | 什么时候要看 |
|---|---|
| 磁盘 | 不到 20 GB，转 PDF 和发布 Wiki 会失败 |
| 索引 | 比语料库旧 |
| 记忆大小 | `MEMORY.md` 超过 150 行或 25 KB |
| 脚本 | 有语法错 |
| 隔离设置 | 必备清单里的项缺了或被改松 |
| 要用的程序和简报工具 | 找不到，或版本跟钉住的不一样 |
| `gh` 登录、周额度 | 没登录，或周额度用到 95% |
| 定时 | 停了，或过点没跑 |
| 临时目录和留底 | 有留下超过一小时的大临时目录，或最近一份留底超过 8 天 |
| 法器 | `skills/arsenal/` 下的技能在 `~/.claude/skills/` 里的链接缺了、断了、没指到家里这一份，或目录名跟 `SKILL.md` 里的 `name` 不一样。`~/.agents/skills/`、`~/.gemini/skills/`、`~/.gemini/config/skills/` 三处，有那个目录才查 |
| 外部技能 | 五个技能、`agents.md` 和规约文档的链接缺了、断了或指错了地方，清单钉的版本跟克隆对不上，或规约文档读不通 |
| 本机克隆 | `~/Documents/projects/aurelius/maxwell` 不在，或里面还有没提交的改动、没推到 GitHub 的提交（detached HEAD 上的也算） |

「要看」的每条会写怎么办。

**安全动作**：隔离设置被改松时，它会先停下读外部网页。

## 留底和退回

```bash
python3 skills/internalization/scripts/home.py snap --why '<改什么>'
python3 skills/internalization/scripts/home.py diff <时间戳>
python3 skills/internalization/scripts/home.py restore <时间戳> <文件>
```

留底收规矩、技能、记忆、设置、账本、日报和周报，跳过缓存、看起来是密钥的文件，和法器的图、图页（要的话去仓库里取），留最近 30 份。`restore` 动手前会把现在的也存一份。`MEMORY.md` 里要去掉的行得用 `orca bot memory forget`。

## 花费和额度

- 看额度：`orca account list --json` 里 `result.rateLimits.claude` 的 5 小时和周用量。
- 长任务花费：`python3 skills/action/scripts/loop.py cost <任务名> --worktree <路径>`，默认每件上限 40 美元。

三个额度阈值各管各的事：

| 阈值 | 管什么 | 怎么做 |
|---|---|---|
| 周额度 95% | `home.py doctor` 自检提醒 | 自检点名，先做快完的和便宜的 |
| 5 小时或周额度 97% | 定时巡检 | 巡检自己跳过 |
| 周额度 100% | 总规矩（见 [SOUL.md](../../../SOUL.md)） | 可以用到 100%，不自己降档 |

## 用哪个模型

以 [SOUL.md](../../../SOUL.md) 的写法为准：默认 Claude Code 加 Sonnet 5.6 加 xhigh，Opus 你点名才用，Orca 里能调用的别的本地 Agent 也能派，派活时写明（额度规矩见上表）。照搬时换成你自己的选择。花费记录出现没见过的模型，先看是不是 `loop.py` 价目表里还没有的正常新模型；不是，再当请求被换了模型。

## 磁盘

转 PDF 和发布 Wiki 吃磁盘和内存，PDF 每 40 页的内存峰值约 3.6 GB。自检会点名留下的大临时目录。脚本和会话的临时文件放系统临时目录下的一个文件夹里，做完删掉。

## 换电脑怎么恢复

旧电脑上推完、合进 `main`、`repo.py pull` 一次，看到 `repo.py look` 打印「跟 main 一样，没有要推的」再搬，旧电脑先别清。旧电脑已经不在的：先把 GitHub 上没合的 `rules/` 分支合进 `main` 再拷（自己关掉没合的除外）；最后一次推送以后记的拿不回来。

- **从仓库能拿回来的**：规矩、技能、脚本、点过头的语料、合进 `main` 的记忆和 `data/`、说明和网站程序。
- **不用备份（能重建）**：索引和同步仓库。
- **要自己备份的**：
  1. 扫描用的词表、笔记、扣下名单和放行名单（`data/` 下 `private-` 开头的几份和 `public-ok.txt`）；
  2. 各处设置和隔离用例；
  3. 你扣下的文件；
  4. 没点头的语料和在售书的原文；
  5. 会话记录和留底；
  6. 视频成片和配音；
  7. Orca 自动写的记忆流水；
  8. 日报、周报和它们的账本（`data/private-reports/`）；
  9. 压缩包和旧备份；
  10. 家目录里另建的顶层目录和文件。

恢复时按 [安装步骤](../user-guide/install.md) 走一遍，再放回自己备份的部分。第 1 步里「`MEMORY.md` 用 Orca 给你建的那份」是给照搬的人写的：换自己的电脑，仓库里的 `MEMORY.md` 和 `memory/` 要拷回来。

这时同步脚本还没有记录，第一次推之前先拿一遍：

```bash
python3 skills/internalization/scripts/repo.py pull --look
python3 skills/internalization/scripts/repo.py pull
```

扣下名单没放回去，它停在「没有 data/private-hold.json，不知道哪些要扣下」。`MEMORY.md` 还是 Orca 新建的那份，它停在两边都改过、一个都不写，换成仓库那份再跑。都放对了它就跑完：缺的文件写回来，家里跟 `main` 一样时打印「main 上没有要拿回家的改动」。然后：

```bash
python3 skills/perception/scripts/kb.py index
python3 -I skills/daily-brief/scripts/brief.py tools --install
python3 -I skills/_evals/run.py
python3 skills/internalization/scripts/home.py snap --why '<换电脑后的第一份>'
python3 skills/internalization/scripts/home.py doctor
```

自检没有「要看」、脚本测试全过，就算恢复好了。定时要重新建，做法见 [定时和巡检](../user-guide/skills-scheduling.md)。
