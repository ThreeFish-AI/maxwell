# 测试怎么跑

都在家目录里跑。改了 Skill 或脚本，先跑前两项，它们不花钱。

PR 改到 `skills/`、推进 `main` 时，GitHub 的[自动检查](../../.github/workflows/checks.yml)会跑第一项，带 `--max-skips 0`：有测试被跳过就红。

搬到别的电脑上，第一项和触发测试直接能跑。检索题的答案在作者的语料库、精读和踩坑记录里，要换成自己的题；隔离测试的用例只在本机，写法见 `run_isolation.py` 开头。

**跑之前先看**：`run_isolation.py`、`run_triggers.py`、`run_task.py`、`judge.py` 都带 `--dangerously-skip-permissions` 开新会话，不问就执行。先按[安装步骤](../../docs/concepts/user-guide/install.md)第 7 步把隔离设置配好，任务别碰信不过的网页。

| 改了什么 | 跑什么 | 要多久 | 最近一次结果（不带日期的是 2026-12-27） |
|---|---|---|---|
| 任何脚本 | `python3 -I skills/_evals/run.py` | 三到七分钟，机器越忙越久 | 619 项全过（2026-12-28 在工作区跑的，2 项要家目录的同步仓库，跳过）：脚本 253，同步 168，扫描 21，转换 19，论文 18，巡检 33，挡旧仓 6，小毛病 101 |
| `kb.py` 或索引 | `python3 skills/_evals/run_search.py` | 几秒 | 有答案的 30 题全部排进前三，第 1 名 17 题；没答案的 10 题有 9 题提示了查不到（输出在 `data/evals/search-2026-12-27.txt`） |
| `.claude/settings.json` | `python3 skills/_evals/run_isolation.py` | 半分钟，会用一点额度 | 该拦的 11 条全拦，该放的 4 条全放，没有多出来的工具（输出在 `data/evals/isolation-2026-12-27.txt`） |
| 描述、`SOUL.md` 的路由表 | `python3 skills/_evals/run_triggers.py`，用 `--only` 分两半同时跑 | 一分钟，会用额度 | 2026-12-29：新增的 6 句（叫系部名的 5 句、只是提到这类词的 1 句）各 3 次，原来 21 句各 1 次，39 次全对（输出在 `data/evals/triggers/`） |
| Skill 的步骤 | `python3 skills/_evals/run_task.py <任务名> --say '…'`，再加 `--base` 跑一遍不带 Skill 的 | 5 到 30 分钟，会用额度 | 见 `data/evals/tasks/runs.jsonl` |

- **两份成品谁好**：`python3 skills/_evals/judge.py <任务名> --ask '当时让做的事'`，交给没参与过的评审盲评，甲乙对调评两次。分数差在 5 分以内当作打平，再自己核一遍两边的关键数字。
- **问答对不对**：`python3 skills/_evals/score_qa.py qa-1 qa-2`，逐条核对答卷里的引文是不是原文。
- 题目 `questions.jsonl` 由没看过检索代码的会话出，检索词 `queries.jsonl` 由只看到问题的会话写。补题也照这个分工，别自己出题自己答。
- 带 Skill 跑出来的没有比不带的好，就删掉那个 Skill 或那一步。
