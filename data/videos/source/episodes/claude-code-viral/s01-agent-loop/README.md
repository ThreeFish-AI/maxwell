# 《AI 会写代码，为什么还要你替它按回车？》科普视频工程

> 交付状态：**中英两版 v4 都已交付**（2027-01-01），成片在 `~/Documents/video/claude-code-viral/`，锁单锁在 v4。稿子一个字没改，中英都换成主人本人的克隆声音，一句话配一次，画面照新的落点重渲；交付的就是点过头的那份草渲，没有再渲一遍。中文 6720 帧 3 分 44 秒（md5 `8aabbc570165356e0efb54340935a0f1`），英文 7868 帧 4 分 22 秒（md5 `c643faccd7188b8fcbcb7bb52b8b781d`）。稿子、配音、字幕和总帧数对不对得上，由 [test_s01.py](../../../series-assets/claude-code-viral/tests/test_s01.py) 盯着。画面照[系列共用的画风](../../../series-assets/claude-code-viral/README.md)做。v3（中文 md5 `ce453425add10ded4c7c6a40fc7197fb`，英文 md5 `e79e6d6dd825facf4ce0875006189352`）和 v2（中文 md5 `de2c975bf54fec59c2d0bfe7006c70f9`，英文 md5 `4037edc6b3831f9f16d0e7c1ec9c7b79`）留在同一个目录。集标题沿用策划案里暂定的 T1，不补封面，候选表在[策划案](./script/planning.md)第 2 节。发布顺序登记在工作区根的 [series.json](../../../series.json)。

## 这一集讲什么

一句话：模型还是那个 Claude，能自己把活干完，是因为外面多了一整套 Harness；最里面是一个三十多行的循环，你从替它按回车的人，变成点头和喊停的人。信源是开源课程 Learn Claude Code 的第 1 章 Agent Loop（MIT），Harness 的定义照官方词汇表。[中文主稿](./script/narration.md) 44 句 1108 字，[英文译稿](./script/narration.en.md) 44 句 640 词，按句 id 对齐。中英都是主人本人的克隆声音（样本 `me-bright`，story 风格，按句配）。来源的名在口播里只出现一次，是片尾署源句 p4-08，配一张署源卡；每句话的出处在[策划案](./script/planning.md)第 7 节，原始信源登记在[信源台账](./research/sources.toml)。

## 目录结构

| 路径 | 说明 |
|---|---|
| [research/gl-notes.md](./research/gl-notes.md) | Stage ① 的 C 型冻结件，v4 稿照它写的；v5 稿改照课程新提交和官方文档，不再引它 |
| [research/sources.toml](./research/sources.toml) | 原始信源台账，18 条，`source_ledger.py verify` 核指纹 |
| [research/source-archive/](./research/source-archive/README.md) | 课程三个钉点的文件和 LICENSE 的字节副本 |
| [script/planning.md](./script/planning.md) | Stage ② 策划案，七节，含钩子和标题候选、分幕表、逐句的事实核对 |
| [script/narration.md](./script/narration.md) | Stage ③ 逐字稿，**★单一事实源** |
| [script/narration.cues.toml](./script/narration.cues.toml) | 中文的配音台本：每句什么情绪、念完停多久、哪句换过一条；改完先 `build` |
| [script/narration.en.md](./script/narration.en.md) | 英文译稿，句 id 一对一对齐 |
| [script/review/](./script/review/README.md) | v4 稿（57 句）的核验表、六轮评审记录和改动表；v5 谁核的、改了哪三句，写在策划案第 7 节 |
| [script/storyboard.md](./script/storyboard.md) | Stage ⑥ 分镜表，14 镜；画面以这张表为准，逐字稿里「> 画面」那几段是写稿时的想法 |
| [script/voice-onsets.py](./script/voice-onsets.py) | 量配音落点，生成 [voice.ts](./video/src/design/voice.ts) |
| [script/approvals.json](./script/approvals.json) | 主人点头的记录，`approve script`、`approve draft` 写入；英文版在 `approvals.en.json` |
| `script/narration*.json`、`video/src/chapters.json`、`video/src/series-layers.json` | `build` 的派生物，不手改 |
| `scripts/*.py` | 薄包装，转到 vibe-video 的 `scripts/` |
| [video/](./video/package.json) | Remotion 独立 pnpm 工程，画面用 three.js 画；五幕场景在 [video/src/scenes/](./video/src/scenes/index.ts)，只有这个目录是这一集自己写的 |
| [video/src/look/](./video/src/look/index.ts) | 画风：灯光、镜头、角色、道具、字幕。全系列共用，正本在 [series-assets/claude-code-viral/](../../../series-assets/claude-code-viral/README.md)，这里是拷过来的，别直接改 |
| [look.lock.json](./look.lock.json) | 锁单：这一集用的是哪一份画风，每个文件的指纹；锁住以后连自己的场景、稿子和参数也记在里面。`look.py` 写，别手改 |
| [pipeline.toml](./pipeline.toml) | 本集可执行参数的唯一来源（字段表见 [vibe-video 的 references/PIPELINE.md](https://github.com/ThreeFish-AI/vibe-video/blob/main/references/PIPELINE.md)） |
| `out/`、`video/public/audio/` | 渲染产物和配音，不入库（规则在集目录的 `.gitignore`） |

## 复现流水线

```bash
# 在工作区内执行。$T/$W 的定义见 vibe-video 的 references/PIPELINE.md 路径变量约定
P=$W/episodes/claude-code-viral/s01-agent-loop

# ① 信源核验
uv run --no-project $T/scripts/source_ledger.py --project $P verify

# ② 逐字稿派生 + 内容门（写了分镜之后带 --check-scenes --check-motion；中英各查各的）
uv run --no-project $T/scripts/pipeline.py --project $P build
uv run --no-project $T/scripts/pipeline.py --project $P check --check-scenes --check-motion

# ③ 配音（文案点头之后才跑；多语言集的 tts、render、deliver 都要显式写 --lang）
#    中英都是克隆声音：先照 voices/refs.toml 裁出样本、起 IndexTTS 服务；--final-voice 要主人点名才许带，中英各算一次
#    配完会自己跑 voice-onsets.py，只重量刚配的那种语言的落点
uv run --no-project $T/scripts/pipeline.py --project $P tts --lang zh --plan
uv run --no-project $T/scripts/pipeline.py --project $P tts --lang zh --final-voice
uv run --no-project $T/scripts/pipeline.py --project $P tts --lang en --plan
uv run --no-project $T/scripts/pipeline.py --project $P tts --lang en --final-voice

# ④ 场景：画风没被改过、类型检查、测试，再出中英两版草渲并体检。A 是系列共用那份画风的目录
A=$W/series-assets/claude-code-viral
python3 $A/look.py check
cd $P/video && pnpm install && ./node_modules/.bin/tsc --noEmit && pnpm test:visual && node --test scripts/motion.test.ts
cd - && uv run --no-project $T/scripts/pipeline.py --project $P render --lang zh &&
  uv run --no-project $T/scripts/pipeline.py --project $P qa --video out/draft.mp4 --check --last-n 6 --lang zh &&
  uv run --no-project --with numpy --with pillow --with av python $A/frames.py $P zh $P/out/draft.mp4
uv run --no-project $T/scripts/pipeline.py --project $P render --lang en &&
  uv run --no-project $T/scripts/pipeline.py --project $P qa --video out/draft.en.mp4 --check --last-n 6 --lang en &&
  uv run --no-project --with numpy --with pillow --with av python $A/frames.py $P en $P/out/draft.en.mp4

# ⑤ 主人看过草渲以后记点头，中英各记一次。--said 写主人原话，照抄下面这个占位符会被拒收
uv run --no-project $T/scripts/pipeline.py --project $P approve draft --lang zh --said '<用户原话>'

# ⑥ 终片、交付（英文版把 --lang 换成 en，文件名是 draft.en.mp4、final.en.mp4）
#    草渲用的就是终渲的尺寸和画质（pipeline.toml 的 [render]），点过头直接拷成终片，不再渲一遍
#    不跑 captions：字幕已经画在片子里，旁边再放一份同名 srt，播放器会自动加载，叠成两层。deliver 提醒缺字幕，不用理
cp $P/out/draft.mp4 $P/out/final.mp4 &&
  uv run --no-project $T/scripts/pipeline.py --project $P deliver --lang zh

# ⑦ 两版都交付了再锁：以后共用的画风怎么改都不动这一集，它自己的场景和稿子也不许再动
python3 $A/look.py pin s01-agent-loop v4
```

`video/` 装依赖要 pnpm 12 以上。PATH 上的 pnpm 版本不够时，用机器上已有的新版本的绝对路径，不要在嵌套工程里加参数绕过 workspace。

## 词级落点

场景里的动作按口播落点，一处帧号都不写死。镜头表收到的 `c` 给三个函数（[clock.ts](./video/src/look/clock.ts)）：`c.at('p0-02')` 取这一句的第一帧，`c.w('p1-05', 'p1-08')` 取一段的起止帧，`c.word('p0-01', '复制', 'copy')` 按当前语言的原文找到这个词开口的那一帧，词找不到就报错。换算查的是 [voice.ts](./video/src/design/voice.ts)，里面是每句的起句静音秒和发声秒，由 [voice-onsets.py](./script/voice-onsets.py) 对逐句 mp3 量出来，`pipeline.py tts` 配完音会自己跑它。没走 `tts`、手动换了 mp3 的，自己跑一次，不然落点还按旧配音算。

## 实现要点

- **五幕是一张镜头表。** 每幕导出一个 `Act`，一行是「哪几句，用哪套布景」。相邻两行用同一套布景就是一镜到底，换一套就是硬切。分镜和场景互比认的是 `w('p2-04', 'p2-07')` 这种字面形态，分镜表里的句区间改了，场景里要跟着改。
- **托盘那张桌子只写一遍。** 十四镜里有十二镜在 [bench.ts](./video/src/scenes/bench.ts) 上拍，它收一张时刻表：谁几时进来、哪条命令几时跑、线上哪一段几时亮、批准卡几时抬、牌子几时翻。要改托盘上东西的位置、机位，只动这一个文件。
- **同一帧怎么渲都一样。** 位置全写成时刻的函数，不留上一帧的状态，所以能只重渲改过的那几段，再跟没动的段拼起来。时刻从每一镜自己的头一帧算起，前面哪句变长变短，后面没改的镜头逐像素不变。
- **两镜接在同一个画面上，箭头也要接上。** P0 到 P1、4-A 到 4-B 是同一只托盘接着拍，下一镜的箭头从 0 起步；上一镜在 [bench.ts](./video/src/scenes/bench.ts) 里写 `next`，最后一秒半把箭头悄悄带到整格上。
- **深底那套组件还在，但没用。** `components/`、`motion/`、`design/theme.ts` 是冻结骨架带来的，`verify_skeleton.py` 逐字节盯着，v3 的画面一行都没引它们。
- **`remotion.config.ts` 写明了 bt709。** 不写明的话，多数播放器会按高清默认的矩阵去解一条按标清编出来的流，Claude 图标的橙 `#d97757` 会显示成 `#e27f54` 上下。
- 草渲跟终渲同一套画质（[pipeline.toml](./pipeline.toml) 的 `draft_scale = 1.0`、`draft_jpeg_quality = 90`）：草渲是给主人审片的，全尺寸才看得出字号和版式。

## 内容修改守则

- **动手前先看锁单**：`look.lock.json` 里 `pinned` 写着版本号就是锁着，先 `python3 $A/look.py unpin s01-agent-loop`；不解开就改，检查会点名哪个文件动过。改完重新配音、渲染、交付，再锁成新版本。
- **改哪句只重配哪句。** 改 `narration.md`（英文改 `narration.en.md`）里那一句，`build`，再 `tts --lang zh --plan` 看一眼要配的是不是只有它，然后实跑，最后照旧 `render --lang zh`：`pipeline.toml` 里开着 `reuse`，只渲变了的那几段，别的用段库里的。只嫌某句念得不好，在 `narration.cues.toml`（英文是 `narration.en.cues.toml`）的 `[take]` 给它换一条；一行两句的写法见 [VOICE-CLONING §4.6](../../../../../../skills/arsenal/vibe-video/references/VOICE-CLONING.md)。
- 逐字稿只改 `script/narration.md`；`narration.json` 和 `manifest.json` 是派生物。
- 改了中文主稿要同步英文译稿，再跑 `build --lang en`，失配的句会被点名。
- 时序常数只在 `video/src/timing.json`（timing.ts 和 Python 侧的 timeline.py 共读）。
- **口播永不出现他集标题与集数序号**，顺序只在视觉层和 `series.json`（`check_series.py` 执法）。
- 来源的名只在片尾署源句出现，署源位登记在工作区的 `vibe-video.toml`；要在别处点名，先登记再写。
- 走查例里的命令、文件名和输出是本集举的例子，不是哪次实跑的记录，写在 [common.ts](./video/src/scenes/common.ts)；代码和工具名是课程里的原句。
- 骨架冻结档位见 [vibe-video 的 skeleton.toml](https://github.com/ThreeFish-AI/vibe-video/blob/main/assets/video-skeleton/skeleton.toml)，改动前先跑 `uv run --no-project $T/scripts/verify_skeleton.py --strict`。

## 许可

口播内容整理自开源课程 Learn Claude Code（MIT，Copyright (c) 2024 shareAI Lab），出处逐句列在[策划案](./script/planning.md)第 7 节；画面和口播文本为原创。
