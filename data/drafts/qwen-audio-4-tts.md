# 阿里 Qwen-Audio-4-TTS 能不能满足科普视频配音的需求（2027-01-01）

## 逐项对需求

中英都能用克隆的声音念：「该模型的系统音色和复刻音色均支持表中的语言、方言和口音」，表里有普通话和英语 [https://help.aliyun.com/zh/model-studio/qwen-audio-tts-voice-list]。

现有的 12 秒样本够用：时长「推荐 10～20 秒，最长不超过 60 秒」，采样率「≥ 16 kHz」[https://help.aliyun.com/zh/model-studio/voice-cloning-user-guide]。样本可以直接随请求发，不用先放到公网：「支持公网可访问的 URL 或 Base64 Data URI」[https://help.aliyun.com/zh/model-studio/voice-clone-design-http-api]。「音色创建后会经过审核流程」[https://help.aliyun.com/zh/model-studio/voice-clone-design-http-api]。

要更像本人有专门的模式：「相似度优先模式，尽量保留参考音频的说话风格、语调和节奏」[https://help.aliyun.com/zh/model-studio/qwen-audio-tts-http-api]。

指定读音：「中文可通过拼音指定读音，英文可使用 CMU 音标」[https://help.aliyun.com/zh/model-studio/ssml-latex-user-guide]。

每个字的起止时间：「是否返回字级时间戳」「仅适用于流式输出」「复刻音色支持此功能」[https://help.aliyun.com/zh/model-studio/qwen-audio-tts-http-api]。

速度：qwen-audio-4-tts 每分钟 180 次、并发 100 [https://help.aliyun.com/zh/model-studio/rate-limit]。本机 IndexTTS 一句约 40 秒，空闲时一集 45 句约 30 分钟 [/Users/cm.huang/orca/workspaces/maxwell/viral-s02/.temp/times.md:21]。

价格：「1.4 元/万字符」，输出不计费，送 1 万字符，90 天内有效 [https://help.aliyun.com/zh/model-studio/model-pricing]。平均一集中英合起来 4792 个计费字符、0.67 元 [data/drafts/qwen-audio-4-tts-count.txt:18-19]。第 2 到 17 集 10.7 元；17 集每句都配三遍是 34 元 [data/drafts/qwen-audio-4-tts-count.txt:19]。第 1 集中英整集 5281 个计费字符 [data/drafts/qwen-audio-4-tts-count.txt:1]。

## 效果

中文克隆榜第 3，1373 ±26，前面是 Seed TTS 3.0（1413）和 MOSS-TTS-2.0-Pro-Preview（1394）[https://artificialanalysis.ai/text-to-speech/leaderboard/controlled-voice?accent=zh]。英文克隆榜第 1，1274 ±19 [https://artificialanalysis.ai/text-to-speech/leaderboard/controlled-voice]。英文榜克隆的是 8 个英美人的录音「2 US female, 2 US male, 2 UK female, and 2 UK male」[https://artificialanalysis.ai/methodology/text-to-speech]。中文榜克隆的是一男一女两个中文母语者，打分的人也是母语者：「one professionally recorded male voice and one professionally recorded female voice, both recorded by native speakers」[https://artificialanalysis.ai/methodology/text-to-speech]。

两家上一代同场，阿里自己测的音色相似度：中文 Qwen-Audio-3.0-TTS 是 73.27，IndexTTS2 是 64.97；英文 66.66 对 66.25 [https://arxiv.org/html/2607.23938]。

IndexTTS 自己测的正好反过来：中文相似度 IndexTTS2.5 是 77.10，阿里更早的 Qwen3-TTS 是 73.02 [https://arxiv.org/html/2601.03888v4]。

## 要留意的

声音数据：「我们不会在未获您授权的情况下使用您的对话数据训练我们的模型」[https://terms.alicdn.com/legal-agreement/terms/common_platform_service/20230728213935489/20230728213935489.html]。但「Token Plan个人版（不包括Token Plan团队版）和/或Coding Plan服务期间」的输入输出会拿去「实现我们的服务改进与模型优化」[https://terms.alicdn.com/legal-agreement/terms/common_platform_service/20230728213935489/20230728213935489.html]。

我们自己的规矩：「声音样本 wav 永不入库、不贴进对话、不外传」[skills/arsenal/vibe-tts/SKILL.md:53]。

型号会下线：cosyvoice-v3-plus 是 2025-09-03 上架的 [https://help.aliyun.com/zh/model-studio/newly-released-models]，2027 年 3 月 1 日下线 [https://help.aliyun.com/zh/model-studio/model-depreciation]。正式版「不晚于停止服务（EoS）前 3 个月」通知 [https://help.aliyun.com/zh/model-studio/model-depreciation]。克隆的声音绑定型号，「不能跨模型使用」[https://help.aliyun.com/zh/model-studio/voice-cloning-user-guide]。

别开错产品：智能语音交互的文档写着「QwenAudio4-TTS-Preview 支持使用参考音频复刻，仅支持英文。」[https://help.aliyun.com/zh/isi/qwen-audio-speech-synthesis]，一次「文本长度不超过 500 字符」[https://help.aliyun.com/zh/isi/qwen-audio-speech-synthesis]。
