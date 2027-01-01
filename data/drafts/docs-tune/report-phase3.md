# 第三段调优交活报告（`docs-tune-3`）

PR：https://github.com/ThreeFish-AI/maxwell/pull/32（分支 `docs-tune-3` → `main`，12 个提交，未合并，未删分支和工作区）。

CI：运行号 `52676386581`（`自动检查`），结论 `success`；3 项通过（`改了哪块` 12s、`公开扫描` 14s、`全部通过` 3s），6 项按纯文档改动预期跳过（`网站`、`脚本`、`转换程序·测试`、`转换程序·bandit 和 pip-audit`、`转换程序·ruff 和 mypy`、`转换程序·打包`）。

## 1. 12 个提交清单、核心改动与取舍

| # | 提交 | 文件 | 核心改动与取舍 |
|---|---|---|---|
| 1 | `fd1425a` | `docs/concepts/subsystems/039-the-routine-system.md` | 把「为什么模型说好了不算」移到配图后前置核心理念；把契约默认上限（10 轮、40 美元）和三类受保护文件拆成列表；四态表补第三列「怎么处理」，收拢退出码 0/1/3 和失败/作废边界。核对 `skills/action/scripts/loop.py:840-926` 后，特意注明验收过了但评审缺或「未评」时 `next` 要求开新会话重评，不是打回原 coding worker。 |
| 2 | `99c7d07` | `docs/concepts/subsystems/035-the-knowledge-base.md` | 核对 `skills/internalization/scripts/intake.py:448-461` 后，按实际执行顺序把入库改为「1. 转换 → 2. 逐页核对 → 3. 查重 → 4. 过闸」（原稿把过闸写在查重前），并拆出 6 条停下条件；依据 `skills/perception/scripts/kb.py:24` 补明「命中偏弱」实测的漏报/误报（无答案 10 题有 9 题在线下、有答案 30 题有 7 题在线下）；将 2026-12-27 检索结果明确标为当前基线快照。 |
| 3 | `7da81df` | `docs/concepts/subsystems/040-routine-multi-agent-faculty.md` | 将「查资料的 worker」并入角色表，标题由「三种角色」改为「角色分工」；把「为什么不用子代理」与 5 个技能自带检验例外拆成独立段落和列表；把「worker 怎么拿到技能」的长段拆成放链接、遇冲突就停、加载和降级三条。保留 `model` 指向 `SOUL.md`，不重复抄 100% 额度条款。 |
| 4 | `e2e4923` | `docs/concepts/design/qa-delivery-pipeline.md` | 在「哪些东西会出门」开头点明「总原则」；把扫描三类对象拆成列表、把 `--git` / `--published` / `--history` 拆成两列表（避免空单元格用破折号），保留 `--git` 退出码非 0 条件；把简报采集工具沙箱长句拆成四层隔离清单。 |
| 5 | `db4bc77` | `docs/concepts/subsystems/025-the-memory-system.md` | 在「写完怎么算记住」直接内联第 6、7 条含义（写前查重、写后能搜回来），并拆开 `memo.py check` 的「直接不行」与「列出来要看」两档；把「每周怎么整理」第 4 步拆成三条子项（三处上限、只提不改边界、15 KB 规则）；在「为什么不用向量库」把记忆与语料库分开列。 |
| 6 | `86afb0a` | `docs/concepts/design/skills.md` | 把本地技能（文件夹结构）与外部技能分开，前置「安全提醒：外部技能等于给 Bot 的指令，升级前先看改了什么」；补一条核实自 `skills/perception/SKILL.md:3` 的描述示例（含何时用、何时不用及目标技能名）；把「会开新会话、不问就执行、用额度」和隔离前提移到三条对比命令之前。 |
| 7 | `e6a8e74` | `docs/concepts/operations/development.md` | 在「家目录是正本」拆出网站/说明页和 `apps/perceives/` 两类例外；「推到 GitHub」拆成「推什么，不推什么」和「怎么推」两个三级标题，并按要点拆开 `--new`、首次清点名单、大语料登记和导出试跑；「有人在 GitHub 上改过」拆成 `main` 有新改动（`repo.py pull`）与分支/PR 状态变更（`repo.py saw`）两个三级标题。 |
| 8 | `7aba340` | `docs/concepts/design/self-evolving-agents.md` | 把「只认发生过的事」拆成两条列表；把平时改规矩的步骤从授权规则里拆成 `### 平时改规矩怎么改`，保持 `home.py snap` 与 `home.py diff` 在独立代码块里以免打断 Markdown 编号列表；把踩坑记录与外部技能 `rsi` 回流拆成两个三级标题。 |
| 9 | `5e010ca` | `docs/concepts/operations/maintenance.md` | 单独起行加粗标出「安全动作：隔离设置被改松时，它会先停下读外部网页」；在「花费和额度」加 95% / 97% / 100% 阈值对照表（100% 指回 `SOUL.md`）；把换电脑恢复拆成仓库能拿回、不用备份（能重建）、要自己备份（9 项编号清单）。 |
| 10 | `c533981` | `docs/concepts/user-guide/admin.md` | 仅在「三档权限」表「不做」行末尾补上「；Notion 你点名才碰」（对齐 `SOUL.md:94`），未动其他行。 |
| 11 | `3347610` | `docs/concepts/user-guide/faq.md` | 仅在「额度不够了」的「它会怎么做」里补明总规矩（对齐 `SOUL.md:61`），未动其他行。 |
| 12 | `f937870` | `docs/concepts/user-guide/skills-scheduling.md` | 仅在巡检 97% 跳过句旁补明总规矩与 `SOUL.md` 指针，未动其他行。 |

`git diff --stat origin/main..HEAD`：12 个文件，174 insertions(+)，68 deletions(-)。

## 2. 标题变更与全仓锚点核查

本轮只有 1 处标题改名、6 处新增三级小标题、1 处二级标题上移，无删并标题。全部被 `apps/wiki/redirects.json` 引用的 4 个 `#` 锚点原样保留：

| 文件 | 变更类型 | 原标题 | 新标题 | 全仓 `git grep` 核查 |
|---|---|---|---|---|
| `040-routine-multi-agent-faculty.md` | 改名 | `## 三种角色` | `## 角色分工` | `git grep -n '三种角色' -- ':!*secrets.*'` 0 命中；改名前只有本文件第 11 行。 |
| `039-the-routine-system.md` | 上移位置（未改名） | `## 为什么模型说好了不算` | 同名（移至配图后） | 0 处外部 `#` 锚点引用。 |
| `025-the-memory-system.md` | 保护未改 | `## 每周怎么整理` | 同名 | `apps/wiki/redirects.json:20` 引用 `#每周怎么整理`，保留。 |
| `maintenance.md` | 保护未改 | `## 留底和退回`、`## 花费和额度`、`## 用哪个模型` | 同名 | `apps/wiki/redirects.json:27`、`:8`、`:13` 分别引用，全部保留。 |
| `development.md` | 新增 `###` | （无） | `### 推什么，不推什么`、`### 怎么推`、`### \`main\` 上合进了新改动`、`### 分支或 PR 状态变了` | 新增锚点，不影响旧链接。 |
| `self-evolving-agents.md` | 新增 `###` | （无） | `### 平时改规矩怎么改`、`### 踩坑记录`、`### 外部技能回流` | 新增锚点，不影响旧链接。 |

另：`git grep -n -E '(039-the-routine-system|035-the-knowledge-base|040-routine-multi-agent-faculty|qa-delivery-pipeline|025-the-memory-system|design/skills|operations/development|self-evolving-agents|operations/maintenance)\.md#' -- ':!*secrets.*' ':!data/loops/*' ':!data/archive/*' ':!docs/research/*' ':!docs/.agents/issue.md'` 结果为 0 命中（历史归档与调研文档指向旧仓 `ThreeFish-AI/negentropy` 的永久链接，不在本地锚点范围）。`apps/wiki/redirects.json` 中指向 `docs/concepts/` 的全部 10 条 `#` 锚点经脚本校验均存在。

## 3. 主人批准的 2 处小口径差改前改后对照

1. **`docs/concepts/user-guide/admin.md:20`**（对齐 `SOUL.md:94`）：
   - 改前：`| 不做 | 不属于这条线的公司仓库、Slack、日历和公司数据不碰；不直推主分支，不 force-push，不 rebase；不绕过网站限制 |`
   - 改后：`| 不做 | 不属于这条线的公司仓库、Slack、日历和公司数据不碰；不直推主分支，不 force-push，不 rebase；不绕过网站限制；Notion 你点名才碰 |`

2. **`docs/concepts/user-guide/faq.md:48`**（对齐 `SOUL.md:61`）：
   - 改前：`- **它会怎么做**：把手上的事做完，先开快完和便宜的，剩下的等清零，并告诉你几点清零。巡检在用到 97% 时自己跳过。`
   - 改后：`- **它会怎么做**：把手上的事做完，先开快完和便宜的，剩下的等清零，并告诉你几点清零。按 [SOUL.md](../../../SOUL.md) 的总规矩，周额度可以用到 100%，不自己降档；97% 只是巡检自己跳过的阈值。`

3. **`docs/concepts/user-guide/skills-scheduling.md:24`**（对齐 `SOUL.md:61`）：
   - 改前：`巡检在主聊天里做，响之前有一道前置检查：没有新情况就跳过，不叫醒主聊天，不花额度；5 小时或周额度用到 97% 时也跳过，清零后自己接上。`
   - 改后：`巡检在主聊天里做，响之前有一道前置检查：没有新情况就跳过，不叫醒主聊天，不花额度；5 小时或周额度用到 97% 时也跳过，清零后自己接上（97% 只是巡检自己的阈值；总规矩是周额度可以用到 100%、不自己降档，见 [SOUL.md](../../../SOUL.md)）。`

## 4. 验证结果汇总

| 检查项 | 命令 | 结果 |
|---|---|---|
| README 综合自检 | `python3 data/checks/readme/check.py 1 2 3 4 5 6` | 全过：`1 链接和锚点：过（外链 10 个，没查）`、`2 被引用的两处：过`、`3 技能表：过`、`4 数字有出处：过（uncited 没有条目）`、`5 在跑的写了：过`、`6 写法：过` |
| 相对链接与锚点 | Python 脚本扫描 12 份改动文件 + `apps/wiki/redirects.json` | 校验 55 条相对链接、10 条重定向 `#` 锚点，全部存在（0 失败） |
| 破折号检查 | `grep -n -E '——\|—' "${FILES[@]}"` | 0 命中 |
| 正文硬折行检查 | `~/.agents/docs/markdown-source-layout-specifications.md` 的 POSIX `awk` 检测器 | 0 命中 |
| 公开扫描（分支提交） | `python3 /Users/cm.huang/.orca/bots/attention/skills/influence/scripts/public_check.py --git "$PWD" --base origin/main` | 扫了 16 份，没有命中（每次推前均跑过） |
| 公开扫描（PR 标题与正文） | `public_check.py .temp/docs-tune/pr-title.txt .temp/docs-tune/pr-body.md` | 扫了 3 份，没有命中 |
| GitHub PR CI | `gh run watch 52676386581 --exit-status` | `success`（3 通过、6 跳过、0 失败） |

PR 链接：https://github.com/ThreeFish-AI/maxwell/pull/32
CI 运行链接：https://github.com/ThreeFish-AI/maxwell/actions/runs/52676386581

## 5. 新发现但未动的跨文档口径差与没把握的地方

以下 4 处超出本轮批准范围，保持原文未改，交主会话决定是否单开提交处理：

1. **`docs/concepts/design/qa-delivery-pipeline.md` vs `skills/influence/scripts/public_check.py:18`**：文档只写了 `data/private-terms.txt`（必须有）和 `data/private-patterns.txt`（可以没有），漏了脚本第 18 行说明同样会拦且有词表缺它就停的 `data/private-notes.md`（公司项目名清单）。
2. **`docs/concepts/operations/development.md:27` vs `SOUL.md:83`**：`development.md` 仍写「新东西放进家目录里，不散到别处；只有视频成片单独放。」，而 `SOUL.md:83` 列了家目录外的四样（简报工具程序、PDF 转换环境、要改的仓库、`~/.vibe-stock/` 诊股台账报告）；PR #31 只在 `framework.md` 补全了该口径。
3. **`docs/concepts/subsystems/039-the-routine-system.md` vs `skills/action/scripts/loop.py:891-892`**：已核实代码在 `loop.py:891-892` 中只要最近一条是基线且结果为「通过」，`decide()` 就直接返回「停：没改之前就通过了，验收没测到点上，重写命令再立契约」（此前误写为只打印提醒；另外 `loop.py:901` 在验收通过且评审 ≥ 85 且 `not red` 时也返回「停」）。已在盲审修复提交 `b5dcb5b` 中同步更正表内「怎么处理」列。
4. **`docs/concepts/subsystems/040-routine-multi-agent-faculty.md:22` vs `SOUL.md:61`**：`040` 列了默认模型组合和别的本地 Agent，未再单列「周额度可以用到 100%，不自己降档」，当前靠指向 `SOUL.md` 保持单一事实源。

没把握的地方：无阻塞项。`035-the-knowledge-base.md` 中把 `pdfcheck` 后的「过闸」与「查重」顺序按 `intake.py:454-461` 调换为「查重 → 过闸」，`039-the-routine-system.md` 注明「未评」需换新会话重评，两处均已在源码逐行核实，待评审复核措辞是否顺手。

## 6. 盲审修复轮（7 份文件，共 7 个提交）

说明：任务说明写「6 份文件，各一个提交」，但清单实际列了 7 份独立文件，按「各一个提交」拆成 7 个提交推至 `docs-tune-3`（新头 `74babe9`）：

| # | 提交 | 文件 | 修复内容 |
|---|---|---|---|
| 1 | `28e2fa6` | `docs/concepts/operations/development.md` | 把「家目录里另建的顶层目录（也不提示）」从「推」条目挪到「不推」条目。 |
| 2 | `3234105` | `docs/concepts/operations/maintenance.md` | 阈值表改为「5 小时或周额度 97%」（对齐 `patrol.py:283` 与 `skills-scheduling.md:24`）；`## 用哪个模型` 去掉与上表重复的「周额度可以用到 100%，不自己降档」，改为「（额度规矩见上表）」。 |
| 3 | `b5dcb5b` | `docs/concepts/subsystems/039-the-routine-system.md` | 「停」行「怎么处理」改为「基线本来就通过时重写命令再立契约；其余情况停下，把卡在哪、试过什么、花了多少告诉你」（对齐 `loop.py:891-892`）；「继续」行去掉与上文重复的「评审读不出来的记成「未评」，不算通过」，只写「验收通过但缺评审或「未评」」。 |
| 4 | `6c28ac4` | `docs/concepts/design/qa-delivery-pipeline.md` | 出门总原则补顺「所以」因果；沙箱引导语去掉不准确的「隔成四层」，改为「靠系统沙箱关着」。 |
| 5 | `830b657` | `docs/concepts/subsystems/040-routine-multi-agent-faculty.md` | 查资料的 worker 恢复原话「感知派出去的化身」，去掉无出处的「不拿主技能」，按 `scout.md:3-4` 照实写「工具只有 `WebSearch`、`WebFetch`」。 |
| 6 | `1c9c1ca` | `docs/concepts/design/self-evolving-agents.md` | `### 平时改规矩怎么改`（全仓 grep 确认 0 处外部引用）升为 `## 平时改规矩怎么改`；引导句改顺为「改字的事不派 worker，不单开 PR，也不跑全套测试，按三步走：」；第 3 步明确为「只跑动过的地方对应的检查，用 `home.py diff` 看差在哪，再拿旧说法的关键词搜一遍」。 |
| 7 | `74babe9` | `docs/concepts/subsystems/035-the-knowledge-base.md` | 「落在线下」改为「低于阈值线、触发提示」，消除与 offline 的撞词，保留 `kb.py:24` 的数字（10 题有 9 题、30 题有 7 题）。 |

修复轮验证：
- 7 个文件破折号检查：0 命中；POSIX `awk` 硬折行检查：0 命中。
- `python3 /Users/cm.huang/.orca/bots/attention/skills/influence/scripts/public_check.py --git "$PWD" --base origin/main`：扫了 23 份，没有命中。
- `python3 data/checks/readme/check.py 1 2 3 4 5 6`：全部通过（`uncited` 无条目）。
- `git diff --stat origin/main..HEAD`：12 个文件，175 insertions(+)，69 deletions(-)。
- PR #32 新头 CI：运行号 `52678013809`，结论 `success`（`公开扫描` 11s、`改了哪块` 10s、`全部通过` 3s 通过，其余 6 项按纯文档改动跳过）。
