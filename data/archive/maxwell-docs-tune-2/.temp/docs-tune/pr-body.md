docs(Concepts): 调优二级 9 份用户指南概念页并修掉 3 处跨文档口径差

这是文档调优的第二段 PR（合进 `main`），共 12 个提交：逐篇调优二级的 9 份用户指南概念页，并修掉第一段（PR #30）查出的 3 处跨文档口径差。一篇或一处一个提交，严格守住事实、限定词、因果句、命令、数字和链接。

## 改了什么（12 个提交）

### A. 二级 9 份用户指南概念页

- `a2874b7` `docs/concepts/user-guide/admin.md`：把「不做」作为最后一行并入「三档权限」表，表前导语对齐 `chat-essentials.md`（前三档按点头程度分，最后一类根本不做）；「隔离设置管什么」补一句总述串起三层作用并改为有序列表；从 `## 浏览器` 拆出 `### 读到的内容和搜索词`；`## 密钥` 拆清 Bot 侧和你这边。
- `429859b` `docs/concepts/user-guide/skills-scheduling.md`：把表后大段拆成每周例行两条和巡检前置检查（含 97% 跳过规则）；「加一条」按步骤分清人说的三件事和 Bot 做的四步；代码块缩进对齐到所属编号列表项下；「巡检在看什么」加短标签；「巡检表怎么读」前置空结果 `NO_REPLY` 规则。
- `d9b24f9` `docs/concepts/user-guide/knowledge-management.md`：标明三条命令对应第 3 到第 5 步，把暂存区/语料库区别和停下阈值（一成、有页补不上、不到七成）拆成列表；三种检索来源的信任权重拆成表；「怎么知道成了」回扣 `intake.py add` 和 `kb.py show`。
- `44af871` `docs/concepts/user-guide/skills-basics.md`：导语的「讲三件事」按正文实际条目改为「讲四件事」（你怎么说、它交什么、怎么知道成了、什么时候别用它）；开头补六个技能横向对照表；把 `influence` 的「别用它」补成具体技能指向（`perception`、`contemplation`、`daily-brief`）。
- `662b191` `docs/concepts/user-guide/memory-basics.md`：「说什么它会记」拆清什么算纠正、哪些要明说才改，单列 `### 只认你亲口说的` 突出防注入边界；「怎么改怎么忘」拆出 `### 删改记忆` 和 `### 改规矩前先留底`；末尾周日整理单列 `## 每周日整理`。
- `aeff704` `docs/concepts/user-guide/reports-and-publishing.md`：把仅两行的 `## 先说清给谁看` 并入导语（全仓 `git grep` 确认 0 处外部锚点引用）；`translate.md` 链接放进表格对应行；引文核对单列 `### 引文核对` 点明与上表关系；`## 哪些要先问` 前移到 `## 发布 Wiki` 之前，理顺先定授权边界再看五步流程。
- `33d9f63` `docs/concepts/user-guide/papers-curation.md`：导语点明每日简报与主动找论文各自时机；把「简报出什么」七条规则拆成四项列表（频率和体量、分三档、时间窗口和去重、来源兜底）；「怎么知道成了」拆成简报和论文两条。
- `649f297` `docs/concepts/user-guide/routine-presets.md`：「通用的几条规矩」加短标签；五类常见活统一改为三项列表结构（怎么说、验收、容易踩的坑），并把依赖升级、代码质量、结构熵减里的分号串句坑点拆成子列表。
- `669ce45` `docs/concepts/user-guide/faq.md`：统一「先查后办」的排查顺序；「搜不到刚收的资料」改成四步列表；「两条记忆说法打架」和「它没照你说过的做」前置判断口诀并拆分两种结果；「额度不够了」分清你怎么查和它会怎么做。

### B. 3 处跨文档口径差

- `7b052da` `docs/concepts/user-guide/quickstart.md`：第 16 行由「Python 3.14 以上」对齐 `README.md` 第 171 行，改为「Python 最低 3.12（用到了 3.12 才有的 `itertools.batched`，作者只用 3.15 跑过，别的版本没试过，macOS 命令行工具自带的 3.9 不够用）」。
- `82c1884` `docs/concepts/framework.md`：第 24 行对照 `SOUL.md` 第 87 行补全漏掉的两样，改为「家目录之外只留四样：简报工具、转换环境（这两样删了能重装）、要改的仓库，以及诊股的台账和报告（留在 `~/.vibe-stock/`，不搬进家目录，也不进公开仓库）。视频成片单独放在 `~/Documents/video/`，要自己备份。」
- `f9ab47d` `docs/assets/mermaid/README.md` 与 `docs/assets/mermaid/maxwell/maxwell--faculties.mmd`：把旧锚点 `README.md#为什么要有它` 和 `.mmd` 第 1 行溯源注释改为现行标题 `#一核五翼`。未重跑 HTML/PNG 渲染。

## 验证

- `python3 data/checks/readme/check.py 1 2 3 4 5 6`：全部通过（6/6）。
- 相对链接与锚点检查：12 个 Markdown 文件共 239 个相对链接与锚点全部存在。
- 破折号检查（`——`、`—`）：13 个改动文件 0 处。
- Markdown 单物理行硬折行检查：11 个 `docs/concepts/` 文件 0 处命中；`docs/assets/mermaid/README.md` 仅命中原本就存在的第 4 行（未改该行）。
- `public_check.py --git "$PWD" --base origin/main`：扫了 17 份，没有命中。
- `git diff --stat origin/main..HEAD`：13 个文件改动，160 insertions(+), 110 deletions(-)。
- 未改 front-matter、配图标记、代码、配置、HTML/PNG 产物和 `docs/.agents/issue.md`。

## 发现但未改的口径差与存量问题

- `docs/concepts/user-guide/admin.md` 未列出 `SOUL.md` 第 96 行里的「Notion 你点名才碰」（按约定不擅添未批准内容）。
- `docs/concepts/user-guide/faq.md` 与 `skills-scheduling.md` 写巡检在周额度用到 97% 时跳过，未提 `SOUL.md` 第 61 行的「周额度可以用到 100%，不自己降档」（两者不冲突，但读者单看 FAQ 容易以为 97% 就全停）。
- `docs/assets/mermaid/README.md` 第 4 行引用块内存在存量手动折行（第 3–4 行），本轮按范围限制未改动。
- 三级 9 份（`subsystems/`、`design/`、`operations/`）留待下一段 PR 处理。
