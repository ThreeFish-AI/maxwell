# VoiceStudio v0.6.3 应用评估

它是套在别人语音模型外面的一层壳：界面、接口、引擎调度、文字预处理和水印是它写的，发声的都是别人的模型，默认那个来自 k2-fsa [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/LICENSE-NOTICE.md#L47-L54]。经它跑 IndexTTS 2.5，多出接口、读音词典和水印，少掉束搜索与采样参数，没理由更好听；中文逐字时间它给不准。全部读代码和文档得出，没实跑。

## 1. 12 条

| 需求 | 结论 | 依据 |
|---|---|---|
| 1 中英克隆 | 官方说能 | IndexTTS 2.5 的说明写着「It supports Chinese, English」 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/engines/indextts.md#L4] |
| 2 中英混读 | 要实测 | 英文满 800 字符才切开 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/api/routers/generation.py#L2228]。中文按 2.5 倍折算，满 320 才切 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/chunked_tts.py#L77-L102]。我们最长一行中文 45 字、英文 152 字符，不会被切；混读自不自然没有官方数据 |
| 3 指定读音 | 能，限 IndexTTS 2.5 | 上游自己认尖括号写法 [https://github.com/index-tts/index-tts/blob/bf2e967fac7933197143b017a60820b1ad40c448/indextts/infer_v2_5.py#L38-L42]。外壳的文本清洗里没有改它的规则 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/text_normalization.py#L1146-L1169] |
| 4 一行一配、接得上 | 一行一配能，接得上要实测 | 默认把每条各自拉到峰值 -2 dBFS，峰值齐不等于响度齐，要传 raw 再自己统一 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/api/routers/generation.py#L942-L956]。它只留最近 200 条历史，按内容存还得用我们自己的库 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/api/routers/generation.py#L3459] |
| 5 情绪、停顿 | 能，限 IndexTTS 2.5 | 收 8 个数的向量，单给强度会报 422，得先乘进向量 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/api/routers/generation.py#L2327-L2331]。停顿写 `[pause 1.5s]` [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/expressive-speech.md#L18] |
| 6 逐字时间 | 中文不能，英文到词 | 时间是事后语音识别对的，按空格分词，没空格的中文整行算一个词，字平均摊，标头却仍写 recognized [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/speech_alignment.py#L17] |
| 7 mp3、批量、续跑 | 能，续跑自己做 | 不用开桌面应用，文档称它是「headless local speech」服务 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/speech-platform.md#L3-L4]。先出 WAV 再按编号取 mp3 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/api/routers/generation.py#L230-L236]。超时回 503 并带 Retry-After [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/api/routers/generation.py#L2525-L2535] |
| 8 速度 | 文档没写 | 官方速度表还是「No verified rows yet」 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/benchmarks.md#L31]。苹果实测只有零散几条：32 GB 机器上 OmniVoice 第二句 2.5 秒 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/perf/baseline.md#L99-L114]。8 GB 的 M1 内存吃紧，1 分 43 秒的声音跑了 496 秒 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/engine_routing.py#L148-L156]。都不是 M4 |
| 9 成本 | 能 | 软件免费，主环境 1.8 GB [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/perf/baseline.md#L59]。另装一份 IndexTTS 要 12 GB [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/sidecar_install.py#L634]。也能指向已装好的那份 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/engines/indextts/bootstrap.py#L12-L14] |
| 10 样本和文案 | 能留在本机 | 接口默认只绑 127.0.0.1 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/main.py#L2817]。样本存本机 voices 目录 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/core/config.py#L102]。下模型走 Hugging Face，连不上会自动改走 hf-mirror.com [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/endpoint_race.py#L59] |
| 11 许可 | 看用哪个模型 | 软件可商用 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/LICENSE-NOTICE.md#L11-L16]。IndexTTS 2.5 协议写「royalty-free limited license to Use the Model or any Derivative Work」，没禁有收益的视频 [https://huggingface.co/IndexTeam/IndexTTS-2.5/blob/main/LICENSE]。默认的 OmniVoice 非商用，有收益别用 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/config/model_licenses.json#L7-L10] |
| 12 断供 | 能退 | 代码和权重都在本机，停更照跑（推断）；样本是普通录音文件，随时能拿走 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/core/config.py#L102] |

## 2. 读到代码的几件事

- **经它跑 IndexTTS 2.5**：只放行 9 个参数，束搜索、温度、句间静音传不进去 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/engines/indextts/main.py#L113-L123]。固定加载情绪模型 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/engines/indextts/main.py#L393]。我们默认不载，约省 1.5 GB [/Users/cm.huang/orca/workspaces/maxwell/read-voicestudio/skills/arsenal/vibe-tts/scripts/vibe_tts_server.py:73]。它登记的设备里没有苹果显卡 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/engines/indextts/__init__.py#L156]。上游却会自己挑 mps [https://github.com/index-tts/index-tts/blob/bf2e967fac7933197143b017a60820b1ad40c448/indextts/infer_v2_5.py#L106-L107]。所以界面会写 CPU，实际多半在显卡上。命令行 `speak` 没有情绪参数，要情绪得直接调 `/generate` [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/cli/voicestudio_cli/__main__.py#L163-L178]。
- **云端模型**：不能当配音引擎。那个「OpenAI-compatible」引擎只管语音转文字 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/engines/openai-compatible-asr.md#L1-L4]。配音只认 GPT-SoVITS 的 `/tts` 协议，接云要写转接 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/tts_backend.py#L4175-L4192]。
- **默认开关**：听不见的水印开 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/watermark.py#L523]。视频角标开 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/watermark.py#L542]。统计关 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/core/analytics.py#L143]。错误报告关 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/core/diagnostic_reports.py#L489]。局域网共享关 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/main.py#L1051]。MCP 开，只在本机 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/main.py#L938]。桌面版每 6 小时查一次更新 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/electron/src/main/index.ts#L771]。
- **稳不稳**：82 次发布，近 30 天 6 个正式版 [https://api.github.com/repos/debpalash/VoiceStudio/releases?per_page=100]。前 100 名贡献者里一个人占 75% 提交 [https://api.github.com/repos/debpalash/VoiceStudio/contributors?per_page=100]。没关的有苹果芯片长文爆显存 [https://github.com/debpalash/VoiceStudio/issues/5120]。VoxCPM2 克隆带嗡声 [https://github.com/debpalash/VoiceStudio/issues/5137]。13.9 万星，增长正不正常看不出。

M4 上中英都能克隆、真用得上苹果显卡的。登记的设备不算数，代码注释写着「actual device selection lives in the engine's loader」 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/tts_backend.py#L661-L664]。内存线写给独立显卡：OmniVoice 6 GB [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/tts_backend.py#L2006-L2013]，dots.tts 约 6 GB [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/engines/audio-cpp.md#L56-L57]。

| 引擎 | 硬盘 | 权重许可 |
|---|---|---|
| OmniVoice（默认） | 3.27 GB [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/perf/baseline.md#L101] | 非商用 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/config/model_licenses.json#L7-L10] |
| OmniVoice MLX | 1.53 GB [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/config/models.yaml#L826] | 非商用 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/config/model_licenses.json#L2303-L2306] |
| OmniVoice GGUF | 约 945 MB [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/engines/omnivoice-gguf.md#L28] | 非商用 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/config/model_licenses.json#L2261-L2264] |
| dots.tts（走 audio.cpp） | 2.96 GB [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/config/models.yaml#L89] | Apache-2.0 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/config/models.yaml#L94] |
| VoxCPM2 | 环境 10 GB [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/sidecar_install.py#L936]。权重 5.0 GB [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/config/models.yaml#L610] | Apache-2.0，可商用 [https://huggingface.co/openbmb/VoxCPM2] |
| Qwen3-TTS 0.6B | 2.0 GB [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/config/models.yaml#L753] | Apache-2.0 [https://huggingface.co/mlx-community/Qwen3-TTS-12Hz-0.6B-Base-8bit] |
| IndexTTS 2.5 | 12 GB [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/sidecar_install.py#L634] | 免费，年收入过 RMB 1 billion 要另谈 [https://huggingface.co/IndexTeam/IndexTTS-2.5/blob/main/LICENSE] |

- **dots.tts 这条**：登记只写 CPU [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/engines/audiocpp/__init__.py#L196]。开跑时才选设备，Mac 上挑 Metal [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/engines/audiocpp/bootstrap.py#L522-L545]。模型卡给了中文和英文的克隆成绩 [https://huggingface.co/dots-studio/dots.tts-soar]。音标和拼音不认 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/pronunciation.py#L60-L66]。情绪说明传了也忽略 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/engines/audiocpp/__init__.py#L619-L624]。交回来的只有声音，没有时间 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/engines/audiocpp/__init__.py#L159-L174]。
- **同一个包的另两个**，也用 Metal。Breeze-TTS-2 连生成的声音都限非商用，有收益别用 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/engines/audio-cpp.md#L24-L29]。Fish Audio Drama 3 年收入低于 50 万美元才能商用 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/engines/audio-cpp.md#L33-L35]。要下载 18.93 GiB，24 GB 内存够不够没写 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/engines/audio-cpp.md#L182]。
- **在 Mac 上只跑 CPU 的**：CosyVoice 3 [https://github.com/FunAudioLLM/CosyVoice/blob/074ca6dc9e80a2f424f1f74b48bdd7d3fea531cc/cosyvoice/cli/model.py#L404]。Confucius4 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/engines/confucius4/main.py#L196-L197]。MOSS-TTS-v1.5 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/engines/moss_tts_v15/main.py#L293-L294]。Python 版 dots.tts [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/engines/dots-tts.md#L24-L26]。MOSS-TTS-Nano [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/engines/moss-tts-nano.md#L48]。

## 3. 怎么接

**甲，加转接小服务（先用它试）**：新写一个脚本，对外照旧 `/health`、`/synthesize`，里面转 `/generate`。`tts.py` 不改，`INDEXTTS_SERVER` 指过去 [/Users/cm.huang/orca/workspaces/maxwell/read-voicestudio/skills/arsenal/vibe-video/scripts/config.py:304]。`--engine-tag` 换新值，旧录音不混 [/Users/cm.huang/orca/workspaces/maxwell/read-voicestudio/skills/arsenal/vibe-video/scripts/tts.py:1265]。退回：地址改回来。

**乙，加第三个引擎**：改 [/Users/cm.huang/orca/workspaces/maxwell/read-voicestudio/skills/arsenal/vibe-video/scripts/tts.py:1130]、[/Users/cm.huang/orca/workspaces/maxwell/read-voicestudio/skills/arsenal/vibe-video/scripts/tts.py:1879]、[/Users/cm.huang/orca/workspaces/maxwell/read-voicestudio/skills/arsenal/vibe-video/scripts/config.py:91]、[/Users/cm.huang/orca/workspaces/maxwell/read-voicestudio/skills/arsenal/vibe-video/scripts/config.py:102]。`vibe-tts/scripts` 加一个客户端。退回：`tts.engine` 改回 indextts。

两种都要用 `bun run setup:api` 新装后端环境 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/install/macos.md#L200]。IndexTTS 先试着复用现有那份。语速系数要换算成 `speed`。情绪向量、注音、旧录音都在；束搜索和采样参数丢。

## 4. 只有实跑才知道

1. 同样本同种子，直跑和经它跑各 10 行：单行不慢于现在的 40 秒。
2. 跑一行时看显卡占用：确实在用显卡。
3. `<Claude|K L AO1 D>`、`<行|HANG2>` 各 3 行：读对，不念出符号。
4. 连配 10 行，传 raw：相邻响度差不过 1 LU，听不出换人。
5. 20 行夹英文：识别回来，英文词错不过 1 个。
6. 连跑 100 行：不爆显存，不越跑越慢。

## 5. 没查到、没读

没查到：M4 速度，各引擎真实内存（OmniVoice 除外），IndexTTS 许可算不算生成的声音，星数曲线。没读：安装指南全文、更新日志、手机端。`omnivoice/` 只读了估时长、切段、填空和训练盖格子那几段。

## 6. 精读交稿时没核到的（一行一条）

- 听知没过：两位听众用五句话复述，都没说「能不能商用由里面那个模型决定」。正文开头、§1、§5 三处写了，第二轮前把开头那句改成并排说，还是漏。
- 盲评没做：精修只补了 8 处半句话，没抽样请人比前后两版。
- 源稿对账的脚本门没全绿：剩下的是数字写法对不上（原文 3.0，正文 3）、数出来的数（25 个引擎编号）、按原文算出来的数（150 格、75 格），逐条看过，没有改。
- 单配一句不查缓存，是从代码里没找到调用推出来的，没实跑。
- 汉字之间加空格，换别的引擎会不会一字一顿，没测。
- VoxCPM2、dots.tts、Confucius4、Ming-TTS 的许可，它自己的许可表都标「未复核」，商用一栏填的是否；上面表里写「可商用」，依据是 Apache-2.0 本身。
- 默认模型 OmniVoice 的论文已补读，只有附录 C、D 的逐语言清单没细看。请人打的相似度是作者自己测的，它得 3.80（满分 5），Qwen3-TTS 3.65 [https://arxiv.org/html/2604.00688v3#S4.T2]。没请人比 IndexTTS 2.5、VoxCPM2、dots.tts，也没写请了几个人。
- 同一份里的速度是在 H20 上测的，原话是「We evaluate the inference speed of OmniVoice on an H20 GPU」 [https://arxiv.org/html/2604.00688v3#S4.SS3.SSS1]，跟 M4 没关系。
- 套上 VoiceStudio 以后的成品像不像，没找到谁测过；它那套分段存录音用在故事页和有声书页，有声书页不加标记时整章算一段，改一行整章重配 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/longform_parser.py#L134-L147]。
- 第 4 条说的峰值 -2 dBFS 只在 `/generate` 这类单句接口里做。长稿接口（故事页、有声书页）不做，原话是「is not called」 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/specs/longform/28-two-pass-acx-mastering.md#L13]。
- 长稿接口有个整本统一响度的选项，默认关着，要自己打开 [https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/api/routers/audiobook.py#L260]。
- 苹果显卡那几条都是读代码得出的，没在真机上看过占用。
- 最后照核对员的意见又改了两句，没再送核：§2.3「还不行，就告诉你丢了几块」，§3.1「外壳还加一个听不见的标记」。
