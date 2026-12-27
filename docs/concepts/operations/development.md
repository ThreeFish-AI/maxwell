---
title: 改它自己
description: 家目录是正本、GitHub 存历史，目录各放什么，改完跑哪些测试，怎么推上去和拿回来。
sidebar_position: 1
---

# 改它自己

这一页讲改 Maxwell 的规矩、技能和脚本时的流程。要维护自己那份的人看。

## 家目录是正本

生效的是 Maxwell 家目录里的那一份。GitHub 仓库只存历史和备份，本机没有第二份工作目录。改规矩就改家目录，命令也从那里跑。

网站程序、转换程序和这些说明页在仓库里，走 PR 改，见 [长任务怎么跑](../subsystems/039-the-routine-system.md)。

## 目录各放什么

| 路径 | 是什么 |
|---|---|
| `SOUL.md` | 身份、路由表、权限 |
| `skills/` | 六个技能和评测 |
| `corpus/` | 收录的原文 |
| `data/` | 索引、简报、草稿、报告、账本和存档 |
| `MEMORY.md`、`memory/` | 记忆和专题笔记 |
| `.claude/` | 隔离设置和子代理做法 |

新东西放进家目录里，不散到别处；只有视频成片单独放。

## 改之前先留底

```bash
python3 skills/internalization/scripts/home.py snap --why '<改什么>'
```

跟上一份一样就不存，留最近 30 份。改坏了用 `home.py diff` 看差在哪，`home.py restore <时间戳> <文件>` 退回单个文件。

## 改完跑哪些测试

| 改了什么 | 跑什么 | 花费 |
|---|---|---|
| 任何脚本 | `python3 -I skills/_evals/run.py` | 不花钱 |
| `kb.py` 或索引 | `python3 skills/_evals/run_search.py` | 不花钱 |
| 隔离设置 | `python3 skills/_evals/run_isolation.py` | 用一点额度 |
| 技能描述、`SOUL.md` 路由表 | `python3 skills/_evals/run_triggers.py` | 用额度 |
| 技能的步骤 | `run_task.py` 带技能和不带技能各跑一次 | 用额度，几分钟到半小时 |

脚本测试和触发测试换台电脑直接能跑；检索题和隔离用例要换成自己的。详见 [测试说明](../../../skills/_evals/README.md)。

## 推到 GitHub

同步只推清单里的东西：`.gitignore`、`LICENSE`、`README.md`、`SOUL.md`、`skills/`、`.claude/agents`、简报来源配置、图标和 `corpus/`。记忆、账本、隔离设置和词表不推。

```bash
python3 skills/internalization/scripts/repo.py look
python3 skills/internalization/scripts/repo.py push --why '<type(Topic): 中文摘要;>' --new <新文件或目录>
```

`look` 列改动、新文件单独列出、扫一遍，不推。先把结果给你看，你点头才 `push` 到工作分支，之后开 PR；扫描没命中是前提，不代替点头。超过 200 页的语料目录要在脚本里登记（在售的书只放摘要，看过可以放全文的另列），没登记不推。推之前它会把要推的树导出来、按 README 的命令跑一遍，跑不通不推。

## 有人在 GitHub 上改过

先把改动拿回家目录，再记一笔：

```bash
python3 skills/internalization/scripts/repo.py saw <提交号>
```

提交号用 `look` 打出来的那个。对不上就说明中间又有人改过，把新的改动也看一遍。

## 怎么知道成了

`repo.py look` 打印「跟仓库里的一样，没有要推的」，说明两边一致；改过脚本的，脚本测试全过。
