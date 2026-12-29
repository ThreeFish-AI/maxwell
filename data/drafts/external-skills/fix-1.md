再改四处，别的都不动。

主人 12-30 00:07 又纠正了一句：Maxwell 不绑 Claude Code，Orca 里能调用的本地 Agent 都能派来干活。所以第 7 条你改的那几句要换个说法，意思是「默认是 Claude Code + Opus 5.6 + max，别的本地 Agent 也能派」。分支里逐字改：

- SOUL.md：「我和 worker 都用 Claude Code + Opus 5.6 + max，派的时候写明。」改成「我自己和 worker 默认都用 Claude Code + Opus 5.6 + max，Orca 里能调用的别的本地 Agent 也能派，派的时候写明。」
- skills/action/references/lead.md：「Claude Code + Opus 5.6 + max。」改成「默认 Claude Code + Opus 5.6 + max，别的本地 Agent 也行。」
- docs/concepts/operations/maintenance.md：「主会话和 worker 都用 Claude Code 加 Opus 5.6 加 max，派活时写明」改成「默认 Claude Code 加 Opus 5.6 加 max，Orca 里能调用的别的本地 Agent 也能派，派活时写明」
- docs/concepts/subsystems/040-routine-multi-agent-faculty.md：「主会话和 worker 都用 Claude Code 加 Opus 5.6 加 max，派活时写明。」改成「默认 Claude Code 加 Opus 5.6 加 max，Orca 里能调用的别的本地 Agent 也能派，派活时写明。」

worker.md 那两行命令里的 `--model claude-opus-5-6` 不动，PR 标题不用改。

mp3 留在仓库里，不用处理。公开扫描因为它红这件事你已经查清了，写进报告就行，我来告诉主人。

改完推到同一个分支，重新跟检查到底，然后交活。报告里加一句这四处改了。
