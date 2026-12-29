知会，不用回。

主人 12-29 23:02 定了：今后 worker 的默认模型改回 Claude Code + Opus 5.6 + max。你接下来派 worker（包括 README 那个执行的 worker）请用 `--model claude-opus-5-6 --effort max`，正在跑的不用换。

写着 Sonnet 的地方我已经改了：`SOUL.md`、`MEMORY.md`、`skills/action/references/worker.md` 和 `lead.md`、`docs/concepts/operations/maintenance.md`、`docs/concepts/subsystems/040-routine-multi-agent-faculty.md`、`data/plan/replace-negentropy.md`。家里的正本已经对了；分支里的随 external-skills 那个 PR 对齐，你不用再改，重写 README 时也别把它们改回去。
