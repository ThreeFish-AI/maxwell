# Mermaid 文本源索引

> 这里是精读、Maxwell 说明、网站程序参考文档和转换程序参考文档用图的 Mermaid 文本源，一张图一个 `.mmd`。
> 链路：`<分类>/<slug>.mmd` → 用 archify 生成 `docs/assets/architecture/<分类>/<slug>.html` → 用 [`capture-arch-diagram.mjs`](../../.agents/capture-arch-diagram.mjs) 采集 `<slug>-dark.png` 和 `<slug>-light.png`，文档内嵌用暗色 PNG。
>
> **范围**：下表与本目录下的 `.mmd` 一一对应。研究文档里直接写的 mermaid 代码块原地渲染，不在这条链路里。

## 约定

- **改一张图**：改对应的 `.mmd`；有图源 JSON（`docs/diagrams/<slug>/<slug>.json`）的一并改 JSON；再用 `archify finalize` 重新生成 HTML（整体替换，不手改 HTML），跑采集脚本重出 PNG，几样放在同一次提交。
- **`.mmd` 文件头**：`%% source`、`%% slug`、`%% type`、`%% derived` 四行溯源注释。
- **源文档锚点**：写章号加机制或实验的稳定键（如 `§2 M1`、`D5`、`B4`），不记行号，行号会随文档编辑失效。
- **类型映射**：`flowchart` 和 `graph` 对应 archify 的 `workflow`（组件图用 `architecture`），`sequenceDiagram` 对应 `sequence`，`stateDiagram-v2` 对应 `lifecycle`。`erDiagram`、`timeline` 等没有对应类型的，在文档里保留原样，不建 `.mmd`。
- **嵌入方式**：进 Wiki 的文档只用纯 Markdown `![]()` 嵌暗色 PNG，原因见[文档媒体资产规范](../../.agents/doc-media-assets.md)。

## 索引

> `产物` 列 ✓ 表示 HTML 和 dark、light PNG 都已入库。

### agent-harness/（Agent Harness 精读）

| slug | 源文档锚点 | 类型 | 产物 | 状态 | 备注 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| [agent-reflex--pipeline](./agent-harness/agent-reflex--pipeline.mmd) | [252 Agent-Reflex §3–§5](../../research/agent-harness/252-agent-reflex.md) | workflow | ✓ | done | 三阶段训练管线：RSD 挖库→ReSFT 内化→ORPO 在线→部署零依赖；特权信息只在训练侧（技能卡虚线边承载）；candidate JSON 入 docs/diagrams/agent-reflex--pipeline/ |
| [agent-reflex--three-samplings](./agent-harness/agent-reflex--three-samplings.mmd) | [252 Agent-Reflex §4](../../research/agent-harness/252-agent-reflex.md) | workflow | ✓ | done | ReSFT 三采样对照：SR/KR/UR 三泳道同源分流，恢复点·技能去向·存档内容逐列对照，UR 保留 u_κ 标注部署可见；candidate JSON 入 docs/diagrams/agent-reflex--three-samplings/ |
| [lcc-tooling--panorama](./agent-harness/lcc-tooling--panorama.mmd) | [171 工具与执行 §6 末](../../research/agent-harness/171-claude-code-tooling-execution.md) | architecture | ✓ | done | 主循环+分发+三闸门+钩子全貌（2026-10-07 guided-learn 换代首批）；2026-10-12 与 L0–L3 统一顺时针回环网格 |
| [lcc-tooling--loop-simple](./agent-harness/lcc-tooling--loop-simple.mmd) | [171 工具与执行 §2](../../research/agent-harness/171-claude-code-tooling-execution.md) | architecture | ✓ | done | 渐进图 L0：白话主循环一圈（§4/§5/§6 徽标占位）；网格骨架与终态同幅 |
| [lcc-tooling--loop-full](./agent-harness/lcc-tooling--loop-full.mmd) | [171 工具与执行 §3](../../research/agent-harness/171-claude-code-tooling-execution.md) | architecture | ✓ | done | 渐进图 L1：循环本体完整化（两信号判据、Stop 续跑、回喂闭环） |
| [lcc-tooling--loop-with-tools](./agent-harness/lcc-tooling--loop-with-tools.mmd) | [171 工具与执行 §4](../../research/agent-harness/171-claude-code-tooling-execution.md) | architecture | ✓ | done | 渐进图 L2：查表分发 + safe_path 边界（safe_path 在执行链首斜下方） |
| [lcc-tooling--loop-with-gates](./agent-harness/lcc-tooling--loop-with-gates.mmd) | [171 工具与执行 §5](../../research/agent-harness/171-claude-code-tooling-execution.md) | architecture | ✓ | done | 渐进图 L3：三道闸门插进执行之前（拒绝回喂经 tag 承载） |
| [lcc-planning--panorama](./agent-harness/lcc-planning--panorama.mmd) | [172 规划与协调 文末（附录后）](../../research/agent-harness/172-claude-code-planning-coordination.md) | architecture | ✓ | done | 五装置与「每轮看到什么」；2026-10-07 重绘工程直陈版（汇合层口径） |
| [lcc-memory--panorama](./agent-harness/lcc-memory--panorama.mmd) | [173 记忆管理 §2](../../research/agent-harness/173-claude-code-memory-management.md) | architecture | ✓ | done | 压缩管线+磁盘留档+记忆四件套咬合（2026-10-07 换代） |
| [lcc-concurrency--panorama](./agent-harness/lcc-concurrency--panorama.mmd) | [174 并发与时机 §2](../../research/agent-harness/174-claude-code-concurrency.md) | architecture | ✓ | done | 后台/定时双泳道汇入循环（2026-10-07 换代） |
| [lcc-multiagent--panorama](./agent-harness/lcc-multiagent--panorama.mmd) | [175 多 Agent 平台 §2](../../research/agent-harness/175-claude-code-multi-agent-platform.md) | architecture | ✓ | done | 六设施一循环收束（2026-10-07 换代） |
| [claude-code-harness--five-layer-dependency](./agent-harness/claude-code-harness--five-layer-dependency.mmd) | [170 总览 §1](../../research/agent-harness/170-claude-code-harness-overview.md) | architecture | ✓ | done | 五层依赖链总览（trace 动画）；2026-10-07 工程直陈重绘（architecture，隐喻词退场） |
| [ai-native--handbook-panorama](./agent-harness/ai-native--handbook-panorama.mmd) | [180 AI Native 手册 §1](../../research/agent-harness/180-ai-native-handbook.md) | dataflow | ✓ | done | 三案例共同观察 → 五挑战 → 四层基础设施 → 可靠交付；组织配套虚线直达（非基础设施） |
| [ai-native--harness-control-loop](./agent-harness/ai-native--harness-control-loop.mmd) | [180 AI Native 手册 §2](../../research/agent-harness/180-ai-native-handbook.md) | workflow | ✓ | done | 三泳道（模型 / 确定性控制面 / 资源与证据）U 形闭环：PEP⇄PDP → 凭证代理 → 生产变更经 Guardrail 三态门控，Trajectory 旁路 |
| [hermes-agent--turn-loop](./agent-harness/hermes-agent--turn-loop.mmd) | [190 Hermes Agent §2/§3](../../research/agent-harness/190-hermes-agent.md) | workflow | ✓ | done | 三泳道（主循环 / 压缩 / 持久层）：三段式提示只装配一次，超阈值压缩→重建提示为唯一计划内断点，逐条落盘 state.db（trace 动画；新创作，无原文 mermaid 块） |
| [claude-dev--review-layers](./agent-harness/claude-dev--review-layers.mmd) | [177 claude.dev 全站 §6](../../research/agent-harness/177-anthropic-claude-dev-blog.md) | workflow | ✓ | done | 评审防线主链：自验证→AI 评审→安全评审→风险定档（0/1/2 人·agent 批准不算）→合并队列→灰度，回滚与事故评测集收尾（新创作，无原文 mermaid 块） |
| [claude-dev--context-prefix-cache](./agent-harness/claude-dev--context-prefix-cache.mmd) | [177 claude.dev 全站 §3](../../research/agent-harness/177-anthropic-claude-dev-blog.md) | workflow | ✓ | done | 前缀四层（静态在前）→逐字节匹配→命中 0.05x 读价/新增 1.25x 写价，击穿动作整段全价重算（新创作，无原文 mermaid 块） |
| [hermes-agent--learning-loop](./agent-harness/hermes-agent--learning-loop.mmd) | [190 Hermes Agent §2/§5](../../research/agent-harness/190-hermes-agent.md) | workflow | ✓ | done | 三泳道（前台 / 后台 review / 技能库与 Curator）：交付后分叉 → 分派侧白名单（越界得拒绝回执）→ skill_manage 记署名 → 下次会话进目录（trace 动画；新创作，无原文 mermaid 块） |
| [dsh-superagent--message-lifecycle](./agent-harness/dsh-superagent--message-lifecycle.mmd) | [182 dsh-superagent §2](../../research/agent-harness/182-dsh-superagent.md) | workflow | ✓ | done | 双泳道（程序强制·宿主代码 / 模型判断·两个会话）：触发→Gate 准入→研判→薄路由→原子建单（票据+订阅）→执行器→先记账后交付，旁支含策略变更只通知、超范围退回、ended 工单真人复活先重验；三卡：两级过滤/上下文≠权限/约束五级阶梯；candidate JSON 入 `docs/diagrams/dsh-superagent--message-lifecycle/` |
| [dsh-superagent--attention-lifecycle](./agent-harness/dsh-superagent--attention-lifecycle.mmd) | [182 dsh-superagent §6](../../research/agent-harness/182-dsh-superagent.md) | lifecycle | ✓ | done | 四泳道（正常流/等人/救援/终结）状态机：排队→干活⇄空闲（订阅/后台唤醒）、等人三态（答/审/救）、终结可被真人消息复活·先重验票据；三卡：首行命中/复活规则/注意力优先；candidate JSON 入 `docs/diagrams/dsh-superagent--attention-lifecycle/` |
| [claude-code-bg-tasks--placeholder-notification-loop](./agent-harness/claude-code-bg-tasks--placeholder-notification-loop.mmd) | [176 并发重学 §3](../../research/agent-harness/176-claude-code-concurrency-relearn.md) | workflow | ✓ | done | 三泳道（对话流 / 主循环 / 执行路径）：双闸分派 → 占位回执守住协议名额，后台执行经结果字典以通知回流下一轮（独立重学篇；新创作，无原文 mermaid 块） |
| [claude-code-cron--four-layer-decoupling](./agent-harness/claude-code-cron--four-layer-decoupling.mmd) | [176 并发重学 §4](../../research/agent-harness/176-claude-code-concurrency-relearn.md) | workflow | ✓ | done | 四泳道（判时 / 缓冲交付 / 执行 / 持久化）：判时→队列→非阻塞抢锁→消费注入，让行回环与 durable 往返旁挂（独立重学篇；新创作，无原文 mermaid 块） |
| [dsa--evidence-pipeline](./agent-harness/dsa--evidence-pipeline.mmd) | [178 DSA §2](../../research/agent-harness/178-daily-stock-analysis.md) | workflow | ✓ | done | 四泳道（入口/共享地基/Agent 路径/交付）：五段流水线在选模型后分岔，Agent 路径多一道只降不升汇流（新创作，无原文 mermaid 块） |
| [dsa--controlled-synthesis](./agent-harness/dsa--controlled-synthesis.mmd) | [178 DSA §7](../../research/agent-harness/178-daily-stock-analysis.md) | workflow | ✓ | done | 四泳道（证据/核心角色路/策略路/裁决）：核心角色解析直通、外来策略先验票，分歧摘要上桌后 RiskGuard 单向裁决（新创作，无原文 mermaid 块） |
| [tradingagents--question-flow](./agent-harness/tradingagents--question-flow.mmd) | [261 §2](../../research/agent-harness/261-tradingagents.md) | architecture | ✓ | done | 一次提问的流转：问题→主 agent 一步→（数据与计算工具 / 四位专家）→证据仓领编号→答案与来源清单；限额到了转入不调工具的收尾步（虚线）再写答案；证据仓按编号把结果送回主 agent 的下一步（虚线回流）；「主 agent 的上下文」边界框住主 agent 一步与收尾步；三卡：限额封的是收集不是答案 / 编号贯穿始终 / 并行有共享额度；candidate JSON 入 docs/diagrams/tradingagents--question-flow/（新创作，无原文 mermaid 块） |
| [pi--request-flow](./agent-harness/pi--request-flow.mmd) | [262 §1](../../research/agent-harness/262-pi.md) | architecture | ✓ | done | 一个提示的流转：用户提示→主循环→模型服务商（请求与回复）→扩展事件（tool_call 门与 tool_result 变换）→工具批（并行，同文件按路径串行）→会话树（追加记录）；会话树沿叶现算上下文回到主循环（虚线），超预算转入压缩；用户中途插话经两条队列（steering、follow-up）在回合间放入主循环；缓存预热向模型服务商重放上一个请求（虚线）；三卡：插话分两条队列 / 会话只追加、上下文现算 / 边界在隔离、不在逐次确认；candidate JSON 入 docs/diagrams/pi--request-flow/（新创作，无原文 mermaid 块） |

### agent-infra/（Agent 基础设施精读）

| slug | 源文档锚点 | 类型 | 产物 | 状态 | 备注 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| [archify--finalize-gates](./agent-infra/archify--finalize-gates.mmd) | [259 §2](../../research/agent-infra/259-archify.md) | workflow | ✓ | done | finalize 四道门首败即停：候选 → validate（字段 · 几何 · 证据）→ deliver（渲染 + 九项检查）→ check（指纹对回执）→ browser-check（四种屏幕尺寸实测）→ 回执；validate 不过带诊断回到 Agent 按诊断改一处，同一问题先修两轮、再试一次仍在则如实上报缺口；三卡：首败即停 / 回执只证明查过的事 / 两轮上限写给 Agent；candidate JSON 入 `docs/diagrams/archify--finalize-gates/` |
| [archify--evidence-pinning](./agent-infra/archify--evidence-pinning.mmd) | [259 §3.4](../../research/agent-infra/259-archify.md) | sequence | ✓ | done | 仓库证据钉定：候选带仓库地址 · 提交号 · 行号 → archify validate 核仓库地址（本地仓库匹配）→ 读该提交号下的文件（内容与行数）→ 行号在范围内给出 SRC 徽章，越界报 line-out-of-range；两卡：只认已提交字节 / 对不上就拒收；candidate JSON 入 `docs/diagrams/archify--evidence-pinning/` |
| [agent-skills-std-lifecycle](./agent-infra/agent-skills-std-lifecycle.mmd) | [230 §4/§6](../../research/agent-infra/230-agent-skills-standard.md) | workflow | ✓ | done | 运行相（三代版）：发现双域→宽容装载→目录 tier1 常驻→激活 tier2 整读→执行 tier3 按需→压缩豁免；旁路=严格校验器与注入防御；三级账本/静默退化红线两卡 |
| [agent-skills-std-dual-track](./agent-infra/agent-skills-std-dual-track.mmd) | [230 §8/§11](../../research/agent-infra/230-agent-skills-standard.md) | workflow | ✓ | done | 治理相（三代版）：守门哲学→规范面（唯一权威）→校验轨道严格/装载轨道宽容（同一官方两口径）→Claude Code 20 字段、claude.ai 六字段硬门、Codex .agents/skills+旁车→生态 46 家·51 条 PR；三轨分工/互操作锚点两卡 |
| [jev--shared-read-isolated-branches](./agent-infra/jev--shared-read-isolated-branches.mmd) | [200 §4](../../research/agent-infra/200-jev-system-one-model.md) | dataflow | ✓ | done | 共享读 · 隔离问：state 只编码一次、题面附于前缀后、分支互不可见 → 概率 + confidence → 代码三档分流；多问近乎免费 / 隔离是真的 / 无跨题不变量三卡 |
| [jev--calibration-territory](./agent-infra/jev--calibration-territory.mmd) | [200 §5](../../research/agent-infra/200-jev-system-one-model.md) | dataflow | ✓ | done | 校准的领地：RLCD 受训分布内可对账（ECE 0.031）→ 漂移后照报七成（密封集 ECE 0.220）/ 内在随机无基准 → 影子运行抽检 + 温度缩放重标 |
| [slack-ai--capability-map](./agent-infra/slack-ai--capability-map.mmd) | [256 §2](../../research/agent-infra/256-slack-ai-in-slack.md) | architecture | ✓ | done | AI in Slack 能力地图：主链「用 AI 造 Slack 应用→Agent 应用→Slack 工作区」，Slackbot 技能与其他集成虚线汇入；MCP 两个方向按「谁提供工具」分流（外部 AI 客户端→Slack MCP Server→工作区，Slackbot→外部 MCP server 授权后调用），Slack 平台边界框住三者；candidate JSON 入 docs/diagrams/slack-ai--capability-map/ |

### cognitive-context/（认知与上下文精读与蓝图）

| slug | 源文档锚点 | 类型 | 产物 | 状态 | 备注 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| [memadapter--three-stage-pipeline](./cognitive-context/memadapter--three-stage-pipeline.mmd) | cognitive-context/015-memadapter-counterfactual-adaptation.md §3 机制（arXiv:2610.05162v1 §3） | workflow | ✓ | done | 检索后三阶段主链（记忆→反事实归纳→边界卡→反思→使用指令→证据锚定→答案）；双泳道区分「任务无关·不看当前查询」与「任务条件化·对照当前任务」；三卡：为何不看查询/边界≠过滤/原型实测阶梯 |
| [context-layer--failure-map](./cognitive-context/context-layer--failure-map.mmd) | cognitive-context/013-context-layer-blueprint.md §1 失效模式登记簿 | architecture | ✓ | done | 十簇蛇形主链×三条问题带；sublabel=代表失效+行数、tag=主要防护；三卡：十簇×五轴对位/绕开测试/回路在线三条件 |
| [powercontext--review-gates](./cognitive-context/powercontext--review-gates.mmd) | cognitive-context/016-powercontext-context-runtime.md §5 评审门（信源：oceanbase/powercontext core-concepts / review-candidates） | workflow | ✓ | done | 三权分立主链（生成模型→评审收件箱→评审决策→不可变 Revision→显式导出到宿主）+ 直接写入与有界召回两条旁支；三卡：三权分立/乐观锁防偷换/召回边界 |
| [amc--five-dreams](./cognitive-context/amc--five-dreams.mmd) | cognitive-context/254-anthropic-agent-memory-components.md §2 全貌（信源：Anthropic《The components of agent memory》2026-11-06） | workflow | ✓ | done | 五泳道：四层存储（常驻注入/表征/笔记/转录）自上而下、时间线居中；Dreaming 五种动作（纠错/建表征/按目标聚焦/补缺/晋升）落在目标层泳道，主线会话→笔记→Dreaming→晋升→下一次会话；finalize showcase 四门回执入库 |
| [context-layer-blueprint--industry-landscape](./cognitive-context/context-layer-blueprint--industry-landscape.mmd) | cognitive-context/013-context-layer-blueprint.md §11.1 描述还是执行（2026-10-10 微改重锚） | architecture | ✓ | done | 微改：四路线谱系+Palantir 异类收敛「治理往 SQL 生成之前挪」；+Forrester 双阵营与传输vs含义判词、Gartner 60% projection 带口径注 |
| [context-layer-blueprint--first-class-object](./cognitive-context/context-layer-blueprint--first-class-object.mmd) | cognitive-context/013-context-layer-blueprint.md §2 问题定义与分析单元（式2/式3/式4 与四类失效四个根因） | dataflow | ✓ | done | 新增：ℰ→E_rel→Char→C→(C,𝒯)→f_context 装配事务主链；四类失效挂事务内部、八算子作加工位；验收以事务为最小单元入卡 |
| [context-layer-blueprint--architecture](./cognitive-context/context-layer-blueprint--architecture.mmd) | cognitive-context/013-context-layer-blueprint.md §3 总纲：三面蓝图（§3.1 三面承重/§3.3 机制＝多轴组合/§3.4 六段两环） | architecture | ✓ | done | v3 重设计：三轴顺序链→三面独立承重（验收面十簇×结构面五轴+M1–M7 跨轴组合挂件×时间面六段两环回边；v2 见 git 史） |
| [context-layer-blueprint--layer-mechanism-map](./cognitive-context/context-layer-blueprint--layer-mechanism-map.mmd) | cognitive-context/013-context-layer-blueprint.md §3.3 机制＝多轴组合（2026-10-10 重绘） | architecture | ✓ | done | 重绘：层×机制→五轴虚线主链（各轴挂专属失效锚）+M1–M7 按轴向量跨轴组合（M2/M6 单轴独色全落权威）；无全轴/无落不进轴两否定判词入卡 |
| [context-layer--lifecycle](./cognitive-context/context-layer--lifecycle.mmd) | cognitive-context/013-context-layer-blueprint.md §9 时间面：生命周期六段两环 | lifecycle | ✓ | done | 重绘：CGAVE 五段单程→六段两环（L1–L6 主轴 + 验证环 L4→L2/L6、进化环 L5→L2 一等化；G 法则钉段间转换，嵌套时间尺度入卡） |
| [context-layer-blueprint--object-lifecycle](./cognitive-context/context-layer-blueprint--object-lifecycle.mmd) | cognitive-context/013-context-layer-blueprint.md §9.2 L6 衰减退役与 §4 资产轴 | lifecycle | ✓ | done | 微改：增 retired 显式退役终态；两级死亡两口径（轮内可恢复 vs 目录级有账）入结论卡 |
| [context-layer-blueprint--mcp-threat-model](./cognitive-context/context-layer-blueprint--mcp-threat-model.mmd) | cognitive-context/013-context-layer-blueprint.md §5.4–§5.5 供给面威胁模型（2026-10-10 微改重锚） | architecture | ✓ | done | 微改：+intent legitimation 单列记忆面新威胁（非注入）+写入端扫描先于巩固时序注；六威胁×拦截位一一对应 |
| [context-layer--assembly-economics](./cognitive-context/context-layer--assembly-economics.mmd) | cognitive-context/013-context-layer-blueprint.md §6 装配轴（2026-10-10 复用重锚） | workflow | ✓ | done | 复用图（拓扑未变）：五旋钮+双通道统一+出口守卫；正文经 170–175 新代口径重写 |
| [context-layer--read-pipeline](./cognitive-context/context-layer--read-pipeline.mmd) | cognitive-context/013-context-layer-blueprint.md §7 章首（Context Engine 读路径目标态总览） | workflow | ✓ | done | 新增：ContextRequest→①Resolve→②Plan→③Retrieve 双范式→④Fuse RRF 信任重排→⑤Guard 五查→⑥Compose→⑦Emit ContextBundle；dropped/overrides 旁路；五类型为 Context Engine 口径、非 013 五源投影（ADR-5），Context Pack 为设计新词（两处同名不同义已标），目标态现状对账 §12.4/§12.1 |
| [context-layer--ingest-pipeline](./cognitive-context/context-layer--ingest-pipeline.mmd) | cognitive-context/013-context-layer-blueprint.md §4 资产轴章首（纳管管线目标态总览）＋ 014 §3.1 编目相前四段同构（第 5 段新鲜度冒泡无对应节点） | workflow | ✓ | done | 新增：Ingest 登记指针→Normalize 归一四件套（不调用 LLM）→Classify→Tier L0≤256/L1≤4000/L2 指针阶梯→Tag/Index（条目元数据·向量化·ctx:// URI）；治理形态/所属域/效力与作用域/Parser 四件套/条目元数据/复核周期/ctx:// 为设计新词已标；与 §7 读路径图首尾相接 |
| [context-layer--injection-points](./cognitive-context/context-layer--injection-points.mmd) | cognitive-context/013-context-layer-blueprint.md §12.1 五源注入点实况 | workflow | ✓ | done | 复用图：九路×五个接入点×assemble() 未接线 |
| [context-layer--evolution-levers](./cognitive-context/context-layer--evolution-levers.mmd) | cognitive-context/013-context-layer-blueprint.md §8.5 进化杠杆 | architecture | ✓ | done | 复用图：6+1 杠杆与 8 态状态机（context_strategy 仅为提案、代码零命中） |
| [horizon-context--problem-to-mechanisms](./cognitive-context/horizon-context--problem-to-mechanisms.mmd) | cognitive-context/011-horizon-context.md §1 | dataflow | ✓ | done | 三类问题现象归到「语义无人治理」一个根源和三个根因，根因对到 M1、M2、M3、M6，再接 M4 背书、M5 对账、M7 纳管；§3.1–§3.3 只做供给与外达、不承重。 |
| [horizon-context--three-stage-governance](./cognitive-context/horizon-context--three-stage-governance.mmd) | cognitive-context/011-horizon-context.md §3 三阶段治理 | dataflow | ✓ | done | 三阶段治理骨架：三路并列汇聚 → Horizon Catalog 脊柱 → 三路并列富化 → AI-ready 上下文脊柱 → 三面并列激活；节点副标注成熟度与承重/降级锚点（M1·M5 / §3.1–§3.3），结论卡载「三阶段是供给不是承重」与本轮未采纳的校准；2026-09-21 抽源重制，原块三条串行链按 %% fix 修正为并列 |
| [horizon-context--collect-enrich-activate](./cognitive-context/horizon-context--collect-enrich-activate.mmd) | cognitive-context/011-horizon-context.md §3.1 供给富化 | dataflow | ✓ | done | 三段流水线：三源并列汇入目录 → 显式/隐式双轨（冲突浮出人工裁决）→ 四因子排序 → 三类消费者；2026-09-17 重评选后随 §3.1 嵌入 |
| [horizon-context--declaration-execution](./cognitive-context/horizon-context--declaration-execution.mmd) | cognitive-context/011-horizon-context.md §2 M1 语义视图 | workflow | ✓ | done | 双不变量：声明相（口径单点：五段式+结构校验门）→ 执行相（查询期重算：RBAC + 策略 A 聚合）；2026-09-17 重评选 M1+M2 合并后重制 |
| [horizon-context--autopilot-loop](./cognitive-context/horizon-context--autopilot-loop.mmd) | cognitive-context/011-horizon-context.md §3.1 富化 | workflow | ✓ | done | Autopilot 创作闭环：六路输入面 → 验证门（无效即弃）→ SV+VQR 受治理入库 → 激活 → 反馈回流 Suggestions；trace 动效版 |
| [horizon-context--engine-governance](./cognitive-context/horizon-context--engine-governance.mmd) | cognitive-context/011-horizon-context.md §2 M3 语义级治理 | workflow | ✓ | done | 语义级治理拓扑：定义与策略同体（defined-once-enforced-everywhere）+ 双层防线（检索过滤=体验/执行拒绝=底线）；2026-09-17 重评选一拆为三后重制（出口安检移 §3.3） |
| [horizon-context--resolve-activation](./cognitive-context/horizon-context--resolve-activation.mmd) | cognitive-context/011-horizon-context.md §2 M4 验证锚定 | sequence | ✓ | done | 应答层验证锚定时序：VQR 相似路由 → 以已验证 SQL 为生成依据 + 对账重算 / 未命中标「未经核准」/ no_governed_coverage 警告 + 评测闭环墙外边界；2026-09-17 重评选升格后重制 |
| [horizon-context--four-factor-ranking](./cognitive-context/horizon-context--four-factor-ranking.mmd) | cognitive-context/011-horizon-context.md §3.2 检索 | dataflow | ✓ | done | 四因子排序数据流：五路信号 → R/A/P/F 四因子 → 加权合成 + 显式 tie-break → top-k；trace 动效版 |
| [horizon-context--open-interop](./cognitive-context/horizon-context--open-interop.mmd) | cognitive-context/011-horizon-context.md §3.3 生态 | architecture | ✓ | done | 开放互操作双路径：Ossie/SYSTEM$ 静态互通（已交付转换器）+ MCP/OAuth 运行时受控供给 + Automatic Data Agents 生态分发，反馈回流 popularity；trace 动效版 |
| [horizon-context--component-panorama](./cognitive-context/horizon-context--component-panorama.mmd) | cognitive-context/011-horizon-context.md §4.1 组件全景 | architecture | ✓ | done | 组件全景：组件按重评选后四簇（口径与应答/治理执法/账本/供给与出口降级区+消费端）分段，机制锚点入节点；2026-09-17 重评选后重制（dataflow 行上限装不下 7 节点降级簇，改 architecture 渲染器） |
| [horizon-context--evolution-timeline](./cognitive-context/horizon-context--evolution-timeline.mmd) | cognitive-context/011-horizon-context.md §4.2 演进时间线 | dataflow | ✓ | done | 三阶段演进时间线：14 里程碑排入五段泳道，机制锚点按重评选后口径重标（含 MS14 2026-09 生态加码）；2026-09-17 重评选后重制 |
| [horizon-context--row-column-policy](./cognitive-context/horizon-context--row-column-policy.mmd) | cognitive-context/011-horizon-context.md §2 M2 行列级策略 | workflow | ✓ | done | 查询期行列级访问策略：masking/row access/aggregation/projection 四策略对象 + 策略所有者角色求值 + IS_AGENT_ACTIVATED 严拒面 + tag-based 衔接 M7；2026-09-17 重评选 M3 拆分后新增 |
| [horizon-context--lineage-ledger](./cognitive-context/horizon-context--lineage-ledger.mmd) | cognitive-context/011-horizon-context.md §2 M5 列级血缘 | dataflow | ✓ | done | 端到端列级血缘：引擎执行自动沉淀依赖边 + OpenLineage 三道闸摄取 → 内外单一账本 + GET_LINEAGE 取数 + 盲区如实；2026-09-17 重评选新晋机制新增 |
| [horizon-context--agent-identity](./cognitive-context/horizon-context--agent-identity.mmd) | cognitive-context/011-horizon-context.md §2 M6 Agent Identity | workflow | ✓ | done | 四种入口识别为 Agent 会话，实际权限取用户 RBAC 与 RSS 允许面的交集、只减不增，交集为空就拒绝；范围内的查询留下 agent_type 和调用链审计。 |
| [horizon-context--classification-tagging](./cognitive-context/horizon-context--classification-tagging.mmd) | cognitive-context/011-horizon-context.md §2 M7 分类标签 | workflow | ✓ | done | 分类与标签驱动策略传播：持续分类 → 系统标签 → 一次性映射（掩码不可直绑系统标签）→ 用户标签驱动 tag-based 策略 → 新列自动纳管；未映射=显式缺口；2026-09-17 重评选新晋机制新增 |
| [openviking--panorama](./cognitive-context/openviking--panorama.mmd) | cognitive-context/014-openviking.md §1.2 图 1 | architecture | ✓ | done | 一树三相三面总览：`viking://` 三个空间居中，编目、检索、记忆三相绕树写、读、回写，外围是网关、治理、编译三个面。 |
| [openviking--causal-chain](./cognitive-context/openviking--causal-chain.mmd) | cognitive-context/014-openviking.md §1.2 图 2 | workflow | ✓ | done | 因果脉络链：四种观察归因到三个缺口，推出六条设计规格，落到一棵树和五条执行路径，再接三层证据。 |
| [openviking--gateway-proxy](./cognitive-context/openviking--gateway-proxy.mmd) | cognitive-context/014-openviking.md §5.1 图 12 | workflow | ✓ | done | Gateway 代理一轮五步：识别会话、回放记忆、召回、转发上游、滞后保存，旁支是回复期间的工具代理。 |
| [openviking--governance-layers](./cognitive-context/openviking--governance-layers.mmd) | cognitive-context/014-openviking.md §5.2 图 13 | architecture | ✓ | done | 治理面六层：租户与角色、ACL、静态加密、敏感值占位、版本快照、打包迁移。 |
| [openviking--ingest-phase](./cognitive-context/openviking--ingest-phase.mmd) | cognitive-context/014-openviking.md §3.1 图 5 | dataflow | ✓ | done | 编目相写路径：解析切分、内容提交、异步生成摘要、向量化入索引，子目录摘要变了才向上冒泡。 |
| [openviking--retrieval-phase](./cognitive-context/openviking--retrieval-phase.mmd) | cognitive-context/014-openviking.md §3.2 图 8 | workflow | ✓ | done | 检索相：`find` 恒走平铺，`search` 配了精排才扩池召回、单遍精排、阈值后置，context 模式再做六域配额装配。 |
| [openviking--namespace](./cognitive-context/openviking--namespace.mmd) | cognitive-context/014-openviking.md §2.1 图 4 | architecture | ✓ | done | 三空间命名地图：三个可见根、`user` 下的保留段，以及 `peers` 内容段只认 memories 和 resources。 |
| [openviking--uri-scope-tree](./cognitive-context/openviking--uri-scope-tree.mmd) | cognitive-context/014-openviking.md §2.1 图 3 | architecture | ✓ | done | `viking://` 根下的三个空间和 `peers/{peer}` 子树，类型由路径结构推导，附 `resources/memories` 仍是 resource 的反例。 |
| [openviking--tiering-l0-l1-l2](./cognitive-context/openviking--tiering-l0-l1-l2.mmd) | cognitive-context/014-openviking.md §3.1 图 6 | architecture | ✓ | done | L0/L1/L2 生成链：文件摘要经确定性等距采样汇总成目录 L1，零 LLM 裁出 L0，各层进向量索引。 |
| [openviking--freshness-bubbling](./cognitive-context/openviking--freshness-bubbling.mmd) | cognitive-context/014-openviking.md §3.1 图 7 | dataflow | ✓ | done | 新鲜度冒泡：子目录 L0 没变不做事，变了上报父目录，父目录无基线或子项不超过 32 就立即刷新，否则攒够 10% 才刷新。 |
| [openviking--intent-typed-queries](./cognitive-context/openviking--intent-typed-queries.mmd) | cognitive-context/014-openviking.md §3.2 图 9 | workflow | ✓ | done | 意图分析拆单：有会话时拆成资料、记忆、技能三路查询，各自检索后直接拼接，不去重不归一。 |
| [openviking--session-commit-two-phase](./cognitive-context/openviking--session-commit-two-phase.mmd) | cognitive-context/014-openviking.md §4.2 图 10 | lifecycle | ✓ | done | 会话两阶段提交状态机：同步归档事实层，异步提炼记忆，成功写 `.done`，失败进 `.failed` 终态，重投遇到 `.done` 就跳过。 |
| [openviking--memory-identity](./cognitive-context/openviking--memory-identity.mmd) | cognitive-context/014-openviking.md §4.3 图 11 | workflow | ✓ | done | 记忆身份判据：向量检索只做提名，身份字段生成确定性 URI，按文件名直查后落卡。 |
| [openviking--lab-break-matrix](./cognitive-context/openviking--lab-break-matrix.mmd) | cognitive-context/014-openviking.md §6.3 图 14 | workflow | ✓ | done | 五次破坏性实验（B1、B3、B4、B6、B7）各自的退化，以及它们之间的三条工程教训。 |

### knowledge-graph/（知识与图谱精读）

| slug | 源文档锚点 | 类型 | 产物 | 状态 | 备注 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| [graphify--three-pass-pipeline](./knowledge-graph/graphify--three-pass-pipeline.mmd) | [070 §2](../../research/knowledge-graph/070-graphify.md) | workflow | ✓ | done | 三阶段流水线：Pass 1 代码结构解析（Tree-sitter / SQL 确定性解析 → EXTRACTED 显式边 → INFERRED 第二轮调用解析）、Pass 2 本地 Whisper 转录、Pass 3 并发 LLM 子代理抽取（转录稿并入转换步骤）→ 图组装（build.py）→ NetworkX 有向图 → Leiden 聚类 / God Nodes 识别 → 交付产物；三卡：动静分流/双轨置信度/语义边与拓扑治理；candidate JSON 入 `docs/diagrams/graphify--three-pass-pipeline/` |

### model-architecture/（模型架构精读）

| slug | 源文档锚点 | 类型 | 产物 | 状态 | 备注 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| [kda--evolution-ladder](./model-architecture/kda--evolution-ladder.mmd) | [250 §3](../../research/model-architecture/250-linear-attention-kda.md) | workflow | ✓ | done | 门控演进阶梯：Softmax→线性注意力→+短卷积→DeltaNet→GDN→KDA 五档（每档加一个门治一种病）+ RWKV 平行路线 + Hybrid 产业收敛分支；三卡：粒度天花板/训练视角/2026 产业配比；candidate JSON 入 `docs/diagrams/kda--evolution-ladder/` |
| [kda--chunkwise-two-level](./model-architecture/kda--chunkwise-two-level.mmd) | [250 §4](../../research/model-architecture/250-linear-attention-kda.md) | dataflow | ✓ | done | chunk-wise 两级并行数据流：Token 切块 → 块间宏观（Transition/Δ 各块独立）与块内微观（WY 解下三角得 U/W）两路 → 汇合 E=U−WS₀ᵀ → 产出块末状态 S_C 与全部输出 O；两卡：两级分工/重写精确性；candidate JSON 入 `docs/diagrams/kda--chunkwise-two-level/` |

### multimodal-models/（多模态模型精读）

| slug | 源文档锚点 | 类型 | 产物 | 状态 | 备注 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| [ktp--intervention-ladder](./multimodal-models/ktp--intervention-ladder.mmd) | [240 §2](../../research/multimodal-models/240-visual-generation-knowledge-transfer.md) | workflow | ✓ | done | 干预阶梯：画图出口落差 → 直接迁移 / 文本对齐 / 交错对齐 / 先画再读四级三模型均值 + 遮掉图像损失消融支线；candidate JSON 入 `docs/diagrams/ktp--intervention-ladder/` |
| [ktp--protocol](./multimodal-models/ktp--protocol.mmd) | [240 §5](../../research/multimodal-models/240-visual-generation-knowledge-transfer.md) | workflow | ✓ | done | 训练与评测协议：数据构造 → 对齐集 / 测试集同一次训练 → 只在测试集算分（文字问答 + 重画）；虚线标「跨实体迁移？」；candidate JSON 入 `docs/diagrams/ktp--protocol/` |
| [oe--3c-three-paths](./multimodal-models/oe--3c-three-paths.mmd) | 253 §4（信源 arXiv 2611.00172v1 §6–8 三桥 / Table 9–10 / 图 5–6 / 式 5） | workflow | [HTML](../architecture/multimodal-models/oe--3c-three-paths.html) · [PNG](../architecture/multimodal-models/oe--3c-three-paths-dark.png) | 已入库 | finalize showcase 四门回执（2026-11-07）：三桥交互深度递进、3C 分立举证、Δcomp 判据 |
| [ib--two-pipelines](./multimodal-models/ib--two-pipelines.mmd) | 255 §2（信源 arXiv 2601.03888v5 / breeze-tts daa6cb2 / HF api 2026-11-15 快照） | workflow | [HTML](../architecture/multimodal-models/ib--two-pipelines.html) · [PNG](../architecture/multimodal-models/ib--two-pipelines-dark.png) | 已入库 | finalize showcase 四门回执（2026-11-15）：两路线同轴对照（级联可控 vs 单模型实时）；candidate JSON 入 docs/diagrams/ib--two-pipelines/ |
| [oe--anatomy-five-parts](./multimodal-models/oe--anatomy-five-parts.mmd) | 253 §2（信源 §2.1 五件套 / Table 1–2 / 图 2） | architecture | [HTML](../architecture/multimodal-models/oe--anatomy-five-parts.html) · [PNG](../architecture/multimodal-models/oe--anatomy-five-parts-dark.png) | 已入库 | finalize showcase 四门回执（2026-11-07）：结构五件套＋两决策位、模态接入层/共享处理核心两边界 |
| [qa4--one-sentence-path](./multimodal-models/qa4--one-sentence-path.mmd) | 264 §2（信源 百炼官方文档 2027-01-01 快照） | workflow | [HTML](../architecture/multimodal-models/qa4--one-sentence-path.html) · [PNG](../architecture/multimodal-models/qa4--one-sentence-path-dark.png) | 已入库 | finalize showcase 四门回执（2027-01-01）：一行字的去程和回程（查次数 → 切句 → 定读法 → 合成 → 传回声音和时刻），两处例外（话没说完先存着、发得太多被退回）；candidate JSON 入 docs/diagrams/qa4--one-sentence-path/ |
| [vs--one-line-to-sound](./multimodal-models/vs--one-line-to-sound.mmd) | [265 §1](../../research/multimodal-models/265-voicestudio.md) | workflow | ✓ | done | VoiceStudio 里一句话怎样变成声音：你、外壳、别人的模型、例外四条泳道，只有出声那一步归模型；标记模型没装上时照常出声；candidate JSON 入 `docs/diagrams/vs--one-line-to-sound/` |

### physical-ai/（Physical AI 精读）

| slug | 源文档锚点 | 类型 | 产物 | 状态 | 备注 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| [pai--closed-loop-elements](./physical-ai/pai--closed-loop-elements.mmd) | [251 §3](../../research/physical-ai/251-physical-ai-monograph.md) | workflow | ✓ | done | 闭环四要素：物理世界→感知估计→世界模型→决策控制→执行器主链，物理后果读回经上方通道闭合环；数据与仿真底座以部署期飞轮（虚线）回流世界模型；三卡：三尺度反馈/环经物理世界闭合/判据四推论；candidate JSON 入 `docs/diagrams/pai--closed-loop-elements/` |
| [pai--methodology-stack](./physical-ai/pai--methodology-stack.mmd) | [251 §5](../../research/physical-ai/251-physical-ai-monograph.md) | architecture | ✓ | done | Part II 技术栈三层落位：数据与仿真层（Ch3 感知/Ch4 数据仿真）供料基础模型层（Ch5 世界模型/Ch6 操作/Ch7 全身运动），智能体与硬件层（Ch8/Ch9）承载执行并回到物理世界闭环；三卡：供料链/四要素落位/闭环出口；candidate JSON 入 `docs/diagrams/pai--methodology-stack/` |

### self-evolution/（自进化精读）

| slug | 源文档锚点 | 类型 | 产物 | 状态 | 备注 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| [no-second-run--decoupled-loops](./self-evolution/no-second-run--decoupled-loops.mmd) | [146 No Second Run §2](../../research/self-evolution/146-no-second-run-pretraining-rsi.md) | workflow | ✓ | done | 预训练 RSI 解耦闭环：异常调测环 + 潜能环 + 经验度量环与上下文底座 |
| [dream-rsi--two-phase-loop](./self-evolution/dream-rsi--two-phase-loop.mmd) | [144 §2](../../research/self-evolution/144-dream-rsi.md) | workflow | ✓ | done | 在线真实世界 ↔ 离线重放世界两相闭环（trace 动画） |
| [dream-rsi--replay-simulator](./self-evolution/dream-rsi--replay-simulator.mmd) | [144 §4](../../research/self-evolution/144-dream-rsi.md) | workflow | ✓ | done | 决策接口 + 确定性转移 + 重放目标 V 三分量；底部通道回环 |
| [skillcycle--gates](./self-evolution/skillcycle--gates.mmd) | [258 §3.4](../../research/self-evolution/258-skillcycle.md)（信源：SkillCycle arXiv:2610.09430v1 §2.3–§2.4、附录 G） | workflow | ✓ | done | 一条规则改动怎样入库：四泳道（诊断 / 概率粗筛 / 成对环境验证 / 入库或退回），主线 训练记录→选证据→规则移除重打分→大模型提改动→概率粗筛→逐条闸→整库闸→入库，不经粗筛的改动直入逐条闸、两道闸不过都退回原状；candidate JSON 入 docs/diagrams/skillcycle--gates/，finalize showcase 四门回执入库 |
| [rsi-control--arena-framework](./self-evolution/rsi-control--arena-framework.mmd) | [259 §2](../../research/self-evolution/259-rsi-control.md) | workflow | ✓ | done | RSI Control Arena 评测与双通道审计框架：双轨任务分发、破坏杠杆实施、双通道审计与三门联合裁决（trace 动画） |
| [rewriting-rules--gate-loop](./self-evolution/rewriting-rules--gate-loop.mmd) | [263 §1](../../research/self-evolution/263-rewriting-their-own-rules.md) | architecture | ✓ | done | 改规矩的一圈：当前提示词→答题者做 10 道题→验证器贴标签→提议者写新版→门比得分，不低于旧版就换上、更低就扔掉；标签一次给提议者看、一次给门比分；四代之后最终提示词用 60 道不可能题考试；candidate JSON 入 docs/diagrams/rewriting-rules--gate-loop/（新创作，无原文 mermaid 块） |

### video-production/（视频与动效精读）

| slug | 源文档锚点 | 类型 | 产物 | 状态 | 备注 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| [mpt--pipeline](./video-production/mpt--pipeline.mmd) | [257 §2](../../research/video-production/257-moneyprinterturbo.md) | workflow | ✓ | done | 流水线总览：阶段放列（生成文字 → 配音定时长 → 取料与合成），谱系放泳道（输入与预检 / 大模型仅两处调用 / 配音与素材服务 / 确定性程序）；预检通过才开工，大模型只写文案与搜索词，配音的真实长度流向素材站、词时间流向字幕，素材取够即停后进入拼接与终渲；三卡：配音定时长 / 素材取够即停 / 失败留得住；candidate JSON 入 `docs/diagrams/mpt--pipeline/`；finalize showcase 四门回执与双主题 PNG 入库（2026-11-28） |

### perceives/（转换程序参考文档）

| slug | 源文档锚点 | 类型 | 产物 | 状态 | 备注 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| [framework--five-layers](./perceives/framework--five-layers.mmd) | perceives/framework.md | architecture | ✓ | done | SDK 客户端和服务端各层：MCP 工具层经 Pipeline 或直接调处理引擎层，下面是基础设施层和配置层。 |
| [framework--engine-registry](./perceives/framework--engine-registry.mmd) | perceives/framework.md | architecture | ✓ | done | 三个领域模块各把 2 个工具用 `@app.tool()` 注册到 `_registry.py` 的单一 app 实例，实例上再挂任务上下文中间件。 |
| [framework--mcp-tools](./perceives/framework--mcp-tools.mmd) | perceives/framework.md | architecture | ✓ | done | 6 个 MCP 工具、Pipeline 编排层和 Stage 工具层：两个单次转换工具在 `method=auto` 时进入编排链，各引擎经 `@register_tool` 挂到注册表。 |
| [framework--degradation-fallback](./perceives/framework--degradation-fallback.mmd) | perceives/framework.md | workflow | ✓ | done | `method=auto` 时 PDF 引擎按 Docling、OpenDataLoader、MinerU、Marker 依次降级，最后由 PyMuPDF 或 PyPDF 兜底，任一成功即返回。 |
| [framework--pdf-stages](./perceives/framework--pdf-stages.mmd) | perceives/framework.md | dataflow | ✓ | done | PDF 转 Markdown 的 S0 到 S9：预处理与扫描、版面分析、五路并行提取、组装和资源打包。 |
| [framework--webpage-stages](./perceives/framework--webpage-stages.mmd) | perceives/framework.md | workflow | ✓ | done | 网页转 Markdown 的 S1 到 S12：合规检查、获取降级链、主内容提取与清洗、富元素并行提取、转换排版和资源打包。 |
| [framework--engine-matrix](./perceives/framework--engine-matrix.mmd) | perceives/framework.md | architecture | ✓ | done | `method=auto` 时六个 PDF 引擎从 Docling 到 PyPDF 的降级顺序和各自的特长。 |
| [framework--prescan-strategy](./perceives/framework--prescan-strategy.mmd) | perceives/framework.md | workflow | ✓ | done | Smart 模式三个阶段：预扫描后由 LLM 出调度计划，Docling 和 PyMuPDF 并行执行，LLM 按质量信号择优并补充合并。 |
| [framework--lifecycle-sequence](./perceives/framework--lifecycle-sequence.mmd) | perceives/framework.md | sequence | ✓ | done | 一次 MCP 工具请求的时序：调用、限速、引擎执行、计时记录，最后返回类型化响应。 |
| [framework--request-flow](./perceives/framework--request-flow.mmd) | perceives/framework.md | workflow | ✓ | done | 引擎子进程里的转换缓存：命中且未过期直接返回，否则执行推理，结果非空才写回缓存。 |
| [development--test-pyramid](./perceives/development--test-pyramid.mmd) | perceives/development.md | architecture | ✓ | done | 单元测试和集成测试两层的测试金字塔。 |
| [development--tool-anatomy](./perceives/development--tool-anatomy.mmd) | perceives/development.md | architecture | ✓ | done | `@app.tool()` 工具函数在 `method=auto` 时怎样经编排链调度到 PDF 和网页两条 Stage 管线。 |
| [apple-silicon--engine-pipeline](./perceives/apple-silicon--engine-pipeline.mmd) | perceives/agents/apple-silicon-tuning.md | workflow | ✓ | done | Apple Silicon 上的引擎路由：按内存和芯片代次调 batch，各 Stage 分给 PyMuPDF、Docling、MinerU，扫描版可显式启用 Marker。 |
| [apple-silicon--vlm-auto-engine](./perceives/apple-silicon--vlm-auto-engine.mmd) | perceives/agents/apple-silicon-tuning.md | workflow | ✓ | done | MinerU 后端的选择：非 Apple Silicon 走 `pipeline`，指定了偏好就直接采用，偏好为 auto 时按 `mlx_vlm` 和 macOS 版本决定是否用 `vlm-auto-engine`。 |
| [pdf-engine--selection-matrix](./perceives/pdf-engine--selection-matrix.mmd) | perceives/agents/pdf-engine-selection.md | architecture | ✓ | done | 引擎选择的决策入口：静态策略保持 YAML 顺序；按文档特征路由时，缺特征就回退，特征不符就跳过，其余按 Stage 名进子规则。 |
| [pdf-engine--reflow-chain](./perceives/pdf-engine--reflow-chain.mmd) | perceives/agents/pdf-engine-selection.md | workflow | ✓ | done | `text_extraction` 的路由：扫描版把 Marker 排到最前，小于 5 页只用 PyMuPDF，其余保持 YAML 顺序。 |
| [pdf-engine--fast-path](./perceives/pdf-engine--fast-path.mmd) | perceives/agents/pdf-engine-selection.md | workflow | ✓ | done | `layout_analysis` 的快路径：布局不复杂、非扫描、页数小于 5 且候选里有 PyMuPDF 时只用它，否则走默认引擎链。 |
| [readme-zh--five-layers](./perceives/readme-zh--five-layers.mmd) | perceives/zh-CN/README.md | architecture | ✓ | done | 中文 README 的架构全景：SDK 客户端经 MCP 调工具层，再到 Pipeline、处理引擎、基础设施和配置各层。 |
| [perceives-readme--five-layers](./apps/perceives-readme--five-layers.mmd) | apps/perceives/README.md | architecture | ✓ | done | 英文 README 的架构全景：SDK 经 HTTP 到 6 个 MCP 工具，再到 Pipeline、处理引擎、基础设施和配置各层。 |

### wiki/（网站程序参考文档）

| slug | 源文档锚点 | 类型 | 产物 | 状态 | 备注 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| [deployment--production-topology](./wiki/deployment--production-topology.mmd) | [wiki/deployment.md §1.1](../../reference/wiki/deployment.md) | architecture | ✓ | done | 内容到上线：文章目录与 docs/ 经检查生成 content/，构建成 out/，推到 GitHub Pages；旁路是本地预览和自己的托管；边界框住一份仓库克隆；candidate JSON 入 docs/diagrams/deployment--production-topology/ |
| [deployment--local-build](./wiki/deployment--local-build.mmd) | [wiki/deployment.md §3.5b](../../reference/wiki/deployment.md) | workflow | ✓ | done | 两次运行两条泳道：第一次演练，通过就另存一份，第二次推的就是它；正文列七种会停的情况，图上画出前六种，归到「内容不对」和「网址对不上」两个出口；candidate JSON 入 docs/diagrams/deployment--local-build/ |
| [kg--build-pipeline](./wiki/kg--build-pipeline.mmd) | [wiki/design/knowledge-graph.md 数据流](../../reference/wiki/design/knowledge-graph.md) | workflow | ✓ | done | graph.json 从文章目录到浏览器；缺文件停止生成，no_kg 显示空图提示；candidate JSON 入 docs/diagrams/kg--build-pipeline/ |
| [publishing--user-flow](./wiki/publishing--user-flow.mmd) | [wiki/user-guide/publishing.md §8.2](../../reference/wiki/user-guide/publishing.md) | workflow | ✓ | done | 编辑视角：改文件、演练、核对网址（该删的带上清单再演练）、推演练过的那一份，附回滚回路；candidate JSON 入 docs/diagrams/publishing--user-flow/ |

### maxwell/（Maxwell 说明）

| slug | 源文档锚点 | 类型 | 产物 | 状态 | 备注 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| [maxwell--faculties](./maxwell/maxwell--faculties.mmd) | [README](../../../README.md#一核五翼)、[整体架构](../../concepts/framework.md#角色对照) | architecture | ✓ | done | 一核五翼：本我（主会话）向五个系部派活，系部副标题是技能名，五种对抗目标在「Maxwell 熵减引擎」框外；candidate JSON 入 docs/diagrams/maxwell--faculties/ |
| [maxwell--framework](./maxwell/maxwell--framework.mmd) | [整体架构](../../concepts/framework.md) | architecture | ✓ | done | 上层是你和要改的仓库，中层是会话（化身：主会话即本我派活，干活的 worker 拿一个主技能，评审即护道人单开、一件活只评一次，听潮亭简报和每周例行各用定时的固定对话），下层是本体（家目录）；开在家目录的会话自动带上规矩、技能和记忆，worker 按任务说明读主技能，评审照角色卡；主会话和定时的固定对话收工写回；编号 1 到 6 是一件活从提需求到点头才合的顺序；candidate JSON 入 docs/diagrams/maxwell--framework/ |
| [maxwell--task-loop](./maxwell/maxwell--task-loop.mmd) | [长任务怎么跑](../../concepts/subsystems/039-the-routine-system.md) | workflow | ✓ | done | 一件事的闭环：分档定时限，中、大的立契约放隔离再派活，重跑验收和一次评审同时开，验收红或有必改打回、改完跑复现，达标不等 CI 就问你合不合；小改看一遍就问；停和作废单列一道；candidate JSON 入 docs/diagrams/maxwell--task-loop/ |
| [maxwell--knowledge-flow](./maxwell/maxwell--knowledge-flow.mmd) | [知识库怎么设计](../../concepts/subsystems/035-the-knowledge-base.md) | workflow | ✓ | done | 收一份材料到引文核对：转换、逐页核对、入库、索引、检索、核对引文；两处停下来的出口；candidate JSON 入 docs/diagrams/maxwell--knowledge-flow/ |
