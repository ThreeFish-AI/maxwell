# 配音：直接用阿里 Qwen-Audio-4-TTS，还是接 VoiceStudio（2027-01-01）

## 选择

直接用阿里，不接 VoiceStudio。先配一小段给主人听，听过再定换不换。

## 为什么不接 VoiceStudio

它是外壳，说明里把发声的模型写成别人的作品：「the underlying TTS model by Han Zhu」[https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/LICENSE-NOTICE.md#L47-L54]。

经它跑 IndexTTS 2.5，不在名单上的参数会被丢掉：「Anything not in this set is silently dropped before the call」[https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/engines/indextts/main.py#L108-L123]。

云端模型当不了它的配音引擎：那个兼容 OpenAI 的引擎只做转写，「Point transcription at」[https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/engines/openai-compatible-asr.md#L1-L4]。

中文逐字时间不准，我拿一句「差别」后面停 2 秒的话跑过它的函数。真实时间是「全 2.50」[data/drafts/tts-choice-align.txt:2]。它给的是「全1.00」[data/drafts/tts-choice-align.txt:3]。

默认模型 OmniVoice 的权重不许商用：「"commercial_use": false」[https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/config/model_licenses.json#L7-L10]。

苹果电脑上的速度，官方表还是空的：「No verified rows yet」[https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/benchmarks.md#L31]。

能装进它、又上了盲听榜的，中文是 Breeze TTS 2（994），阿里是 1373 [https://artificialanalysis.ai/text-to-speech/leaderboard/controlled-voice?accent=zh]。英文最高的 Ming-3.0-tts 是 1072，阿里是 1274 [https://artificialanalysis.ai/text-to-speech/leaderboard/controlled-voice]。中英两个榜上，差距最小也有 202 分 [data/drafts/tts-choice-count.txt:4]。

## 为什么用阿里

别人实测，约 10 秒的克隆声音 2,240 到 2,375 毫秒返回 [https://zenn.dev/mei999/articles/qwen-audio-4]。本机一句约 40 秒，一集 45 句约 30 分钟 [/Users/cm.huang/orca/workspaces/maxwell/viral-s02/.temp/times.md:21]。

字级时间戳「复刻音色支持此功能」[https://help.aliyun.com/zh/model-studio/qwen-audio-tts-http-api]。

平均一集中英 0.67 元，17 集 11.4 元 [data/drafts/qwen-audio-4-tts-count.txt:19]。

中文榜克隆的是中文母语者：「both recorded by native speakers」[https://artificialanalysis.ai/methodology/text-to-speech]。

## 用阿里要舍掉的

阿里说「绝不会将您的数据用于模型训练」，但「将存储模型与应用调用时产生的数据」[https://help.aliyun.com/zh/model-studio/privacy-notice]。

克隆的声音「不能跨模型使用」[https://help.aliyun.com/zh/model-studio/voice-cloning-user-guide]。

## 声音不想出电脑时的备选

dots.tts 是 Apache-2.0，自己测的中文相似度 81.0，IndexTTS 2 是 76.5 [https://github.com/studio-dots-ai/dots.tts/blob/4cf7d6b13f42066f97784e7d7cf2a9ed5f956997/README.md#L578-L592]。苹果电脑上有用显卡的运行程序：「macOS arm64」那行写着「Metal + CPU」[https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/engines/audio-cpp.md#L47]。

## 主人要做的

「先完成实名认证」，登录后「系统会自动开通百炼服务」[https://help.aliyun.com/zh/model-studio/new-free-quota]。免费额度「通常两小时内生效」[https://help.aliyun.com/zh/model-studio/new-free-quota]。「免费额度用完即停」这个开关「默认关闭」[https://help.aliyun.com/zh/model-studio/new-free-quota]。
