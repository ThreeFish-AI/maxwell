# 《AI 会写代码，为什么还要你替它按回车？》科普视频工程

> 交付状态：**内容层完成，文案待审**（2026-12-30）。取证、策划案、中英逐字稿和 ④⑤ 校验都已落盘；还没配音，没写分镜和场景，没渲染。标题、钩子、封面是从候选里自动选定的，等人工复核，候选表在[策划案](./script/planning.md)第 2 节。发布顺序登记在工作区根的 `series.json`，那是本机文件，不入库。

## 这一集讲什么

一句话：模型连回车都按不了，一个三十来行的循环替它动了手，循环什么时候停还有两个版本。信源是开源课程 Learn Claude Code 的第 1 章 Agent Loop（MIT）。[中文主稿](./script/narration.md) 56 句 1088 字，[英文译稿](./script/narration.en.md) 716 词、按句 id 对齐，各估 4.0 分钟。口播里不点来源的名，署名在[信源台账](./research/sources.toml)和本文件里履行。

## 目录结构

| 路径 | 说明 |
|---|---|
| [research/gl-notes.md](./research/gl-notes.md) | Stage ① 的 C 型冻结件：精读正文逐字冻结，附录 B 是本集的复算记录和补充出处 |
| [research/sources.toml](./research/sources.toml) | 原始信源台账，10 条，`source_ledger.py verify` 核指纹 |
| [research/source-archive/](./research/source-archive/README.md) | 两条轨的 s01 文件和 LICENSE 的字节副本 |
| [script/planning.md](./script/planning.md) | Stage ② 策划案，六节，含钩子、标题、封面候选和分幕表 |
| [script/narration.md](./script/narration.md) | Stage ③ 逐字稿，**★单一事实源** |
| [script/narration.en.md](./script/narration.en.md) | 英文译稿，句 id 一对一对齐 |
| [script/review/](./script/review/README.md) | ④ 的三份核验表，⑤ 的评审记录和改动表 |
| `script/narration*.json`、`video/src/chapters.json`、`video/src/series-layers.json` | `build` 的派生物，不手改 |
| `scripts/*.py` | 薄包装，转到 vibe-video 的 `scripts/` |
| [video/](./video/package.json) | Remotion 独立 pnpm 工程，概念色在 [theme.ts](./video/src/design/theme.ts) |
| [pipeline.toml](./pipeline.toml) | 本集可执行参数的唯一来源（字段表见 [vibe-video 的 references/PIPELINE.md](https://github.com/ThreeFish-AI/vibe-video/blob/main/references/PIPELINE.md)） |
| `out/` | 渲染产物，本轮没有生成，不入库 |

## 复现流水线

```bash
# 在工作区内执行。$T/$W 的定义见 vibe-video 的 references/PIPELINE.md 路径变量约定
P=$W/episodes/claude-code-viral/s01-agent-loop

# ① 信源核验
uv run --no-project $T/scripts/source_ledger.py --project $P verify

# ② 逐字稿派生 + 配音前内容门（中英各一次）
uv run --no-project $T/scripts/pipeline.py --project $P build
uv run --no-project $T/scripts/check_script.py --project $P --pre-tts
uv run --no-project $T/scripts/check_script.py --project $P --lang en --pre-tts

# ③ 配音（文案点头之后才跑；中英各一次）
uv run --no-project $T/scripts/pipeline.py --project $P tts
uv run --no-project $T/scripts/pipeline.py --project $P tts --lang en

# ④ 分镜、场景、渲染与体检（写了分镜之后，② 里的 --pre-tts 换成 check --check-scenes）
cd $P/video && pnpm install && ./node_modules/.bin/tsc --noEmit
cd - && uv run --no-project $T/scripts/pipeline.py --project $P render
uv run --no-project $T/scripts/pipeline.py --project $P qa --video out/draft.mp4 --check

# ⑤ 终渲、字幕、交付（三条连跑，前一条失败后面就不跑）
uv run --no-project $T/scripts/pipeline.py --project $P render --final &&
  uv run --no-project $T/scripts/pipeline.py --project $P captions &&
  uv run --no-project $T/scripts/pipeline.py --project $P deliver
```

`video/` 装依赖要 pnpm 12 以上。PATH 上的 pnpm 版本不够时，用机器上已有的新版本的绝对路径，不要在嵌套工程里加参数绕过 workspace。

## 内容修改守则

- 逐字稿只改 `script/narration.md`；`narration.json` 和 `manifest.json` 是派生物。
- 改了中文主稿要同步英文译稿，再跑 `build --lang en`，失配的句会被点名。
- 时序常数只在 `video/src/timing.json`（timing.ts 和 Python 侧的 timeline.py 共读）。
- **口播永不出现他集标题与集数序号**，顺序只在视觉层和 `series.json`（`check_series.py` 执法）。
- 走查例里的命令和输出是本集构造，登记在 [gl-notes 附录 B.4](./research/gl-notes.md)，不作实测断言。
- 骨架冻结档位见 [vibe-video 的 skeleton.toml](https://github.com/ThreeFish-AI/vibe-video/blob/main/assets/video-skeleton/skeleton.toml)，改动前先跑 `uv run --no-project $T/scripts/verify_skeleton.py`。

## 许可

口播内容整理自开源课程 Learn Claude Code（MIT，Copyright (c) 2024 shareAI Lab），出处逐条登记在 [sources.toml](./research/sources.toml)；画面和口播文本为原创。
