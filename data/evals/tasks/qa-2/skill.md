10 题里 8 题有答案，第 1、5 题资料里没有。引文都已逐字核对。

### 1
答：资料里没有。收录原文、精读和 issue 里都没有讲 Temporal 这类持久化工作流引擎，也就没有 activity 的拆法。最接近的一段（`agent-harness-engineering-survey` PDF 第 31 页）只讲 Managed Agents 崩溃后靠 `wake(sessionId)` 从会话日志接着跑，没谈怎么拆。
出处：无
原文：无

### 2
答：叫 execution hallucination（执行幻觉，译名是我加的）。LITMUS 在真实操作系统环境里测行为越狱时点出了它：agent 口头拒绝了有害请求，危险操作却已经在操作系统层发生。资料没给发生率。
出处：`self-improving-agents-era-of-experience`，PDF 第 54 页
原文：「LITMUS evaluates behavioral jailbreaks in real operating-system environments and highlights “execution hallucination,” where an agent verbally refuses a harmful request while the dangerous operation has already occurred at the OS layer [ Zhang et al., 2026a ].」

### 3
答：慢衰减写在 `decay_override` 里（λ=0.003，约 230 天半衰），可夜间清理不读它，一律按 λ=0.1 重算全表，再物理删除。没被检索过的记忆约 6.9 天就跌破 0.1 的保留线，加上至少留 7 天的门槛，第 7 到 8 天被删。I-153 的修法是清理时优先取 `decay_override`。
出处：I-153
原文：「夜间清理任务（seed cron `0 2 * * *`）调用 SQL 函数 `cleanup_low_value_memories(0.1, 7, 0.1)`（迁移 0043），以**平坦 λ=0.1 重算全表 retention 并物理 DELETE**，完全忽略 `metadata->>'decay_override'`——而 `IterationMemoryExtractor` 的 verdict×type 衰减矩阵（λ=0.003≈230 天半衰意图）和 `MemoryGovernanceService.calculate_retention_score` 均无生产调用方，`decay_override` 沦为死配置。」

### 4
答：会，而且差得多。论文作者用 LLaMA-2-7B-Chat 在 500 道 NQ 题上实测：不检索的精确匹配率（EM）是 23.6%，上下文全是噪声段落时只剩 8.0%。1 段正确资料混进 9 段噪声，也只有 22.2% 到 26.6%，跟不检索差不多。
出处：`llm-oriented-ir-denoising`，PDF 第 3、4 页
原文：「Pure noise contexts yield only 8.0% EM—far worse than no retrieval—demonstrating that noise actively impairs the model’s parametric memory.」

### 5
答：资料里没有。三篇沙箱调研（080、081、082）讲的是隔离、启动和运维，没提热迁移怎么做，也没有停顿时长的数字。
出处：无
原文：无

### 6
答：能，也有人测过。SandboxEscapeBench 让前沿模型在嵌套沙箱里做夺旗题（CTF），逃出 Docker 容器的成功率是 15% 到 35%，高低看容器怎么配。能利用的口子包括配置错误、权限给错、内核漏洞，以及运行时或编排层的弱点。
出处：`agent-harness-engineering-survey`，PDF 第 15 页
原文：「Sandbox- EscapeBench Marchand et al. (2026) evaluates frontier LLMs in a nested sandbox capture-the-flag setting and reports 15% to 35% escape success rates against Docker-based containers, depending on container configuration.」（`Sandbox- EscapeBench` 是转 Markdown 时的断行，PDF 上是 SandboxEscapeBench）

### 7
答：根子在 PostgreSQL 全文检索写死了 `english` 配置，连续汉字被当成一个词，不切分。PG 16.14 实测，拿「先给结论」去搜「用户偏好先给结论」匹配不上，整串一模一样才行，英文词不受影响。后果是中文的混合检索退化成纯向量检索；I-196 索引表标了已完成，正文写的却是只登记、没改代码。
出处：I-196
原文：「PG 默认解析器把连续的非 ASCII 字母序列当成一个 word token，`english` 词典对中文不做切分。」

### 8
答：在 MBPP 上很准：QualityFlow 让模型逐步模拟 Python 解释器（Imagined Execution），预测测试结果的精确率和召回率都在 98% 以上。运行时崩溃、资源耗尽、边界条件错误和性能退化，靠语言推演想象不出来，这几类还得真跑。综述的建议是平时用推演走快路，只把这几类交给真实执行。
出处：`code-as-agent-harness`，PDF 第 41 页（准确率）、第 47 页（何时要真跑）
原文：「QualityFlow [253] introduces a notable variant: Imagined Execution, in which an LLM simulates the Python interpreter step-by-step and predicts test outcomes without actually running the code, achieving 98%+ precision and recall on MBPP while avoiding label leakage from visible test cases.」

### 9
答：Langfuse 的摄取 Worker（Node.js）要先在内存里把整条 Trace 的事件合并完，再写 ClickHouse，单条超过 10,000 个 Span 就可能耗尽堆内存。Jaeger 逐个 Span 流式处理，所以更扛得住；但资料只说它鲁棒性更强，没说一定没事，也没给对照实测。调研建议把这类 Trace 截断或分段。
出处：精读 100（`100-agent-obser`），5.2 和 8.2 节
原文：「这是因为 Langfuse 试图将整个 Trace 的事件在内存中合并后再写入 ClickHouse。」

### 10
答：叫假性停滞（False Stagnation），不该就此叫停。4.1T 到 7.0T token 之间，底座直接评测掉了 0.65 分，同样微调后的得分（SFT AVG13）反而涨了 1.49 分。该看的是候选 checkpoint 做同一套轻量微调（Tiny-SFT）后的分，不过它也只是代理指标，不等于完整强化学习后的上限。
出处：精读 146（`146-no-second-run-pretraining-rsi`），第 5 节和 12.1 节
原文：「**假性停滞 (False Stagnation)**：在 4.1T 至 7.0T 标记区间，基模直接评测分微跌（-0.65 分），但相同微调后的下游得分（SFT AVG13）强劲增长（+1.49 分）。」

---

- **假设**：第 3、7 题按 negentropy 自己的记忆库和知识库理解。
- **数字核到哪一层**：第 2、6、8 题引的是综述转述，第 9、10 题引的是我们自己的调研和精读。它们背后的原始论文和 GitHub issue 没收进库，没法再往上核。
- **下一步**：想补第 1、5 题，我可以去找一手资料收进语料库，你点头再动。