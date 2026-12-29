# 五个角色改名的验收脚本：交付报告

用法（在被验仓库里跑）：`python3 -B <家目录>/data/checks/faculty-names/check.py <家目录>/data/drafts/faculty-names/names.json`。立契约时 `names.json` 也该进 `--protect`。

| 被测 | 结果 |
|---|---|
| `4cd907d09` | 13 条全红，退出 1（附一） |
| 临时克隆照 `names.json` 拼的改好版 | 13 条全过，退出 0（附二） |
| 同一份换排版（列换序、多一列、加粗、图腾贴名字、`.mmd` 不加引号） | 13 条全过 |
| 图源换成 workflow 型 | 第 5、7 条过；对抗目标画进框里会红 |
| 逐条弄坏 46 处，13 条每条至少 1 处 | 46 处全红（断点里写的 47 是数错了） |
| 中断和出错 | SIGINT 退 130、SIGTERM 退 143，无残留；脚本出错退 2 |

1 到 6、9、10 红在要改的事上，7 红在新图还没有，8、11、12、13 红在「没有改动」。单次全量 7 到 12 秒。做这件事约 30 分钟（不含暂停），超了限时。

没把握的：

- 在做的那个 worker 到 19:20 还没有提交，没拿他的 HEAD 试过。
- 改好版的两张图是现成 HTML、PNG 改名，图源是手写的最小结构，真 archify 产物没试过。
- 第 3 条按整行比：在原有规矩那行中间插字会判丢。
- 没查架构图上本我、护道人、听潮亭的标注，也没查方案里「先不动」「动手前先定」「封存前问你」。任务单没点这几样，评审时要看。
- 基线 `maxwell--framework-light.png` 已有 1210 KiB，上限 1280，重出可能超。
- 脚本 462 行，超过 300。

拼装和弄坏用的脚本在 `data/drafts/faculty-names/resume-tools/`。

## 附一：`4cd907d09` 上的原样输出

```text
1 旧叫法清零：没过：.claude/agents/scout.md:3 有「调研员」，该没有；apps/wiki/content.fixture/entries/d0c00000-0000-4000-8000-000000000003.json:6 有「工位」，该没有；data/plan/replace-negentropy-附件.md:55 有「沉思」，该没有；docs/assets/architecture/maxwell/maxwell--framework.html:7624 有「工位」，该没有；docs/assets/architecture/maxwell/maxwell--framework.html:7716 有「研究员」，该没有；docs/assets/architecture/maxwell/maxwell--framework.html:7716 有「工位」，该没有；docs/assets/architecture/maxwell/maxwell--framework.html:7717 有「研究员」，该没有；docs/assets/architecture/maxwell/maxwell--framework.html:7717 有「工位」，该没有；docs/assets/architecture/maxwell/maxwell--framework.html:7720 有「研究员」，该没有；docs/assets/architecture/maxwell/maxwell--framework.html:7724 有「馆员」，该没有；docs/assets/architecture/maxwell/maxwell--framework.html:7724 有「工位」，该没有；docs/assets/architecture/maxwell/maxwell--framework.html:7725 有「馆员」，该没有；还剩 58 处
2 名字和技能配对：没过：README.md 「慧眼」配 perception 的行有 0 行，该正好 1 行；README.md 「本心」配 internalization 的行有 0 行，该正好 1 行；README.md 「元神」配 contemplation 的行有 0 行，该正好 1 行；README.md 「妙手」配 action 的行有 0 行，该正好 1 行；README.md 「喉舌」配 influence 的行有 0 行，该正好 1 行；SOUL.md 「慧眼」配 perception 的行有 0 行，该正好 1 行；SOUL.md 「本心」配 internalization 的行有 0 行，该正好 1 行；SOUL.md 「元神」配 contemplation 的行有 0 行，该正好 1 行；SOUL.md 「妙手」配 action 的行有 0 行，该正好 1 行；SOUL.md 「喉舌」配 influence 的行有 0 行，该正好 1 行；docs/concepts/framework.md 「慧眼」配 perception 的行有 0 行，该正好 1 行；docs/concepts/framework.md 「本心」配 internalization 的行有 0 行，该正好 1 行；还剩 18 处
3 技能正文：没过：skills/perception/SKILL.md 一级标题是「# 感知」，该有 👁️ 和「慧眼 · 感知」；skills/perception/SKILL.md 开头几行没有「信息过载」；skills/perception/SKILL.md 开头几行没有「广域扫描、噪音过滤、多源交叉验证」；skills/internalization/SKILL.md 一级标题是「# 内化」，该有 💎 和「本心 · 内化」；skills/internalization/SKILL.md 开头几行没有「遗忘」；skills/internalization/SKILL.md 开头几行没有「知识结构化、长期记忆管理、一致性维护」；skills/contemplation/SKILL.md 一级标题是「# 沉思」，该有 🧠 和「元神 · 坐照」；skills/contemplation/SKILL.md 开头几行没有「肤浅」；skills/contemplation/SKILL.md 开头几行没有「二阶思维、策略规划、错误根因分析」；skills/action/SKILL.md 一级标题是「# 行动」，该有 ✋ 和「妙手 · 知行」；skills/action/SKILL.md 开头几行没有「虚谈」；skills/action/SKILL.md 开头几行没有「精准执行、代码生成、安全变更」；还剩 4 处
4 五种熵增：没过：README.md 没有「信息过载」的原话，该一字不差；README.md 没有「金鱼记忆」的原话，该一字不差；README.md 没有「浅尝辄止」的原话，该一字不差；README.md 没有「纸上谈兵」的原话，该一字不差；README.md 没有「晦涩难懂」的原话，该一字不差
5 一核五翼图：没过：缺 docs/assets/mermaid/maxwell/maxwell--faculties.mmd；缺 docs/diagrams/maxwell--faculties/maxwell--faculties.json；缺 docs/assets/architecture/maxwell/maxwell--faculties.html；缺 docs/assets/architecture/maxwell/maxwell--faculties-dark.png；缺 docs/assets/architecture/maxwell/maxwell--faculties-light.png；缺 docs/assets/architecture/maxwell/maxwell--faculties.finalize-summary.json；docs/diagrams/maxwell--faculties/maxwell--faculties.json 还没有，该是带 components 的图源；README.md 没有嵌 maxwell--faculties 的图；docs/concepts/framework.md 没有嵌 maxwell--faculties 的图
6 整体架构图：没过：maxwell--framework.json 里该有一个节点把「慧眼」配给 perception；maxwell--framework.json 里该有一个节点把「本心」配给 internalization；maxwell--framework.json 里该有一个节点把「元神」配给 contemplation；maxwell--framework.json 里该有一个节点把「妙手」配给 action；maxwell--framework.json 里该有一个节点把「喉舌」配给 influence；maxwell--framework.mmd 里该有一个节点把「慧眼」配给 perception；maxwell--framework.mmd 里该有一个节点把「本心」配给 internalization；maxwell--framework.mmd 里该有一个节点把「元神」配给 contemplation；maxwell--framework.mmd 里该有一个节点把「妙手」配给 action；maxwell--framework.mmd 里该有一个节点把「喉舌」配给 influence；maxwell--framework.json 会话那个框写的是「认不出」，该写着「化身」；maxwell--framework.mmd 会话那个 subgraph 该写着「化身」；还剩 5 处
7 两张图都能信：没过：docs/assets/architecture/maxwell/maxwell--faculties.finalize-summary.json 还没有，该是回执 JSON；缺 docs/assets/architecture/maxwell/maxwell--faculties-dark.png；缺 docs/assets/architecture/maxwell/maxwell--faculties-light.png
8 链接和锚点：没过：跟基线比没有改动，没得查
9 叫名字也能走对：没过：没有新加带「慧眼」、want 是 perception 的句子；没有新加带「本心」、want 是 internalization 的句子；没有新加带「元神」、want 是 contemplation 的句子；没有新加带「妙手」、want 是 action 的句子；没有新加带「喉舌」、want 是 influence 的句子；没有新加提到这类词、want 是 none 的句子；「我收过的资料里，Harness Engi」新结果里跑了 0 次，该至少 1 次；「查一下 Anthropic 官方对 pr」新结果里跑了 0 次，该至少 1 次；「最近一个月讲 LLM agent 记忆的」新结果里跑了 0 次，该至少 1 次；「把 https://www.anthro」新结果里跑了 0 次，该至少 1 次；「记住：以后给我的表格最多 5 列。」新结果里跑了 0 次，该至少 1 次；「精读一下这篇论文：https://arx」新结果里跑了 0 次，该至少 1 次；还剩 15 处
10 旧仓那件已定：没过：data/plan/replace-negentropy.md:7 还写着「等你发话」；data/plan/replace-negentropy.md:23 还写着「等你发话」；data/plan/replace-negentropy.md 该写明旧仓是 12-29 定的、不动；附件第 4 条开头是「感知：先查语料库再查外网」，该是「慧眼」开头；附件第 5 条开头是「内化：写完读得回来才算，」，该是「本心」开头；附件第 6 条开头是「沉思：规格一次问齐，先翻」，该是「元神」开头；附件第 7 条开头是「行动：验收命令从基线分支」，该是「妙手」开头；附件第 8 条开头是「影响：先定读者再选形式，」，该是「喉舌」开头
11 写法：没过：跟基线比没有改动，没得查
12 只动该动的：没过：跟基线比没有改动，没得查
13 能公开：没过：跟基线比没有改过的文字文件，没得扫
```

## 附二：拼好那份上的原样输出

```text
1 旧叫法清零：过
2 名字和技能配对：过
3 技能正文：过
4 五种熵增：过
5 一核五翼图：过
6 整体架构图：过
7 两张图都能信：过
8 链接和锚点：过
9 叫名字也能走对：过
10 旧仓那件已定：过
11 写法：过
12 只动该动的：过
13 能公开：过
```
