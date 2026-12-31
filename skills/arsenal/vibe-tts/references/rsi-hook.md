# RSI 钩子（薄指针）

使用 vibe-tts 时发现 Skill 或规约自身的缺陷、或可沉淀的经验：**只捕获、不打断当前任务**，记到 `.temp/rsi/vibe-tts/backlog.md`，事后交 rsi skill 处理。

机制与协议的唯一事实源是 [ThreeFish-AI/rsi](https://github.com/ThreeFish-AI/rsi)，本仓不另立协议副本。适配档案是 rsi 仓内的 `repos/vibe-tts.md`；本仓的 Issue 台账是 [docs/.agents/issue.md](../docs/.agents/issue.md)，条目编号 `RSI-NNN`。

源码在 [ThreeFish-AI/maxwell](https://github.com/ThreeFish-AI/maxwell) 的 `skills/arsenal/vibe-tts/`：隔离 clone 的是 maxwell，只改这个目录，PR 开到它的 `main`；适配档案里还写着老仓库地址时，以这一条为准。推送前在仓库根目录跑两遍 `MAXWELL_HOME=~/.orca/bots/attention python3 -B ~/.orca/bots/attention/skills/influence/scripts/public_check.py --git "$PWD" --base origin/main`，退出码不是 0 就不推；别跑克隆里那份，词表不进仓库，它一跑就停。没有 Maxwell 家目录 `~/.orca/bots/attention` 的不用跑，开了 PR 看「公开扫描」那一格，是同一份脚本。
