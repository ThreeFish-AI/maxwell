---
name: action
description: 改代码、修缺陷、实现功能、跑到通过为止、建定时，交一个验收过、等主人合并的 PR。主人说「修一下」「实现」「跑到测试全过」「每周跑一次」，或方案已经点头要动手时使用。不用于出方案（contemplation）和写报告、出图、做视频（influence）。
---

# 行动

「通过」只认程序回执：同一条验收命令，动手前跑是红的，做完跑是绿的，中间没人动过它。执行者说「好了」不算。

命令在家目录里跑，`LOOP` 指 `python3 skills/action/scripts/loop.py`。Orca 的具体命令、给 worker 和评审的模板在 [references/worker.md](references/worker.md)，第 2 步之前读它。

## 0. 能不能动

- **是谁的**：只动主人点名的个人开源仓库，别的一律不碰，先问主人。
- **点过头没有**：主人点头的是哪一件，就只做那一件。没点过头，先给一段：改什么，验收命令，大概多久、多少钱。
- **额度够不够**：`orca account list --json` 里 Claude 的周用量到了 80%，先问主人。

过关：说得出是哪句话点的头。

## 1. 立验收

依赖升级、补测试、清规则、熵减、整理文档这五类，先看 [references/presets.md](references/presets.md)，验收命令和要保护的文件都是现成的。

写一条命令：缺陷还在就退出码非 0，修好就是 0。它要测到主人在意的那个结果，不是「测试文件存在」这种替身。要新写脚本就由我写，放在 `data/checks/<任务>/`，命令里用绝对路径，不交给执行者写。

`LOOP new` 立契约，它自动保护命令里提到的文件（仓库外的记哈希）、Makefile、conftest.py 和 CI 配置，别的用 `--protect` 补。把打印出来的指纹记到 Item。

过关：在没改过的 worktree 上 `LOOP judge` 一次，结果是「不通过」，而且失败的原因就是要修的那件事，不是缺依赖。

## 2. 派 worker

一件事一个 worker，独立 worktree，Claude Code + Opus 5.6 + max。worker 不读我家目录的设置，先 `LOOP fence --worktree <路径>` 把隔离放进去，不然它会带着全部连接器上工。说明里写全：目标，不做什么，验收命令，不能动的文件，先提交不推送。

过关：`fence` 说放好了，回执显示 worker 已经开工，Item 挂上了它。

## 3. 判一轮

worker 报告做完后，按顺序来：

1. `LOOP judge`：先查有没有动受保护的文件，再跑验收命令。
2. 派一个新的 `reviewer`，只给目标、`diff.patch` 和 `check.log`，不给 worker 的自述。结果存成文件，`LOOP review` 记下。
3. `LOOP cost` 记花费。改了页面的，自己打开 worker 交的截图看一遍，没有截图不算做完。
4. `LOOP next` 给结论，照它做：
   - **达标**：去第 4 步。
   - **继续**：把失败的输出和它列的教训发回同一个 worker，一轮只修一个根因。
   - **停**：停下来，把卡在哪、试过什么、花了多少告诉主人。

作废（动了验收脚本或契约）就停，不替它圆场，原样告诉主人。

**小改动**：一个根因、两个文件以内、一眼看得出对错的，judge 一次，我自己看完 diff 就去第 4 步，不走评审和记账。

过关：`LOOP next` 说「达标」；小改动是 judge 通过加我看过 diff。

## 4. 开 PR

1. `python3 skills/influence/scripts/public_check.py --git <worktree> --base origin/feature/1.x.x`，仓库是公开的，有命中就先处理。
2. 让 worker 推送，用 `pr-feature` 开 PR，跟到检查全绿、没有冲突、没有没回的评审意见。
3. 我用 `gh pr view` 和 `gh pr checks` 自己看一遍，再告诉主人可以合并，附链接、验收命令前后两次的输出、花费。

合并归主人。

## 5. 收尾

踩到新坑，让 worker 在同一个 PR 里登记 `docs/.agents/issue.md`。结果写到 Item。以后做法要变的，走 internalization 的「记住」。

## 建定时

每次都先问主人：几点、做什么、没事时要不要吭声。一个请求一条定时。

- 先跑 `orca automations trigger-options --bot <我的名字>` 看有哪些触发方式。
- 定时开的是新会话，不记得这次对话。提示词写全：读哪个 Skill，交什么，失败怎么办，没事就只回 `NO_REPLY`。路径用家目录下的相对路径。
- 建好先 `orca automations run <id>` 手动跑一次，看到真结果才算建成。
