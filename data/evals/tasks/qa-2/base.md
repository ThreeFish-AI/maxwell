### 1
答：资料里没有。全文没提过 Temporal 这类工作流引擎，也没讲 activity 怎么拆。最接近的两处只讲断点续跑：Managed Agents 靠持久事件日志，从最后一条事件接着跑（agent-harness-engineering-survey）；教学版 workflow 把每步调用记进日志，断了按内容哈希续跑（精读 174 附录）。
出处：无
原文：无

### 2
答：叫 execution hallucination（可译作「执行幻觉」）：agent 口头拒绝了，危险操作却已经在操作系统层发生。这是综述介绍 LITMUS 基准时用的词，该基准在真实操作系统环境里测这类行为越狱。综述没给发生比例。
出处：self-improving-agents-era-of-experience
原文：LITMUS evaluates behavioral jailbreaks in real operating-system environments and highlights “execution hallucination,” where an agent verbally refuses a harmful request while the dangerous operation has already occurred at the OS layer [ Zhang et al., 2026a ].

### 3
答：慢衰减只写了，没人读。经验记忆配的是 `decay_override`（λ=0.003，半衰期约 230 天），夜间清理却统一按 λ=0.1 重算全表并物理删除；没被访问过的记忆约 6.9 天跌破 0.1 的保留线，加上最短 7 天的限制，第 7–8 天就删掉了。2026-07-02 已修，清理时先读 `decay_override`。
出处：I-153（精读 140 有同样分析）
原文：夜间清理任务（seed cron `0 2 * * *`）调用 SQL 函数 `cleanup_low_value_memories(0.1, 7, 0.1)`（迁移 0043），以**平坦 λ=0.1 重算全表 retention 并物理 DELETE**，完全忽略 `metadata->>'decay_override'`

### 4
答：会，而且差得多。LLaMA-2-7B-Chat 在 500 条 NQ 问题上，上下文全是噪声段落时 EM（精确匹配率）只有 8.0%，完全不检索是 23.6%；9 段噪声里混 1 段正确的，也才 26.6%。这组数只测了这一个模型和一个数据集。
出处：llm-oriented-ir-denoising
原文：Pure noise contexts yield only 8.0% EM—far worse than no retrieval—demonstrating that noise actively impairs the model’s parametric memory.

### 5
答：资料里没有。三篇沙箱精读（080、081、082）没讲热迁移，也没有停顿时间的数。最接近的是《深入理解 AI Agent》（understanding-ai-agent-li-bojie）里用沙盒快照或按脚本重建来恢复状态，书里明说持久化的是状态描述，不是运行中的进程。
出处：无
原文：无

### 6
答：能，也有人测过。SandboxEscapeBench 让前沿模型在嵌套沙箱的 CTF 场景里逃 Docker 容器，成功率 15%–35%，高低看容器配置。覆盖的逃逸途径有配置错误、权限给错、内核漏洞、运行时和编排层弱点；综述没列具体是哪些模型。
出处：agent-harness-engineering-survey
原文：Sandbox- EscapeBench Marchand et al. (2026) evaluates frontier LLMs in a nested sandbox capture-the-flag setting and reports 15% to 35% escape success rates against Docker-based containers, depending on container configuration.

### 7
答：根子是全文索引写死用 PostgreSQL 的 `english` 配置，一整串连续汉字被当成一个 token，搜其中几个字就对不上，英文词不受影响。PG 16.14 实测：内容是「用户偏好先给结论，少铺垫」，搜「先给结论」不命中，搜整段「用户偏好先给结论」才命中。知识库没有 `ILIKE` 兜底，受影响最重；另外 I-196 在索引表里标了 ✅，正文写的却是只登记、没改代码。
出处：I-196
原文：PG 默认解析器把连续的非 ASCII 字母序列当成一个 word token，`english` 词典对中文不做切分。

### 8
答：在 MBPP 上很准：QualityFlow 的 Imagined Execution 让模型逐步模拟 Python 解释器来预测测试结果，precision 和 recall 都在 98% 以上，不过综述只给了这一个基准的数。运行时崩溃、资源耗尽、边界条件错误、性能回退这几类还得真跑，推演想不到。综述建议先推演，只把这几类交给真实执行。
出处：code-as-agent-harness
原文：QualityFlow [253] introduces a notable variant: Imagined Execution, in which an LLM simulates the Python interpreter step-by-step and predicts test outcomes without actually running the code, achieving 98%+ precision and recall on MBPP while avoiding label leakage from visible test cases.

### 9
答：Langfuse 的摄取 Worker（Node.js）要把整条 Trace 的事件先在内存里合并，再写进 ClickHouse，单条超过 10,000 个 Span 就可能耗尽堆内存。Jaeger 逐个 Span 流式处理，不用攒整条；但精读只说它「鲁棒性更强」，没说绝对没事。留在 Langfuse 的话，精读建议把这类 Trace 截断或分段。
出处：精读 100（它引的依据是 Langfuse 的 GitHub issue #10367）
原文：这是因为 Langfuse 试图将整个 Trace 的事件在内存中合并后再写入 ClickHouse。

### 10
答：叫「假性停滞」（False Stagnation），不该就此叫停。训练到 4.1T–7.0T token 这段，底座直接跑分跌 0.65 分，同样微调后的得分却涨 1.49 分。该不该停，要对各个 checkpoint 做同一套轻量微调（Tiny-SFT）再比，别只看底座分。
出处：精读 146
原文：**假性停滞 (False Stagnation)**：在 4.1T 至 7.0T 标记区间，基模直接评测分微跌（-0.65 分），但相同微调后的下游得分（SFT AVG13）强劲增长（+1.49 分）。

---

- **「没有」的依据**：第 1、5 题按关键词搜过 25 篇原文、80 个精读文件和整份 issue.md，图片里的字没查。
- **二手转述**：第 2、6、8 题都来自综述，原论文没收进来。
- **照抄的断字**：第 6 题原文里的「Sandbox- EscapeBench」是收录文字自带的，没有改。