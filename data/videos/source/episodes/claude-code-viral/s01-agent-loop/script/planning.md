成本档位: 正集（中英双语算一项高成本要素；动画复杂度常规，时长窗 3 到 5 分钟，只有这一项，不触发大集）
渲染引擎: remotion（R3；回退 无）

# 策划案：AI 会写代码，为什么还要你替它按回车？（v3，口播和画面都重做）

> 画面照[手册画面表里 s01 那一行](../../../../series-assets/claude-code-viral/README.md#s01)拍，动手前先读那一行，再读手册第 5 节「主人否过的画法」。要换拍法，先改手册，再改这里。
>
> 口播是 v5 稿：主人 2027-01-01 点过头，核稿后改的三句（第 7 节）当天也点过；钩子是主人 12-30 定的 H2；标题、封面各有候选，选定项仍是自动选定（待人工复核）。每句话的出处在第 7 节。开头两行是机器读的声明，渲染引擎按双语规则 R3 判定（出英文版，HyperFrames 没测过双语）。

## 1 定位表

**这集给用 AI 写过代码、没看过里面怎么转的人看，看完能用一句话说出 Harness 是什么：模型外面那一整套，管给它看什么、让它能动什么、哪些得先问你、什么时候停。**

| 项 | 值 |
|---|---|
| 平台 | B 站 / YouTube 科技区，横屏 1080p30 |
| 时长目标 | 硬窗 3 到 5 分钟（[pipeline.toml](../pipeline.toml) 的 `target_minutes`），目标 3 到 4 分钟；[逐字稿](./narration.md) 中文 44 句 1108 字，[英文稿](./narration.en.md) 44 句 640 词，配音实测含停顿中文 3 分 44 秒、英文 3 分 37 秒 |
| 形态 | 中文是主人本人的克隆声音（2027-01-01 点名，一句话配一次），英文是 edge 预置音色；Remotion 里跑的 three.js 三维画面（[系列共用的画风](../../../../series-assets/claude-code-viral/README.md)，主人 12-31 定的），无真人，BGM 留空轨 |
| 语言 | 中文主稿是唯一事实源；英文译稿按句 id 一对一对齐，窗口单独声明，也是 3 到 5 分钟 |
| 受众 | 用 AI 写过代码、没看过里面怎么转的人；不预设机器学习背景，「终端」「命令」都在画面上演给他看 |
| 核心内容范围 | 课程第 1 章 Agent Loop，加上官方对 Harness 的定义：光有模型会怎样、外面那一整套管哪四件事、最里面那个循环怎么转、你换到了什么位置。后面 16 章的机制只在 p4-02 点到名字 |
| 开场 | 冷开场，首句「这是 XXX」，不带系列片头，不设下期钩子 |
| 成本档位 | 正集，量级见本节末尾 |

语速写进 `pipeline.toml`，都含停顿、不算片头片尾的静音：中文 300 字/分，是本人声音配完整片折算的，同一份稿子用 edge 念是 279 字/分；英文 180 词/分，按 edge 样音定，整片折算 179 词/分，对得上。停顿照 [timing.json](../video/src/timing.json)：句间 0.32 秒，幕间再加 0.9 秒。

**观众最可能追问的三件事，片子都要接住：**

1. Harness、Claude、Agent 三个词什么关系。P2 先把 Claude 放到正中，再把外面四样一件件指给他看，最后一句说清：两样合起来才是 Agent。
2. 它凭什么知道下一步干什么。P3 拿同一句话转三圈：每圈都把整份对话重新交过去，结果没送回来，它连跑哪个文件都不知道。
3. 它会不会乱来，我还能管什么。p2-06 先说有些事得问你，p3-12、p3-13 交代最小的一版不问、还够得着文件夹外面，p4-06、p4-07 落到你手上的两样：点头和 Esc。

**制作量级**（MacBook Air M4，24 GB）：

| 环节 | 量级 | 依据 |
|---|---|---|
| 配音 | 中文一句半分钟上下，整片 47 句 26 分钟；英文几十秒 | 中文在本机克隆，改哪句只重配哪句；英文走 edge |
| 分镜 | 5 幕 14 拍，一拍一镜 | [分镜表](./storyboard.md)的句区间和逐字稿的拍一一对应 |
| 场景与动画 | 最花时间的一项 | 托盘那张桌子写一遍，十二镜共用，每镜只写时刻表 |
| 渲染 | 中文 6720 帧 41 分钟，英文 6518 帧 36 分 37 秒；改了按 Esc 那一下，只重渲 161 帧，2 分 12 秒 | 并发 3，机器上还有别的活，每秒 2.7 和 3.0 帧；空着时每秒 3.7 帧，[手册第 6 节](../../../../series-assets/claude-code-viral/README.md)量过 |
| 抽帧 QA | 机器查一版一两分钟，人看一遍草片 | `qa --check`、`frames.py`，再每 8 帧抽一张从头看 |

## 2 叙事策略

**全片一句话：模型还是那个 Claude，能自己把活干完，是因为外面多了一整套 Harness；你从替它按回车的人，变成点头和喊停的人。**

### 主线是一个回车键，道具是一只托盘

回车键从头串到尾：p0-01 你亲手按下去，p3-05 和 p3-09 没人碰、它自己按了两次，p4-07 你手边换成了 Esc。片名问的是它，答案也落在它身上。

托盘管的是「谁归谁」：四边一道浅边，正中是 Claude，边里面除了 Claude 都算 Harness，你站在边外面。口播一个字都不提托盘，观众自己看得出来。边只划归谁管，不表示东西在哪台机器上，模型其实跑在云端。

**类比只用一个「中间人」**，说的就是你来回搬的那个位置，p2-01 把它换成程序。不说模型长手、不说大脑，也不另造新比喻。

### 钩子选 H2：痛点开场，用过的人第一句就认出自己（五条候选）

| # | 类型 | 中文首句 | 英文首句 | 留存逻辑 | 主干关联 | 抛出的引子 | 状态 |
|---|---|---|---|---|---|---|---|
| H1 | 反直觉 | 这是一个会写代码的 AI，可它连回车都按不了。 | This is an AI that writes code, yet it cannot press Enter. | 「会写代码」和「按不了回车」贴在一起，5 秒内有一个反差 | P1 的头一条事实 | 替它按回车的是谁 | 候选 |
| H2 | 痛点 | 这是你用 AI 写代码时最烦的一步：它给命令，你复制、粘贴、回车，再把结果贴回去。 | This is the most tedious step of coding with AI: it hands you a command, and you copy, paste, press Enter, then paste the output back. | 用过的人当场认出自己 | 就是 P1 你搬的那两趟 | 同一个 Claude，凭什么换个地方就不用你搬 | ★ 选定（主人 12-30 定） |
| H3 | 误会 | 这是一个误会：Agent 会自己动手。模型从来动不了手，动手的是它外面一个循环。 | This is a misconception: that an agent acts on its own. A model never lifts a finger; what acts is a loop around it. | 先替观众说出直觉，再推翻 | P1 和 P3 | 这个循环长什么样 | 候选：比痛点开场多绕一步 |
| H4 | 极简 | 这是让 AI 自己动手的全部代码：三十来行，一个循环。 | This is all the code it takes to make an AI act on its own: about thirty lines, one loop. | 数字小得反常 | P3 的结论放在开头 | 三十来行凭什么够 | 候选：只讲到最里面那一圈 |
| H5 | 悬念 | 这是一次被悄悄丢掉的工具调用：循环以为模型说完了，其实模型正要动手。 | This is a tool call dropped without a word: the loop thinks the model is done, while the model is asking to use a tool. | 出了一个事故，想知道谁丢的 | 这一版不讲收尾标记，接不上 | 标记为什么靠不住 | 弃选 |

H2 抛出的问题由 p0-03 接住（「为什么这回就能自己跑完」），p0-04 马上给答案，名字叫 Harness。一问一答都在前 27 秒里。

### 先全貌，再最里面那一圈，最后回到你

- **为什么这个顺序**：先让观众看见没有 Harness 时有多麻烦（P1），再看它补上了什么（P2），这时推近到最里面的循环（P3），他知道自己在看整套里的哪一样。反过来先讲循环，外行会以为 Agent 就是那三十多行。
- **为什么换例子**：「看看文件夹里有什么，再把里面的程序跑一遍」，第二条命令要看了第一条的结果才写得出来，所以「结果得送回去」这件事不用解释，演一遍就懂。
- **记忆点**（中文版的时间，英文版前一分钟只早几秒，到结尾早 25 秒上下）：0:03「最烦的一步」；0:17「为什么这回就能自己跑完」；0:23「行话叫 Harness」；1:03「你都在当中间人」；1:40「就是 Harness」；2:01「三十多行代码就够」；2:22 回车键自己按下去；2:45「Hello World」；2:57「没有，就停」；3:33「造的就是外面这一套」；3:52「按一下就停」。

### 标题暂定 T1：问的就是这一集答的事（三条候选，待人工复核）

| # | 标题（中文） | 标题（英文） | 封面主标 | 封面副标 | Cover main | Cover sub | 状态 |
|---|---|---|---|---|---|---|---|
| T1 | AI 会写代码，为什么还要你替它按回车？ | Your AI Writes Code. So Why Are You Still Pressing Enter? | 连回车都按不了 | AI 助手到底怎么动的手 | It Can't Even Press Enter | How AI coding agents actually get things done | ★ 自动选定（待人工复核） |
| T2 | Agent 的真相：一个模型，加三十来行代码 | What an AI Agent Really Is: One Model, About Thirty Lines of Code | 三十来行 = 一个 Agent | 模型加一个循环 | 30 Lines = One Agent | A model plus one loop | 弃选：把整套 Harness 说小了 |
| T3 | 让 AI 自己动手的不是模型，是一个循环 | It Isn't the Model That Makes an AI Act. It's a Loop. | 动手的不是模型 | 是一个循环 | The Model Isn't Doing the Work | A loop is | 弃选：同上 |

封面没做。T1 的封面主标取自 H1 的说法，口播里没有这句，真要做封面时另拟。

## 3 视觉语言

**画风不在这里定。** 颜色、字号、灯光、镜头和固定角色全系列共用一份，规矩写在[手册](../../../../series-assets/claude-code-viral/README.md)，数值在 `look.json`；这一集没有自己的颜色，也不许有。这一节只写内容怎么落到那张桌子上。

| 官方定义里的 | 桌上是什么 | 第一次念到 |
|---|---|---|
| 模型 | 正中间那块印着 Claude 官方图标的白牌子，只会点头，不长手 | p0-03 |
| 整套 Harness | 带浅边的托盘，前沿挂一块写着「Harness」的牌子 | p0-04 |
| 上下文 | 对话记录窗口；每一圈把整份揭下来，做成一张卡递到 Claude 跟前 | p2-04 |
| 工具和执行环境 | 开着终端的笔记本；「能用的工具」单子，夹在递过去的卡上 | p2-05 |
| 权限 | 「允许运行吗？拒绝／允许」那张卡，立在 Claude 到电脑的线上，落下来就拦住 | p2-06 |
| 循环 | 绕成一圈的黑线，线皮上印着 `agent_loop` 的原句；箭头走就是接着干，停住就是停 | p2-07 |
| 你 | 鼠标指针，站在边外面 | p0-01 |

课程第 1 章自带的原理图 `agent-loop.svg`（提问、消息列表、大模型、有没有 `tool_use`、执行、结果追加回消息列表）对得上 P3 那一圈：消息列表是对话记录，菱形判断是最后弹出来的两块小牌子，追加那条虚线是前沿那段线。图只取结构，不照描。

**镜头跟着话走，念到谁就停在谁身上。** P0 三个机位，从回车键特写退到整只托盘。P1 先抽走托盘，再退到你来回搬的那张桌子。P2 从 Claude 落座到「管得住」一镜到底，四样东西挨个推近。P3 三圈也是一镜到底，两次推到回车键上。P4 先拉开看整套，再一样一个画面。最重的三下：p0-04 牌子滑到托盘前沿停住，p3-05 回车键自己沉下去，p4-07 你按下 Esc、整圈停住。

## 4 分幕结构表

| 幕 | 时间 | 主题 | 叙事要点 | 视觉锚点 | 前置概念 |
|---|---|---|---|---|---|
| P0 回车键 | 0:00–0:24 | 钩子和答案 | 最烦的一步是替它复制、粘贴、回车、贴回去；换成 Claude Code 就不用你搬，模型却还是同一个；差别在外面那一整套，叫 Harness | 你按下回车；托盘把东西全托住，你在边外；前沿挂上「Harness」 | 无 |
| P1 光有模型 | 0:24–1:01 | 缺口 | 把那一套拿掉：它写得出命令，跑不了，也看不见结果；只好你来回搬，每个来回你都在当中间人 | 托盘抽走；空终端光标在闪；计数器翻到 2 | 模型、命令 |
| P2 外面那一整套 | 1:01–1:48 | 定义 | 中间人换成程序；Claude 在正中，外面管四件事：给它看什么、让它能动什么、哪些得先问你、什么时候停；四件合起来是 Harness，再加模型才是 Agent | 四样东西一句推近一样；牌子翻成「Claude Code」 | 中间人、模型、终端 |
| P3 最里面那一圈 | 1:48–2:59 | 走查 | 循环三十多行就够；同一句话转三圈，整份对话每圈都重新交过去；有工具调用就接着转，没有就停；最小的一版不先问你，也动得了文件夹外面的文件，自己跑先备份 | `hello.py` 在两处亮同一个颜色；回车键自己按两次；箭头停住；批准卡的地方空着；线从纸箱里伸出来，够到外面那一沓 | Harness、循环、对话、工具调用 |
| P4 你换了位置 | 2:59–3:42 | 回扣和署源 | 循环不用改，往外面加工具、关卡、记忆；这门手艺叫 Harness 工程；你可以看着、走开、插话，手上留两样：点头和 Esc，点头要自己先设好；片尾署源 | 托盘里一样样添东西；你拨到「先问我」，再点「允许」；你按 Esc | Harness、循环、工具、Agent |

时间取自中文版配音实测，片头另有 0.6 秒静默，片尾 2 秒。各幕中文 24、37、47、71、42 秒，英文 25、35、44、72、39 秒。P3 最长，因为三圈各有各的新东西：第一圈看它怎么请人跑命令，第二圈看结果为什么要送回去，第三圈看它怎么停。

## 5 生产管线图

三层依次派生，源头只有一个：`script/narration.md`。英文版从中文主稿对齐译出，改了主稿，`check --lang en` 会点名没跟上的译句。

| 层 | 输入 | 产出 | 命令 |
|---|---|---|---|
| 文档层（单一事实源） | [narration.md](./narration.md)、[narration.en.md](./narration.en.md) | `narration.json`、`narration.en.json`、译稿基线锁、章节条数据 | `pipeline.py build` |
| 配音层 | `narration.json` | 逐句 mp3 和 `manifest.json`（每句实测时长） | `pipeline.py tts`，文案点头之后才跑；中英各一次 |
| 视觉层 | `manifest.json`、`timing.json`、`video/src/scenes/`、系列共用的 `video/src/look/` | `out/draft.mp4` 草渲，过了体检再 `out/final.mp4` | `look.py check`、`pipeline.py render`、`frames.py`、`pipeline.py qa` |

## 6 边界与不做的事

- **不讲看标记还是看内容。** 课程新版只剩一种判法：回答里有没有 `tool_use` 内容块。两种判法的差别写程序的人才用得上，外行听了只会更糊涂。
- **不讲权限、钩子、压缩、子 Agent 各自怎么实现。** 它们各有各的一集，这里只在 p4-02 用「工具、关卡、记忆」三个词带过。
- **不把「四件事」说成官方的分法。** 官方列的是工具、上下文管理、执行环境，外加权限、记忆和循环；归成四件是这一集自己归的，口播不说「官方说有四件」。
- **不把最小的一版说得比它安全。** 它拦的是五个字符串，不是权限系统，所以 p3-12 说「只拦几条最明显的危险命令」。光换个临时文件夹也不够，命令照样动得了外面的文件，所以 p3-13 接着叫人先备份。
- **正文里口播不点来源的名，片尾署源句点一次。** check_series 规则 7 对全系列执法；全片只有 p4-08「内容整理自开源课程 Learn Claude Code」点名，这一句和署源卡登记在工作区 `vibe-video.toml` 的 `[check_series.source_credit."s01-agent-loop"]` 里。许可信息只放卡面，不进口播。
- **活数据不进口播。** 行数、章节数、star 会变，口播只说「三十多行」，那是课程的原话，也跟钉死的提交里 `agent_loop` 的 31 行对得上。
- **不带系列片头，不设下期钩子，口播不出现别的集的标题和顺序词。** 这一集要能单独传播，换平台、换顺序都不用重配音。
- **不带 BGM。** 留空轨是 vibe-video 的缺省，这一集不另加。
- **渲染和发布有三个外部条件。** 渲染要一块像样的显卡，字体跟工程一起装；Remotion 对超过 3 人的公司要商业授权；中文是克隆声音，英文的 edge 是微软的在线语音，发布前看平台对合成语音的标注要求。

## 7 事实核对

核过两遍，都在 2027-01-01。第一遍是写稿的人自己逐句打开原文；第二遍是一位没参与写稿的，把中英 88 句逐句又核了一遍，点出 7 处。p3-13、p4-04、p4-06 三句中英都改了，另外 4 处判可不改，没动：p1-02、p2-07、p4-07，和 p3-07 的英文。课程钉在提交 `448c75b`，官方文档是当天的线上页面，两边都登记在[信源台账](../research/sources.toml)。没列的句子是过渡、提问和画面指引，没有要核的事实。

| 句 | 稿子里的说法 | 依据 |
|---|---|---|
| p0-02 到 p0-04，p2-02，p2-08 到 p2-11 | Claude Code 是 Harness，Claude 是里面的模型，合起来才是能干活的 Agent | [官方词汇表](https://code.claude.com/docs/en/glossary#agentic-harness)「Claude Code is the harness; Claude is the model inside it」；[课程总说明第 9 行](https://github.com/shareAI-lab/learn-claude-code/blob/448c75bb596917ad196cc1fb7558f459c5c50fdd/README-zh.md?plain=1#L9)「需要模型和 harness 缺一不可」，[第 133 行](https://github.com/shareAI-lab/learn-claude-code/blob/448c75bb596917ad196cc1fb7558f459c5c50fdd/README-zh.md?plain=1#L133)「Agent = 模型(LLM) + 泛化的操作环境(Harness)」 |
| p1-03，p1-04 | 写得出命令，写完就停；光有模型只会回文字，跑不了，也看不见结果 | [第 1 章第 16 行](https://github.com/shareAI-lab/learn-claude-code/blob/448c75bb596917ad196cc1fb7558f459c5c50fdd/s01_agent_loop/README.zh.md?plain=1#L16)；[官方原理页](https://code.claude.com/docs/en/how-claude-code-works#tools)「Without tools, Claude can only respond with text」 |
| p1-05 到 p1-08 | 你手动跑、贴回去，每个来回都在当中间人 | 第 1 章[第 18 行](https://github.com/shareAI-lab/learn-claude-code/blob/448c75bb596917ad196cc1fb7558f459c5c50fdd/s01_agent_loop/README.zh.md?plain=1#L18)、[第 20 行](https://github.com/shareAI-lab/learn-claude-code/blob/448c75bb596917ad196cc1fb7558f459c5c50fdd/s01_agent_loop/README.zh.md?plain=1#L20)「每一个来回，你都在做中间层」 |
| p2-03 到 p2-07 | 外面管四件事：看什么、能动什么、哪些先问、什么时候停 | 官方词汇表同一条：工具、上下文管理、执行环境，加 permission gating 和 the loop；归成四件是本集归的 |
| p3-01 | 最里面是一个循环，三十多行就够 | [第 1 章第 116 行](https://github.com/shareAI-lab/learn-claude-code/blob/448c75bb596917ad196cc1fb7558f459c5c50fdd/s01_agent_loop/README.zh.md?plain=1#L116)；[代码第 96 到 126 行](https://github.com/shareAI-lab/learn-claude-code/blob/448c75bb596917ad196cc1fb7558f459c5c50fdd/s01_agent_loop/code.py#L96-L126) |
| p3-03 | 整份对话连同工具单子一起交过去 | [第 1 章第 47 行](https://github.com/shareAI-lab/learn-claude-code/blob/448c75bb596917ad196cc1fb7558f459c5c50fdd/s01_agent_loop/README.zh.md?plain=1#L47) |
| p3-04，p3-07 | 它想动手，就回一个工具调用，由外面去跑 | 第 1 章第 116 行「模型负责决策，harness 负责执行」；[官方词汇表 Tool](https://code.claude.com/docs/en/glossary#tool) |
| p3-05，p3-06 | 结果写回对话；模型自己不记得上一圈，所以每次交整份 | [第 1 章第 82 行](https://github.com/shareAI-lab/learn-claude-code/blob/448c75bb596917ad196cc1fb7558f459c5c50fdd/s01_agent_loop/README.zh.md?plain=1#L82)；[官方接口文档](https://platform.claude.com/docs/en/build-with-claude/working-with-messages)：接口不存状态，每次都发完整历史 |
| p3-08 | 没把结果送回来，它不知道该跑哪个文件 | 从上面两条推出来的，不是原话；稿子只说「不知道」，不说「猜不到」 |
| p3-10，p3-11 | 有工具调用接着转，没有就停 | 第 1 章[第 32 到 33 行](https://github.com/shareAI-lab/learn-claude-code/blob/448c75bb596917ad196cc1fb7558f459c5c50fdd/s01_agent_loop/README.zh.md?plain=1#L32-L33)、[第 56 行](https://github.com/shareAI-lab/learn-claude-code/blob/448c75bb596917ad196cc1fb7558f459c5c50fdd/s01_agent_loop/README.zh.md?plain=1#L56) |
| p3-12，p3-13 | 只有一个工具，不先问你，只拦几条；自己跑找个临时文件夹，要紧的先备份，它也动得了文件夹外面的文件 | 代码[第 68 行](https://github.com/shareAI-lab/learn-claude-code/blob/448c75bb596917ad196cc1fb7558f459c5c50fdd/s01_agent_loop/code.py#L68)只列了 `bash`，[第 81 行](https://github.com/shareAI-lab/learn-claude-code/blob/448c75bb596917ad196cc1fb7558f459c5c50fdd/s01_agent_loop/code.py#L81)列了五个要拦的字符串，[第 85 行](https://github.com/shareAI-lab/learn-claude-code/blob/448c75bb596917ad196cc1fb7558f459c5c50fdd/s01_agent_loop/code.py#L85)把整条命令交给系统去跑，只定了从哪个目录开始，没有限在里面；[第 1 章第 122 行](https://github.com/shareAI-lab/learn-claude-code/blob/448c75bb596917ad196cc1fb7558f459c5c50fdd/s01_agent_loop/README.zh.md?plain=1#L122) |
| p4-01，p4-02 | 循环不变，往外面加工具、关卡、记忆 | 第 1 章第 116 行「循环本身始终不变」；课程总说明第 133 行「循环永远不变。工具在变。知识在变。权限在变」 |
| p4-03，p4-04 | 这门手艺叫 Harness 工程；训练 Claude 这样的模型是少数公司的事，大多数人造的是外面这一套 | 课程总说明[第 47 行](https://github.com/shareAI-lab/learn-claude-code/blob/448c75bb596917ad196cc1fb7558f459c5c50fdd/README-zh.md?plain=1#L47)、[第 49 行](https://github.com/shareAI-lab/learn-claude-code/blob/448c75bb596917ad196cc1fb7558f459c5c50fdd/README-zh.md?plain=1#L49)「这是我们大多数人在做的事」、[第 71 行](https://github.com/shareAI-lab/learn-claude-code/blob/448c75bb596917ad196cc1fb7558f459c5c50fdd/README-zh.md?plain=1#L71) |
| p4-05 | 可以看着，可以走开，随时插话 | [官方词汇表 Agentic coding](https://code.claude.com/docs/en/glossary#agentic-coding)「while you watch, redirect, or step away」 |
| p4-06 | 要紧的事，记得设成先问过你 | 得自己设：[官方权限模式页](https://code.claude.com/docs/en/permission-modes)「auto mode is the built-in starting permission mode for interactive terminal and VS Code sessions」；设得到：[官方权限规则页](https://code.claude.com/docs/en/permissions#manage-permissions)「Ask rules prompt for confirmation」，在 auto 模式下也照样先问；[课程总说明第 79 行](https://github.com/shareAI-lab/learn-claude-code/blob/448c75bb596917ad196cc1fb7558f459c5c50fdd/README-zh.md?plain=1#L79)「对破坏性操作要求审批」 |
| p4-07 | 按一下 Esc 就停，再换个方向 | [官方原理页](https://code.claude.com/docs/en/how-claude-code-works#interrupt-and-steer)「Press `Esc` to stop Claude immediately……waits for your next instruction」 |

今天没有对不上的。以后最先松的会是三处：课程第 1 章要是加了权限或第二个工具，p3-12 就不对了；Claude Code 要是又改成默认先问，p4-06 的「记得设成」就多余了；要是换了停下来的按键，p4-07 和片尾前那个键帽得重录重拍。

画面上的 `ls`、`python hello.py`、`hello.py  notes.txt`、`Hello, World!`、「先别动 notes.txt」是本集举的例子，不是哪次实跑的记录；p4-06 那条「自动｜先问我」的拨片是画出来给外行看的，Claude Code 里没有长这样的开关，对应的是权限规则里的 `ask`；线皮上的代码、`bash` 等五个工具名、`rm -rf /` 是课程代码里的原句。
