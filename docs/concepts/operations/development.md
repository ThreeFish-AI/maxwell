---
title: 改它自己
description: 家目录是正本、GitHub 存历史，目录各放什么，改完跑哪些测试，怎么推上去和拿回来。
sidebar_position: 1
---

# 改它自己

这一页讲改 Maxwell 的规矩、技能和脚本时的流程。要维护自己那份的人看。

## 家目录是正本

生效的是 Maxwell 家目录里的那一份。GitHub 仓库只存历史和备份，本机没有第二份工作目录。改规矩就改家目录，命令也从那里跑。

两类例外要注意：

- **网站程序和这些说明页**：走 PR 改，见 [长任务怎么跑](../subsystems/039-the-routine-system.md)。
- **收 PDF 的转换程序**：跑的是家目录 `apps/perceives/` 的代码，要的包装在家目录外。改了代码直接影响收录，改了 `uv.lock` 要按 [安装步骤](../user-guide/install.md) 第 3 步重装。

## 目录各放什么

| 路径 | 是什么 |
|---|---|
| `SOUL.md` | 身份、路由表、权限 |
| `skills/` | 六个公用技能和评测，各会话用的都是这一份 |
| `skills/arsenal/` | 法器：四个能单独装的技能，各带自己的说明、测试和知识索引，靠主目录里的链接加载，见 [技能怎么写](../design/skills.md#一个技能长什么样) |
| `corpus/` | 收录的原文 |
| `data/` | 索引、简报、草稿、报告、账本和存档 |
| `MEMORY.md`、`memory/` | 记忆和专题笔记 |
| `.claude/` | 隔离设置和角色卡 |

新东西放进家目录里，不散到别处；视频成片例外，单独放 `~/Documents/video/`。家目录之外另留简报工具、转换环境、要改的仓库，以及诊股的台账和报告（在 `~/.vibe-stock/`，不搬进家目录，也不进公开仓库），见 [本体和会话](../framework.md#本体和会话)。

## 改之前先留底

```bash
python3 skills/internalization/scripts/home.py snap --why '<改什么>'
```

跟上一份一样就不存，留最近 30 份。改坏了用 `home.py diff` 看差在哪，`home.py restore <时间戳> <文件>` 退回单个文件。

## 改完跑哪些测试

| 改了什么 | 跑什么 | 花费 |
|---|---|---|
| 任何脚本 | `python3 -I skills/_evals/run.py` | 不花钱 |
| `skills/arsenal/` 下的 | 同上。改到哪个，它自己的测试整套跑；没改到的只查说明书、链接和脚本能不能启动 | 不花钱，改到 `vibe-video` 要多等几分钟 |
| `kb.py` 或索引 | `python3 skills/_evals/run_search.py` | 不花钱 |
| 隔离设置 | `python3 skills/_evals/run_isolation.py` | 用一点额度 |
| 技能描述、`SOUL.md` 路由表 | `python3 skills/_evals/run_triggers.py` | 用额度 |
| 技能的步骤 | `run_task.py` 带技能和不带技能各跑一次 | 用额度，几分钟到半小时 |

脚本测试和触发测试换台电脑直接能跑；检索题和隔离用例要换成自己的。详见 [测试说明](../../../skills/_evals/README.md)。

## 推到 GitHub

### 推什么，不推什么

- **推**：脚本里写死的那几处：规矩、技能、脚本、点过头的语料，以及 `MEMORY.md`、`memory/`、`data/`、`docs/`、`apps/`。`corpus/` 只推 [public-corpus.txt](../../../skills/internalization/public-corpus.txt) 里列的目录，照搬这套的话先清空它：不想公开的不写，只许放摘要的写进 `ONLY`，超过 200 页或 40 万字、看过可以放全文的写进 `WHOLE`，两边都没有的长目录不推。记忆会公开，不想公开的事别往 `MEMORY.md` 和 `memory/` 里写。
- **不推**：家目录里另建的顶层目录（也不提示），密钥和凭据文件，扫描用的词表、笔记和名单，各处设置和隔离用例，索引和同步仓库这类能重建的，会话记录（`.jsonl`，手写的评测题和自己的账本除外）、运行状态和留底，压缩包，视频成片和配音，简报采集的原始数据，日报和周报（`data/private-reports/`），Orca 自动写的记忆流水，你扣下的，没点过头的语料。完整规则见 `repo.py --help` 开头那段。
- **扣下清单**：写进 `data/private-hold.json`，格式是 `{"路径": "为什么扣下"}`，写目录就管它里面的全部；一个都不扣也要写 `{}`。改名或挪走以后名单要跟着改，不然会停下。

### 怎么推

```bash
python3 skills/internalization/scripts/repo.py look
python3 skills/internalization/scripts/repo.py push --why '<type(Topic): 中文摘要;>' --new <文件或目录>
```

- **先看再推**：`look` 列改动、点出要点名的、扫一遍，不推。先把结果给你看，你点头才 `push` 到工作分支，之后开 PR；扫描没命中是前提，不代替点头。
- **`--new` 点名**：`data/`、`memory/`、`MEMORY.md` 里新增和改过的文件每次都要用 `--new` 点名，别处只有新文件要点名。
- **首次清点名单**：`data/`、`memory/`、`MEMORY.md` 第一次推还要过 `data/drafts/maxwell/data-releasable.tsv`（每行 blob 号、Tab、路径），只认你认过的：名单外的、清点以后改过的，列出来停下。
- **大语料、PDF 扫描与导出试跑**：超过 200 页或 40 万字的语料目录要在 `WHOLE` 或 `ONLY` 里登记，没登记不推。推 `corpus/` 时会过一遍扫描：整份公开的原文扫文字，按文件头认得出的图片和 PDF 里的图扫不了、照推；PDF 带附件、链接以外的批注、表单或追加保存的旧版本，或者查不成的，一律拦下；扫描命中的、别的看不了的图和大文件，要你看过才放行。推之前 `repo.py` 还会把要推的树导出来、按 README 的命令跑一遍，跑不通不推。

## 有人在 GitHub 上改过

按发生的场景分两种处理：

### `main` 上合进了新改动

合进 `main` 的改动只能用 `repo.py pull` 拿回家。每次有东西合进 `main`，下次推之前先 pull 一次，自己的 PR 刚合掉也一样。先看会写什么、删什么，再拿：

```bash
python3 skills/internalization/scripts/repo.py pull --look
python3 skills/internalization/scripts/repo.py pull
```

两边都改过、改得不一样的，它一个都不写，把文件列出来：

- 照它给的命令看 `main` 那一版，在家里那份上合好，再跑 `repo.py pull --mine <路径>`：点到名的留家里的，别的照写。
- 整份要 `main` 那版的，存进家里那个文件就不用点名。

### 分支或 PR 状态变了

PR 关了没合、分支没了、`main` 被倒回、别人往分支上推过，用 `repo.py saw <提交号>` 认下状态：

- `saw` 只认 GitHub 上的状态，`main` 上的改动它不收。
- 提交号用脚本停下时打出来的那个。
- 分支上别人改过、家里又不一样的文件，跑 `saw` 时同样用 `--mine` 逐个点名。

## 怎么知道成了

`repo.py look` 打印「跟 main 一样，没有要推的」，说明两边一致；改过脚本的，脚本测试全过。
