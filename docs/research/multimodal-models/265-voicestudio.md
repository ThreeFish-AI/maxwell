---
sidebar_position: 5
title: "VoiceStudio 精读与通俗拆解"
description: "VoiceStudio v0.6.3：套在别人语音模型外面的一层壳，怎样学嗓子、切长文、调音量、对时间、存录音。"
last_update:
  author: Aurelius Huang
  as-of: 2027-01-01
---

# VoiceStudio 精读与通俗拆解

> [1] debpalash and contributors, "VoiceStudio," v0.6.3, commit ff65067, Dec. 24, 2026. https://github.com/debpalash/VoiceStudio/tree/ff6506738292e7e176636712f827606db72f66bd 截至 2027-01-01，所据版本即最新发布版（开发中的 main 上另有尚未发布的改动）。

VoiceStudio 是装在自己电脑上的配音软件：给它几秒录音和一段文字，它就用录音里那副嗓子把文字念出来 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/README.md#L6-L8)。

> [!TIP] 白话主线
> 会照着录音学嗓子的语音模型已经不少，它们交给你的主要是声音。长文怎么切、音量怎么齐、每个字几秒开口、改一句要不要全部重来，多半还得有人管。VoiceStudio 就是套在这些模型外面的一层壳，下文叫外壳。出声之前，它备好引擎、录音和文字稿，把要念的文字改写、切块；出声之后，它调音量、加听不见的标记、按需对时间、存文件。所以有两件事外壳管不了，要看里面那个模型：声音像不像（推断），能不能商用（看它的许可）。本文的机制都是读代码和文档得来的，没有安装实跑；能脱离模型验证的规则，用小程序复刻，再逐处改动，看结果怎么变。

语音模型是输入文字、输出声音的程序；它内部的一大堆数叫权重，是听大量录音调出来的，别人公开给你下载的就是它。外壳把一个模型连同启动它的代码叫引擎。跑模型要做海量的乘法和加法，电脑的主处理器（CPU）能做，显卡通常快得多。音量用分贝记，0 是文件能存的最响，负得越多越轻。

## 1. 壳是它写的，声音是别人的模型发的

假设你想用自己的声音，给家里人录一份下面条的做法，一共五句，中间还要改一句。直接用语音模型，就得自己装环境、写代码、拼声音；外壳接手的就是这些杂活。后面都拿它当例子。

图 1 是一句话走过的全程：出声那一步归别人的模型，前后的活大多归外壳。

![一句话从输入到成品的流程](../../assets/architecture/multimodal-models/vs--one-line-to-sound-dark.png)

*图 1 · 一句话怎样变成声音：出声那一步归别人的模型，前后大多是外壳的活（图源：[vs--one-line-to-sound.mmd](../../assets/mermaid/multimodal-models/vs--one-line-to-sound.mmd) · 交互版 [HTML](../../assets/architecture/multimodal-models/vs--one-line-to-sound.html)）。*

v0.6.3 登记了 25 个引擎编号，其中 4 个跑的都是 OmniVoice [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/tts_backend.py#L4630-L4761)；你不挑，外壳就用它 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/tts_backend.py#L5483-L5487)。

许可跟着分两层。外壳的代码按 AGPL-3.0 开源，可以免费商用，公司内部用也行，想嵌进不公开代码的产品得另买许可；下载来的模型权重它没有重新授权，各守各的条款 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/LICENSE-NOTICE.md#L11-L56)。OmniVoice 出自 Han Zhu 等人，模型卡（发布页上的说明书）写着权重按 CC-BY-NC 发布，NC 就是不许商用 [[2]](https://huggingface.co/k2-fsa/OmniVoice)。拿它做商用配音，外壳自带的许可表标的是 restricted（受限）；配出来的声音能不能商用，标的是 unknown（不清楚） [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/config/model_licenses.json#L7-L26)。所以软件能商用，推不出声音也能商用，要看引擎。

## 2. 开口之前：在哪块芯片上算、学谁的嗓子、文字怎么切

### 2.1 报告写着 CPU，干活的可能是显卡

挑引擎先看它在你电脑上快不快，而快慢取决于用哪块芯片：引擎 Confucius4 用苹果芯片里的 CPU 念 6 秒的声音，项目自己测下来要算大约 100 秒 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/engines/confucius4-tts.md#L9-L22)。

「现在用的是哪块芯片」，外壳里有三处会回答。一是登记表，每个引擎声明自己能用哪些设备。二是报告，外壳拿登记表跟你的电脑对一遍，写出「显卡加速」「只用 CPU」「退回 CPU」或「用不了」；有的引擎带着查询代码，外壳就先问它 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/engine_routing.py#L68-L379)。三是引擎的加载代码，模型真正放到哪块芯片上由它定 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/tts_backend.py#L658-L664)。

拿 IndexTTS 2.5 和一台苹果芯片的电脑走一遍：

1. 外壳翻开登记表，上面有英伟达显卡、AMD 显卡和 CPU，没有苹果显卡。
2. 这个引擎带着查询代码，外壳还要问一声；可它只把登记表重念一遍，答案没变 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/engines/indextts/__init__.py#L156-L241)。
3. 登记表里没有你的苹果显卡，却有 CPU，就报「退回 CPU」。
4. 外壳启动引擎，没交代用哪块芯片 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/engines/indextts/main.py#L379-L397)，引擎只好自己找：先英伟达，再英特尔，再苹果显卡，最后才是 CPU [[3]](https://github.com/index-tts/index-tts/blob/bf2e967fac7933197143b017a60820b1ad40c448/indextts/infer_v2_5.py#L94-L114)。前两样都没有，它就用上了苹果显卡。

于是报告写着 CPU，干活的却是显卡。dots.tts 则是登记表写窄、报告写对：它有一版交给程序 audio.cpp 来跑，登记表只写了 CPU [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/engines/audiocpp/__init__.py#L196)；外壳先让 audio.cpp 列出电脑上的设备，再优先挑显卡 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/engines/audio-cpp.md#L12-L53)，所以在苹果芯片上，报的和用的都是苹果显卡。

| 引擎 | 苹果芯片上实际用的 | 权重许可 |
|:---|:---|:---|
| OmniVoice（默认） | 苹果显卡 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/model_manager.py#L2003-L2008) | CC-BY-NC |
| VoxCPM2 | 文档说苹果显卡能用 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/engines/voxcpm2.md#L21-L22) | Apache-2.0 |
| IndexTTS 2.5 | 苹果显卡，登记表没写 | 自定许可，月活跃用户过 1 亿或年营收过 10 亿元人民币要另签 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/engines/indextts/__init__.py#L137-L138) |
| dots.tts（audio.cpp 版） | 苹果显卡，登记表没写 | Apache-2.0 |
| Confucius4 | CPU，苹果显卡更慢 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/engines/confucius4/main.py#L196-L197) | Apache-2.0 |
| Ming-TTS | 用不了，只认英伟达 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/engines/ming_tts/__init__.py#L16-L22) | MIT |

登记表跟实际对不上的，就是刚走过的两个。写着 Apache-2.0 或 MIT 的有四个，这两种许可本身允许商用；可外壳的许可表把四个都标成「未复核」，商用一栏填的也是否 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/config/model_licenses.json#L170-L3050)。

本文把这套规则抄进了小程序 [voicestudio_lab.py](./assets/voicestudio_lab.py)。运行 `python3 voicestudio_lab.py --selftest --experiments`，就能得到本文标着「实测」的每个数。

第一个实验去掉「先问引擎」这一步，只信登记表。3 种电脑（英伟达显卡、苹果芯片、没有显卡）配表里 6 个引擎，共 18 种组合：原来报的和用的对不上的有 1 种，就是 IndexTTS 2.5 配苹果芯片；去掉以后变成 3 种，多出来的都是 dots.tts，用着显卡却报成 CPU（实测）。登记表只能当说明书看；想知道真用了什么，要看加载代码，或看干活时显卡忙不忙。

Ming-TTS 只登记了英伟达显卡，加载时也只认它。装在苹果芯片的电脑上，报告会写什么？它会不会也悄悄用上苹果显卡？

<details><summary>答案与解析</summary>

报告写「用不了」，因为登记表里没有苹果显卡，也没有 CPU 可退。它也不会悄悄用上，因为它找芯片的名单里没有苹果显卡。

</details>

### 2.2 不训练，靠几秒录音和对得上的文字稿学一副嗓子

设备定了，接着要让模型学你的嗓子。默认的 OmniVoice 不改动模型里的任何一个数，只把你的录音摆在要念的句子前面，让它照着往下接。声音按每秒 25 格切开 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/engines/omnivoice_mlx/backend.py#L342)，每格记成几个编号；编号能换回声音，所以念一句话就等于写出一排编号。

为什么接出来的还是你的嗓子？这个模型当初训练时做的就是这种题：一段录音留着开头，后面随机盖住一些格，让它猜回来 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/omnivoice/data/processor.py#L136-L149)。一段录音要是从头到尾都是同一个人在说，想猜得准，就得让后面跟前面一致（推断）。

拿做法里的两句走一遍。你录了 6 秒，念的是「大锅里先倒半锅水开大火烧，水一开就把面条全部放进去。」，共 24 个字；现在要它念「煮三分钟以后放青菜和鸡蛋。」，共 12 个字。

1. 外壳把 6 秒录音换成 150 格编号，连同文字稿存好。
2. 先定新句子念多长，因为后面摆的空格得有个数。一个汉字算 3 份，英文字母 1 份，标点半份。新句子的份数是录音那句的一半，于是留 3.0 秒（实测），也就是 75 格。算出来不到 2 秒的短句，会多留一点 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/omnivoice/utils/duration.py#L39-L258)。
3. 把两句文字连成一段，后面接录音的编号，再接 75 个空格 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/omnivoice/models/omnivoice.py#L1729-L1753)。前一句已经有了声音，后一句还空着，模型要补的就是这一截。
4. 模型每轮给所有空格都猜一遍，只填上最有把握的一批，下一轮参照填好的再猜剩下的 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/omnivoice/models/omnivoice.py#L1879-L1924)。
5. 空格填满，编号换回声音，就得到 3 秒的新句子。

第 2 步全靠文字稿跟录音对得上。录音念了 24 个字，文字稿只抄前 12 个，外壳就以为你说话只有一半快，新句子会留 6.0 秒，长出一倍（实测）。

录音 3 到 10 秒最合适。附了文字稿的最长 20 秒；没附的可以给到 75 秒，超过 20 秒时，外壳先用装好的听写模型听一遍，只把人声最多的 15 秒交给模型 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/engines/omnivoice.md#L62-L94)。这里讲的是 OmniVoice 的学法，IndexTTS 2.5 怎么学，见[另一篇精读](./255-index-tts-vs-breeze-tts.md)。

同样这 24 个字，你重录得快些，只用了 4 秒。再让它念一句 24 个字、标点也一样多的新句子，会留几秒？

<details><summary>答案与解析</summary>

4 秒。两句的份数一样，留的时间就一样。新句子的快慢跟着录音走。

</details>

### 2.3 文字先改写再切块，中文每块最多 320 字

嗓子备好了，长文却不能整段塞进去：一次念得太长，模型会重复、漏念、念错 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/chunked_tts.py#L31-L102)。所以外壳先改写文字，再切成块。默认的 OmniVoice 自己还有一道：估出来超过 30 秒，就再分成每段 15 秒左右 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/omnivoice/models/omnivoice.py#L190-L217)。

改写有固定的先后：先规整数字、缩写这类写法（中日韩文字里的数字不动），再查读法词典。词典存的是换个写法，比如把 GIF 换成 jiff。停顿写成 `[pause]`，默认停 350 毫秒，最长 10 秒；外壳直接插一段静音，所以每个引擎都能用。放慢、加快、强调、拼读也有专门的标记，不会念出来；其余的方括号标记，引擎不认就会当成字念出来 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/expressive-speech.md#L60-L169)。

假设这份做法写得很细，共 720 字，每句 30 字：

1. 先数中日韩文字占几成。占到三成，每块的上限就从 800 个字符降到 320（除以 2.5）。一个汉字差不多就是一个音节，比一个英文字母念得久得多，800 个汉字大约要念 4 到 5 分钟。
2. 在前 320 字里找最后一个句末标点。第 10 句正好停在第 300 字，就从那里切开。
3. 剩下 420 字，照样切走 300 字；再剩 120 字，没到上限，不用切。结果是 300、300、120 三块（实测）。
4. 每块单独交给模型，念完再拼，接头处默认让前后两块重叠 50 毫秒，声音才不会突然断开。

第二个实验去掉「降到 320」，720 字就成了一整块，约 4 分钟（实测，按 800 字 4.5 分钟折算），引擎自己不切的话，又回到容易漏念的长度。上限该跟着「念多久」走，不能只数字符。

找切点时先找句末标点，再找英文的逗号、分号、冒号和破折号（后面要有空格），再找空格，都没有就在上限处硬切 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/chunked_tts.py#L170-L473)，中文逗号不在里面。一段 400 字的中文，只有逗号、没有句号，第一刀就硬切在第 320 字（实测）。照录音念的时候，哪一块没念出声，外壳会重试一次；还不行，就告诉你丢了几块，因为成品听起来正常，只是短了一截 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/chunked_tts.py#L544-L636)。

一份稿子有 990 个字符，其中 900 个是英文，90 个是汉字。它按多少切，切成几块？

<details><summary>答案与解析</summary>

按 800 切，切成 2 块。汉字只占一成不到，没到三成，整份稿子按英文算。

</details>

## 3. 出声之后：音量、时间和存档由外壳补上

### 3.1 音量刚找平，最后一步又按最响的一下拉开

五句话分开念，有的轻有的响，拼起来忽大忽小。外壳默认的处理主要有四步 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/audio_dsp.py#L63-L77)：

1. 滤掉 80 赫兹以下嗡嗡的低音。
2. 找平：以 0.4 秒为一段看平均音量，轻的抬、响的压，往整句说话的平均挪七成，最多动 8 分贝，再把整句的平均靠到 -20 分贝 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/audio_dsp.py#L73)。
3. 提一点低音和高音，再压住过响的尖峰。
4. 把整条最响的一下拉到 -2 分贝，其余按同样的倍数跟着变；整条都低于 -50 分贝就不拉，免得把底噪放成沙沙声 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/audio_dsp.py#L173-L192)。

毛病出在第 4 步只看最响的一下。第三个实验拿两句话试：一句平稳，一句有一个字喊得特别响。找平以后，两句的平均音量只差 0.1 分贝；做完第 4 步，平稳的一句平均 -5.0 分贝，另一句 -12.5 分贝，差到 7 分贝以上（实测，只抄了第 2、4 步）。因为平稳的一句离 -2 还远，能整体抬很多；另一句最响处本来就高，能抬的只有前一句的一半左右。「最响处一样高」的几句话，听起来仍会一响一轻。想自己调，就把声音预设选成 raw（原样），这几步全部跳过 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/api/routers/generation.py#L942-L956)。

存盘之前，外壳默认还加一个听不见的标记：16 个 0 和 1 排成的一串数，表明声音出自 VoiceStudio，用的是 Meta 的模型 AudioSeal [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/watermark.py#L4-L7)。标记默认开着，配音时可以关；这个模型得另外下载，装不上或加载失败时，声音照常给你，只是没有标记 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/watermark.py#L521-L576)。

同一句话配了两遍，第二遍末尾多了一声很响的咳嗽。哪一遍说话的声音更轻？

<details><summary>答案与解析</summary>

第二遍更轻。咳嗽成了最响的一下，第 4 步拿它去对 -2 分贝，说话声就抬不上去。

</details>

### 3.2 每个字几秒开口，是把成品重新听写一遍对出来的

想让字幕逐字亮起来，就得知道每个字几秒开口，可模型只交出声音。外壳有个带时间的接口，事后补：先配音，再用听写模型把成品听一遍，拿听到的词去对原文 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/api/routers/elevenlabs_compat.py#L1173-L1217)。以「Add 3 eggs now.」为例：

1. 听写模型听出 add、three、eggs、now 四个词，各带开始和结束的时间。
2. 外壳按空格把原文也切成四个词，不管大小写和标点，逐个去对。Add、eggs、now 对上了，时间直接抄过来。
3. 原文写的是 3，听到的是 three，对不上。它夹在 Add 和 eggs 中间，就占用这两个词之间的空当。
4. 一个词里的几个字母，平均分掉这个词的时间，因为听写只给到词 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/speech_alignment.py#L44-L102)。

中文会卡在第 2 步。「先把水烧开，再放面条。」没有空格，整行就算一个词，跟听到的哪个词都对不上，只好让每个字平均分掉整段时间。人念到逗号会停，平均分不知道。第四个实验假设每个字念 0.2 秒、逗号处停 0.8 秒：差得最多的是「再」，被排在 1.42 秒，其实 1.80 秒才开口，早了 0.38 秒；改成一个字一个词，9 个字全对（实测）。

没装听写模型时，外壳只能估：把出声的那一段按各个词的长短分掉，标 estimated（估的）；听写过就标 recognized（听出来的）。可中文整行平均分出来的时间，标的也是 recognized。

有人在每个汉字之间都加了空格再配音。时间会变准吗？会不会带来别的问题？

<details><summary>答案与解析</summary>

只要听写模型也逐字给时间，就会变准，因为每个字都成了一个词，能逐个对上。默认引擎念之前会删掉汉字两边的空格，念法不受影响 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/omnivoice/models/omnivoice.py#L2248-L2270)；换别的引擎会不会一字一顿，本文没测。

</details>

### 3.3 故事页里改一行只重做一行，靠一把按内容算的钥匙

五句都配完了，你想把「煮三分钟。」改成「煮四分钟。」。只重配这一行，外壳得认得出哪几行没变。在故事页（Stories）里，一行至少单独算一段 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/electron/src/shared/utils/storyToSpans.js#L37-L61)，每段存一个文件，文件名就是用内容算出来的一把钥匙 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/longform_render.py#L438-L479)。

1. 外壳把这行的文字、引擎、声音签名、语速等排成一串，算出 20 个字符当文件名。内容一样，结果就一样；改一个字就全变。
2. 头一遍，五把钥匙都找不到文件，五行全配，配完一行存一行。
3. 把「三」改成「四」再配，四行的钥匙没变，直接读文件；改过的那行钥匙变了，只配它。
4. 换一段录音再配，五行都要重配，因为声音签名里有录音文件的路径、文字稿和随机种子（决定模型每次怎么猜的一个数），五把钥匙全变 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/api/routers/audiobook.py#L818-L819)。

第五个实验把声音签名从钥匙里拿掉。头一遍和改一行都看不出毛病；换了录音以后，本该重配的 5 行一行也没重配，听到的全是旧嗓子（实测）。

有声书页（Audiobook）也用这种钥匙，切法不同：整份稿子一起送，碰到换章、换声音、停顿这类标记才断开 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/longform_parser.py#L134-L147)。同样五句，一副嗓子、不加标记，合成一段，改一个字，五句全重配；句子之间加停顿标记，每句才各成一段（实测）。平时单配一句不查钥匙，点一次就重配一次（推断）。

故事页的五行里有两行一字不差，嗓子也一样。头一遍要配几行？

<details><summary>答案与解析</summary>

4 行。两行算出同一把钥匙，轮到第二行时文件已经在了。

</details>

## 4. 三条规律能带走，水印该不该默认开还没谈拢

规律 1（能力）：外壳能把事办顺，不能把嗓子变好。它一键安装的 IndexTTS 2.5，用的就是原作者公开的同一份代码 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/sidecar_install.py#L610-L634)，多给的是界面、切块和存档，声音的底子一样（推断）。例外是音量和高低音，外壳会改。

规律 2（可信）：软件报告的状态和真正发生的事，中间隔着一段代码。设备报告、recognized 标签、水印开关，三处都见过对不上。要紧的一项，就直接去量结果。

规律 3（复用）：想省掉重做，就把所有会改变结果的条件都算进钥匙。多算一项，顶多多做几遍；漏掉一项，旧结果就会冒充新结果。

没谈拢的是水印，就是那个听不见的标记。主张默认打开的，靠的是法律：欧盟《人工智能法》第 50 条要求提供这类系统的一方，给合成的声音带上机器读得出、能认出是合成的标记，2026 年 8 月 2 日起适用 [[4]](https://artificialintelligenceact.eu/article/50/)，外壳的代码注释引的就是这一条 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/services/watermark.py#L548-L592)。想关掉的是使用者：有人在另一个语音模型 Chatterbox 的讨论区里问怎么去掉水印，说自己做的是私人的非商业研究 [[5]](https://github.com/resemble-ai/chatterbox/issues/142)。VoiceStudio 现在默认开、允许关、加不上也不拦，代价是查不到标记并不能说明声音不是合成的（推断）。

## 5. 像不像只找到模型作者自测的分，速度只有零散的几个数

三句话容易被当真，证据却没那么足：

1. 「它学得很像。」分数有，是模型作者自己测的。OmniVoice 的论文请人听中英文，按「像不像录音里的人」打 0 到 5 分：它得 3.80，Qwen3-TTS 3.65，ZipVoice 3.35，MaskGCT 3.20，真人原声也只有 3.02 [[6]](https://arxiv.org/html/2604.00688v3#S4.T2)。只领先第二名 0.15 分，比误差（上下 0.17 分）还小；没请人比第 2 节表里的其他引擎，也没写请了几个人。套上外壳的成品，本文没找到谁测过；外壳自带打分工具，也没见公布分数 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/evaluation.md#L3)。
2. 「官方有速度表。」表是有，里面一行数据都还没有 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/benchmarks.md#L31)。OmniVoice 的模型卡自称最快比实时快 40 倍（1 秒算出 40 秒的声音） [[2]](https://huggingface.co/k2-fsa/OmniVoice)；论文用英伟达 H20 显卡测，拿 3 秒录音念 10 秒，一次一句、猜 16 轮，约 31 倍（由 0.0319 折算） [[6]](https://arxiv.org/html/2604.00688v3#S4.T8)。外壳的文档里散着几个数，比如默认引擎在 32 GB 内存的苹果电脑上，同一句话头一次要 15.7 到 21.6 秒，第二次 2.5 秒，差在加载模型 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/perf/baseline.md#L99-L118)。
3. 「在自己电脑上跑，就不联网。」默认时，接口（给别的程序用的入口）只有本机能连 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/main.py#L2811-L2817)，使用统计关着 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/backend/core/analytics.py#L138-L145)。但模型要先从网上下载，桌面应用还会每 6 小时查一次更新 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/electron/src/main/index.ts#L771-L776)。

它做不到的有三件：给不准中文的逐字时间；替你拿不到模型的商用许可；也保证不了学得像，那主要看模型（推断）。桌面专业版每人每年 99 美元，或每人一次付清 199 美元，卖的是远程算力和共享显卡；免费版保留不限量的本机配音 [[1]](https://github.com/debpalash/VoiceStudio/blob/ff6506738292e7e176636712f827606db72f66bd/docs/specs/desktop-pro-page.md#L3-L5)。

## 6. 用户自测与费曼研讨套件

1. 给没听说过它的人讲一遍：一句话变成声音要过哪几步？哪一步换成别家的模型，其余还能照旧？
2. 朋友说：「软件写着 CPU，我的显卡白买了。」你会让对方去看什么，来判断对不对？
3. 要给中文补上准确的逐字时间，你会改外壳的哪一步？还可能错在哪？

## 参考

- [1] debpalash and contributors, "VoiceStudio," v0.6.3, Dec. 24, 2026. [Online]. Available: https://github.com/debpalash/VoiceStudio/tree/ff6506738292e7e176636712f827606db72f66bd (accessed Jan. 1, 2027).
- [2] H. Zhu *et al.*, "OmniVoice," model card, 2026. [Online]. Available: https://huggingface.co/k2-fsa/OmniVoice (accessed Jan. 1, 2027).
- [3] index-tts, "infer_v2_5.py." [Online]. Available: https://github.com/index-tts/index-tts/blob/bf2e967fac7933197143b017a60820b1ad40c448/indextts/infer_v2_5.py (accessed Jan. 1, 2027).
- [4] European Union, "Article 50," *Artificial Intelligence Act*. [Online]. Available: https://artificialintelligenceact.eu/article/50/ (accessed Jan. 1, 2027).
- [5] "How to disable or remove watermark during generation?" resemble-ai/chatterbox, Issue #142, Jun. 9, 2025. [Online]. Available: https://github.com/resemble-ai/chatterbox/issues/142 (accessed Jan. 1, 2027).
- [6] H. Zhu *et al.*, "OmniVoice: Towards Omnilingual Zero-Shot Text-to-Speech with Diffusion Language Models," arXiv:2604.00688v3, Apr. 21, 2026. [Online]. Available: https://arxiv.org/abs/2604.00688v3 (accessed Jan. 1, 2027).
