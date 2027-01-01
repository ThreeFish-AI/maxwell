# Knowledge Map（知识索引）

> 文档索引：每条写明讲什么、什么时候看。新增或改动文档时同步更新本表。

## 协同协议与规范

- [文档媒体资产规范](./doc-media-assets.md)：图片、动效、视频和交互 HTML 在文档里怎么写、受哪些限制。给文章配图或改图前看。
- [Wiki 文档排序元数据规范](./wiki-docs-ordering.md)：`sidebar_position` 和 `_category_.json` 怎样决定 Wiki 导航顺序。新增文章或目录时看。
- [Mermaid 文本源索引](../assets/mermaid/README.md)：图的 `.mmd` 文本源与渲染产物的对应清单。改图前先在这里找图源。
- [架构图采集脚本](./capture-arch-diagram.mjs)：把 archify 生成的 HTML 导出成 dark 和 light 两张 PNG。重出图时用。
- [信源原图资产库](../assets/source-figures/README.md)：精读引用的信源原图怎么入库、怎么署名。给精读加原图时看。
- [参考索引](../reference/readme.md)：网站程序和转换程序的说明入口。改这两个程序前看。
- [negentropy 的设计文档](https://github.com/ThreeFish-AI/negentropy/tree/291b2f864c/docs/concepts)：固定在提交 `291b2f864c`。查旧系统当时怎么设计时看。
- [踩坑记录](./issue.md)：从 negentropy 搬来的问题处理经验，按编号查，maxwell 的新坑接着往后编。遇到报错、或做同类改动前看。
- [PDF 一比一还原迭代笔记](./pdf-harness-engineering-parity.md)：转换程序一轮轮改到学术 PDF 一比一还原的过程和实测数据。改版面、公式、图表的提取逻辑前看。

## Maxwell 说明

- [说明总览](../concepts/readme.md)：按读者给出阅读顺序和每页一句话。不知道从哪看时看。
- [整体架构](../concepts/framework.md)：本体和会话、五条原理、一核五翼的角色对照、一件活怎么走、为什么不用后端。想看全貌时看。
- [认识 Maxwell](../concepts/user-guide/overview.md)：它管什么、不管什么，六个公用技能和三条流水线。第一次听说时看。
- [快速上手](../concepts/user-guide/quickstart.md)：要备什么、整体几步、怎么算装好。准备装一个时看。
- [安装步骤](../concepts/user-guide/install.md)：搬到自己 Bot 上的 12 步完整命令、依赖和隔离配置。动手装时照着跑。
- [怎么跟它配合](../concepts/user-guide/chat-essentials.md)：怎么提需求、一件事的四步、哪些要先问。开始用时看。
- [六个技能速查](../concepts/user-guide/skills-basics.md)：每个技能怎么叫、交什么、什么时候不用。找对词时看。
- [收资料、问资料、精读](../concepts/user-guide/knowledge-management.md)：收录、转坏了怎么救、问收过的资料、精读进站。攒资料时看。
- [让它记住](../concepts/user-guide/memory-basics.md)：说什么会记、记在哪、怎么改怎么忘。想让它记住偏好时看。
- [日报、周报和找论文](../concepts/user-guide/papers-curation.md)：日报、周报写什么，怎么要月报；简报多看少看、近期论文和引用关系。看它干了什么、跟进研究时看。
- [改代码和五类常见活](../concepts/user-guide/routine-presets.md)：依赖升级、补测试、清规则、结构熵减、整理文档的验收。交给它改代码前看。
- [定时和巡检](../concepts/user-guide/skills-scheduling.md)：三条定时、加和停、巡检表怎么读。要定时干活时看。
- [报告、配图、视频、翻译、发布](../concepts/user-guide/reports-and-publishing.md)：成品用什么做、公开前过哪几道。要出成品时看。
- [权限和隔离](../concepts/user-guide/admin.md)：三档权限、隔离设置、浏览器和密钥。照搬或确认边界时看。
- [常见问题](../concepts/user-guide/faq.md)：搜不到、转坏、记忆打架、额度、worker 停了、检查红了。卡住时看。
- [记忆怎么设计](../concepts/subsystems/025-the-memory-system.md)：分几处放、写之前过哪几条、每周整理、为什么不用向量库。设计记忆时看。
- [知识库怎么设计](../concepts/subsystems/035-the-knowledge-base.md)：转换、核对、入库、索引、检索、引用核对和评测。想信它查的资料时看。
- [长任务怎么跑](../concepts/subsystems/039-the-routine-system.md)：先红后绿的契约、判定、评审、账本和结论。让 Agent 放手干活时看。
- [主会话、worker 和评审](../concepts/subsystems/040-routine-multi-agent-faculty.md)：谁分析、谁动手、谁评。多会话分工时看。
- [技能怎么写](../concepts/design/skills.md)：路由、过关条件、细则按需加载，怎么量技能有没有用。写技能时看。
- [怎么越用越准](../concepts/design/self-evolving-agents.md)：纠正怎么变成规矩、每周对一遍、经验回流。想让 Agent 越用越顺时看。
- [把关和公开](../concepts/design/qa-delivery-pipeline.md)：公开前扫描、沙箱、推送和合并由谁定。要公开个人项目时看。
- [改它自己](../concepts/operations/development.md)：家目录是正本、改完跑哪些测试、怎么同步。改 Maxwell 时看。
- [日常维护](../concepts/operations/maintenance.md)：自检、留底、花费额度、换电脑恢复。长期跑着它时看。

## 法器

`skills/arsenal/` 下能单独装的四个技能。这里只指到门口，里面的文档各有自己的索引。

- [vibe-video](../../skills/arsenal/vibe-video/README.md)：读透一份信源，做成动效图解的科普视频，十个阶段。做片子、改这条流水线前看。里面的文档见[它的索引](../../skills/arsenal/vibe-video/docs/.agents/knowledge-map.md)，踩过的坑见[它的记录](../../skills/arsenal/vibe-video/docs/.agents/issue.md)。
- [vibe-tts](../../skills/arsenal/vibe-tts/README.md)：一段文字配成 mp3，微软音色或自己的声音。配音、起停本地 IndexTTS 时看。[索引](../../skills/arsenal/vibe-tts/docs/.agents/knowledge-map.md)、[踩坑记录](../../skills/arsenal/vibe-tts/docs/.agents/issue.md)。
- [guided-learn](../../skills/arsenal/guided-learn/README.md)：通读一手材料，写成外行一读就懂的拆解。做精读、改外行测试时看。[索引](../../skills/arsenal/guided-learn/docs/.agents/knowledge-map.md)。
- [vibe-stock](../../skills/arsenal/vibe-stock/README.md)：给一只 A 股或港股出诊股报告。诊股、复盘、改盯盘脚本时看。[索引](../../skills/arsenal/vibe-stock/docs/.agents/knowledge-map.md)、[踩坑记录](../../skills/arsenal/vibe-stock/docs/.agents/issue.md)。

## 研究文献

分组与[研究索引](../research/readme.md)一致，按主题找文章时先看那一页。研究结论跟 negentropy 实现的对应关系集中在[机制映射汇总](../research/mapping-negentropy.md)，要查某个机制落地到哪一步时看。

### 认知与上下文

- [智能认知增强](../research/cognitive-context/000-cognitive-enhancement.md)：用知识图谱、长期记忆和多模态检索做学术研究助手的项目设想。想知道当初要解决什么问题时看。
- [Context Engineering 通俗全解](../research/cognitive-context/010-context-engineering.md)：上下文的收集、管理和使用。刚接触上下文工程时看。
- [Snowflake Horizon Context 精读](../research/cognitive-context/011-horizon-context.md)：治理引擎内嵌、查询期强制执行的七个机制。做语义层和数据治理时看。
- [Context Layer 技术蓝图](../research/cognitive-context/013-context-layer-blueprint.md)：Agent 系统的上下文怎么供给和治理，是这一主题的设计单一事实源。做上下文层设计时看。
- [OpenViking 精读](../research/cognitive-context/014-openviking.md)：用一棵 `viking://` 目录树统一资源、记忆与技能的上下文数据库。做记忆或上下文存储选型时看。
- [MemAdapter 记忆谄媚反事实适配精读](../research/cognitive-context/015-memadapter-counterfactual-adaptation.md)：带长期记忆的 Agent 会顺着旧观点答话，怎样在检索后用提示工序纠正。做记忆检索时看。
- [PowerContext 精读](../research/cognitive-context/016-powercontext-context-runtime.md)：把决定、约束、证据和进展存成带版本的 Artifact，让工作能跨会话、跨 Agent 继续。做工作交接时看。
- [Anthropic「Agent 记忆的组成」精读](../research/cognitive-context/254-anthropic-agent-memory-components.md)：四层存储和 dreaming 的五个动作。设计记忆写入与整理时看。

### Agent 框架与引擎

- [Agent Runtime & Frameworks 调研](../research/agent-runtime/020-agent-runtime-frameworks.md)：Google ADK 与 Claude Agent SDK 两种设计取向。选 Agent 框架时看。
- [Agent Engine Fundamentals](../research/agent-runtime/020a-agent-engine-fundamentals.md)：ADK 接口适配、Runner 驱动和表结构。接 ADK 做会话与事件存储时看。
- [Google ADK 2.0 升级调研](../research/agent-runtime/020b-adk-2.0-upgrade.md)：ADK 从层级执行器转向图执行引擎改了什么。升级 ADK 前看。

### 检索与存储

- [向量索引算法通俗全解](../research/retrieval-storage/030-vector-search-algorithm.md)：从 LLM 的缺陷讲到各类向量索引的原理与性能。入门向量检索时看。
- [向量数据库的选型决策路径](../research/retrieval-storage/031-vector-databases-selection.md)：按场景一步步选向量数据库。选型时先看。
- [向量数据库深度调研](../research/retrieval-storage/032-vector-databases.md)：聚焦六个代表性候选的对比。缩小候选后看。
- [OceanBase 三位一体数据库调研](../research/retrieval-storage/033-oceanbase.md)：事务、分析和向量三种能力。评估 OceanBase 时看。
- [OceanBase Agent 场景评估摘要](../research/retrieval-storage/033a-oceanbase-evaluation.md)：用作 Agent 统一存储的结论与风险。只想看结论时看。
- [Agentic AI Memory 基座选型对比](../research/retrieval-storage/033b-technology-comparison.md)：OceanBase、Google Cloud Native 和专库专用三条路线。定记忆存储方案时看。
- [OceanBase Memory Management 实施指引](../research/retrieval-storage/033c-oceanbase-memory-management.md)：对照 Google Memory Bank 的记忆管理做法。在 OceanBase 上做记忆时看。
- [OceanBase 基座部署与 Unified Schema 设计](../research/retrieval-storage/033d-oceanbase-schema-design.md)：Docker 部署、向量能力验证和表结构。动手部署时看。
- [Snowflake 数据云平台调研](../research/retrieval-storage/034-snowflake-data-cloud.md)：从架构、存储到治理、成本十个维度拆解。了解 Snowflake 时看。

### 知识与图谱

- [Knowledge Base 调研](../research/knowledge-graph/034-knowledge-base.md)：主流知识库系统的 RAG 流水线与混合检索做法。设计检索流水线时看。
- [Knowledge Base Fundamentals](../research/knowledge-graph/034a-knowledge-base-fundamentals.md)：知识库系统的通用原理和关键概念。入门时看。
- [腾讯 WeKnora 调研与 RAG 框架对比](../research/knowledge-graph/035-knowledge-base-platform.md)：从朴素 RAG 的痛点看几种框架。选 RAG 框架时看。
- [知识库平台竞品与理论调研](../research/knowledge-graph/036-knowledge-base-platform-competitors.md)：文档管理、索引、应用集成和权限四个方面。设计知识库平台时看。
- [Cognee 深度调研](../research/knowledge-graph/040-cognee.md)：把非结构化数据转成知识图谱的 AI 记忆层框架。评估记忆层方案时看。
- [Neo4j 图数据库深度调研](../research/knowledge-graph/050-neo4j.md)：Cypher、向量搜索、GenAI 集成和图算法。评估图数据库时看。
- [PostgreSQL 支撑 Knowledge Graph](../research/knowledge-graph/051-postgres-neo4j.md)：替代 Neo4j 的路径与多模型数据库全景。想少维护一个图库时看。
- [BettaFish（微舆）深度调研](../research/knowledge-graph/060-bettafish.md)：开源多 Agent 舆情分析系统的设计。做多 Agent 分析系统时看。
- [Graphify 精读](../research/knowledge-graph/070-graphify.md)：给 Coding Agent 用的端侧代码知识图谱引擎。让 Agent 理解代码库时看。

### Agent 基础设施

- [AG-UI 协议调研](../research/agent-infra/070-ag-ui.md)：Agent 与用户界面之间基于事件的开放协议。做 Agent 前端对接时看。
- [Agent Sandbox 综述](../research/agent-infra/080-agent-sandbox.md)：代码执行环境的五大技术路线。选沙箱前先看。
- [Agent Sandbox 正交分析](../research/agent-infra/081-agent-sandbox.md)：四条路线的工程化深挖。比较具体实现时看。
- [Agent Sandbox 信任架构研究](../research/agent-infra/082-agent-sandbox.md)：gVisor 与信任架构，从安全角度看执行环境。关心隔离强度时看。
- [可观测性对比：Jaeger vs Langfuse](../research/agent-infra/100-agent-obser.md)：分布式追踪与 LLM 工程平台的异同。选追踪方案时看。
- [Jev 决策模型精读](../research/agent-infra/200-jev-system-one-model.md)：闭合输出、校准概率和快慢分工。考虑用专门的决策模型做判定时看。
- [Agent Skills 供应链精读](../research/agent-infra/220-skills-supply-chain.md)：技能的签名、分发、版本和信任问题。引入第三方 Skill 前看。
- [Agent Skills 开放标准精读](../research/agent-infra/230-agent-skills-standard.md)：`SKILL.md` 打包格式、按需加载和各客户端的分歧。写或接入 Skill 时看。
- [Skill Adapter 精读](../research/agent-infra/240-skill-adapter.md)：通用技能共享，个人约束放进可插拔的适配器。做技能个性化时看。
- [AI in Slack 精读](../research/agent-infra/256-slack-ai-in-slack.md)：五条入口、Agent 会话状态机和 MCP 双向。在 Slack 里做 Agent 时看。
- [Archify 精读](../research/agent-infra/259-archify.md)：带类型的 JSON 候选经机器门禁生成架构图。画或改架构图时看。

### 自进化与工具

- [Routine 长周期任务迭代模式调研](../research/self-evolution/110-routine-agent-iteration.md)：执行、评估、再迭代的闭环。设计长周期自主任务时看。
- [浏览器操作 MCP 调研](../research/self-evolution/120-browser-automation-mcp.md)：几种浏览器操作 MCP 的选型论证。给 Agent 接浏览器时看。
- [自进化 Agents Team 调研](../research/self-evolution/130-self-evolving-agents-team.md)：从信号采集到发布回滚的进化闭环。设计自我改进系统时看。
- [经验时代的自进化智能体研读](../research/self-evolution/140-experience-era-self-improvement.md)：88 页综述的经验基础设施框架和落地映射。想看评分振荡和经验丢失怎么解时看。
- [Skill 进化闭环 × 自我改进评测](../research/self-evolution/141-skills-evolution-and-si-measurement.md)：离线评测、held-out 门和反事实归因。给技能进化做评测时看。
- [Procedural Graph 精读](../research/self-evolution/142-procedural-graphs.md)：把程序性知识外置成有向图，离线过验证门自进化。设计流程类记忆时看。
- [Dream-RSI 精读](../research/self-evolution/144-dream-rsi.md)：拿历史发现当重放模拟器，只改进探索策略。想低成本迭代策略时看。
- [Trustworthy RSI 精读](../research/self-evolution/145-trustworthy-rsi.md)：把递归自我改进变成可审计对象的综述。评估自改进风险时看。
- [No Second Run 预训练 RSI 精读](../research/self-evolution/146-no-second-run-pretraining-rsi.md)：把递归自我改进用到预训练全周期。关心训练侧自改进时看。
- [SkillCycle 精读](../research/self-evolution/258-skillcycle.md)：训练时技能库跟着学生一起修订，推理时不带技能。想把技能蒸进模型时看。
- [RSI Control 精读](../research/self-evolution/259-rsi-control.md)：自我改进过程中潜伏破坏风险的评测。给自改进系统设防时看。
- [Rewriting Their Own Rules 精读](../research/self-evolution/263-rewriting-their-own-rules.md)：AI 改自己的提示词时，禁令留不留得下看判分测试有没有错。做提示词自动改写时看。

### 量化与投资科学

- [凯利公式与股市投资的数学基石](../research/quant-finance/150-kelly-criterion-and-investment-math.md)：七块定理基石和公开实证，分开讲数学恒等式与实证统计。做仓位管理时看。

### 视频与动效生产

- [视频动效建模与 Web 可视化搭建工具调研](../research/video-production/160-video-motion-modeling-web-visual-tooling.md)：以 Remotion 视频管线为基线的 A、B、C 三轨推荐。改进视频动效时看。
- [MoneyPrinterTurbo 精读](../research/video-production/257-moneyprinterturbo.md)：以配音长度为准的短视频流水线。做自动短视频时看。
- [Claude Code 爆款科普画风手册](../../data/videos/source/series-assets/claude-code-viral/README.md)：17 讲各拍什么、固定角色、哪些画法被否过。做这个系列的新集或改画风前看。
- [Claude Code 爆款科普第 2 到 17 集的文案](../../data/videos/source/series-assets/claude-code-viral/scripts/README.md)：全系列编导案、每集的口播和编导，做一集怎么搬、改稿以后怎么查。做第 2 到 17 集或改文案前看。

### Agent Harness 工程

- [Learn Claude Code 五层 Harness 总览](../research/agent-harness/170-claude-code-harness-overview.md)：五层的依赖关系与层间缺口，兼作分章精读的导航。想看全貌时从这篇进。
- [工具与执行精读](../research/agent-harness/171-claude-code-tooling-execution.md)：Agent Loop、Tool Use、Permission 和 Hooks。实现工具调用与权限闸门时看。
- [规划与协调精读](../research/agent-harness/172-claude-code-planning-coordination.md)：TodoWrite、Subagent、Skill、System Prompt 和错误恢复。想弄清模型每轮看到什么时看。
- [记忆管理精读](../research/agent-harness/173-claude-code-memory-management.md)：上下文压缩和记忆的存储、提取、召回、整理。处理长会话时看。
- [并发精读](../research/agent-harness/174-claude-code-concurrency.md)：后台任务和定时调度两种时间机制。做后台或定时任务时看。
- [多 Agent 平台精读](../research/agent-harness/175-claude-code-multi-agent-platform.md)：任务板、收件箱、协议、worktree 隔离和 MCP。做多 Agent 协作时看。
- [并发与调度重学精读](../research/agent-harness/176-claude-code-concurrency-relearn.md)：重读后台任务与定时调度两节，补教学版与生产版的差距。要落到生产时看。
- [claude.dev 全站精读](../research/agent-harness/177-anthropic-claude-dev-blog.md)：任务账单模型、effort 档位、评审防线和无人值守自动化。控成本或做自动化时看。
- [Daily Stock Analysis 精读](../research/agent-harness/178-daily-stock-analysis.md)：股票分析开源项目的证据流水线、数据源回退和风险裁决。做分析类 Agent 时看。
- [Harness 到 Harness² 精读](../research/agent-harness/179-harness-to-harness2.md)：harness 的收益是蒸馏进权重，还是让 harness 自己进化。决定 harness 的收益放在训练期还是部署期时看。
- [《AI Native 研发范式实践手册》精读](../research/agent-harness/180-ai-native-handbook.md)：三个案例、五个挑战和四层基础设施。推团队研发范式时看。
- [Automating ML for Science 精读](../research/agent-harness/181-agent4sci-scientific-hills.md)：Agent 在 20 个科学 ML 基准上长时程自动改进，含作弊问题。做自动实验或评测时看。
- [dsh-superagent 精读](../research/agent-harness/182-dsh-superagent.md)：一条消息怎样过两道闸、签票据、进执行器。设计常驻 Agent 的执行链路时看。
- [Hermes Agent 精读](../research/agent-harness/190-hermes-agent.md)：缓存优先的提示装配、两级记忆和自写技能。研究自学习闭环时看。
- [Agent-Reflex 精读](../research/agent-harness/252-agent-reflex.md)：训练语言 Agent 先反思再行动。考虑用训练提升反思能力时看。
- [Coding 订阅对比](../research/agent-harness/260-coding-plan-subscriptions.md)：GLM Coding、Google AI 各档和全市场方案，2026-12-03 取证。选订阅时看。
- [TradingAgents 精读](../research/agent-harness/261-tradingagents.md)：证据编号、限额收尾步、专家委派和评级结算。设计多角色分析 Agent 时看。
- [Pi 精读](../research/agent-harness/262-pi.md)：会话树、压缩、缓存预热和扩展门。做 Coding Agent 的会话管理时看。

### 多模态模型

- [视觉生成能否扩展多模态模型的知识](../research/multimodal-models/240-visual-generation-knowledge-transfer.md)：从画图里学到的知识能不能用文字答出来。研究多模态知识迁移时看。
- [全模态嵌入综述精读](../research/multimodal-models/253-omnimodal-embeddings-survey.md)：能力阶梯与三条统一路径。做多模态检索时看。
- [IndexTTS 2.5 与 Breeze TTS 2 对比](../research/multimodal-models/255-index-tts-vs-breeze-tts.md)：级联可控与单模型实时两条语音合成路线。选 TTS 模型时看。
- [Qwen-Audio-4-TTS 精读](../research/multimodal-models/264-qwen-audio-4-tts.md)：云端语音合成怎么计费、怎么切句，读音和停顿怎么标，每个字几毫秒开口。挑云端 TTS 服务时看。
- [VoiceStudio 精读](../research/multimodal-models/265-voicestudio.md)：套在别人语音模型外面的配音外壳，怎样挑设备、切长文、调音量、对时间、存录音，哪几处显示的和真正发生的对不上。想用现成软件批量配音时看。

### 模型架构

- [线性注意力机制精读](../research/model-architecture/250-linear-attention-kda.md)：从门控演进到 KDA、两级并行和 vLLM 落地。做长上下文推理时看。

### Physical AI

- [Physical AI monograph 精读](../research/physical-ai/251-physical-ai-monograph.md)：具身智能的定义、闭环、世界模型、数据与安全。想了解这个领域全貌时看。
