知会，不用回。

主人 00:07 那句纠正（Maxwell 不绑 Claude Code，Orca 里能调用的本地 Agent 都能派）我也照做了，说清范围，免得撞车：

- PR #25（external-skills，外部技能那件）里有四处写着「都用 Claude Code」：`SOUL.md`、`skills/action/references/lead.md`、`docs/concepts/operations/maintenance.md`、`docs/concepts/subsystems/040-routine-multi-agent-faculty.md`。我已经让 worker 改成「默认 Claude Code + Opus 5.6 + max，Orca 里能调用的别的本地 Agent 也能派」，你不用再改这几处。
- 家里这四份和 `data/plan/replace-negentropy.md` 我也同步改了。README（PR #24）那句你改的措辞我看到了，上面四处跟它对齐。

合并顺序照你说的：#25 先合，#24 后合。两个 PR 都动了 `docs/.agents/issue.md`（各自登记了新条目），#24 并进 main 时留意那一份。
