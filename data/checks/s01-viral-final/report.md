# 验收脚本：s01-agent-loop 的终渲和交付

**结论**：[check.py](./check.py) 写好了，在 `/Users/cm.huang/.orca/bots/attention/data/checks/s01-viral-final/check.py`，不带参数，在哪个目录都能跑。现在（没终渲，`s01-viral@b851940`）试跑是第 1 到 6 条红、第 7 条绿、第 8 条红、第 9 和 10 条绿，13 秒，退出码 1；第 8 条红是因为基准标签 `mx-final-base` 还没打。变异试跑 33 条全部符合期望：临时目录里照规矩做完以后第 1 到 6 条能绿，第 1、3、4、8 条做了假的都红。成片出来以后要多跑 6 组 `qa --check`，并行，今天机器忙着的时候实测 164 到 265 秒。有一件事要你先知道：`render --final` 现在会被 vibe-video 自己拦住，见第 5 节。

## 1 怎么跑

```bash
python3 -B /Users/cm.huang/.orca/bots/attention/data/checks/s01-viral-final/check.py
```

只用 Python 标准库，调的工具跟上一份一样（uv、node、pnpm、git）。脚本自己 `cd` 进工作区，路径全写死，不收参数，也不认 `VIBE_VIDEO_HOME`、`VIBE_VIDEO_WORKSPACE`、`MAXWELL_HOME`、`VIBE_VIDEO_TTS_STORE` 这几个能把它指到别处的环境变量。每项一行 ✅ 或 ❌ 加原句证据，最后一行是「全部通过」或「N 项没过」，退出码跟着走。哪一项的检查自己出了错，那一行写「检查自己出错了」，跟活没做完分得开。

脚本不往被验的地方写：② 的抽帧落在系统临时目录里集目录的复制品中，③ 的复算字幕也落临时目录，跑完即删。

## 2 十项各查什么

| 条 | 查什么 | 怎么查 | 现在 |
|---|---|---|---|
| 1 终渲成片 | `out/final.mp4`、`out/final.en.mp4` 在；1920×1080、30 fps、3 到 5 分钟；跟家目录的草渲差不过 1 秒；是 `--final` 出的 | 自己读 mp4 的 moov（沿用上一份的 `probe`，加认视频轨和音频轨），成片和草渲比 sha256；读 `pipeline.py status` 的「草渲点头」和「out/final」两行 | ❌ 没有 final |
| 2 qa | 中英各三组（全幕、末 6 句、beat 头部）都是 FAIL 0 · WARN 0 | 六组并行，各在一个集目录的临时复制品里跑；认抽帧行数、总结句原样、退出码 | ❌ 没有 final |
| 3 字幕 | `out/captions[.en].srt`、`.vtt` 四份在，条数等于逐字稿句数（57），是这一版配音和时序导出的 | 拿 `captions.py` 现算一份到临时目录，逐字节比；数 ` --> ` | ❌ 四份都没有 |
| 4 交付 | `~/Documents/video/claude-code-viral/` 下有 `<集标题> vN[.en].mp4` 和同名的 srt、vtt，都跟 `out/` 逐字节一致 | 标题读工作区的 `series.json`，起名和扫版本号用 `deliver.py` 自己的函数；跑 `deliver --dry-run` 要它说「与最新版本字节一致，跳过」；读 `pipeline.py status` 的归档行 | ❌ 目录没有 |
| 5 家目录收一份 | `videos.py` 的 SERIES 里有 `claude-code-viral`；`data/videos/finished/claude-code-viral/` 有中英成片；`check` 退出码 0 | 加载 `videos.py` 读 SERIES，复用它的 `digests` 跟交付目录逐个比哈希；真跑 `check`；README 里的成片数跟目录比 | ❌ 三样都没到位 |
| 6 文档状态 | 两份文档没有旧状态词，写明交付日期、两版时长、交付位置，标题封面那句照实改 | 正则，口径在第 5 节；日期跟成片落盘时间比，时长跟实测比 | ❌ |
| 7 过关线 | `check_series.py` 这一集 FAIL 0 · WARN 0、`verify_skeleton.py --strict` 0 行、`tsc` 退出码 0、两组测试全过 | 跟上一份一样跑，WARN 也数 | ✅ |
| 8 内容没动 | 逐字稿两份、分镜、`video/src/scenes/`、`video/src/chapters.json`、`video/public/audio/` 跟 `mx-final-base` 一样 | `git diff mx-final-base -- <路径>`，加标签里没有的新文件；配音不入库，另比整体摘要 | ❌ 标签不存在 |
| 9 只动该动的 | 相对 `origin/main` 改的文件都在允许的五处里 | 共同祖先到 HEAD 的 diff，加未提交的改动 | ✅ 77 个文件 |
| 10 能公开 | 提交里没有 mp3、mp4、wav 和别的音视频 | `git rev-list --objects origin/main..HEAD` 列出分支独有的每个 blob，扩展名和文件头两头认，中间版本也算 | ✅ 68 个 blob |

## 3 现在试跑的结果

```text
   被验的是 s01-viral@b851940（未提交 8 处）· vibe-video@99b9ab5 · 2026-12-30 10:36
   草渲基线：zh 草渲 268.84 秒（md5 c4676ccf，12-30 07:10）；en 草渲 254.19 秒（md5 e3017b4e，12-30 07:10）
❌ 1 终渲成片：没有 out/final.mp4；没有 out/final.en.mp4；zh 的草渲点头记录不是 ✅（还没点头，终渲会被拦）；zh 的 out/final.mp4 不是「✅ 新鲜」（待产出）；en 的草渲点头记录不是 ✅（还没点头，终渲会被拦）；en 的 out/final.en.mp4 不是「✅ 新鲜」（待产出）
❌ 2 成片 qa --check：zh 全部：没有 out/final.mp4，没体检；en 全部：没有 out/final.en.mp4，没体检
❌ 3 字幕：没有 out/captions.srt；没有 out/captions.vtt；没有 out/captions.en.srt；没有 out/captions.en.vtt
❌ 4 交付：没有交付目录 /Users/cm.huang/Documents/video/claude-code-viral；zh 的 deliver --dry-run 没说「与最新版本字节一致，跳过」（…videos/source/episodes/claude-code-viral/s01-agent-loop/out/final.mp4（先跑 pipeline.py render --final --lang zh））；zh 的归档现状是「没找到这一集的成片：/Users/cm.huang/Documents/video/claude-code-viral 里没有「AI 会写代码，为什么还要你替它按回车？ vN.m…」，该是「vN（日期），之后旁白没改」；en 的 deliver --dry-run 没说「与最新版本字节一致，跳过」（…eos/source/episodes/claude-code-viral/s01-agent-loop/out/final.en.mp4（先跑 pipeline.py render --final --lang en））；en 的归档现状是「没找到这一集的成片：/Users/cm.huang/Documents/video/claude-code-viral 里没有「AI 会写代码，为什么还要你替它按回车？ vN.e…」，该是「vN（日期），之后旁白没改」
❌ 5 家目录收一份：videos.py 的 SERIES 里没有 claude-code-viral；没有 data/videos/finished/claude-code-viral/；check「15004 个文件，2 个不对」，退出码 1
❌ 6 文档状态：README.md 还有「草渲待审」；README.md 没写交付位置（要写到 ~/Documents/video/claude-code-viral/）；README.md 还把标题跟封面绑在一起写着没看／待复核：「标题和封面是从候选里自动选定的，待人工复核」；README.md 没写主人 12-30 看过草渲、说可以；README.md 没写封面没单独看过；series.md 还有「草渲待审」「未终渲」「未交付」；series.md 没写交付日期；series.md 没写交付位置（要写到 ~/Documents/video/claude-code-viral/）；series.md 那句「标题与封面待人工复核」还在；series.md 还把标题跟封面绑在一起写着没看／待复核：「标题与封面待人工复核」；series.md 没写主人 12-30 看过草渲、说可以；series.md 没写封面没单独看过
✅ 7 过关线：check_series.py 提到这一集 FAIL 0 · WARN 0，全工作区「>> 系列一致性 · 5 系列 / 31 集 · 受检 1212 文件 · FAIL 264 · WARN 33」｜verify_skeleton.py --strict 提到这一集 0 行｜tsc --noEmit 退出码 0｜视觉层测试 14 过 0 败｜运动层测试 15 过 0 败
❌ 8 内容没动：基准标签 mx-final-base 不存在
✅ 9 只动该动的：相对 origin/main（a795139）改了 77 个文件、未提交 9 处，都在本集目录、series.md、vibe-video.toml、videos.py、issue.md 里
✅ 10 能公开：分支独有的 68 个 blob，按扩展名和文件头两头查，没有音视频
   用时 13 秒
7 项没过：第 1、2、3、4、5、6、8 条
（退出码 1）
```

跟任务书对不上的只有第 8 条：它红是因为 `mx-final-base` 现在还不存在（你补的那一条说的），标签打上以后它才开始真比。

第 5 条里 `videos.py check` 现在就是退出码 1，原因跟这件活无关：`data/videos/drafts/claude-code-viral/s01-agent-loop/` 下那两份草渲（12-30 07:10 放进去的）不在 `SHA256SUMS` 里，报「多了」2 个。交付完跑一次 `pull` 会重写清单，这个自然归零。

试跑时工作区里有修瑕疵那个 worker 的 9 处未提交改动（`P0EnterKey.tsx` 等场景文件、新加的 `AuditProbe.tsx`、`ChapterRule.tsx`），都在本集目录里，第 9 条照样绿。

## 4 变异试跑

33 条全部符合期望，原样输出和 harness 源码在同目录的 [mutate.log](./mutate.log)。

- 正向对照 6 条：临时世界里照规矩做完，第 1 到 6 条都绿。第 2 条的六组 qa 并行跑了 172 秒，抽帧 46、6、72、46、6、72。
- 第 1 条做假 3 条：成片是草渲改名（字节一样）；时长字段加 2 秒；时长字段减半。都红。
- 第 3 条做假 2 条：中文字幕删掉第 2 句（剩 56 条）；英文字幕条数还是 57 但改了一个词。都红。
- 第 4 条做假 4 条：交付目录里的成片改掉一个字节；字幕没带出还留着 `.part`；多出一个跟 `out/` 不一样的 v2；成片没按集标题起名。都红。
- 第 8 条做假 6 条：标签不存在；场景改一行，没提交和提交了各一次；章节标题改一个字；配音改一个字节（点名到 `en/p3-04.mp3`）；英文配音整目录没了。都红。
- 第 6 条顺带 7 条：留着「草渲待审」；多一句「未交付」；英文时长写错；位置没写到系列目录；加了点头那句但旧的「待人工复核」没改；没说封面没看过；交付日期写早一天。都红。

假成片是草渲改一个不影响播放的字段（`mvhd` 的 creation_time），所以「能绿」验的是脚本的逻辑，不是真的 `render --final` 产物。

## 5 我定的口径

**先要知道的一件事**：`pipeline.py status` 现在写着「草渲点头：还没点头，终渲会被拦」。vibe-video 的 `render --final` 要两种语言都有草渲点头记录才放行，记录用 `pipeline.py approve draft --lang zh|en --said '<主人原话>'` 写；而且它要求草渲比来源新。修瑕疵的 worker 改了场景文件以后，现在这两份草渲已经比来源旧，`approve draft` 会拒绝（我在临时目录里撞到过：`草渲比来源旧，开渲之后又变了：video/src/components/SubtitleRule.tsx…`）。所以做终渲的 worker 得先重出草渲、记下点头，才能 `render --final`。点头要主人原话，这一步得你问。

**第 6 条，文档要写成什么样**（集目录的 `README.md` 和 `data/videos/source/series.md` 各自都要）：

1. 任何位置都不出现「草渲待审」「未终渲」「未交付」。
2. 带「交付」或「归档」的那一句里写交付日期（`2026-12-31`、`12-31`、`12月31日` 都认），日期要等于成片落盘那天（`copy2` 保留源文件的修改时间，所以就是终渲那天；跨了零点的话，归档那天的日期也认）。
3. 两版时长都写，`4 分 29 秒`、`4:29`、`268.84 秒` 都认，跟实测差 1 秒以内。
4. 交付位置写到系列目录，同一行里有 `Documents/video` 和 `claude-code-viral`。
5. 有一行写了主人 12-30 看过草渲、说可以：同一行里有「草渲」、12-30 的日期、「看过／看了／点头／说可以／认可／同意／通过」之一。
6. 有一句写封面没单独看过：同一句（。；！？以内）里有「封面」和「没…看」「未…看」「待复核」这类话。
7. 「标题与封面待人工复核」不能留，标题也不能还跟封面连在一起写着没看或待复核。分开写就过，比如「主人 12-30 看过草渲说可以，封面没单独看过」。

**第 1 条多查了三样**，都是「是 `--final` 出的」这个要求的落地：成片跟草渲不是同一串字节（草渲是 jpeg 60、终渲是 jpeg 90，不可能一样，一样就是改名）；视频轨是 avc1、音频轨是 mp4a；上面说的草渲点头记录。脚本还会打印家目录两份草渲的 md5 前 8 位和修改时间，现在是制作层报告里那两份（`c4676ccf`、`e3017b4e`）。修瑕疵以后要是重出草渲并换掉家目录这两份，时长照样比，这一行会写「跟制作层报告里的不是同一份」。

**第 2 条在复制品里并行跑**。顺序跑六组我今天量到 505 秒（机器当时负载 12，Sophos 的扫描进程占着 1.4 个核），并行是 164 到 265 秒。每组把集目录复制到临时目录（不带 node_modules 和 out/）、拷一份成片再抽帧，所以不碰工作区的 `out/frames*`，也不跟别人抢。另外认抽了多少帧和总结句的原样：我撞到 `qa --check` 一帧没抽（参数被当成句 id 跳过）时照样打「FAIL 0 · WARN 0」、退出码 0，光看总结句会被空跑骗过。

**第 4 条**按 `deliver.py` 的规矩认：取目录里版本号最高的那一版跟 `out/final*.mp4` 比，有 v1 又有 v2 不算错；`.part` 残片算错。

**第 5 条脚本不自己跑 `pull`**。`pull` 会重写 `data/videos/README.md`（「收于」那天）和 `SHA256SUMS`，把 finished/ 和 takes/ 整个重克隆一遍，验收脚本替 worker 干这个不合适。脚本查的是 `pull` 退出码 0 留下的现状：`finished/claude-code-viral/` 跟交付目录逐个文件同哈希（就是 `pull` 自己比的那一步，复用它的 `digests`）；`check` 真跑，退出码 0；README 里 finished 那行的成片数等于目录里的 mp4 数（这个数只有 `pull` 写）。做活的 worker 把 `pull` 的输出行留给自己作证。

**第 8 条**照你补的那条做：基准是 `mx-final-base`，路径加了 `video/src/chapters.json`。配音不入库，`git diff` 管不到，所以把配音目录的整体摘要钉在脚本里（`AUDIO_SHA`、`AUDIO_N`、`AUDIO_NEWEST` 三个数，钉的是 12-30 05:38 配的那一份，232 个文件，主人看过的草渲用的就是它）。修瑕疵的 worker 如果动了配音，钉的数要在打标签以后换，命令是：

```bash
cd /Users/cm.huang/.orca/bots/attention/data/checks/s01-viral-final && python3 -B -c 'import check; print(check.audio_state(check.P / check.AUDIO))'
```

换完验收命令就变了，要走 `loop.py recheck`。

## 6 耗时

- 现在（没有成片）：10 到 16 秒，跑了四次。
- 成片出来以后：多出六组 qa，并行。机器忙时 164 到 265 秒，整份脚本估 3 到 5 分钟；机器闲时没测。`judge` 默认的 900 秒够用。

## 7 没测的，和顺带看见的

- 真的绿没见过：`out/final.mp4` 还不存在，「做完能绿」只在临时世界里用假成片验过。真成片的 moov 我只在两份草渲上读过（同一个 Remotion 4.0.529、同一份 `remotion.config.ts`）。
- ① 只读 moov，mdat 被截断它看不出，要靠 ② 的 qa 抽帧。
- 工作区 `series.json` 里这一集的 `status` 还是 `draft`，`statusNote` 还写着「未配音、未写分镜和场景、未渲染」。它是本机文件、不入库，任务书没列，我没查；做终渲的 worker 可能要顺手改。
- vibe-video 的毛病（走 rsi，我没改）：`pipeline.py qa --check` 零抽帧时照样打「FAIL 0 · WARN 0」并退出 0；多语言集的 `deliver` 连主语言也要显式 `--lang`，不然直接报错（制作层报告里的 I-291 是同一类）。
- 实际模型：会话记录 `3cfd274b-e5b1-44ef-9c4d-ac0e82ce7723.jsonl` 里 assistant 消息的 model 字段 139 条全是 `glm-5.4`，没有别的值；任务配置写的是 `claude-opus-5-6`。
