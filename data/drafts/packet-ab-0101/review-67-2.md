🛡️ 护道人 · 评审：精读的源稿对账换成剪单子读一遍，上次的 8 条毛病修好没有，第 2 轮。
照 /Users/cm.huang/.orca/bots/attention/.claude/agents/reviewer.md 的评法评。只读：除了下面那个 JSON 文件，什么都不写、不改、不提交。限时 6 分钟，到点有几条写几条。
目标：精读的源稿对账改成脚本把每句引的原文剪到一起、一个核对员读一遍、只报有问题的句子；脚本不悄悄出错
不做：§9「已知缺口」里的机器核对这一版不补；核对员能抓出几句、口径怎么写，我另外在量，这轮不评
清单：
1. 第 1 轮 8 条必改 | 每条照它的复现再跑一次，都好了
2. 修的时候带出来的新毛病 | 没有悄悄放过、没有把对的句子报错
改动：只看 /Users/cm.huang/.orca/bots/attention/data/loops/gl-source-check/round-02/since.patch（第 1 轮以后的）。整份在同目录 diff.patch，要对照再翻
上一轮的意见和结果：
1 必改（跑出来的）skills/arsenal/guided-learn/evals/scripts/source_packet.py:242：出处写「logs/x.txt 第 N 行」时贴错行：引的那一行不贴，贴的是后面别的行，退出码 0、对不上 0；引倒数第二行直接 IndexError。window 只回上下文的行号（从 1 数），这里又当成从 0 数的下标用。核对员会把对的句子报成出处对不上，错的也看不到原文 → 修了
2 必改（跑出来的）skills/arsenal/guided-learn/evals/scripts/source_packet.py:257：照 source-reading 第 1 步的写法 `S0 ¶3+¶12`、`S0 §2+S2 §4`、`S7 §3 · [8]` 写出处，脚本只认 L 行号，一行原文都不贴，写成「没有行号锚点」，退出码 0，末行的句数还不把它算进去。整张待核表照文档写，核对员就一句原文也看不到 → 修了
3 必改（跑出来的）skills/arsenal/guided-learn/evals/scripts/source_packet.py:162：出处只写 `实测：logs/…`（第 1 步给的写法）、没写哪一条时，日志文件不存在也不报，当成「没有行号锚点」放行；--check 里这样的句子写什么数字都过 → 修了
4 必改（跑出来的）skills/arsenal/guided-learn/evals/scripts/source_packet.py:409：--check 把上下各 2 行也算成「所引原文」，数字抄串到隔壁行照样过。榜单、价目表这种一行一个数的最容易中 → 修了
5 必改（跑出来的）skills/arsenal/guided-learn/evals/scripts/source_packet.py:411：英文句子末尾的数字后面跟着句号，对的句子也报 NUMBER MISS。第 4 步要求「没过的改到过为止」，这句就永远过不了，只能删掉或改坏 → 修了
6 必改（跑出来的）skills/arsenal/guided-learn/evals/scripts/source_packet.py:268：引的那一行超过 420 字就截断，--check 和核对员都看不到后半截：数字在第 420 字以后，对的句子过不了机械核对；口径又写明「贴了原文的只按贴出来的判」，核对员会误报 → 修了
7 必改（跑出来的）skills/arsenal/guided-learn/evals/scripts/source_packet.py:356：覆盖表的去向没有 § 号（文首、注）时，这个单元悄悄丢掉：标题照数，正文没有它，对不上 0。第 1 步写明这类单元要并入文首批 → 修了
8 必改（跑出来的）skills/arsenal/guided-learn/references/source-reading.md:223：第 2、4 步的命令写死 `skills/arsenal/guided-learn/evals/scripts/…`，只有站在 maxwell 仓库根目录才跑得到；这个 skill 装在 ~/.claude/skills/guided-learn，在别的项目里精读，走到剪单子就断 → 修了
9 可不改（跑出来的）skills/arsenal/guided-learn/evals/scripts/source_packet.py:57：编号不是「K 加数字」的行（K5a、U3）不进单子也不进 --check，不提示；改后表一行都没有也算过 → 不重要：记进长尾清单
10 可不改（跑出来的）skills/arsenal/guided-learn/evals/scripts/source_packet.py:299：草稿最后一个带编号的节，会把后面没编号的「## 参考」整段算进自己的落点，单子变长 → 不重要：记进长尾清单
11 可不改（读出来的）skills/arsenal/guided-learn/evals/scripts/source_packet.py:659：自测收尾删掉临时目录里所有 source-packet-*，两个工作区同时跑自测会互删夹具，偶尔变红 → 不重要：记进长尾清单
12 可不改（读出来的）skills/arsenal/guided-learn/evals/evals.json:15：验收条件还要求回执有 COUNTS 行和 COVERAGE 行，新流程的回执是一段话，照新流程做对了也判不过。I-345 写了还没动，§9「已知缺口」没列 → 不重要：记进长尾清单
整套自检我跑过是过的，别重跑，要证实哪条意见就只跑那一条。要看上下文就读 worktree /Users/cm.huang/orca/workspaces/maxwell/gl-source-check。
必改只收三种：照着做走不通；悄悄出错、丢数据或泄露；弄坏原来好的。别的写可不改。
把结果写到 /Users/cm.huang/orca/workspaces/maxwell/gl-source-check/.temp/review-2.json，只放一个 JSON，字段一个不能少：
{"goal_met": false, "score": 70, "findings": [{"level": "必改", "where": "文件:行号", "what": "什么情况下会怎样", "proof": "跑出来的", "evidence": "命令和输出", "same": "无"}], "evidence": "看了什么、什么没测到", "lesson": "一句"}
level 只写 必改、可不改、原来就有；proof 只写 跑出来的、读出来的；没有意见 findings 写 []；goal_met 是 false 的至少要有一条必改。
