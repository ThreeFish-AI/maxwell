# 主人点头合并以后照这个做（PR #46，代替 #45）

1. `gh pr checks 46 -R ThreeFish-AI/maxwell` 看一眼，再 `gh pr merge 46 -R ThreeFish-AI/maxwell --merge --match-head-commit ee3c84dc4c632e654057e76ff782ef8f38ba04ec`。
2. 主人选的「合并」里写了顺手关旧 PR：`gh pr close 45 -R ThreeFish-AI/maxwell --comment '由 #46 代替，代码只差一句注释，已经合进 main。'`。旧分支先留着。
3. `python3 skills/internalization/scripts/repo.py pull --look`，再去掉 `--look`（README、apps/wiki、issue.md 会变）。家里 `skills/action/SKILL.md`、`references/worker.md`、`references/lead.md`、`skills/internalization/references/weekly.md` 有几句仓库还没有，拉的时候别被盖掉。
4. `python3 skills/action/scripts/loop.py merged site-leftovers --pr 46`。
5. 主人答「发布」才发：`publish_wiki.py rehearse` 放后台（约 4 分钟）。演练那份起本地服务，用隔离的 Playwright 跑 `measure.js`：宽 390、360、320 超出都要是 0；论文《Code as Agent Harness》两张小图对齐、点得开；再 `push --digest`、`live`。
6. 清工作区：`python3 skills/action/scripts/patrol.py clean site-leftovers --keep .temp/`。worker 的临时目录 12-31 已经清了。
7. 事项 163 结案，报用时（立契约 06:04 到合并）和花费（公开价折合 31.20 美元，契约上限写的 30）。剩下的 8 处在事项 165。
