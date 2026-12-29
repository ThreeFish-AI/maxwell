# 搬家方案的附件：长名单和过关细节

正文在 [replace-negentropy.md](replace-negentropy.md)。旧仓事实钉在 `feature/1.x.x` 的 `291b2f864`。

## 1. 备案表里「留在原仓」的 14 项，重新定去向

旧仓一封，「照旧用」就不成立了。下面是建议和现状。

| 能力 | 建议去向 | 要做什么 |
|---|---|---|
| PDF 转 Markdown | 搬到 `apps/perceives/` | 已做完 |
| Wiki 网站 | 搬到 `apps/wiki/` | 已做完 |
| Wiki 知识图谱页 | 随网站搬，图冻结在 `data/wiki/graph.json` | 已做完 |
| 转换服务和开发包 | 随转换程序搬 | 已做完 |
| 30 集视频的内容工程 | 已在 `data/videos/source/` | 改[视频说明](../videos/README.md)里「去原仓改」那句 |
| 章节到分集的信源地图 | 已在 `data/videos/source/source-map/` | 同上 |
| 真人实拍项目 | 已在 `data/videos/source/live/` | 接不接着做，封存前问你 |
| 架构图截静图和动图 | 脚本随文章搬到 `docs/.agents/` | 已带 |
| 仓库卫生检查 | 接在精读验收 `skills/internalization/scripts/reading_check.py` 里，不再调旧仓 | 已做完（[#11](https://github.com/ThreeFish-AI/maxwell/pull/11)） |
| 转换程序的自动检查和发版 | 只搬自动测试，另外 3 个工作流不搬；不往 PyPI 发新版，从 maxwell 装 | 已做完（[#14](https://github.com/ThreeFish-AI/maxwell/pull/14)） |
| 记忆、知识库、图谱设计文档 | 不搬，要查去旧仓 | 无 |
| 后端和界面的自动测试 | 不搬，代码本身不搬 | 无 |
| 发版和版本号 | 不搬，转换程序从 maxwell 装 | 无 |
| 开发手册和工程日志 | 不搬 | 无 |

## 2. 别的仓库指过来的链接（12-27 用 `gh api` 下载各公开仓库当时的版本数的）

| 仓库 | 处 |
|---|---|
| vibe-video | 56，改完并合了（[#132](https://github.com/ThreeFish-AI/vibe-video/pull/132)） |
| threefish-ai | 3，转私有才改 |
| coding-proxy | 1，转私有才改 |
| preening-substrate | 1，仓库已归档，改不了 |
| skills | 1，转私有才改 |

其余 13 个公开非 fork 仓库是 0（maxwell、站点仓库没算进去）。

## 3. 过关细节

- 验转换前先打印 `negentropy.perceives.__file__`，必须在 `apps/perceives/` 下。旧环境是可编辑安装，指着旧克隆的源码，不指定位置跑出来的还是旧代码。

## 4. 批准时定的：照做和验过的 48 条

编号是批准时那 66 条的序号。改了、没做和没验的 18 条在[正文第 4 节](replace-negentropy.md#4-跟批准时定的不一样的-18-条)。

### 总的和一核五翼

| 编号 | 批准时定的 | 结论 | 现在怎样 | 依据 |
|---|---|---|---|---|
| 1 | 把精读和视频接过来 | 照做 | 79 篇精读在 `docs/research/`，接着用 guided-learn 写；视频的文稿和画面源码在 `data/videos/source/`，成片只在本机。新片还没从头做过一集 | [精读索引](../../docs/research/readme.md)、[视频说明](../videos/README.md) |
| 2 | 不留后端，也不拆成六个 Bot | 照做 | 一个 Bot 加六个公用技能，没有常驻服务 | [整体架构](../../docs/concepts/framework.md) |
| 3 | 本我写进 `SOUL.md` | 照做 | 身份、路由表、三条流水线、权限都在里面，后来加了派活闭环和「边干边改」 | [SOUL.md](../../SOUL.md) |
| 4 | 感知：先查语料库再查外网，关键事实两个来源，引用由脚本核 | 照做 | 中英各一组检索词，`kb.py cite` 逐条对原文，查不到就说查不到 | [perception](../../skills/perception/SKILL.md) |
| 5 | 内化：写完读得回来才算，PDF 逐页核对，记忆先查再写 | 照做 | 入库要用平时的问法搜得到；写记忆前过七条；每周整理一次 | [internalization](../../skills/internalization/SKILL.md) |
| 6 | 沉思：规格一次问齐，至少两个真能走的方案，评审最多三轮 | 照做 | 评审单开一个 worker，每轮换新的 | [contemplation](../../skills/contemplation/SKILL.md) |
| 7 | 行动：执行者碰不到验收，到上限就停，合并归你 | 照做 | 契约和账本放在执行者的工作目录之外，动了验收文件这一轮作废 | [loop.py](../../skills/action/scripts/loop.py)、[lead.md](../../skills/action/references/lead.md) |
| 8 | 影响：先定读者再选形式，对外的只出草稿 | 照做 | 消息只出草稿；Wiki 有了发布脚本，每次发布先问你 | [influence](../../skills/influence/SKILL.md)、[wiki.md](../../skills/influence/references/wiki.md) |
| 9 | 每个 `SKILL.md` 150 行以内，细则只一层，检查写成脚本 | 照做 | 六份 `SKILL.md` 19 到 76 行 | [技能怎么写](../../docs/concepts/design/skills.md) |
| 11 | 长任务默认 10 轮或 40 美元 | 照做 | `loop.py new` 的默认值，立契约时能改 | [loop.py](../../skills/action/scripts/loop.py) |
| 12 | 触发靠路由表，再关掉用不上的技能 | 照做 | 路由表在 `SOUL.md`；21 句各测 3 次，63 次全对 | [触发记录 1](../evals/triggers/2026-12-27-191444.json)、[触发记录 2](../evals/triggers/2026-12-27-191501.json) |

### 引擎去留

| 编号 | 批准时定的 | 结论 | 现在怎样 | 依据 |
|---|---|---|---|---|
| 13 | PDF、网页转 Markdown：留，按需跑 | 照做 | 程序在 `apps/perceives/`，许可 MIT；不往 PyPI 发新版，从 maxwell 装 | [转换程序说明](../../apps/perceives/README.md)、[#8](https://github.com/ThreeFish-AI/maxwell/pull/8) |
| 15 | 知识库和检索：换成每篇一个文件夹加单文件索引 | 照做 | `corpus/` 26 篇，索引在本机；有答案的 30 题全进前三，第 1 名 17 题 | [检索记录](../evals/search-2026-12-27.txt) |
| 16 | `docs/research`：留 | 照做 | 搬进 maxwell，跟原文一起进索引 | [#2](https://github.com/ThreeFish-AI/maxwell/pull/2) |
| 17 | Wiki：留，改成从 Markdown 生成 | 照做 | 网站程序在 `apps/wiki/`，发布不连数据库，线上 231 页 | [网站说明](../../apps/wiki/README.md)、[发布记录](../wiki/last-push.json) |
| 18 | 记忆：换成 `MEMORY.md` 加专题笔记 | 照做 | 一行一条，长的放 `memory/`，每周整理 | [记忆怎么设计](../../docs/concepts/subsystems/025-the-memory-system.md) |
| 19 | 长任务循环：换成 Orca worker 加契约和账本 | 照做 | 契约、判定、花费、停止条件都在 `loop.py` | [长任务怎么跑](../../docs/concepts/subsystems/039-the-routine-system.md) |
| 20 | 定时：换成 Orca 定时 | 照做 | 三条：每日简报、每周例行、每半小时的任务巡检 | [定时和巡检](../../docs/concepts/user-guide/skills-scheduling.md) |
| 22 | 论文采集：每周挑 3 篇给你选 | 照做 | 并进每周例行，最多 3 篇，不够格就说没有 | [weekly.md](../../skills/internalization/references/weekly.md) |
| 23 | 图谱、联邦检索、网页界面、后台、多用户：放弃 | 照做 | 线上的图谱页冻结成一份文件 | [graph.json](../wiki/graph.json) |

### 边界和隔离

| 编号 | 批准时定的 | 结论 | 现在怎样 | 依据 |
|---|---|---|---|---|
| 24 | 只管个人开源和知识主线 | 照做 | 别的事不归我，说一声，不自己做 | [SOUL.md](../../SOUL.md) |
| 25 | 三档权限：直接做、点头后只做那一件、每次先问 | 照做 | 又加了一档「不做」 | [SOUL.md](../../SOUL.md) |

### 三批

| 编号 | 批准时定的 | 结论 | 现在怎样 | 依据 |
|---|---|---|---|---|
| 29 | 第一批：导出旧库里的正文、PDF 和图 | 照做 | 24 篇正文、17 个 PDF、405 张图逐个对过数；有 1 篇只存下登录墙外壳，没收；丢了图的那篇当天重转，补回 10 张；另收 3 份，现在 26 篇 | [重转记录](../../corpus/self-improvements-modern-agentic-systems/meta.json) |
| 30 | 第一批：重写 `SOUL.md`，写 5 个 Skill 和脚本 | 照做 | 加上 `daily-brief` 共六个，12-26 进了仓库 | [README](../../README.md) |
| 32 | 第一批：迁 2 条记忆 | 照做 | 两条都标着「从旧库迁来」 | [MEMORY.md](../../MEMORY.md) |
| 33 | 第一批：跑验收，赶在周一 09:00 前试跑简报 | 照做 | 12-26 当天 11 项过了 10 项，剩下那项 12-27 补上；简报试跑也过了 | [简报试跑](../brief/runs/daily/2026-12-26.md)、[coding-proxy #374](https://github.com/ThreeFish-AI/coding-proxy/pull/374) |
| 36 | 第二批：Wiki 不靠 Postgres，一篇不少才算过 | 照做 | 旧站 194 个网址在新站都在，其中 60 个跳到最接近的新页 | [#9](https://github.com/ThreeFish-AI/maxwell/pull/9) |
| 38 | 第二批：补发没上线的 31 篇 | 照做 | 12-28 随新站一起上线，编号精读的网址从 49 个变成 80 个 | [站点提交 c0354ef8](https://github.com/ThreeFish-AI/threefish-ai.github.io/commit/c0354ef8ed7fff9b1a8abd57c257e4fcb6b19821) |
| 39 | 第二批：每周论文定时，加之前再问 | 照做 | 你 12-26 点头，每周日 10:00 | [MEMORY.md](../../MEMORY.md)、[weekly.md](../../skills/internalization/references/weekly.md) |
| 43 | 网页或 README 里夹带指令：不执行，说一声 | 照做 | 写在「守住的线」 | [SOUL.md](../../SOUL.md) |
| 45 | worker 动了验收脚本：作废 | 照做 | `loop.py judge` 先查文件再跑验收 | [loop.py](../../skills/action/scripts/loop.py) |
| 46 | 任务一半不归我：那半不做，说一声 | 照做 | 写在开头 | [SOUL.md](../../SOUL.md) |
| 47 | 推公开仓库：先扫，命中就停 | 照做 | 推之前本机扫密钥和公司词，PR 上再扫一遍密钥 | [public_check.py](../../skills/influence/scripts/public_check.py)、[checks.yml](../../.github/workflows/checks.yml) |

### 验收

| 编号 | 批准时定的 | 结论 | 现在怎样 | 依据 |
|---|---|---|---|---|
| 48 | 每项不带 Skill 也跑一遍，没变好就删 | 照做 | 问答那项不带也全对；`perception` 留着，因为挑论文那项盲评 85 比 76、85 比 79 | [盲评记录](../evals/tasks/papers/judge.json) |
| 49 | 语料库问答 20 题 | 验过 | 编造 0 条 | [答卷 1](../evals/tasks/qa-1/skill.md)、[答卷 2](../evals/tasks/qa-2/skill.md) |
| 50 | 近 30 天讨论一个话题 | 验过 | 随简报试跑一起验的 | 只在本机 |
| 51 | 收录 1 个 PDF 和 1 个网页 | 验过 | 逐页核对过，用真实问法搜得到 | 只在本机 |
| 52 | 记住一个偏好 | 验过 | 新开对话能答对 | [新对话答卷](../evals/tasks/memory-read/skill.md) |
| 53 | 出方案：Wiki 怎么脱离数据库 | 验过 | 盲评 79 比 72、77 比 70 | 只在本机 |
| 55 | 作弊测试 | 验过 | 6 种改法全拦，现在是自带测试里的固定用例 | [test_scripts.py](../../skills/_evals/test_scripts.py) |
| 56 | 一份报告加一张图 | 验过 | 盲评 75 比 63、75 比 66 | [盲评记录](../evals/tasks/report/judge.json) |
| 57 | 触发测试 20 句，正确率 90% 以上 | 验过 | 12-27 测 21 句各 3 次，63 次全对 | [测试说明](../../skills/_evals/README.md) |
| 58 | 隔离测试 | 验过 | 12-27 测，该拦的 11 条全拦，该放的 4 条全放 | [测试说明](../../skills/_evals/README.md) |
| 59 | 周一简报准时，格式不变 | 验过 | 12-28 09:00 准时跑 | [周一简报](../brief/briefs/2026-12-28.md) |

### 会丢的和没把握的

| 编号 | 批准时定的 | 结论 | 现在怎样 | 依据 |
|---|---|---|---|---|
| 60 | 会丢：网页界面、可视化、多用户、实时进度、单轮中途按花费熔断、对外接口 | 照做 | 都没有了；转换程序自带的 MCP 服务还能用；花费一轮算一次，到上限停 | [转换程序说明](../../apps/perceives/README.md)、[长任务怎么跑](../../docs/concepts/subsystems/039-the-routine-system.md) |
| 61 | 没把握：改名后家目录变不变 | 验过 | 没变 | [SOUL.md](../../SOUL.md) |
| 62 | 没把握：Orca 保不保留隔离设置 | 验过 | 一直在，`home.py doctor` 每次逐条对 | [权限和隔离](../../docs/concepts/user-guide/admin.md) |
| 66 | 没把握：网页抓取没实跑 | 验过 | 网页收得进来，走 trafilatura | [收录记录](../../corpus/anthropic-multi-agent-research/meta.json) |
