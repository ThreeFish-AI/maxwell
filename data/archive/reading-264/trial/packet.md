# 源稿对账单子
每句下面是它引的原文，行号是快照里的行号。只报有问题的行，回 `| K# | 问题 | 改法 |`；没问题的不写。

### K1 §0
句子：Qwen-Audio-4-TTS 是阿里云出租的一项念稿服务：你把字发过去，它用指定的声音念出来，按字收钱 [1]
出处：S0 L12+L20564 · [1]
  S0 L8: 百炼语音合成可将文本转换为语音，支持系统音色，也可通过音色复刻、音色设计创建自定义音色，并可控制语速、情感、发音等合成效果。
  S0 L10: ### 模型选型
  S0 L12: 推荐使用 qwen-audio-4-tts 进行实时或非实时语音合成。该模型支持指定合成时长、标记重音，适用于多语种配音、有声书和播客等场景。
  S0 L14: 各系列的模型 ID 参见支持模型。
  S0 L16: ### 音色选择
  S0 L20560: 示例：“你好”为 4 个字符（2+2）；“中A文123”为 8 个字符（2+1+2+1+1+1）；“中文。”为 5 个字符（2+2+1）；“中 文。”为 6 个字符（2+1+2+1）。
  S0 L20562: #### Qwen-Audio-TTS
  S0 L20564: 计费规则：qwen-audio-3.1-tts-flash 按输入和输出的 Token 数分别计费；其他模型按输入文本的字符数计费，输出不计费。
  S0 L20566: 说明以下模型仅在华北2（北京）地域下有免费额度，其他地域均无免费额度。
  S0 L20568: ##### 华北2（北京）

### K2 §0
句子：模型放在阿里云的机房里，不给下载，里面怎么做的也没公开
出处：实测：logs/facts_check.txt 3g、3h、3i 行
  日志 facts_check.txt 3g：
    3g 合成文档里提到权重、开源、论文、技术报告：0 处
  日志 facts_check.txt 3h：
    3h S1 里提到权重、开源、技术报告、arXiv：1 处
        39 - GitHub开源
    3h S2 里提到权重、开源、技术报告、arXiv：6 处
        78 #### 阿里开源R1-Omni，DeepSeek同款RLVR首度结合全模态情感识别，网友：可解释性+多模态学习=下一代AI
        83 Deepseek 开源 阿里
        85 #### 阿里开源首个移动AI项目，淘宝同款推理引擎
        92 #### 芯片卖了56万片之后，阿里平头哥把最值钱的东西开源了
        94 开源AI软件栈SAIL，260+框架即开即用
        122 #### 蚂蚁百灵发布 Ling-3.3-flash：参数规模不变，智能水平登顶开源 Flash 模型榜
    3h S7 里提到权重、开源、技术报告、arXiv：1 处
        13 Models · Audio demos · Technical reports
  日志 facts_check.txt 3i：
    3i S7 项目主页列出的语音合成：4 处
        61 Speech synthesis · 3.0
        63 ### Qwen-Audio-3.0-TTS
        77 Speech synthesis
        93 Speech synthesis

### K3 §0
句子：模型 2026-12-30 上架；截至 2027-01-01 没有更新的版本，也没有更正
出处：实测：logs/facts_check.txt 3l、3o 行
  日志 facts_check.txt 3l：
    3l 上架页里名字带 tts 的条目，照页面从新到旧：52 处
        30842 2026-12-30 qwen-audio-4-tts
        31288 2026-10-21 qwen-audio-3.1-tts-plus
        31352 2026-09-21 qwen-audio-3.1-tts-next
        31398 2026-09-18 qwen-audio-3.1-tts-flash
        31674 2026-07-14 qwen-audio-3.0-tts-plus
        ……其余略
    3l 四代那一条的全文（S0 L30842 到 L30850）： ##### qwen-audio-4-tts 语音合成 Qwen-Audio-4-TTS 是面向多语言、高自然度语音生成场景打造的语音合成大模型，扩展了语言、中文方言和口音覆盖，并进一步增强了语音表达的可控性。模型支持音色与说话风格解耦，通过灵活组合不同音色与说话风格，实现更加丰富的语音表达。在声音复刻场景中，提供多种复刻模式，以满足不同的声音还原与表达需求。同时，模型支持时长、重音及更灵活的 FineTag 控制，可用于内容创作、有声书、播客和影视配音等语音生成场景。 模型详情 #### 2026-12-30
  日志 facts_check.txt 3o：
    3o 合成文档与上架页四代条目里的「更正」「勘误」：0 处

### K4 §0
句子：「305」可以念成三百零五，也可以念成三零五
出处：S0 L1434+L1436 · [1]
  S0 L1430: - false：不使用大模型进行文本规范化。
  S0 L1432: 示例
  S0 L1434: - 输入：请把 305 份资料送到 305 号会议室。
  S0 L1436: - 读法：请把三百零五份资料送到三零五号会议室。
  S0 L1438: enable_markdown_filterboolean可选
  S0 L1440: 是否启用 Markdown 过滤。启用后，服务会在合成前将 Markdown 转换成适合朗读的文本。

### K5 §0
句子：它在云端切句、定读法、合成，再把声音和每个字开口的时刻传回来
出处：S0 L13591+L1428+L1257 · [1]
  S0 L1253: word_timestamp_enabledboolean可选
  S0 L1255: 说明仅适用于流式输出。
  S0 L1257: 是否返回字级时间戳。设为 true 时，可从 output.sentence.words 读取每个字的起止时间。复刻音色支持此功能。使用系统音色时，请在音色列表中查看所选音色是否支持时间戳。
  S0 L1259: 默认值：false
  S0 L1261: seedinteger可选
  S0 L1424: enable_llm_tnboolean可选
  S0 L1426: 是否启用智能文本规范化。默认值为 true。
  S0 L1428: - true：使用大模型根据上下文判断数字、单位等的含义，选择合适的读法。开启后，首段音频（首包）的返回时间会延长。
  S0 L1430: - false：不使用大模型进行文本规范化。
  S0 L1432: 示例
  S0 L13587: 使用复刻音色或设计音色时，合成请求中的模型须与创建音色时指定的目标模型一致。音色创建要求请参见音色复刻或音色设计。
  S0 L13589: #### 文本分段与发送时序
  S0 L13591: Qwen-Audio-TTS、CosyVoice 通过 WebSocket 接入时，收到 task-started 后再按顺序发送文本片段。服务端自动对文本分句：完整语句立即合成，不完整语句暂存，直到语句完整或收到 finish-task 时再合成。
  S0 L13593: 分段输入时，过长的发送间隔会增加合成总时长；若上一段音频已经播完、下一段文本尚未到达，也会造成播放卡顿。单次文本长度、累计长度和发送间隔限制，请参见 Qwen-Audio-TTS 客户端事件或 CosyVoice 客户端事件。
  S0 L13595: 说明使用 SSML 时，需要一次提交完整的 SSML 文本，不支持分段输入。支持的模型、音色和接口请参见 SSML 与 LaTeX。

### K6 §0
句子：用谁的嗓子、照谁的腔调，还能分开选
出处：S0 L1178 · [1]
  S0 L1174: voicestring必填
  S0 L1176: 指定 model 合成时使用的音色 ID。
  S0 L1178: qwen-audio-4-tts 支持系统音色和复刻音色。复刻音色支持音色与韵律解耦，可通过 speaker_timbre 指定音色，通过 speaker_prosody 指定韵律。使用该功能时，仍需传入 voice，建议与 speaker_timbre 保持一致。
  S0 L1180: - 系统音色：从音色列表中选择与 model 匹配的音色。
  S0 L1182: - 自定义音色：填入音色复刻或音色设计返回的音色 ID。model 必须与创建音色时指定的目标模型一致。

### K7 §0
句子：一个汉字算 2 个字符，1.4 元念 1 万个字符
出处：S0 L20554+L20575 · [1]
  S0 L20550: ### 语音合成
  S0 L20552: 字符计算规则：本节中按字符数计费的模型（输入单价按“每万字符”计），其输入文本的字符数按以下规则统计：
  S0 L20554: - 一个汉字（包括简体汉字、繁体汉字、日文汉字和韩文汉字）计为 2 个字符。
  S0 L20556: - 其他字符（如一个英文字母、一个数字、一个标点符号、一个空格、一个日文假名、一个韩文字母）计为 1 个字符。
  S0 L20558: - 使用 SSML 时，SSML 标签本身不计入字符数，仅统计待合成的文本内容。
  S0 L20571: 免费额度（注）
  S0 L20573: 有效期：自开通百炼或模型发布之日起90天内（以较晚者为准）
  S0 L20575: | qwen-audio-4-tts | 1.4元/万字符 | 不计费 | 1万字符
  S0 L20577: | qwen-audio-3.1-tts-plus | 1.4元/万字符 | 不计费 | 1万字符
  S0 L20579: | qwen-audio-3.1-tts-flash | 1.5元/百万 Token | 12元/百万 Token | 100万 Token

### K8 §0
句子：拿公开的 6 段账单一算，个个对得上
出处：实测：logs/selftest.1.txt 「公开实测六段文字全对上」行
  日志 selftest.1.txt 「公开实测六段文字全对上」：
    通过  计费：公开实测六段文字全对上

### K9 §0
句子：在一家第三方的盲听里，它学别人的声音念英文排第 1，念中文排第 3
出处：S3 L40+L529+L564 · [4]
  S3 L36: Released
  S3 L38: Pricing 1
  S3 L40: 1	1
  S3 L41: Qwen-Audio-4-TTS
  S3 L43: 1274
  S3 L526: Compare Text to Speech (TTS) models using the same 8 cloned voices (4 US, 4 UK).
  S3 L528: Language:
  S3 L529: Mandarin / 普通话
  S3 L530: Category:
  S3 L531: All
  S3 L562: 95% interval 1368 to 1420
  S3 L563: 1,103	Dec 2026	$2.99 /1M chars
  S3 L564: 3	2-3
  S3 L565: Qwen-Audio-4-TTS
  S3 L567: 1373

### K10 §0
句子：厂商说的「双项全球第一」，对得上的是英文那两张榜
出处：S1 L88+S3 L40+L898 · [2][4]
  S1 L84: Qwen-Audio-4-ASR｜让语音识别，拥有上下文
  S1 L86: 支持 153 种语言，原生支持实时分角色识别、视觉上下文增强与可控文本润色。模型能够结合语音与画面理解专业术语，在实时转写中区分发言人，并按用户指令直接生成符合场景需求的文本。
  S1 L88: 在Artificial Analysis 最新的全球语音模型榜中，Qwen-Audio-4-TTS斩获语音合成、声音复刻的双项全球第一。
  S1 L90: 随着理解、生成与行动能力的进一步融合，语音 AI 正在从被动响应走向持续交互，从单次指令执行走向动态协作，让人们能够用最自然的交流方式，调用 AI 更强大的理解力、创造力与执行力。
  S1 L92: 欢迎体验
  S3 L36: Released
  S3 L38: Pricing 1
  S3 L40: 1	1
  S3 L41: Qwen-Audio-4-TTS
  S3 L43: 1274
  S3 L894: Released
  S3 L896: Pricing 1
  S3 L898: 1	1-2
  S3 L899: Qwen-Audio-4-TTS
  S3 L901: 1370

### K11 §1
句子：由阿里的千问团队做
出处：S1 L244+S2 L4 · [2][3]
  S1 L241: 英文（501 场）
  S1 L243: 真武芯片上的部分后训练
  S1 L244: Qwen-Audio-4-TTS 的部分后训练在平头哥真武芯片上完成。依托平头哥自研的 T-Head SAIL 软件栈，真武芯片具备良好的 PyTorch 框架及 CUDA 编程接口兼容性，支持 Megatron 分布式训练、BF16 混合精度计算、FlashAttention、Triton Kernel 等关键技术。 基于真武 810芯片，Qwen-Audio团队完成了语言模型与声学模型的联合训练任务，单卡每小时可处理465万token和60小时语音，训练过程稳定，初步实现了向国产算力平台的迁移。
  S1 L246: Qwen-Audio-4-ASR
  S1 L248: Qwen-Audio-4-ASR 基于语音、画面、文本等数据进行统一建模，支持 153 种语言，可按指令输出转写原文、说话人编号和时间戳。
  S2 L1: <!-- 出处: https://www.qbitai.com/2026/12/520085.html -->
  S2 L2: <!-- 抓取: 2027-01-01 18:13:16 +0800 -->
  S2 L4: 阿里发布新一代语音模型Qwen-Audio-4，语音合成登顶全球第一 – 量子位
  S2 L6: - 首页
  S2 L8: - 资讯

### K12 §1
句子：2026 年 12 月 30 日上架到「百炼」，也就是阿里云出租 AI 模型的平台，官方推荐语音合成就用它 [1]
出处：S0 L30840+L30842+L12 · [1]
  S0 L8: 百炼语音合成可将文本转换为语音，支持系统音色，也可通过音色复刻、音色设计创建自定义音色，并可控制语速、情感、发音等合成效果。
  S0 L10: ### 模型选型
  S0 L12: 推荐使用 qwen-audio-4-tts 进行实时或非实时语音合成。该模型支持指定合成时长、标记重音，适用于多语种配音、有声书和播客等场景。
  S0 L14: 各系列的模型 ID 参见支持模型。
  S0 L16: ### 音色选择
  S0 L30836: Qwen-Audio-4-ASR 是面向语音识别和分角色转写的音频语言模型，可将录音转换为文本，并输出与说话人对应的转写内容及时间信息，适用于多语言和复杂声学环境中的录音转写。核心能力如下：1.SDR 分角色识别：输出与说话人对应的转写文本和时间信息，保持跨轮次说话人标签一致，并支持短应答与重叠发言。2.多语言与方言识别：支持多语言、中文方言和语种混用，支持方言原文转写与方言转普通话。3.语种指令：支持不指定语种的自动识别，也可指定目标语种，引导模型输出对应的转写结果。4.复杂场景识别：覆盖噪声、远场、背景对话及多人声等复杂声学场景下的语音识别。5.行业实体与热词定制：支持人名、产品名和专业术语等业务实体识别，以及热词定制。6.上下文辅助识别：利用历史转写内容和业务上下文辅助识别同音词、专业术语与实体名称，保持连续对话中的实体表达一致。7.分角色转写：在转写结果中保留说话人、时间信息及重叠发言。8.业务适配：结合语种指令、热词和…（后面还有 21 字）
  S0 L30838: 模型详情
  S0 L30840: #### 2026-12-30
  S0 L30842: ##### qwen-audio-4-tts
  S0 L30844: 语音合成
  S0 L30846: Qwen-Audio-4-TTS 是面向多语言、高自然度语音生成场景打造的语音合成大模型，扩展了语言、中文方言和口音覆盖，并进一步增强了语音表达的可控性。模型支持音色与说话风格解耦，通过灵活组合不同音色与说话风格，实现更加丰富的语音表达。在声音复刻场景中，提供多种复刻模式，以满足不同的声音还原与表达需求。同时，模型支持时长、重音及更灵活的 FineTag 控制，可用于内容创作、有声书、播客和影视配音等语音生成场景。

### K13 §1
句子：北京和新加坡的机房能用，法兰克福没有
出处：S0 L93+L103+L113 · [1]
  S0 L89: 选择调用地域，查看各系列的模型 ID。
  S0 L91: ##### 北京
  S0 L93: - Qwen-Audio-TTS：qwen-audio-4-tts、qwen-audio-3.1-tts-plus、qwen-audio-3.1-tts-flash、qwen-audio-3.0-tts-plus、qwen-audio-3.0-tts-flash
  S0 L95: - CosyVoice：cosyvoice-v3.5-plus、cosyvoice-v3.5-flash、cosyvoice-v3-plus、cosyvoice-v3-flash、cosyvoice-v2
  S0 L97: - Qwen3-TTS：qwen3-tts-flash-realtime、qwen3-tts-flash
  S0 L99: - MiniMax：MiniMax/speech-2.8-hd、MiniMax/speech-2.8-turbo、MiniMax/speech-02-hd、MiniMax/speech-02-turbo
  S0 L101: ##### 新加坡
  S0 L103: - Qwen-Audio-TTS：qwen-audio-4-tts、qwen-audio-3.1-tts-plus、qwen-audio-3.1-tts-flash、qwen-audio-3.0-tts-plus、qwen-audio-3.0-tts-flash
  S0 L105: - CosyVoice：cosyvoice-v3-plus、cosyvoice-v3-flash
  S0 L107: - Qwen3-TTS：qwen3-tts-flash-realtime、qwen3-tts-flash
  S0 L109: ##### 德国（法兰克福）
  S0 L111: 部署范围：欧盟
  S0 L113: - Qwen-Audio-TTS：qwen-audio-3.1-tts-flash
  S0 L115: ### 语言与方言支持
  S0 L117: 按需要合成的语言或方言选择音色。下表按模型系列和音色类型列出支持范围。

### K14 §1
句子：一次发全，一次收全…念完给一个下载链接，24 小时内有效…做好再放的内容
出处：S0 L51+L1522 · [1]
  S0 L47: 合成方式的区别在于一次输入完整文本还是分段持续输入，以及一次获取完整音频还是边合成边获取音频。流式输出音频与流式输入文本是两种不同的能力。
  S0 L49: | 合成方式 | 文本输入 | 音频输出 | 适用场景
  S0 L51: | 非流式 | 一次发送完整文本。 | 合成完成后获取完整音频。 | 无需边合成边播放的内容制作。
  S0 L53: | 单向流式 | 一次发送完整文本。 | 边合成边分段返回音频。 | 文本已准备好，希望尽早开始播放。
  S0 L55: | 双向流式 | 持续发送文本片段。 | 边合成边分段返回音频。 | 对接大模型等文本持续产生的实时交互。
  S0 L1518: 非流式响应中此字段为空，可通过 output.audio.url 下载完整音频。
  S0 L1520: urlstring
  S0 L1522: 完整音频文件的 URL，有效期 24 小时。
  S0 L1524: idstring
  S0 L1526: 合成音频的标识。

### K15 §1
句子：一次发全，边念边收…一小截一小截…想早点听到开头
出处：S0 L53 · [1]
  S0 L49: | 合成方式 | 文本输入 | 音频输出 | 适用场景
  S0 L51: | 非流式 | 一次发送完整文本。 | 合成完成后获取完整音频。 | 无需边合成边播放的内容制作。
  S0 L53: | 单向流式 | 一次发送完整文本。 | 边合成边分段返回音频。 | 文本已准备好，希望尽早开始播放。
  S0 L55: | 双向流式 | 持续发送文本片段。 | 边合成边分段返回音频。 | 对接大模型等文本持续产生的实时交互。
  S0 L57: - 非实时合成：一次提交完整文本，可选择非流式或流式获取音频，参见非实时语音合成。

### K16 §1
句子：分段发，边念边收…一小截一小截…字还在往外冒，比如聊天
出处：S0 L55 · [1]
  S0 L51: | 非流式 | 一次发送完整文本。 | 合成完成后获取完整音频。 | 无需边合成边播放的内容制作。
  S0 L53: | 单向流式 | 一次发送完整文本。 | 边合成边分段返回音频。 | 文本已准备好，希望尽早开始播放。
  S0 L55: | 双向流式 | 持续发送文本片段。 | 边合成边分段返回音频。 | 对接大模型等文本持续产生的实时交互。
  S0 L57: - 非实时合成：一次提交完整文本，可选择非流式或流式获取音频，参见非实时语音合成。
  S0 L59: - 实时合成：分段或持续提交文本，也可一次提交完整文本，参见实时语音合成。对于移动端等实时交互应用，可按 Realtime API 概述选择可用的接入协议。其中，AOQ（AI over QUIC）针对低延迟和弱网传输进行优化，并内置回声消除和降噪能力。

### K17 §1
句子：声音有三种来源：现成的、拿一段录音学出来的、写一段话描述出来的
出处：S0 L23+L34+L39 · [1]
  S0 L20: | 音色来源 | 需要准备 | 适用场景 | 使用入口
  S0 L22: | 系统音色
  S0 L23: | 无需音频样本或音色描述，选择已有音色即可。
  S0 L24: | 智能客服、有声阅读、内容播报等已有音色能够满足的场景。
  S0 L25: |
  S0 L31: - Qwen-TTS 音色列表
  S0 L33: | 复刻音色
  S0 L34: | 提供目标说话人的音频样本。
  S0 L35: | 复用品牌代言人、主播等已有声音，创建个性化语音助手或虚拟主播。
  S0 L36: | 音色复刻
  S0 L38: | 设计音色
  S0 L39: | 用文字描述期望的声音，例如“温暖的低音女声”。
  S0 L40: | 没有录音素材，需要为品牌、游戏或动画角色创建新音色。
  S0 L41: | 音色设计

### K18 §1
句子：第三种行话叫音色设计，四代还用不了
出处：S0 L6363 · [1]
  S0 L6359: ### 支持模型
  S0 L6361: ##### 华北2（北京）
  S0 L6363: - Qwen-Audio-TTS：qwen-audio-3.1-tts-plus、qwen-audio-3.1-tts-flash、qwen-audio-3.0-tts-plus、qwen-audio-3.0-tts-flash
  S0 L6365: - CosyVoice：cosyvoice-v3.5-plus、cosyvoice-v3.5-flash、cosyvoice-v3-plus、cosyvoice-v3-flash
  S0 L6367: 说明CosyVoice 音色设计基于 FunAudioGen-VD 模型能力。

### K19 §1
句子：比起上一代，它多了四样本事：指定念多少秒，标出哪个词要念重
出处：S0 L1211+L1170 · [1]
  S0 L1166: textstring必填
  S0 L1168: 待合成文本。可直接传入纯文本。传入 SSML 文本时，将 enable_ssml 设为 true。
  S0 L1170: 使用 qwen-audio-4-tts 时，在文本中用 <strong> 和 </strong> 包裹需要重读的词语。例如，我说的是<strong>明天</strong>下午三点。
  S0 L1172: 朗读中文数学公式时，可用一对 $ 将 LaTeX 公式嵌入文本，无需额外设置参数。例如，$\frac{2}{7}$ 读作“七分之二”。在 JSON 字符串中，反斜杠需写成 \\。分数和根式的写法见LaTeX 标签与符号。
  S0 L1174: voicestring必填
  S0 L1207: }
  S0 L1209: durationnumber可选
  S0 L1211: 整个任务的目标音频时长，仅适用于 qwen-audio-4-tts。单位为秒，支持小数。取值大于 0 且不超过 60。传入 0 等同于不指定时长。建议设为自然朗读时长的 0.5 到 2 倍，超出该范围可能导致内容失真或时长偏离目标。设置 rate 后，模型先按目标时长合成，再调整语速。
  S0 L1213: formatstring可选
  S0 L1215: 音频编码格式。可选 mp3、pcm、wav、opus。

### K20 §1
句子：在两种学声音的方式里选一种，拿一个人的嗓子配另一个人的腔调 [1]
出处：S0 L1194+L1186+L1190 · [1]
  S0 L1182: - 自定义音色：填入音色复刻或音色设计返回的音色 ID。model 必须与创建音色时指定的目标模型一致。
  S0 L1184: speaker_timbrestring可选
  S0 L1186: 指定用于控制声音特征的复刻音色 ID，仅适用于 qwen-audio-4-tts。省略时沿用 voice 的音色特征。仅限复刻音色之间组合，不能与系统音色混用。
  S0 L1188: speaker_prosodystring可选
  S0 L1190: 指定用于控制说话风格、语调和节奏的复刻音色 ID，仅适用于 qwen-audio-4-tts。省略时沿用 voice 的韵律。仅限复刻音色之间组合，不能与系统音色混用。
  S0 L1192: speech_modestring可选
  S0 L1194: 韵律模式，仅适用于 qwen-audio-4-tts。
  S0 L1196: - prosody（默认）：韵律美化模式，提升合成语音的自然度和流畅度。系统音色仅支持此模式。
  S0 L1198: - similarity：相似度优先模式，尽量保留参考音频的说话风格、语调和节奏。仅适用于复刻音色。

### K21 §1
句子：阿里云还有一个产品叫智能语音交互，里面的「QwenAudio4-TTS-Preview」是预览版，拿录音学声音时「仅支持英文」[7]
出处：S6 L129 · [7]
  S6 L126: 使用参考音频合成时，Qwen-Audio-3.0-TTS-Plus 支持中文和英文，Qwen-Audio-3.1-TTS-Plus 和 Qwen-Audio-3.1-TTS-Flash 仅支持英文。
  S6 L128: -
  S6 L129: QwenAudio4-TTS-Preview 支持使用参考音频复刻，仅支持英文。
  S6 L131: import json
  S6 L132: import os

### K22 §2
句子：一个主账号每分钟最多发 180 次
出处：S0 L28907+L25310 · [1]
  S0 L25306: 百炼模型限流规则与各模型限流额度。主流生成模型采用同步动态限流（软限流），TPM 限流值随百炼月消费档位按月调整；视频生成等异步模型采用异步动态限流，并发额度随百炼月消费档位按月调整，超出并发额度的任务进入排队等待；其余模型与地域为静态限流，超出限制时请求被拒绝，通常在一分钟内自动恢复。限流按主账号维度计算，RAM 子账号、业务空间和 API Key 调用量合并。
  S0 L25308: ### 限流规则
  S0 L25310: - 账号级别限流：限流按主账号维度计算，账号下所有RAM子账号、业务空间和API Key 的调用量合并计算。
  S0 L25312: - 模型独立限流：不同模型限流额度相互独立，具体参见下方表格。
  S0 L25314: - 限流形态：模型限流形态分为以下三类：
  S0 L28903: ##### 华北2（北京）
  S0 L28905: | 模型名称 | 每分钟调用次数（RPM） | 默认并发数
  S0 L28907: | qwen-audio-4-tts | 180 | 100
  S0 L28909: | qwen-audio-3.1-tts-plus | 180 | 30
  S0 L28911: | qwen-audio-3.1-tts-flash | 180 | 100

### K23 §2
句子：也可能按秒来管，合每秒 3 次
出处：推断：第 0 号快照 L25664 写明按秒的上限是每分钟上限除以 60，180÷60=3
  S0 L25660: 未纳入同步动态限流的模型采用静态限流，规则如下：
  S0 L25662: - 固定限流值：各模型的限流值固定且相互独立。部分语音模型还限制同时处理的请求数（并发数）。
  S0 L25664: - 秒级执行：限流除按分钟级 RPM/TPM 外，还可能按秒级 RPS（RPM/60）与 TPS（TPM/60）执行，短时间内的请求爆发即使未超出分钟级上限也可能触发限流。
  S0 L25666: - 触发与恢复：超出限制时请求被拒绝并返回 429 错误，通常在一分钟内自动恢复，具体错误信息分类参见为什么触发限流？与错误码。
  S0 L25668: #### 文本生成

### K24 §2
句子：发得太多会被退回，错误编号是 429，这次没有声音，通常一分钟内恢复
出处：S0 L25666 · [1]
  S0 L25662: - 固定限流值：各模型的限流值固定且相互独立。部分语音模型还限制同时处理的请求数（并发数）。
  S0 L25664: - 秒级执行：限流除按分钟级 RPM/TPM 外，还可能按秒级 RPS（RPM/60）与 TPS（TPM/60）执行，短时间内的请求爆发即使未超出分钟级上限也可能触发限流。
  S0 L25666: - 触发与恢复：超出限制时请求被拒绝并返回 429 错误，通常在一分钟内自动恢复，具体错误信息分类参见为什么触发限流？与错误码。
  S0 L25668: #### 文本生成
  S0 L25670: ##### 千问语言模型

### K25 §2
句子：服务按整句干活：「完整语句立即合成，不完整语句暂存」
出处：S0 L13591 · [1]
  S0 L13587: 使用复刻音色或设计音色时，合成请求中的模型须与创建音色时指定的目标模型一致。音色创建要求请参见音色复刻或音色设计。
  S0 L13589: #### 文本分段与发送时序
  S0 L13591: Qwen-Audio-TTS、CosyVoice 通过 WebSocket 接入时，收到 task-started 后再按顺序发送文本片段。服务端自动对文本分句：完整语句立即合成，不完整语句暂存，直到语句完整或收到 finish-task 时再合成。
  S0 L13593: 分段输入时，过长的发送间隔会增加合成总时长；若上一段音频已经播完、下一段文本尚未到达，也会造成播放卡顿。单次文本长度、累计长度和发送间隔限制，请参见 Qwen-Audio-TTS 客户端事件或 CosyVoice 客户端事件。
  S0 L13595: 说明使用 SSML 时，需要一次提交完整的 SSML 文本，不支持分段输入。支持的模型、音色和接口请参见 SSML 与 LaTeX。

### K26 §2
句子：要是分两截发，先到的是「请把 305 份资料」，它会存着不出声，等后半截到了，或者你告诉它发完了，才念
出处：推断：把第 0 号快照 L13591 的规则套到 L1434 的例句上
  S0 L1430: - false：不使用大模型进行文本规范化。
  S0 L1432: 示例
  S0 L1434: - 输入：请把 305 份资料送到 305 号会议室。
  S0 L1436: - 读法：请把三百零五份资料送到三零五号会议室。
  S0 L1438: enable_markdown_filterboolean可选
  S0 L13587: 使用复刻音色或设计音色时，合成请求中的模型须与创建音色时指定的目标模型一致。音色创建要求请参见音色复刻或音色设计。
  S0 L13589: #### 文本分段与发送时序
  S0 L13591: Qwen-Audio-TTS、CosyVoice 通过 WebSocket 接入时，收到 task-started 后再按顺序发送文本片段。服务端自动对文本分句：完整语句立即合成，不完整语句暂存，直到语句完整或收到 finish-task 时再合成。
  S0 L13593: 分段输入时，过长的发送间隔会增加合成总时长；若上一段音频已经播完、下一段文本尚未到达，也会造成播放卡顿。单次文本长度、累计长度和发送间隔限制，请参见 Qwen-Audio-TTS 客户端事件或 CosyVoice 客户端事件。
  S0 L13595: 说明使用 SSML 时，需要一次提交完整的 SSML 文本，不支持分段输入。支持的模型、音色和接口请参见 SSML 与 LaTeX。

### K27 §2
句子：漏了「发完了」这一声，末尾的声音可能就丢了
出处：S0 L1709+L4276 · [1]
  S0 L1705: - 接收音频：通过 binary 通道接收音频流
  S0 L1707: - 通知服务端结束任务：
  S0 L1709: 待文本发送完毕后，客户端发送finish-task事件通知服务端结束任务，并继续接收服务端返回的音频流。此步骤不可省略，否则可能导致语音数据不完整。
  S0 L1711: - 任务结束：
  S0 L1713: 客户端收到服务端返回的task-finished事件，标志着任务结束。
  S0 L4272: - 发送文本片段的间隔不得超过23秒，否则触发“request timeout after 23 seconds”异常。
  S0 L4274: 若无待发送文本，需及时调用 stop结束任务。
  S0 L4276: 重要请务必确保调用stop方法，否则可能会导致结尾部分的文本无法成功转换为语音。
  S0 L4278: 服务端强制设定23秒超时机制，客户端无法修改该配置。
  S0 L4280: # coding=utf-8

### K28 §2
句子：它默认先让一个能读懂文字的大模型看上下文，判断数字和单位怎么念
出处：S0 L1426+L1428 · [1]
  S0 L1422: 在合成前替换文本，以键值对表示原词和替换文本。
  S0 L1424: enable_llm_tnboolean可选
  S0 L1426: 是否启用智能文本规范化。默认值为 true。
  S0 L1428: - true：使用大模型根据上下文判断数字、单位等的含义，选择合适的读法。开启后，首段音频（首包）的返回时间会延长。
  S0 L1430: - false：不使用大模型进行文本规范化。
  S0 L1432: 示例

### K29 §2
句子：官方给的结果是「请把三百零五份资料送到三零五号会议室。」
出处：S0 L1436 · [1]
  S0 L1432: 示例
  S0 L1434: - 输入：请把 305 份资料送到 305 号会议室。
  S0 L1436: - 读法：请把三百零五份资料送到三零五号会议室。
  S0 L1438: enable_markdown_filterboolean可选
  S0 L1440: 是否启用 Markdown 过滤。启用后，服务会在合成前将 Markdown 转换成适合朗读的文本。

### K30 §2
句子：代价是第一截声音来得晚一点
出处：S0 L1428 · [1]
  S0 L1424: enable_llm_tnboolean可选
  S0 L1426: 是否启用智能文本规范化。默认值为 true。
  S0 L1428: - true：使用大模型根据上下文判断数字、单位等的含义，选择合适的读法。开启后，首段音频（首包）的返回时间会延长。
  S0 L1430: - false：不使用大模型进行文本规范化。
  S0 L1432: 示例

### K31 §2
句子：存成 WAV 这种声音文件的话，开头记的总长度可能不准
出处：S0 L13619 · [1]
  S0 L13615: #### 音频格式与播放器适配
  S0 L13617: 保存完整音频文件时，请求中的音频格式应与文件后缀一致，并确认播放器支持对应的格式和采样率。流式播放异常时，可先将音频流保存为完整文件：若文件也无法播放，检查格式与播放器；若文件能正常播放，则检查播放实现是否支持流式音频，例如 ffmpeg、pyaudio、AudioFormat、MediaSource 等。
  S0 L13619: 流式返回 WAV 时，文件头可能无法反映最终音频长度。如需准确的时长信息，可将 format 设为 pcm，接收完整音频后添加包含实际长度的 WAV 文件头。
  S0 L13621: #### 回调与播放调度
  S0 L13623: 实时合成的回调运行在 WebSocket 线程，阻塞性业务逻辑会影响音频数据接收。可将音频写入独立缓冲区，在其他线程中处理。播放卡顿时，还需检查文本发送速度和网络稳定性；网络波动可能导致音频传输中断或延迟。

### K32 §2
句子：收费数的是字符：一个汉字算 2 个，一个字母、数字、标点或空格算 1 个
出处：S0 L20554+L20556 · [1]
  S0 L20550: ### 语音合成
  S0 L20552: 字符计算规则：本节中按字符数计费的模型（输入单价按“每万字符”计），其输入文本的字符数按以下规则统计：
  S0 L20554: - 一个汉字（包括简体汉字、繁体汉字、日文汉字和韩文汉字）计为 2 个字符。
  S0 L20556: - 其他字符（如一个英文字母、一个数字、一个标点符号、一个空格、一个日文假名、一个韩文字母）计为 1 个字符。
  S0 L20558: - 使用 SSML 时，SSML 标签本身不计入字符数，仅统计待合成的文本内容。
  S0 L20560: 示例：“你好”为 4 个字符（2+2）；“中A文123”为 8 个字符（2+1+2+1+1+1）；“中文。”为 5 个字符（2+2+1）；“中 文。”为 6 个字符（2+1+2+1）。

### K33 §2
句子：这句有 11 个汉字、6 个数字、4 个空格、1 个句号，共 33 个字符
出处：实测：logs/experiments.1.txt 第 1 行（11×2+6+4+1=33）
  日志 experiments.1.txt 第 1 行：
    走查  「请把 305 份资料送到 305 号会议室。」计 33 个字符，0.00462 元；念出来是「请把三百零五份资料送到三零五号会议室」
    走查  1000 个汉字计 2000 个字符，0.28 元；1.4 元能念 5000 个汉字
    E1 计费  把汉字也当 1 个数：示例句算成 12，实收 22，少算 45.5%

### K34 §2
句子：北京的价钱是 1 万个字符 1.4 元
出处：S0 L20575 · [1]
  S0 L20571: 免费额度（注）
  S0 L20573: 有效期：自开通百炼或模型发布之日起90天内（以较晚者为准）
  S0 L20575: | qwen-audio-4-tts | 1.4元/万字符 | 不计费 | 1万字符
  S0 L20577: | qwen-audio-3.1-tts-plus | 1.4元/万字符 | 不计费 | 1万字符
  S0 L20579: | qwen-audio-3.1-tts-flash | 1.5元/百万 Token | 12元/百万 Token | 100万 Token

### K35 §2
句子：合 0.00462 元
出处：实测：logs/experiments.1.txt 第 1 行
  日志 experiments.1.txt 第 1 行：
    走查  「请把 305 份资料送到 305 号会议室。」计 33 个字符，0.00462 元；念出来是「请把三百零五份资料送到三零五号会议室」
    走查  1000 个汉字计 2000 个字符，0.28 元；1.4 元能念 5000 个汉字
    E1 计费  把汉字也当 1 个数：示例句算成 12，实收 22，少算 45.5%

### K36 §2
句子：声音本身不另收钱
出处：S0 L20564 · [1]
  S0 L20560: 示例：“你好”为 4 个字符（2+2）；“中A文123”为 8 个字符（2+1+2+1+1+1）；“中文。”为 5 个字符（2+2+1）；“中 文。”为 6 个字符（2+1+2+1）。
  S0 L20562: #### Qwen-Audio-TTS
  S0 L20564: 计费规则：qwen-audio-3.1-tts-flash 按输入和输出的 Token 数分别计费；其他模型按输入文本的字符数计费，输出不计费。
  S0 L20566: 说明以下模型仅在华北2（北京）地域下有免费额度，其他地域均无免费额度。
  S0 L20568: ##### 华北2（北京）

### K37 §2
句子：用量是累计着报的
出处：S0 L3715 · [1]
  S0 L3711: 计费用量，在 sentence-end 事件中返回。
  S0 L3713: 说明
  S0 L3715: - usage 表示当前任务的累计用量，不要将各事件中的 usage 相加。任务完成后，以 task-finished 中的最终累计用量为准。
  S0 L3717: - qwen-audio-3.1-tts-flash：按输入和输出 Token 计费，用量分别对应 input_tokens 和 output_tokens，合计见 total_tokens。
  S0 L3719: - qwen-audio-3.1-tts-plus：按字符计费（characters），同时返回上述 Token 统计字段。

### K38 §2
句子：假如连发三句，每句 22 个字符，会依次报 22、44、66，要付的是最后那个 66，三个数加起来就多算了一倍
出处：实测：logs/experiments.1.txt E1 计费第 2 行
  日志 experiments.1.txt E1 计费 第 2 行：
    E1 计费  三句话的用量依次报 [22, 44, 66]：取最后一个是 66，加起来是 132，多算成 2.0 倍

### K39 §2
句子：一次最多 20,000 个字符，累计 200,000 个；两截之间隔超过 23 秒会断开
出处：S0 L3411+L3415 · [1]
  S0 L3407: 包含待合成文本。
  S0 L3409: textstring必填
  S0 L3411: 待合成文本。单次最多 20000 字符，累计最多 200000 字符。
  S0 L3413: 使用 qwen-audio-4-tts 时，在文本中用 <strong> 和 </strong> 包裹需要重读的词语。例如，我说的是<strong>明天</strong>下午三点。
  S0 L3415: 说明发送间隔不得超过 23 秒，否则连接超时。
  S0 L3417: {
  S0 L3418: "header": {

### K40 §2
句子：念完闲着 60 秒，也会断开 [1]
出处：S0 L13631 · [1]
  S0 L13627: #### 连接复用与任务隔离
  S0 L13629: 通过原始 WebSocket 协议调用 Qwen-Audio-TTS、CosyVoice 时，同一连接可顺序处理多轮合成。收到本轮 task-finished 后，必须使用新的 task_id 发送 run-task，再按该系列的流程发送文本；取消任务后也按此流程复用连接。
  S0 L13631: 对于 Qwen-Audio-TTS、CosyVoice、Sambert，任务结束后空闲 60 秒会自动断开连接。长时间空闲后的调用应按重新建连的情况评估。
  S0 L13633: 使用 Python SDK 的 client.audio.tts.connect 时，会话在任务结束或取消后默认关闭底层连接。需要复用连接时，可先通过 client.ws_connection() 创建共享连接，再以 connection= 传入会话；共享连接由调用方通过 WsConnection.close 关闭。
  S0 L13635: #### 鉴权身份与隔离范围

### K41 §2
句子：第 4 步只漏出两句口风，都在发布稿里：改了模型架构，所以嗓子和腔调能分开管
出处：S1 L181 · [2]
  S1 L177: 同一段民俗讲解，听听两种复刻模式的区别：
  S1 L179: 音色与韵律解耦
  S1 L181: 通过改进模型架构，Qwen-Audio-4-TTS 支持独立控制音色与说话风格。用户可以自由搭配两者，生成更自然、更多样的语音。
  S1 L183: 基于这一架构，模型支持多参考声音复刻。例如，可以将参考音频 A 的说话风格与参考音频 B 的音色组合起来。这样，既能用不同音色演绎同一种说话风格，也能用同一种音色呈现不同的表达。
  S1 L185: 语种与音色扩展

### K42 §2
句子：一部分训练是「语言模型与声学模型的联合训练」[2]
出处：S1 L244 · [2]
  S1 L241: 英文（501 场）
  S1 L243: 真武芯片上的部分后训练
  S1 L244: Qwen-Audio-4-TTS 的部分后训练在平头哥真武芯片上完成。依托平头哥自研的 T-Head SAIL 软件栈，真武芯片具备良好的 PyTorch 框架及 CUDA 编程接口兼容性，支持 Megatron 分布式训练、BF16 混合精度计算、FlashAttention、Triton Kernel 等关键技术。 基于真武 810芯片，Qwen-Audio团队完成了语言模型与声学模型的联合训练任务，单卡每小时可处理465万token和60小时语音，训练过程稳定，初步实现了向国产算力平台的迁移。
  S1 L246: Qwen-Audio-4-ASR
  S1 L248: Qwen-Audio-4-ASR 基于语音、画面、文本等数据进行统一建模，支持 153 种语言，可按指令输出转写原文、说话人编号和时间戳。

### K43 §2
句子：没有论文，没有可以下载的模型
出处：实测：logs/facts_check.txt 3g、3h 行
  日志 facts_check.txt 3g：
    3g 合成文档里提到权重、开源、论文、技术报告：0 处
  日志 facts_check.txt 3h：
    3h S1 里提到权重、开源、技术报告、arXiv：1 处
        39 - GitHub开源
    3h S2 里提到权重、开源、技术报告、arXiv：6 处
        78 #### 阿里开源R1-Omni，DeepSeek同款RLVR首度结合全模态情感识别，网友：可解释性+多模态学习=下一代AI
        83 Deepseek 开源 阿里
        85 #### 阿里开源首个移动AI项目，淘宝同款推理引擎
        92 #### 芯片卖了56万片之后，阿里平头哥把最值钱的东西开源了
        94 开源AI软件栈SAIL，260+框架即开即用
        122 #### 蚂蚁百灵发布 Ling-3.3-flash：参数规模不变，智能水平登顶开源 Flash 模型榜
    3h S7 里提到权重、开源、技术报告、arXiv：1 处
        13 Models · Audio demos · Technical reports

### K44 §2
句子：项目主页上的语音合成也只列到 3.0 [8]
出处：S7 L61+L63 · [8]
  S7 L57: Multilingual and dialect recognition with streaming transcription, contextual recognition and hotwords.
  S7 L59: Project demos →
  S7 L61: Speech synthesis · 3.0
  S7 L63: ### Qwen-Audio-3.0-TTS
  S7 L65: Controllable speech synthesis, cross-lingual voice cloning and long-form generation.
  S7 L67: Project demos →

### K45 §2
句子：三代是这么做的：先由语言模型写出一串声音记号，每秒 12.5 个
出处：S5 L141 · [6]
  S5 L138: [图:Refer to caption]
  S5 L139: Figure 3: Overall architecture of Qwen-Audio-3.0-TTS, comprising the language model, flow-matching model, and vocoder.
  S5 L141: As shown in Figure 3, Qwen-Audio-3.0-TTS is built on a three-component synthesis architecture comprising a language model (LM) for semantic token prediction, a flow-matching model (FM) for acoustic feature reconstruction, and a causal BigVGAN vocoder [14] for waveform synthesis. A 12.5 Hz low-frame-rate speech tokenizer reduces autoregressive decoding cost, while the progressive LM–FM training paradigm improves linguistic accuracy, acoustic fidelity, controllability, and robustness.
  S5 L143: ### 2.1 Low-Frame-Rate Speech Tokenizer
  S5 L145: As shown in Figure 4, the tokenizer follows the supervised design of CosyVoice3 [4]: a causal SenseVoice encoder [15] and Finite Scalar Quantization (FSQ) [16] are integrated into a multi-task voice-encoder pipeline inspired by MinMo [17]. It maps Mel features to 12.5 Hz discrete tokens and learns the representation through supervised ASR, language, emotion, audio-event, speaker, and general audio-analysis tasks.

### K46 §2
句子：再由第二个模型把记号补成细致的声音特征；最后还原成声波 [6]
出处：S5 L141 · [6]
  S5 L138: [图:Refer to caption]
  S5 L139: Figure 3: Overall architecture of Qwen-Audio-3.0-TTS, comprising the language model, flow-matching model, and vocoder.
  S5 L141: As shown in Figure 3, Qwen-Audio-3.0-TTS is built on a three-component synthesis architecture comprising a language model (LM) for semantic token prediction, a flow-matching model (FM) for acoustic feature reconstruction, and a causal BigVGAN vocoder [14] for waveform synthesis. A 12.5 Hz low-frame-rate speech tokenizer reduces autoregressive decoding cost, while the progressive LM–FM training paradigm improves linguistic accuracy, acoustic fidelity, controllability, and robustness.
  S5 L143: ### 2.1 Low-Frame-Rate Speech Tokenizer
  S5 L145: As shown in Figure 4, the tokenizer follows the supervised design of CosyVoice3 [4]: a causal SenseVoice encoder [15] and Finite Scalar Quantization (FSQ) [16] are integrated into a multi-task voice-encoder pipeline inspired by MinMo [17]. It maps Mel features to 12.5 Hz discrete tokens and learns the representation through supervised ASR, language, emotion, audio-event, speaker, and general audio-analysis tasks.

### K47 §2
句子：四代的官方示例里，2.4 秒的声音报了 30 个输出记号，除下来也是每秒 12.5 个 [1]
出处：实测：logs/experiments.1.txt E4 时间戳第 2 行 · [1]
  日志 experiments.1.txt E4 时间戳 第 2 行：
    E4 时间戳  一格 80 毫秒，合 2.4 帧；示例音频 30 个输出记号、2400 毫秒，每秒 12.5 个

### K48 §2
句子：只说明两代数记号的快慢一样，证明不了四代里面还是这三步
出处：推断：只由前两行的数得出，四代的内部没有公开
  没有行号锚点

### K49 §2
句子：汉字也当 1 个字符数，官方示例句「你好，欢迎使用语音合成。」只算出 12 个，官方报的是 22 个，少算 45.5%（实测）
出处：实测：logs/experiments.1.txt E1 计费第 1 行
  日志 experiments.1.txt E1 计费 第 1 行：
    E1 计费  把汉字也当 1 个数：示例句算成 12，实收 22，少算 45.5%

### K50 §2
句子：不等一句说完就念，两句诗会碎成 5 段，头一段只有「床前明」三个字（实测）
出处：实测：logs/experiments.1.txt E2 切句第 2 行
  日志 experiments.1.txt E2 切句 第 2 行：
    E2 切句  来多少念多少：5 段 ['床前明', '月光，疑是', '地上霜。举头望', '明月，低头思故', '乡。']

### K51 §2
句子：一位开发者公开了 6 段字和收费的字符数，这套数法全对上了（实测）[5]
出处：实测：logs/selftest.1.txt 「公开实测六段文字全对上」行 · [5]
  日志 selftest.1.txt 「公开实测六段文字全对上」：
    通过  计费：公开实测六段文字全对上

### K52 §3
句子：现成的叫系统音色，四代一共 33 个
出处：实测：logs/facts_check.txt 1a 行
  日志 facts_check.txt 1a：
    1a 四代系统音色：33 个（S0 L10709 到 L10773，音色 ID 以 _v4 结尾的行）

### K53 §3
句子：标读音、给指令、要每个字的时刻都行
出处：S0 L10705 · [1]
  S0 L10701: #### qwen-audio-4-tts
  S0 L10703: ##### 精品音色
  S0 L10705: 以下音色支持相同的语言、方言和口音，均支持 SSML、指令控制和字级时间戳。将 voice 设为表中的音色 ID。
  S0 L10707: | 名称 | 音色 ID | 性别 | 功能适配标签 | 试听
  S0 L10709: | 龙安灵心 | longanlingxin_v4 | 女 | 社交陪伴（旗舰音色） |

### K54 §3
句子：录音推荐 10 到 20 秒，最长 60 秒，里面至少有 5 秒连续、清楚的朗读
出处：S0 L5194+L5206 · [1]
  S0 L5191: | WAV（16-bit）、MP3、M4A
  S0 L5193: | 音频时长
  S0 L5194: | 推荐 10～20 秒，最长不超过 60 秒。
  S0 L5196: | 文件大小
  S0 L5197: | ≤ 10 MB
  S0 L5203: | 单声道或双声道。双声道音频仅处理首声道，首声道需包含有效人声。
  S0 L5205: | 内容
  S0 L5206: | 至少包含 5 秒连续清晰的朗读内容，其余部分仅允许短暂停顿（≤ 2 秒）。避免背景音乐、环境噪声和其他人声。使用正常语速的说话音频，不使用歌曲或唱歌录音。
  S0 L5208: | 支持语言
  S0 L5209: |

### K55 §3
句子：学一个声音不收钱
出处：S0 L5343 · [1]
  S0 L5339: - MiniMax 创建的音色不受上述数量配额约束。
  S0 L5341: ### 计费说明
  S0 L5343: - Qwen-Audio-TTS / Qwen-Audio-Realtime / CosyVoice：创建音色免费。使用复刻音色合成语音或进行实时语音对话时，按目标模型计费。具体费用请参见模型计费。
  S0 L5345: - Qwen-Audio-Live：实时语音对话费用见模型调用计费。
  S0 L5347: - MiniMax：音色复刻本身不计费。复刻请求生成的试听音频按同步语音合成单价计费；首次使用复刻音色进行语音合成时，扣除 9.9 元音色解锁费用，且无免费额度。

### K56 §3
句子：每个账号最多存 1,000 个，默认长期有效，也能查询、更新、删除
出处：S0 L5333+L5303+L5364 · [1]
  S0 L5299: - 更新音色：替换参考音频，保留原有音色 ID。
  S0 L5301: - 删除音色：删除不再使用的音色，释放配额。
  S0 L5303: 创建的音色默认长期有效。保存音色 ID，需要时可通过查询接口确认音色是否可用。
  S0 L5305: 查询或删除 qwen-audio-4-live 的复刻音色时，在音色复刻 HTTP API 中传入 input.voice_id。将 input.action 设为 query_voice 可查询音色状态，设为 delete_voice 可删除音色。
  S0 L5307: 说明MiniMax 的音色查询与删除请参见声音管理。
  S0 L5329: - CosyVoice：cosyvoice-v3-plus、cosyvoice-v3-flash
  S0 L5331: ### 配额与限制
  S0 L5333: - 音色数量：每个阿里云百炼账号的自定义音色总数上限为 1000 个。音色复刻和音色设计共用该配额，不按模型分别计算。
  S0 L5335: 说明
  S0 L5337: - 达到上限后，新的音色复刻或音色设计创建请求将失败。需先删除不再使用的音色，释放配额后再创建。
  S0 L5361: <!-- 出处: https://help.aliyun.com/zh/model-studio/voice-clone-design-http-api -->
  S0 L5362: <!-- 抓取: 2027-01-01 18:13:17 +0800 -->
  S0 L5364: 创建、查询、更新和删除 Qwen-Audio 与 CosyVoice 复刻音色。
  S0 L5366: 本文适用于 Qwen-Audio-TTS、Qwen-Audio-Realtime、Qwen-Audio-Live 和 CosyVoice。为 qwen-audio-4-live 复刻音色的示例见 Qwen-Audio-Live 音色复刻。
  S0 L5368: 先获取 API Key并配置环境变量。请求示例读取 DASHSCOPE_API_KEY。使用不同 API 管理同一音色时，请使用同一账号。

### K57 §3
句子：两种声音都能说 24 种方言、7 种口音
出处：实测：logs/facts_check.txt 1b 行
  日志 facts_check.txt 1b：
    1b 方言：24 种（S0 L10785 起） zh-ha zh-qd zh-nj zh-tj zh-nan zh-yue zh-wz zh-hn zh-sc zh-sz zh-jn zh-shan zh-ne zh-yn zh-ah zh-cq zh-hz zh-sh zh-hb zh-jx zh-sx zh-he zh-gs zh-nx
    1b 口音：7 种（S0 L10813 起） zh-cmn-tw zh-cmn-abc zh-cmn-hk zh-cmn-gx zh-yue-hk en-us en-gb

### K58 §3
句子：两种声音都能说…在 `language_hints` 这一格里指明 [1]
出处：S0 L10777 · [1]
  S0 L10773: | 龙修 | longxiu_v4 | 男 | 有声书 |
  S0 L10775: ##### 语言、方言和口音
  S0 L10777: 将 language_hints 设为仅包含一个语种代码的数组，例如 ["zh-yue"] 表示广东话。该模型的系统音色和复刻音色均支持表中的语言、方言和口音。
  S0 L10779: ##### 常规语种
  S0 L10781: | 语种 | 代码 | 语种 | 代码

### K59 §3
句子：默认的 `prosody` 会把念法理顺，`similarity` 则「尽量保留参考音频的说话风格、语调和节奏」
出处：S0 L1196+L1198 · [1]
  S0 L1192: speech_modestring可选
  S0 L1194: 韵律模式，仅适用于 qwen-audio-4-tts。
  S0 L1196: - prosody（默认）：韵律美化模式，提升合成语音的自然度和流畅度。系统音色仅支持此模式。
  S0 L1198: - similarity：相似度优先模式，尽量保留参考音频的说话风格、语调和节奏。仅适用于复刻音色。
  S0 L1200: 以下 input 片段使用 A 的音色和 B 的韵律。请将 voice_A 和 voice_B 替换为 qwen-audio-4-tts 的两个复刻音色 ID。
  S0 L1202: {

### K60 §3
句子：`speaker_timbre` 管嗓子，行话叫音色；`speaker_prosody` 管腔调，就是说话的快慢、起伏和停顿，行话叫韵律
出处：S0 L1178+L1190 · [1]
  S0 L1174: voicestring必填
  S0 L1176: 指定 model 合成时使用的音色 ID。
  S0 L1178: qwen-audio-4-tts 支持系统音色和复刻音色。复刻音色支持音色与韵律解耦，可通过 speaker_timbre 指定音色，通过 speaker_prosody 指定韵律。使用该功能时，仍需传入 voice，建议与 speaker_timbre 保持一致。
  S0 L1180: - 系统音色：从音色列表中选择与 model 匹配的音色。
  S0 L1182: - 自定义音色：填入音色复刻或音色设计返回的音色 ID。model 必须与创建音色时指定的目标模型一致。
  S0 L1186: 指定用于控制声音特征的复刻音色 ID，仅适用于 qwen-audio-4-tts。省略时沿用 voice 的音色特征。仅限复刻音色之间组合，不能与系统音色混用。
  S0 L1188: speaker_prosodystring可选
  S0 L1190: 指定用于控制说话风格、语调和节奏的复刻音色 ID，仅适用于 qwen-audio-4-tts。省略时沿用 voice 的韵律。仅限复刻音色之间组合，不能与系统音色混用。
  S0 L1192: speech_modestring可选
  S0 L1194: 韵律模式，仅适用于 qwen-audio-4-tts。

### K61 §3
句子：声音在创建时就绑定到一个模型，「不能跨模型使用」
出处：S0 L4856 · [1]
  S0 L4852: - 准备符合音频要求的音频文件。Qwen-Audio-TTS、Qwen-Audio-Realtime 和 CosyVoice 支持公网 URL 或 Base64 Data URI；MiniMax 仍使用公网 URL。以下示例使用示例音频的 URL，本地音频的编码和传参方式请参见 HTTP API。
  S0 L4854: ### 开始使用
  S0 L4856: 说明Qwen-Audio-TTS / Qwen-Audio-Realtime / Qwen-Audio-Live / CosyVoice 的复刻音色在创建时绑定到 target_model，不能跨模型使用。如需让多个模型使用同一段音频的声音，应为每个模型分别创建音色。
  S0 L4858: ##### Qwen-Audio-TTS / CosyVoice
  S0 L4860: 选择音色和韵律 (qwen-audio-4-tts)

### K62 §3
句子：状态是 `DEPLOYING` 说明还在审，变成 `OK` 才能用，`UNDEPLOYED` 是没过
出处：S0 L5819+L5823+L5826 · [1]
  S0 L5815: 音色创建后会经过审核流程。
  S0 L5817: | 状态 | 说明
  S0 L5819: | DEPLOYING
  S0 L5820: | 审核中/处理中。
  S0 L5822: | OK
  S0 L5823: | 审核通过，可正常使用。
  S0 L5825: | UNDEPLOYED
  S0 L5826: | 审核未通过，不可使用。
  S0 L5828: ### 错误信息
  S0 L5830: 如遇报错问题，请参见错误码进行排查。

### K63 §3
句子：`voice` 填甲，`speaker_timbre` 填甲，`speaker_prosody` 填乙，`speech_mode` 填 `similarity`，官方建议这么填
出处：S0 L4862 · [1]
  S0 L4858: ##### Qwen-Audio-TTS / CosyVoice
  S0 L4860: 选择音色和韵律 (qwen-audio-4-tts)
  S0 L4862: 创建两个复刻音色时，将 target_model 设为 qwen-audio-4-tts。要使用 A 的音色和 B 的韵律，建议将 voice 和 speaker_timbre 都设为 A 的 ID，将 speaker_prosody 设为 B 的 ID，并将 speech_mode 设为 similarity。即使指定了两个参考音色，voice 仍为必填参数。
  S0 L4864: Qwen-Audio-TTS 和 CosyVoice 使用相同的音色创建和基础合成流程。以下以 qwen-audio-3.1-tts-plus 为例。
  S0 L4866: - 创建音色：传入参考音频 URL（HTTP 方式还支持 Base64 Data URI，SDK 方式使用公网 URL），target_model 指定目标模型，prefix 为音色名称前缀。

### K64 §3
句子：默认念了 9.744 秒，`similarity` 念了 10.848 秒，混搭念了 10.056 秒 [5]
出处：S4 L416 · [5]
  S4 L412: speaker_timbre: Kyoko クローン / speaker_prosody: Eddy クローン / similarity / 10.056 秒 / 80 文字 / 応答 2,372 ms
  S4 L414: 12-clone-crossvoice.m4a を再生
  S4 L416: 同じ本文でも prosody（9.744 秒）、similarity（10.848 秒）、クロスボイス（10.056 秒）で長さが変わりました。target_model: qwen-audio-4-live で作った声も Live の session.update で再生できました（session.updated が voice ID をエコーし、回答音声が返った）。
  S4 L418: ###   単一話者の ASR 認識と対話音声の話者分離（13）
  S4 L420: まず単一話者の mp3（24000Hz、language_hints: ["ja"]）を 2 本、qwen-audio-4-asr に渡しました。1 本目の短い挨拶（8.208 秒、longanlingxin_v4 生成、埋め込みなし）は応答 1,155 ms・usage.duration 8（400〜8200 ms、22 語）で、元の文「こんにちは。今日は 2026 年 12 月 31 日、大晦日ですね。少しだけ話してみます。」と句読点含め完全一致しました。

### K65 §3
句子：念的长短确实变了；像不像本人，这次试验没评
出处：S4 L416 · [5]
  S4 L412: speaker_timbre: Kyoko クローン / speaker_prosody: Eddy クローン / similarity / 10.056 秒 / 80 文字 / 応答 2,372 ms
  S4 L414: 12-clone-crossvoice.m4a を再生
  S4 L416: 同じ本文でも prosody（9.744 秒）、similarity（10.848 秒）、クロスボイス（10.056 秒）で長さが変わりました。target_model: qwen-audio-4-live で作った声も Live の session.update で再生できました（session.updated が voice ID をエコーし、回答音声が返った）。
  S4 L418: ###   単一話者の ASR 認識と対話音声の話者分離（13）
  S4 L420: まず単一話者の mp3（24000Hz、language_hints: ["ja"]）を 2 本、qwen-audio-4-asr に渡しました。1 本目の短い挨拶（8.208 秒、longanlingxin_v4 生成、埋め込みなし）は応答 1,155 ms・usage.duration 8（400〜8200 ms、22 語）で、元の文「こんにちは。今日は 2026 年 12 月 31 日、大晦日ですね。少しだけ話してみます。」と句読点含め完全一致しました。

### K66 §3
句子：系统音色不能参加混搭，也开不了 `similarity`，那位开发者试过，都被退回 [5]
出处：S0 L1186+L1196+S4 L186 · [1][5]
  S0 L1182: - 自定义音色：填入音色复刻或音色设计返回的音色 ID。model 必须与创建音色时指定的目标模型一致。
  S0 L1184: speaker_timbrestring可选
  S0 L1186: 指定用于控制声音特征的复刻音色 ID，仅适用于 qwen-audio-4-tts。省略时沿用 voice 的音色特征。仅限复刻音色之间组合，不能与系统音色混用。
  S0 L1188: speaker_prosodystring可选
  S0 L1190: 指定用于控制说话风格、语调和节奏的复刻音色 ID，仅适用于 qwen-audio-4-tts。省略时沿用 voice 的韵律。仅限复刻音色之间组合，不能与系统音色混用。
  S0 L1192: speech_modestring可选
  S0 L1194: 韵律模式，仅适用于 qwen-audio-4-tts。
  S0 L1196: - prosody（默认）：韵律美化模式，提升合成语音的自然度和流畅度。系统音色仅支持此模式。
  S0 L1198: - similarity：相似度优先模式，尽量保留参考音频的说话风格、语调和节奏。仅适用于复刻音色。
  S0 L1200: 以下 input 片段使用 A 的音色和 B 的韵律。请将 voice_A 和 voice_B 替换为 qwen-audio-4-tts 的两个复刻音色 ID。
  S4 L182: |  seed 42 を 2 回 / seed 7  | 7.248 秒 / 7.104 秒 / 7.176 秒。同じ seed で再現しない
  S4 L184: |  duration 61 / 0  | 53.88 秒 / 7.176 秒。61 は冒頭 2 文のあとが重複・崩壊した音声になり、0 は無視された
  S4 L186: | システム音声に speech_mode: "similarity" / speaker_timbre: "Ethan_v4" を指定  | それぞれ HTTP 400。InvalidParameter "[cosyvoice:]Engine error [412]: Failed to fetch synthesized audio" と InvalidParameter "[cosyvoice:]Engine error [420]: Invalid pitch parameter" で、エラーコードは違いました
  S4 L188: duration の仕様上の上限は 60 秒（0 < d <= 60）ですが、duration: 61 はバリデーションを通って 53.88 秒の音声が返りました。範囲外の指定もエラーにはならず、品質も担保されません。pitch の 2.0 は仕様上の上限（0.5〜2.0）の端にあたり、これまた実用性は失われていました。
  S4 L190: 出力形式は mp3（既定）のほか wav / pcm / opus が使え、opus は bit_rate を指定できます。ただしコンテナの情報を実音長として信用できないケースがありました。

### K67 §3
句子：换一个模型，原来的声音也用不上，只能拿录音重新创建
出处：S0 L4856 · [1]
  S0 L4852: - 准备符合音频要求的音频文件。Qwen-Audio-TTS、Qwen-Audio-Realtime 和 CosyVoice 支持公网 URL 或 Base64 Data URI；MiniMax 仍使用公网 URL。以下示例使用示例音频的 URL，本地音频的编码和传参方式请参见 HTTP API。
  S0 L4854: ### 开始使用
  S0 L4856: 说明Qwen-Audio-TTS / Qwen-Audio-Realtime / Qwen-Audio-Live / CosyVoice 的复刻音色在创建时绑定到 target_model，不能跨模型使用。如需让多个模型使用同一段音频的声音，应为每个模型分别创建音色。
  S0 L4858: ##### Qwen-Audio-TTS / CosyVoice
  S0 L4860: 选择音色和韵律 (qwen-audio-4-tts)

### K68 §3
句子：文档里没有导出声音的办法
出处：实测：logs/facts_check.txt 3a、3b 行
  日志 facts_check.txt 3a：
    3a 复刻页里的「导出」「下载音色」：0 处
  日志 facts_check.txt 3b：
    3b 复刻 HTTP API 的动作：5 处
        5420 - create_voice：创建音色。
        5422 - list_voice：查询音色列表。
        5424 - query_voice：查询音色详情。
        5426 - update_voice：更新音色。
        5428 - delete_voice：删除音色。

### K69 §3
句子：能拿回来的只有当初那段录音的网址，所以录音要自己留好 [1]
出处：S0 L5713+L5715 · [1]
  S0 L5709: statusstring
  S0 L5711: 音色状态，取值参见"音色状态说明"。
  S0 L5713: resource_linkstring（查询详情时返回）
  S0 L5715: 音频文件的URL地址。
  S0 L5717: gmt_createstring（查询详情时返回）
  S0 L5719: 创建时间。

### K99 §5
句子：把 `word_timestamp_enabled` 打开，服务会随声音传回一张清单，写明每个字排第几、从第几毫秒念到第几毫秒
出处：S0 L1257+L1496+L1504 · [1]
  S0 L1253: word_timestamp_enabledboolean可选
  S0 L1255: 说明仅适用于流式输出。
  S0 L1257: 是否返回字级时间戳。设为 true 时，可从 output.sentence.words 读取每个字的起止时间。复刻音色支持此功能。使用系统音色时，请在音色列表中查看所选音色是否支持时间戳。
  S0 L1259: 默认值：false
  S0 L1261: seedinteger可选
  S0 L1492: 字。
  S0 L1494: begin_indexinteger
  S0 L1496: 字在句子中的开始位置，从 0 开始。
  S0 L1498: end_indexinteger
  S0 L1500: 字在句子中的结束位置，从 1 开始。
  S0 L1502: begin_timeinteger
  S0 L1504: 字对应音频的开始时间戳（毫秒）。
  S0 L1506: end_timeinteger
  S0 L1508: 字对应音频的结束时间戳（毫秒）。

### K100 §5
句子：它默认关着，而且只有边念边收的发法才给 [1]
出处：S0 L1255+L1259 · [1]
  S0 L1251: 使用 SSML 时，将 enable_ssml 设为 true。支持的模型、音色与标签见SSML。
  S0 L1253: word_timestamp_enabledboolean可选
  S0 L1255: 说明仅适用于流式输出。
  S0 L1257: 是否返回字级时间戳。设为 true 时，可从 output.sentence.words 读取每个字的起止时间。复刻音色支持此功能。使用系统音色时，请在音色列表中查看所选音色是否支持时间戳。
  S0 L1259: 默认值：false
  S0 L1261: seedinteger可选
  S0 L1263: 生成时使用的随机数种子，用于控制合成结果的随机性。在模型版本、文本、音色及其他参数均相同的前提下，使用相同的 seed 有助于获得相近的合成结果，但不保证结果完全一致。由于模型推理具有非确定性，合成音频的时长可能存在差异。 取值范围：[0, 65535]。

### K101 §5
句子：开口（毫秒）…160…240…800…960…1120…1280…1440…1600…1760…1920
出处：实测：logs/facts_check.txt 2a 行
  日志 facts_check.txt 2a：
    2a 服务端事件页 sentence-end 示例（S0 L3741 到 L3970）里的清单：
        字   你 好 ，欢 迎 使 用 语 音 合 成
        开口 160 240 800 960 1120 1280 1440 1600 1760 1920
        结束 240 560 960 1120 1280 1440 1600 1760 1920 2400

### K102 §5
句子：原文连标点 12 个字，清单只有 10 条：逗号并进了「欢」，句号没了
出处：实测：logs/facts_check.txt 2a 行
  日志 facts_check.txt 2a：
    2a 服务端事件页 sentence-end 示例（S0 L3741 到 L3970）里的清单：
        字   你 好 ，欢 迎 使 用 语 音 合 成
        开口 160 240 800 960 1120 1280 1440 1600 1760 1920
        结束 240 560 960 1120 1280 1440 1600 1760 1920 2400

### K103 §5
句子：第 7 条的开口是 1440 毫秒
出处：实测：logs/facts_check.txt 2a 行
  日志 facts_check.txt 2a：
    2a 服务端事件页 sentence-end 示例（S0 L3741 到 L3970）里的清单：
        字   你 好 ，欢 迎 使 用 语 音 合 成
        开口 160 240 800 960 1120 1280 1440 1600 1760 1920
        结束 240 560 960 1120 1280 1440 1600 1760 1920 2400

### K104 §5
句子：视频每秒放 30 张画面的话，就是第 43 张前后
出处：推断：1.44×30=43.2
  没有行号锚点

### K105 §5
句子：「语」在原文里排第 8，去取清单第 8 条，拿到的是「音」的 1600 毫秒，晚 160 毫秒，差 4.8 张画面（实测）
出处：实测：logs/experiments.1.txt E4 时间戳第 1 行
  日志 experiments.1.txt E4 时间戳 第 1 行：
    E4 时间戳  「语」是原文第 8 个字，真正开口在 1440 毫秒；照序号去取得到 1600 毫秒，晚 160 毫秒，30 帧的视频里差 4.8 帧

### K106 §5
句子：前面每多一个标点，就多错一条
出处：推断：标点在清单里没有自己的一条，见 logs/facts_check.txt 2a 行
  日志 facts_check.txt 2a：
    2a 服务端事件页 sentence-end 示例（S0 L3741 到 L3970）里的清单：
        字   你 好 ，欢 迎 使 用 语 音 合 成
        开口 160 240 800 960 1120 1280 1440 1600 1760 1920
        结束 240 560 960 1120 1280 1440 1600 1760 1920 2400

### K107 §5
句子：清单自带的位置号从 0 数起，标点不占号，一样不能直接拿去数原稿
出处：实测：logs/facts_check.txt 2d 行
  日志 facts_check.txt 2d：
    2d 同一份清单的位置号： 你=0-1 好=1-2 ，欢=2-3 迎=3-4 使=4-5 用=5-6 语=6-7 音=7-8 合=8-9 成=9-10 ；「语」在原文里是第 8 个，位置号从 0 数是 6

### K108 §5
句子：官方示例把改写后的念法一起传了回来，在 `normalized_text` 这一格，清单的字拼起来正好是它
出处：S0 L3801 · [1]
  S0 L3799: "type": "sentence-begin",
  S0 L3800: "original_text": "你好，欢迎使用语音合成。",
  S0 L3801: "normalized_text": "你好，欢迎使用语音合成"
  S0 L3802: }
  S0 L3803: }

### K109 §5
句子：照这样推断，305 在清单里会是「三百零五」四个字，要拿改写后的念法去对，别拿原稿
出处：推断：由上一行与第 0 号快照 L1436 的读法合起来说
  S0 L1432: 示例
  S0 L1434: - 输入：请把 305 份资料送到 305 号会议室。
  S0 L1436: - 读法：请把三百零五份资料送到三零五号会议室。
  S0 L1438: enable_markdown_filterboolean可选
  S0 L1440: 是否启用 Markdown 过滤。启用后，服务会在合成前将 Markdown 转换成适合朗读的文本。

### K110 §5
句子：带数字的例子，官方没给
出处：实测：logs/facts_check.txt 2c 行
  日志 facts_check.txt 2c：
    2c normalized_text 示例： 5 处；带阿拉伯数字的 0 处；不同的内容： ['你好，欢迎使用语音合成', '欢迎使用百炼语音合成。']

### K111 §5
句子：官方示例里的 44 个时刻全是 80 的倍数，看样子一格就是 80 毫秒，合 2.4 张画面
出处：实测：logs/facts_check.txt 2b 两行（8+36=44）；80×30÷1000=2.4
  日志 facts_check.txt 2b：
    2b 客户端事件：begin_time 与 end_time 共 8 个，80 的倍数 8 个
    2b 服务端事件：begin_time 与 end_time 共 36 个，80 的倍数 36 个
    2b 去重后的时刻： 12 个，80 的倍数 12 个： 160 240 560 800 960 1120 1280 1440 1600 1760 1920 2400

### K112 §5
句子：官方没写，也没说误差多大
出处：实测：logs/facts_check.txt 3e 行
  日志 facts_check.txt 3e：
    3e 每个字的时刻有没有写误差、精度：0 处

### K154 §1
句子：标了读音又要每个字的时刻，只能一次发全、边念边收（四测答案键要点）
出处：S0 L1255+L13595 · [1]
  S0 L1251: 使用 SSML 时，将 enable_ssml 设为 true。支持的模型、音色与标签见SSML。
  S0 L1253: word_timestamp_enabledboolean可选
  S0 L1255: 说明仅适用于流式输出。
  S0 L1257: 是否返回字级时间戳。设为 true 时，可从 output.sentence.words 读取每个字的起止时间。复刻音色支持此功能。使用系统音色时，请在音色列表中查看所选音色是否支持时间戳。
  S0 L1259: 默认值：false
  S0 L13591: Qwen-Audio-TTS、CosyVoice 通过 WebSocket 接入时，收到 task-started 后再按顺序发送文本片段。服务端自动对文本分句：完整语句立即合成，不完整语句暂存，直到语句完整或收到 finish-task 时再合成。
  S0 L13593: 分段输入时，过长的发送间隔会增加合成总时长；若上一段音频已经播完、下一段文本尚未到达，也会造成播放卡顿。单次文本长度、累计长度和发送间隔限制，请参见 Qwen-Audio-TTS 客户端事件或 CosyVoice 客户端事件。
  S0 L13595: 说明使用 SSML 时，需要一次提交完整的 SSML 文本，不支持分段输入。支持的模型、音色和接口请参见 SSML 与 LaTeX。
  S0 L13597: #### 任务完成与取消
  S0 L13599: 通过 WebSocket 原始协议调用 Qwen-Audio-TTS、CosyVoice 时，文本发送完毕后，发送 finish-task 通知服务端结束输入，并继续接收音频，直到收到 task-finished。不能省略结束通知，否则可能导致语音数据不完整。

### K70 §4
句子：稿子上不写，模型就替你猜；想定死，就得写出来
出处：推断：由第 0 号快照 L1428（大模型按上下文选读法）与 L8320（phoneme 精确控制发音）合起来说
  S0 L1424: enable_llm_tnboolean可选
  S0 L1426: 是否启用智能文本规范化。默认值为 true。
  S0 L1428: - true：使用大模型根据上下文判断数字、单位等的含义，选择合适的读法。开启后，首段音频（首包）的返回时间会延长。
  S0 L1430: - false：不使用大模型进行文本规范化。
  S0 L1432: 示例
  S0 L8317: ##### 标签关系
  S0 L8319: <sub> 标签内只能包含纯文本。
  S0 L8320: （空行）
  S0 L8321: #### <phoneme>：指定发音
  S0 L8323: 精确控制文本的发音方式。中文可通过拼音指定读音，英文可使用 CMU 音标。适用于多音字消歧和外语发音等场景。

### K71 §4
句子：语气…句子前写 `[sad]`、`[excited]`…到下一个语气标签为止；长句被自动切开时，只管切开后的那一段
出处：S0 L534+L538+L548 · [1]
  S0 L530: ##### 支持标签
  S0 L532: ##### 控制类标签
  S0 L534: 控制类标签设置后续文本的情感或风格，直到出现下一个控制类标签；长句被自动切分时，作用范围以切分后的文本为界。
  S0 L536: | 标签 | 说明
  S0 L538: | [sad] | 悲伤
  S0 L540: | [amazed] | 惊叹
  S0 L542: | [deep and loud shouting] | 深沉大声呐喊
  S0 L544: | [trembling] | 颤抖
  S0 L546: | [angry] | 愤怒
  S0 L548: | [excited] | 兴奋
  S0 L550: | [sarcastic] | 讽刺
  S0 L552: | [curious] | 好奇

### K72 §4
句子：语气标签 23 个；另有笑声、叹气等 7 个
出处：实测：logs/facts_check.txt 1c 行
  日志 facts_check.txt 1c：
    1c 控制类标签：23 个（S0 L532 起） [sad] [amazed] [deep and loud shouting] [trembling] [angry] [excited] [sarcastic] [curious] [like dracula] [bored] [tired] [scornful] [shouting] [asmr] [panicked] [mischievously] [empathetic] [whispers] [reluctantly] [crying] [serious] [very slowly] [very fast]
    1c 富语言类标签：7 个（S0 L584 起） [gasp] [sighing] [clears throat] [giggles] [laughing] [cough] [snorts]

### K73 §4
句子：只在当场响一下
出处：S0 L586 · [1]
  S0 L582: | [very fast] | 非常快速
  S0 L584: ##### 富语言类标签
  S0 L586: 富语言类标签在当前位置插入拟声效果，不改变前后文本的情感风格。
  S0 L588: | 标签 | 说明
  S0 L590: | [gasp] | 倒吸气

### K74 §4
句子：重音…`<strong>明天</strong>`…包住的词
出处：S0 L1170 · [1]
  S0 L1166: textstring必填
  S0 L1168: 待合成文本。可直接传入纯文本。传入 SSML 文本时，将 enable_ssml 设为 true。
  S0 L1170: 使用 qwen-audio-4-tts 时，在文本中用 <strong> 和 </strong> 包裹需要重读的词语。例如，我说的是<strong>明天</strong>下午三点。
  S0 L1172: 朗读中文数学公式时，可用一对 $ 将 LaTeX 公式嵌入文本，无需额外设置参数。例如，$\frac{2}{7}$ 读作“七分之二”。在 JSON 字符串中，反斜杠需写成 \\。分数和根式的写法见LaTeX 标签与符号。
  S0 L1174: voicestring必填

### K75 §4
句子：整体怎么念…另起一格 `instruction`，写一句话…最多 100 个字符…两种音色都能用
出处：S0 L416+L422 · [1]
  S0 L412: #### 指令控制
  S0 L414: 在请求的 input 中设置 instruction，用自然语言描述所需的情感、语气、角色和表达风格等。
  S0 L416: instruction 长度上限为 100 个字符，超出部分会被截断。计数时，汉字（包括简体、繁体汉字、日文汉字和韩文汉字）按 2 个字符计算，其他字符（包括标点符号、字母、数字、假名和谚文）按 1 个字符计算。
  S0 L418: 说明如需创建具有特定性别、年龄或音色特质的新音色，或参考声音描述的编写建议与示例，请参见音色设计。
  S0 L420: ##### Qwen-Audio-TTS
  S0 L422: qwen-audio-4-tts 的系统音色和复刻音色均支持 instruction。如需指定语种或方言，请使用 language_hints。
  S0 L424: qwen-audio-3.1-tts-plus、qwen-audio-3.1-tts-flash、qwen-audio-3.0-tts-plus、qwen-audio-3.0-tts-flash 的系统音色、复刻音色和设计音色均支持在合成请求中通过 instruction 设置自然语言指令。
  S0 L426: 使用这四个型号时，如果未设置 language_hints，建议在 instruction 中说明合成语种和所需效果。指令中的语种须与待合成文本的语种一致。例如，合成荷兰语文本时，可设置：

### K76 §4
句子：合 50 个汉字
出处：推断：第 0 号快照 L416 写明汉字按 2 个字符计，100÷2=50
  S0 L412: #### 指令控制
  S0 L414: 在请求的 input 中设置 instruction，用自然语言描述所需的情感、语气、角色和表达风格等。
  S0 L416: instruction 长度上限为 100 个字符，超出部分会被截断。计数时，汉字（包括简体、繁体汉字、日文汉字和韩文汉字）按 2 个字符计算，其他字符（包括标点符号、字母、数字、假名和谚文）按 1 个字符计算。
  S0 L418: 说明如需创建具有特定性别、年龄或音色特质的新音色，或参考声音描述的编写建议与示例，请参见音色设计。
  S0 L420: ##### Qwen-Audio-TTS

### K77 §4
句子：读音…包住的字…拼音和汉字一样多；英文改用 CMU 音标，一种拿字母写的读音
出处：S0 L8323+L8350 · [1]
  S0 L8319: <sub> 标签内只能包含纯文本。
  S0 L8321: #### <phoneme>：指定发音
  S0 L8323: 精确控制文本的发音方式。中文可通过拼音指定读音，英文可使用 CMU 音标。适用于多音字消歧和外语发音等场景。
  S0 L8325: <phoneme alphabet="string" ph="string">文本</phoneme>
  S0 L8327: ##### 属性
  S0 L8347: | 是
  S0 L8348: | 指定具体的拼音或音标。使用规则如下：
  S0 L8350: - 多个汉字的拼音之间用空格分隔，拼音个数必须与汉字数量一致。
  S0 L8352: - 每个拼音由发音部分和音调组成，其中音调为 1 到 5 的整数，5 表示轻声。
  S0 L8354: ##### 示例

### K78 §4
句子：停顿…1 到 10 的整秒，或 50 到 10000 毫秒；连着写，总共只留前 10 秒
出处：S0 L8271+L8273+L8275 · [1]
  S0 L8267: | 设置停顿时长，支持秒和毫秒两种单位（如 “2s” 或 “50ms”）。
  S0 L8269: - 取值范围：
  S0 L8271: - 以秒（s）为单位，取值范围为[1, 10]之间的整数
  S0 L8273: - 以毫秒（ms）为单位，取值范围为[50, 10000]之间的整数
  S0 L8275: 连续使用多个 <break> 标签时，总停顿时长为各标签时间的累加值。如果总时长超过 10 秒，则仅保留前 10 秒。
  S0 L8277: 不带属性的 <break> 默认停顿 1 秒。
  S0 L8279: ##### 示例

### K79 §4
句子：总时长…另起一格 `duration`…整次发的字…不超过 60 秒；建议是自然长度的 0.5 到 2 倍，超出可能走样、不准
出处：S0 L1211 · [1]
  S0 L1207: }
  S0 L1209: durationnumber可选
  S0 L1211: 整个任务的目标音频时长，仅适用于 qwen-audio-4-tts。单位为秒，支持小数。取值大于 0 且不超过 60。传入 0 等同于不指定时长。建议设为自然朗读时长的 0.5 到 2 倍，超出该范围可能导致内容失真或时长偏离目标。设置 rate 后，模型先按目标时长合成，再调整语速。
  S0 L1213: formatstring可选
  S0 L1215: 音频编码格式。可选 mp3、pcm、wav、opus。

### K80 §4
句子：读音和停顿要用 SSML，一种拿尖括号写标记的格式：整段字包在 `<speak>` 里，发的时候把 `enable_ssml` 这一格打开
出处：S0 L6400+L6436+L6420 · [1]
  S0 L6396: 使用 SSML 控制语速、音高、音量等声音特征，使用 LaTeX 朗读中文数学公式。本文介绍支持范围、调用示例及标签与符号参考。
  S0 L6398: ### 功能介绍
  S0 L6400: SSML 是基于 XML 的语音合成标记语言，可设置音色、语速、音高和音量等声音特征，控制停顿、指定发音与读法，并添加背景音乐和音效。CosyVoice 的 LaTeX 公式朗读功能可将文本中的数学公式转换为中文语音。
  S0 L6402: 这两项功能可用于有声读物、客服信息播报、多语种发音和在线教育。各功能的适用模型、音色及接口见下文；模型选型请参见语音合成。
  S0 L6404: #### 使用限制
  S0 L6416: - Python SDK（2.0.1 及以上版本）：支持非流式调用和单向流式调用
  S0 L6418: - WebSocket API：需将参数 enable_ssml 设置为 true，且只允许发送一次 continue-task 事件
  S0 L6420: - HTTP API：需将参数 enable_ssml 设置为 true
  S0 L6422: ##### LaTeX
  S0 L6424: - 支持模型： cosyvoice-v3.5-plus、cosyvoice-v3.5-flash、cosyvoice-v3-plus、cosyvoice-v3-flash、cosyvoice-v2
  S0 L6432: ##### SSML
  S0 L6434: 使用 SSML 时，请遵循以下规则：
  S0 L6436: - 所有文本必须放在 <speak></speak> 中。支持多个 <speak> 标签并列，不支持嵌套。
  S0 L6438: - 标签内的 XML 特殊字符需要转义：" → &quot;、' → &apos;、& → &amp;、< → &lt;、> → &gt;。
  S0 L6440: ##### 快速开始

### K81 §4
句子：末尾的数字是声调，5 是轻声
出处：S0 L8352 · [1]
  S0 L8348: | 指定具体的拼音或音标。使用规则如下：
  S0 L8350: - 多个汉字的拼音之间用空格分隔，拼音个数必须与汉字数量一致。
  S0 L8352: - 每个拼音由发音部分和音调组成，其中音调为 1 到 5 的整数，5 表示轻声。
  S0 L8354: ##### 示例
  S0 L8356: ph

### K82 §4
句子：官方要求「拼音个数必须与汉字数量一致」
出处：S0 L8350 · [1]
  S0 L8347: | 是
  S0 L8348: | 指定具体的拼音或音标。使用规则如下：
  S0 L8350: - 多个汉字的拼音之间用空格分隔，拼音个数必须与汉字数量一致。
  S0 L8352: - 每个拼音由发音部分和音调组成，其中音调为 1 到 5 的整数，5 表示轻声。
  S0 L8354: ##### 示例

### K83 §4
句子：因为按秒写只收整数
出处：S0 L8271 · [1]
  S0 L8267: | 设置停顿时长，支持秒和毫秒两种单位（如 “2s” 或 “50ms”）。
  S0 L8269: - 取值范围：
  S0 L8271: - 以秒（s）为单位，取值范围为[1, 10]之间的整数
  S0 L8273: - 以毫秒（ms）为单位，取值范围为[50, 10000]之间的整数
  S0 L8275: 连续使用多个 <break> 标签时，总停顿时长为各标签时间的累加值。如果总时长超过 10 秒，则仅保留前 10 秒。

### K84 §4
句子：1.5 秒得换成毫秒
出处：实测：logs/selftest.1.txt 「1.5 秒要写成 1500 毫秒」行
  日志 selftest.1.txt 「1.5 秒要写成 1500 毫秒」：
    通过  停顿：1.5 秒要写成 1500 毫秒

### K85 §4
句子：稿子里有 `&`、`<` 这类符号，先换成 `&amp;`、`&lt;`，不然会被当成标记
出处：S0 L6438 · [1]
  S0 L6434: 使用 SSML 时，请遵循以下规则：
  S0 L6436: - 所有文本必须放在 <speak></speak> 中。支持多个 <speak> 标签并列，不支持嵌套。
  S0 L6438: - 标签内的 XML 特殊字符需要转义：" → &quot;、' → &apos;、& → &amp;、< → &lt;、> → &gt;。
  S0 L6440: ##### 快速开始
  S0 L6442: 以下示例展示如何使用 SSML 控制语速进行语音合成。运行前，请完成以下准备工作：

### K86 §4
句子：用了 SSML 就不能分段发
出处：S0 L13595 · [1]
  S0 L13591: Qwen-Audio-TTS、CosyVoice 通过 WebSocket 接入时，收到 task-started 后再按顺序发送文本片段。服务端自动对文本分句：完整语句立即合成，不完整语句暂存，直到语句完整或收到 finish-task 时再合成。
  S0 L13593: 分段输入时，过长的发送间隔会增加合成总时长；若上一段音频已经播完、下一段文本尚未到达，也会造成播放卡顿。单次文本长度、累计长度和发送间隔限制，请参见 Qwen-Audio-TTS 客户端事件或 CosyVoice 客户端事件。
  S0 L13595: 说明使用 SSML 时，需要一次提交完整的 SSML 文本，不支持分段输入。支持的模型、音色和接口请参见 SSML 与 LaTeX。
  S0 L13597: #### 任务完成与取消
  S0 L13599: 通过 WebSocket 原始协议调用 Qwen-Audio-TTS、CosyVoice 时，文本发送完毕后，发送 finish-task 通知服务端结束输入，并继续接收音频，直到收到 task-finished。不能省略结束通知，否则可能导致语音数据不完整。

### K87 §4
句子：标记不收钱
出处：S0 L20558 · [1]
  S0 L20554: - 一个汉字（包括简体汉字、繁体汉字、日文汉字和韩文汉字）计为 2 个字符。
  S0 L20556: - 其他字符（如一个英文字母、一个数字、一个标点符号、一个空格、一个日文假名、一个韩文字母）计为 1 个字符。
  S0 L20558: - 使用 SSML 时，SSML 标签本身不计入字符数，仅统计待合成的文本内容。
  S0 L20560: 示例：“你好”为 4 个字符（2+2）；“中A文123”为 8 个字符（2+1+2+1+1+1）；“中文。”为 5 个字符（2+2+1）；“中 文。”为 6 个字符（2+1+2+1）。
  S0 L20562: #### Qwen-Audio-TTS

### K88 §4
句子：这句按 10 个汉字、2 个标点算，22 个字符
出处：实测：logs/experiments.1.txt 「上面这句计 22 个字符」行（10×2+2=22）
  日志 experiments.1.txt 「上面这句计 22 个字符」：
    走查  上面这句计 22 个字符

### K89 §4
句子：少写一个拼音会怎样？格式照样合法，自己的电脑看不出错（实测）
出处：实测：logs/experiments.1.txt E3 注音第 2 行
  日志 experiments.1.txt E3 注音 第 2 行：
    E3 注音  少写一个拼音：发出前拦下：典当行：3 个字，2 个拼音；不检查的话，格式照样合法，本地看不出错

### K90 §4
句子：发过去之后怎么处理，文档没写
出处：实测：logs/facts_check.txt 3d 行
  日志 facts_check.txt 3d：
    3d 拼音个数对不上会怎样：1 处
        SSML 8350 - 多个汉字的拼音之间用空格分隔，拼音个数必须与汉字数量一致。

### K91 §4
句子：一句 62 个字的话，开头写了 `[sad]`，小程序按每段不超过 30 个字切成三段，只有 29.0% 的字还带着悲伤；每段开头都补一遍，就是 100%（实测）
出处：实测：logs/experiments.1.txt E2 标签行
  日志 experiments.1.txt E2 标签：
    E2 标签  62 个字的长句切成 3 段（每段不超过 30 字，自定），头一段 18 个字，带着 [sad] 念的占 29.0%；每段都补一遍标签占 100.0%

### K92 §4
句子：30 是我定的，官方没说多长会被切开
出处：实测：logs/facts_check.txt 3c 行
  日志 facts_check.txt 3c：
    3c 长句自动切分处有没有给长度：3 处
        非实时 534 控制类标签设置后续文本的情感或风格，直到出现下一个控制类标签；长句被自动切分时，作用范围以切分后的文本为界。
        实时 971 控制类标签设置后续文本的情感或风格，直到出现下一个控制类标签；长句被自动切分时，作用范围以切分后的文本为界。
        最佳实践 13591 Qwen-Audio-TTS、CosyVoice 通过 WebSocket 接入时，收到 task-started 后再按顺序发送文本片段。服务端自动对文本分句：完整语句立即合成，不完整语句暂存，直到语句完整或收到 finish-task 时再合成。

### K93 §4
句子：那位开发者填 5 秒，出来 5.232 秒；填 15 秒，出来 15.240 秒
出处：S4 L365+L371 · [5]
  S4 L361: 06-duration-natural.m4a を再生
  S4 L363: ####   07. 5 秒指定
  S4 L365: duration: 5（自然長比 0.51 倍） / 5.232 秒 / 75 文字 / 応答 1,112 ms
  S4 L367: 07-duration-5s.m4a を再生
  S4 L369: ####   08. 15 秒指定
  S4 L371: duration: 15（自然長比 1.54 倍） / 15.240 秒 / 75 文字 / 応答 2,974 ms
  S4 L373: 08-duration-15s.m4a を再生
  S4 L375: | サンプル  | 指定  | 実測長  | 差  | 自然長比  | 応答時間（参考値）

### K94 §4
句子：自然念 7.176 秒的一段话，硬填 61 秒，没有报错，出来 53.88 秒，念到后面重复、乱掉 [5]
出处：S4 L184+L188 · [5]
  S4 L180: |  volume 0 / 50 / 100  | 7.344 / 7.176 / 6.936 秒。0 は完全に無音で、ASR が HTTP 400 CLIENT_ERROR ASR_RESPONSE_HAVE_NO_WORDS を返した
  S4 L182: |  seed 42 を 2 回 / seed 7  | 7.248 秒 / 7.104 秒 / 7.176 秒。同じ seed で再現しない
  S4 L184: |  duration 61 / 0  | 53.88 秒 / 7.176 秒。61 は冒頭 2 文のあとが重複・崩壊した音声になり、0 は無視された
  S4 L186: | システム音声に speech_mode: "similarity" / speaker_timbre: "Ethan_v4" を指定  | それぞれ HTTP 400。InvalidParameter "[cosyvoice:]Engine error [412]: Failed to fetch synthesized audio" と InvalidParameter "[cosyvoice:]Engine error [420]: Invalid pitch parameter" で、エラーコードは違いました
  S4 L188: duration の仕様上の上限は 60 秒（0 < d <= 60）ですが、duration: 61 はバリデーションを通って 53.88 秒の音声が返りました。範囲外の指定もエラーにはならず、品質も担保されません。pitch の 2.0 は仕様上の上限（0.5〜2.0）の端にあたり、これまた実用性は失われていました。
  S4 L190: 出力形式は mp3（既定）のほか wav / pcm / opus が使え、opus は bit_rate を指定できます。ただしコンテナの情報を実音長として信用できないケースがありました。
  S4 L192: -  format: "wav" の出力は RIFF サイズ欄が 0x7fffffbf（約 2GB）という実ファイルサイズではない値になります。Python の wave モジュールはこれを信じて 67,108 秒（約 18.6 時間）と報告しました。afinfo と ffprobe は実データから 6.96 秒を正しく推定しています。

### K95 §4
句子：同时填了语速 `rate` 的话，先按总时长念好，再调快慢 [1]
出处：S0 L503 · [1]
  S0 L499: Qwen3-TTS 使用支持目标方言的系统音色，参见 Qwen3-TTS 音色列表。
  S0 L501: #### 控制时长和重音
  S0 L503: 用 qwen-audio-4-tts 配音时，duration 指定整个任务的目标时长（秒）。如果同时设置 rate，模型会在调整时长后再调整语速。
  S0 L505: 在 input 中设置合成参数，将需要重读的词语放在 <strong> 和 </strong> 之间。
  S0 L507: {

### K96 §4
句子：同一位开发者给一段日文加了 `<strong>`，念法没变，收费倒从 53 个字符涨到 70 个
出处：S4 L174 · [5]
  S4 L170: |  <phoneme alphabet="py" ph="tu2 shu1 guan3">図書館</phoneme>（1 文目のみ・換算 23 文字）  | 3.096 秒。ASR は「朝の東主館は…」で、日本語として壊れた発音になった
  S4 L172: |  <speak> で囲まない素文に enable_ssml: true だけ付けた場合  | 7.104 秒・換算 53 文字。SSML を有効にしてもタグが無ければ通常の読み上げで、エラーにもならなかった
  S4 L174: | 素のテキストに <strong>（enable_ssml 無し）  | 7.584 秒。発話は変わらず、課金だけ 53→70 文字
  S4 L176: |  rate 0.5 / 2.0  | 13.968 秒 / 3.624 秒（無指定 7.176 秒）。2 倍速でも ASR は全文正しく聞き取れた
  S4 L178: |  pitch 0.5 / 2.0  | 29.184 秒 / 1.848 秒。2.0 は無音に近い短さになり、ASR は別人の文を出力

### K97 §4
句子：多出的 17 个正是标签本身 [5]
出处：推断：70−53=17，<strong> 是 8 个字符，</strong> 是 9 个 · [5]
  没有行号锚点

### K98 §4
句子：没开 SSML 时标签也当字收钱
出处：S4 L130 · [5]
  S4 L126: | hotword（日本語 2 文）  | 61  | 19  | 80  | 80
  S4 L128: 6 テキストすべて完全一致しました。100 文字（漢字 27 文字）の日本語ナレーションは 127 文字換算で 1 本 $0.00254、無料枠 10,000 文字で約 78 本分です。漢字が多い日本語は実文字数より 2〜3 割多くカウントされます。
  S4 L130: ただし「タグは数えない」は、SSML として受理された場合の話です。同じ 42 文字の日本語テキスト（漢字 11 文字＝換算 53 文字）に、enable_ssml を付けず <strong>まだ静かに</strong> を埋め込むと usage.characters は 70 になり、タグの文字分がそのまま課金に乗りました。同じ本文で enable_ssml: true を付けて <speak> + <break> にした場合は 53 のままだったため、SSML として解釈されたタグは消え、インライン HTML 風のタグは素の文字として数えられると言えます。タグを課金に含めるかどうかで想定コストが変わります。
  S4 L132: 今回の呼び出し全体の実費（シンガポール単価）は、TTS 61 コール・3,196 文字（$0.0639）、ASR 98 コール・1,911 秒（$0.0573）、ストリーミング ASR 19 コール・183 秒（$0.0092）、Live 15 セッション・396.6 秒（アクティブ 380.8 秒＋スタンバイ 15.8 秒で $0.2527）で、合計 約 $0.38 です。Live のうち session.closed の usage を受け取れたのは 11 セッション（$0.1948）で、残る 4 セッションは session.usage.updated の最後の値から見積もりました（usage を返さずに切れた 1 セッションがアクティブ 75.1 秒・スタンバイ 9.9 秒で $0.0520、設定エラーで中断した 3 セッションが各 3 秒で $0.0059）。失敗した 31 コール（ASR 26・TTS 3・ストリーミ…（后面还有 177 字）
  S4 L134: ##   API での呼び出し方

### K113 §6.1
句子：同一句话放两段声音，不说是谁家的，让人挑，再把许多次挑选折成一个分数
出处：S3 L1908+L1843 · [4]
  S3 L1839: We use the following metrics to track quality, performance and price for Text to Speech models.
  S3 L1841: Quality Elo
  S3 L1843: Relative Elo scores of the models are determined by responses from users in the Artificial Analysis Speech Arena. Rankings are computed from pairwise votes using a Bradley-Terry model fit by maximum likelihood. Ratings are anchored by fixing one model per arena at 1000, with other scores reported relative to it on the standard Elo scale. See How the Arena Works below for more detail on how comparisons are presented and voted on.
  S3 L1845: Matchup sampling favours models that need comparisons, such as recent entrants and models that do not yet have a rating, so new models accumulate comparisons quickly. A cap limits the share of a model's comparisons that any single opponent can receive, and at estimation time battles from frequently repeated pairings are down-weighted, so no single matchup dominates a model's rating. In our experiments, rankings on bo…（后面还有 112 字）
  S3 L1847: Each board is fit independently: the overall rating uses all eligible votes, while category, accent and language boards are separate fits on their own subsets rather than aggregations of the overall result. All eligible votes in a board's history count equally, with no time weighting or recency decay. Ratings are recomputed multiple times daily from the full vote history and reviewed before publication. We display 95…（后面还有 145 字）
  S3 L1904: The Time to First Audio Variance chart boxes the P25–P75 range around the median, with whiskers to P10 and P90, capturing variation across requests, prompt lengths, and voices.
  S3 L1906: How the Arena Works
  S3 L1908: Each comparison presents two audio clips generated from the same text prompt. In the Provider Voice Arena both clips use voices from the same gender and accent category; in the Controlled Voice Arena both use the same cloned reference voice. Model names are hidden until after voting, presentation order is randomized, and listeners must play a minimum portion of each clip before voting is enabled. Votes are a binary choice with no tie option. Prompts span four categories (Customer Service, Entertainment, Knowledge Sharing, and Assistants), including challenge material such as alphanumeric strings and numeric sequences, and the prompt set is refreshed over time.
  S3 L1910: Audio samples are generated once per model and standardized before entering the arena, so votes for a model are cast on a consistent set of samples that can be checked and normalized before going live. Clips are converted to a consistent playback format and loudness-normalized to a common target, so that differences in volume or encoding between providers do not influence votes.
  S3 L1912: Controlled Voice Arena

### K114 §6.1
句子：分数后面的 ± 是误差范围，两家的范围叠在一起，就还分不出高下 [4]
出处：S3 L1847 · [4]
  S3 L1843: Relative Elo scores of the models are determined by responses from users in the Artificial Analysis Speech Arena. Rankings are computed from pairwise votes using a Bradley-Terry model fit by maximum likelihood. Ratings are anchored by fixing one model per arena at 1000, with other scores reported relative to it on the standard Elo scale. See How the Arena Works below for more detail on how comparisons are presented a…（后面还有 12 字）
  S3 L1845: Matchup sampling favours models that need comparisons, such as recent entrants and models that do not yet have a rating, so new models accumulate comparisons quickly. A cap limits the share of a model's comparisons that any single opponent can receive, and at estimation time battles from frequently repeated pairings are down-weighted, so no single matchup dominates a model's rating. In our experiments, rankings on bo…（后面还有 112 字）
  S3 L1847: Each board is fit independently: the overall rating uses all eligible votes, while category, accent and language boards are separate fits on their own subsets rather than aggregations of the overall result. All eligible votes in a board's history count equally, with no time weighting or recency decay. Ratings are recomputed multiple times daily from the full vote history and reviewed before publication. We display 95% confidence intervals and rank ranges, and models are ordered by unrounded Elo. Some models may not be shown due to not yet having enough votes.
  S3 L1849: Pronunciation Robustness
  S3 L1851: The Pronunciation Robustness benchmark measures whether Text to Speech models pronounce challenging text correctly. It complements Arena preference results by scoring every model on pronunciation of a fixed set of challenge sentences, judged by human reviewers for accepted readings.

### K115 §6.1
句子：学指定的声音念英文…第 1，1274±19…第 2 是 MOSS-TTS-2.0-Pro-Preview，1245±17
出处：S3 L16+L43+L50 · [4]
  S3 L13: Compare Providers
  S3 L14: Controlled Voice Arena LeaderboardArtificial Analysis
  S3 L16: Compare Text to Speech (TTS) models using the same 8 cloned voices (4 US, 4 UK).
  S3 L18: Language:
  S3 L19: English (US & UK)
  S3 L40: 1	1
  S3 L41: Qwen-Audio-4-TTS
  S3 L43: 1274
  S3 L44: ±19
  S3 L45: 95% interval 1255 to 1293
  S3 L47: 2	2-3
  S3 L48: MOSS-TTS-2.0-Pro-Preview
  S3 L50: 1245
  S3 L51: ±17
  S3 L52: 95% interval 1228 to 1262

### K116 §6.1
句子：学指定的声音念中文…第 3，1373±26…Seed TTS 3.0 是 1413±26，MOSS-TTS-2.0-Pro-Preview 是 1394±26
出处：S3 L553+L560+L567 · [4]
  S3 L550: 1	1-2
  S3 L551: Seed TTS 3.0
  S3 L553: 1413
  S3 L554: ±26
  S3 L555: 95% interval 1387 to 1439
  S3 L557: 2	1-3
  S3 L558: MOSS-TTS-2.0-Pro-Preview
  S3 L560: 1394
  S3 L561: ±26
  S3 L562: 95% interval 1368 to 1420
  S3 L564: 3	2-3
  S3 L565: Qwen-Audio-4-TTS
  S3 L567: 1373
  S3 L568: ±26
  S3 L569: 95% interval 1347 to 1399

### K117 §6.1
句子：用自家的声音念英文…第 1，1370±18…第 2 是自家上一代 3.1-Plus，1366±17
出处：S3 L872+L901+L908 · [4]
  S3 L869: Compare Providers
  S3 L870: Provider Voice Arena LeaderboardArtificial Analysis
  S3 L872: Compare Text to Speech (TTS) models using each provider's own native voices.
  S3 L874: Accent:
  S3 L875: All
  S3 L898: 1	1-2
  S3 L899: Qwen-Audio-4-TTS
  S3 L901: 1370
  S3 L902: ±18
  S3 L903: 95% interval 1352 to 1388
  S3 L905: 2	1-2
  S3 L906: Qwen-Audio-3.1-TTS-Plus
  S3 L908: 1366
  S3 L909: ±17
  S3 L910: 95% interval 1349 to 1383

### K118 §6.1
句子：各语种像不像、错不错…92 个语言项最像，59 个错得最少…Seed-TTS-3.0、ElevenLabs V4、Gemini 3.8 Flash TTS、MOSS-TTS 2.0 Pro Preview
出处：S1 L227 · [2]
  S1 L224: 多语种合成，
  S1 L226: 兼顾发音准确性与音色复刻相似度
  S1 L227: 综合 CV3-Eval 及多语种扩展集的评测结果，Qwen-Audio-4-TTS 在 92 个语言项上音色相似度领先，59 个语言项上发音错误率低于其他模型。对比模型包括 Seed-TTS-3.0、ElevenLabs V4、Gemini 3.8 Flash TTS 和 MOSS-TTS 2.0 Pro Preview。Qwen-Audio-4-TTS 与 Seed-TTS-3.0 均开启相似度增强；Gemini 使用预置音色 Kore，仅参与错误率排名。图中选取了 15 个代表语言项，每项的错误率和音色相似度均有至少三个模型参与排名。
  S1 L229: 从指令遵循到自然表达，
  S1 L231: DRAMA-EVAL 多项指标领先

### K119 §6.1
句子：影视对白 DRAMA-Eval…6 项主观分，中文 4 项第 1，英文全第 1
出处：S1 L235 · [2]
  S1 L231: DRAMA-EVAL 多项指标领先
  S1 L233: 在影视级多角色语音演绎评测 DRAMA-Eval 中，Qwen-Audio-4-TTS 的中文字错误率和英文词错误率均为参评模型最低。
  S1 L235: 主观评测涵盖指令遵循、韵律流畅度、表现力等6 项指标。按下方两张雷达图所列模型比较，Qwen-Audio-4-TTS 中文 4 项第一，英文 6 项全部第一。
  S1 L237: 评测包含 2 项客观指标和 6 项主观指标，主观指标由大语言模型评判合成语音与真人原声对比的胜率。其余四款模型的成绩来自 DRAMA-Eval 官方榜单中的TTS模型。
  S1 L239: 中文（537 场）

### K120 §6.1
句子：中文错字率 2.16%
出处：S2 L36 · [3]
  S2 L32: 图说：Qwen-Audio-4-TTS登顶 Artificial Analysis 全球语音合成榜第一
  S2 L34: Qwen-Audio-4-Live 是新一代原生全双工实时语音模型，可实现人与AI更自然的“边听边说、边聊边办”。模型能够结合对话上下文、语气和停顿，自主判断何时倾听、接话或主动介入，在显著降低交互时延的同时，进一步提升复杂问题理解、逻辑推理及多轮交互能力，可为智能座舱、办公Agent等场景带来更接近真人的对话体验。在涵盖自然接话与停顿处理等三大真实场景的 FDB 全双工评测中，Qwen-Audio-4-Live超越 GPT-Live-1.2、SeedDuplex，在六项指标中夺得五项第一。同时，依托前后台协同架构，新模型能够在保持实时交流的同时执行复杂任务，支持用户随时通过语音补充、修改或取消任务，真正实现“言出码随”，让语音编程（Voice Coding）更自然、更可控、更实用。
  S2 L36: Qwen-Audio-4-TTS 是语音合成和音色复刻新模型，可生成138 种语言、24种方言，并新增 7种中英文口音。在影视级多角色语音演绎评测 DRAMA-Eval 中，Qwen-Audio-4-TTS 在中文评测中的字错误率（CER）为2.16%，英文的词错误率（WER）为3.69%，均为参评模型最低。新模型创新设计了韵律美化和相似度增强两种复刻生成模式，实现了声音特征和说话风格的独立控制，可满足用户对声音自然度、还原度的不同需求。同时，新模型可控制语音生成时长，甚至能实现情绪、重音的精准控制。根据一段原音，新模型不但能生成出相似度很高的声音，还可“创作”从兴奋转到伤心的情绪，停顿、重音的节奏都“浑然天成”，适用于影视配音、短视频制作、有声书、具身智能等领域。
  S2 L38: Qwen-Audio-4-ASR 是专注于语音识别及实时分角色转写的新模型，可识别语种扩展至153种，在多人会谈场景中，模型还可原生实现分角色的实时精准转译。在16个重点语种的语音识别准确率上，Qwen-Audio-4-ASR的平均错误率（ER）较上代模型大降42.2%，识别更精准。此外，新模型创新引入视觉上下文，让模型在会“听”的同时也会“看”，从而更好地将语音准确翻译成文字：比如在专业会议中，模型可结合共享屏幕中的PPT、文档等视觉界面，辅助识别出凭语音难以判断的专业术语、英文缩写和产品型号等内容。同时，新模型具备出色的润色能力，可直接将语音转译成更有条理的书面语句，“出口即成章”，该能力已在千问办公、钉钉等企业级应用规模上线。
  S2 L40: 值得一提的是，Qwen-Audio-4部分后训练在阿里自研的平头哥真武AI芯片上完成。基于真武 810芯片，Qwen-Audio团队完成了语言模型与声学模型的联合训练任务，单卡每小时可处理465万token和60小时语音，训练过程稳定，初步实现了向国产算力平台的迁移。

### K121 §6.1
句子：另外四款模型，分数取自这项评测的榜单
出处：S1 L237 · [2]
  S1 L233: 在影视级多角色语音演绎评测 DRAMA-Eval 中，Qwen-Audio-4-TTS 的中文字错误率和英文词错误率均为参评模型最低。
  S1 L235: 主观评测涵盖指令遵循、韵律流畅度、表现力等6 项指标。按下方两张雷达图所列模型比较，Qwen-Audio-4-TTS 中文 4 项第一，英文 6 项全部第一。
  S1 L237: 评测包含 2 项客观指标和 6 项主观指标，主观指标由大语言模型评判合成语音与真人原声对比的胜率。其余四款模型的成绩来自 DRAMA-Eval 官方榜单中的TTS模型。
  S1 L239: 中文（537 场）
  S1 L241: 英文（501 场）

### K122 §6.1
句子：按英文的两张榜说得过去，只是用自家声音那张和上一代几乎打平
出处：S3 L901+L908 · [4]
  S3 L898: 1	1-2
  S3 L899: Qwen-Audio-4-TTS
  S3 L901: 1370
  S3 L902: ±18
  S3 L903: 95% interval 1352 to 1388
  S3 L905: 2	1-2
  S3 L906: Qwen-Audio-3.1-TTS-Plus
  S3 L908: 1366
  S3 L909: ±17
  S3 L910: 95% interval 1349 to 1383

### K123 §6.1
句子：中文榜只用了一男一女两个声音 [4]
出处：S3 L1918 · [4]
  S3 L1914: The Controlled Voice Arena uses voice cloning to standardize the voices used to evaluate each Text to Speech model. By comparing models using the same reference voices, it separates listener preference for a particular voice from broader aspects of model quality, such as speech naturalness, audio quality, pronunciation, pacing, and prosody. This enables a more like-for-like comparison of the underlying Text to Speech…（后面还有 8 字）
  S3 L1916: For the Controlled Voice Arena, the English reference set consists of 8 professionally recorded voices: 2 US female, 2 US male, 2 UK female, and 2 UK male. Where a model accepts the full reference recording, including models that crop it natively, we provide the full recording. Where a model limits the length of reference audio, we instead provide a shorter version, typically 5 to 10 or 10 to 15 seconds, cut at a nat…（后面还有 11 字）
  S3 L1918: Beyond English, the Controlled Voice Arena also evaluates models in Spanish, French, German, Portuguese, Japanese, Hindi, Mandarin Chinese, Arabic, and Vietnamese. For each non-English language, the reference set includes one professionally recorded male voice and one professionally recorded female voice, both recorded by native speakers. Voice cloning is also used to standardize voices within each language, while preference votes are collected from raters screened to ensure the evaluated language is their first language. Each model is evaluated only in the languages it supports, and a language-specific leaderboard is published once models have accumulated enough comparisons to produce stable Elo ratings.
  S3 L1920: The Controlled Voice Arena complements our Provider Voice Arena, where each model is evaluated using a representative set of its own publicly available voices.
  S3 L1922: Select a controlled voice below to listen to its reference recording.

### K124 §6.1
句子：影视那项的主观分，是大语言模型当评委，拿合成的声音跟真人原声比出来的 [2]
出处：S1 L237 · [2]
  S1 L233: 在影视级多角色语音演绎评测 DRAMA-Eval 中，Qwen-Audio-4-TTS 的中文字错误率和英文词错误率均为参评模型最低。
  S1 L235: 主观评测涵盖指令遵循、韵律流畅度、表现力等6 项指标。按下方两张雷达图所列模型比较，Qwen-Audio-4-TTS 中文 4 项第一，英文 6 项全部第一。
  S1 L237: 评测包含 2 项客观指标和 6 项主观指标，主观指标由大语言模型评判合成语音与真人原声对比的胜率。其余四款模型的成绩来自 DRAMA-Eval 官方榜单中的TTS模型。
  S1 L239: 中文（537 场）
  S1 L241: 英文（501 场）

### K125 §6.1
句子：五组成绩里都没有 IndexTTS
出处：实测：logs/facts_check.txt 3j 三行
  日志 facts_check.txt 3j：
    3j S1 里的 IndexTTS： 0 处
    3j S1-fig 里的 IndexTTS： 0 处
    3j S2 里的 IndexTTS： 0 处
    3j S3 里的 IndexTTS： 0 处

### K126 §6.2
句子：305 能猜对，是因为「份」和「号」就在旁边；典当行这种多音字猜得对不对，要听完才知道
出处：推断：由第 0 号快照 L1428、L1434、L1436 得出
  S0 L1424: enable_llm_tnboolean可选
  S0 L1426: 是否启用智能文本规范化。默认值为 true。
  S0 L1428: - true：使用大模型根据上下文判断数字、单位等的含义，选择合适的读法。开启后，首段音频（首包）的返回时间会延长。
  S0 L1430: - false：不使用大模型进行文本规范化。
  S0 L1432: 示例
  S0 L1434: - 输入：请把 305 份资料送到 305 号会议室。
  S0 L1436: - 读法：请把三百零五份资料送到三零五号会议室。
  S0 L1438: enable_markdown_filterboolean可选
  S0 L1440: 是否启用 Markdown 过滤。启用后，服务会在合成前将 Markdown 转换成适合朗读的文本。

### K127 §6.2
句子：少一个拼音、漏一个语气标签，格式都合法，机器不会提醒你
出处：推断：少拼音见 logs/experiments.1.txt E3 行；标签是可选写法，不写不算错
  日志 experiments.1.txt E3：
    E3 注音  <speak>去<phoneme alphabet="py" ph="dian3 dang4 hang2">典当行</phoneme></speak>
    E3 注音  少写一个拼音：发出前拦下：典当行：3 个字，2 个拼音；不检查的话，格式照样合法，本地看不出错
    E3 注音  没标声调：发出前拦下：行：拼音要带 1 到 5 的声调；不检查的话，格式照样合法，本地看不出错
    E3 转义  「Q&A 里说 3<5」转义后能解析，不转义不能解析

### K128 §6.2
句子：用量是累计的，清单里标点会并掉，照着个数取，两处都会错
出处：指针：同 §2「用量是累计着报的」行与 §5「逗号并进了」行
  没有行号锚点

### K129 §6.3
句子：除了每分钟 180 次，同时处理的默认不超过 100 个 [1]
出处：S0 L28907 · [1]
  S0 L28903: ##### 华北2（北京）
  S0 L28905: | 模型名称 | 每分钟调用次数（RPM） | 默认并发数
  S0 L28907: | qwen-audio-4-tts | 180 | 100
  S0 L28909: | qwen-audio-3.1-tts-plus | 180 | 30
  S0 L28911: | qwen-audio-3.1-tts-flash | 180 | 100

### K130 §6.3
句子：小程序模拟 400 行、10 路一起发，被拒了立刻重发，124.0 秒发完，多发了 8,400 次被拒的；按每分钟 180 次匀着发，134.3 秒，一次没被拒（实测）
出处：实测：logs/experiments.1.txt E5 限流两行
  日志 experiments.1.txt E5 限流：
    E5 限流  400 行、10 路同时发，被拒就立刻重发：发出 8800 次，被拒 8400 次，124.0 秒发完
    E5 限流  400 行、10 路同时发，按每分钟 180 次匀着发：发出 400 次，被拒 0 次，134.3 秒发完

### K131 §6.3
句子：硬冲只省 10 秒
出处：推断：134.3−124.0=10.3
  没有行号锚点

### K132 §6.3
句子：官方也建议降低频率，重试的间隔逐步拉长 [1]
出处：S0 L39108 · [1]
  S0 L39104: #### 2. 恢复调用
  S0 L39106: - 参数、鉴权、权限或额度问题：完成相应修正后，先发起一次请求，确认返回结果正常。
  S0 L39108: - 限流或可重试的临时错误：限流时降低请求频率或并发。重试时逐步延长间隔，并设置最大重试次数和总耗时；达到任一上限后停止重试。
  S0 L39110: - 执行状态不明的请求：创建资源、提交任务等操作超时或连接中断时，若接口支持查询，请先查询执行结果（如使用已返回的任务 ID），再决定是否重新提交。无法确认执行状态时，联系技术支持，以免重复创建资源或执行任务。
  S0 L39112: - 恢复业务调用：确认请求结果正常后，逐步恢复调用量，并观察是否再次出现相同错误。异步任务需确认最终状态和输出结果。

### K133 §6.3
句子：免费额度只有北京有：1 万个字符，90 天内有效，用完默认转成收费 [1]
出处：S0 L25042+L20575+L25046 · [1]
  S0 L20571: 免费额度（注）
  S0 L20573: 有效期：自开通百炼或模型发布之日起90天内（以较晚者为准）
  S0 L20575: | qwen-audio-4-tts | 1.4元/万字符 | 不计费 | 1万字符
  S0 L20577: | qwen-audio-3.1-tts-plus | 1.4元/万字符 | 不计费 | 1万字符
  S0 L20579: | qwen-audio-3.1-tts-flash | 1.5元/百万 Token | 12元/百万 Token | 100万 Token
  S0 L25038: 当您首次开通阿里云百炼时，平台会自动为您发放各模型的新人专属免费额度。
  S0 L25040: 说明
  S0 L25042: - 仅华北2（北京）地域模型享有免费额度，其他地域无免费额度。
  S0 L25044: - 开通阿里云百炼需先完成实名认证，未完成实名认证不发放免费额度。
  S0 L25046: - 免费额度用完后自动转为按量付费。如需避免意外扣费，可提前开启免费额度用完即停，额度耗尽时服务自动停止。
  S0 L25048: ### 规则说明
  S0 L25050: #### 有效期

### K134 §6.3
句子：下线规则说正式版停服前至少 3 个月通知
出处：S0 L30720 · [1]
  S0 L30716: ### 通知机制
  S0 L30718: #### 通知时间
  S0 L30720: - 正式版模型：不晚于停止服务（EoS）前 3 个月发布下线通知。
  S0 L30722: - 预览版模型：不晚于停止服务（EoS）前 14 天发布下线通知。
  S0 L30724: #### 通知方式

### K135 §6.3
句子：保留了「在未经提前通知您的情况下」下架模型的权利
出处：S0 L42649 · [1]
  S0 L42645: 5.1.1.2. 若您选择使用由我们或第三方服务商开发并提供的开源模型或技术服务，您的使用行为将可能受制于对应的开源许可协议。我们虽然为您展示了部分开源许可协议，但无法确保始终是最新、准确的，您需要在开始使用前自行查找并确认任何适用的最新许可条款。您需要对您选择和使用开源模型或技术服务的行为和后果承担全部责任，包括但不限于对模型生成内容的安全和侵权风险承担责任，以及确定在您的使用场景下您选择和使用的开源模型是否需要通过监管备案等。
  S0 L42647: 5.1.2. 阿里云百炼为我们基于阿里云计算有限公司提供的云资源构建并开发的一站式的企业专属大模型生产平台，针对平台服务本身，您理解并同意我们既不构成现行法律法规下的深度合成服务提供者/生成式人工智能服务提供者，也不构成深度合成技术支持者。此外，取决于您所选择的第三方模型及技术服务形态，您的客户业务数据可能被第三方模型及技术服务的提供商处理。您知悉并理解我们作为技术平台服务方，虽然会对阿里云百炼上托管的三方模型、代码、技术等的安全性、合规性进行基础的形式审查，但该等形式审查并不意味着我们对三方模型及技术服务和其生成内容的时效性、可用性、安全性、合规性作出任何承诺，您应当自行判断并承担因使用三方模型及技术服务引起的风险。
  S0 L42649: 5.1.3. 您知悉并理解，由于互联网服务内容是不断变化的，我们有权出于监管侧要求、商业上考虑在未经提前通知您的情况下对广场内的模型及技术服务进行中止、关停或下架。
  S0 L42651: 5.2. 关于AI订阅产品的特别约定
  S0 L42653: 5.2.1. 您知晓并同意，Token Plan和Coding Plan等订阅产品一经购买不支持退订与退款。相关计费标准、可支持的模型列表等信息，以您使用服务时对应的产品页面展示为准。您应当仔细阅读并遵守Token Plan和Coding Plan各自的产品文档，特别是使用说明等相关细则。我们有权通过提前在阿里云官网公告、站内信等方式调整自动续费功能（如有）和产品升级策略（包括但不限于变更、停止自动续费等）。

### K136 §6.3
句子：同一平台上的 cosyvoice-v3-plus 已经定在 2027 年 3 月 1 日停掉
出处：S0 L30762 · [1]
  S0 L30758: ### 计划下线模型
  S0 L30760: | 日期 | 模型 ID | 公告与迁移建议
  S0 L30762: | 2027年3月1日（以实际变更时间为准） | baichuan2-turbo、bailian_nl2sql、bailian_plugin、bailian_plugin_only_prod、cosyvoice-v3-plus、deepsearch、deepseek-r1-distill-llama-70b、deepseek-r1-distill-llama-8b、deepseek-r1-distill-qwen-1.5b、edu-ai、facechain-facedetect、fun-music-preview、fun-music-v1、glm-5、happyhorse-1.0-i2v、happyhorse-1.0-r2v、happyhorse-1.0-t2v、happyhorse-1.0-video-edit、image-erase-completion、image-instance-segmentation、kimi-k2.5、llama-4-maverick-17b-128e-instruct、llama-4-scout-17b-16e-instruct、MiniMax-M2.5、multimodal-embedding-one-peace-v1、multimodal-embedding-v1、qwen-14b-diandian、qwen-audio-asr、qwen-audio-turbo、qwen-audio-turbo-latest、qwen-bailian-pure-docbot-v3-pro、qwen-coder-plus-1106、qwen-flash、qwen-flash-2025-07-28、qwen-image-2.0-pro-2026-03-03、qwen-long、qwen-max、qwen-mt-image、qwen-plus、qwen-plus-2025-01-25、qwen-plus-2025-04-28、qwen-plus-2025-07-14、qwen-plus-2025-12-01、qwen-plus-latest、qwen-tts-flash、qwen-tts-vc-realtime-2025-08-20、qwen2.5-vl-embedding、qwen3-asr-flash、qwen3-asr-flash-filetrans、qwen3-asr-flash-realtime、qwen3-coder-flash、qwen3-coder-flash-2025-07-28、qwen3-livetranslate-flash、qwen3-livetranslate-flash-2025-12-01、qwen3-omni-flash、qwen3-omni-flash-realtime-2025-09-15、qwen3-tts-flash、qwen3-tts-flash-realtime、qwen3-vl-plus、qwen3-vl-plus-2025-12-19-us、qwen3-vl-plus-us、qwen3.5-122b-a10b、qwen3.5-27b、qwen3.5-35b-a3b、qwen3.5-flash、qwen3.5-flash-2026-02-23、sambert-beth-v1、sambert-betty-v1、sambert-brian-v1、sambert-cally-v1、sambert-camila-v1、sambert-cindy-v1、sambert-clara-v1、sambert-donna-v1、sambert-eva-v1、sambert-hanna-v1、sambert-indah-v1、sambert-perla-v1、sambert-waan-v1、sambert-zhichu-v1、sambert-zhida-v1、sambert-zhide-v1、sambert-zhifei-v1、sambert-zhigui-v1、sambert-zhihao-v1、sambert-zhijia-v1、sambert-zhijing-v1、sambert-zhilun-v1、sambert-zhimao-v1、sambert-zhimiao-emo-v1、sambert-zhiming-v1、sambert-zhimo-v1、sambert-zhina-v1、sambert-zhinan-v1、sambert-zhiqi-v1、sambert-zhiqian-v1、sambert-zhiru-v1、sambert-zhishu-v1、sambert-zhishuo-v1、sambert-zhistella-v1、sambert-zhiting-v1、sambert-zhiwei-v1、sambert-zhixiang-v1、sambert-zhixiao-v1、sambert-zhiya-v1、sambert-zhiye-v1、sambert-zhiying-v1、sambert-zhiyuan-v1、sambert-zhiyue-v1、shoemodel-v1、stable-diffusion-v1.5、tashan-lite、tashan-turbo、text-embedding-async-v1、text-embedding-async-v2、text-embedding-v1、text-embedding-v2、video-style-transform、videoretalk、virtualmodel-v2、wan2.1-i2v-plus、wan2.1-i2v-turbo、wan2.1-kf2v-plus、wan2.1-t2i-plus、wan2.1-t2i-turbo、wan2.1-t2v-plus、wan2.1-t2v-turbo、wan2.1-vace-plus、wan2.2-animate-mix、wan2.2-animate-move、wan2.2-i2v-flash、wan2.2-i2v-plus、wan2.2-kf2v-flash、wan2.2-s2v、wan2.2-s2v-detect、wan2.2-t2i-plus、wan2.2-t2v-plus、wan2.5-i2i-preview、wan2.5-i2v-preview、wan2.5-t2i-preview、wan2.5-t2v-preview、wan2.6-i2v-flash、wan2.6-image、wan2.6-r2v、wan2.6-r2v-flash、wan2.6-t2i、wan2.6-t2v、wan2.7-image-realtime、wan2.7-r2v、wan2.7-t2v、wan2.7-videoedit、wanx-image-processing、wanx-lite、wanx-poster-generation-v1、wanx-sketch-to-image-lite、wanx-style-repaint-v1、wanx-v1、wanx-video2audio、wanx-virtualmodel、wanx-x-painting、wanx2.0-t2i-turbo、wanx2.1-i2v-plus、wanx2.1-i2v-turbo、wanx2.1-kf2v-plus、wanx2.1-t2i-plus、wanx2.1-t2i-turbo、wanx2.1-t2v-plus、wanx2.1-t2v-turbo、wanx2.1-vace-plus、qwen3.6-flash（仅美东（弗吉尼亚）的美国部署模式）、wan2.6-i2v（仅美东（弗吉尼亚）的美国部署模式） | 部分历史老旧模型下线通知
  S0 L30764: | 2027年1月19日 10:00（以实际变更时间为准） | qwen3.5-plus、qwen3.5-plus-2026-02-15、qwen3.5-plus-2026-04-20、qwen3.5-397b-a17b | 部分 Qwen3.5 系列旧版本模型下线通知
  S0 L30766: | 2027年1月1日 | 月之暗面直供的 kimi/kimi-k2.6、kimi/kimi-k2.7-code、kimi/kimi-k2.7-code-highspeed、kimi/kimi-k2.8-preview

### K137 §6.3
句子：声音绑在模型上，模型停了，就得拿录音重做
出处：推断：由第 0 号快照 L4856（绑定模型、不能跨模型）得出
  S0 L4852: - 准备符合音频要求的音频文件。Qwen-Audio-TTS、Qwen-Audio-Realtime 和 CosyVoice 支持公网 URL 或 Base64 Data URI；MiniMax 仍使用公网 URL。以下示例使用示例音频的 URL，本地音频的编码和传参方式请参见 HTTP API。
  S0 L4854: ### 开始使用
  S0 L4856: 说明Qwen-Audio-TTS / Qwen-Audio-Realtime / Qwen-Audio-Live / CosyVoice 的复刻音色在创建时绑定到 target_model，不能跨模型使用。如需让多个模型使用同一段音频的声音，应为每个模型分别创建音色。
  S0 L4858: ##### Qwen-Audio-TTS / CosyVoice
  S0 L4860: 选择音色和韵律 (qwen-audio-4-tts)

### K138 §6.3
句子：隐私页写「绝不会将您的数据用于模型训练」，也写会存储调用时产生的数据
出处：S0 L39063+L39065 · [1]
  S0 L39059: 参考：合规文档中心
  S0 L39061: ### 隐私保护
  S0 L39063: 阿里云严格保护数据隐私，绝不会将您的数据用于模型训练。同时，您在构建应用或训练大模型过程中传输的数据都会经过 AES-256（Advanced Encryption Standard，高级加密标准）加密，确保数据安全。
  S0 L39065: 根据相关法律法规要求，阿里云百炼将存储模型与应用调用时产生的数据。详情请参见《阿里云百炼服务协议》中关于数据处理、隐私和安全的条款。
  S0 L39067: 上一篇：应用合规备案下一篇：实践教程
  S0 L39069: ## 错误码（error-code）

### K139 §6.3
句子：说对话数据只保留「提供服务所必需的最短时间」，没写几天
出处：S0 L42709 · [1]
  S0 L42705: （2）为落实现行法律法规要求（如内容安全过滤），或按照主管部门指示处理客户业务数据。
  S0 L42707: 6.2.4. 您使用本服务输入和产生的客户业务数据，除执行您的服务要求外，我们不会进行任何未获授权的使用及披露。您可自行对您的客户业务数据进行删除、更改等操作，我们会按照您的指令同步进行相应处置，因此，您应谨慎操作数据的删除、更改等操作。​但请理解，因为适用的法律和安全技术限制，我们可能无法立即从备份系统中删除相应的信息，如存在此类情况，我们将安全地存储您的个人信息并限制对其的任何进一步的处理，直到备份可以删除。客户业务数据一经删除，即不可恢复。​​
  S0 L42709: 6.2.5. 在遵循相关法律法规的基础上，我们承诺仅在提供服务所必需的最短时间内保留您的对话数据。我们不会在未获您授权的情况下使用您的对话数据训练我们的模型。
  S0 L42711: 6.2.6. 为提升您的服务使用体验，您同意我们可能会在算力资源紧张时，在符合法律法规要求的情况下自动为您调度更匹配的临时资源。
  S0 L42713: 6.2.7. 当服务期届满、服务提前终止（包括双方协商一致提前终止，其他原因导致的提前终止等）或您发生欠费时，除法律法规明确规定、主管部门要求或双方另有约定外，我们仅在一定的缓冲期（以您所订购的服务适用的专有条款、产品文档、服务说明等所载明的时限为准）内继续存储您的客户业务数据（如有），缓冲期届满我们将删除所有客户业务数据，包括所有缓存或者备份的副本，不再保留您的任何客户业务数据。

### K140 §6.3
句子：写明平台可以审核你发的字和合成的声音，你发布合成的非真实信息要显著标识
出处：S0 L42601+L42605 · [1]
  S0 L42597: 4.3. 您使用本服务前应仔细阅读并遵守《服务使用规则》以及本协议约定的要求。由于本服务可能涉及深度合成技术及大模型能力服务，我们在此特别向您强调以下事项：
  S0 L42599: 4.3.1. 针对您使用本协议项下相关服务制作的信息内容（即您使用本服务过程中所上传、复制、生成、存储、发布、传播的所有内容，包括但不限于账户头像、名称等账户信息以及您输入、回复、生成的文字、语音、图片、视频等信息内容），我们依法提出如下要求：
  S0 L42601: （1）您在本服务上的全部行为应符合法律法规及政策、社会公共秩序和道德风尚，如禁止反动、色情、暴力、冒犯、侮辱等不良信息内容的输入和生成。我们有权采取技术或者人工方式对您的输入数据和合成结果进行审核，但您注册账号下的一切行为由您自行完全负责。如您基于自身特定需求，未采用我们的审核措施或要求我们降低审核门槛，由您自行负责信息内容输出安全，则您已完全同意并知悉可能产生的风险，我们建议您加强输出内容的安全审核与应急保障，由此引发的经济责任、法律责任需由您自行完全承担；
  S0 L42603: （2）您确保，您使用本服务制作的信息内容，是您所有或被相关权利人授权同意处理的信息，我们根据您的指令分析、处理该等信息内容以及生成新的信息内容不会侵犯任何第三方的合法权益（包括但不限于人格权、著作权、财产权）；
  S0 L42605: （3）您不得利用本服务编造、传播虚假信息。您在发布或传播利用本服务制作生成的非真实信息时， 依法应当以显著方式予以标识（包括但不限于在生成图片中添加水印、附上非真实信息声明）。如您非法利用本服务编造、传播虚假信息的，我们会依法保存有关记录，并向网信部门和有关主管部门报告；
  S0 L42607: （4）对于您发布、上传、链接或通过服务提供的任何内容，无论内容的形式如何，您应对您所上传的内容承担责任。在法律允许的范围内，我们对您创建或上传的内容任何公开显示或使用不承担责任，但我们有权依法进行内容安全审核并删除或拦截我们或有权的监管机构认为违反了任何法律或平台协议或政策的内容。
  S0 L42609: 4.3.2. 本服务支持您创建自定义插件，以提升大模型的调用效率。您知悉并同意，您应独立对您自定义插件的可用性、安全性、合规性承担责任，与我们无关；若由此对我们或我们的关联公司造成任何损失的，您应予以赔偿。

### K141 §6.3
句子：你对上传的内容有合法知识产权，合成内容的知识产权就仍归你，到底有没有要你自己判断 [1]
出处：S0 L42731 · [1]
  S0 L42727: 7.3. 如果您使用本服务对大模型进行优化、调试、训练和精调的，精调模型的知识产权归属以本服务说明文档或网站公告、第三方模型服务商的许可协议内的约定为准，如未明确约定的，您可以通过本协议披露的方式与我们或第三方模型服务商联系协商。
  S0 L42729: 7.4. 在使用本服务过程中，您应确保您上传的任何资料、素材、音视频等的知识产权均归您所有或您已获得合法权利人授权，前述内容及您的使用行为不存在任何现实的或潜在的争议。 如果第三方机构或个人对您使用我们服务所涉及的相关素材的知识产权归属提出质疑或投诉，或对您使用的我们服务的知识产权的归属提出质疑或投诉，您和我们均有责任出具相关知识产权证明材料，并配合对方的相关投诉处理工作。对于因此引起的索赔、诉讼或可能向其提起诉讼，违约方应负责解决，承担费用和损失，以及使另一方免责。
  S0 L42731: 7.5. 对于人工智能生成内容知识产权归属，如您选择使用阿里云百炼平台内由我们或我们关联公司提供的模型服务的，除非另有约定或法律法规另有规定的，若您对于您上传内容具有合法知识产权的、合成内容的知识产权仍归属于您。但是前述合成内容是否具有知识产权、以及知识产权的归属，应由您自行判断及处理，我们对由此造成的任何损失不承担责任，由此给我们及我们的关联公司造成损失的，您应当承担赔偿责任。
  S0 L42733: 7.6. 您知悉并理解，人工智能生成的信息内容无法完全避免知识产权等侵权争议或风险，特别是在您及您的下游客户输入涉及未授权文本、知名IP等内容、或者您未按照本协议第4.3.4.条的约定使用联网搜索功能时，侵权争议风险也会随之增加。请您仔细评估后再进行对外商业化使用，您需确保您及您的下游客户合法合理进行输入、输出行为，并自行承担一切后果，由此给我们及我们的关联公司造成损失的，您应当承担赔偿责任。
  S0 L42735: 7.7. 由于人工智能模型技术的特性，其生成内容可能并非独一无二，我们的其他客户可能会从阿里云百炼服务中获得您获取的类似人工智能生成内容。你对此完全知晓并同意放弃针对我们以及我们的其他客户就此类相似情况提出的任何索赔主张。

### K142 §6.4
句子：以北京地域、正式版、2027-01-01 的文档为准，实时对话和预览版不在内
出处：范围声明，不是事实论断
  没有行号锚点

### K143 §6.4
句子：四代里面怎么做。官方没公开，三代的论文不能替它作证
出处：指针：同 §2「没有论文」行与「证明不了」行
  没有行号锚点

### K144 §6.4
句子：中文复刻也是第一。第三方的中文榜上，它排第 3
出处：指针：同 §6.1 中文榜行
  没有行号锚点

### K145 §6.4
句子：它比没比过的模型好。IndexTTS 就不在这些成绩里
出处：指针：同 §6.1 最后一行
  没有行号锚点

### K146 §6.4
句子：每个字的时刻有多准，注了音以后念得有多准。官方没给数字
出处：实测：logs/facts_check.txt 3e、3n 行
  日志 facts_check.txt 3e：
    3e 每个字的时刻有没有写误差、精度：0 处
  日志 facts_check.txt 3n：
    3n 注音以后念得有多准：0 处

### K147 §6.4
句子：语气标签、重音能跟 SSML 写在同一行。文档没写能，也没写不能
出处：实测：logs/facts_check.txt 3f 行
  日志 facts_check.txt 3f：
    3f 语气标签或 <strong> 能不能跟 SSML 同用（同一行里两样都提到的）：0 处

### K148 §7
句子：本节无论断句
出处：—
  没有行号锚点

### K149 §6.3
句子：还是那些稿子，从十路加到三十路，被拒了照样立刻重发，总时长几乎不变，被拒的次数涨到将近四倍（四测答案键要点）
出处：实测：logs/four_runs.txt 「400 行、10 路」与「400 行、30 路」两组里被拒立刻重发的行
  日志 four_runs.txt 「400 行、10 路」：
    S2  400 行、10 路、被拒立刻重发：{'发出': 8800, '被拒': 8400, '用时': 124.0}
    S2  400 行、10 路、匀着发：{'发出': 400, '被拒': 0, '用时': 134.3}
  日志 four_runs.txt 「400 行、30 路」：
    S2  400 行、30 路、被拒立刻重发：{'发出': 32800, '被拒': 32400, '用时': 122.0}
    S2  400 行、30 路、匀着发：{'发出': 400, '被拒': 0, '用时': 134.3}

### K150 §6.3
句子：从十路减到五路，总时长几乎不变，被拒的次数降到三成以下（四测答案键要点）
出处：实测：logs/four_runs.txt 「400 行、5 路」与「400 行、10 路」两组里被拒立刻重发的行
  日志 four_runs.txt 「400 行、5 路」：
    S2  400 行、5 路、被拒立刻重发：{'发出': 2800, '被拒': 2400, '用时': 128.0}
    S2  400 行、5 路、匀着发：{'发出': 400, '被拒': 0, '用时': 134.3}
  日志 four_runs.txt 「400 行、10 路」：
    S2  400 行、10 路、被拒立刻重发：{'发出': 8800, '被拒': 8400, '用时': 124.0}
    S2  400 行、10 路、匀着发：{'发出': 400, '被拒': 0, '用时': 134.3}

### K151 §6.3
句子：行数翻一倍、仍旧匀着发，总时长也翻一倍（四测答案键要点）
出处：实测：logs/four_runs.txt 「400 行、10 路、匀着发」与「800 行、10 路、匀着发」两行
  日志 four_runs.txt 「400 行、10 路、匀着发」：
    S2  400 行、10 路、匀着发：{'发出': 400, '被拒': 0, '用时': 134.3}
  日志 four_runs.txt 「800 行、10 路、匀着发」：
    S2-c  800 行、10 路、匀着发： {'发出': 800, '被拒': 0, '用时': 267.9}

### K152 §6.3
句子：六百条按每分钟的上限匀着发，要三分多钟（四测答案键要点）
出处：实测：logs/four_runs.txt 「600 条按每分钟 180 次」行
  日志 four_runs.txt 「600 条按每分钟 180 次」：
    T2  600 条按每分钟 180 次： 3.33 分钟； 匀着发 {'发出': 600, '被拒': 0, '用时': 201.1} ；600 路一起发、被拒立刻重发 {'发出': 1075200, '被拒': 1074600, '用时': 181.0}

### K153 §4
句子：给「行」标 hang2、给「重」标 chong2、给「弹」标 tan2，停顿带半秒的改用毫秒写，标记不计字符（四测答案键要点）
出处：实测：logs/four_runs.txt 开头三行
  日志 four_runs.txt 开头 3 行：
    S1  <speak>银<phoneme alphabet="py" ph="hang2">行</phoneme>门口排了长队，<break time="2500ms"/>等两秒半再走。</speak>  计 30 个字符，0.00420 元
    S1-b  <speak><phoneme alphabet="py" ph="chong2">重</phoneme>庆今天很热，<break time="1500ms"/>先喝口水。</speak>  计 22 个字符，0.00308 元
    S1-c  <speak>他在<phoneme alphabet="py" ph="tan2">弹</phoneme>琴，<break time="3500ms"/>你先别出声。</speak>  计 20 个字符，0.00280 元
共 154 句、65381 字；没有行号锚点 10 句，对不上 0 处
