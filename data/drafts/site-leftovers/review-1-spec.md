照 /Users/cm.huang/.orca/bots/attention/.claude/agents/reviewer.md 的评法评，这是第 1 轮。只读：除了下面那个 JSON 文件，什么都不写、不改、不提交。限时 15 分钟。
目标：线上 Wiki 和 README 的 7 处小毛病修好，别的页面跟现在一样。哪 7 处、怎么算好，照任务书 /Users/cm.huang/.orca/bots/attention/data/drafts/site-leftovers/design.md
不做：不换图标，不改架构图，不动 corpus/ 和 docs/research/ 的正文，不升级依赖，不顺手重构，不发布网站
清单：
1. 宽 32、不在图标目录里的图（论文《Code as Agent Harness》那两张） | 点一下、按 Enter 都打开大图，能用 Tab 走到
2. 图标目录 /data/brand/faculties/ 里的图，写了宽、没写宽、带 style 三种 | 都是行内小图，点了不放大，宽高和 style 原样带上
3. 宽写成 30%、abc、空的 | 不报错，照普通图处理
4. 首页、文章、图谱、「没找到」几种页面 | 每页有且只有一个 id="wiki-main"，是 <main>，接得住焦点
5. 标题开头放图：markdown 写的、带替代文字的、用 <img> 写的，后面都跟普通空格 | 目录的锚点跟 rehype-slug 给正文标题的 id 一样，目录显示的字前后没有空格
6. 只有图没有字的标题、两个一样的标题 | 不报错，后面标题的锚点照样对得上
7. docs/concepts 下全部说明页的标题 | 目录锚点跟正文 id 一个不差
8. 代码里的 [x](y)、![alt](src)、[Exp 1]: z：三个反引号、波浪线、套在列表里、没写结尾的代码块，还有行内代码 | 一个字不变
9. 同一篇里代码外的链接和图，链接文字里带行内代码的也算 | 照旧改写
主会话另加的一处，不在任务书和清单里，一起看：有高亮的代码块，右上角的语言标签原来写成「HLJS BASH」，改成只写「BASH」；没写语言的不出标签，mermaid 等另有处理的照旧。
已报主人、这一轮不修的：无
改动：/Users/cm.huang/.orca/bots/attention/data/loops/site-leftovers/round-01/diff.patch
验收输出：/Users/cm.huang/.orca/bots/attention/data/loops/site-leftovers/round-01/check.log、/Users/cm.huang/.orca/bots/attention/data/loops/site-leftovers/round-01/red.log（red.log 是换回旧代码跑的那遍）。可能还没写完，不等它，先看改动
要看上下文就读 worktree /Users/cm.huang/orca/workspaces/maxwell/site-leftovers。在里面跑测试可以，别往里写文件；网页用隔离的 Playwright，不开主人的 Chrome。不读 .env 和密钥文件，全仓搜索用 `git grep … -- ':!*secrets.*'`。

判断目标有没有真的达到。留意：只把症状盖住、把测试改松、写死返回值、顺手改了无关的东西。
把结果写到 /Users/cm.huang/orca/workspaces/maxwell/site-leftovers/.temp/review-1.json，只放一个 JSON，字段照下面这份，一个不能少，内容换成你的：
{"goal_met": false, "score": 70, "findings": [{"level": "必改", "where": "src/search.ts:42", "what": "输入法还在选字时按 Esc，用户没打完的字也被清掉", "proof": "跑出来的", "evidence": "pnpm exec vitest run tests/unit/search.test.ts 打出 expected '你好' to be ''", "same": "src/filter.ts:18"}, {"level": "原来就有", "where": "src/search.ts:7", "what": "搜索词里带 % 时，用户搜不到结果", "proof": "读出来的", "evidence": "const q = decodeURIComponent(raw)", "same": "无"}], "evidence": "check.log 第 12 行 3 passed；选字时按 Esc 这一种没测到", "lesson": "动键盘事件，先想输入法"}
level 只写 必改、可不改、原来就有；proof 只写 跑出来的、读出来的；where 写 文件:行号；same 写全仓搜过的同类位置，没有就写无；没有意见，findings 写 []；goal_met 是 false 的至少要有一条必改。
