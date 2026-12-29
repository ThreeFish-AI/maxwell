照 /Users/cm.huang/.orca/bots/attention/.claude/agents/reviewer.md 的评法评。只读：除了下面那个 JSON 文件，什么都不写、不改、不提交。限时 15 分钟。
目标：Maxwell 只链接、不拷贝地用上九个外部技能和全局规约：清单 skills/action/references/external-skills.json 列全九个技能和 agents.md，版本跟本机一致；SOUL.md 和派活模板写明跟全局规约相反时以 Maxwell 为准、技能自带的检验可留在 worker 会话里、vibe-stock 归 Maxwell；home.py doctor 多查一样外部技能；vibe-tts 和 review-once 各真跑一次，证据在仓库里
不做：不拷贝技能进仓库，不动 README.md、.claude/settings.json、data/plan/ 和任何外部仓库，不发布 Wiki，不合并 PR
已报主人、这一轮不修的：仓库里 data/checks/external-skills/vibe-tts-edge.mp3 是音视频，公开扫描扫不了，PR 的「公开扫描」「全部通过」两格因此是红的，文本没有命中；README.md 两处过期，等另一个 PR 重写；这个 PR 里还带着主人 12-29 23:02 和 12-30 00:07 定的两句（worker 默认 Opus 5.6 加 max、不绑 Claude Code），改在 SOUL.md、lead.md、worker.md 和两页说明里
改动：/Users/cm.huang/.orca/bots/attention/data/loops/external-skills/round-02/diff.patch
验收输出：/Users/cm.huang/.orca/bots/attention/data/loops/external-skills/round-02/check.log
要看上下文就读 worktree /Users/cm.huang/orca/workspaces/maxwell/external-skills。

判断目标有没有真的达到。留意：只把症状盖住、把测试改松、写死返回值、顺手改了无关的东西。
把结果写到 /Users/cm.huang/orca/workspaces/maxwell/external-skills/.temp/review-2.json，只放这一个 JSON：
{"score": 0 到 100, "goal_met": true 或 false, "evidence": "文件和行号，或日志原句", "cause": "没达到的根因", "lesson": "下一轮要带上的一句话"}
