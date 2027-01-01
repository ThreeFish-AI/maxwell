# 第一段交付报告：docs-tune（PR #30）

PR：https://github.com/ThreeFish-AI/maxwell/pull/30
分支：`docs-tune`（从 `origin/main` 的 `a795139` 切出）
排名与诊断单：`/Users/cm.huang/orca/workspaces/maxwell/docs-tune/.temp/docs-tune/rank.md`

## 1. 提交清单（一篇一个提交）

| 次序 | 提交号 | 文档 | 改动说明 |
|---:|---|---|---|
| 1 | `48e8009` | `README.md` | 拆分首屏与搬迁长句，把导航、定时产出和安装要点改成易扫读结构 |
| 2 | `3f29c3c` | `docs/concepts/readme.md` | 前置规矩权威来源，理顺说明总览的分组标题和同构条目 |
| 3 | `7ad9f72` | `docs/concepts/framework.md` | 拆开首屏和表格密段，收拢重复的技能链入与前身说明 |
| 4 | `3da3dd8` | `docs/concepts/user-guide/overview.md` | 精简开篇重复定义，把六个技能表提前并拆清下一步 |
| 5 | `5afcba8` | `docs/concepts/user-guide/quickstart.md` | 标清第 5 步对应的 README 步骤号，理顺自检与验收顺序 |
| 6 | `44cf829` | `docs/concepts/user-guide/chat-essentials.md` | 分清提需求与回应节奏，补表格引导并拆出纠正小节 |

总体 `git diff --stat origin/main..HEAD`：6 files changed, 110 insertions(+), 97 deletions(-)。

## 2. 24 份文档排名与诊断摘要

完整排名表与每篇三个主要问题已落盘 `/Users/cm.huang/orca/workspaces/maxwell/docs-tune/.temp/docs-tune/rank.md`。本次按原分组做第一段（一级 6 份，入口与必经页）；二、三级共 18 份待本 PR 合进 `main` 后再按段推进。

| 级别 | 次序 | 文档路径 | 链入 | 正文字数 | 一句话理由 |
|---|---|---|---:|---:|---|
| 一级 | 1 | `README.md` | 10 | 5,306→5,217 | 仓库第一入口，字数已过 4,800 预警线，读者首屏要啃的东西太多 |
| 一级 | 2 | `docs/concepts/readme.md` | 3 | 738→760 | 线上说明站第一入口，决定三类读者先点哪一页 |
| 一级 | 3 | `docs/concepts/framework.md` | 11 | 1,983→1,921 | 链入最多、概念最密的核心架构页（`#角色对照` 为被链锚点） |
| 一级 | 4 | `docs/concepts/user-guide/overview.md` | 2 | 890→895 | 使用指南第 1 页，新读者判断是否照搬 Maxwell 的入口 |
| 一级 | 5 | `docs/concepts/user-guide/quickstart.md` | 6 | 715→727 | 照搬安装必经页，也是首次对话验收的唯一操作指引 |
| 一级 | 6 | `docs/concepts/user-guide/chat-essentials.md` | 5 | 846→898 | 说明总览给已在用的人排首位的日常配合页 |
| 二级 | 7 | `docs/concepts/user-guide/admin.md` | 10 | 891 | 权限与隔离边界页，链入并列第 2 |
| 二级 | 8 | `docs/concepts/user-guide/skills-scheduling.md` | 6 | 1,015 | 定时与巡检高频页，含建定时命令与前置检查坑点 |
| 二级 | 9 | `docs/concepts/user-guide/knowledge-management.md` | 4 | 904 | 收资料、问资料、精读的主流程页 |
| 二级 | 10 | `docs/concepts/user-guide/skills-basics.md` | 3 | 924 | 六个技能速查，帮读者找对说法和边界 |
| 二级 | 11 | `docs/concepts/user-guide/memory-basics.md` | 3 | 647 | 记忆日常读写与遗忘命令页 |
| 二级 | 12 | `docs/concepts/user-guide/reports-and-publishing.md` | 3 | 771 | 成品工具选择与公开前把关页 |
| 二级 | 13 | `docs/concepts/user-guide/papers-curation.md` | 2 | 644 | 每日简报与找论文的操作页 |
| 二级 | 14 | `docs/concepts/user-guide/routine-presets.md` | 2 | 974 | 五类常见代码与文档活的验收和坑点 |
| 二级 | 15 | `docs/concepts/user-guide/faq.md` | 1 | 844 | 按症状查的排障页，链入最少 |
| 三级 | 16 | `docs/concepts/subsystems/039-the-routine-system.md` | 10 | 948 | 长任务先红后绿契约，链入并列第 2 |
| 三级 | 17 | `docs/concepts/subsystems/035-the-knowledge-base.md` | 6 | 955 | 知识库全链路与引用核对设计 |
| 三级 | 18 | `docs/concepts/subsystems/040-routine-multi-agent-faculty.md` | 5 | 1,119 | 主会话、worker 和评审分工，三级中最长 |
| 三级 | 19 | `docs/concepts/design/qa-delivery-pipeline.md` | 5 | 803 | 公开扫描与沙箱把关设计 |
| 三级 | 20 | `docs/concepts/subsystems/025-the-memory-system.md` | 4 | 942 | 记忆四层存放、七条准入与周整理设计 |
| 三级 | 21 | `docs/concepts/design/skills.md` | 4 | 647 | 技能结构、触发与对照评测设计 |
| 三级 | 22 | `docs/concepts/operations/development.md` | 4 | 1,138 | 改 Maxwell 自己、测试和同步流程，维护核心页 |
| 三级 | 23 | `docs/concepts/design/self-evolving-agents.md` | 3 | 849 | 纠正转规矩与踩坑回流设计 |
| 三级 | 24 | `docs/concepts/operations/maintenance.md` | 3 | 1,059 | 自检、留底、花费与换电脑恢复页 |

说明：24 份文档基线里破折号和硬折行均为 0，问题集中在长句密段、叙事先后顺序、同构收尾、跨节重复和少数跨文档口径差；每篇最主要的三个问题见 `rank.md`。

## 3. 一级 6 篇具体改动与改前改后

### `README.md`（`48e8009`）

问题类型：首屏核心定位后置、分号长句与大段堆积、表格单元格和安装长步骤扫读成本高。严格保留 `## 收录的原文` 整节、`## 搬到你的 Bot 上` 标题、`<picture>` 标记和 `claims.json` 全部数字匹配句。

- 首屏导航：
  - 改前：`接着看哪一页：想细看，从[说明总览](docs/concepts/readme.md)进……；想装一个，先看[快速上手](…)……；想知道它靠什么不胡说、不乱来，看[靠程序把关的几样](#靠程序把关的几样)。`
  - 改后：拆成引导句加三条列表，三种读者各自一眼找到入口。
- 三条定时产出：
  - 改前：把每日简报、每周例行、巡检账本三条用分号塞成一段。
  - 改后：拆成引导句加三条列表，`2026-12-29 为止`、`出了 3 期`、`仓库里存着 2 期`、`出了 2 份周报`、`到 12-29 一共 26 条` 等匹配串逐字保留。
- 安装第 3、4、5 步与第 11、12 步：把多层分号与冒号嵌套拆成短句，去除重复语尾；第 2 步把「假地址模式（fake-ip）」收紧为「fake-ip」，其余版本数字匹配串全保留。

### `docs/concepts/readme.md`（`3f29c3c`）

问题类型：权威来源后置到文末、分组标题信息量偏弱、入门五条同构尾巴（「想…时看 / 要…时看 / 开始…时看」）。

- 开篇：
  - 改前：文末单设 `## 规矩以哪份为准` 才说明 `SOUL.md` 和 `SKILL.md` 优先。
  - 改后：直接并进开篇第二句，读者进门就知道以谁为准。
- 入门列表：
  - 改前：`- [整体架构](framework.md)：……。想看全貌时看。`（连续 5 条同构收尾）。
  - 改后：`- [整体架构](framework.md)：本体和会话怎么分、五条原理、一核五翼角色对照和一件活的流程。`（去掉凑数尾巴，信息前置）。

### `docs/concepts/framework.md`（`7ad9f72`）

问题类型：首屏与表格密段、技能链入规则与前身对照跨节重复、流程例外与步数说明贴合不紧。三个被链锚点（`#角色对照`、`#从一核五翼到现在`、`#三条常用流水线`）和两张配图原样保留。

- 开篇：
  - 改前：一段塞入定位、本体/化身、家目录加载、worker 链接、评审角色卡、收工写回、目标读者 7 层信息。
  - 改后：拆成两段：第一段讲定位、核心模型和读者；第二段讲加载与写回。
- 流程第 2 步：
  - 改前：`主会话派活，任务说明里写清主技能；开在别处的，先把六个技能链进它的工作区，加载不了才按说明里的文件路径读。`（与原理 2 完全重复）。
  - 改后：`主会话派活，任务说明里写清主技能（开在别处的工作区照原理 2 链入技能）。`

### `docs/concepts/user-guide/overview.md`（`3da3dd8`）

问题类型：开篇与「它是什么」重复、技能表前压了两段说明、末尾「接下来：」藏在验收段后。

- `## 六个技能`：
  - 改前：表格前放了「技能是公用的」和「名字沿用前身的一核五翼……」两段。
  - 改后：表前只留一句说明公用和派活方式，把一核五翼命名说明和角色对照链接放到表下，读者更快扫到速查表。
- 文末导航：
  - 改前：`接下来：想装一个，看 [快速上手](quickstart.md)；已经装好，看 [怎么跟它配合](chat-essentials.md)。`
  - 改后：拆成「下一步：」加两条列表。

### `docs/concepts/user-guide/quickstart.md`（`5afcba8`）

问题类型：本页第 5 步和 README 第 5 步号易混、自检清单和验收判定断句不够利落。

- 步骤号歧义：
  - 改前：`其中第 5 步最容易被跳过：没有词表，公开前的扫描会停下来、不放行……`
  - 改后：`上面第 5 步（README 的第 6、7 步）最容易被跳过：没有词表，公开前扫描会停下来、不放行……`
- 验收判定：
  - 改前：`脚本测试不花钱。自检里没有「要看」、脚本测试全过、第一次对话走对了技能，就可以开始用了。`
  - 改后：`三条同时满足就可以开始用了：自检没有「要看」、脚本测试全过、第一次对话走对了技能。`

### `docs/concepts/user-guide/chat-essentials.md`（`44cf829`）

问题类型：提需求与回应节奏混排、权限表缺引导句、「活跑到哪了」一段五意。

- `## 怎么提需求`：
  - 改前：四段交替写「你要说清什么」「它会先给方案」「它怎么回」「例句」。
  - 改后：收拢成两块：第一块给三要素和例句；第二块写回应节奏（方案先行、结论带证据、定与提分离、收尾）。
- `## 活跑到哪了，怎么插话`：
  - 改前：末尾把「做得不对怎么纠正」接在同一节里；`（开头是 要你定、我、等、清掉了 之一，我 指 Maxwell）` 略绕。
  - 改后：拆出 `## 做错了怎么纠正它` 小节；括注改为 `开头是 要你定、我（指 Maxwell）、等、清掉了 之一`。

## 4. 验证与检查结果

- 本地 `python3 data/checks/readme/check.py 1 2 3 4 5 6`：全部通过（链接和锚点、被引用的两处、技能表、数字有出处、在跑的写了、写法）。
- 本地硬折行检测（6 份）：通过（0 处）。
- 本地相对路径链接与破折号检测（6 份）：0 断链，0 破折号。
- `public_check.py --git "$PWD" --base origin/main`：扫了 10 份，没有命中。
- `public_check.py` 扫 PR 标题和正文文件：扫了 3 份，没有命中。
- GitHub CI（PR #30，run `52667804377`）：全部通过（`公开扫描` 12s、`改了哪块` 10s、`全部通过` 3s，其余 6 项因只改文档按预期跳过，0 失败 0 取消）。

## 5. 没把握的地方与范围外发现

### 改了措辞的标题（均确认无 `#` 锚点链入）

- `docs/concepts/readme.md`：`按你是谁看`→`按你的目的挑第一页`、`整体和入门`→`整体架构与入门`、`用它做事`→`日常使用`、`它是怎么设计的`→`机制与设计取舍`、`维护它`→`开发与日常维护`（原 `规矩以哪份为准` 一节并入开篇）。
- `docs/concepts/user-guide/quickstart.md`：`装的步骤在 README`→`安装步骤（命令在 README）`。
- `docs/concepts/user-guide/chat-essentials.md`：新增 `## 做错了怎么纠正它`（承接原上一节末尾的纠正说明）。

### 挪了位置的内容

- `README.md`：首屏「它把散的信息变成……」前移到第一句；三条定时产出拆为列表。
- `docs/concepts/readme.md`：「规矩以哪份为准」内容前移到开篇第二句。
- `docs/concepts/user-guide/overview.md`：「名字沿用前身的一核五翼……」从技能表上方挪到技能表下方。
- `docs/concepts/user-guide/chat-essentials.md`：例句从「怎么提需求」文末前移至第一块末尾；纠正说明拆为独立小节。

### 克制改动与待确认点

- `README.md` 正文仍有 5,217 字（低于 6,000 硬上限，高于 4,800 预警线）。原因是受 `claims.json` 正则匹配和大量事实边界约束，继续硬压容易伤事实或破匹配；若后续想压回 4,800 以下，建议单开议题评估是否将安装 12 步拆成独立安装文档并同步更新 `claims.json`。
- `docs/concepts/user-guide/quickstart.md` 第 16 行写「Python 3.14 以上」，但 `README.md` 第 157 行写脚本最低依赖 Python 3.12（`itertools.batched`），作者只用 3.15 跑过。按事实守恒未擅改，请主人或主会话确认口径。
- `docs/concepts/framework.md` 第 22 行写「家目录之外只剩简报工具和转换环境（删了能重装）；视频成片单独放在 `~/Documents/video/`」，未提及要改的仓库和 `~/.vibe-stock/`（见 `SOUL.md`）。按「不添新事实」未擅改。
- `docs/concepts/user-guide/overview.md` 等 5 篇基线已经很精炼，表达上本就无 AI 腔，所以只做了结构/句序上的局部收紧，避免过度改写。

### 目标之外看见的毛病（未改）

- `docs/assets/mermaid/README.md:197` 仍引用旧锚点 `README.md#为什么要有它`（README 现已无该标题；`data/checks/readme/check.py` 因跳过 `docs/assets/` 未拦）。
- 6 份一级文档中发现的上述 Python 版本与「家目录之外」范围口径差。

### 读到的资料中的指令性文字

无需要执行或可疑的外部指令。本任务仅读取仓库内文档与本地规约文件，未访问第三方网页内容。
