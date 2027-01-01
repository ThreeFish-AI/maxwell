# Stage ⑩ 终渲与交付（skill 规格 · 10）

> 前置：Agent 照 [09「人工目检清单」](./09-render-qa.md) 看过抽帧，没有遗留问题；过了 ⑨ 门（[02「停下来给用户看」](./02-planning.md)）；文稿与音频已冻结（末次 TTS 产物即可——默认 edge；克隆重配仅在本人显式触发后存在，不是终渲前置）。

**目录**：终渲 · 改一句只渲一句 · 交付件清单 · 交付归档 · 平台合规 · 换机 / 换 worktree 重建 runbook

## 终渲

**终渲只消费既有音轨**（`video/public/audio/` 的 manifest + mp3），**不触发任何 TTS**：未显式重配时音轨＝edge 草声，直接以 edge 成片交付即合法路径（「edge 终声集」，见 [07](./07-tts-voice.md)「两档生命周期」）。

```bash
# codec/crf/pixel-format/audio 已固化在 remotion.config.ts
uv run --no-project $T/scripts/pipeline.py --project $P render --final
```

**关于并发**：并发度是机器属性、不进共享配置（见 §渲染硬化）。但 `remotion benchmark`
**对本类长片不实用**——它要按不同并发把整片渲多轮，25000 帧规模下 20 分钟不出结果
（2026-08-20 实测放弃）。实践口径：直接用 Remotion 默认并发（它已按 CPU 核数自适应）；
仅当终渲耗时明显异常时，才对**单幕**做 `--frames=<区间>` 的小样对比来选 `--concurrency=N`。

**⚠️ 渲染分两段，`Rendered N/N` 不等于完成**：先「渲帧」再「编码」，日志分别打 `Rendered i/N` 与 `Encoded i/N`。只盯 `Rendered` 会在编码进行到 ~20% 时误判完成。骨架钉版的 Remotion（4.0.529 起）在编码期间不写终名：成片先写进程私有临时件，再写同目录的 `*.remotion-in-progress` 候选件，编码成功才改名到 `out/*.mp4`，中断时终名要么不存在、要么仍是上一版完整成片，只可能多出候选件残片；终名下已有上一版成片时，它在本轮编码期间原封不动，此时拿它去抽帧 QA 会得到假结论。仍在旧代骨架（Remotion 4.0.512）上的存量集直写终名，中断会留下体积远小于最终值的截断件。判完成一律以编排层的 `>> render 完成` 标记（或进程退出）为准，勿以帧计数为准。

**耗时口径**（2026-08-21 实测，M4 / 25642 帧 / 14:14 成片 / 170 句配音）：

| 阶段 | 墙钟 | 产物 |
|---|---|---|
| 草渲 0.5x + jpeg60 | **6.0 分钟** | 960×540，31.2 MB |
| 终渲 1080p + jpeg90 | **8.2 分钟** | 1920×1080，42.1 MB，视频 196 kb/s + 音频 189 kb/s |

即整片渲染是**分钟级**，远快于配音（同集 TTS 2.1 小时）。排期上「渲染慢」是错觉——
真正的长尾在配音；渲染可以放心多轮迭代（改一处场景重渲全片只要 8 分钟）。

渲染主机约束：**macOS + PingFang SC/Songti SC/SF Mono 系统字体**（三集未内嵌 CJK 字体，Linux/CI 渲染不在支持范围；重启触发器见 [08 事实条（字体可复现性）](./08-remotion-implementation.md)——渲染迁 Linux/CI，或 Remotion 5.0 将 validateFontIsLoaded 默认翻 true 时必须内嵌子集字体）。

## 改一句只渲一句

`pipeline.toml` 里 `[render] reuse = true`（新集的模板就是这么写的），或者 `render` 加 `--reuse`：改一句配音、一行字幕、一镜画面以后，只渲真的变了的那几段，别的段用上次渲好的，接起来跟从头渲的一样。草渲、终渲都认；草渲和终渲的尺寸、画质写成一样的集，点头以后出终片一段都不用再渲。要从头渲一整版，加 `--no-reuse`。

- **怎么认出变没变**：不打灯把全片跑一遍，每一帧按摆好以后的样子算指纹：每盏灯那一刻的机位，每样东西的位置、形状、材质、贴图上画的字，再加画面那一层的字。算的是样子，不是代码，所以前面一句变长、后面整体往后挪，指纹不变。位置、透明度这些小数取整，屏幕上的字一个字符都不差才算没变。照镜头和句子切段，一段里各帧的指纹合起来就是这段的名字。灯光代码、颜色表、字体、依赖版本、浏览器、系统版本、渲染参数也算在名字里，改了就全部重渲。
- **宁可多渲**：认不出来的东西、没收到指纹的帧，当成变了。接好以后还要核：总帧数、每帧放的时刻、每帧的字节跟段里的一样，声音跟画面一样长；再抽 4 帧旧段重渲，跟整片里的比，对不上就报错，不交片，上一版原样留着。
- **重配音不会整片作废**：改稿、重配音以后脚本会自动重写 `video/src` 里的三份文件：`chapters.json`、`series-layers.json`（`build` 写的）和 `design/voice.ts`（`voice-onsets.py` 写的，中英共用一份）。它们画出来什么，指纹逐帧算得到，记在 `prints.json` 的 `seen` 里，不算管全片的。系列要是多了一份会自动重写的文件，得添进 `seen`，不然改一句就整片重渲，见 [台账 I-165](../docs/.agents/issue.md#I-165)。
- **声音另外算**：换了配音、改了句间停顿，或者管全片的代码变了，才重混一遍，一分多钟。只改场景和道具，用上次混好的。
- **断了接着渲**：一段渲好就入库，再跑一次只渲剩下的。库里的段被截断、是空的、帧数不对，用之前都认得出来，只重渲那一段。
- **段库**：`~/Library/Application Support/vibe-video/render-store/<集>/<语言>/`，在工作区外面，工作区删了它还在。一版片子多大它就多大（第一集四分钟 1080p，一种语言 59 MB），之后每改一次只多出变了的那几段。30 天没用过的段，渲染的时候自己会清；整个文件夹删掉也没事，下次全渲一遍就又有了。
- **哪些集能用**：画面代码要会报指纹，认的是 `video/src/look/prints.json` 这张单子，眼下只有自带画风的系列有（[claude-code-viral](https://github.com/ThreeFish-AI/maxwell/blob/main/data/videos/source/series-assets/claude-code-viral/README.md)）。通用骨架和 HyperFrames 的集开着也照旧整片渲，会说一声。
- **场景怎么写才省得下来**：会动的东西从本镜头头一帧或者某个词算起，别直接用片头算起的时刻（`0.2 * t`、`blink(f)`）。用了绝对时刻，前面长出一帧，后面每一帧都真的变了，只好全渲。
- **会点名要闪的帧**：同一帧换个次序算，出来的不一样，跑的时候会说是哪一段、第几帧。这是场景里有东西不是每一帧都写（比如影子只在一种走法里开关），整片渲时三个页面轮着来，就会一帧有一帧没有，见 [台账 I-164](../docs/.agents/issue.md#I-164)。

## 交付件清单

```bash
# 字幕（B 站/YouTube 上传件；cue 终点不含句间停顿——外挂字幕静默期不留字）
uv run --no-project $T/scripts/captions.py --project $P

# 交付归档（根路径 = --root 一次性 或 env VIBE_VIDEO_DELIVER_ROOT 持久；机器属性不进 toml）
uv run --no-project $T/scripts/pipeline.py --project $P deliver
```

**双语集（en 版）**：英文草渲过 ⑨ 门 → 终渲 `pipeline.py --project $P render --final --lang en` → `out/final.en.mp4`；字幕 `captions --lang en` → `out/captions.en.{srt,vtt}`；归档 `deliver --lang en` → `<根>/<系列id>/<集标题> vN.en.mp4`（**版本号按语言独立**，与 zh 版互不抬号；标题暂仍取 series.json 的 zh 标题——英文标题字段属后续演进），字幕按 `captions.en.{srt,vtt}` 同名带出为 `<集标题> vN.en.{srt,vtt}`。完成行按语言分打（`>> render 完成（en，…s）`），某语言失败不打该语言完成行。Agent 自动化抽帧自检一律走 Headless `qa_frames.py` / `remotion still`（严禁自动拉起可见浏览器窗口）；仅当用户显式要求人工交互预览英文版时才运行 `remotion studio --props='{"lang":"en"}'`。

- [ ] `out/final.mp4`（1080p30，h264/aac192K；`remotion ffmpeg -i` 核流摘要）
- [ ] `out/captions.srt` + `out/captions.vtt`（系列说了不要字幕文件的跳过）
- [ ] 封面帧（可从 `qa_frames.py` 挑一张标题卡帧，或 `remotion still` 单渲）
- [ ] 全片逐幕抽帧复检 + `--last-n 6 --check`（时长在末次 TTS 后又位移过——edge 或克隆皆同，勿复用此前结论）
- [ ] 交付时长以 `total_duration_in_frames`（timeline.py 纯函数）**现算**，登记时连复算式一起写（`= 23820 帧 @30fps = 794.00s` 形态）——勿抄上次输出/README/series.json 里的旧数字：四集曾统一短 2.19s（登记值取了音轨末点而非含 `tailSec` 的片尾），有复算式的那一集才对（ISSUE-171）
- [ ] `pipeline.py check` 实测口径在预算窗内
- [ ] deliver 归档副本（根路径已配置时）：`<根>/<系列id>/<集标题> vN.mp4`（同名 vN[.en].srt/.vtt 字幕一并带出；缺失打提示）
- [ ] RSI 台账复查（非阻断）：制作中发现的 Skill 缺陷/改进已按 [RSI.md](../RSI.md) 登记台账；建模经验信号已追加 [建模手册](MODELING-PLAYBOOK.md) 候选区、候选区非空则启动策展子代理（均无则跳过）

## 交付归档（deliver）

`out/final.mp4` 是**新鲜渲槽位**（重渲即覆盖、gitignored）；`deliver` 把成片复制进统一归档根 `<根>/<系列id>/<集标题> v<N>.mp4`——系列子目录与集标题取自 `$W/series.json`（发布顺序 SSOT），版本号扫目录自增：首投 v1，**内容变化才升版**，同字节重投打印跳过不产生重复副本；改题后新题另起 v1、旧版本原样保留。成片落位的同段把 out/ 下 captions[.en].{srt,vtt} 按同名带出（缺失格式打提示且不阻塞成片交付）。字幕已经画在片子里的系列，旁边再放一份同名的，播放器会自动加载、叠出第二层：在工作区的 `series-assets/<系列>/series.toml` 里写 `captions = false`，这个系列套了画风的集，`deliver` 不带也不提醒，`all` 也不导；单独跑 `captions` 照样能导到 `out/`。

- **配置渠道**：`--root ~/Documents/video`（一次性 / prompt 指定）或 `export VIBE_VIDEO_DELIVER_ROOT=~/Documents/video`（持久统一配置，可写 shell profile / Claude Code settings env）。根路径是机器属性，不写进受版本控制的 toml（同 tts.server / tts-store 立场）；两渠道皆无时 deliver 大声退出并列出用法。
- **agent 契约**：用户在 prompt 中给出目标路径时，`render --final` 成功后**显式**执行 `pipeline.py --project $P deliver --root <路径>`，并建议用户以 env 固化。`render --final` 刻意不自动串联 deliver——本规格把编排层 `>> render 完成` 标记钉为判完成唯一信号，串联外部写操作会在失败时产生「标记已打 + 退出码非零」的混合信号。
- 先 `deliver --dry-run` 预览目的地与下一版本号，确认后再实投。
- **收尾关服务与浏览器终扫（I-033）**：deliver 成功后，按 [07-tts-voice.md](./07-tts-voice.md)「服务生命周期」判在用并关闭 IndexTTS 服务端（同机无其他使用者时），并执行一次 `uv run --no-project $T/scripts/pipeline.py --project $P doctor --clean-browsers`（详见 [PIPELINE.md §十](./PIPELINE.md)）回收任何 `ppid=1` 的自动化 Chrome 孤儿进程（含 Headless 与自动化可见实例，不动用户日常 Chrome）——制片会话不留常驻服务、不留浏览器孤儿进程。

## 平台合规（发布前自查）

- 合成语音标注：B 站/YouTube 对 AI 合成语音有披露要求，按平台当期规则标注；
- 许可：Remotion（>3 人公司需商业授权）；IndexTTS-2.5（bilibili 模型许可，个人/研究可用，商用联系 indexspeech@bilibili.com）——详见 [references/PIPELINE.md §八](PIPELINE.md)；
- 声音克隆仅为本人自愿克隆；克隆他人声音须书面同意（[VOICE-CLONING.md §八](VOICE-CLONING.md)）。

## 换机 / 换 worktree 重建 runbook

git 只带走入库字节——`out/` 渲染产物、archify 的 mp4/末帧 PNG（派生产物）、分集 mp3、
`voices/`（生物特征）与 `node_modules` 都不随 clone 走。因此**换一个 worktree/机器就要重建一次，
这是常规操作而非异常路径**。按依赖序六步（TTS 可恢复时总量级 ≈ 1 小时，对比整集重合成 2 小时）：

1. **装 skill**：照 [README 的安装](../README.md#三安装)取下来并软链，或设 `VIBE_VIDEO_HOME`（见 [PIPELINE.md §路径变量约定](./PIPELINE.md)）——
   工作区/分集薄包装靠它解析机制，缺席是大声失败而非静默跳过。
2. **`cd video && pnpm install`（裸 install，勿加 `--ignore-workspace`；必须先于 archify 录制）**：
   录制器要起 Remotion 打包浏览器，`node_modules` 半残会在录制中途裸 traceback。构建许可配在
   `video/pnpm-workspace.yaml` 的 `allowBuilds`——加 `--ignore-workspace` 会把它一并忽略，
   直接以 `ERR_PNPM_IGNORED_BUILDS` 中断安装留下半残。
3. **TTS 恢复（按引擎分派，I-040）**：
   - **edge 终声集**（合法路径，见 [07「两档生命周期」](07-tts-voice.md)）：无需 IndexTTS
     服务，原参数重跑 `pipeline.py tts`（秒级幂等回收）。
   - **indextts 集**：先起 IndexTTS 服务（[VOICE-CLONING §二](VOICE-CLONING.md)）→
     `pipeline.py tts --plan` 对账——**零待合成**（集里留着已加速的 mp3 时不算数，以 `tempo_audio.py --check` 为准）：原参数照带 `--final-voice` 重跑
     `pipeline.py tts`（机器级 tts-store 按 digest 逐句回收、整集零重合成，缓存口径见
     [VOICE-CLONING §六](VOICE-CLONING.md)；I-040 延续条款：恢复操作照带授权即可）；
     **有待合成**（store 丢失即整集重合成）＝新的一次显式要求，先向本人确认再跑。
     换 worktree 须先从旧工作区/私有录音恢复 `voices/` 并过 `refs.py verify`（参考音频
     不随 git 走）；换机则随行拷贝 tts-store 目录（或以 `VIBE_VIDEO_TTS_STORE` 指位）。
4. **archify 全量重录（~45 分钟）**：`uv run --with playwright python
   $T/scripts/record_archify_all.py --project $P`（串行是刻意的：多实例互抢 CPU/GPU 资源
   会掉帧——headless 无前台焦点——静默污染产物；浏览器进程纪律见
   [PIPELINE.md §十](./PIPELINE.md)）。驱动录后自动对录前 sidecar 的 `capture_fps` 基线逐章比对，**退化超 10%
   即 WARN 点名**，按点名 `--only <slug> --force` 补录——`--min-fps` 与该 WARN 都只告警不失败，
   不处理的降质素材会绿着门进片。录完跑 `$T/scripts/archify_lead.py --project $P`
   （漏跑 = 白闪进片；覆盖门会按图点名 lead 全 0 的图，但只是 WARN）与
   `$T/scripts/archify_manifest.py --project $P`。
5. **build / check**：`pipeline.py build` 重建 narration.json 派生物 → `pipeline.py check`
   （含画面文字复述口播门与 archify 覆盖门）→ `video/` 内 `tsc --noEmit`。
6. **render**：草渲 + 抽帧 QA（[references/09](./09-render-qa.md)）→ 过 ⑨ 门 → 终渲（本文件上文）。
