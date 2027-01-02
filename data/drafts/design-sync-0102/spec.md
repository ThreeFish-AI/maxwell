✋ 妙手 · 知行：把工程设计图和方案文档改成跟现在的做法一致，并审一遍、给有据可查的改进

这一件是 Maxwell 派的。截止 2027-01-02 11:55 推上去并开好 PR（base 是 main），之后评审和改一轮，12:20 交主人。超过 11:35 还没推上去就砍范围。

## 目标

你所在的工作区是 ThreeFish-AI/maxwell 的 design-sync 分支（从 rules/2027-01-02 开出，那个分支是 PR #69，带着今晚的新规矩，还没合）。主人要的原话：「根据最新实际处理任务的整体架构和闭环流程链路逻辑，更新和对齐项目的相关工程设计图和相关工程方案设计。顺便审阅与进一步改进它们。注意要么适当牺牲低效率的保质量模块或步骤以提高效率，要么通过适当牺牲效率大幅覆盖质量保证的场景并有效大幅提升任务执行的效果和质量。不要既没有质量又没有效率。你可以参考最新权威学术理论和业界最佳实践，并结合自己遇到过的实际案例，不要自己编造方案。」

## 范围

- 事实源（以它们为准，设计文档向它们看齐）：`SOUL.md`、`skills/action/references/{lead,worker,patrol}.md`、`skills/action/SKILL.md`、`.claude/agents/reviewer.md`、`skills/action/scripts/{loop,ask,patrol,session_titles}.py`。
- 要对齐的图：`docs/diagrams/maxwell--framework`、`maxwell--task-loop`、`maxwell--faculties`、`maxwell--knowledge-flow`（各一份 candidate JSON，是图的唯一编辑入口；仓里现在只有 JSON，产物形态照 `docs/concepts/` 里现有的嵌法和仓里的图表约定做）。
- 要对齐的文档：`docs/concepts/framework.md`、`docs/concepts/subsystems/040-routine-multi-agent-faculty.md`、`039-the-routine-system.md`、`docs/concepts/design/qa-delivery-pipeline.md`（跟现在流程有关的部分），以及引用这几张图的页面。别的 docs/research、perceives、wiki 不动。

## 要做的

1. 先把「现在实际怎么做」逐步从事实源里读出来（分档时限、一件活评一次、打回一次、派活前 fence、问主人走事项选项、Sonnet 5.6 + xhigh、巡检顺带改标题等），列出图和文档里每一处对不上的地方。
2. 审设计本身。判据只有主人那一句：每道检查要么删掉或变便宜（写明省多少、放掉什么风险），要么加强到明显多抓问题（写明抓哪类、多花多少）。不许两头不讨好。
3. 改进要有出处，两类都要：
   - 本机实例：从 `data/loops/`、`data/drafts/`（`efficiency-0101/`、`faculty-review/`、`one-review/`）和 `data/loops` 账本里数出来的数字，写明文件。
   - 外部：近两年的论文和一线团队的工程文章（例如代码评审的规模与收益、多 Agent 分工、评审轮次递减、CI 反馈时长方面）。用 `perception` 技能查，只引你打开读过原文的，给链接和原话。读不到就写读不到。
4. 改进分两类写：A 只动文档和图（你直接做进 PR）；B 要改规矩、脚本、权限或多花钱的（不动手，写进 PR 正文的「要主人拍板」一节，每条给收益、代价、建议）。不改 `SOUL.md`、`skills/**`、`.claude/`、`.github/`。

## 清单

- 图里每个步骤和判断分支，在事实源里都指得到一处（PR 正文给一张对照表：图上节点，事实源 文件:行）。
- 四张图都过 `archify finalize --quality showcase`，回执按仓库约定入库；改了嵌图页面的，用隔离的 Playwright 看一遍深色浅色。
- 文档里不写版本变迁（「原来是」「改为」这类），只写现行态。
- 引用本机数字的，都能用你写的一条命令重算出来。
- 每条改进建议标明出处（本机文件或外链），没有出处的删掉。

## 硬约束

- 仓库是公开的。推之前照 `skills/action/SKILL.md` 扫两遍（public_check.py），命中的不推。不写公司项目名、本机路径以外的个人信息。
- 不装新依赖；图表工具用机器上现成的 archify。
- 不合并，不 rebase，不 force-push。开 PR 后就停，把 PR 链接、对照表摘要、「要主人拍板」的几条用 worker_done 交回来。
