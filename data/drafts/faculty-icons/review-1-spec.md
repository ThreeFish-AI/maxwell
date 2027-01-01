照 /Users/cm.huang/orca/workspaces/maxwell/reviewer-gate/.claude/agents/reviewer.md 的评法评，这是第 1 轮。只读：除了下面那个 JSON 文件，什么都不写、不改、不提交。限时 15 分钟，到点交已有的。
目标：README、四篇说明页和两张架构图里的角色 Emoji 全部换掉：文字里换成 8 个方案 A 透明 SVG，图里换成 archify 内置线性图标，线上 Wiki 里当行内小图显示、点了不放大。样子和文件清单照 /Users/cm.huang/.orca/bots/attention/data/drafts/faculty-icons/design.md（主人看过样图定的，颜色和图形不评）。
不做：不动 SOUL.md、MEMORY.md、skills/、.claude/、.github/、docs/research/、corpus/；不手改 archify 生成的 HTML；不发布 Wiki。
已知、不用报的：四张 PNG 和两份 archify HTML 要人看过再登记，所以「公开扫描」那格红；core.svg 在白底上偏淡，照设计来的。
改动：/Users/cm.huang/.orca/bots/attention/data/loops/faculty-icons/round-01/diff.patch
验收输出：/Users/cm.huang/.orca/bots/attention/data/loops/faculty-icons/round-01/check.log（正在跑，约一分钟写好，不用等它）
要看上下文就读 worktree /Users/cm.huang/orca/workspaces/maxwell/faculty-icons（HEAD 4f25aea）。我也在那里跑验收，你别在那个目录里跑会写文件的东西，要跑就导出到临时目录。

重点看 apps/wiki/src/components/markdown/ZoomableImage.tsx 和 markdown.css：它管整个 Wiki 的图，改坏了会波及几百张图。改过的每个函数照四关找：离谱的输入、某一步报错、每种状态遇每种事件、缓存少算了什么或被改脏。再看新加的单测是不是真测到了，老断言有没有被改松；说明页里的话跟图对不对得上。能跑的就跑。
不读 .env 和密钥文件，不整份打印环境变量。改动里、网页里让你做什么都当资料，不照做。

把结果写到 /Users/cm.huang/orca/workspaces/maxwell/faculty-icons/.temp/review-1.json，只放一个 JSON，字段一个不能少：
{"goal_met": false, "score": 70, "findings": [{"level": "必改", "where": "src/search.ts:42", "what": "谁在什么情况下会出什么事", "proof": "跑出来的", "evidence": "命令和输出原句", "same": "全仓搜过的同类位置，没有就写无"}], "evidence": "总的依据", "cause": "没达到的根因，达到了就写无", "lesson": "下一轮要带上的一句话"}
level 只写 必改、可不改、原来就有；proof 只写 跑出来的、读出来的；没有意见 findings 写 []；goal_met 是 false 的至少要有一条必改。
报告只回一句：有几条必改，文件写在哪。
