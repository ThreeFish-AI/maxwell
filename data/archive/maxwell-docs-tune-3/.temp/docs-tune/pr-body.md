这是 Maxwell 24 份说明文档调优的收官第三段：调优三级 9 份子系统、设计与运维概念页，并按主人批准补上 2 处小口径差（涉及 3 个 `user-guide/` 文件）。共 12 个提交，一篇一个提交，均已单独过 `public_check.py`。

## 提交清单与核心改动

1. `fd1425a` [`039-the-routine-system.md`](docs/concepts/subsystems/039-the-routine-system.md)：把「为什么模型说好了不算」移到配图后前置核心理念；拆开契约默认上限与三类受保护文件编号清单；在四态表里收拢退出码 0/1/3、「未评」重评路由和失败/作废处理（核对 `loop.py:840-926`）。
2. `99c7d07` [`035-the-knowledge-base.md`](docs/concepts/subsystems/035-the-knowledge-base.md)：核对 `intake.py:448-461` 后，按真实执行顺序把入库流程改为「1. 转换 → 2. 逐页核对 → 3. 查重 → 4. 过闸」并列出 6 条停下条件；依据 `kb.py:24` 补明「命中偏弱」实测里的漏报与误报（10 题有 9 题在线下、30 题有 7 题在线下）；标明 2026-12-27 检索结果是基线快照。
3. `7da81df` [`040-routine-multi-agent-faculty.md`](docs/concepts/subsystems/040-routine-multi-agent-faculty.md)：将「查资料的 worker」并入角色表（标题由「三种角色」改为「角色分工」，全仓 `git grep` 确认 0 处外链引用）；拆开「单开原因」和技能自带检验的 5 个例外；把「worker 怎么拿到技能」拆成三条要点。
4. `e2e4923` [`qa-delivery-pipeline.md`](docs/concepts/design/qa-delivery-pipeline.md)：点明出门「总原则」；拆开扫描三类对象和 `--git` / `--published` / `--history` 三种模式表（保留 `--git` 退出码非 0 条件）；把第三方采集工具沙箱长句拆成四层隔离清单。
5. `db4bc77` [`025-the-memory-system.md`](docs/concepts/subsystems/025-the-memory-system.md)：内联说明第 6、7 条语义并拆开 `memo.py check` 的直接拦截与人工复核两档；保持 `## 每周怎么整理` 标题不动（被 `apps/wiki/redirects.json:20` 锚点引用），拆开第 4 步边界和 15 KB 规则；把「为什么不用向量库」的记忆与语料库分开列。
6. `86afb0a` [`skills.md`](docs/concepts/design/skills.md)：分开本地技能与外部技能并前置安全提醒；补一条核实自 `skills/perception/SKILL.md:3` 的描述示例；把对比测试会开新会话、花额度和隔离前提移到三条命令之前。
7. `e6a8e74` [`development.md`](docs/concepts/operations/development.md)：拆开「家目录是正本」的两类例外；把「推到 GitHub」拆成「推什么，不推什么」和「怎么推」两个小节；按 `main` 有新改动（`repo.py pull`）和分支/PR 状态变更（`repo.py saw`）拆开两种处理场景。
8. `7aba340` [`self-evolving-agents.md`](docs/concepts/design/self-evolving-agents.md)：拆开「只认发生过的事」触发条件；把平时改规矩的留底、对齐、复查步骤拆成 `### 平时改规矩怎么改` 小节；把踩坑记录和外部技能 `rsi` 回流拆成两个小节。
9. `5e010ca` [`maintenance.md`](docs/concepts/operations/maintenance.md)：保留 `#留底和退回`、`#花费和额度`、`#用哪个模型` 三个被 `apps/wiki/redirects.json` 锚点引用的标题；突出隔离设置被改松的安全动作；用表格汇总 95% / 97% / 100% 三个额度阈值；把换电脑要自己备份的 9 项拆成编号清单。
10. `c533981` [`admin.md`](docs/concepts/user-guide/admin.md)：仅在「三档权限」表的「不做」行末尾补上「；Notion 你点名才碰」（对齐 `SOUL.md:94`）。
11. `3347610` [`faq.md`](docs/concepts/user-guide/faq.md)：仅在「额度不够了」的「它会怎么做」里补明总规矩（对齐 `SOUL.md:61`）：周额度可用到 100%、不自己降档，97% 只是巡检自己跳过的阈值。
12. `f937870` [`skills-scheduling.md`](docs/concepts/user-guide/skills-scheduling.md)：仅在巡检 97% 跳过句旁补明：97% 只是巡检自己的阈值，总规矩是周额度可用到 100%、不自己降档（指回 `SOUL.md`）。

## 验证结果

- `python3 data/checks/readme/check.py 1 2 3 4 5 6`：全部通过（外链 10 个未查，`uncited` 无条目）。
- 相对链接与锚点核查：55 条相对链接与 `apps/wiki/redirects.json` 里 10 条 `#` 锚点全部存在。
- 破折号检查（中文双破折号与单破折号）：12 个文件 0 命中。
- Markdown 正文单物理行硬折行检查（POSIX `awk`）：12 个文件 0 命中。
- 公开扫描 `python3 skills/influence/scripts/public_check.py --git "$PWD" --base origin/main`：扫了 16 份，没有命中。
- `git diff --stat origin/main..HEAD`：12 个文件，174 insertions(+)，68 deletions(-)。

## 发现但未动的跨文档口径差

除批准的 2 处外，以下几处保持原样，留待后续单议：

- `qa-delivery-pipeline.md` 只写了 `data/private-terms.txt` 和 `data/private-patterns.txt`，未提 `public_check.py:18` 同样会拦且无词表缺失即停的 `data/private-notes.md`。
- `development.md` 写「只有视频成片单独放」，而 `SOUL.md:83` 列出家目录外还有简报第三方工具程序、PDF 转换环境、要改的仓库和 `~/.vibe-stock/` 诊股台账报告。
- `039-the-routine-system.md` 的「停」行写「基线本来就通过」，`loop.py:901` 实际在验收通过且评审 ≥ 85 且 `not red` 时才返回「停」（结果同样挡住没红过就达标）。
- `040-routine-multi-agent-faculty.md` 引用 `SOUL.md` 写默认模型，未重复抄「周额度可以用到 100%，不自己降档」（以 `SOUL.md` 为单一事实源）。
