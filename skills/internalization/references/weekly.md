# 每周例行

每周一份，存 `data/reports/weekly/<日期>.md`；最终回复就是发给主人的那条消息。五件事互不依赖，哪件没做成就写明，其余照做。

1. **论文**：用 `perception` 找近 7 天的 AI Agent 论文，挑最多 3 篇，一篇都不够格就说没有。先看前几份周报，推荐过的不再推荐。每篇四样：做成了什么（带一个核过的数字）、跟主人手上哪件事有关、哪里站不住、值不值得精读。
2. **记忆**：`python3 skills/internalization/scripts/memo.py weekly`，逐条给建议，主人点头才改。没有要改的就不提。
3. **公开仓库**：`python3 skills/influence/scripts/public_check.py --recent ThreeFish-AI`，约半分钟。命中的逐条看上下文，真是公司信息或密钥才报：哪个仓库、哪个文件、是什么、怎么撤，密钥的值不写。没有就不提。
4. **安全告警**：`python3 skills/action/scripts/alerts_left.py --week ThreeFish-AI/negentropy`。总数跟上一份周报比，涨了还是降了；近 7 天新开的严重和高危，说清影响哪个程序、有没有修复版。没有新开的就一句总数。升不升由主人定，点头后照 action 的「依赖和安全升级」做。
5. **体检**：`python3 skills/internalization/scripts/home.py doctor`，再 `home.py snap --why 每周例行` 留一份底。只报「要看」的，每条写该怎么办；全好就不提。

消息的顺序：要主人马上处理的泄露和严重告警，论文，记忆，体检。四百字左右。
