10 题里 7 题有答案。第 2、6、9 题资料里没有，我换了多种中英文说法搜遍三处，都没找到。

### 1
答：给每次工具调用算一个指纹（工具名加参数的 MD5），盯最近 20 次调用，同一指纹出现 3 次就判定卡住。头一回往对话里塞一条 [SYSTEM WARNING] 让它换做法，并跳过这一轮的工具执行。再犯就暂停，让用户选 Allow 或 Break：Allow 只放行一次，随后恢复检测；Break 注入一条指导消息并重置循环。  
出处：building-ai-coding-agents-terminal（doc.md 第 190 行）  
原文：If the same fingerprint recurs after the warning, the system escalates to an approval-based pause via the ApprovalManager, presenting the user with “ Agent is repeating the same action. Allow / Break? ”

### 2
答：资料里没有。最接近的是精读 100，只提了一句 Jaeger Collector 能做「降采样」，没写怎么按出错和慢来筛，也没有任何配置或阈值。  
出处：无  
原文：无

### 3
答：这个编号是 ORCID，靠作者和出版方手工标注。资料列了 4 个原因：编号难读没人爱用、常录错、没有 DOI 也照样能在网上找到论文、有人申请多个编号把论文拆到不同档案里，最后一条直接破了唯一性。微软学术图谱（MAG）团队改用机器整理：论文按内容认，作者按研究领域、所属机构、合作者等线索区分。  
出处：knowledge-graphs-intro-history（doc.md 第 169 行）  
原文：The MAG team consequently leveraged machine curation by identifying a publication by its contents and disambiguating authors based on their field(s) of research, affiliation(s), coauthor(s), and other factors that are more natural to humans.

### 4
答：卡在等 stdin：开了 `--input-format stream-json` 后，CLI 会忽略 `-p` 里的 prompt，改从 stdin 读第一条 user 消息，没人写它就一直等。所以进程一起来就往 stdin 写一行 `{"type":"user","message":{"role":"user","content":prompt}}`，末尾带换行。收到 `result` 后还要主动关掉 stdin，留 10 秒让它自己退出，否则它出完结果也不退。  
出处：I-108（issue.md 第 3237 行）  
原文：`--input-format stream-json` 下 claude CLI **忽略** `-p <prompt>` 命令行取值，改从 **stdin** 读首条 `user` 消息作为任务输入；旧实现只在检测到 AskUserQuestion 后才写 stdin，**初始 prompt 从未经 stdin 投喂** → CLI 永久阻塞等待 stdin（既不产事件也不退出）。

### 5
答：DeepSeek-v3 超过 30 个工具就开始变差，超过 100 个几乎必然失败。这组数是论文转引 Dbreunig 2025 年的博客，不是论文自己测的。  
出处：context-engineering-2（doc.md 第 409 行）  
原文：For DeepSeek-v3, performance declined beyond 30 tools and was nearly guaranteed to fail beyond 100 (Dbreunig, 2025).

### 6
答：资料里没有。三处都没收过 agent 付款协议的内容，也就没有用户授权凭证怎么签发、怎么验。精读 182 里的 Mandate（授权票据）看着像，其实是 agent 接工单用的内部授权，跟付款无关。  
出处：无  
原文：无

### 7
答：用户点停止或喊「停止！我说错了」这类紧急事件，立刻停手：掐断正在跑的推理和工具，把排队的事件连同新消息一起追加进去，马上重新调用模型。补充要求这类常规输入排队，等手头的工具返回后一次性并入。跟主任务无关、要快、成本低的小问题（比如「今天天气怎么样」）另开一路并行答；书里没给数字阈值，建议用轻量分类模型判断走哪条。  
出处：understanding-ai-agent-li-bojie（4.7.6 节，doc.md 第 8830 行起；原文在「用并」后有 PDF 折行，这里接上了）  
原文：硬编码的规则有其局限性，事件的语义决定了处理方式——“马上停下来”用取消式、“今天天气怎么样”用并行式、“报告需要用中文发给我”用队列式。

### 8
答：不截，放不下就整段不给：完整提示超预算时返回 `status="empty"`，内容和字节数都置空。默认预算 2,000 UTF-8 字节，`max_bytes` 可设 1 到 4,000。配套原型试过截断：一条约束按 40 字节截完，「禁止压测」这个关键限定整个丢了。  
出处：精读 016（PowerContext，016-powercontext-context-runtime.md 第 87 行）  
原文：给新会话的启动提示（hint）有一条硬契约：默认预算 2,000 UTF-8 字节（`max_bytes` 可取 1–4,000），完整提示超限时返回 `status="empty"`、内容与字节数置空——「提示从不截断」[2]，放不下整段就整段不给，绝不给半段让接手方猜。

### 9
答：资料里没有。「AI Act」「人工智能法」「高风险系统」在三处都是零命中。agentic-ai-survey-architectures 只泛泛提到现有法律框架没准备好应对这类系统造成的损害，没讲欧盟，也没讲高风险分级。  
出处：无  
原文：无

### 10
答：提示够长才值得。Pi 先算期望节省 = p × missCost − warmCost（p 是用户回来的概率，missCost 是缓存写入价减命中价，warmCost 是重放一次的花费），不低于 0.05 美元才重放；agent 在跑时 p 取 1，空闲只取 0.15，这个数是 Pi 项目自己的统计，仓库没附数据。按 Claude Sonnet 4.6 标价演算，空闲时 10 万 token 只省 0.022 美元，不续；30 万 token 省 0.065 美元，续；分界约 23 万 token，空闲最多续 30 分钟。  
出处：精读 262（Pi，262-pi.md 第 113 行）  
原文：重放前先算账：重放花 warmCost（读缓存加 1 个输出 token），缓存丢了下一个请求多花 missCost（写入价减命中价），两者都按整份提示的长度折算，用户真会回来的概率记为 p；期望节省 = p × missCost − warmCost，不低于 0.05 美元才重放，否则停止。

假设：第 3 题的「全球唯一编号」按 ORCID 理解，第 5 题的「DeepSeek 那代模型」按 DeepSeek-v3 理解。