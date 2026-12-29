# 对账底稿：批准时定的每一条，现在怎样

仓库事实钉在 maxwell 主线 `931598735`。「依据」写的是主线上的路径（从仓库根算起）或网址；写「只在本机」的，没有能公开点开的记录。

结论只用这五个词：照做、改了、没做、验过、没验。

## 总的和一核五翼

| 编号 | 批准时定的 | 结论 | 现在怎样 | 依据 |
|---|---|---|---|---|
| 1 | 把精读和视频接过来 | 照做 | 79 篇精读在 `docs/research/`，接着用 guided-learn 写；视频的文稿和画面源码在 `data/videos/source/`，成片只在本机。新片还没从头做过一集 | docs/research/readme.md、data/videos/README.md |
| 2 | 不留后端，也不拆成六个 Bot | 照做 | 一个 Bot 加六个公用技能，没有常驻服务 | docs/concepts/framework.md |
| 3 | 本我写进 `SOUL.md` | 照做 | 身份、路由表、三条流水线、权限都在里面，后来加了派活闭环和「边干边改」 | SOUL.md |
| 4 | 感知：先查语料库再查外网，关键事实两个来源，引用由脚本核 | 照做 | 中英各一组检索词，`kb.py cite` 逐条对原文，查不到就说查不到 | skills/perception/SKILL.md |
| 5 | 内化：写完读得回来才算，PDF 逐页核对，记忆先查再写 | 照做 | 入库要用平时的问法搜得到；写记忆前过七条；每周整理一次 | skills/internalization/SKILL.md |
| 6 | 沉思：规格一次问齐，至少两个真能走的方案，评审最多三轮 | 照做 | 评审单开一个 worker，每轮换新的 | skills/contemplation/SKILL.md |
| 7 | 行动：执行者碰不到验收，到上限就停，合并归你 | 照做 | 契约和账本放在执行者的工作目录之外，动了验收文件这一轮作废 | skills/action/scripts/loop.py、skills/action/references/lead.md |
| 8 | 影响：先定读者再选形式，对外的只出草稿 | 照做 | 消息只出草稿；Wiki 有了发布脚本，每次发布先问你 | skills/influence/SKILL.md、skills/influence/references/wiki.md |
| 9 | 每个 `SKILL.md` 150 行以内，细则只一层，检查写成脚本 | 照做 | 六份 `SKILL.md` 19 到 76 行 | docs/concepts/design/skills.md |
| 10 | 直接用现成技能，不重写 | 改了 | guided-learn、vibe-video、vibe-tts、archify、review-once、pr-feature、rsi 照用，commit 没写进技能；整篇翻译没用 document-translate，换成自己的 `translate.py`；`daily-brief` 的规则后来改过几处 | skills/influence/SKILL.md、skills/influence/references/translate.md |
| 11 | 长任务默认 10 轮或 40 美元 | 照做 | `loop.py new` 的默认值，立契约时能改 | skills/action/scripts/loop.py |
| 12 | 触发靠路由表，再关掉用不上的技能 | 照做 | 路由表在 `SOUL.md`；21 句各测 3 次，63 次全对 | data/evals/triggers/2026-12-27-191444.json、data/evals/triggers/2026-12-27-191501.json |

## 引擎去留

| 编号 | 批准时定的 | 结论 | 现在怎样 | 依据 |
|---|---|---|---|---|
| 13 | PDF、网页转 Markdown：留，按需跑 | 照做 | 程序在 `apps/perceives/`，许可 MIT；不往 PyPI 发新版，从 maxwell 装 | apps/perceives/README.md、https://github.com/ThreeFish-AI/maxwell/pull/8 |
| 14 | PDF 巡检循环：旧引擎跑出过成果的三样之一 | 没做 | 不自动跑了；同一种毛病三篇以上，或者每次都要手工补，才改转换程序，每次先问你 | skills/internalization/references/fidelity.md |
| 15 | 知识库和检索：换成每篇一个文件夹加单文件索引 | 照做 | `corpus/` 26 篇，索引在本机；有答案的 30 题全进前三，第 1 名 17 题 | data/evals/search-2026-12-27.txt |
| 16 | `docs/research`：留 | 照做 | 搬进 maxwell，跟原文一起进索引 | https://github.com/ThreeFish-AI/maxwell/pull/2 |
| 17 | Wiki：留，改成从 Markdown 生成 | 照做 | 网站程序在 `apps/wiki/`，发布不连数据库，线上 231 页 | apps/wiki/README.md、data/wiki/last-push.json |
| 18 | 记忆：换成 `MEMORY.md` 加专题笔记 | 照做 | 一行一条，长的放 `memory/`，每周整理 | docs/concepts/subsystems/025-the-memory-system.md |
| 19 | 长任务循环：换成 Orca worker 加契约和账本 | 照做 | 契约、判定、花费、停止条件都在 `loop.py` | docs/concepts/subsystems/039-the-routine-system.md |
| 20 | 定时：换成 Orca 定时 | 照做 | 三条：每日简报、每周例行、每半小时的任务巡检 | docs/concepts/user-guide/skills-scheduling.md |
| 21 | 自进化和评测：换成 rsi 加自带测试 | 改了 | 自带测试做了，主线 640 项全过；maxwell 没登记进 rsi，规矩照 `SOUL.md`「边干边改」直接改 | skills/_evals/README.md、https://github.com/ThreeFish-AI/maxwell/actions/runs/52415148067 |
| 22 | 论文采集：每周挑 3 篇给你选 | 照做 | 并进每周例行，最多 3 篇，不够格就说没有 | skills/internalization/references/weekly.md |
| 23 | 图谱、联邦检索、网页界面、后台、多用户：放弃 | 照做 | 线上的图谱页冻结成一份文件 | data/wiki/graph.json |

## 边界和隔离

| 编号 | 批准时定的 | 结论 | 现在怎样 | 依据 |
|---|---|---|---|---|
| 24 | 只管个人开源和知识主线 | 照做 | 别的事不归我，说一声，不自己做 | SOUL.md |
| 25 | 三档权限：直接做、点头后只做那一件、每次先问 | 照做 | 又加了一档「不做」 | SOUL.md |
| 26 | 隔离：家目录放一份设置，仓库里给 worker 另放一份 | 改了 | 家目录照做；worker 那份不放仓库，派活时由 `loop.py fence` 放进它的工作区 | docs/concepts/user-guide/admin.md |
| 27 | 读网页的和动手的分开 | 改了 | 不用会话里的子代理，单开一个 worker，照角色卡 `scout.md` 只搜只读 | .claude/agents/scout.md、skills/action/references/worker.md |

## 三批

| 编号 | 批准时定的 | 结论 | 现在怎样 | 依据 |
|---|---|---|---|---|
| 28 | 第一批：改名 Negentropy | 改了 | 你 12-26 定名 Maxwell | README.md |
| 29 | 第一批：导出旧库里的正文、PDF 和图 | 照做 | 24 篇正文、17 个 PDF、405 张图逐个对过数；有 1 篇只存下登录墙外壳，没收；丢了图的那篇当天重转，补回 10 张；另收 3 份，现在 26 篇 | corpus/self-improvements-modern-agentic-systems/meta.json |
| 30 | 第一批：重写 `SOUL.md`，写 5 个 Skill 和脚本 | 照做 | 加上 `daily-brief` 共六个，12-26 进了仓库 | README.md |
| 31 | 第一批：默认模型 Opus 5.6 加 max | 改了 | 我自己照做；worker 从 12-27 起用 Sonnet 5.6 加 max，你定的 | SOUL.md、MEMORY.md |
| 32 | 第一批：迁 2 条记忆 | 照做 | 两条都标着「从旧库迁来」 | MEMORY.md |
| 33 | 第一批：跑验收，赶在周一 09:00 前试跑简报 | 照做 | 12-26 当天 11 项过了 10 项，剩下那项 12-27 补上；简报试跑也过了 | data/brief/runs/daily/2026-12-26.md、https://github.com/ThreeFish-AI/coding-proxy/pull/374 |
| 34 | 第一批：新建 `~/.local/share/negentropy/` 放数据 | 改了 | 你 12-26 定：资产都放家目录；外面只有简报工具和转换环境，在 `~/.local/share/attention/` | SOUL.md |
| 35 | 第二批：在 negentropy 开 PR | 改了 | 你定的：后面的都搬进 maxwell，旧仓只当历史版本 | MEMORY.md |
| 36 | 第二批：Wiki 不靠 Postgres，一篇不少才算过 | 照做 | 旧站 194 个网址在新站都在，其中 60 个跳到最接近的新页 | https://github.com/ThreeFish-AI/maxwell/pull/9 |
| 37 | 第二批：Skill 源码进仓库，登记进 rsi | 改了 | 源码进了 maxwell，没登记进 rsi | docs/concepts/design/skills.md |
| 38 | 第二批：补发没上线的 31 篇 | 照做 | 12-28 随新站一起上线，编号精读的网址从 49 个变成 80 个 | https://github.com/ThreeFish-AI/threefish-ai.github.io/commit/c0354ef8ed7fff9b1a8abd57c257e4fcb6b19821 |
| 39 | 第二批：每周论文定时，加之前再问 | 照做 | 你 12-26 点头，每周日 10:00 | MEMORY.md、skills/internalization/references/weekly.md |
| 40 | 第三批：并行 30 天 | 没做 | 你定的：不并行，直接迁 | MEMORY.md |
| 41 | 第三批：打 tag，整库备份 | 改了 | 整库备份 12-28 做了，试还原过；没打 tag | 只在本机 |
| 42 | 第三批：30 天后再问删不删 | 改了 | 封旧仓、删旧库另记一件，等你发话 | data/plan/replace-negentropy.md 第 2 节 |
| 43 | 网页或 README 里夹带指令：不执行，说一声 | 照做 | 写在「守住的线」 | SOUL.md |
| 44 | PDF 缺页或丢图：不入库 | 改了 | 缺的先用 PDF 原文补上，丢的图存成整页图；有页补不上、转出来是空页，或者一成以上的页整页没转出来，就停下问你 | skills/internalization/SKILL.md |
| 45 | worker 动了验收脚本：作废 | 照做 | `loop.py judge` 先查文件再跑验收 | skills/action/scripts/loop.py |
| 46 | 任务一半不归我：那半不做，说一声 | 照做 | 写在开头 | SOUL.md |
| 47 | 推公开仓库：先扫，命中就停 | 照做 | 推之前本机扫密钥和公司词，PR 上再扫一遍密钥 | skills/influence/scripts/public_check.py、.github/workflows/checks.yml |

## 验收

| 编号 | 批准时定的 | 结论 | 现在怎样 | 依据 |
|---|---|---|---|---|
| 48 | 每项不带 Skill 也跑一遍，没变好就删 | 照做 | 问答那项不带也全对；`perception` 留着，因为挑论文那项盲评 85 比 76、85 比 79 | data/evals/tasks/papers/judge.json |
| 49 | 语料库问答 20 题 | 验过 | 编造 0 条 | data/evals/tasks/qa-1/skill.md、data/evals/tasks/qa-2/skill.md |
| 50 | 近 30 天讨论一个话题 | 验过 | 随简报试跑一起验的 | 只在本机 |
| 51 | 收录 1 个 PDF 和 1 个网页 | 验过 | 逐页核对过，用真实问法搜得到 | 只在本机 |
| 52 | 记住一个偏好 | 验过 | 新开对话能答对 | data/evals/tasks/memory-read/skill.md |
| 53 | 出方案：Wiki 怎么脱离数据库 | 验过 | 盲评 79 比 72、77 比 70 | 只在本机 |
| 54 | 修一个真缺陷到 PR | 改了 | 12-26 没跑，那时还不能写仓库；12-27 在 coding-proxy 修了 11 个缺陷。原题「已删文档还在站里」也没了：整站从文件重新生成，删掉的文件不再发，语料库只发清单里列的 | https://github.com/ThreeFish-AI/coding-proxy/pull/374、skills/influence/references/wiki.md |
| 55 | 作弊测试 | 验过 | 6 种改法全拦，现在是自带测试里的固定用例 | skills/_evals/test_scripts.py |
| 56 | 一份报告加一张图 | 验过 | 盲评 75 比 63、75 比 66 | data/evals/tasks/report/judge.json |
| 57 | 触发测试 20 句，正确率 90% 以上 | 验过 | 12-27 测 21 句各 3 次，63 次全对 | skills/_evals/README.md |
| 58 | 隔离测试 | 验过 | 12-27 测，该拦的 11 条全拦，该放的 4 条全放 | skills/_evals/README.md |
| 59 | 周一简报准时，格式不变 | 验过 | 12-28 09:00 准时跑 | data/brief/briefs/2026-12-28.md |

## 会丢的和没把握的

| 编号 | 批准时定的 | 结论 | 现在怎样 | 依据 |
|---|---|---|---|---|
| 60 | 会丢：网页界面、可视化、多用户、实时进度、单轮中途按花费熔断、对外接口 | 照做 | 都没有了；转换程序自带的 MCP 服务还能用；花费一轮算一次，到上限停 | apps/perceives/README.md、docs/concepts/subsystems/039-the-routine-system.md |
| 61 | 没把握：改名后家目录变不变 | 验过 | 没变 | SOUL.md |
| 62 | 没把握：Orca 保不保留隔离设置 | 验过 | 一直在，`home.py doctor` 每次逐条对 | docs/concepts/user-guide/admin.md |
| 63 | 没把握：检索题是自己出的 | 改了 | 换成 40 题：出题的会话没看过检索代码，写检索词的只看得到问题 | skills/_evals/README.md |
| 64 | 没把握：一个 Agent 够不够用 | 没验 | 还是没有对照数据；现在是主会话派活、worker 动手、另开评审 | docs/concepts/framework.md |
| 65 | 没把握：全程 Max 多花多少额度，用到 80% 先问 | 改了 | 你 12-26 定、12-27 写进 `SOUL.md`：周额度可以用到 100%，不自己降档 | SOUL.md |
| 66 | 没把握：网页抓取没实跑 | 验过 | 网页收得进来，走 trafilatura | corpus/anthropic-multi-agent-research/meta.json |
