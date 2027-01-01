---
sidebar_position: 4
title: "Qwen-Audio-4-TTS 精读与通俗拆解"
description: "阿里云百炼 2026-12-30 上架的配音服务 Qwen-Audio-4-TTS 精读：一行字怎么算钱、怎么切句，读音和停顿怎么标，每个字几毫秒开口；名次是谁测的，哪些官方没公开。"
last_update:
  author: Aurelius Huang
  as-of: 2027-01-01
---

# Qwen-Audio-4-TTS 精读与通俗拆解

> [1] 阿里云, "大模型服务平台百炼：语音合成文档与服务协议," 2027-01-01 的版本. [Online]. Available: https://help.aliyun.com/zh/model-studio/tts-model (accessed Jan. 1, 2027). 模型 2026-12-30 上架；截至 2027-01-01 没有更新的版本，也没有更正。

Qwen-Audio-4-TTS 是阿里云出租的一项念稿服务：你把字发过去，它用指定的声音念出来，按字收钱 [1]。模型放在阿里云的机房里，不给下载，里面怎么做的也没公开。

> [!TIP] 白话主线
> 1. 要解决的事：稿子写好了，想让电脑用指定的声音念出来，还要管得住怎么念。
> 2. 难在字面上看不出念法。「305」可以念成三百零五，也可以念成三零五；谁来念、什么语气、在哪里停，纸上都没写。
> 3. 它的办法是分工：你写字、加标记，它在云端切句、定读法、合成，再把声音传回来；打开一个开关，还会附上每个字开口的时刻。拿录音学出来的声音，嗓子和腔调能分开选。
> 4. 外面的规矩可以自己核：一个汉字算 2 个字符，北京的价钱是 1 万个字符 1.4 元。拿别人公开的 6 段日文和英文一算，收费的字符数个个对得上。
> 5. 好不好听要看谁测的。在一家第三方的盲听里，它学别人的声音念英文排第 1，念中文排第 3；厂商说的「双项全球第一」，英文对得上，中文对不上。

## 1. 它是一项云端服务：稿子发出去，声音传回来

让电脑把字念出来，行话叫语音合成，英文缩写是 TTS。干这件事的程序靠大量录音和文字练出来，行话叫模型。Qwen-Audio-4-TTS 就是这样一个模型，由阿里的千问团队做 [2][3]，2026 年 12 月 30 日[上架](https://help.aliyun.com/zh/model-studio/newly-released-models#:~:text=qwen%2Daudio%2D4%2Dtts)到「百炼」，也就是阿里云出租 AI 模型的平台，官方推荐语音合成就用它 [1]。

自己的程序把一段字发到阿里云的网址，那头念好，传回声音。北京和新加坡的机房能用。官方列了三种发法 [1]：

| 发法 | 声音怎么回来 | 适合什么 |
| :--- | :--- | :--- |
| 一次发全，一次收全 | 念完给一个下载链接，[24 小时](https://help.aliyun.com/zh/model-studio/qwen-audio-tts-http-api#:~:text=有效期,小时)内有效 | 做好再放的内容 |
| 一次发全，边念边收 | 一小截一小截 | 想早点听到开头 |
| 分段发，边念边收 | 一小截一小截 | 字还在往外冒，比如聊天 |

声音有三种来源：现成的、拿一段录音学出来的、写一段话描述出来的。第三种行话叫音色设计，四代还用不了。比起上一代，它多了五样本事：能说的语言更多，发布稿说有 [138 种](https://ai.codefather.cn/news/2138664293233590274#:~:text=138) [2]；指定念多少秒，标出哪个词要念重，在两种学声音的方式里选一种，拿一个人的嗓子配另一个人的腔调 [1]。

想要能下载、在自己电脑上跑的，[第 255 篇](./255-index-tts-vs-breeze-tts.md)讲过另一个配音模型 IndexTTS 2.5。别弄混：阿里云的另一个产品「智能语音交互」里也有它的预览版，拿录音学声音时「仅支持英文」[7]；下文说的都是百炼上的正式版。

## 2. 一行字发过去，先切句、定读法，再合成

拿官方文档里的一句话走一遍：「请把 305 份资料送到 305 号会议室。」两个 305 念法不一样。

![流程图：查次数、切句、定读法、合成，再传回声音和时刻](../../assets/architecture/multimodal-models/qa4--one-sentence-path-dark.png)

*图 1 · 一行字的去程和回程，画的是分段发、边念边收。有两种时候不会马上出声：话没说完先存着，发得太多被退回（图源：[qa4--one-sentence-path.mmd](../../assets/mermaid/multimodal-models/qa4--one-sentence-path.mmd) · 交互版 [HTML](../../assets/architecture/multimodal-models/qa4--one-sentence-path.html)）。*

从发出去到付钱，一共六步 [1]：

1. 查次数。一个主账号[每分钟最多发 180 次](https://help.aliyun.com/zh/model-studio/rate-limit#:~:text=qwen%2Daudio%2D4%2Dtts)，也可能[按秒来管](https://help.aliyun.com/zh/model-studio/rate-limit#:~:text=秒级执行)，摊下来每秒 3 次。发得太多会被退回，错误编号是 429，这次没有声音，通常一分钟内恢复。
2. 切句。服务按整句干活：「[完整语句立即合成](https://help.aliyun.com/zh/model-studio/tts-high-concurrency-best-practices#:~:text=完整语句)，不完整语句暂存」。这句有句号收尾，马上就念。要是分两截发，先到的是「请把 305 份资料」，它会存着不出声，等后半截到了，或者你告诉它发完了，才念；用官方的 Python 工具包，也能催它先念。漏了「发完了」这一声，末尾的声音可能就丢了。
3. 定读法。它默认先让一个能读懂文字的大模型看上下文，判断数字和单位怎么念。[官方](https://help.aliyun.com/zh/model-studio/qwen-audio-tts-http-api#:~:text=enable_llm_tn)给的结果是「请把三百零五份资料送到三零五号会议室。」代价是第一截声音来得晚一点。
4. 合成。字在这一步变成声音，里面怎么做，官方没公开。
5. 传回。声音一截截回来。存成 WAV 这种声音文件的话，开头记的总长度可能不准。
6. 算钱。收费数的是[字符](https://help.aliyun.com/zh/model-studio/model-pricing#:~:text=字符计算规则)：一个汉字算 2 个，一个字母、数字、标点或空格算 1 个。这句有 11 个汉字、6 个数字、4 个空格、1 个句号，共 33 个字符。北京的价钱是 [1 万个字符 1.4 元](https://help.aliyun.com/zh/model-studio/model-pricing#:~:text=1.4元/万字符)，合 0.00462 元，声音本身不另收钱。

付多少钱看用量，用量是累计着报的：假如连发三句，每句 22 个字符，会依次报 22、44、66，要付的是最后那个 66，加起来就多算了一倍。

发字还有几条线：[一次最多 20,000 个字符](https://help.aliyun.com/zh/model-studio/qwen-audio-tts-websocket-sdk-python#:~:text=20000)，用 Python 工具包一次发全也一样；分段发累计 200,000 个；两截之间[隔超过 23 秒](https://help.aliyun.com/zh/model-studio/qwen-audio-tts-client-events#:~:text=发送间隔)，或者[念完闲着 60 秒](https://help.aliyun.com/zh/model-studio/tts-high-concurrency-best-practices#:~:text=结束后空闲)，都会断开 [1]。

第 4 步只漏出两句口风，在发布稿里：改了模型架构，所以嗓子和腔调能分开管；一部分训练是把管语言、管声音的两个模型合在一起练 [2]。官方文档、发布稿和项目主页里，都没见到四代的论文和可以下载的模型，论文网站 arXiv 上也搜不到；项目主页的语音合成只列到 3.0 [8]。

能查到论文的是三代。三代是这么做的：先由语言模型写出一串声音记号，一个记号代表一小截声音，[每秒 12.5 个](https://arxiv.org/html/2607.23938v1#:~:text=12.5)；第二个模型接过它的中间结果，补出细致的声音特征；最后还原成声波 [6]。四代的一个官方示例里，念完是 2.4 秒，报了 [30 个输出记号](https://help.aliyun.com/zh/model-studio/qwen-audio-tts-server-events#:~:text=%22output_tokens%22:%2030)，除下来恰好也是每秒 12.5 个 [1]。这是我拿一个示例算的，证明不了四代里面还是这三步。

我写了一个不联网的小程序 [`qwen_audio4_tts_lab.py`](./assets/qwen_audio4_tts_lab.py)，加 `--experiments` 运行，就能得到下文标着「实测」的数字。

要是把汉字也数成 1 个字符，官方示例句「你好，欢迎使用语音合成。」只算出 12 个，官方报的是 [22 个](https://help.aliyun.com/zh/model-studio/qwen-audio-tts-client-events#:~:text=characters)，少算 45.5%（实测）。不等一句说完就念也不行：两句诗分 5 截送来，来一截念一截，就碎成 5 段，头一段只有「床前明」三个字（实测）。拿别人的数来对：一位开发者在新加坡机房试过 5 段日文、1 段英文（没有中文），公开了[服务报回的收费字符数](https://zenn.dev/mei999/articles/qwen-audio-4#:~:text=完全一致しました)，这套数法全对上了（实测）[5]。

「今晚8点，A座见。」该收多少个字符？先发来「今晚8点」就停住，它会出声吗？

<details><summary>答案与解析</summary>

5 个汉字算 10 个，8 和 A 各 1 个，两个标点 2 个，一共 14 个字符。「今晚8点」话没说完，服务先存着不出声；等你把后半句发来、告诉它发完了，或者催它一声，它才念。

</details>

## 3. 用谁的嗓子、照谁的腔调，可以分开选

合成之前还得定一件事：用谁的声音。现成的叫系统音色，四代一共 [33 个](https://help.aliyun.com/zh/model-studio/qwen-audio-tts-voice-list#:~:text=精品音色)，标读音、给指令、要每个字的时刻都行；拿一段录音学出来的叫复刻音色。录音推荐 10 到 20 秒，[最长 60 秒](https://help.aliyun.com/zh/model-studio/voice-cloning-user-guide#:~:text=最长不超过)，里面至少有 5 秒连续、清楚的朗读。学一个声音不收钱，每个账号[最多存 1,000 个](https://help.aliyun.com/zh/model-studio/voice-cloning-user-guide#:~:text=音色总数)，默认长期有效。两种声音都能说官方表里的语言，连同 [24 种方言、7 种口音](https://help.aliyun.com/zh/model-studio/qwen-audio-tts-voice-list#:~:text=河南话)，填在 `language_hints` 这一格 [1]。发字时除了稿子，要填的就是这样一格格设置。

复刻音色有两个地方能调 [1]。`speech_mode` 管学得多像：默认的 `prosody` 会把念法理顺，听着更自然流畅，`similarity` 则「尽量保留参考音频的说话风格、语调和节奏」。另外两格把一个人的声音拆成两半：`speaker_timbre` 管嗓子；`speaker_prosody` 管腔调，就是说话的快慢、起伏和停顿，行话叫韵律。

两半各选一个人，下面叫它混搭。比如用甲的嗓子、乙的腔调念「会议改到周四。」[1]：

1. 甲、乙各录一段，分别创建音色，创建时都写明给 `qwen-audio-4-tts` 用，因为声音在创建时就绑定到一个模型，「[不能跨模型使用](https://help.aliyun.com/zh/model-studio/voice-cloning-user-guide#:~:text=不能跨模型)」。
2. 等审核。状态是 `DEPLOYING` 说明还在审，变成 `OK` 才能用，`UNDEPLOYED` 是没过。
3. 发字时填四格：`voice` 必填，填甲；`speaker_timbre` 也填甲，`speaker_prosody` 填乙，`speech_mode` 填 `similarity`，官方建议这么填。
4. 收到的声音，嗓子是甲的，快慢起伏照着乙。

一位开发者拿电脑合成的声音试过[三种填法](https://zenn.dev/mei999/articles/qwen-audio-4#:~:text=10.056)，念同一段字：默认 9.744 秒，`similarity` 10.848 秒，混搭 10.056 秒 [5]。长短确实变了；像不像没评，真人的声音也没试。

有两种情况用不成。系统音色不能参加混搭，也开不了 `similarity`，那位开发者试过，都被退回 [5]。换一个模型，原来的声音也用不上，只能拿录音重新创建。文档里没有导出声音的办法，能拿回来的只有当初那段录音的网址，所以录音要自己留好 [1]。

想让某个系统音色学同事的腔调，该怎么填？

<details><summary>答案与解析</summary>

填不成。混搭的两格都只收复刻音色。要先找一段得到许可的录音，做成复刻音色当嗓子，再把同事的复刻音色填进 `speaker_prosody`。

</details>

## 4. 怎么念写进稿子里，每种标记管的范围不同

嗓子定了，语气、重音、读音、停顿还没定。稿子上不写，模型就替你猜；想定死，就得写出来。写法有六种 [1]：

| 想管什么 | 怎么写 | 管到哪里 | 限制 |
| :--- | :--- | :--- | :--- |
| 语气 | 句子前写 `[sad]`、`[excited]` | 到下一个语气标签为止；长句被自动切开时，只管切开后的那一段 | [语气标签 23 个](https://help.aliyun.com/zh/model-studio/non-realtime-tts-user-guide#:~:text=控制类标签)；另有笑声、叹气等 7 个，只在当场响一下 |
| 重音 | `<strong>明天</strong>` | 包住的词 | 文档没说能和读音、停顿同用 |
| 整体怎么念 | 另起一格 `instruction`，写一句话 | 整次发的字 | [最多 100 个字符](https://help.aliyun.com/zh/model-studio/non-realtime-tts-user-guide#:~:text=会被截断)，合 50 个汉字；两种音色都能用 |
| 读音 | `<phoneme alphabet="py" ph="hang2">行</phoneme>` | 包住的字 | 拼音和汉字一样多；英文改用 CMU 音标，一种拿字母写的读音 |
| 停顿 | `<break time="2s"/>` | 这一处 | 1 到 10 的整秒，或 50 到 10000 毫秒（1 秒是 1,000 毫秒）；连着写，[总共只留前 10 秒](https://help.aliyun.com/zh/model-studio/ssml-latex-user-guide#:~:text=仅保留前) |
| 总时长 | 另起一格 `duration` | 整次发的字 | [不超过 60 秒](https://help.aliyun.com/zh/model-studio/qwen-audio-tts-http-api#:~:text=再调整语速)；建议是自然长度的 0.5 到 2 倍，超出可能走样、不准 |

表里标读音、标停顿的写法叫 SSML（语音合成标记语言），拿尖括号写标记：整段字包在 `<speak>` 里，发的时候把 `enable_ssml` 这一格打开。拿「他走进典当行，停了一下。」试一遍，「行」要念 háng，逗号后面空 1.5 秒 [1]：

1. 「典当行」三个字，标三个拼音 `dian3 dang4 hang2`，末尾的数字是声调，5 是轻声。官方要求「拼音个数必须与汉字数量一致」，所以先让程序数一遍。
2. 停顿写成 `1500ms`，因为按秒写只收整数，1.5 秒得换成毫秒。
3. 稿子里有 `&`、`<` 这类符号，先换成 `&amp;`、`&lt;`，不然会被当成标记。
4. 包上 `<speak>`，一次发完，因为用了 SSML 就不能分段发。只改读音的话，也可以不写标记，另填一格 `hot_fix`，写明哪个词念什么拼音，分段发也能用。

发出去的是这一行（实测）：

```xml
<speak>他走进<phoneme alphabet="py" ph="dian3 dang4 hang2">典当行</phoneme>，<break time="1500ms"/>停了一下。</speak>
```

SSML 标记不收钱，这句按 10 个汉字、2 个标点算，22 个字符。

少写一个拼音会怎样？格式照样合法，自己的电脑看不出错（实测）；发过去之后怎么处理，文档没写。

语气标签最容易漏在长句上。一句 62 个字的话，开头写了 `[sad]`，小程序按每段不超过 30 个字切成三段，头一段 18 个字，带着悲伤的只有 29.0%；每段开头都补一遍，就是 100%（实测）。30 是我定的，官方没说多长会被切开。稳妥的办法：先切短，每段都写标签。

总时长填了不等于刚好。那位开发者填 5 秒，出来 [5.232 秒](https://zenn.dev/mei999/articles/qwen-audio-4#:~:text=5.232)。自然念 7.176 秒的一段话，硬填 61 秒，没有报错，[出来 53.88 秒](https://zenn.dev/mei999/articles/qwen-audio-4#:~:text=53.88)，念到后面重复、乱掉 [5]。同时填了语速 `rate` 的话，先按总时长念好，再调快慢 [1]。

重音要自己听过再信。同一位开发者给一段日文加了 `<strong>`，念出来的字没变，[收费](https://zenn.dev/mei999/articles/qwen-audio-4#:~:text=課金だけ)倒从 53 个字符涨到 70 个，多出的 17 个正是标签本身 [5]。有没有念得更重，那次没评；没开 SSML 时，标签也当字收钱。

稿子里要停 12 秒，连着写两个 `<break time="6s"/>`，实际停几秒？

<details><summary>答案与解析</summary>

10 秒。连着写的停顿加起来算，超过 10 秒只留前 10 秒。真要停 12 秒，就分成两次发，中间的空白自己接上。

</details>

## 5. 每个字几毫秒开口，要按字对回原文

给视频配音，画面上的词要跟着声音出来，就得知道每个字落在第几秒。把 [`word_timestamp_enabled`](https://help.aliyun.com/zh/model-studio/qwen-audio-tts-http-api#:~:text=word_timestamp_enabled) 打开，服务会随声音传回一张清单，写明每个字排第几、从第几毫秒念到第几毫秒。它默认关着，而且只有边念边收的发法才给 [1]。

官方拿「你好，欢迎使用语音合成。」做过[示例](https://help.aliyun.com/zh/model-studio/qwen-audio-tts-server-events#:~:text=begin_time) [1]：

| 第几条 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 字 | 你 | 好 | ，欢 | 迎 | 使 | 用 | 语 | 音 | 合 | 成 |
| 开口（毫秒） | 160 | 240 | 800 | 960 | 1120 | 1280 | 1440 | 1600 | 1760 | 1920 |

原文连标点 12 个字，清单只有 10 条：逗号并进了「欢」，句号没了。想让「语音」两个字在画面上准时出现，就得找到「语」几时开口：

1. 清单和原文都先去掉标点，因为标点不出声，两边多出来的就是它。
2. 剩下的字从头到尾一个对一个，「语」对上第 7 条。
3. 第 7 条的开口是 1440 毫秒。视频每秒放 30 张画面的话，就是第 43 张前后。

照序号数会错。「语」在原文里排第 8，去取清单第 8 条，拿到的是「音」的 1600 毫秒，晚 160 毫秒，差 4.8 张画面（实测）。前面每多一个标点，就多错一条。清单自带的位置号从 0 数起，标点不占号，一样不能直接拿去数原稿。

稿子里有数字时，字还会变。官方示例里还传回一格 `normalized_text`，清单的字拼起来正好是它 [1]。这一格文档没解释，从名字看是整理过的念法。照这样推断，305 在清单里会是「三百零五」四个字，要拿这一格去对，别拿原稿。带数字的例子，官方没给。

时刻也有粗细。算上念完的时刻，这份示例里 12 个不同的时刻全是 80 的倍数，看样子一格就是 80 毫秒，合 2.4 张画面。这是我数的，官方没写，误差多大也没说。

还是这张清单，按序号去取原文第 4 个字「欢」，会拿到谁，错多少？

<details><summary>答案与解析</summary>

拿到第 4 条「迎」的 960 毫秒。「欢」和逗号并在第 3 条，开口是 800 毫秒，所以晚了 160 毫秒。

</details>

## 6. 名次要看谁测的，费用和条款要先看清

### 6.1. 第三方盲听里，英文复刻第 1，中文复刻第 3

Artificial Analysis 是一家给模型打分的网站：同一句话放两段声音，不说是谁家的，让人挑，再把许多次挑选折成一个分数。分数后面的 ± 是误差范围，网站还标出名次可能落在第几到第几 [4]。下表把它 2027 年 1 月 1 日的成绩和厂商自测的放在一起：

| 比什么 | 谁测的 | 它的成绩 | 对手 |
| :--- | :--- | :--- | :--- |
| 学指定的声音念英文 | [第三方](https://artificialanalysis.ai/text-to-speech/leaderboard/controlled-voice) [4] | 第 1，1274±19 | 第 2 是 MOSS-TTS 2.0 Pro Preview，1245±17 |
| 学指定的声音念中文 | [第三方](https://artificialanalysis.ai/text-to-speech/leaderboard/controlled-voice?accent=zh) [4] | 第 3，1373±26 | Seed-TTS-3.0 是 1413±26，MOSS-TTS 2.0 Pro Preview 是 1394±26 |
| 用自家的声音念英文 | [第三方](https://artificialanalysis.ai/text-to-speech/leaderboard/provider-voice) [4] | 第 1，1370±18 | 第 2 是自家上一代 3.1-Plus，1366±17 |
| 各语种像不像、错不错 | [厂商](https://ai.codefather.cn/news/2138664293233590274#:~:text=个语言项上) [2] | 92 个语言项最像，59 个错得最少，没写一共几项；它和 Seed-TTS-3.0 都开着相似度增强 | Seed-TTS-3.0、ElevenLabs V4、MOSS-TTS 2.0 Pro Preview；Gemini 3.8 Flash TTS 只比了错不错 |
| 影视对白 DRAMA-Eval | [厂商](https://ai.codefather.cn/news/2138664293233590274#:~:text=雷达图) [2][3] | 6 项主观分，中文 4 项第 1，英文全第 1；中文[错字率 2.16%](https://www.qbitai.com/2026/12/520085.html#:~:text=2.16)；音色一致性不如 MOSS-TTS-2.0 Preview | Qwen3-TTS (VD)、FireRedTTS3、VoxCPM2、MOSS-TTS-2.0 Preview，分数取自这项评测的榜单 |

厂商说的「双项全球第一」[2]，按英文的两张榜说得过去，只是用自家声音那张，它和上一代的名次范围都是 1 到 2，分不出先后；中文榜[只用了两个声音](https://artificialanalysis.ai/methodology/text-to-speech#controlled-voice-arena)，它排第 3，名次范围 2 到 3 [4]。影视那项的主观分，是大语言模型拿合成的声音跟真人原声比出来的 [2]。五组成绩里都没有 IndexTTS。

### 6.2. 写明白、发前查、按内容对，是三条用得上的规律

没写出来的，模型会替你猜。305 猜得对，靠旁边的「份」和「号」；典当行这种多音字，要听完才知道对不对。写出来就不用猜，代价是处处要人标。

能在发出去之前查的，别等听出来。少一个拼音、漏一个语气标签，格式都合法，不数就看不出来；句子长短、连着写的停顿有没有超过 10 秒，也交给程序先数。

传回来的东西按内容对，别按个数对。用量是累计的，清单里标点会并掉，照着个数取，两处都会错。

### 6.3. 用之前先看快慢、费用、停服和数据条款

发多快有上限：除了每分钟 180 次，同时处理的默认不超过 [100 个](https://help.aliyun.com/zh/model-studio/rate-limit#:~:text=qwen%2Daudio%2D4%2Dtts) [1]。小程序模拟 400 行、10 路一起发，只算每分钟 180 次，假定念一行 1 秒、被拒一次 0.1 秒：被拒了立刻重发，124.0 秒发完，多发了 8,400 次被拒的；匀着发，134.3 秒，一次没被拒（实测）。硬冲只省 10 秒。官方也建议降低频率，重试间隔逐步拉长 [1]。

免费额度看你的账号在哪个站：中国站[只有北京有](https://help.aliyun.com/zh/model-studio/model-pricing#:~:text=1万字符)，国际站[只有新加坡有](https://www.alibabacloud.com/help/en/model-studio/new-free-quota)，选错地区，第一个字就收钱。都是 1 万个字符，从开通百炼或模型发布那天算起（取晚的），90 天内有效。用完默认转成收费，想拦住，得自己打开「用完即停」 [1]。

会不会突然停，几处说法不同 [1]。下线规则说正式版停服前[至少 3 个月通知](https://help.aliyun.com/zh/model-studio/model-depreciation#:~:text=不晚于)；[服务协议](https://terms.alicdn.com/legal-agreement/terms/common_platform_service/20230728213935489/20230728213935489.html#:~:text=5.1.3.)第 3.4.4 条说，停掉你在用的服务前 30 天通知，退还余款；第 5.1.3 条却保留了「在未经提前通知您的情况下」下架模型的权利。第 13.1 条又写，两边不一致时先按服务说明。同平台的配音模型 cosyvoice-v3-plus，计划 [2027 年 3 月 1 日](https://help.aliyun.com/zh/model-studio/model-depreciation#:~:text=cosyvoice%2Dv3%2Dplus)停掉，以实际时间为准。模型停了，学来的声音也得重做。

发过去的字会不会被拿去用？隐私页写「[绝不会将您的数据](https://help.aliyun.com/zh/model-studio/privacy-notice#:~:text=绝不会将)用于模型训练」，也写会存储调用时产生的数据。例外在协议第 5.2.2 条：用 Token Plan 个人版或 Coding Plan 套餐的，等于同意平台拿输入和输出去改进服务、优化模型。[第 6.2.5 条](https://terms.alicdn.com/legal-agreement/terms/common_platform_service/20230728213935489/20230728213935489.html#:~:text=6.2.5.)说对话数据只保留「提供服务所必需的最短时间」，没写几天。

服务协议第 4.3.1 条写明平台可以审核你发的字和合成的声音，你发布合成的非真实信息要显著标识。第 7.5 条说，你对上传的内容有合法知识产权的，合成内容的知识产权就仍归你，除非另有约定或法规另有规定；到底有没有、归谁，要你自己判断 [1]。

### 6.4. 材料没有证明的五件事

上面以北京地域、正式版、2027-01-01 的文档为准；那位开发者在新加坡试的，没在北京验过。

1. 「四代里面跟三代一样」：官方没公开，三代的论文不能替它作证。
2. 「中文复刻也是第一」：第三方的中文榜上，它排第 3。
3. 「它比没比过的模型好」：IndexTTS 就不在这些成绩里。
4. 「每个字的时刻分毫不差，注了音就一定念对」：官方没给数字。
5. 「语气标签、重音能跟 SSML 写在一起」：SSML 页没提语气标签，列出的标签里也没有 `<strong>`。

## 7. 用户自测与费曼研讨套件

1. 给没用过它的朋友讲一遍：一行字发出去，到声音传回来，中间经过哪几步？哪一步你看不见里面？
2. 朋友说：「它全球第一，中文配音闭眼选它。」你会先问哪两个问题？
3. 有 1,000 句稿子，每句都有一个多音字和一处停顿。发出去之前，你会让程序先查哪几样？为什么不等声音回来再查？

## 参考

[1] 见文首。正文里的链接会跳到用到的那一行。

[2] 千问大模型, "Qwen-Audio-4 发布：“听”“说”再进阶，“聊”“办”两不误," 编程导航转载, Dec. 31, 2026. [Online]. Available: https://ai.codefather.cn/news/2138664293233590274 (accessed Jan. 1, 2027).

[3] 量子位的朋友们, "阿里发布新一代语音模型Qwen-Audio-4，语音合成登顶全球第一," 量子位, Dec. 30, 2026. [Online]. Available: https://www.qbitai.com/2026/12/520085.html (accessed Jan. 1, 2027). 文末注明由阿里提供。

[4] Artificial Analysis, "Text to Speech Leaderboard," 2027. [Online]. Available: https://artificialanalysis.ai/text-to-speech/leaderboard/controlled-voice (accessed Jan. 1, 2027).

[5] めい, "Qwen-Audio-4をAPIで試したら、漢字は2文字で課金され、pitch 2.0で声が壊れた," Zenn, Jan. 1, 2027. [Online]. Available: https://zenn.dev/mei999/articles/qwen-audio-4 (accessed Jan. 1, 2027).

[6] B. Xiang et al., "Qwen-Audio-3.0-TTS: Freely Controllable and Highly Robust Speech Synthesis with Multi-Stage Training Paradigm," arXiv:2607.23938v1, Jul. 27, 2026. [Online]. Available: https://arxiv.org/abs/2607.23938 (accessed Jan. 1, 2027).

[7] 阿里云, "Qwen-Audio 语音合成," 智能语音交互文档. [Online]. Available: https://help.aliyun.com/zh/isi/qwen-audio-speech-synthesis (accessed Jan. 1, 2027).

[8] Alibaba, "Qwen Audio," 项目主页. [Online]. Available: https://qwenaudio.github.io/ (accessed Jan. 1, 2027).
