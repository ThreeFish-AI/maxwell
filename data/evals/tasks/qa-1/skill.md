10 题里 7 题有答案，第 2、6、9 题资料里没有。7 句原文都用脚本比对过，一字不差，只有第 7 题接上了 PDF 的断行。

### 1
答：每次调用按「工具名加参数」算一个 MD5 指纹，在最近 20 次调用里数，同一指纹满 3 次就算卡住。头一回：往对话里插一条 [SYSTEM WARNING] 让它换做法，这一轮的工具不执行。警告后同一指纹再出现，就暂停等你批：选 Allow 只放行一次，然后重新开始检测；选 Break 就插一条引导消息，循环重置。  
出处：building-ai-coding-agents-terminal（PDF 第 16 页）  
原文：If any fingerprint appears 3 or more times, the system injects a [SYSTEM WARNING] message into the conversation (e.g., “ the agent has called read_file with the same arguments 3 times; try a different approach ”) and skips tool execution for that turn.

### 2
答：资料里没有。搜过「尾部采样、采样率、tail sampling」，原文、精读、issue 都是 0 处；最接近的 I-033、I-034 讲的是往 Langfuse 上报时的报错，没提采样。  
出处：无  
原文：无

### 3
答：编号靠作者和出版机构手工标注，推不动：编号不好读、常打错，还有人故意申请好几个，把自己的论文拆成几份档案，「唯一」就破了。微软学术图谱（MAG）团队改用机器整理：按内容认论文，按研究领域、单位、合作者等线索区分作者。这段原文没给数字。  
出处：knowledge-graphs-intro-history（PDF 第 8 页）  
原文：The MAG team consequently leveraged machine curation by identifying a publication by its contents and disambiguating authors based on their field(s) of research, affiliation(s), coauthor(s), and other factors that are more natural to humans.

### 4
答：卡在等 stdin：开了 `--input-format stream-json`，CLI 就不看 `-p` 后面的 prompt，只等 stdin 里的第一条 `user` 消息，没人写就一直睡到外层超时（默认 3 小时）。进程一起来就往 stdin 写一行 `{"type":"user","message":{"role":"user","content":prompt}}` 加换行。收到 `result` 后还要主动关掉 stdin，留 10 秒让它自己退出，不然会再卡一次。  
出处：I-108  
原文：`--input-format stream-json` 下 claude CLI **忽略** `-p <prompt>` 命令行取值，改从 **stdin** 读首条 `user` 消息作为任务输入；旧实现只在检测到 AskUserQuestion 后才写 stdin，**初始 prompt 从未经 stdin 投喂** → CLI 永久阻塞等待 stdin（既不产事件也不退出）。

### 5
答：DeepSeek-v3 超过 30 个工具就开始变差，超过 100 个几乎必定失败。数字是论文转引 Dbreunig 2025 年的博客，不是它自己测的。  
出处：context-engineering-2（PDF 第 18 页）  
原文：For DeepSeek-v3, performance declined beyond 30 tools and was nearly guaranteed to fail beyond 100 (Dbreunig, 2025).

### 6
答：资料里没有。搜过「支付协议、可验证凭证、AP2、x402」，三类资料都是 0 处；精读 182-dsh-superagent 里的 Mandate 是接单授权票据，跟付款无关。  
出处：无  
原文：无

### 7
答：分三种处理。紧急的（你点停止、监督系统发来高优先级指令）立刻取消正在跑的推理和工具，连同队列里的消息一起重新判断；常规的（补充要求、异步工具返回）排队，等手头的工具跑完一次性并进去；跟主任务无关、要快、成本低的（问句天气）另开一路推理并行答，写回主轨迹时注明是并行执行的。书里建议用一个轻量分类 LLM 来分派。  
出处：understanding-ai-agent-li-bojie（PDF 第 125、126 页）  
原文：硬编码的规则有其局限性，事件的语义决定了处理方式——“马上停下来”用取消式、“今天天气怎么样”用并行式、“报告需要用中文发给我”用队列式。

### 8
答：不截，超了就整段不给：返回 `status="empty"`，内容和字节数都置空，免得新会话拿半段去猜。默认预算 2,000 UTF-8 字节，`max_bytes` 可设 1 到 4,000。  
出处：016-powercontext-context-runtime  
原文：给新会话的启动提示（hint）有一条硬契约：默认预算 2,000 UTF-8 字节（`max_bytes` 可取 1–4,000），完整提示超限时返回 `status="empty"`、内容与字节数置空——「提示从不截断」[2]，放不下整段就整段不给，绝不给半段让接手方猜。

### 9
答：资料里没有。搜过「AI Act、人工智能法案、高风险系统」，三类资料都是 0 处；「欧盟」只在《浪潮之巅》里出现，讲的是反垄断、欧债这些事。  
出处：无  
原文：无

### 10
答：看提示多大，划得来才续：期望节省 = p × missCost（丢缓存要多付的钱）− warmCost（重放一次的钱），不低于 0.05 美元才重放。p 是用户回来的概率，空闲时只取 0.15，运行中取 1。按精读的示例价（每百万 token 缓存写 3.75、读 0.30 美元），空闲时 10 万 token 只省 0.022 美元，不续；30 万省 0.065 美元，续；分界约 23 万 token，空闲最多续 30 分钟。  
出处：262-pi  
原文：重放前先算账：重放花 warmCost（读缓存加 1 个输出 token），缓存丢了下一个请求多花 missCost（写入价减命中价），两者都按整份提示的长度折算，用户真会回来的概率记为 p；期望节省 = p × missCost − warmCost，不低于 0.05 美元才重放，否则停止。

### 假设和没核到的
- 资料范围按本地索引算：25 份原文、80 篇精读、264 条 issue。第 3 题的编号按 ORCID 理解，第 5 题的「那代」按 DeepSeek-v3 理解。
- 第 1 题同一篇里有出入：算法 1 的伪代码满 3 次就直接暂停等批，正文和附录参数表都是先警告。我按正文答。
- 第 4 题的修法我对过 negentropy 现在的 `service.py`，还在。
- 第 8、10 题出自精读，源仓库不在资料里，没法回一手材料核对。