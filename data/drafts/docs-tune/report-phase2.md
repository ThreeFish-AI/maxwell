# 文档调优第二段交活报告（`docs-tune-2`）

本轮基于 `origin/main`（`8e0b65d02770858291fbbf7cec3d779888dc9f82`）切出分支 `docs-tune-2`，完成 12 个提交（二级 9 份用户指南概念页调优 + 3 处批准的跨文档口径差），每篇或每处单独提交并推送，已开 PR #31 且 CI 全绿。

## 1. 12 个提交与核心改动

| 次序 | 提交号 | 文件 | 核心改动与取舍 |
|---:|---|---|---|
| 1 | `a2874b7` | `docs/concepts/user-guide/admin.md` | 把「不做」作为最后一行并入「三档权限」表，表前导语对齐 `chat-essentials.md`（前三档按点头程度分，最后一类根本不做，不新造「四档」说法）；「隔离设置管什么」补一句串起三层作用并改成有序列表；从 `## 浏览器` 拆出 `### 读到的内容和搜索词`；`## 密钥` 拆清 Bot 侧和你这边；顺手将「拦得住不住」改顺为「拦得住拦不住」。 |
| 2 | `429859b` | `docs/concepts/user-guide/skills-scheduling.md` | 「现有三条定时」表后大段拆成每周例行两条和巡检前置检查（含 97% 跳过规则）；「加一条」按步骤分清人说的三件事和 Bot 做的四步，代码块缩进到所属编号列表项下防 CommonMark 断表（`orca automations run <id>` 仍留在第 1 步代码块里并保留「建好之后手动跑一次」，避免拆碎原命令块）；「巡检在看什么」加短标签；「巡检表怎么读」前置空结果 `NO_REPLY` 规则。 |
| 3 | `d9b24f9` | `docs/concepts/user-guide/knowledge-management.md` | 标明三条命令对应第 3 到第 5 步，把暂存区/语料库区别和三种停下阈值（一成以上整页没转出、有页补不上、网页正文不到七成）拆成两条列表；三种检索来源的信任权重拆成三行表；「怎么知道成了」回扣 `intake.py add` 和 `kb.py show`。 |
| 4 | `44af871` | `docs/concepts/user-guide/skills-basics.md` | 导语原写「讲三件事」，实际每节有四条 bullet，改为「讲四件事」（你怎么说、它交什么、怎么知道成了、什么时候别用它）；开头补六个技能横向对照表（只复用各节已有事实）；把 `influence` 的「别用它」补成具体技能指向（`perception`、`contemplation`、`daily-brief`，与 `skills/influence/SKILL.md` 第 3 行一致）。 |
| 5 | `662b191` | `docs/concepts/user-guide/memory-basics.md` | 「说什么它会记」拆出「什么算」和「要你明说才改」两条，并单列 `### 只认你亲口说的` 突出防注入边界；「怎么改怎么忘」拆出 `### 删改记忆` 和 `### 改规矩前先留底`；末尾周日整理单列 `## 每周日整理`。 |
| 6 | `aeff704` | `docs/concepts/user-guide/reports-and-publishing.md` | 把仅两行的 `## 先说清给谁看` 并入导语；`translate.md` 链接移入表格「整篇翻译」行；引文核对单列 `### 引文核对` 并点明与上表关系；`## 哪些要先问` 前移到 `## 发布 Wiki` 之前，理顺先看授权边界再看五步流程。 |
| 7 | `33d9f63` | `docs/concepts/user-guide/papers-curation.md` | 导语点明每日简报与主动找论文各自的入口时机；把「简报出什么」七条规则拆成四项列表（频率和体量、分三档、时间窗口和去重、来源兜底）；「怎么知道成了」拆成简报和论文两条。 |
| 8 | `649f297` | `docs/concepts/user-guide/routine-presets.md` | 「通用的几条规矩」加五条短标签，清单条里举「比如告警清单」呼应紧随的依赖告警清单；五类常见活统一改为三项列表（怎么说、验收、容易踩的坑），并把依赖升级、代码质量、结构熵减里的分号串句坑点拆成子列表。 |
| 9 | `669ce45` | `docs/concepts/user-guide/faq.md` | 统一「先查后办」排查顺序；「搜不到刚收的资料」改成四步列表；「两条记忆说法打架」和「它没照你说过的做」前置判断口诀并拆分两种结果；「额度不够了」分清你怎么查和它会怎么做；「这一轮被判作废」保留原主语「不会替它圆场」。 |
| 10 | `7b052da` | `docs/concepts/user-guide/quickstart.md` | 对齐 Python 版本口径到 `README.md` 第 171 行（最低 3.12、`itertools.batched`、3.15 实测、macOS 自带 3.9 不够用）。 |
| 11 | `82c1884` | `docs/concepts/framework.md` | 对照 `/Users/cm.huang/.orca/bots/attention/SOUL.md` 第 87 行补全漏掉的两样：要改的仓库、诊股的台账和报告（留在 `~/.vibe-stock/`）。 |
| 12 | `f9ab47d` | `docs/assets/mermaid/README.md`、`docs/assets/mermaid/maxwell/maxwell--faculties.mmd` | 将旧锚点 `README.md#为什么要有它` 和 `.mmd` 第 1 行溯源注释改为 `#一核五翼`，未重跑 HTML/PNG 渲染。 |

统计：`git diff --stat origin/main..HEAD` 为 13 个文件改动，`160 insertions(+), 110 deletions(-)`。

## 2. 标题变动清单与全仓 `git grep` 核查

改名前先跑了 `git grep -n -E '(admin|skills-scheduling|knowledge-management|skills-basics|memory-basics|reports-and-publishing|papers-curation|routine-presets|faq)\.md#' -- ':!*secrets.*'`，返回空（无外部文档带 `#锚点` 链到这 9 份页面）。

本轮**没有重命名任何已有标题**，仅删并了 1 个两行小章、新增了 5 个子标题、调整了 1 个已有标题的位置：

| 文件 | 变动 | 原标题 / 新标题 | 全仓 `git grep` 核查 |
|---|---|---|---|
| `docs/concepts/user-guide/reports-and-publishing.md` | 并入导语（移除） | `## 先说清给谁看`（无替代标题） | `git grep -n '先说清给谁看' -- ':!*secrets.*'` 仅命中本文件第 11 行，0 处外部引用。 |
| `docs/concepts/user-guide/reports-and-publishing.md` | 新增 | `### 引文核对` | 新增，无历史引用。 |
| `docs/concepts/user-guide/reports-and-publishing.md` | 移动顺序 | `## 哪些要先问`（标题未改，移到 `## 发布 Wiki` 前） | 标题名未变。 |
| `docs/concepts/user-guide/admin.md` | 新增 | `### 读到的内容和搜索词` | 新增，无历史引用。 |
| `docs/concepts/user-guide/memory-basics.md` | 新增 | `### 只认你亲口说的`、`### 删改记忆`、`### 改规矩前先留底`、`## 每周日整理` | 新增，无历史引用。 |

其余文件标题全部保持原样。

## 3. 3 处跨文档口径差改前改后对照

1. **`docs/concepts/user-guide/quickstart.md` 第 16 行**（对齐 `README.md` 第 171 行）
   - 改前：`- **一批命令行工具**。Python 3.14 以上、`uv`、`git`、`pnpm`、Node、poppler 等，完整清单和版本以 README 为准。`
   - 改后：`- **一批命令行工具**。Python 最低 3.12（用到了 3.12 才有的 \`itertools.batched\`，作者只用 3.15 跑过，别的版本没试过，macOS 命令行工具自带的 3.9 不够用），还有 \`uv\`、\`git\`、\`pnpm\`、Node、poppler 等，完整清单和版本以 README 为准。`
2. **`docs/concepts/framework.md` 第 24 行**（对齐 `/Users/cm.huang/.orca/bots/attention/SOUL.md` 第 87 行）
   - 改前：`家目录之外只剩简报工具和转换环境（删了能重装）；视频成片单独放在 \`~/Documents/video/\`，要自己备份。`
   - 改后：`家目录之外只留四样：简报工具、转换环境（这两样删了能重装）、要改的仓库，以及诊股的台账和报告（留在 \`~/.vibe-stock/\`，不搬进家目录，也不进公开仓库）。视频成片单独放在 \`~/Documents/video/\`，要自己备份。`
3. **`docs/assets/mermaid/README.md` 第 197 行与 `docs/assets/mermaid/maxwell/maxwell--faculties.mmd` 第 1 行**（对照现行 `README.md:56:## 一核五翼`）
   - 索引表改前：`[README](../../../README.md#为什么要有它)`
   - 索引表改后：`[README](../../../README.md#一核五翼)`
   - `.mmd` 第 1 行改前：`%% source: README.md 为什么要有它、docs/concepts/framework.md 角色对照`
   - `.mmd` 第 1 行改后：`%% source: README.md 一核五翼、docs/concepts/framework.md 角色对照`

注：全仓 `git grep -n '为什么要有它' -- ':!*secrets.*'` 除这两处外，仅命中 `data/drafts/faculty-names/` 和 `data/loops/readme-home/` 的历史草稿/diff 记录，均不在改动范围内，未动。

## 4. 验证结果、PR 与 CI

- `python3 data/checks/readme/check.py 1 2 3 4 5 6`：全部通过（`1 链接和锚点：过；外链 10 个，没查`、`2 被引用的两处：过`、`3 技能表：过`、`4 数字有出处：过；uncited 没有条目`、`5 在跑的写了：过`、`6 写法：过`）。
- 相对链接与锚点检查（Python 脚本检查 12 个 Markdown 文件）：`Checked 239 relative links across 12 files`，全部存在（`OK: all relative links and anchors exist`）。
- 破折号检查（`grep -nE '——|—'` 扫 13 个改动文件）：`OK: 0 em-dashes across 13 files`。
- Markdown 单物理行硬折行检查（`markdown-source-layout-specifications.md` 的 POSIX awk）：11 个 `docs/concepts/` 文件 `0` 处命中；`docs/assets/mermaid/README.md` 仅命中原本就存在的第 4 行引用块折行（未改该行）。
- 公开扫描：每次推送前均跑过 `python3 /Users/cm.huang/.orca/bots/attention/skills/influence/scripts/public_check.py --git "$PWD" --base origin/main`；最终 12 个提交齐全后结果为 `扫了 17 份，没有命中`。PR 标题和正文也用同一个脚本扫过，结果为 `扫了 2 份，没有命中`。
- PR：[ThreeFish-AI/maxwell#31](https://github.com/ThreeFish-AI/maxwell/pull/31)，标题 `docs(Concepts): 调优二级 9 份用户指南概念页并修掉 3 处跨文档口径差`（面向 `main`，不加 `[CI]` 前缀）。
- CI：运行号 `52672066312`（https://github.com/ThreeFish-AI/maxwell/actions/runs/52672066312 ），状态 `completed` / `success`：
  - `公开扫描`：`success`（13s）
  - `改了哪块`：`success`（17s）
  - `全部通过`：`success`
  - `转换程序·测试 (${{ matrix.os }})`、`转换程序·打包`、`脚本`、`网站`、`转换程序·bandit 和 pip-audit`、`转换程序·ruff 和 mypy`：`skipped`（纯文档改动按预期跳过）。

## 5. 新发现但未改的口径差与存量问题

- `docs/concepts/user-guide/admin.md` 未列出 `SOUL.md` 第 96 行里的「Notion 你点名才碰」（按约定不擅添未批准内容）。
- `docs/concepts/user-guide/faq.md` 与 `skills-scheduling.md` 写巡检在周额度用到 97% 时自己跳过，未提 `SOUL.md` 第 61 行的「周额度可以用到 100%，不自己降档」（两者不冲突，但读者单看 FAQ 容易以为 97% 就全部停下）。
- `docs/assets/mermaid/README.md` 第 4 行引用块存在存量手动折行（第 3 到 4 行），本轮按范围限制只改了第 197 行。
- `docs/concepts/user-guide/skills-scheduling.md` 的「加一条」第 1 步把 `orca automations trigger-options` 和 `orca automations run <id>` 保留在同一个原代码块里，虽写明了「建好之后手动跑一次」，读者若逐条照抄可能会疑惑 `run <id>` 应该排在最后；留给评审判断是否拆成两段代码块。
- 没把握的一处：`docs/concepts/user-guide/reports-and-publishing.md` 删掉了 `## 先说清给谁看` 标题并把两行并入导语，内容完全没丢，但若后续评审更偏向保留小标题，可以单改回。
- 下一段待做：三级 9 份（`subsystems/`、`design/`、`operations/`）留待主人批准后单开 PR 推进。
