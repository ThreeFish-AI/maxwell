# 用 Bot 替代 Negentropy 工程：方案和进度

更新到 2026-12-29 15:12。长名单在[附件](replace-negentropy-附件.md)。

## 1. 结论：迁移结案，旧仓和旧库先不动

**三条完成条件都满足，迁移这件结案。** 封旧仓、删旧库另记一件，等你发话。

批准时定的一共 67 条：37 条照做或验过，25 条改了，2 条没做，3 条没验。跟批准时不一样的 30 条见[第 4 节](#4-跟批准时定的不一样的-30-条)，照做和验过的 37 条见[附件第 4 节](replace-negentropy-附件.md#4-批准时定的照做和验过的-37-条)。

| 完成条件 | 怎么过的 |
|---|---|
| 挡住旧仓，精读、Wiki、PDF 转换、检索照样能用 | 主线 `001309214` 上跑过：语料 26 篇，30 道检索题全进前三；索引里 80 条精读（含目录页，正文 79 篇）和 268 条踩坑记录，各带的链接都指得到；真装的转换环境收 PDF（前 3 页）和网页都入得了库 |
| Wiki 从家目录上线过一次 | 12-28 13:37 上线，231 页核过一致，原网址没断、60 个跳转。能退回上一版，退回先问你 |
| 旧库的备份试还原过 | 整库备份试还原过，本机这份核对全对 |

六个技能在别的仓库也用得上了，12-28 做完：架构图和说明是 [#15](https://github.com/ThreeFish-AI/maxwell/pull/15)，22:09 合；技能是 [#18](https://github.com/ThreeFish-AI/maxwell/pull/18)，23:36 合。派活时自动把六个技能链进 worker 的工作区。

脚本里剩下的九条小事也一次改完了：[#19](https://github.com/ThreeFish-AI/maxwell/pull/19)，12-29 07:24 合，「脚本」那格的上限放到 25 分钟（主人点了头）也在里面。

## 2. 另记的一件：封旧仓、删旧库

事项是「封存旧仓 negentropy、删掉旧库（等你发话）」。旧仓旧库现在都不动。

| 做什么 | 动手前先定 | 怎么退回 |
|---|---|---|
| **封旧仓**：停 4 个定时，处理 3 个开着的 Issue，归档 | 只归档，还是归档加转私有；没做完的视频接不接着做；备案表 14 项的去向 | 能解除归档；转了私有，星标回不来。归档后能不能再改公开或私有，GitHub 文档没写 |
| **删旧库**：删库、清残留 | 删不删（单独问你）；先看同一个数据库服务里别的库 | 删库退不回来，只能靠备份 |

- **只归档、保持公开**：链接和主页图表照旧，归档以后内容改不了。
- **归档加转私有**：旧内容不再公开。代价是 maxwell 里两千多处旧仓网址别人打不开（`001309214` 上数的），主页每月的图表刷新会停，11 个星标清零。

## 3. 定下来的做法

**你定的：**

- **派活**：worker 默认 Claude Code 加 Sonnet 5.6 加 max。活都派给 worker，做完开 PR，我评审，认可了再请你许可合并；不拆成一堆收不了口的小件。
- **家目录是正本，maxwell 公开存一份历史和备份。**
- **除视频外的内容都进 maxwell，分批推**：原文、文章、踩坑记录、网站、说明、转换程序、`data/` 走 PR。原始记录（日志、补丁、判定记录）可以公开。推之前扫密钥和公司词，命中就拦下、列给你看。
- **视频按 vibe-video 的规则放 `~/Documents/video/`**。`data/videos/` 里的成片和配音拷贝先留着，不进仓库；文稿、分镜、画面源码进。
- **视频能力只认 vibe-video**，旧片原样放在 `data/videos/`。
- **站名是 Maxwell Wiki**，左上角图标是你的「7C 同心解调」。
- **原文放全文**，Wiki 照着来。

**我提的**（要改就说）：

- **网址一个不断**：精读仍在 `/negentropy/research/…`（前缀是我留着没动的），线上 194 个网址都打得开，对不上的 60 个旧网址跳到最接近的新页。
- **发布前核对**：`docs/` 跟 maxwell 上已推送的不一致就不发。
- **在售的书不放全文**：两本只放摘要和链接。
- **不带旧提交历史**，搬来的文件在 maxwell 里从头计历史。
- **依赖不装在家里。** 新片渲染的依赖装哪儿还没定，我建议装在家外的临时目录。

## 4. 跟批准时定的不一样的 30 条

结论的五个词：照做是照批准的做了，小出入写明；改了是做法、结果或过关线变了，或者只做了一部分；没做就是没做；验过是按批准时的过关线验过、过了；没验是没验过，或者验了没到过关线。编号是对账时排的。写着「你定的」这类的，原话在本机的事项和聊天记录里，没有能公开点开的。加粗的是谁定的、有没有记下原因。

| 编号 | 批准时定的 | 结论 | 现在怎样 | 依据 |
|---|---|---|---|---|
| 9 | 每个 `SKILL.md` 写触发、步骤、过关条件、产出和踩坑清单，150 行以内；细则只一层；检查写成脚本 | 改了 | 六份 19 到 76 行，细则只一层，检查写成了脚本。过关条件有四份写在步骤里；`action` 的写在 `references/lead.md`，`daily-brief` 靠脚本显示「可以发了」才放行。产出和踩坑清单没有每份单列，坑写在用到它的那一步。**我改的**，**没记下原因** | [技能怎么写](../../docs/concepts/design/skills.md)、[lead.md](../../skills/action/references/lead.md)、[daily-brief](../../skills/daily-brief/SKILL.md) |
| 10 | 直接用现成技能，不重写；`daily-brief` 的规则原文保留 | 改了 | guided-learn、vibe-video、vibe-tts、archify、review-once、pr-feature 照用，rsi 只在改 vibe-video 时用；commit 没点名，提交的规矩写在 `action` 里。整篇翻译换成自己的 `translate.py`，**我改的**：document-translate 只管逐块翻，切块和拼回要靠旧后端。`daily-brief` 改过规则：公司的事只用公开说法（**你 12-27 定的**），发之前先过公开扫描（**我加的**） | [influence](../../skills/influence/SKILL.md)、[internalization](../../skills/internalization/SKILL.md)、[contemplation](../../skills/contemplation/SKILL.md)、[action](../../skills/action/SKILL.md)、[translate.md](../../skills/influence/references/translate.md)、[daily-brief](../../skills/daily-brief/SKILL.md)、[MEMORY.md](../../MEMORY.md) |
| 14 | PDF 巡检循环：只列为旧引擎跑出过成果的三样之一，没单独定去留 | 没做 | 不再自动逐篇排队。同一种毛病三篇以上，或者每次都要手工补，才派 worker 改转换程序，每次先问你。**我定的**：改转换程序要写仓库，旧巡检又贵，57 条任务花了 970 美元、过线 16 篇。12-26 给你的备案表里写着「不再自动逐篇排队」，还记着「待批」，**你没单独点过头** | [fidelity.md](../../skills/internalization/references/fidelity.md)、[备案表（转换）](../ledger/parts/convert.jsonl) |
| 19 | 长任务循环：换成 Orca worker，加 12 条契约和花费账本 | 改了 | 契约、判定、花费、停止条件都在 `loop.py`。12 条大部分照搬，有 4 处出入：评审原定用强模型，改成单开 worker 以后跟着用 Sonnet 5.6 加 max（worker 的默认，**你 12-27 定的**）；「一轮只修一个根因」改成没过的一次列全（跟着**你 12-27 定的**闭环改的）；「上下文满了换新会话」和「反思写明证伪过的位置、不能推翻红线」没写成规矩，**没记下原因**。12 条的原文只在本机 | [loop.py](../../skills/action/scripts/loop.py)、[lead.md](../../skills/action/references/lead.md)、[worker.md](../../skills/action/references/worker.md) |
| 21 | 自进化和评测：换成 rsi，加每个 Skill 自带的测试题 | 改了 | 测试题集中在 `skills/_evals/`，主线 640 项全过。改自己的规矩没走 rsi，maxwell 也没登记进去：**你 12-28 要**规矩自己长，但要轻、要省，所以照 `SOUL.md`「边干边改」直接改 | [测试说明](../../skills/_evals/README.md)、[主线检查记录](https://github.com/ThreeFish-AI/maxwell/actions/runs/52415148067)、[SOUL.md](../../SOUL.md) |
| 25 | 三档权限；合并、发布、对外发消息、删除、花钱、改定时每次都问，首版 `SOUL.md` 里还有改它自己 | 改了 | 合并、发布、发消息、花钱照旧每次问。放宽了三处：活完了、东西都存好了的工作区直接清（**你 12-27 定的**）；规矩文件随做随改（**你 12-27 要**我随时更新，12-28 要它自己长），你定过的事、放宽权限、多花钱、多公开仍要你明说；定时只问建、停和几点跑，提示词我自己改（跟着上一处改的）。Notion 从不碰改成你点名才碰（**你 12-27 定的**） | [首版 SOUL.md](https://github.com/ThreeFish-AI/maxwell/blob/74d17e621f6761d9d97897dca68162a2a8919594/SOUL.md)、[SOUL.md](../../SOUL.md)、[MEMORY.md](../../MEMORY.md) |
| 26 | 隔离：家目录放一份设置，关掉账号带来的连接器，再用拒绝规则兜底；仓库里给 worker 另放一份 | 改了 | 家目录照做。worker 那份不进仓库，派活时由 `loop.py fence` 现放进它的工作区，不提交。**我改的**：这样就不用往每个仓库里放 | [权限和隔离](../../docs/concepts/user-guide/admin.md) |
| 27 | 读网页的和动手的分开：查资料的子代理只有搜索、抓取、读文件，没有写权限 | 改了 | 大范围查资料改成单开 worker，好让你在侧栏里看得见、插得上话（**你 12-27 定的**）。代价：原来靠工具清单保证只读，现在工具不限，只靠任务说明要求只读 | [scout.md](../../.claude/agents/scout.md)、[worker.md](../../skills/action/references/worker.md)、[SOUL.md](../../SOUL.md) |
| 28 | 第一批：改名 Negentropy | 改了 | **你 12-26 定名** Maxwell | [README](../../README.md) |
| 31 | 第一批：默认模型 Opus 5.6 加 max | 改了 | 我自己照做；worker 从 12-27 起用 Sonnet 5.6 加 max，**你定的** | [SOUL.md](../../SOUL.md)、[MEMORY.md](../../MEMORY.md) |
| 34 | 第一批：新建 `~/.local/share/negentropy/` 放数据 | 改了 | **你 12-26 定**：资产都放家目录；外面只有简报工具和转换环境，在 `~/.local/share/attention/` | [SOUL.md](../../SOUL.md) |
| 35 | 第二批：在 negentropy 仓库开 PR，合并归你 | 改了 | 合过 5 个，见 67；**你 12-27 定**：后面的都搬进 maxwell，旧仓只当历史版本 | [MEMORY.md](../../MEMORY.md) |
| 36 | 第二批：Wiki 发布不靠 Postgres，新旧产物逐篇比对，一篇不少才算过 | 改了 | 发布不连数据库了，少一篇就停（旧仓 #1266）。搬进 maxwell 上线后，旧站 194 个网址都打得开，但 60 个原页面不在了，只跳到最接近的新页：50 个是旧系统说明，**你 12-27 定**换成 Maxwell 的说明；10 个是精读旧网址，10 月 13 日就并进别的页了 | [旧仓 #1266](https://github.com/ThreeFish-AI/negentropy/pull/1266)、[#9](https://github.com/ThreeFish-AI/maxwell/pull/9)、[redirects.json](../../apps/wiki/redirects.json)、[网址变化](../reports/2026-12-26-batch-2/url-changes.md) |
| 37 | 第二批：Skill 源码和给 worker 的隔离设置进仓库，登记进 rsi | 改了 | 源码 12-26 进了 maxwell，没进 negentropy：**你定单独建仓库**。隔离设置见 26。没登记进 rsi，**没记下原因**，现在的做法见 21 | [74d17e621](https://github.com/ThreeFish-AI/maxwell/commit/74d17e621f6761d9d97897dca68162a2a8919594)、[技能怎么写](../../docs/concepts/design/skills.md) |
| 40 | 第三批：并行 30 天 | 没做 | **你定的**：不并行，所有业务直接迁过来 | [MEMORY.md](../../MEMORY.md) |
| 41 | 第三批：打 tag，整库备份 | 改了 | 整库备份 12-28 做了，试还原过，只在本机。没打 tag，**没记下原因**；旧仓 `feature/1.x.x` 最后一次改动是 12-27 21:09 的 `c2acf864a`，要回到那时候就用它 | [旧仓 c2acf864a](https://github.com/ThreeFish-AI/negentropy/commit/c2acf864a4b72f8ad17087acb2c070019f42d321) |
| 42 | 第三批：30 天里没有一次要回头用它，再问你删不删 | 改了 | 不并行了，就没有 30 天后那一问。封旧仓、删旧库另记一件，**你 12-28 定**先不封 | [第 2 节](#2-另记的一件封旧仓删旧库) |
| 67 | 第三批：并行期间旧工程只冻结，不启动、不加功能、不删东西；导出完成前别启动后端 | 改了 | 后端没启动过：批准那天和 12-28 备份时，定时执行记录都是 348,022 条。没看到删过东西：记忆两次都是 115 条。代码没冻住，批准后又合了 5 个 PR：配音提速换成转发，Wiki 发布不连数据库，依赖漏洞升级，一处测试小改，转换程序修缺陷；都是**你点头合的，或你自己合的**，最后一个在 12-27 21:09。两次的条数只在本机 | [旧仓批准后的 5 个提交](https://github.com/ThreeFish-AI/negentropy/compare/318a3f4a60dcd56dbdd561acb756d8f7f44018cc...c2acf864a4b72f8ad17087acb2c070019f42d321) |
| 44 | PDF 缺页或图丢了：不入库，告诉你是哪几页 | 改了 | 缺的先用 PDF 原文补上，丢的图和表存成整页图；有页补不上、转出来是空页，或者一成以上的页整页没转出来，才停下问你。**我改的**：12-26 给你的备案表里写过一句「缺的页、段落、图表自动补上」，没点明这跟批准时不一样。19 个 PDF 里有 10 个缺过整页或丢过图，照原来的规矩都进不来 | [internalization](../../skills/internalization/SKILL.md)、[fidelity.md](../../skills/internalization/references/fidelity.md)、[备案表（转换）](../ledger/parts/convert.jsonl) |
| 48 | 全部用你真实做过的事验；每项不带 Skill 也跑一遍，带上没变好的就删掉 | 改了 | 两样都只做了一部分，**我改的**，**没记下原因**。例子不全是你做过的：问答的题是另开会话出的，记偏好的例子是我编的。<br>带和不带都跑过的：挑论文带上更好（盲评 85 比 76、85 比 79），出方案和带图的报告也是（见 53、56）；语料库问答不带也全对；找根因和挑毛病四道题打平（9/10 对 9/10 两道，3/5 对 3/5，2/4 对 2/4，最后这道改过技能才追平）；另写的两份报告更准但更难读，带的错 0 处，不带的错 3 处和 1 处，好读分低 14 到 18，这部分记录只在本机。<br>没比过的：近 30 天讨论、收录、记偏好、周一简报。一个都没删：`perception`、`contemplation`、`influence` 各有一项带上更好；`internalization`、`daily-brief`、`action` 没比过，留着没有「带上更好」的依据 | [挑论文盲评](../evals/tasks/papers/judge.json)、[问答对照答卷](../evals/tasks/qa-1/base.md)、[备案表（核心）](../ledger/parts/core.jsonl) |
| 49 | 语料库问答 20 题：前 5 篇命中 19 题以上，引用都能在原文找到，编造 0 条 | 改了 | 命中那半条没用这 20 题验，换成另一套有答案的 30 题，全进前三，见 15；**我改的**，原因见 63。问答这半条照过关线验过：有答案的 15 题，引文逐字对得上原文；没答案的 5 题都答没有；编造 0 条 | [答卷 1](../evals/tasks/qa-1/skill.md)、[答卷 2](../evals/tasks/qa-2/skill.md)、[检索记录](../evals/search-2026-12-27.txt) |
| 50 | 近 30 天讨论一个话题：每条都打开过原文，没读到的来源点名 | 改了 | 前半句过了：12-26 并在简报试跑里验，5 条讨论、11 个链接都取到过正文，成稿只在本机。后半句只做到一半：Reddit、知乎、B 站、微博读不到，X、YouTube 没接，只在采集记录里点了名，成稿里没提。批准前的简报规则就写着这几家不用每天提，我照它做的；讨论也就几乎全来自 Hacker News | [简报试跑](../brief/runs/daily/2026-12-26.md)、[简报笔记](../../memory/daily-brief.md)、[daily-brief](../../skills/daily-brief/SKILL.md) |
| 51 | 收录 1 个 PDF 和 1 个网页：逐页核对通过，用真实问法搜得到 | 改了 | PDF 43 页，其中 2 页没转出来、用原文补上：照批准时「缺页不入库」算没过，是规矩放宽以后才收进来的，见 44。网页留下 95% 的正文。现在用平时的问法搜，两份都排第 1。**我改的** | [PDF 收录记录](../../corpus/recursive-language-models/meta.json)、[网页收录记录](../../corpus/anthropic-multi-agent-research/meta.json) |
| 54 | 修一个真缺陷到 PR（已删文档还在站里）：基线分支的验收命令通过 | 改了 | 第一批不碰仓库，12-26 没跑；12-27 换成修 coding-proxy 的 11 个缺陷（**你点头全修的**），验收命令改之前不过、改之后过。原题也没了：整站从文件重新生成，删掉的文件不再发，语料库只发清单里列的 | [coding-proxy #374](https://github.com/ThreeFish-AI/coding-proxy/pull/374)、[验收账本](../loops/cp-defects/ledger.jsonl)、[wiki.md](../../skills/influence/references/wiki.md) |
| 56 | 一份报告加一张图：每个数字都能追到出处 | 没验 | 验了，没到过关线。12-26 那份盲评 75 比 63、75 比 66，但 40 分钟超时、没走完最后一步，评审还查出一处「今天都补进了」不属实，数字没有逐个追。12-27 另写两份不带图的，逐句核过：错 0 句，每份还有 13 到 16 句在材料里找不到出处，这部分记录只在本机 | [报告盲评](../evals/tasks/report/judge.json) |
| 57 | 触发测试 20 句，一半不该触发：各跑 3 次，正确率 90% 以上 | 改了 | 12-27 测 21 句各 3 次，63 次全对。不该触发的只出了 8 句，不到一半；**我改的**，**没记下原因** | [测试说明](../../skills/_evals/README.md)、[触发记录 1](../evals/triggers/2026-12-27-191444.json)、[触发记录 2](../evals/triggers/2026-12-27-191501.json) |
| 63 | 没把握：检索题的题目和答案都是我出的 | 改了 | 换成 40 题，30 题有答案、10 题没有；出题的会话没看过检索代码，写检索词的只看得到问题。**我改的** | [测试说明](../../skills/_evals/README.md) |
| 64 | 没把握：一个 Agent 够不够用，没有对照数据 | 没验 | 还是没有对照数据；现在是主会话派活、worker 动手、另开评审 | [整体架构](../../docs/concepts/framework.md) |
| 65 | 没把握：全程 Opus 5.6 Max 多花多少额度；用到 80% 先问，不自己降档 | 改了 | **你 12-26 定**：周额度可以用到 100%，12-27 写进 `SOUL.md`；不自己降档照旧。花多少只测过简报，一次约 9 美元，按当天折算约占周额度 0.75%，记录只在本机 | [SOUL.md](../../SOUL.md) |
| 66 | 没把握：网页抓取的命令行没实跑，本机没装它要的浏览器 | 没验 | 只验了一半。旧命令行 12-26 试过一个网页，跑得通，但正文混着导航、丢了标题，没用它（记录只在本机）；改成直接用 trafilatura 抽，收进了一个网页，**我改的**。要开浏览器的那条路，用隔离的 Playwright 存过两页，都是不开浏览器也读得到的；真要浏览器才出正文的页面还没碰上过 | [备案表（转换）](../ledger/parts/convert.jsonl)、[网页收录记录](../../corpus/anthropic-multi-agent-research/meta.json)、[fidelity.md](../../skills/internalization/references/fidelity.md) |

## 5. 会丢什么

- **旧系统的说明内容**：原文只能在旧仓里看。
- **图**：不搬的图和图源 1,364 个、472 MB。旧片工程按路径引用 172 张，其中 80 张（64 MB）不搬，改旧片时从旧仓取。张数和大小出自 12-27 的盘点记录，只在本机。
- **10 集没收尾的视频和一个实拍项目**：self-evolution 4 集、context-layer 3 集、agent-infra 3 集，实拍文字稿从 10-10 起等你审。源文件在 `data/videos/source/`，封存不影响接着做。
- **转换程序的 3 个工作流和 PyPI 发版**：归档后就停。只搬了自动测试，以后从 maxwell 装。
- **别的仓库指过来的链接**：能改的 5 处转私有才改，1 处改不了（那个仓库已归档）；vibe-video 的 56 处已改完。
- **备案表里「留在原仓」的 14 项**：要重新定去向，建议在附件。

## 6. 没把握的

- 转换程序的 MinerU vlm 后端和 hybrid 后端、Marker、OpenDataLoader、`smart` 模式没有真转出过结果的记录。vlm 后端在本机试过，起不来，自动降级成 pipeline；Marker 只查到两处：一条耗时注释，还有试升依赖时转一页、崩了。MinerU 的 pipeline 后端真转出过结果（[I-280](../../docs/.agents/issue.md#I-280)；这个文件太大，GitHub 不渲染，点进去搜 I-280）。
- 视频成片和配音不进仓库，只在这台电脑上。另有几百份扣下的文件和各种备份也只在这台电脑上，没有第二份。

## 7. 要你拍板的

**现在没有等你答的题。**

### 以后要问的

| 什么时候 | 问什么 |
|---|---|
| 带图的 PR 也能过扫描、「脚本」那格不再排不上或超时以后 | 自动检查的「全部通过」要不要设成合并前必过 |
| 做第一集新片时 | 渲染依赖装哪儿 |
| 你发话封存旧仓、删旧库时 | 第 2 节「动手前先定」的几件 |

## 8. 做完的

| 事 | 结果 |
|---|---|
| maxwell 转公开 | 12-27 公开。[#4](https://github.com/ThreeFish-AI/maxwell/pull/4) 网站程序，[#6](https://github.com/ThreeFish-AI/maxwell/pull/6) 26 份原文（两本在售的书只放摘要） |
| 精读和踩坑记录 | [#2](https://github.com/ThreeFish-AI/maxwell/pull/2) 79 篇精读和图，[#7](https://github.com/ThreeFish-AI/maxwell/pull/7) 踩坑记录 268 条 |
| 网站和说明 | [#9](https://github.com/ThreeFish-AI/maxwell/pull/9) 已合，两个验收脚本都过 |
| 转换程序 | [#8](https://github.com/ThreeFish-AI/maxwell/pull/8) 搬到 `apps/perceives/`，许可 MIT。旧仓的 [#1269](https://github.com/ThreeFish-AI/negentropy/pull/1269) 已合 |
| `data/` 和记忆 | 12-28 20:57 合进主线（[#16](https://github.com/ThreeFish-AI/maxwell/pull/16)，新增 2,540 份）。21:36 在 `001309214` 上全量核过，没有该拦的，家里跟主线只差当天新改的几份 |
| 推送脚本和小毛病 | [#12](https://github.com/ThreeFish-AI/maxwell/pull/12) 21:23 合，[#13](https://github.com/ThreeFish-AI/maxwell/pull/13) 21:26 合，两次都跟试合一字不差、自动检查全绿 |
| 发布和脱离旧仓 | [#10](https://github.com/ThreeFish-AI/maxwell/pull/10) Wiki 从 maxwell 发布，[#11](https://github.com/ThreeFish-AI/maxwell/pull/11) 挡住旧仓照常用 |
| 「拿回家」和演练 | `repo.py pull` 12-27 跑通。上线前从主线走完演练，跟你点头那份只差 6 页说明和连带的目录、提交号、搜索索引 |
| 旧库导出和备份 | 24 篇正文、17 个 PDF、405 张图逐个对过，`corpus/` 26 篇；整库备份试还原过 |
| 旧视频、每周例行 | 视频 90 个原样迁进来；例行每周日 10:00 |
| 第一批 | 改名 Maxwell、建 Skill、隔离、迁记忆 |
| 自动检查 | [#14](https://github.com/ThreeFish-AI/maxwell/pull/14) 已合，主线首次检查全绿 |
| 链接和分支规则 | vibe-video [#132](https://github.com/ThreeFish-AI/vibe-video/pull/132) 已合；maxwell 的 `main` 不许删、不许强推 |
| Wiki 又更新两次 | 12-28 13:37 上线后，22:18 换架构图（站点提交 [2199dafd7](https://github.com/ThreeFish-AI/threefish-ai.github.io/commit/2199dafd7)），23:45 更新说明（[193a26af3](https://github.com/ThreeFish-AI/threefish-ai.github.io/commit/193a26af3)） |
| 方案、记忆和验收记录 | [#17](https://github.com/ThreeFish-AI/maxwell/pull/17) 方案和记忆，[#20](https://github.com/ThreeFish-AI/maxwell/pull/20) 家里改过的规矩、记忆和验收记录（12-29 08:14 合） |
| coding-proxy | [#373](https://github.com/ThreeFish-AI/coding-proxy/pull/373)、[#374](https://github.com/ThreeFish-AI/coding-proxy/pull/374)、[#376](https://github.com/ThreeFish-AI/coding-proxy/pull/376)、[#377](https://github.com/ThreeFish-AI/coding-proxy/pull/377) 已合，[#375](https://github.com/ThreeFish-AI/coding-proxy/pull/375) 依赖升级合进开发分支；0.6.29 已上 PyPI |
