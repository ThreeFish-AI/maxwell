# Qwen-Audio-4-TTS 应用评估（2027-01-01）

12 条里没有被直接挡死的，有两件事只有主人能定：样本必须传到阿里云，跟现有规矩「声音样本 wav 永不入库、不贴进对话、不外传」[/Users/cm.huang/orca/workspaces/maxwell/read-qwen-audio-4/skills/arsenal/vibe-tts/SKILL.md:53] 冲突；克隆出来的音色搬不走。没有 key，接口没调过；第三方实测只找到一篇博客，没克隆过真人的声音 [https://zenn.dev/mei999/articles/qwen-audio-4]。

## 一、12 条

| 需求 | 结论 | 依据 |
|---|---|---|
| 1 本人声音，中英都要 | 官方说能 | 「该模型的系统音色和复刻音色均支持表中的语言、方言和口音」[https://help.aliyun.com/zh/model-studio/qwen-audio-tts-voice-list]。样本「推荐 10～20 秒」[https://help.aliyun.com/zh/model-studio/voice-cloning-user-guide]，12 秒够用 |
| 2 每行长度，夹英文 | 长度能，夹英文要实测 | 「单次最多 20000 字符」[https://help.aliyun.com/zh/model-studio/qwen-audio-tts-client-events]，中英夹着念得怎样，文档没提 |
| 3 指定读音 | 官方说能 | 「中文可通过拼音指定读音，英文可使用 CMU 音标」[https://help.aliyun.com/zh/model-studio/ssml-latex-user-guide]，现有标记可以用脚本转 |
| 4 一行一配，前后接得上 | 一行一配能，接得上要实测 | 存取是我们自己的脚本做的，它这边同一个 seed 也「不保证结果完全一致」[https://help.aliyun.com/zh/model-studio/qwen-audio-tts-http-api] |
| 5 情绪和停顿 | 官方说能，情绪向量不能 | 情绪改用一句说明，「instruction 长度上限为 100 个字符」[https://help.aliyun.com/zh/model-studio/non-realtime-tts-user-guide]，约 50 个汉字；停顿照旧在本机补 |
| 6 每个字几秒开口 | 官方说能 | 字级时间戳「仅适用于流式输出」「复刻音色支持此功能」[https://help.aliyun.com/zh/model-studio/qwen-audio-tts-http-api]。标点会并进后一个词，要自己对回原文 [https://help.aliyun.com/zh/model-studio/qwen-audio-tts-server-events] |
| 7 mp3、批量、重试 | 能 | 「可选 mp3、pcm、wav、opus」[https://help.aliyun.com/zh/model-studio/qwen-audio-tts-http-api]。超限返回 429，「通常在一分钟内自动恢复」[https://help.aliyun.com/zh/model-studio/rate-limit] |
| 8 速度 | 有人测过，要复测 | 那篇博客里，约 10 秒的声音 1.7 到 3 秒返回 [https://zenn.dev/mei999/articles/qwen-audio-4]。上限每分钟 180 次、并发 100 [https://help.aliyun.com/zh/model-studio/rate-limit]；在云端算，不占本机显卡 |
| 9 成本 | 能，钱算得清 | 平均一集中英 0.67 元，17 集 11.4 元 [/Users/cm.huang/.orca/bots/attention/data/drafts/qwen-audio-4-tts-count.txt:19]；本机不放模型，不占硬盘内存；平时管 key、余额和型号下线 |
| 10 样本和文案去哪 | 去向写了，存多久文档没写 | 都进阿里云，「绝不会将您的数据用于模型训练」，但「将存储模型与应用调用时产生的数据」[https://help.aliyun.com/zh/model-studio/privacy-notice] |
| 11 公开发布、有收益 | 能，带条件 | 代码和权重不开放；上传内容是自己的，「合成内容的知识产权仍归属于您」；发布「非真实信息」要「以显著方式予以标识」；商用没禁，只说「请您仔细评估」[https://terms.alicdn.com/legal-agreement/terms/common_platform_service/20230728213935489/20230728213935489.html] |
| 12 断供和退路 | 音色不能搬 | 音色「不能跨模型使用」[https://help.aliyun.com/zh/model-studio/voice-cloning-user-guide]；样本和配好的 mp3 在自己手里，可以去别家重新克隆 |

两条补充：

- 第 10 条：它能用「技术或者人工方式」审核输入和结果；用 Token Plan 个人版或 Coding Plan，输入输出还会拿去做「服务改进与模型优化」[https://terms.alicdn.com/legal-agreement/terms/common_platform_service/20230728213935489/20230728213935489.html]，所以走按量付费。只调 HTTP 接口不用装东西，只发请求本身。
- 第 12 条两处打架：下线页说「不晚于停止服务（EoS）前 3 个月」通知 [https://help.aliyun.com/zh/model-studio/model-depreciation]。条款却保留「在未经提前通知您的情况下」下架的权利 [https://terms.alicdn.com/legal-agreement/terms/common_platform_service/20230728213935489/20230728213935489.html]。

## 二、怎么接

都不用装东西，用 Python 自带的库发请求，key 放环境变量。都会丢：情绪向量和强度（要重写成说明或标签），旧录音一条都用不上，整集重配。注音不丢，发送前把 `<行|HANG2>` 转成 `<phoneme>`。

**接法 A，加第三个引擎（真要用就选它）**

- 新写 `vibe_tts_engine_qwenaudio.py`，照 edge 那份，重试和清半截文件都现成 [/Users/cm.huang/orca/workspaces/maxwell/read-qwen-audio-4/skills/arsenal/vibe-tts/scripts/vibe_tts_engine_edge.py:46]。
- 改 `tts.py`：引擎选项 [/Users/cm.huang/orca/workspaces/maxwell/read-qwen-audio-4/skills/arsenal/vibe-video/scripts/tts.py:1130]，分派在 1493 行，音色签名在 1591 行；352 行的终稿授权现在只拦 indextts，漏改就等于放行。
- 改 `config.py`：必填项从样本路径换成音色 ID [/Users/cm.huang/orca/workspaces/maxwell/read-qwen-audio-4/skills/arsenal/vibe-video/scripts/config.py:102]。
- 改 `pipeline.py`：传参在 [/Users/cm.huang/orca/workspaces/maxwell/read-qwen-audio-4/skills/arsenal/vibe-video/scripts/pipeline.py:853]，832 行的按句开关也要放开；`approvals.py` 137 行的引擎判断跟着改。
- 退回：`tts.engine` 改回 indextts，加 `--allow-voice-switch` 重跑，旧录音还在，原样取回。

**接法 B，本机转接（先试听用它）**

- 新写一个小服务，照 `/health` 和 `/synthesize` 应答 [/Users/cm.huang/orca/workspaces/maxwell/read-qwen-audio-4/skills/arsenal/vibe-tts/scripts/vibe_tts_server.py:738]，转手发给百炼。现有脚本不改，直接跑 `tts.py --server <转接地址> --engine-tag qwen-audio-4`。
- 坑：`--engine-tag` 不换，取出来的是 IndexTTS 的旧录音 [/Users/cm.huang/orca/workspaces/maxwell/read-qwen-audio-4/skills/arsenal/vibe-video/scripts/tts.py:1265]。这条路只收 mp3，时间戳传不回来，还是一句一句排队。
- 退回：关掉转接，去掉两个参数。

## 三、实跑才知道的

| 输入 | 算过（没写出处的线是我定的） |
|---|---|
| 1. 样本克隆一次，中英各 3 行，`prosody` 和 `similarity` 各念一遍 | 混进本机同句录音盲听，主人两种语言都认得出自己 |
| 2. 第 1 集 31 处标记转成 SSML，加 5 行带 Claude Code、Harness、MCP 的 | 读音全对，中英交界不断 |
| 3. 一行里同时放 `<phoneme>`、instruction 和 `[excited]` | 不报错，标签没念出声，情绪听得出变了 |
| 4. 10 行夹英文的，流式取时间戳 | 每个词跟 whisper 量的差不超过 0.25 秒，现有检查的线 [/Users/cm.huang/orca/workspaces/maxwell/read-qwen-audio-4/skills/arsenal/vibe-video/scripts/landing_anchor_check.py:29] |
| 5. 一幕 6 行分 6 次配，整套做两遍 | 连着听不出换人，音量差 1.5 dB 以内 |
| 6. 一集 45 行，同时发 10 行 | 2 分钟内跑完，不漏行，计费字符跟自己数的一样 |

## 四、没查到、没读的

- 四代技术报告：没找到，arXiv 上 0 篇。团队网站的语音合成只列到 3.0 [https://qwenaudio.github.io/]，内部结构没公开。
- 跟 IndexTTS 谁好：没有证据。发布稿只跟 4 家比 [https://ai.codefather.cn/news/2138664293233590274]；盲听榜中文 37 个、英文 59 个型号里都没有它 [https://artificialanalysis.ai/text-to-speech/leaderboard/controlled-voice]。
- 文档没写：SSML 能不能跟 instruction、`[标签]` 混用，`[标签]` 计不计费，重音数字（`AO1` 的 1）收不收。
- 坑：WAV 文件头的长度是错的 [https://zenn.dev/mei999/articles/qwen-audio-4]，用 ffmpeg 读，别用 Python 的 wave 库。
- 没读：官方 SDK 默认往外发什么（两种接法都不装它），新加坡站条款，实名流程。

## 五、到截止时间没核到的（都在精读里）

- 6.1 节表里补的那句（它和 Seed-TTS-3.0 都开着相似度增强）：照核对员给的补句加的，加完没再复判。
- 第 9、10 稿的 14 处小改：事实 4 处都有出处，其余是删字；没有再派读者重读。
- 正文 40 条外链能不能跳到那个词：只在存下来的网页里模拟过，没有逐条在浏览器里点；enable_llm_tn 那条可能只落在页首。
- 停服规则那页算不算协议第 13.1 条排在前面的服务说明或操作文档：协议没点名。按字面像是算，算的话提前 3 个月通知优先；我没把握。
- 92 个语言项里，一个语言项指一种语言还是一种口音：发布稿没写。
- 没有真人外行读过：读者、判分员、核对员都是模型代理。
