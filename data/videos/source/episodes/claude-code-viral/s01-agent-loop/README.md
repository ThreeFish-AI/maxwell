# 《AI 会写代码，为什么还要你替它按回车？》科普视频工程

> 交付状态：**v3 中英草渲已出，等主人看**（2027-01-01）；片库里现在放的是 v2。v3 只换画面，照[系列共用的画风](../../../series-assets/claude-code-viral/README.md)整套重做；口播、字幕文字、配音、总帧数跟 v2 一样，由 [test_s01.py](../../../series-assets/claude-code-viral/tests/test_s01.py) 盯着。声音沿用 v2 那条音轨，只把它晚了的 42.7 毫秒挪回来（[I-320](../../../../../../docs/.agents/issue.md#I-320)）。中文 8064 帧 4 分 29 秒，英文 7624 帧 4 分 14 秒。草渲跟终渲同一套画质，主人点头后直接当终渲交付。v2 成片在 `~/Documents/video/claude-code-viral/`（中文 md5 `de2c975bf54fec59c2d0bfe7006c70f9`，英文 md5 `4037edc6b3831f9f16d0e7c1ec9c7b79`）。集标题沿用策划案里暂定的 T1，不补封面，候选表在[策划案](./script/planning.md)第 2 节。发布顺序登记在工作区根的 [series.json](../../../series.json)。

## 这一集讲什么

一句话：模型连回车都按不了，一个三十来行的循环替它动了手，循环什么时候停还有两个版本。信源是开源课程 Learn Claude Code 的第 1 章 Agent Loop（MIT）。[中文主稿](./script/narration.md) 57 句 1134 字，[英文译稿](./script/narration.en.md) 740 词，按句 id 对齐。配音是 edge 预置音色，实测含停顿中文 4 分 29 秒、英文 4 分 14 秒，在 3 到 5 分钟的硬窗内。来源的名在口播里只出现一次，是片尾署源句 p4-06，配一张署源卡；逐条出处登记在[信源台账](./research/sources.toml)。

## 目录结构

| 路径 | 说明 |
|---|---|
| [research/gl-notes.md](./research/gl-notes.md) | Stage ① 的 C 型冻结件：精读正文逐字冻结，附录 B 是本集的复算记录和补充出处 |
| [research/sources.toml](./research/sources.toml) | 原始信源台账，10 条，`source_ledger.py verify` 核指纹 |
| [research/source-archive/](./research/source-archive/README.md) | 两条轨的 s01 文件和 LICENSE 的字节副本 |
| [script/planning.md](./script/planning.md) | Stage ② 策划案，六节，含钩子、标题、封面候选和分幕表 |
| [script/narration.md](./script/narration.md) | Stage ③ 逐字稿，**★单一事实源** |
| [script/narration.en.md](./script/narration.en.md) | 英文译稿，句 id 一对一对齐 |
| [script/review/](./script/review/README.md) | ④ 的三份核验表，⑤ 的六轮评审记录和改动表 |
| [script/storyboard.md](./script/storyboard.md) | Stage ⑥ 分镜表，18 镜；画面看这张表，逐字稿里「> 画面」那几段是 v2 的 |
| [script/voice-onsets.py](./script/voice-onsets.py) | 量配音落点，生成 [voice.ts](./video/src/design/voice.ts) |
| [script/approvals.json](./script/approvals.json) | 主人点头的记录，`approve script`、`approve draft` 写入；英文版在 `approvals.en.json` |
| `script/narration*.json`、`video/src/chapters.json`、`video/src/series-layers.json` | `build` 的派生物，不手改 |
| `scripts/*.py` | 薄包装，转到 vibe-video 的 `scripts/` |
| [video/](./video/package.json) | Remotion 独立 pnpm 工程，画面用 three.js 画；五幕场景在 [video/src/scenes/](./video/src/scenes/index.ts)，只有这个目录是这一集自己写的 |
| [video/src/look/](./video/src/look/index.ts) | 画风：灯光、镜头、角色、道具、字幕。全系列共用，正本在 [series-assets/claude-code-viral/](../../../series-assets/claude-code-viral/README.md)，这里是拷过来的，别直接改 |
| [look.lock.json](./look.lock.json) | 锁单：这一集用的是哪一份画风，每个文件的指纹；`look.py` 写，别手改 |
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
uv run --no-project $T/scripts/pipeline.py --project $P tts --lang zh
uv run --no-project $T/scripts/pipeline.py --project $P tts --lang en
uv run --no-project python $P/script/voice-onsets.py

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

# ⑥ 终渲、字幕、交付（连跑，前一条失败后面就不跑；英文版把 --lang 换成 en）
uv run --no-project $T/scripts/pipeline.py --project $P render --final --lang zh &&
  uv run --no-project $T/scripts/pipeline.py --project $P captions --lang zh &&
  uv run --no-project $T/scripts/pipeline.py --project $P deliver --lang zh
```

`video/` 装依赖要 pnpm 12 以上。PATH 上的 pnpm 版本不够时，用机器上已有的新版本的绝对路径，不要在嵌套工程里加参数绕过 workspace。

## 词级落点

场景里的动作按口播落点，一处帧号都不写死。镜头表收到的 `c` 给三个函数（[clock.ts](./video/src/look/clock.ts)）：`c.at('p0-02')` 取这一句的第一帧，`c.w('p1-04', 'p1-08')` 取一段的起止帧，`c.word('p0-01', {zh: '复制', en: 'copy'})` 按当前语言的原文找到这个词开口的那一帧，词找不到就报错。换算查的是 [voice.ts](./video/src/design/voice.ts)，里面是每句的起句静音秒和发声秒，由 [voice-onsets.py](./script/voice-onsets.py) 对逐句 mp3 量出来。换配音以后重跑这个脚本，不然落点还按旧配音算。

## 实现要点

- **五幕是一张镜头表。** 每幕导出一个 `Act`，一行是「哪几句，用哪套布景」。相邻两行用同一套布景就是一镜到底，换一套就是硬切。分镜和场景互比认的是 `w('p2-03', 'p2-05')` 这种字面形态，分镜表里的句区间改了，场景里要跟着改。
- **同一帧怎么渲都一样。** 位置全写成时刻的函数，不留上一帧的状态，所以能只重渲改过的那几段，再跟没动的段拼起来。
- **深底那套组件还在，但没用。** `components/`、`motion/`、`design/theme.ts` 是冻结骨架带来的，`verify_skeleton.py` 逐字节盯着，v3 的画面一行都没引它们。
- **`remotion.config.ts` 写明了 bt709。** 不写明的话，多数播放器会按高清默认的矩阵去解一条按标清编出来的流，Claude 图标的橙 `#d97757` 会显示成 `#e27f54` 上下。
- 草渲跟终渲同一套画质（[pipeline.toml](./pipeline.toml) 的 `draft_scale = 1.0`、`draft_jpeg_quality = 90`）：草渲是给主人审片的，全尺寸才看得出字号和版式。

## 已知会过时

57 句在 2026-12-31 逐句对过课程仓库 `448c75b`，今天没有对不上的。有六句靠的是网站上还没换掉的旧页面，课程作者一重新发布网站，它们就松了。口播不改，照现在的录音；真要重录时从这张表下手。

| 句 | 现在怎么说 | 仓库里的新稿怎么说 |
|---|---|---|
| p3-01 | 那三十来行代码，其实有两个版本 | 网站新稿跟仓库是同一份代码，只剩一个版本 |
| p3-02 | 网站上那版看收尾标记 | 也改成看内容：有 `tool_use` block 就执行，没有就退出，全文不再提 `stop_reason` |
| p3-12 | 网站那份代码不是流式的，收尾标记不会晚到 | 不看收尾标记了，晚不晚到都不影响，这一句落空 |
| p3-07 | 有人核查过真实产品 Claude Code 的代码 | 「深入 CC 源码」那段附录整段删掉了，中英日三份 README 都没有 |
| p3-08 | 流式的时候，收尾标记可能比工具调用晚到 | 同上，出处只剩线上网页和我们钉住的旧提交 |
| p4-04 | 真实产品里这个循环多出来的部分，全是保护机制 | 同上 |

## 内容修改守则

- 逐字稿只改 `script/narration.md`；`narration.json` 和 `manifest.json` 是派生物。
- 改了中文主稿要同步英文译稿，再跑 `build --lang en`，失配的句会被点名。改完配音要重跑 `voice-onsets.py`。
- 时序常数只在 `video/src/timing.json`（timing.ts 和 Python 侧的 timeline.py 共读）。
- **口播永不出现他集标题与集数序号**，顺序只在视觉层和 `series.json`（`check_series.py` 执法）。
- 来源的名只在片尾署源句出现，署源位登记在工作区的 `vibe-video.toml`；要在别处点名，先登记再写。
- 走查例里的命令和输出是本集构造，登记在 [gl-notes 附录 B.4](./research/gl-notes.md)，不作实测断言。
- 骨架冻结档位见 [vibe-video 的 skeleton.toml](https://github.com/ThreeFish-AI/vibe-video/blob/main/assets/video-skeleton/skeleton.toml)，改动前先跑 `uv run --no-project $T/scripts/verify_skeleton.py --strict`。

## 许可

口播内容整理自开源课程 Learn Claude Code（MIT，Copyright (c) 2024 shareAI Lab），出处逐条登记在 [sources.toml](./research/sources.toml)；画面和口播文本为原创。
