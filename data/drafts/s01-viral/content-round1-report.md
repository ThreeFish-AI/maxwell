# 报告：claude-code-viral 第一集 s01-agent-loop 的内容层（停在审文案）

**结论**：内容层做完，停在「给用户看策划案和逐字稿」这一步。PR 是 https://github.com/ThreeFish-AI/maxwell/pull/27 （`s01-viral` 合进 `main`，两个提交 374ebcc、7030dcc，62 个文件），检查全绿（公开扫描、改了哪块、全部通过三项通过，其余按路径跳过），合并状态干净、没有冲突。没配音，没写分镜和场景，没渲染。标题、钩子、封面是自动选定的候选，等主人复核。

## 1 交了什么

- 集：`data/videos/source/episodes/claude-code-viral/s01-agent-loop/`，60 个文件。脚手架原样之外改了三处：`pipeline.toml`（时长窗 3 到 5 分钟、`narration.langs` 声明 zh 和 en、英文窗单独声明、`chars_per_min = 269`、`words_per_min = 180`、渲染引擎 remotion）、`video/src/design/theme.ts`（概念色 model `#8FA6FF`、loop `#F2B441`、result `#5CC9C0`，对底色对比度 8.2:1、10.3:1、9.5:1）、`video/package.json` 的 description。
- `data/videos/source/series.md` 加了新系列一节。`docs/.agents/issue.md` 登记了 I-281、I-282。
- 没进库的：`series.json`（本机文件，已追加第 5 个系列，和家目录原件的差别只有这一段）、`node_modules`、没有生成任何音频和渲染产物。
- `series.json` 里这一集的标题、状态都是自动选定的那一版，statusNote 写明「文案待用户审」。集条目没登记 `accents`，原因见第 11 节第 4 条。

## 2 预检

| 项 | 结果 |
|---|---|
| `pipeline.py doctor` | 退出码 0 |
| `pnpm install`（裸装） | 退出码 0，244 个包全部复用，`pnpm-lock.yaml`、`pnpm-workspace.yaml`、`package.json` 的 sha256 前后不变，宿主仓库没有被覆写的 lockfile。用的是机器上已有的 `/Users/cm.huang/Library/pnpm/bin/pnpm`（12.26.0）：PATH 上的 corepack 版本是 11.25.0，低于模板下限，没装也没升级 |
| `tsc --noEmit` | 退出码 0（TypeScript 5.9.3） |
| 渲一帧 | 没做。这一轮没有场景，渲染环境到写场景那一轮再验 |

**edge 语速实测**（rate `+4%`，逐句一条 mp3，走流水线同一条合成路径，停顿按 `timing.json` 的句间 0.32 秒、幕间 0.9 秒折算）：

| 语言 | 音色 | 样本 | 纯语音 | 含停顿 | 写进 `pipeline.toml` |
|---|---|---|---|---|---|
| 中文 | zh-CN-YunxiNeural | 11 句 259 字 | 294.9 字/分 | 269.3 字/分 | `chars_per_min = 269` |
| 英文 | en-US-AndrewNeural | 11 句 150 词 | 199.6 词/分 | 179.7 词/分 | `words_per_min = 180` |

样本只有 11 句，短句多的段落会偏慢：13 字的短句折合 223 字/分，34 字带 Python 的长句折合 386 字/分。

## 3 取证里要紧的发现

- 台账 10 条，`source_ledger.py verify` 受检 10、FAIL 0、WARN 0。网站上的 zh、en 两页都是站点轨那一版（按 `stop_reason` 判停），仓库 main 分支是新版（按回答里有没有 `tool_use` 块判停）。main 比旧钉多 4 个提交，s01 目录下没动，旧钉继续用。
- 分歧讲了两边，没砍，也没替上游补理由：README 给改判据的理由只有「不再追加空的结果消息」，流式迟到是附录里对 Claude Code 的说法，口播不把两件事连成因果。
- 行数：`agent_loop` 函数 main 分支 31 行、网站那版 29 行，口播说「三十来行」。1729 行、章节数、star 都没进口播。
- 源页原理图看了两轨两张，只差菱形里的判断句和 LLM 框末行；图只取结构，没下载。
- 玩具实验复算：基线 turns 10/10、executed 7；只看字段 turns 8/10、executed 5。判停其实发生在第 7 轮，Stop 钩子续了一次才在第 8 轮退出，口播说「走到第八轮就停了」。

## 4 钩子、三个要点、标题和封面

### 钩子选 H1：它最短，头一句就是主干事实（五条候选，待人工复核）

| # | 类型 | 中文首句 | 英文首句 | 留存逻辑 | 主干关联 | 抛出的引子 | 状态 |
|---|---|---|---|---|---|---|---|
| H1 | 反直觉 | 这是一个会写代码的 AI，可它连回车都按不了。 | This is an AI that writes code, yet it cannot press Enter. | 「会写代码」和「按不了回车」贴在一起，5 秒内有一个反差 | 就是 P1 的第一条事实 | 替它按回车的是谁 | ★ 自动选定（待人工复核） |
| H2 | 痛点 | 这是你用 AI 写代码时最烦的一步：它给命令，你复制、粘贴、回车，再把结果贴回去。 | This is the most tedious step of coding with AI: it hands you a command, and you copy, paste, press Enter, then paste the output back. | 用过的人当场认出自己 | 是 P1 的后半段，漏了「模型只会输出文字」 | 这个来回能不能交给程序 | 候选 |
| H3 | 误会 | 这是一个误会：Agent 会自己动手。模型从来动不了手，动手的是它外面一个循环。 | This is a misconception: that an agent acts on its own. A model never lifts a finger; what acts is a loop around it. | 先替观众说出直觉，再推翻 | 覆盖 P1 和 P2 | 这个循环长什么样 | 候选，次选 |
| H4 | 极简 | 这是让 AI 自己动手的全部代码：三十来行，一个循环。 | This is all the code it takes to make an AI act on its own: about thirty lines, one loop. | 数字小得反常 | P2 的结论放在开头 | 三十来行凭什么够 | 候选 |
| H5 | 悬念 | 这是一次被悄悄丢掉的工具调用：循环以为模型说完了，其实模型正要动手。 | This is a tool call dropped without a word: the loop thinks the model is done, while the model is asking to use a tool. | 出了一个事故，想知道谁丢的 | 是 P3，从最技术的一点开场 | 标记为什么靠不住 | 候选，弃选：外行要先懂循环才看得出事故 |

**选 H1 的理由**：它最短（21 字），头一句就把全片的主干事实说了，引子「替它按回车的是谁」正好由 P2 的循环来答。H3 先替观众说出直觉再推翻，比 H1 的反差多绕一步。H5 对写过程序的人最抓人，对没写过的是一道门槛。主人挑 H2 或 H3 的话，只换 P0 三句，P1 起不用动。

**三个要点**：模型没有手，只会输出文字；一个循环加两个信号就是 Agent，拿「列出目录里的 Python 文件」走两轮；循环什么时候停有两个版本，流式回答里标记可能晚到，只看标记会丢调用。核心概念先摆直觉再纠正：p1-01「你可能会觉得，AI 助手里的模型会自己动手」。

### 标题选 T1：和 H1 是同一个反差（三条候选，待人工复核）

| # | 标题（中文） | 标题（英文） | 封面主标 | 封面副标 | Cover main | Cover sub | 状态 |
|---|---|---|---|---|---|---|---|
| T1 | AI 会写代码，为什么还要你替它按回车？ | Your AI Writes Code. So Why Are You Still Pressing Enter? | 连回车都按不了 | AI 助手到底怎么动的手 | It Can't Even Press Enter | How AI coding agents actually get things done | ★ 自动选定（待人工复核） |
| T2 | Agent 的真相：一个模型，加三十来行代码 | What an AI Agent Really Is: One Model, About Thirty Lines of Code | 三十来行 = 一个 Agent | 模型加一个循环 | 30 Lines = One Agent | A model plus one loop | 候选 |
| T3 | 让 AI 自己动手的不是模型，是一个循环 | It Isn't the Model That Makes an AI Act. It's a Loop. | 动手的不是模型 | 是一个循环 | The Model Isn't Doing the Work | A loop is | 候选 |

T1 是提问式标题，和 H1 同一个反差，封面主标只有 7 个字，缩略图里读得出。T2 把结论放进标题，点进来的人是来核对的。T3 适合已经知道 Agent 这个词的观众。

## 5 文件路径

都在 `/Users/cm.huang/orca/workspaces/maxwell/s01-viral/data/videos/source/episodes/claude-code-viral/s01-agent-loop/` 下：

| 文件 | 是什么 |
|---|---|
| `script/planning.md` | 策划案，六节，头两行是成本档位和渲染引擎声明 |
| `script/narration.md` | 中文逐字稿 v3，唯一事实源 |
| `script/narration.en.md` | 英文译稿，句 id 一对一对齐 |
| `script/review/README.md` | 校验记录索引 |
| `script/review/4A-veracity.md` | ④A 真实性：✅ 52 · ⚠️ 4 · RISKY 0 · REWRITE 0 |
| `script/review/4B-accessibility.md` | ④B 易懂性：REWRITE 0，四道门全过 |
| `script/review/4C-translation.md` | ④C 译文保真：✅ 51 · ⚠️ 5 · RISKY 0 · REWRITE 0 |
| `script/review/5-prose-review.md` | ⑤ 成文评审三轮：8 处、1 处、0 处 |
| `script/review/5-change-log.md` | v2 到 v3 的改动表 |
| `research/gl-notes.md`、`research/sources.toml`、`research/source-archive/` | 冻结件、台账、字节副本 |
| `README.md`、`pipeline.toml`、`video/src/design/theme.ts` | 工程说明、参数、概念色 |

每份核验表都由会话里新开的子代理出，换一轮换一个，一共 10 个：④ 两轮各 3 个、成文评审 1 个（三轮）、改动句复核 3 个。

## 6 字数和估时

| 语言 | 句数 | 字数或词数 | 估算 | 说明 |
|---|---|---|---|---|
| 中文 | 56 句，5 幕，17 拍 | 1088 字（含标点，`build` 的口径） | 4.0 分钟 | 贴着 3 到 4 分钟目标的上限 |
| 英文 | 56 句，同 id 对齐 | 716 词 | 4.0 分钟 | 离 4 分钟只剩 4 个词 |

时长是估的，没人听过整集配音。要留余量的话，最省的是删 p1-02、p2-08、p3-12 之类三五句短句。

## 7 正集的量级

只有配音有实测依据，其余三项没测，这台机器还没渲过这一集：

| 环节 | 量级 | 依据 |
|---|---|---|
| 配音 | 秒级，中英各一次；没计时，体感 22 句样音是几秒合完 | edge 在线合成 |
| 分镜 | 没测 | 17 拍，一拍一镜起步 |
| 场景与动画 | 没测，后面最花时间的一项 | 一条回路母题加一个菱形，没有 3D |
| 草渲与终渲 | 没测 | 成片约 7200 帧（4.0 分钟 × 30 fps） |

能参照的只有旧集：`chapters-01-loop` 在 `series.md` 里记的是 10-29 建档、10-30 交付 v1，25 镜六场景，终渲 289 秒。这一集比它短，按这个量级估一天以内，这是类比不是实测。

## 8 验收命令前后两次

**动笔前**（`exit=1`）：

```
配置校验失败：
  ❌ 缺少分集配置: /Users/cm.huang/orca/workspaces/maxwell/s01-viral/data/videos/source/episodes/claude-code-viral/s01-agent-loop/pipeline.toml（字段表见 references/PIPELINE.md）
```

**交活时**（`exit=0`）。完整日志 121 行，这里去掉 34 行多音字候选：

```
句数: 56  总字数: 1088
各幕句数: {'P0': 3, 'P1': 10, 'P2': 23, 'P3': 15, 'P4': 5}
估算时长(269字/分): 4.0 分钟
发音标注: 4 句带 ttsText（字数与字幕仍取剥离后的 text）
章节标签: 5 幕 → video/src/chapters.json（顶部进度条）
系列层: claude-code-viral 第 1/1 集 · layers 已派生
>> build 完成（zh，0.2s）
句数: 56  总词数: 716
各幕句数: {'P0': 3, 'P1': 10, 'P2': 23, 'P3': 15, 'P4': 5}
估算时长(180词/分): 4.0 分钟
基线锁: 56 句主稿 digest → narration.en.lock.json
章节标签: 5 幕 → video/src/chapters.json（顶部进度条）
系列层: claude-code-viral 第 1/1 集 · layers 已派生
>> build 完成（en，0.2s）
>> build 完成（0.3s，退出码 0）
>> pre-TTS 前置门 · s01-agent-loop · 56 句（分镜未写，跳过覆盖性/淡入/场景互比）
  估算口径：1088 字 ÷ 269 字/分 = 4.0 分钟（目标 3.0–5.0）
  实测口径：manifest 未生成（跳过；合成后复跑本门）
  读法陷阱：56 句扫描，命中 0 处
  字幕宽度：56 句扫描，超限 0 处
>> 内容门 · s01-agent-loop · 56 句 / — 镜
>> FAIL 0 · WARN 0
>> 多音字候选 · s01-agent-loop · 56 句（候选 ≠ 台账，非门）
>> 候选命中 28 处 · 语义规则未标注 0 处（--pron-gate 门）
>> pre-TTS 前置门 · s01-agent-loop · 56 句（分镜未写，跳过覆盖性/淡入/场景互比）
  译稿文本门：56 句扫描（汉字 0 · 无拉丁 0 · 全角 0 · 超长 0）
  估算口径：716 词 ÷ 180 词/分 = 4.0 分钟（目标 3.0–5.0）
  实测口径：manifest 未生成（跳过；合成后复跑本门）
>> 内容门 · s01-agent-loop · 56 句 · lang=en
>> FAIL 0 · WARN 0
✅ s01-readme-zh: 固定引用未变（raw 00ce3791e20530d2）
✅ s01-readme-en: 固定引用未变（raw 6d43508a6898ed4c）
✅ s01-code: 固定引用未变（raw 8feaf7f73da6f9a7）
✅ s01f-readme-zh: 固定引用未变（raw 1b52271434d051cc）
✅ s01f-readme-en: 固定引用未变（raw d319251ee387264e）
✅ s01f-code: 固定引用未变（raw f0bed0e007fd4ab5）
✅ s01f-diagram-en: 固定引用未变（raw 892ff6a632034d24）
✅ s01-diagram-en: 固定引用未变（raw 72fa276fe3f270dc）
✅ s01-site-zh: 正文未变（text 5c680dfb18b3624e）
✅ s01-site-en: 正文未变（text 04b10d2a80a1d136）
>> 信源核验 · 受检 10 · FAIL 0 · WARN 0
>> doctor
  ℹ️  生效配置（来源标注）：
     episode.slug                 = 's01-agent-loop'           (pipeline.toml)
     narration.target_minutes     = [3.0, 5.0]                 (pipeline.toml)
     narration.chars_per_min      = 269                        (pipeline.toml)
     narration.langs              = ['zh', 'en']               (pipeline.toml)
     narration.words_per_min      = 180                        (pipeline.toml)
     narration.en                 = {'target_minutes': [3.0, 5.0]} (pipeline.toml)
     tts.engine                   = 'edge'                     (pipeline.toml)
     tts.ref                      = None                       (缺失)
     tts.ref_sha1                 = None                       (缺失)
     tts.style                    = None                       (缺失)
     tts.duration_factor          = None                       (缺失)
     tts.lang                     = 'ZH'                       (default)
     tts.en                       = {}                         (default)
     tts.server                   = 'http://127.0.0.1:8766'    (default)
     render.draft_scale           = 0.5                        (default)
     render.draft_jpeg_quality    = 60                         (default)
     render.engine                = 'remotion'                 (pipeline.toml)
     archify.min_diagrams         = 1                          (default)
     archify.min_cues             = 2                          (default)
     archify.min_anchor_ratio     = 0.1                        (default)
     archify.min_chapter_ratio    = 0.3                        (default)
     archify.per_scene_min_anchors = 1                          (default)
     archify.exempt_scenes        = []                         (default)
     archify.max_unanchored_run   = 12                         (default)
     archify.min_scene_anchor_ratio = 0.05                       (default)
     archify.min_cues_per_minute  = 2.0                        (default)
     archify.min_diagram_types    = 1                          (default)
     archify.forbid_inset         = False                      (default)
     archify.cue_sentence_exclusive = True                       (default)
     archify.rate_min             = 0.7                        (default)
     archify.rate_max             = 1.35                       (default)
     archify.min_fps              = 18.0                       (default)
     archify.html_dir             = 'archify-html'             (default)
     archify.html_pattern         = '{slug}.html'              (default)
     archify.html_overrides       = {}                         (default)
     qa.max_dark_sec              = 8.0                        (default)
  ℹ️  声明语言：zh、en（主语言 zh；narration.langs 是语言激活的唯一来源）
  ℹ️  [en] 生效 TTS：engine=edge style=None ref=None
  ✅ timing.json: fps=30 句间=0.32s 幕间=0.9s
  ℹ️  交付归档根: /Users/cm.huang/Documents/video（env:VIBE_VIDEO_DELIVER_ROOT；deliver 子命令消费）
  ℹ️  渲染主机约束：macOS + PingFang SC/Songti SC 系统字体（Linux/CI 渲染不在支持范围）
>> doctor 完成（0.1s，退出码 0）
```

安静通过的几段单独留了证：`tsc --noEmit` 退出码 0；`成本档位` 命中 `script/planning.md`；`RISKY`、`REWRITE` 在 `script/review/` 的 4 到 5 个文件里；`check_series.py` 输出 302 行、提到 `claude-code-viral` 的 0 行（全工作区 FAIL 264、WARN 33，和动笔前一模一样，都是旧集的）；`verify_skeleton.py` 提到 `s01-agent-loop` 的 0 行。

## 9 没把握的地方

- **时长贴着上限。** 中文估 4.0 分钟，语速是小样本量的，成片以配音实测为准。
- **易懂性是读稿判断的。** 三个评审都没听过配音。p1-05「你得自己跑」的「得」不在多音字候选表里，配音后要听一次。
- **术语密度的机器面有 3 处 WARN**（p0-01 的两个专名、p3-07 里 Claude Code 被拆成两个词、p4-03 的三个自明合成词），人工评审判不算超预算。
- **有两处断言靠穿透才放行**：p1-05「再跑下一条」的依据是两轨 README 第 18 行，gl-notes §3.1 的字面只有「再跑一遍」；p3-12「网站那份代码不是流式的」依据是两份 `code.py` 都没有 stream 参数，gl-notes §9.2 有同样的说法。
- **p2-12 的适用范围比原文窄。** 它是「手」这个类比的边界句，原文是「执行与观察」，口播说「跑命令、看结果」，在教学版只有一个 bash 工具时等价；画面别配到多工具或真实产品上。
- **原理图和线上页面没有字节副本**，只核到台账指纹和 gl-notes 附录 B 的登记。

## 10 要主人定的事

1. **钩子**：H1 是自动选定的，H3 是次选。换 H2 或 H3 只动 P0 三句。
2. **标题和封面**：T1 是自动选定的。`series.json`、README、`package.json` 用的都是 T1，换的话一起改。
3. **片尾要不要署源。** 口播现在不点来源的名，片尾没有署源句。原因是 `check_series` 规则 7 对全系列执法，能豁免的署源位要登记在工作区 `vibe-video.toml` 的 `[check_series.source_credit."s01-agent-loop"]` 里，那一轮那个文件在禁改清单里。要加回来的话，先登记署源位（`narration_ids` 放片尾那一句），我再补一句「内容整理自开源课程 Learn Claude Code」和署源卡，卡面带「MIT，Copyright (c) 2024 shareAI Lab」。
4. **这一集要不要登记 `accents`。** 登记了 `check_series` 会多一行 INFO 提到系列名，现在的验收命令会红。
5. **时长要不要留余量。** 现在估 4.0 分钟，要不要删几句压到 3.7 分钟左右。

## 11 目标之外看见的毛病（没改）

1. `check_script.py --term-density` 不带 `--pre-tts` 时，没有 `storyboard.md` 就直接退出，可 ④ 排在分镜之前；带上 `--pre-tts` 能跑。
2. vibe-video 02 第 5 节要求生产管线图用 Mermaid，主人的总纲禁止新加给人看的 mermaid 代码块。这一集用表格代替了，策划案里不解释，归 RSI。
3. `scaffold.py` 生成的 README 模板链到 `../../series.json`，那个文件不入库，每个新集一出生就带一条规则 5 的死链 FAIL。
4. `series.json` 登记 `accents` 会触发 `check_series` 的 INFO 行，和「输出里没有一行提到系列名」这类验收冲突（I-282）。
5. Remotion 模板钉在 4.0.529，registry 最新是 4.0.552；升级要在 `vibe-video.toml` 登记 drift，那个文件禁改，这一轮没升。
6. 旧集 `chapters-01-loop` 的 gl-notes 有六层上溯的死链，在全工作区那 264 条 FAIL 里。
7. 渲染产物和音频不在 `.gitignore` 里（README 模板却写 `out/` 是 gitignored），全靠人工不 `git add`。
8. PATH 上的 pnpm 是 corepack 的 11.25.0，低于模板下限 12。

## 12 中文逐字稿全文（v3，56 句；发音标注已略，`行` 在 p0-03、p1-01、p2-13、p3-01 读 háng）


**P0 回车键**

  - 画面：特写。聊天窗口里滚出一条命令，光标停在行尾，旁边的回车键没人碰。p0-03 时一条金色回路从画外亮起。
- `p0-01` 这是一个会写代码的 AI，可它连回车都按不了。
- `p0-02` 你让它列出目录里的 Python 文件，它回你一条命令，然后停了。
- `p0-03` 替它按回车的，是它外面三十来行代码。

**P1 模型没有手**

  - 画面：近景到中景。模型框吐出一张文字卡片（开头那条找文件的命令），卡片飘到终端前停住；一个人形把它搬进终端、按回车、看结果，再把结果搬回模型。p1-01 前半句时，p0-03 亮起的金色回路退到画边再淡下去。
- `p1-01` 那三十来行先放一放。你可能会觉得，AI 助手里的模型会自己动手。
- `p1-02` 模型确实写得出一条正确的命令。
- `p1-03` 可命令只是文字，模型写完就停了，不会自己跑。
- `p1-04` 没人接手的时候，跑命令的是你。
- `p1-05` 开头那条命令，你得自己跑、看结果、贴回去，再跑下一条。
- `p1-06` 每一个来回，你都在当中间人。
- `p1-07` 模型只管判断下一步做什么。
- `p1-08` 跑命令、看结果，全靠你。
- `p1-09` 所以说，模型没有手，只会输出文字。
- `p1-10` 那把这个来回交给程序，让它循环着做呢？

**P2 循环与信号**

  - 画面：全景。按源页原理图的结构把图搭出来：左面对话，中间模型，模型下面一个金色菱形，右面出口。
  - 角标：messages · while True · tool_use · tool_result
- `p2-01` 这就是 Agent。
- `p2-02` 核心很简单，一个循环，加两个信号。
- `p2-03` 第一轮，你的问题进了对话。
- `p2-04` 对话就是你和模型到此刻说过的全部内容。
- `p2-05` 程序带着这段对话去问模型。
- `p2-06` 模型的回答里有时带着工具调用，就是请帮我运行这条命令。
- `p2-07` 程序看到调用，就替模型执行，再把结果塞回对话。
- `p2-08` 然后带着更长的对话，再问一遍。
- `p2-09` 如果回答里没有调用，循环就退出。
- `p2-10` 有调用就转，没调用就停。
- `p2-11` 这就是那两个信号。
- `p2-12` 循环只接管跑命令、看结果，判断还是模型的。
- `p2-13` 开头说的那三十来行，写的就是这个循环。
  - 画面：同一张图转两轮。第一轮数据沿回路走一遍：提问落进对话，送进模型，菱形判「有调用」，往下执行，三个文件名沿虚线回到对话。第二轮走右边的出口，回路定格。两轮的回答各出一张卡片，收在画边，P3 要复现。p2-12 配教学循环的画面，不配多工具或真实产品。角标里的 find 命令是本集构造的，画面上别标成源页原文。
  - 角标：find . -name "*.py"
- `p2-14` 拿「列出目录里的 Python 文件」走一遍。
- `p2-15` 这句话进了对话，程序带着它去问模型。
- `p2-16` 模型的回答里带着一条工具调用，是条找文件的命令。
- `p2-17` 程序查信号，有调用，接着转。
- `p2-18` 它替模型执行，找出三个文件。
- `p2-19` 程序把三个文件名塞回对话，再问一遍。
- `p2-20` 第二轮，模型的回答只有文字，没有调用。
- `p2-21` 程序查信号，没有调用，退出。
- `p2-22` 你只说一句话，来回都是循环跑的。
- `p2-23` 可程序怎么看出，回答里有没有调用？

**P3 什么时候该停**

  - 画面：切到菱形的近景，菱形里先后浮出两句话，网站上那版一句，仓库新版一句；p3-03 时让走查两轮的回答卡片复现一下。p3-07、p3-08 出一张核查卡片，写着「有人核查过代码」和那条结论，结论要带全「流式的时候」「可能」。p3-09 起左右两路并排，同一轮输入各走一遍：看内容的一路调用块落地，只看标记的一路出口提前亮起，调用块掉下去。p3-13 起换成玩具实验的画面，走两个计数条，不套用上面的菱形。
  - 角标：stop_reason · tool_use
- `p3-01` 那三十来行代码，其实有两个版本。
- `p3-02` 网站上那版看收尾标记，就是模型每答完一次附在末尾的标记。
- `p3-03` 拿刚才两轮来说，标记说要用工具，就转；说做完了，就退出。
- `p3-04` 代码仓库里的新版改看内容，有调用就转，没有就停。
- `p3-05` 标记什么时候靠不住？
- `p3-06` 流式回答是一个字一个字传回来的。
- `p3-07` 有人核查过真实产品 Claude Code 的代码。
- `p3-08` 结论是，流式的时候，收尾标记可能比工具调用晚到。
- `p3-09` 假设这一轮，工具调用已经到了，标记还写着做完了。
- `p3-10` 只看标记，循环直接退出，这条调用被悄悄丢掉。
- `p3-11` 看内容的循环发现调用，照常执行。
- `p3-12` 网站那份代码不是流式的，收尾标记不会晚到。
  - 角标：玩具实验 turns 8/10 · executed 7→5
- `p3-13` 只看标记、只看内容，玩具实验都试了，模型是写好的剧本。
- `p3-14` 只看标记的循环，剧本走到第八轮就停了。
- `p3-15` 该执行的工具，有两次没执行。

**P4 收束**

  - 画面：拉回全景，回到开头的聊天窗口和回车键，回路定格。p4-04 时让 p3-07 那张核查卡片再闪一下，p4-05 给一个临时目录的画面。
- `p4-01` 回到开头那个 AI，它还是按不了回车。
- `p4-02` 会想的是模型，动手的是循环，合起来才叫 Agent。
- `p4-03` 这里讲的是教学版，只有一个工具，也没有真正的权限系统。
- `p4-04` 那次核查还说，真实产品里这个循环多出来的部分，全是保护机制。
- `p4-05` 想自己跑，挑个删错了也不心疼的临时目录。

## 13 英文逐字稿全文（v3，56 句）


**P0 The Enter Key**

  - Frame: close-up. A command scrolls into a chat window and the cursor stops at the end of the line; the Enter key beside it is untouched. At p0-03 a golden loop lights up from off-screen.
- `p0-01` This is an AI that writes code, yet it cannot press Enter.
- `p0-02` You ask it to list the Python files in this directory, it hands you a command, and stops.
- `p0-03` The thing pressing Enter for it is thirty-odd lines of code outside the AI.

**P1 The Model Has No Hands**

  - Frame: close-up to medium shot. The model box emits a text card (the file-finding command from the opening), which drifts over and stops in front of a terminal; a figure carries it into the terminal, presses Enter, watches the result, and carries the result back to the model. During the first half of p1-01 the golden loop lit at p0-03 retreats to the edge of the frame and fades.
- `p1-01` Those thirty-odd lines can wait. You might assume the model inside an AI assistant acts on its own.
- `p1-02` The model can indeed write a correct command.
- `p1-03` But a command is only text. The model writes it and stops, and never runs it itself.
- `p1-04` When no one takes over, you are the one running the command.
- `p1-05` You run that command from the opening yourself, watch the result, paste it back, then run the next one.
- `p1-06` On every round trip, you are the middleman.
- `p1-07` The model only decides what to do next.
- `p1-08` Running commands and watching the results is all on you.
- `p1-09` So the model has no hands. It only outputs text.
- `p1-10` Then what if a program took over that round trip and kept repeating it?

**P2 The Loop and Its Signals**

  - Frame: wide shot. The diagram is assembled after the source page's own figure: the conversation on the left, the model in the middle, a golden diamond below the model, the exit on the right.
  - Caption: messages · while True · tool_use · tool_result
- `p2-01` That is what an agent is.
- `p2-02` The core is simple: one loop, plus two signals.
- `p2-03` On the first turn, your question goes into the conversation.
- `p2-04` The conversation is everything you and the model have said so far.
- `p2-05` The program takes that conversation to the model.
- `p2-06` Sometimes the model's reply carries a tool call, meaning: please run this command for me.
- `p2-07` When the program sees a call, it runs the command for the model and puts the result back into the conversation.
- `p2-08` Then it asks again, with the longer conversation.
- `p2-09` If the reply has no call, the loop exits.
- `p2-10` A call keeps it going. No call means stop.
- `p2-11` Those are the two signals.
- `p2-12` The loop only takes over running commands and watching results. Deciding still belongs to the model.
- `p2-13` Those thirty-odd lines from the opening are exactly this loop.
  - Frame: the same diagram goes around twice. On the first turn the data travels the loop once: the request drops into the conversation, goes to the model, the diamond reads "call present", execution follows, and three file names return to the conversation along the dashed line. On the second turn it takes the exit on the right, and the loop freezes. Each turn's reply leaves a card at the edge of the frame, and P3 brings them back. Pair p2-12 with the teaching loop, not with multiple tools or a real product. The find command in the caption is this episode's own construction and must not be labeled as a quote from the source page.
  - Caption: find . -name "*.py"
- `p2-14` Let's walk through "list the Python files in this directory."
- `p2-15` That request goes into the conversation, and the program takes it to the model.
- `p2-16` The model's reply carries a tool call: a file-finding command.
- `p2-17` The program checks the signal: there is a call, so the loop goes on.
- `p2-18` It runs the command on the model's behalf and finds three files.
- `p2-19` The program puts the three file names back into the conversation and asks again.
- `p2-20` On turn two the model's reply is plain text, with no call.
- `p2-21` The program checks the signal: no call, so it exits.
- `p2-22` You say just one sentence, and the loop runs every round trip.
- `p2-23` But how does the program tell whether a reply carries a call?

**P3 When to Stop**

  - Frame: cut to a close-up of the diamond, where two wordings appear in turn, one for the website version and one for the newer repository version. At p3-03 bring back the two reply cards from the walkthrough. At p3-07 and p3-08 a review card appears, saying that someone has reviewed the code and giving the finding in full, including "in a stream" and "may". From p3-09 the two paths sit side by side and the same input travels each of them: on the content path the call block lands, on the marker path the exit lights up early and the call block drops away. From p3-13 switch to the toy experiment's own picture, two counters, and do not reuse the diamond.
  - Caption: stop_reason · tool_use
- `p3-01` Those thirty-odd lines of code actually come in two versions.
- `p3-02` The website version watches a stop marker, which comes at the end of each reply from the model.
- `p3-03` Take the two turns we just saw: a marker that says "use a tool" keeps the loop going, and one that says "done" makes it exit.
- `p3-04` The newer version in the code repository watches the content instead: a call keeps it going, no call means stop.
- `p3-05` So when does the marker let you down?
- `p3-06` A streamed reply arrives one piece at a time.
- `p3-07` Someone has reviewed the code of the real product, Claude Code.
- `p3-08` That review found that in a stream, the stop marker may arrive later than the tool call.
- `p3-09` Suppose one turn looks like this: the call has arrived, but the marker still says the model is done.
- `p3-10` Watching only the marker, the loop exits right away, and that call is silently dropped.
- `p3-11` Watching the content, the loop spots the call and runs it as usual.
- `p3-12` The code on the website is not streamed, so its stop marker never arrives late.
  - Caption: toy experiment turns 8/10 · executed 7→5
- `p3-13` A toy experiment tried both, marker-only and content-only, with a model that follows a script.
- `p3-14` The marker-only loop stopped eight turns into the script.
- `p3-15` Two of the tool runs it should have made never happened.

**P4 Closing**

  - Frame: pull back to the wide shot and return to the chat window and the Enter key from the opening; the loop freezes. At p4-04 flash the review card from p3-07 again; at p4-05 show a temporary directory.
- `p4-01` Back to the AI from the opening: it still cannot press Enter.
- `p4-02` The model does the thinking, the loop lends the hands, and together they are an agent.
- `p4-03` What we covered is the teaching version: one tool, and no real permission system.
- `p4-04` That review also says that in a real product, everything added to this loop is protection.
- `p4-05` If you want to run it yourself, pick a temporary directory you would not mind losing.

## 14 证据和清理

- 留下的证据在 `/Users/cm.huang/orca/workspaces/maxwell/s01-viral/.temp/evidence-s01/`（不入库，共 236K）：验收前后的日志、`check_series` 和 `verify_skeleton` 的前后日志、语速测量脚本和结果 JSON、玩具实验的 selftest 日志。
- 系统临时目录和玩具实验的沙箱都删了。`.temp/resume.md` 和这份报告留在 worktree 根的 `.temp/`。
