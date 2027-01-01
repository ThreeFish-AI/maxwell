# 编导稿：三套厚规范别全塞给 AI，只摆书脊，用到再抽

## 定位
- 一句话：看完能说出别把所有规范手册全塞进对话开头，平时只在开场放书名和简介目录，真用到哪一本再由模型按名字抽正文进对话。
- 开头的烦心事：每次开工要把整套规范重交代一遍，全塞开头撑爆窗口，不给它又不按规矩写。
- 交出去的那件：把挑选和递送专业规范的活交给按需读取的书架目录和技能工具。
- 结尾留的缺口：抽进来的手册会一直留在对话里，加上长对话的文件结果，窗口早晚还是会彻底塞满。
- 唯一核心「原来如此」：目录放开头只露书脊，正文留在架上用到再抽，省下上下文给真正的代码和对话。
- 标题三个候选：
  1. **三套厚规范别全塞给 AI，只摆书脊，用到再抽（首选）** — 陈述句，书架意象一眼看懂，直击开头选择困境。
  2. 规范文档全塞进开头直接撑爆？Skill 按需加载怎么省空间 — 偏问句，略平。
  3. 给 AI 配一只书架：平时只看目录，干活才抽手册 — 温和清楚，但少了开头矛盾张力。
口播里多念的英文：Skill

## 前后呼应
- 承接 s06 结尾缺口：s06 P4 桌角推上前端、数据表、后端设计三本厚规范，本集 P0 正面打开这个两难选择。
- 埋设 C10（将在 s09 P2 回收）：本集建立「先放薄目录、按需抽正文」的省空间思路；s09 记忆卡片盒复用同一思路，同时对比静态规范与长期记忆的差别。
- 道具延续：工具单子多出一行 `load_skill`。
- 铺垫 s08 缺口：p4-02..p4-04 点出抽进来的手册每轮都跟着走，长对话早晚塞满被拒收，直接接进上下文压缩。

## 分镜
| 句区间 | 主角 | 画面和镜头 | 动作踩在哪个词上 | 画面上的字 | 怎么接下一拍 |
|---|---|---|---|---|---|
| p0-01..p0-02 | 塞进窗口的三本厚手册 | 三本厚手册「前端」「数据表」「后端设计」从画面外推到桌角，一口气全塞进对话窗口开头，窗口空间瞬间被占掉一大块 | 「三本厚手册」三本书推上桌；「占掉一大块」窗口空间被压扁 | 前端 / 数据表 / 后端规范 | 切到下一镜：三本书撤走 |
| p0-03 | 撤书后乱写的代码 | 三本书撤出桌面，窗口空了，代码区一行行写出来的代码依次打上墨色叉 | 「一本都不给」三本书退回画外；「不按规矩写」代码行接连打墨色叉 | 缺少规范 | 书架从画面右边推进来 |
| p0-04..p0-05 | 推进来的书架与 Skill 牌 | 一只小书架从画面右边推进来立在托盘边，弹出墨底牌「Skill」 | 「翻哪本手册」书架推进立稳；「Skill」墨底牌弹出 | `Skill` | 切到只改前端的反例 |
| p1-01..p1-03 | 白跑一趟的厚书 | 只改前端页时，另外两本无关厚书每轮都跟着对话卡往 Claude 飞一趟，把卡片压得又厚又重 | 「重新贴一遍」指针拖厚书；「用不上」另外两本变灰；「跟着跑一趟」厚书跟着气泡往模型飞 | 无关规范占空间 | 切回托盘边的小书架 |
| p1-04..p1-07 | 只露书脊的书架与薄目录 | 四本手册（前端、数据表、后端设计、代码审查）插进书架只露书脊；Harness 牌子垫绿底扫过四道书脊，摘下薄薄一张目录纸放进开场，四本厚书留在架上不动 | 「Harness」前沿牌子垫绿底；「扫一遍」书脊依次垫绿底；「只抄书名」薄目录纸飘进对话开头；「留在架上不动」四本厚书稳立 | `SKILL.md`、前端 / 数据表 / 后端 / 代码审查 | 切回工具单子与小项目窗口 |
| p2-01..p2-03 | 审查任务与四行薄目录 | 指针把「按规范审查说明文件」递进窗口；推近开场说明，里面只有薄薄四行书名与简介：前端、数据表、后端设计、代码审查 | 「小项目」桌面露出 `README.md`；「审一遍」气泡入窗；「四行薄目录」四行目录放大一拍 | `README.md`、四行技能目录 | 镜头对准 Claude 和书架 |
| p2-04..p2-09 | 因果链：看目录、查书名表再抽手册 | 目录里「代码审查」一行垫绿底；反例停一秒：隐去目录时 Claude 牌子对着书架停住弹问号；还原后 Claude 递出 `load_skill` 条子，程序照书名表核对名字（乱报路径当场弹回），架上代码审查手册滑出翻开正文送进对话，其余三本稳稳插在架上，文件逐项审完打墨色勾 | 「认出」目录那一行垫绿底；「都不知道」反例问号弹出；「抽下来」代码审查手册滑出；「照书名表」书名表核对通过、乱报路径弹回；「逐项审完」说明文件打墨色勾；「一页都没翻开」扫过另外三本合着的手册 | `load_skill`、书名表、代码审查 | 换到数据表任务演示切换 |
| p2-10..p2-12 | 换任务抽数据表手册 | 代码审查手册插回架上，数据表手册滑出来，其余三本安安静静插在架上 | 「改数据表」数据表手册滑出；「不抢地方」其余三本齐齐露着书脊 | 数据表指南 | 切到真实产品手动点名与现成手册 |
| p3-01..p3-03 | 手动点名与现成手册 | 真实产品窗口里指针敲下 `/code-review` 和 `/batch`，两本现成手册依次从书架滑出来 | 「亲手点名」指针敲出 `/code-review`；「批量改代码」`/batch` 手册滑出 | `/code-review`、`/batch` | 推近两本简介很像的书脊 |
| p3-04..p3-08 | 写糊的简介与禁自动开关 | 两本简介很像的手册并立，Claude 的牌子朝两本之间探了探，滑出来的是错的那本；接着一本发布上线手册封面贴上墨底牌「仅限你点名」，目录里那行简介收起隐藏 | 「写得含糊」两道书脊字迹叠影；「抽错书」Claude 探头，错的那本滑出；「漏掉」目标手册没动；「关掉自动抽书」墨底牌贴封面；「不进对话」目录那行隐去 | 仅限手动点名 | 切回托盘全景与聊天窗口 |
| p4-01..p4-02 | 一直留在窗里的正文 | 书架齐整立在托盘边，指针停在托盘外；抽进来的手册正文留在对话气泡里，每问一次跟着往 Claude 递一趟 | 「只摆书脊」三本未动的手册齐整插架；「跟着走一趟」正文气泡随对话每轮重递 | 留在对话里 | 推到顶满的聊天窗口顶部 |
| p4-03..p4-04 | 顶到天花板的窗口 | 读文件结果、测试输出和手册正文一起把窗口塞满到最上沿，窗口顶边弹出墨色块标出请求被拒，定格 | 「塞满」气泡冲到窗顶；「拒收」顶边弹出墨色块定格 | 窗口已满 | 硬切片尾署源卡 |
| p4-05 | 片尾署源卡 | 桌上只剩拔下来的插头，画面层浮现四行字 | 起句四行一起露面，尾帧淡到底色 | 信源 / Learn Claude Code / `github.com/shareAI-lab/learn-claude-code` / MIT | 结束 |

## 道具
- 复用手册角色与道具：托盘、Claude 白牌、对话记录、笔记本、黑线、鼠标指针、工具单子、墨底小牌（`tag`）。
- 新添 2 样道具：
  1. **书架**（从画面右边推进来立在托盘边的浅灰木纹小架，四格整齐插书；画风手册第 3 节 s07 指定道具）。
  2. **手册**（四本带书脊标题和简介的米白手册——前端、数据表、后端设计、代码审查，平时只露书脊、用到才滑出展开；画风手册第 3 节 s07 指定道具）。

## 边界
- **不讲什么**：不讲 YAML frontmatter 具体字段语法，不讲 `context: fork` 在子 Agent 里跑技能的细节，不讲技能和 `CLAUDE.md` 的全部区别（在 s09 顺带点明），也不把 `/debug` 说成查项目代码故障的工具（它管的是 Claude Code 日志）。
- **容易讲错的地方**：不能说「抽出来的技能永远不占上下文」——官方文档明确写明，技能正文一旦加载就会留在后续轮次的上下文里持续消耗空间；也不能说「技能可以随便传文件路径去读」——课程小版本刻意只查启动扫描建立的注册表，不把 `name` 当路径，防止越界。
- **课程小版本与 Claude Code 真实做法的差异**：课程小版本用 `SkillLoader` 扫描 `skills/*/SKILL.md`、把目录写进 system prompt，模型通过 `load_skill(name)` 加载全文；真实 Claude Code 里叫 `Skill` 工具，既支持模型自动匹配，也支持用户用 `/skill-name` 手动调用，还能通过 `disable-model-invocation: true` 把带副作用的技能隐藏出模型目录、防止自动乱触发，并内置了 `/code-review`、`/batch`、`/loop` 等现成捆绑技能。

## 出处
| 句 | 说法 | 原话 | 文件 |
|---|---|---|---|
| p0-01..p0-03 | 项目有 React、SQL、API 三套规范，全塞进 system prompt 会占满上下文窗口 | 假设某个项目有一套 React 组件规范、一份 SQL 风格指南和一份 API 设计文档 ... 每次调用 LLM 时，三份文档的全文都会一起发送给模型 ... 留给代码、对话和工具结果的空间也会变少 | course/s07_skill_loading/README.zh.md |
| p1-02..p1-03 | 只改 React 组件时，另外两份文档无关却仍占用输入和窗口空间 | 当前任务只修改 React 组件时，实际需要的只有 React 组件规范；SQL 风格指南和 API 设计文档与任务无关，却仍然占用输入 token 和上下文窗口 | course/s07_skill_loading/README.zh.md |
| p1-05..p1-07 | 启动时扫描技能文件，只把名称和描述目录放进 system prompt，正文不提前塞入 | 启动时，`SkillLoader` 扫描 `skills/*/SKILL.md`，读取 YAML frontmatter 中的 `name` 和 `description`，并把这份目录加入 system prompt | course/s07_skill_loading/README.zh.md |
| p2-02..p2-06 | 审查说明文件时先加载对应的代码审查技能 | Review README.md and load the relevant skill first ... 模型需要完整说明时，调用 `load_skill(name)` | course/s07_skill_loading/README.zh.md |
| p2-07 | 最小一版按名称查启动注册表，不把名字当作文件路径 | `name` 用于查询启动时建立的注册表，不会被当作文件路径 | course/s07_skill_loading/README.zh.md |
| p2-08 | 返回的完整手册正文作为工具结果追加到对话 | 返回的 `SKILL.md` 作为 `tool_result` 追加到消息列表 | course/s07_skill_loading/README.zh.md |
| p3-02..p3-03 | 真实 Claude Code 支持自动加载、`/skill-name` 手动调用，且自带代码审查和 `/batch` 批量改代码等现成技能 | Claude uses skills when relevant, or you can invoke one directly with `/skill-name` ... Claude Code includes a set of bundled skills, such as `/doctor`, `/code-review`, `/batch` | docs/skills.md |
| p3-03 | `/batch` 用于跨大量文件做同类批量改动 | For one big mechanical change across many files, [`/batch migrate every handler to the v2 response helpers`](https://code.claude.com/docs/en/commands#all-commands) | docs/best-practices.md |
| p3-05..p3-06 | 描述写得含糊或重叠会导致模型抽错或漏掉技能 | If descriptions are vague or overlap, Claude may load the wrong skill or miss one that would help | docs/features-overview.md |
| p3-07..p3-08 | 对有副作用的技能可设 `disable-model-invocation: true`，把简介留在上下文之外，只许用户点名触发 | Use `disable-model-invocation: true` for skills with side effects. This saves context and ensures they run only when you name them ... Set [`disable-model-invocation: true`](https://code.claude.com/docs/en/skills#control-who-invokes-a-skill) in a skill's frontmatter to keep its description out of Claude's context | docs/features-overview.md |
| p4-02 | 技能一旦加载，正文就会在后续每一轮留在上下文中持续消耗空间 | Once a skill loads, its content [stays in context across turns](#skill-content-lifecycle), so every line is a recurring token cost | docs/skills.md |

不用核的句子：p0-04..p0-05、p1-01、p1-04、p2-01、p2-09..p2-12、p3-01、p3-04、p4-01、p4-03..p4-04
