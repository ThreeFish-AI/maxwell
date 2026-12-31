# 为什么这样写日报、周报和更长的报告

从主人的另一个 Bot 搬来，2026-12-31 按 Maxwell 的记录和两条定时改过。字段和步骤在 [report.md](report.md)，这里只讲为什么。

## 要回答的四个问题

做成了什么、上次说的兑现没有、接下来做什么、哪里要主人动手。读的人只有主人一个，所以按「读完能不能做决定」来排，不按我干活的先后排。

主人提过四条要求：凸显重点、模块化、可量化、可视化，并且能合并成月报、季报、年报。看过样子以后又定了两条：网页按分类收进几个页签，不要那么长；简报和例行检查收进同一份，不另发一条。

## 做法和依据

| 做法 | 依据 | 落在哪 |
| --- | --- | --- |
| 日报看进展、改计划，周报看结果、调方向，复盘改做法，三件事分开 | Scrum 把每日例会、评审、回顾定成三个目的不同的活动 [1] | 只有周报以上有「复盘」 |
| 上次的计划一条不漏地交代 | 盯进度能帮人达成目标（138 项研究，d = 0.40），写下来、说给别人听时效果更大 [2] | `check()` 按原话对，少一条不让存，点名是哪一条 |
| 计划写成「什么时候 → 做什么 → 做成什么样算完」 | 事先写明何时何地怎么做，比只说想做更容易做到（94 项研究，d = 0.65）[3] | `check()` 查三段齐不齐、日子是不是真有的 |
| 数字先取流动的四样：在手的、做完的、最久的、一件要多久 | 看板指南规定这四个指标必须跟 [4] | `count()`，从账本里算，不手填 |
| 每条关键结果写「从多少到多少，目标多少」，还要有凭据 | Google 的 OKR 指南：关键结果要能量、容易用一个数字打分，完成的证据要拿得到、找得着 [5] | `check()` 查 `metric` 和 `proof`；没有数字要说明为什么 |
| 能相加的数和不能相加的数分开 | 有些数能跨时间相加，余额类的不能，比率完全不能，要用底下的明细重算 [6] | `numbers()`：做完、合入、花费按时间重新数；手上的、最久的、中位数按那一段重算 |
| 第一段就是结论 | 美军公文规定要点放在最前面 [7] | `check()` 查 `headline` 只有一段、120 字以内 |
| 首屏只放结论、要主人定的、六个数和关键结果 | 仪表盘的定义：达成目标最需要的信息，放在一屏里，一眼能看完 [8] | 「总览」页签；明细在别的页签里 |
| 数字旁边带小图 | 一个数放进它的来龙去脉里才有意义，字词大小的小图就够 [9] | 六个数里能按天数的三个 |
| 分成几个页签，名字一两个词，最要紧的放默认那个 | 页签适合能分组、每组能单独看的长内容；越少越好；没打开的容易没人看；要对照着看的不要拆开 [10] | `tabbed()`；「接下来」和「上次说要做的」放在同一个页签 |
| 页签能用键盘走 | W3C 给的写法：左右键换页签，走到就打开，前提是内容已经在页面里 [11] | 左右键、Home、End；浏览器里搜字会自动翻到那一页；打印和不能跑脚本时几块依次全显示 |

[2] 和 [3] 研究的是人，不是 Agent。用在这里是因为管的是同一件事：计划留了字据、有人看，就不会悄悄丢掉。

## 跟简报、每周例行怎么并

- **简报只指过去，不抄一份。** `brief.py` 照旧采集、检查、登记，登记过的那份由 `report.py` 在存的时候读进来排版。JSON 里只有一条路径，简报改一个字，重排就跟着变。代价是那份简报删了，旧日报的「外面的消息」也就空了。
- **没采到不卡住日报。** 两半各做各的：简报出不来，日报照出，写明没读到什么、报错是什么。
- **论文和体检各占一个页签，不并。** 论文是读的，体检是要动手的；并在一起，泄露会排在论文后面。泄露和严重告警另外提到总览最上面，页签上也标件数。
- **例行记录照旧单独存一份、照旧公开。** 每条的出处都在那里，周报只写结论，页签末尾指过去。两份给不同的人看：公开的那份能给别人核，本机这份写到没修的漏洞。
- **复盘就是「记忆和规矩」那一件。** 每条要指到一个这一段里真改过的文件，脚本查文件在不在、什么时候改的，查不了改得对不对。

## 取舍

- **材料从记录里收，不靠回忆。** 代价是没留记录的事会漏掉，所以平时做完要在事项上写一句。
- **数据是正本，全文、网页、聊天里那几句都从它排出来。** 三处不会各说各的。代价是草稿要填字段，比直接写一段话费事。
- **读不到就写「没读到」。** 每样各记自己读到哪一刻，没读到这一段的结尾，那几个数就不给，下次从断的地方补。读到了、样子不对的也算没读到：Orca 换版本改了字段名，会说清是哪一样，不会整份出不来。任务账本有一份坏了，返工和花费两样都不给：少一份的合计，看不出少了。
- **合并不靠读旧报告再总结一遍。** 数字从账本重新数，指标按「项目 + 名字」接起来，模型只管挑要紧的和写结论。所以指标名要一直不变，脚本每次把用过的名字列出来，但拦不住写的人换名字。
- **周报固定算到周日 10:00。** 补跑时也不把后面的算进来，不然两周的数字没法比。周中另要的一份不挪动这个窗口。
- **每次收材料各有各的草稿。** 周日例行先收材料、过一阵才填，中间主人在别的对话里问一句「这周做了什么」，两份各填各的，存成两份。只放一个草稿文件的话，后收的盖掉先收的，例行那份立的计划就没人再问。代价是 `save` 要写明存哪一份，没存的 7 天后清掉。
- **日报接着上一份日报或周报算，计划问的是上一份日报的。** 所以周一只说周日 10:00 以后的事，周五立的计划还会问到。另要过一份的，叠着的几份立的计划都问，不会因为后一份盖过前一份就没人问了。
- **没有新记录的工作日也出。** 外面的消息照样要看，空着的那半只写一句。
- **算作我做的，只认挂在我事项上的。** 同一个 GitHub 账号下还有主人自己和别的 Bot 的 PR，没挂的标 `[?]`，要核实才能写；可「合入的 PR」这个数把它们也数进去了。
- **事项先认 PR 的仓库，再认标题里的词。** 词会认错，没有 PR 的事又不多，错了改名单重跑就行。
- **花费的算法跟 `loop.py` 判上限的那一行一样，抄了一行过来。** 那边没有现成的函数可调，测试拿两边的结果对着，一边改了就会红。

## 参考文献

[1] K. Schwaber and J. Sutherland, *The Scrum Guide*, Nov. 2020. [Online]. Available: https://scrumguides.org/scrum-guide.html

[2] B. Harkin *et al.*, "Does monitoring goal progress promote goal attainment? A meta-analysis of the experimental evidence," *Psychological Bulletin*, vol. 142, no. 2, pp. 198–229, 2016, doi: 10.1037/bul0000025. [Online]. Available: https://eprints.whiterose.ac.uk/id/eprint/87431/

[3] P. M. Gollwitzer and P. Sheeran, "Implementation intentions," National Cancer Institute（94 项研究的合计出自两位作者 2006 年的荟萃分析，那篇要付费，读的是这份他们自己写的介绍）. [Online]. Available: https://cancercontrol.cancer.gov/sites/default/files/2020-06/goal_intent_attain.pdf

[4] J. Coleman, D. Vacanti *et al.*, *The Kanban Guide*, v2025.5, May 2025. [Online]. Available: https://kanbanguides.org/the-kanban-guide/

[5] Google re:Work, "Set goals with OKRs." [Online]. Available: https://rework.withgoogle.com/intl/en/guides/set-goals-with-okrs

[6] Kimball Group, "Additive, Semi-Additive, and Non-Additive Facts." [Online]. Available: https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/additive-semi-additive-non-additive-fact/

[7] U.S. Department of the Army, *Preparing and Managing Correspondence*, AR 25-50, Oct. 2020, para. 1-38b. [Online]. Available: https://www.armywriter.com/AR25-50.pdf

[8] S. Few, "Dashboard Design: Taking a Metaphor Too Far," *DM Review*, Mar. 2005. [Online]. Available: https://www.perceptualedge.com/articles/dmreview/dashboard_design.pdf

[9] E. R. Tufte, "Sparkline theory and practice." [Online]. Available: https://www.edwardtufte.com/notebook/sparkline-theory-and-practice-edward-tufte/

[10] E. Sunwall, "Tabs, Used Right," Nielsen Norman Group, Aug. 2024. [Online]. Available: https://www.nngroup.com/articles/tabs-used-right/

[11] W3C Web Accessibility Initiative, "Tabs Pattern," *ARIA Authoring Practices Guide*. [Online]. Available: https://www.w3.org/WAI/ARIA/apg/patterns/tabs/
