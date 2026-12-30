# 《AI 会写代码，为什么还要你替它按回车？》科普视频工程

> 交付状态：**成片已交付 v2**（2026-12-30）。取证、策划案、中英逐字稿、④⑤ 校验、配音、分镜、五幕场景、中英两版 1080p30 终渲成片 v2 和字幕都已落盘，内容门和成片体检六组零 FAIL。主人 2026-12-30 在事项 143 拍板修完 v1 的四处画面瑕疵并直接重渲交付 v2，点头记录见 [approvals.json](./script/approvals.json) 和 `approvals.en.json`；四处修复（提交 `7a47d84`，共 4 个文件各 1 行）涵盖终端字色、P1 标签色（[I-304](../../../../../../docs/.agents/issue.md#I-304)）、顶栏幕尾重影（[I-296](../../../../../../docs/.agents/issue.md#I-296)）和英文 p2-09 数据点抢跑（[I-303](../../../../../../docs/.agents/issue.md#I-303)），均已抽帧目检通过。成片实测中文 8064 帧 268.84 秒（md5 `de2c975bf54fec59c2d0bfe7006c70f9`）、英文 7624 帧 254.19 秒（md5 `4037edc6b3831f9f16d0e7c1ec9c7b79`），2026-12-30 归档到 `~/Documents/video/claude-code-viral/`，文件名是「集标题 v2」，每版一部成片带 srt、vtt 两份字幕；v1（中文 md5 `c74532e5802f1c9451fc00ce88fe3b61`，英文 md5 `48b0aeffc5bbed52f859af894b6c83d9`）仍留在目录内作历史留档。配音未动（232 个文件，摘要 `09df256cf0db4df261c034e15454b3604711a2ccd30960249b5a3ad404225c77`）。集标题沿用策划案里暂定的 T1；这次不补封面，候选表在[策划案](./script/planning.md)第 2 节。发布顺序登记在工作区根的 `series.json`，那是本机文件，不入库。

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
| [script/storyboard.md](./script/storyboard.md) | Stage ⑥ 分镜表，18 镜；前四列给实现和机器门看，第五列 Visual Lock 只写在要人工验收的两镜上 |
| [script/voice-onsets.py](./script/voice-onsets.py) | 量配音落点，生成 [voice.ts](./video/src/design/voice.ts) |
| [script/approvals.json](./script/approvals.json) | 主人点头的记录，`approve script`、`approve draft` 写入；英文版在 `approvals.en.json` |
| `script/narration*.json`、`video/src/chapters.json`、`video/src/series-layers.json` | `build` 的派生物，不手改 |
| `scripts/*.py` | 薄包装，转到 vibe-video 的 `scripts/` |
| [video/](./video/package.json) | Remotion 独立 pnpm 工程；五幕场景在 `video/src/scenes/`，概念色在 [theme.ts](./video/src/design/theme.ts) |
| [video/src/components/stage.tsx](./video/src/components/stage.tsx) | 本集的公共画面件：回路图、窗口、卡片、标签；同目录的 `anchors.ts` 管落点换算，`SubtitleRule.tsx` 是字幕补丁，`ChapterRule.tsx` 是顶栏补丁 |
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

# ④ 场景：类型检查和测试，再出中英两版草渲并体检
cd $P/video && pnpm install && ./node_modules/.bin/tsc --noEmit && pnpm test:visual && node --test scripts/motion.test.ts
cd - && uv run --no-project $T/scripts/pipeline.py --project $P render --lang zh &&
  uv run --no-project $T/scripts/pipeline.py --project $P qa --video out/draft.mp4 --check --last-n 6 --lang zh
uv run --no-project $T/scripts/pipeline.py --project $P render --lang en &&
  uv run --no-project $T/scripts/pipeline.py --project $P qa --video out/draft.en.mp4 --check --last-n 6 --lang en

# ⑤ 主人看过草渲以后记点头，中英各记一次。--said 写主人原话，照抄下面这个占位符会被拒收
uv run --no-project $T/scripts/pipeline.py --project $P approve draft --lang zh --said '<用户原话>'

# ⑥ 终渲、字幕、交付（连跑，前一条失败后面就不跑；英文版把 --lang 换成 en）
uv run --no-project $T/scripts/pipeline.py --project $P render --final --lang zh &&
  uv run --no-project $T/scripts/pipeline.py --project $P captions --lang zh &&
  uv run --no-project $T/scripts/pipeline.py --project $P deliver --lang zh
```

`video/` 装依赖要 pnpm 12 以上。PATH 上的 pnpm 版本不够时，用机器上已有的新版本的绝对路径，不要在嵌套工程里加参数绕过 workspace。

## 词级落点

场景里的动效按口播落点。`useAnchors` 给三个函数：`at` 取句首，`land` 取句内某个比例，`word` 按当前语言的原文找到某个词开口的那一帧。比例换算查的是 [voice.ts](./video/src/design/voice.ts)，里面是每句的起句静音秒和发声秒，由 [voice-onsets.py](./script/voice-onsets.py) 对逐句 mp3 量出来。换配音以后重跑这个脚本，不然落点还按旧配音算。

## 实现要点

- 公共画面件在 [stage.tsx](./video/src/components/stage.tsx)，只收数值 prop，自己不动效；动效在各幕场景文件里用运动层的 hook 算好再传进去。分镜和场景互比认的是 `w('p2-03', 'p2-05')` 这种字面形态，分镜表里的句区间改了，场景里要跟着改。
- **字幕单行靠集内补丁。** 冻结骨架的 `Subtitle.tsx` 给 `text-wrap` 赋空值时，会把单行档的 `white-space: nowrap` 一起抹掉（[踩坑记录 I-295](../../../../../../docs/.agents/issue.md#I-295)）。[SubtitleRule.tsx](./video/src/components/SubtitleRule.tsx) 往文档里注一条 CSS 把它钉回去，每个场景的根节点挂一次。上游修掉以后，删掉这个文件和五处引用。
- **顶栏当前幕的进度是段底细线，也靠集内补丁。** 冻结骨架的 `ChapterProgress.tsx` 让亮填充从段左缘往右扫、扫过的字翻成深色，幕头那一小块白块正好压在章节名的首字上（[踩坑记录 I-296](../../../../../../docs/.agents/issue.md#I-296)）。[ChapterRule.tsx](./video/src/components/ChapterRule.tsx) 把当前幕的填充改成贴着段底的 3px 细线，幕尾 16 帧长回整块，接上骨架「播过的幕是整段亮块」的样子；五个场景的根节点各挂一次，传 `scene`。v2 已给裁切层里的深色章节名补上 `top: auto !important; bottom: 0 !important;`，幕尾长回整块时两层字基线对齐，不再重影。顶栏的章节名来自 [narration.en.md](./script/narration.en.md) 的幕标题行，`build` 每次重写 `chapters.json`，英文幕标题要放得进最窄的一格（P0，文字宽 117px，见 [I-297](../../../../../../docs/.agents/issue.md#I-297)）。
- 草渲按 1080p 出（[pipeline.toml](./pipeline.toml) 的 `draft_scale = 1.0`）：草渲是审片版本，全尺寸才看得出字号和版式。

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
