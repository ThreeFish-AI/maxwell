# 外部技能接入的报告

九个外部技能和全局规约 `agents.md` 现在只链接、不拷贝地接进了 Maxwell：清单、规矩、自检和两份实跑记录都在这个 PR 里，验收命令 12 项全过，全套脚本测试 646 项全过。PR 是 [#25](https://github.com/ThreeFish-AI/maxwell/pull/25)，它上面「公开扫描」那一格是红的，只因为那段 mp3 扫不了，见「没把握的地方」。评审（82 分）查出三处，改法见「评审后改的三处」。中途我出过两次错，把两处改动写进了 Bot 的家目录，已经退回并核对过，写在「我出的错」里。（追记：样音已从公开仓库移出，仅留本机 `~/.orca/bots/attention/data/checks/external-skills/vibe-tts-edge.mp3`。）

## 改了什么、为什么

| 要交的 | 改在哪 | 为什么 |
|---|---|---|
| 清单 | `skills/action/references/external-skills.json` | 九个技能和 `agents.md` 各写归属、钉的版本、什么时候用、规矩在哪一份、跟 Maxwell 哪里不一样、以谁为准。版本是对着链接指到的克隆此刻的 HEAD 核过再写的，十项都对得上 |
| 人读的说明只改一处 | `docs/concepts/design/skills.md` | 「版本清单在 README」改成指向清单。`git grep` 了 `docs/`，说外部技能版本在 README 里的只有这一处 |
| `SOUL.md` 三处 | `SOUL.md` | 讲先后、技能自带的检验例外、`vibe-stock` 的路由行和放哪，另在「我管哪些事」里加上诊股。整份从 8,938 字节到 9,855 字节，净增 917 |
| 派活模板 | `skills/action/references/worker.md` | 结尾多一行，以 Maxwell 为准；「不用会话里的子代理」后面补上例外；模板里多一行，写明改技能走仓库里的 `skills/…`，工作区的 `.claude/skills/` 只拿来读 |
| 坐照的对抗目标和 presets 的旧规矩 | `SOUL.md`、`skills/action/references/presets.md` | 主会话后来定的：路由表里坐照对抗的写成「肤浅」，五个系部各对抗一种熵增，不另起名字；`presets.md` 结构熵减那节的旧规矩改成技能自带的核验留在干活的 worker 会话里跑，跟 `SOUL.md` 的例外一致 |
| 规矩两条 | `skills/action/SKILL.md` | `commit` 技能推之前先扫；外部技能的毛病写进报告交主会话走 `rsi`，`commit` 和 `pr-feature` 走普通 PR |
| 自检多一样 | `skills/internalization/scripts/home.py` | `doctor` 多查「外部技能」，一共 13 样，这一样单独跑 0.12 秒。`Home` 多 6 项用例 |
| 说明跟着对齐 | `docs/concepts/operations/maintenance.md`、`docs/concepts/user-guide/quickstart.md`、`docs/concepts/subsystems/040-routine-multi-agent-faculty.md` | 自检表多一行；quickstart 不再写「外部技能它不查」；多 Agent 那份说明补上检验例外 |
| 模型 | `SOUL.md`、`skills/action/references/lead.md`、`worker.md` 和上面两份说明 | worker 默认改回 Opus 5.6 加 max，主人 12-29 23:02 定的；家目录那份 23:07 已经改了，这次把仓库里的对齐。主人 12-30 00:07 又纠正了一句，Maxwell 不绑 Claude Code，Orca 里能调用的本地 Agent 都能派：`SOUL.md`、`lead.md`、`maintenance.md` 和 `040-routine-multi-agent-faculty.md` 四处逐字改成「默认 Claude Code 加 Opus 5.6 加 max，别的本地 Agent 也能派」；`worker.md` 两行命令里的 `--model claude-opus-5-6` 没动 |
| 证据 | `data/checks/external-skills/` | mp3（追记：样音已从公开仓库移出，仅留本机）、review-once 记录、这份报告 |

提交按根因分了五笔，证据和这份报告另算，模型的改动单独一笔，所以前四笔里 `SOUL.md`、`worker.md` 等文件还是旧说法。踩坑记录多一条 I-281，见「我出的错」。

### 评审后改的三处

评审给了 82 分，查出三处，分三笔提交在同一个分支上，别的没动：

- **索引表丢了 I-280**：我登记 I-281 时把索引表最后一行（I-280）替换掉了，没接在它后面，详情块还在、索引里点不到。那一行从基线逐字取回，放在 I-281 前面。基线的索引表从 I-269 直接跳到 I-280，没有 I-270 到 I-279 的行，所以它后面紧跟的就是 I-281。现在索引 269 行、详情块 269 个，两边 ID 一一对应。
- **「东西放在哪」前后对不上**：上一段说诊股的台账留在 `~/.vibe-stock/`，下一段还写「外面只留三样」。并成一处说：上一段那句删掉，下一段改成「外面只留四样」，诊股的台账、报告是第四样，也不是我的资产，放在哪、不搬进家目录、不进公开仓库都写在这一句里。顺带把上一段「只有成片例外」的「只有」两个字去掉了，不然它跟第四样又对不上。
- **检验例外漏了 vibe-video**：照它的 `SKILL.md`、`references/04-verification.md` 和 `references/05-prose-refinement.md` 核过，它有两处要派子代理做检验：④ 双重校验（真实性、易懂性）可由两个独立子代理并行做，⑤ 成文评审是改稿者不自评、另起独立子代理，直到 REWRITE=0。名单里加的是「`vibe-video` 的双重校验和成文评审」，`SOUL.md` 和 `040-routine-multi-agent-faculty.md` 的同一句一起补。它 ⑤ 的改稿也可以交给独立子代理做，那是干活不是检验，没往名单里加。

## 验收命令两次的输出

命令：`python3 -B <Bot 家目录>/data/checks/external-skills/check.py`。

改动前，12-29 23:13 在基线 `f26406f` 上原样跑，退出码 1：

```text
1 清单列全了：没过：skills/action/references/external-skills.json 在 HEAD 里没有，该交这份清单
2 版本对得上：没过：skills/action/references/external-skills.json 在 HEAD 里读不到或读不通，版本没得对
3 文档链接齐：过
4 SOUL 写了先后：没过：SOUL.md 里没有「external-skills.json」；SOUL.md 里没有「以 Maxwell 为准」；SOUL.md 里没有「技能自带的检验」；SOUL.md 里没有「vibe-stock」；SOUL.md 里没有「.vibe-stock/」；路由表里没有一行同时有 vibe-stock 和一个系部名
5 派活模板写了：没过：worker.md 里没有「agents.md」；worker.md 里没有「以 Maxwell 为准」；worker.md 里没有「Playwright」；worker.md 里没有「扫」；worker.md 里没有「Orca 事项」
6 规矩补 commit 和 rsi：没过：SKILL.md 里没有「commit」，该写明外部技能的 commit 怎么用；SKILL.md 里没有「rsi」，该写明自改进回路怎么走
7 自检多一样：没过：doctor 输出里没有以「好」开头、含「外部技能」的一行（开头几行是：要看  语料库还没有索引，先跑 kb.py index／要看  data/settings-must.json 没有／要看  jobs 查不了：FileNotFoundError），该有一条外部技能自检且这会儿是好的
8 证据在仓库里：没过：data/checks/external-skills/vibe-tts-edge.mp3 在 HEAD 里没有或不超过 10 KB（0 字节），该放一段真配出来的音频；data/checks/external-skills/review-once.md 在 HEAD 里没有或不超过 300 字节（0 字节），该放真跑过的记录；data/checks/external-skills/report.md 在 HEAD 里没有或不超过 300 字节（0 字节），该放真跑过的记录
9 只动该动的：过
10 能公开：过
11 写法合规：过
exit=1
```

改动后，12-30 00:13 在 `937161c` 上跑（清单、规矩、自检、踩坑记录和模型五笔都提交了，三份证据还没进 HEAD），退出码 1，只剩第 8 项：

```text
1 清单列全了：过
2 版本对得上：过
3 文档链接齐：过
4 SOUL 写了先后：过
5 派活模板写了：过
6 规矩补 commit 和 rsi：过
7 自检多一样：过
8 证据在仓库里：没过：data/checks/external-skills/vibe-tts-edge.mp3 在 HEAD 里没有或不超过 10 KB（0 字节），该放一段真配出来的音频；data/checks/external-skills/review-once.md 在 HEAD 里没有或不超过 300 字节（0 字节），该放真跑过的记录；data/checks/external-skills/report.md 在 HEAD 里没有或不超过 300 字节（0 字节），该放真跑过的记录
9 只动该动的：过
10 能公开：过
11 写法合规：过
exit=1
```

证据提交以后（`681b8c3`），12-30 00:17 再跑，退出码 0：

```text
1 清单列全了：过
2 版本对得上：过
3 文档链接齐：过
4 SOUL 写了先后：过
5 派活模板写了：过
6 规矩补 commit 和 rsi：过
7 自检多一样：过
8 证据在仓库里：过
9 只动该动的：过
10 能公开：过
11 写法合规：过
exit=0
```

这份输出是从 `681b8c3` 的 HEAD 读出来的；把这段贴进报告以后的提交，交活前我又跑了一遍，结果在交活的消息里。

评审改的三处提交以后（`53e9345`），12-30 02:36 再跑。验收脚本这会儿已经多了第 12 条「踩坑记录的索引没断」（12-30 02:35 换的新版），12 项全过，退出码 0：

```text
1 清单列全了：过
2 版本对得上：过
3 文档链接齐：过
4 SOUL 写了先后：过
5 派活模板写了：过
6 规矩补 commit 和 rsi：过
7 自检多一样：过
8 证据在仓库里：过
9 只动该动的：过
10 能公开：过
11 写法合规：过
12 踩坑记录的索引没断：过
```

## vibe-tts 怎么跑的

照 `vibe-tts` 的 `SKILL.md` 做：先看 `--help`，脚本当黑盒；用 edge 引擎（默认，联网，免密钥），没碰 index-tts，没克隆声音。

```bash
UV_CACHE_DIR=<临时>/uv-cache UV_PYTHON_INSTALL_DIR=<临时>/uv-python VIBE_TTS_DATA_DIR=<临时>/data VIBE_TTS_STORE= \
uv run --no-project --with edge-tts --with mutagen <vibe-tts 的克隆>/scripts/vibe_tts.py say \
  --text '蜜蜂找到花蜜回巢以后，会跳一种八字舞，用摆尾的方向和时间的长短，告诉同伴花蜜在哪个方向、离蜂巢有多远。' \
  --voice zh-CN-XiaoxiaoNeural --out-dir <临时>/out --out-name vibe-tts-edge
```

- **回执**：`{"path": "<临时>/out/vibe-tts-edge.mp3", "durationSec": 10.344, "sampleRate": 24000, "engine": "edge", "style": "zh-CN-XiaoxiaoNeural", "cached": false, "chunks": 1}`，退出码 0，连装依赖 11 秒。
- **产物**：62,064 字节，10.344 秒，24 kHz 单声道，48 kbps；开头 `fff364` 是 MPEG 帧同步，`afinfo` 也读得出同样的时长；sha256 是 `def049c92749287d7a2616f0235e2b5bc4368fde8f0942f7ce86d7e854773fa9`。拷进 `data/checks/external-skills/vibe-tts-edge.mp3` 的那份哈希相同。
- **发出去的**：只有这一句给 edge 的语音接口，外加从 PyPI 下载 `edge-tts`、`mutagen` 和它们的依赖，共 14 个包。版本没锁，这次装到的是 edge-tts 7.4.3、mutagen 1.48.1、aiohttp 3.14.5。
- **没碰家目录**：`~/.cache/uv` 和 `~/Library/Application Support/vibe-tts` 的修改时间前后一样，那段时间 `~/.cache/uv` 下没有新文件；uv 的缓存在临时目录里（21 MB），`VIBE_TTS_DATA_DIR` 指的临时目录跑完是空的。
- **没验证的**：我听不了，只核了文件头、时长、码率和哈希，没核读出来的字对不对。

## review-once 怎么跑的

用 `review-once` 评 `skills/internalization/scripts/home.py` 新写的那一段，Git fallback 模式，审查范围收窄到那一段。跑了三次，一共修掉 5 处（4 处 P3、1 处 P2），最后一次过门时独立 reviewer 没有 Finding，状态是已收敛（独立复审）。reviewer 子代理四个实例都留在这个 worker 会话里跑。每轮查出什么、怎么修的、送审记录和不够 Finding 门槛的观察，都在 `data/checks/external-skills/review-once.md`。

## 测试和扫描

| 命令 | 结果 |
|---|---|
| `python3 -I skills/_evals/test_scripts.py Home` | 最后一次改动之后 14 项通过 |
| `python3 -I skills/_evals/test_scripts.py Place` | 通过 |
| `python3 -I -X cpu_count=5 skills/_evals/run.py`，全套，同时 5 个进程 | 第一遍 646 项、1 项没过、507 秒，没过的是 `Place.test_家目录外只碰说好的几处`；改掉以后第二遍 646 项全过、599 秒；证据和这份报告提交以后，在 `e2ec73e` 上第三遍 646 项全过、884 秒；四处说法改了以后，在 `674b802` 上第四遍 646 项全过、578 秒；评审改的三处提交以后，在 `53e9345` 上第五遍 646 项全过、595 秒。跳过 2 项，是 `Older` 那两条，要家目录的同步仓库才跑得了 |
| `python3 -B skills/influence/scripts/public_check.py` 扫改过的 14 个文件 | 报「扫了 20 份，没有命中」；推送前按 Git 模式对 `origin/main` 再扫一遍（它一个提交一个提交地看，份数跟着提交数变），文本都没有命中。两遍都只有 mp3 扫不了（音视频），所以退出码 1 |
| PR 上的自动检查，第一次跑在 `6a93122` 上 | 「改了哪块」过。「公开扫描」没过，日志是「扫了 28 份，没有命中」「有 1 份没扫：`data/checks/external-skills/vibe-tts-edge.mp3`」，退出码 1；照 CI 的做法在本地复现，输出一样。「脚本」在 macOS 上排队 15 分钟被取消，第二次（`2479a36`）同样被取消；第三次（`674b802`）排到了机器，「脚本」过，日志是「646 项，0 项没过，666 秒」，「公开扫描」还是只因为 mp3 没过，「全部通过」跟着红。之后的提交（规矩里的三处说法、评审改的三处和这份报告）只动文档和记录，它们的检查结果以 PR 的检查页为准。（追记：样音已从公开仓库移出，仅留本机。） |
| `git grep -n -i sonnet` | 规矩里只剩 `skills/action/scripts/loop.py` 的价目表和 `skills/_evals/test_scripts.py` 测署名的夹具；其余见下一节 |

本地跑全套用了 `-X cpu_count=5`，是为了同时不超过四五个进程，CI 用的是 6。

提交没走 `commit` 技能：它的签名跟这次指定的尾注不一样，第 4 步又是一批一推。我直接用 git 按仓库一贯的 `type(Topic): 中文摘要;` 提交，尾注用任务指定的那行，推之前先扫了两遍。

## 没把握的地方

- **`Place` 那条不变量的白名单是主人定的**，我没往里加 `.vibe-stock`，改成清单里不写 `vibe-stock` 的目录，指向 `SOUL.md`。`SOUL.md` 的「东西放在哪」里写 `~/.vibe-stock/` 的那句不在那条测试的扫描范围里；以后 `skills/` 下要写这个路径，得先把它加进白名单。
- **`presets.md` 跟新加的例外原来说法不一，现在已对齐**：结构熵减那一节原先写「它要的独立盲审由评审来做，说明里写明别另派」，跟 `SOUL.md` 的例外相反。主会话定了以 `SOUL.md` 为准，那一句改成「它自带的核验（Verifier 子代理）留在干活那个 worker 的会话里跑，PR 的评审照旧单开 worker。」
- **路由表加了诊股那一行，没跑触发测试**：它会用额度，`triggers.jsonl` 里也没有诊股的题。
- **doctor 有两个盲区**：`commit`、`pr-feature`、`preening-substrate` 在同一个仓库、HEAD 相同，链接指错了兄弟目录查不出来；克隆有未提交的改动或不在默认分支时，HEAD 对得上但内容不一样，也查不出来。
- **mp3 让「公开扫描」只能是红的**：`public_check.py` 见了音视频就报「没扫」、退出码 1，没有「主人看过了」的放行名单，这一轮又不让改它和 `.github/`。这段 mp3 进了仓库，那一格就红。三次运行的 CI 日志我都核过，没扫的只有它，文本都没有命中。要它绿，得给扫描脚本加一份看过的音视频名单，或者 mp3 不进仓库，两样都超出这次的范围，要主人定。mp3 的 sha256 在「vibe-tts 怎么跑的」里，主人听一遍就能核。
- **vibe-tts 没锁版本**，重跑装到的包可能不同；uv 这次用的是 3.14.10 的临时解释器，不是系统的 3.15.2。
- **review-once 的 Token 没有全实测**：reviewer 四个实例是实测，主 Agent 那部分是估的；第一次运行的送审包是我发坏的，细节在记录里。

## 目标之外看见的、要主会话定的

- **`README.md` 两处过期**：第 119 行还写着「外部技能和 Playwright 它不查」；第 102 行还抄着版本，`vibe-video` 写的是 `53c1f2a`，实际是 `99b9ab55d`。这次不让动 README，PR #24 在重写它，要对齐到那件活里。
- **仓库里 `MEMORY.md` 第 19 行还是旧说法**：基线 `f26406f` 上记着「以后派的 worker 默认用 Claude Code + Sonnet 5.6 + max」。主会话说家里那行 12-29 23:07 已经换掉；`MEMORY.md` 归 Orca 管，直接改会被放回来，我没动，仓库里这份等它同步。
- **`docs/concepts/framework.md` 第 22 行也该对一眼**：它写着「家目录之外只剩简报工具和转换环境」，没算要改的仓库，现在诊股的台账、报告也留在外面。这次说好别的都不动，我没改，要不要跟着 `SOUL.md` 对齐，要主会话定。
- **`loop.py fence` 拦不住经链接的 Bash 写入**：隔离设置里的 `Edit(<家>/**)` 只拦改文件的工具，见下一节。主会话定了以后另做，这次只在派活的模板里加了一行提醒。
- **`sonnet` 剩下的命中都不是规矩**：`MEMORY.md` 1 处；`data/` 下 52 份日志、补丁、草稿和方案共 119 处（其中 `data/plan/replace-negentropy.md` 3 处，家里那份已经写成现在的说法；这份报告自己引用了 3 处）；`corpus/` 15 份精读原文 26 处；`docs/` 16 份调研笔记、图和历史踩坑记录 39 处（`docs/.agents/issue.md` 占 10 处）；`apps/perceives/tests/fixtures/` 一份网页夹具 3 处。
- **一处提交号不用改**：`docs/research/self-evolution/263-rewriting-their-own-rules.md` 里有 `rsi` 的提交号，是引用的永久链接，不是版本清单。

## 我出的错

12-29 23:22 前后，我照 Skill 工具加载后报的目录 `.claude/skills/action/`，用脚本改了 `SKILL.md` 和 `references/worker.md`。maxwell 的工作区里这条路径是 `loop.py fence` 放的链接，指到 Bot 的家目录，两处新增直接写进了家目录正在用的规矩，绕过了 Git。`git status` 里找不到刚改的文件才发现，按替换过的字符串逐条退回：`SKILL.md` 跟家目录最近一份留底（23:05）的哈希相同，`worker.md` 跟那份留底只差主会话自己后来改的两行模型名；两份文件的大小回到 2469 和 8645 字节。从写错到退回不到两分钟，文件的修改时间变了，那段时间里主会话有没有读到改坏的版本，我不知道。改动重写到 `skills/action/` 下，坑记成了 I-281。

第二处错是评审查出来的，见「评审后改的三处」的第一条：12-29 往 `docs/.agents/issue.md` 登记索引行时，我替换了最后一行而不是接在它后面。这个坑没另登一条，主会话要的话再登。
