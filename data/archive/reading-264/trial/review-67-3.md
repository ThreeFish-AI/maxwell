🛡️ 护道人 · 评审：精读的源稿对账换成剪单子读一遍，最后一版能不能合，第 3 轮。
照 /Users/cm.huang/.orca/bots/attention/.claude/agents/reviewer.md 的评法评。只读：除了下面那个 JSON 文件，什么都不写、不改、不提交。限时 6 分钟，到点有几条写几条。
目标：精读的源稿对账改成脚本把每句引的原文剪到一起、一个核对员读一遍、只报有问题的句子；脚本不悄悄出错
不做：§9「已知缺口」里的机器核对这一版不补；核对员能抓出几句我另外在量，这轮不评；口径换成说错、说满、说没有三条是定了的，只看各处说法对不对得上
清单：
1. 第 2 轮 2 条必改，和第 3 条里「对的句子被拦下」 | 照复现再跑一次，都好了
2. 修的时候带出来的新毛病 | 没有悄悄放过、没有把对的句子报错
改动：只看 /Users/cm.huang/.orca/bots/attention/data/loops/gl-source-check/round-03/since.patch（第 2 轮以后的，里面带着合进来的 main：ci、_evals 那几个文件不看）。整份在同目录 diff.patch，要对照再翻
上一轮的意见和结果：
1 必改（跑出来的）skills/arsenal/guided-learn/evals/scripts/source_packet.py:379：覆盖表去向写「文首」「注」时（source-reading.md:222 明写这类单元并入文首批），现在从悄悄丢掉改成永远过不去：写「文首」报对不上、退出码 1；照提示改成 §0 又报「草稿里找不到 §0」（section 只认带编号的标题），只能改成「不讲」。去向里带个数字的（如「正文 注 2」）更糟：没写 § 也被兜底当成 §2，这一行悄悄贴到不相干的节里、对不上 0。第 7 条只修了「不丢」，没给出走得通的写法 → 修了
2 必改（跑出来的）skills/arsenal/guided-learn/evals/scripts/source_packet.py:305：第 6 条只修了机械核对这一半：--check 拿整行核了，单子里的原文仍在第 420 字截断，核对员照旧看不到后半截。Checker 口径（source-reading.md:462）还是「贴了原文的只按贴出来的原文判」、又只有「没有行号锚点」才许写原文不够，数字落在后半截的对的句子，核对员只能报数字不符或出处对不上。真单子里截断行很多 → 修了
3 可不改（跑出来的）skills/arsenal/guided-learn/evals/scripts/source_packet.py:273：「只写了快照没写行号」把对的句子拦下：出处里有行号、同时又提了另一份不带行号的快照（图表快照 `S0-figs Figure 1`）也算对不上，退出码 1，提示让人改成 S0-figs L<行号>，图表清单没有这个写法。按「带着对不上不得派发」，整张单子发不出去 → 修了
4 可不改（跑出来的）skills/arsenal/guided-learn/evals/scripts/source_packet.py:288：第 3 条只修了「文件不存在会报」这一半：出处只写 `实测：logs/x.txt` 没写哪一条（第 1 步给的写法），整份日志贴进单子，--check 把全文都算所引，句子里的数字只要在日志任何地方出现就过 → 不重要：记进长尾清单
5 可不改（跑出来的）skills/arsenal/guided-learn/evals/scripts/source_packet.py:71：新加的连写只认顿号、逗号、分号后面带 L 的写法：第二个行号不带 L 的（`S0 L3+12`、`L10 和 12`、`L10/12`、`L10；12`、`L10 及 12`）悄悄只贴第一个行号，对不上 0、退出码 0；反过来 `S0 L10，3 处合写` 把说明里的 3 当成行号贴出来 → 不重要：记进长尾清单
6 可不改（跑出来的）skills/arsenal/guided-learn/references/source-reading.md:223：第 8 条改了一半：命令不再写死仓库路径，但 $L 是相对路径时（文档开头写 `$L`＝`.temp/<topic>-lab/`）站在技能目录下跑，$L 指到技能目录里，退出码 2 → 不重要：记进长尾清单
整套自检我跑过是过的，别重跑，要证实哪条意见就只跑那一条。要看上下文就读 worktree /Users/cm.huang/orca/workspaces/maxwell/gl-source-check。
必改只收三种：照着做走不通；悄悄出错、丢数据或泄露；弄坏原来好的。别的写可不改。
把结果写到 /Users/cm.huang/orca/workspaces/maxwell/gl-source-check/.temp/review-3.json，只放一个 JSON，字段一个不能少：
{"goal_met": false, "score": 70, "findings": [{"level": "必改", "where": "文件:行号", "what": "什么情况下会怎样", "proof": "跑出来的", "evidence": "命令和输出", "same": "无"}], "evidence": "看了什么、什么没测到", "lesson": "一句"}
level 只写 必改、可不改、原来就有；proof 只写 跑出来的、读出来的；没有意见 findings 写 []；goal_met 是 false 的至少要有一条必改。
