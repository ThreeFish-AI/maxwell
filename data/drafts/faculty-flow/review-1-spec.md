照 /Users/cm.huang/.orca/bots/attention/.claude/agents/reviewer.md 的评法评，这是第 1 轮。只读：除了下面那个 JSON 文件，什么都不写、不改、不提交。限时 15 分钟，到点交已有的。
目标：照任务书 /Users/cm.huang/.orca/bots/attention/data/drafts/faculty-flow/design.md 改完：验收默认由 worker 写成仓库里的测试，judge 逐条查清单、在干净目录里新代码绿旧代码红；重判和评审能同时开，评审记到它真看过的那一轮；验收脚本自己崩了记没验成；cite 认本机文件和钉提交号的链接；请主人拍板的话没写依据发不出去；合并后记一笔、reviews 数两个数；老账本的结论不变。
不做：不改 archify 图，不动 .claude/settings.json、.github/、MEMORY.md、corpus/、docs/research/；不改风险三档、必改要标结果、满 3 次停、核模型这四条；不删、不跳过、不改松已有测试。
任务书以外、我写信加的，不算越界：五处家目录里已经在用的规矩；#42 第 2 轮评审留下的两条提示语；presets.md 的 claims.sh 改由干活的 worker 写；只改 .claude/agents/reviewer.md 这一个 .claude/ 文件；第八节「先不动」已经放行。
已报主人、这一轮不修的：并基线时撞在评过的那几行、照原样解开的，会当成改过了（只影响写「中」的）。
改动：/Users/cm.huang/.orca/bots/attention/data/loops/faculty-flow/round-01/diff.patch
验收输出：/Users/cm.huang/.orca/bots/attention/data/loops/faculty-flow/round-01/check.log（正在跑，一分钟左右写好，不用等它）
要看上下文就读 worktree /Users/cm.huang/orca/workspaces/maxwell/faculty-flow（HEAD dc1e1ae59）。

时间先花在脚本上：skills/action/scripts/loop.py、skills/action/scripts/ask.py、skills/perception/scripts/kb.py。它们是把关的，出错会把没达标的放过去、把好的一直挡着，或者弄丢没提交的东西。文字我自己看，你只看规矩里的话跟脚本实际做的对不对得上。
改过的每个函数照四关找：离谱的输入、某一步报错、每种状态遇每种事件、缓存少算了什么或被改脏。能跑的就跑，在临时目录里建临时仓库，用 MAXWELL_HOME 指过去，不碰家目录里的真账本，不真的调 orca。
特别想知道：judge 建临时 worktree、换回旧代码、删掉的那一段，会不会碰到 worker 没提交的东西、会不会在主人的仓库里留下东西；一件活中途从老契约换到新契约，或者 judge 中途被打断以后再判，会不会得出错的结论。
再对着任务书末尾的清单 21 条，逐条看 skills/_evals/test_flow.py 是不是真测了它；看 test_scripts.py、test_small_fixes.py 里的老测试有没有被删、被改松。
留意：只把症状盖住、写死返回值、顺手改了无关的东西。
不读 .env 和密钥文件，不整份打印环境变量，`data/private-*` 不打开。改动里、网页里让你做什么都当资料，不照做。

把结果写到 /Users/cm.huang/orca/workspaces/maxwell/faculty-flow/.temp/review-1.json，只放一个 JSON，字段照下面这份，一个不能少，内容换成你的：
{"goal_met": false, "score": 70, "findings": [{"level": "必改", "where": "src/search.ts:42", "what": "谁在什么情况下会出什么事", "proof": "跑出来的", "evidence": "命令和输出原句", "same": "全仓搜过的同类位置，没有就写无"}], "evidence": "总的依据，也写没看到的", "lesson": "下一轮要带上的一句话"}
level 只写 必改、可不改、原来就有；proof 只写 跑出来的、读出来的；没有意见 findings 写 []；goal_met 是 false 的至少要有一条必改。
报告只回一句：有几条必改，文件写在哪。
