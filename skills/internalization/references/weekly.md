# 每周例行

每周两样：例行记录存 `data/reports/weekly/<日期>.md`，会公开（下面六件里说的「周报」都指它）；周报只留本机，把例行查出来的和这一周做了什么、接下来做什么收成一份发给主人。六件事互不依赖，哪件没做成就写明，其余照做。

命令里的 `${CLAUDE_SKILL_DIR}` 指本技能的目录（`references/` 的上一层）：这份是按路径读的，变量不会自动换，照抄前换成真实路径。`REPORT` 指 `python3 -I "${CLAUDE_SKILL_DIR}/../daily-brief/scripts/report.py"`。

**先收材料**：`REPORT begin weekly`。说「没有新的一段」，就是这周的出过了，最终回复只写 `NO_REPLY`。今天的例行记录已经在了、周报还没存，六件不重做，直接照记录填字段。

1. **论文**：用 `perception` 找近 7 天的 AI Agent 论文，挑最多 3 篇，一篇都不够格就说没有。先看前几份周报，推荐过的不再推荐。每篇四样：做成了什么（带一个核过的数字）、跟主人手上哪件事有关、哪里站不住、值不值得精读。
2. **记忆和规矩**：照 [SKILL.md](../SKILL.md) 的「整理」做，十分钟以内，最多动三处，改了哪一处一句。`SOUL.md`「边干边改」里要主人明说才改的，只提不改。没有要改的就不提。主人的原话不抄进周报，只写意思，`data/` 会进公开仓库。
3. **公开仓库**：`python3 "${CLAUDE_SKILL_DIR}/../influence/scripts/public_check.py" --recent ThreeFish-AI`，一分钟左右，攒得多时要四五分钟，放后台跑。看分支、tag 和 PR 里的提交，还有上次以后改过的 Issue、PR 的标题正文、留言和行内评论（第一次看近 8 天）。评审总评、提交评论、发布说明、Discussion 和贴的图不看，PDF 不打开只点名。命中和点名没扫的里，别人起的 Issue、留言和 PR 只把网址或位置列给主人，不打开。自己推的命中了才打开看（`git cat-file -p <blob 号>`，不把文件名写进命令），真是公司信息或密钥才报：哪个仓库、哪个文件或网址、是什么、怎么撤，密钥的值不写。没有就不提。第一次跑只记位置，以前的没看，照它说的先跑 `--history`。
4. **安全告警**：`python3 "${CLAUDE_SKILL_DIR}/../action/scripts/alerts_left.py" --week`，名下每个公开、不是 fork 的仓库都看，不到一分钟。跟上一份周报比，只说新冒出来的严重和高危：影响哪个程序、升到哪版。升不升由主人定，点头后照 action 的「依赖和安全升级」做。
5. **体检**：`python3 "${CLAUDE_SKILL_DIR}/scripts/home.py" doctor`，再 `home.py snap --why 每周例行` 留一份底。只报「要看」的，每条写该怎么办；全好就不提。
6. **提效有没有用**：照 `data/drafts/faculty-review/` 里 `plan.md` 和 `speedup.md` 的「怎么算有用」逐行数，合并用时和首次评审打回数看 `python3 "${CLAUDE_SKILL_DIR}/../action/scripts/loop.py" reviews`。攒够数的给主人看，没到线的说该退哪条；没攒够的只写还差几件；再看事项「长尾清单」和它列的几件：有真碰到过的，给主聊天发一封 handoff（`orca orchestration send --to bot:<我的名字> --chat <主聊天> --type handoff`），点名修哪几条，由它派一个 worker 修一批，时限 90 分钟；额度不够就写明等清零。一条都没碰到就不发。最后复查「只评一次」够不够（主人 2027-01-02 要的）：先翻这一周的修复 PR、`docs/.agents/issue.md` 和长尾清单，合进去的改动带出来的主线毛病、还没记的，用 `loop.py escaped <任务> --what '<在哪、会怎样>'` 记上；再看 `loop.py reviews` 末尾那段（Sonnet 5.6 评过、合了的头 10 件，每件首次评审几条必改、冒出来几处）。超过 1 处，就把第二次评审加回来（打回改完再评一次，改 SOUL.md、reviewer.md、lead.md、worker.md 和 loop.py 里说只评一次的地方），走 PR，周报里告诉主人。

**再填字段**：例行记录存好以后，照 [report.md](../../daily-brief/references/report.md) 填周报的草稿。论文进 `papers`，新泄露进 `leaks`，严重和高危告警进 `alerts`，体检要看的进 `doctor`，提效进 `faster`，要主人定的进 `ask`。第 2 件改过的规矩和记忆就是复盘 `retro`，1 到 3 条，不做两遍；那一件没动什么，就写这一周里因为返工或主人纠正改过的那处。

**存和发**：`REPORT save weekly <草稿>`，草稿是开头 `begin` 打印的那份，说不能存就照它说的改到过。最终回复只放它打印的那段，原样：泄露和严重告警在最前，论文只留题目和一句，其余点页签看。
