PR #25 达标了，等你定。

**结果**

- 清单 `skills/action/references/external-skills.json` 列全九个技能和 `agents.md`，十项版本跟本机克隆的 HEAD 逐个核过。
- `SOUL.md` 写明三件事：跟全局规约相反时以 Maxwell 为准；技能自带的检验可以留在干活的 worker 会话里跑；`vibe-stock` 归 Maxwell，台账留在 `~/.vibe-stock/`、不进公开仓库。
- 派活模板和 `action` 的规矩各补了 `commit`、`rsi`；自检从 12 样变 13 样，多查一样「外部技能」。
- `vibe-tts` 真配了一句话，mp3 62,064 字节、10.3 秒；`review-once` 评了自检那一段，三轮修掉 5 处。
- 验收 12 项全过，两轮独立评审 82 分、90 分。

**要你留意**

- 「公开扫描」「全部通过」两格是红的，只因为仓库里那段 mp3 扫不了，跟带图的 PR 是同一种红。
- 做这件活的 worker 和两轮评审，配置写的都是 Opus 5.6 + max，会话记录里的模型是 glm-5.4。
- 清单里有一处是我替你定的：用 `commit` 技能时，署名照 Maxwell 现在的写法，不用它模板里那一行。
- 合并顺序建议 #25 先合，#26、#24 后合：它们都动了 `docs/.agents/issue.md`，后合的那个要解一次冲突。
