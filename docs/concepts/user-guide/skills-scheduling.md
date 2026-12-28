---
title: 定时和巡检
description: 现有三条定时各做什么、怎么加一条和停一条、巡检表怎么读，以及怎么确认定时还活着。
sidebar_position: 9
---

# 定时和巡检

这一页讲 Maxwell 自己会按时做的事，以及怎么增减。想让它定时干活、或看不懂巡检表的人看。

## 现有三条定时

| 定时 | 做什么 | 在哪跑 | 照哪份规矩 |
|---|---|---|---|
| 工作日早上的每日简报 | 采集、挑选、核对、登记，出当天的简报 | 自己的一段固定对话 | [daily-brief](../../../skills/daily-brief/SKILL.md) |
| 每周一次的每周例行 | 论文、记忆和规矩、公开仓库、安全告警、体检五件事 | 自己的一段固定对话 | [weekly.md](../../../skills/internalization/references/weekly.md) |
| 每半小时一次的巡检「任务巡检：收尾与推进」 | 看停着的活，能收的收掉，没人接的接上 | 主聊天 | [patrol.md](../../../skills/action/references/patrol.md) |

每周例行的结果存进数据目录的周报。记忆和规矩那一项它自己改，最多动三处，改了哪一处写一句；你定过的、会放宽权限、多花钱或多公开东西的，只提不改；别的几项只报告，要动手的等你点头。巡检在主聊天里做，响之前有一道前置检查：没有新情况就跳过，不叫醒主聊天，不花额度：

```bash
python3 skills/action/scripts/patrol.py gate
```

5 小时或周额度用到 97% 时也跳过，清零后自己接上。

## 加一条

跟它说清楚就行，每次它都会先问你三件事：几点跑、做什么、没事时要不要吭声。一个请求对应一条定时。它先看这个 Bot 有哪些触发方式，建好之后手动跑一次，看到真结果才算建成：

```bash
orca automations trigger-options --bot <名字>
orca automations run <id>
```

反复跑的定时固定在一段自己的对话里：过程和结果都留在那段，不每次新开，也不往主聊天里发。只有巡检接着主聊天跑，用 `--runs-in chat`。不指的话定时每次另开会话，所以要先开一段、查到它的 id：

```bash
orca orchestration send --to bot:<名字> --chat new --type handoff --subject '<定时的名字>' --body-file <文件>
orca bot chats
```

建定时（或改已有的）时带上 `--runs-in chat:<对话 id>`，前置检查里放一句 `orca bot chats open <对话 id> --bot <名字> || true`，对话被关掉时能自己打开；末尾的 `|| true` 别省，不然那段对话被删了，定时会整个跳过，不报错。提示词要写全：读哪个技能、交什么、失败怎么办、没事就只回 `NO_REPLY`。固定对话的提示词再加两句：前几次的内容只当历史，这次的现查；最终回复之前把这段对话压缩一次，下次不用花钱重读。规则见 [action 的「建定时」](../../../skills/action/references/lead.md#建定时)。

## 停一条

改几点跑、停掉、删除，都是每次先问的事。自己动手时：

```bash
orca automations list
orca automations edit <id> --disabled
orca automations edit <id> --enabled
orca automations remove <id>
```

`remove` 会连运行记录一起删，只想暂停就用 `edit` 那两条。

## 巡检在看什么

- 工作区停满 10 分钟就看，不管派活的聊天忙不忙。
- 事项和没有工作区的 PR 停半小时才看；写着在做、没有 worker 在跑、聊天又忙着的，给它一小时。
- 能清的清：PR 已合进基线、东西都存好的工作区，清掉前从头再核一遍，分支保留。有密钥类文件的一律不清。
- 该它推的：主聊天派的当场接着做；别的对话派的，先看那段对话说了什么，停了或没提到才催。
- 该你定的，先查清检查和冲突再问你。
- 等 CI、等额度、等别人回话的，记成「外面」，下次再看。

## 巡检表怎么读

巡检有话说时给一张表，每条一行：

| 哪件 | 现在 | 接下来 |
|---|---|---|
| 一件活的人话名字（工作区名） | 卡在哪、进展到哪 | 开头是 `要你定`、`我`、`等`、`清掉了` 之一，`我` 指 Maxwell |

「要你定」排最前，写清定什么、建议哪个、为什么。只列这次状态变了或每天该过一遍的；一条都没有时只回 `NO_REPLY`。

## 定时还活着吗

自检会报「几个定时都开着」，停了或过点没跑的点名：`python3 skills/internalization/scripts/home.py doctor`。每次运行的历史看 `orca automations runs`。固定的那段对话被关掉了会自己打开；整段删掉的话那次会失败，要重开一段再指过去。
