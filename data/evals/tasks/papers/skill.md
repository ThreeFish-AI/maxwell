**只看一篇就看第 1 篇。** 三篇合起来的意思是：Agent 记忆能省重复探索，但成绩不稳，同一配置重跑可能差几十分。改记忆之前，先量清分数自己会波动多少。

### 1. [DejaVuBench](https://arxiv.org/abs/2612.10884)：记笔记过半能涨分，但第一次记错就可能一直错
NVIDIA 和 EPFL，2026-12-07

- **做法**：让 7 个模型连续做一长串同类任务（三套题，447、1,000、500 道），比较不带记忆、保留完整对话、自己写 Markdown 笔记、用 Mem0 四种情况，各跑 3 次。
- **关键数字**：
  - 带记忆时，同一配置 3 次成绩的标准差最高 41 分，不带时最多 5 分。
  - 写笔记的 21 组（7 个模型 × 3 套题）里，13 组平均分高过不带记忆，8 组更低（我按表 2 数的）。
  - 涨得最多的是 DeepSeek-V4.1-Flash 做 PolicyDesk，从 48.1 到 86.0；跌得最多的是 GPT-6.1-Sol 做 APIArch，从 72.2 到 32.4。
  - 有一类算总费用的题，第一题选的算法写进笔记后一直照抄，3 次的正确率是 0%、98%、100%。
- **没证明**：
  - 作者建议先验证旧经验再用，但没做实验证明这样有效。
  - PolicyDesk 和 APIArch 是合成题，代码和题目还没公开。
  - 只找到一个[第三方小实验](https://github.com/atr-one/dejavubench-replication)（一个模型、200 条记录、跑 3 次）：写笔记平均多做对 13 条，但标准差从 0.9 条升到 11.4 条，花费是 7.9 倍。
- **跟你有关**：论文也测了原生的 Claude Code 和 Codex。两个都很稳（标准差 0.4 到 1.7 分），但 6 组里只有 1 组高过不带记忆的对照，Claude Code 做 PolicyDesk 是 41.9 对 61.6。我没在论文里找到它们的记忆怎么设的，所以差距不能直接算在记忆头上。

### 2. [Where Self-Evolving Memory Systems Lose Their Gains](https://arxiv.org/abs/2611.39847)：让 LLM 自己改记忆系统，涨的分多半分不清真假
中科院自动化所等，2026-11-29

- **做法**：拿 4 种让 LLM 自己改记忆系统的方法（EvolveMem、ARC、MemPro、GEPA）跑三套对话记忆题。没改过的版本也重复测，量出分数自己会波动多少，再逐题统计每次改动修好了哪些、弄坏了哪些。
- **关键数字**：
  - 在 LoCoMo 上，被采纳的改动有 50% 到 96% 没超过重测波动（两倍标准差）。
  - 改到瓶颈环节的，28 次里 17 次涨分；没改到的，42 次里只有 1 次（EvolveMem 和 ARC 合计）。
  - 18 组里有 16 组，后期改动弄坏的题不比修好的少。
- **没证明**：
  - 作者的修法是每版测两次、补修一轮新弄坏的题、成对比较后才采纳。它只证明更稳，没证明更高：留出题涨分的标准差从 2.00 降到 0.29，但涨幅是 3.50，原版 MemPro 是 3.79。
  - 修法只在 MemPro 上试过；题目都是对话问答，没有写代码这类任务。
  - 代码和逐题记录只说会公开。
- **跟你有关**：negentropy 的 Skill 自动升级（默认关着）也是[每个版本只测一次](https://github.com/ThreeFish-AI/negentropy/blob/318a3f4a60dcd56dbdd561acb756d8f7f44018cc/apps/negentropy/src/negentropy/engine/evolution/handlers/skill.py#L732)，[均分涨 2.0 就放进下一关](https://github.com/ThreeFish-AI/negentropy/blob/318a3f4a60dcd56dbdd561acb756d8f7f44018cc/apps/negentropy/src/negentropy/engine/evolution/decision.py#L274)。只有 5 道题时，一道题多拿 10 分就够。打开之前，先把同一版本测两遍，看分数自己差多少。

### 3. [Remembering What Still Holds](https://arxiv.org/abs/2612.30884)：真上线的客服记忆，过时信息用得少了
腾讯，2026-12-18，代码在 [memhub](https://github.com/shibing624/memhub)

- **做法**：写入时先判断新信息跟旧记录是补充、取代、冲突还是重复。被取代的记录不删，转成历史并指向新记录，所以客户报旧账号也能找到现在的账号。读取时另附最多 5 段带日期的原话。
- **关键数字**：
  - 线上 A/B 两周，每组抽 200 个回访账号：把过时信息当现状的回复从 11.4% 降到 2.3%，要客户重复说的从 14.8% 降到 6.1%，满意的从 64.2% 升到 72.8%。
  - 读记忆中位 38 ms，P95 92 ms。
- **没证明**：
  - 不能说是「写入时先判断」的功劳：A/B 换的是整套系统。离线只换写入方式，540 题里答完整的是 510 对 506，差异不显著（p=0.125）。
  - 判断本身会出错：39 条该新旧都留的，只留住 24 条。
  - 线上结果没给置信区间，只测了一个中文广告客服，由一位专家评。
- **跟你有关**：negentropy 的同名事实是[原地覆盖](https://github.com/ThreeFish-AI/negentropy/blob/318a3f4a60dcd56dbdd561acb756d8f7f44018cc/apps/negentropy/src/negentropy/engine/adapters/postgres/fact_service.py#L129)，旧值只留在冲突记录里，拿旧名字查不到新的。

### 没选的
- [MemoraX W1](https://arxiv.org/abs/2612.37536)：候选里 Hugging Face 点赞最多（215），但是厂商报告，选型用的是自家没公开的题。
- [Rashomon Recall](https://arxiv.org/abs/2612.34986)：同一套记忆在 LongMemEval 上输 11.1 分，在 6 个人的真实聊天上赢 17.4 分；系统和考题出自同一位作者。
- [MemAP](https://arxiv.org/abs/2612.38570)：把经验写成程序执行，比放进上下文强（57.9% 对 29.1%），但只测了网页操作。

### 假设和缺口
- 近 30 天按首次提交日 2026-11-26 到 12-26 算。你没说偏好，我按「会不会改变你对 negentropy 和日常工具的决定」来挑。
- 16 组关键词搜到 406 篇，筛出 85 篇对题的，83 篇在时间内；摘要都过了一遍，正文读了 7 篇。关键词没覆盖到的会漏。
- 论文里的数字都是作者自己报的，我没重跑。
- `papers.py` 显示的其实是最新版日期，不是它说明里写的首次提交日。这次日期另用 arXiv 接口核过，脚本没改。

### 顺带发现 negentropy 的一个缺陷
偏好、规则、资料三类事实，值改过一次之后，刚写入的那一行会把自己标成「已被取代」。从此它不进 Agent 的上下文，也不参与主动召回，只有搜索还能查到。

原因是冲突检测造的「旧事实」[用了新行的 id](https://github.com/ThreeFish-AI/negentropy/blob/318a3f4a60dcd56dbdd561acb756d8f7f44018cc/apps/negentropy/src/negentropy/engine/adapters/postgres/fact_service.py#L584)，随后[按这个 id 去标旧记录](https://github.com/ThreeFish-AI/negentropy/blob/318a3f4a60dcd56dbdd561acb756d8f7f44018cc/apps/negentropy/src/negentropy/engine/governance/conflict_resolver.py#L164)。我用假的数据库会话跑了真实的冲突处理代码，三类都复现。后果是读代码得出的；没连真库，已经影响多少行不知道。

**下一步建议先修这个缺陷**：你点头我就派 worker，先补一个会失败的测试，再改，最后开 PR。另外第 1、2 篇值得收进语料库，要收说一声。