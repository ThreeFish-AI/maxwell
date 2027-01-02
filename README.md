<p align="center"><img src="data/brand/icon-7c.svg" width="96" alt="Maxwell 的图标"></p>

# Maxwell

Maxwell 是跑在 [Orca](https://github.com/stablyai/orca) 里的个人 Bot，把散的信息变成查得到的知识、讲得清的内容和验收过的代码：工作日早上出简报，把论文和网页收成能核对引文的语料库，改代码验通过再开 PR 等你合并。它自 2026 年 12 月起真正在用，活交给本地 Agent 做，只管个人开源和知识这一条线。

入口：[Maxwell Wiki（线上版）](https://threefish-ai.github.io/maxwell/) · [说明总览](docs/concepts/readme.md) · [快速上手](docs/concepts/user-guide/quickstart.md) · [完整安装步骤](docs/concepts/user-guide/install.md)

## 一核五翼

主会话是跟你说话的那个会话（<img src="data/brand/faculties/core.svg" width="18" height="18" align="absmiddle" alt=""> 本我 · 调度核心，负责分析、派活、审和问你合不合），worker 是为一件活单开的会话；五个系部各盯住一种 Agent 熵增，技能公用，一件活由一个 worker 拿一个主技能做到底。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/architecture/maxwell/maxwell--faculties-dark.png">
  <img src="docs/assets/architecture/maxwell/maxwell--faculties-light.png" alt="Maxwell 一核五翼图：本我向五个系部派活，对抗信息过载、遗忘、肤浅、虚谈、晦涩">
</picture>

<!-- 用 HTML 写是为了给前两列加 nowrap：markdown 表格在 GitHub 上会把「慧眼 · 感知」折成两行。 -->
<table>
  <thead>
    <tr>
      <th nowrap>系部</th>
      <th nowrap>对抗目标</th>
      <th>技能</th>
      <th>管什么、交什么</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td nowrap><img src="data/brand/faculties/perception.svg" width="18" height="18" align="absmiddle" alt=""> 慧眼 · 感知</td>
      <td nowrap>信息过载</td>
      <td><a href="skills/perception/SKILL.md">perception</a></td>
      <td>查资料、核说法、问语料库、找论文；交点得回原文的答复</td>
    </tr>
    <tr>
      <td nowrap><img src="data/brand/faculties/internalization.svg" width="18" height="18" align="absmiddle" alt=""> 本心 · 内化</td>
      <td nowrap>遗忘</td>
      <td><a href="skills/internalization/SKILL.md">internalization</a></td>
      <td>收 PDF 和网页、精读、记偏好；交搜得到的材料和记忆</td>
    </tr>
    <tr>
      <td nowrap><img src="data/brand/faculties/contemplation.svg" width="18" height="18" align="absmiddle" alt=""> 元神 · 坐照</td>
      <td nowrap>肤浅</td>
      <td><a href="skills/contemplation/SKILL.md">contemplation</a></td>
      <td>选型、出方案、找根因、挑毛病（诊股用 <a href="skills/arsenal/vibe-stock/README.md"><code>vibe-stock</code></a>）；交能拍板的结论</td>
    </tr>
    <tr>
      <td nowrap><img src="data/brand/faculties/action.svg" width="18" height="18" align="absmiddle" alt=""> 妙手 · 知行</td>
      <td nowrap>虚谈</td>
      <td><a href="skills/action/SKILL.md">action</a></td>
      <td>改代码、修缺陷、建定时、看进度；交验收过、等你合的 PR</td>
    </tr>
    <tr>
      <td nowrap><img src="data/brand/faculties/influence.svg" width="18" height="18" align="absmiddle" alt=""> 喉舌 · 影响</td>
      <td nowrap>晦涩</td>
      <td><a href="skills/influence/SKILL.md">influence</a></td>
      <td>报告、配图、视频、翻译、发布；交过完公开扫描的成品</td>
    </tr>
  </tbody>
</table>

五翼外有两个角色：<img src="data/brand/faculties/daily-brief.svg" width="18" height="18" align="absmiddle" alt=""> 听潮亭 · 简报用 [daily-brief](skills/daily-brief/SKILL.md) 管每日简报、它自己的日报和周报、近 30 天讨论；<img src="data/brand/faculties/reviewer.svg" width="18" height="18" align="absmiddle" alt=""> 护道人 · 评审单开只读 worker，一件活只评一次（迁移、删除、发布开两个同时评），写的不评自己。详见[整体架构](docs/concepts/framework.md)与[技能速查](docs/concepts/user-guide/skills-basics.md)。

## 怎么运转

家目录是本体（规矩、技能、记忆、语料、隔离都在里面），会话是临时化身，散了不丢东西；主会话和定时对话收工写回本体。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/architecture/maxwell/maxwell--framework-dark.png">
  <img src="docs/assets/architecture/maxwell/maxwell--framework-light.png" alt="Maxwell 整体架构图：你与仓库、各类会话化身、家目录本体和 GitHub 备份之间的流转">
</picture>

一步能完的主会话直接答，其余派 worker 在独立工作区做到底。小改主会话看一遍就问你；中等和大的验收先红后绿、评审一次、必改清完。达标就问你，你认可、检查全绿、合并了才算完。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/architecture/maxwell/maxwell--task-loop-dark.png">
  <img src="docs/assets/architecture/maxwell/maxwell--task-loop-light.png" alt="任务闭环图：分档定时限、立契约放隔离、worker 改代码开 PR、重跑验收和一次评审同时开、验收红或有必改打回、问你合不合、检查全绿后合并">
</picture>

模型说「好了」不算，关键卡点由程序把关：

- 改完了没有：[loop.py](skills/action/scripts/loop.py) 验同一命令先红后绿，动受保护文件即作废。
- 引文和 PDF：[kb.py](skills/perception/scripts/kb.py) 的 `cite` 按编号核原文，[pdfcheck.py](skills/internalization/scripts/pdfcheck.py) 逐页比对补缺。
- 公开、简报和日报：[public_check.py](skills/influence/scripts/public_check.py) 推前逐提交扫密钥和词表，`brief.py done` 查条数、字数和一手链接，[report.py](skills/daily-brief/scripts/report.py) `save` 查每条结果有没有凭据和数字、上次的计划交代全没有。
- 沙箱和隔离：[brief.py](skills/daily-brief/scripts/brief.py) 沙箱跑采集，[web.py](skills/perception/scripts/web.py) 取网页只连公网，跳转的每一跳都查，[home.py](skills/internalization/scripts/home.py) `doctor` 核隔离。

边界见[长任务怎么跑](docs/concepts/subsystems/039-the-routine-system.md)、[把关和公开](docs/concepts/design/qa-delivery-pipeline.md)与[权限和隔离](docs/concepts/user-guide/admin.md)。

## 每天在跑什么

三条定时建在 Orca 里（Asia/Shanghai），规则在仓库里：

| 定时 | 时间 | 在哪跑 | 交什么 |
|---|---|---|---|
| 每日简报 | 工作日 09:00 | 固定对话 | 一份日报：它做了什么、上次说的兑现没有、接下来做什么、要你定什么，再加外面的消息（AI 新闻和 GitHub 新上榜，最多 10 条带一手链接；周一加近 30 天讨论）（[规则](skills/daily-brief/SKILL.md)） |
| 每周例行 | 周日 10:00 | 固定对话 | 六件例行检查：近 7 天 AI Agent 论文（最多 3 篇）、记忆规矩整理、公开仓扫描、安全告警、体检、提效有没有用；查出来的和这一周做了什么收成一份周报（[规则](skills/internalization/references/weekly.md)） |
| 任务巡检：收尾与推进 | 每 30 分钟 | 主聊天 | 清已合工作区、催停住的活、列要你拍板的项，无新情况不出声（[规则](skills/action/references/patrol.md)） |

日报和周报只留本机，简报和例行记录会公开；月报、季报、年报要的时候说一声，见[日报、周报和找论文](docs/concepts/user-guide/papers-curation.md)。增减定时和巡检表见[定时和巡检](docs/concepts/user-guide/skills-scheduling.md)；还没做到的（含 `internalization`、`daily-brief`、`action` 三个技能还没做过对照）见[认识 Maxwell](docs/concepts/user-guide/overview.md)。

## 收录的原文

`corpus/` 存论文、博客和书，共 26 份、约 143 MB：24 份有全文（其中 19 份带原件；无原件的是 `attention-is-all-you-need-zh`、`dynamic-workflows-claude-code`、`effective-harnesses-long-running-agents`、`harness-design-long-running-apps`、`running-an-ai-native-engineering-org`），另 2 份在售书（`langchao-zhidian-4e`《浪潮之巅》第四版、`agentic-design-patterns`）只放摘要。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/architecture/maxwell/maxwell--knowledge-flow-dark.png">
  <img src="docs/assets/architecture/maxwell/maxwell--knowledge-flow-light.png" alt="知识库流转图：收录转换、逐页核对、入库建索引、中英检索、写答复核对引文后出成稿">
</picture>

建索引并检索（克隆下来可搜 24 份全文，也能直接 `grep`）：

```bash
python3 skills/perception/scripts/kb.py index
python3 skills/perception/scripts/kb.py search "上下文 压缩" "context compaction"
python3 skills/perception/scripts/kb.py show <编号>
grep -rn '词' corpus --include=doc.md
```

原文版权归各自作者和出版方，来源记在 `meta.json`，不在 MIT 许可内；目录结构、核对细节与公开推送清单见[知识库怎么设计](docs/concepts/subsystems/035-the-knowledge-base.md)和[改它自己](docs/concepts/operations/development.md)。

## 搬到你的 Bot 上

本仓是作者在用的那一份，只在作者的一台 Mac（macOS 27、Python 3.15）上跑过，部分脚本依赖 `sandbox-exec` 和 APFS 克隆，换系统要改代码；装法按 Claude Code 写，换别的本地 Agent 要自己补加载和隔离。大致五步：

1. 在 Orca 新建 Bot，拷入本仓内容，装齐依赖（Python 3.12 以上、`uv`、`git`、`gh`、`pnpm`、Node 22 以上、`lychee`、poppler）并 `gh auth login`。
2. 装转换环境（`intake.py tools --install`）和外部技能软链（见 [external-skills.json](skills/action/references/external-skills.json)），`skills/arsenal/` 下的也各链一条到 `~/.claude/skills/`。
3. 换掉 `SOUL.md`、脚本、[horizon.json](data/brief/config/horizon.json) 和 [projects.json](data/brief/config/projects.json) 里写死的账号、仓库、新闻源与项目名。
4. 配扫描词表（`data/private-terms.txt` 等）和隔离设置（`.claude/settings.json` 与 `data/settings-must.json`）。
5. 装简报工具、建索引、跑 `skills/_evals/run.py`，建三条定时并跑 `home.py doctor` 自检。

带完整命令的 12 步操作见[安装步骤](docs/concepts/user-guide/install.md)，装完验证看[快速上手](docs/concepts/user-guide/quickstart.md)。

## 目录、来历和许可

| 路径 | 是什么 |
|---|---|
| [SOUL.md](SOUL.md) | 身份、路由表、三档权限 |
| [skills/](skills/) | 六个公用技能与评测 [skills/_evals/](skills/_evals/README.md) |
| [skills/arsenal/](skills/arsenal/) | 法器：不装 Maxwell 也能单独用的四个技能。[vibe-video](skills/arsenal/vibe-video/README.md) 做科普视频，[vibe-tts](skills/arsenal/vibe-tts/README.md) 配音，[guided-learn](skills/arsenal/guided-learn/README.md) 精读，[vibe-stock](skills/arsenal/vibe-stock/README.md) 诊股 |
| [.claude/agents/](.claude/agents/) | `scout`（查资料）和 `reviewer`（评审）角色卡 |
| [corpus/](corpus/) | 见[收录的原文](#收录的原文) |
| [docs/](docs/README.md) | 79 篇精读（`research/`）、24 篇说明页（`concepts/`）、两个程序文档（`reference/`）与图（`assets/`）；线上 [Wiki](https://threefish-ai.github.io/maxwell/) 含 171 个网址（连目录页和报错页都算） |
| [apps/](apps/) | 转换程序 `perceives/` 与 Wiki 网站程序 `wiki/` |
| [data/](data/) | 索引、简报、草稿、报告、账本与 31 集视频工程（成片不进仓，见 [data/videos/README.md](data/videos/README.md)） |

除视频成片和配音外，家目录靠 [repo.py](skills/internalization/scripts/repo.py) 同步到本仓，只留本机的文件见[日常维护](docs/concepts/operations/maintenance.md)。前身是 [negentropy](https://github.com/ThreeFish-AI/negentropy) 里带常驻后端的一核五翼，精读、语料库、视频工程和两个程序都从那边搬来，这里沿用名字和分工，改成六个公用技能加文件目录。本仓自写的代码与说明采用 [MIT](LICENSE) 许可。
