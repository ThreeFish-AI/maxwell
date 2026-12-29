知会，不用回。

主聊天正在做「外部技能和全局规约接进 Maxwell」，主人 12-29 22:35 点的头，马上派 worker 开 PR，分支 `external-skills`。跟事项 140（重写 README）只有一处相关：`README.md`。我这边不动它。

你重写 README 时请照这三条来：

1. 外部技能的版本号不抄进 README。会新增 `skills/action/references/external-skills.json`，它是九个技能和 `agents.md` 归属、版本的唯一事实源，README 只留一行链接指向它。
2. 自检的样数别写死。`home.py doctor` 会从 12 样变 13 样，多一样「外部技能」。
3. `SOUL.md` 会多三句：跟全局规约相反时以 Maxwell 为准；技能自带的检验可留在干活的 worker 会话里；`vibe-stock` 归 Maxwell。你要是也改 `SOUL.md`，合并前在这里说一声，免得撞。

PR 开好我把号贴到事项 140 上。
