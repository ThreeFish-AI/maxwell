# 编导稿：一碰外面的软件，你又成了搬运工：给 AI 装一只通用插口

## 定位
- 一句话：看完能说出 MCP 是桌边一只通用插口，外部软件插上来自己报出工具清单、由 Harness 登记进工具单子；但对方自称只读安全不算数，真要动手照样按本地名单落批准卡。
- 开头的烦心事：电脑里的活早不用你搬了，可查外部文档、看线上部署还要你来回复制粘贴，每接一个软件还得重写一套代码。
- 交出去的那件：把跨软件手工搬运和逐个手写接入代码的苦差交给通用插口 MCP。
- 结尾留的缺口：动手的、把关的、记事的、到点喊人的全摆满同一张桌子，这么大一堆东西塞在一起不会乱套吗？
- 唯一核心「原来如此」：一种通用插口，插上就多一排工具；对方自己说安全不算数，放不放行由本地程序落批准卡说了算。
- 标题三个候选：
  1. **一碰外面的软件，你又成了搬运工：给 AI 装一只通用插口（首选）** — 陈述句，直戳搬运工痛点并点出视觉锚点「通用插口」。
  2. 为什么每接一个软件都要重写代码？桌边一只插口讲透 MCP — 问句清楚，但偏技术。
  3. 给 AI 装一只通用插口坞：插上设备就多一排工具，安全谁把关？ — 偏长。
口播里多念的英文：MCP

## 前后呼应
- 承接 s13 结尾缺口：s13 P4 队伍电脑内协作完成，但桌外的文档系统和部署平台够不着、又变回手动复制粘贴，本集 P0 直接切入搬运工现场。
- 回收 C02（埋在 s01 P0-A 在聊天窗口和终端之间复制粘贴）：p0-01..p0-03 重演同一种搬运工动作，只是从本机终端升级到外部软件，靠 MCP 彻底收尾。
- 回收 C05（埋在 s03 P1-A 安全边界归本地代码管、不靠对方自觉）并串联批准卡主线：p2-09..p2-11 与 p3-04 明确外部服务自称「只读、安全」不算数，未登记或未放行的一律落批准卡先问你。
- 铺垫 s15 悬念：p4-02..p4-04 退一步俯拍摆满整张桌子的全部道具，直接引出全景整合「装这么多不会乱套吗」。

## 分镜
| 句区间 | 主角 | 画面和镜头 | 动作踩在哪个词上 | 画面上的字 | 怎么接下一拍 |
|---|---|---|---|---|---|
| p0-01..p0-03 | 搬运指针与外部窗口 | 桌外先后推来文档页和部署后台两扇窗，指针把文字从外面复制拖进聊天窗，接着又折返去抄状态 | 「复制」指针拖文字入窗；「抄状态」指针折返去部署后台；「搬运工」指针来回折返 | 文档页、部署后台 | 接口坞从画外推到托盘边 |
| p0-04..p0-05 | 桌边通用接口坞 | 一只带通用插槽的米白接口坞从画外推到托盘边里停稳，墨底牌「MCP」弹出 | 「通用插口」接口坞推到位；「MCP」墨底牌弹出 | `MCP` | 切到没标准插口时的杂乱接法 |
| p1-01..p1-03 | 形状各异的旧接线 | 三台外部设备各牵着形状不同的奇形插头，每换一台就得拆开代码重改一遍；接着奇形插头撤出画面，弹出墨底牌「通用规矩」 | 「单独写一套」三根奇形线各自硬接；「跟着大修」一端改动整根线抖断；「通用规矩」奇形线撤走 | 逐个手写接入 | 切到装上通用接口坞的托盘 |
| p1-04..p1-07 | 通用接口坞与变长的工具单子 | 一台外接设备咔哒插进桌边接口坞，自己吐出清单；Harness 牌子往前推近，把新工具并排登记进工具单子，黑线本身稳稳转着没改 | 「自己报出」设备吐出工具清单；「Harness」牌子往前推近；「多出一排」工具单子顺着长出一排；「不用重写」黑线匀速走一圈 | `Harness`、`assemble_tool_pool` | 切回小项目的文档和部署设备 |
| p2-01..p2-02 | 刚开场的工具单子 | 小项目后台托盘上，推近工具单子：基础五项下面只多一行 `connect_mcp`；指针递进「连文档服务，查功能说明和版本号」 | 「最小一版」工具单子展开；「连外部服务」`connect_mcp` 字样垫绿底；「功能说明」气泡入窗 | `connect_mcp`、`docs` | 推近接口坞插进文档设备 |
| p2-03..p2-06 | 因果：插上文档设备才看见新工具 | 先看一秒反例：没插上时单子里没有文档工具，Claude 弹出问号；接着文档设备咔哒插进接口坞，下一轮工具单子自动多出 `mcp__docs__search` 和 `mcp__docs__get_version`，Claude 点名要用，程序跑完把结果写回对话 | 「插上」文档设备咔哒插入；「根本不知道」未插时问号停一秒；「登记进工具单子」两行带前缀工具名文字垫绿底；「写回对话」程序跑完把结果送回窗口 | `mcp__docs__search`、`mcp__docs__get_version` | 再把部署设备推到接口坞旁 |
| p2-07..p2-11 | 部署设备与批准卡把关 | 部署设备插进接口坞，单子再添「部署：看状态」和「部署：触发部署」；看状态打上墨色勾直接通过；轮到触发部署，即便设备卡片自贴「只读安全」贴纸，本地名单一查直接把「允许运行吗？」批准卡啪地砸下来拦住，指针在托盘外停住等待 | 「部署设备」设备插入；「直接过」看状态打墨色勾；「批准卡立刻落下来」触发部署弹出批准卡；「绝对不算数」设备自贴标签打墨色叉划掉；「一律先问你」批准卡稳稳压在线前 | 部署：看状态、部署：触发部署、允许运行吗？ | 镜头切到真实产品插满设备的接口坞 |
| p3-01..p3-04 | 真产品工具搜索与手动批准 | 接口坞插上多台设备，工具单子越拉越长（只留课里那四个真工具名，其余行画成色块），每件工具的厚说明书默认折在后面收起，只露工具名和服务说明；模型点中一件时才拉出那一件的完整说明；手动模式下未放行的外部工具同样落下批准卡 | 「越拉越长」工具名与色块长排展开；「早就爆了」厚说明书试塞一瞬立刻撤回；「翻哪件的全文」仅选中那一件说明书展开；「先问过你」手动模式下批准卡落下 | 名称先放、说明用到再查、允许运行吗？ | 镜头切到外部内容带风险的提醒 |
| p3-05..p3-06 | 警惕外部恶意文字 | 一段从外部文档拉回来的文字气泡中夹着一条阴影暗字，试图把 Claude 的箭头往别处拐，弹出墨底牌「只连信得过的服务」 | 「信得过」墨底牌弹出；「拐去干别的事」暗字试图拽歪箭头被停住 | 警惕外部恶意内容 | 镜头拉回到整张托盘开始缓缓后退 |
| p4-01..p4-04 | 缓缓拉远的满桌全景 | 接口坞上设备稳稳插着，指针退回托盘外；画面缓缓退远，排插、配电箱、夹子、清单、书架、抽屉、卡片盒、任务卡、取餐器、闹钟、信箱、接口坞按出场顺序依次铺满整张桌面，弹出问号牌定格 | 「交出去了」指针退回边外；「看看这张桌子」画面大幅退远；「摆满了」十二样道具按序推入到位；「乱成一团了吗」满桌道具定格 | 全系列道具同框 | 硬切片尾署源卡 |
| p4-05 | 片尾署源卡 | 桌上只剩拔下来的插头，画面层浮现四行字 | 起句四行一起露面，尾帧淡到底色 | 信源 / Learn Claude Code / `github.com/shareAI-lab/learn-claude-code` / MIT | 结束 |

## 道具
- 复用手册角色与道具：托盘、Claude 白牌、对话记录、笔记本、黑线、鼠标指针、工具单子、批准卡（`Ask`）、墨底小牌（`tag`），片尾远景客串前 12 集全部主要道具。
- 新添 2 样道具：
  1. **接口坞**（装在托盘边里的米白通用多槽插口坞；画风手册第 3 节 s14 指定道具）。
  2. **外接设备**（放在托盘边外、带统一插头的圆角小模块，分别标「文档」「部署」，插上接口坞即报出各自工具；画风手册第 3 节 s14 指定道具）。

## 边界
- **不讲什么**：按编导意见，不念工具名规范化、64 字符上限和名称冲突校验细节（`mcp__docs__search` 前缀直接放在画面上），不念 HTTP / stdio 传输协议区别，不念 OAuth 认证配置步骤。
- **容易讲错的地方**：不能把最小一版说成连了真实远程 MCP 服务——课程明确说明 `docs` 和 `deploy` 是进程内模拟 server；不能把工具执行归到模型头上——模型只点名调用，跑工具和写回对话的是 Harness 程序；也不能说外部工具标了 `readOnlyHint` 就会自动免批——未配置或手动模式下未放行的外部工具依然会先问你。
- **课程小版本与 Claude Code 真实做法的差异**：课程小版本用进程内模拟服务演示 `connect_mcp` 和每轮 `assemble_tool_pool()` 组装工具池，以及宿主侧 `MCP_HOST_POLICY` 审批名单；真实 Claude Code 通过 `claude mcp add`、`.mcp.json`、插件或账号连接器接入真实的远程 HTTP 与本地 stdio MCP 服务，默认开启 MCP Tool Search（启动只加载工具名与服务说明，完整参数 schema 延迟到需要时加载），且权限体系同样覆盖 MCP 工具。

## 出处
| 句 | 说法 | 原话 | 文件 |
|---|---|---|---|
| p0-01..p0-03 | 当你总在从别的工具里往聊天窗复制数据时，就可以用 MCP 连上让 Claude 直接读写 | Connect a server when you find yourself copying data into chat from another tool, like an issue tracker or a monitoring dashboard. Once connected, Claude can read and act on that system directly instead of working from what you paste | docs/mcp.md |
| p1-01..p1-05 | 过去每加一个外部服务就要手写工具定义和调用代码；MCP 把它拆成 server 提供列表和入口，Harness 负责连接、命名、权限检查并交给模型 | 接入文档系统和部署平台时，我们还可以继续手写 `search_docs`、`deploy_status` 和 `trigger_deploy`，但每增加一个服务，都要重新维护工具定义、参数格式和调用代码。MCP 把这部分拆成两个角色：server 提供工具列表和调用入口，Harness 负责连接、命名、权限检查，并把发现的工具交给模型 | course/s14_mcp_plugin/README.zh.md |
| p1-07 | 基础 Agent Loop 不需要改变，每轮前组装工具池 | 基础 Agent Loop 不需要改变 ... 每轮调用模型前，Harness 组装当前工具池 | course/s14_mcp_plugin/README.zh.md |
| p2-01..p2-06 | 开始时只看到五个基础工具和 connect_mcp，连接 docs 后下一轮看到 search 和 get_version，程序执行工具后结果写回 messages | 开始时，模型只看到五个基础工具和 `connect_mcp`。调用 `connect_mcp(name="docs")` 后，Harness 保存 docs client。下一轮模型调用会看到： ... mcp__docs__search ... mcp__docs__get_version ... 连接 docs server，搜索 agent hooks，并告诉我当前文档 API 版本 ... 工具执行后，结果仍作为 `tool_result` 追加到 `messages` | course/s14_mcp_plugin/README.zh.md |
| p2-07..p2-11 | 连 deploy 后 status 按宿主策略放行，trigger 需要确认；server 提供的只读提示不能当授权依据，未配置的外部工具默认需要确认 | 连接 deploy server，查看 web 服务状态，不要触发部署 ... `status` 会按宿主策略直接执行；`trigger` 需要用户确认 ... MCP server 可以提供 `readOnlyHint` 或 `destructiveHint`，但这些信息来自 server，不能直接作为授权依据 ... 未配置的外部工具默认需要用户确认；即使 description 写着 `readOnly`，也不会自动放行 | course/s14_mcp_plugin/README.zh.md |
| p3-01..p3-03 | 真实 Claude Code 可连大量外部工具，Tool Search 默认只加载工具名和服务说明，完整定义延迟到需要时加载以省上下文 | Claude Code can connect to hundreds of external tools and data sources ... Tool search keeps MCP context usage low by deferring tool definitions until Claude needs them. Only tool names and server instructions load at session start | docs/mcp.md |
| p3-04 | 真实 Claude Code 的权限规则同样覆盖 MCP 工具 | Permissions control which tools Claude Code can use and which files or domains it can access. They apply to Bash, Read, Edit, WebFetch, MCP, and other tools | docs/permissions.md |
| p3-04 | 手动模式下，设置里没预先放行的工具调用照样会先问你 | Claude still asks before tool calls that your settings don't already allow | docs/goal.md |
| p3-05..p3-06 | 连接外部服务前先确认信任，拉取外部内容可能带来提示词注入风险 | Verify you trust each server before connecting it. Servers that fetch external content can expose you to [prompt injection risk](https://code.claude.com/docs/en/security.md#protect-against-prompt-injection) | docs/mcp.md |
| p4-03..p4-04 | 把基础工具、Hooks、Skills、Context、Memory、Task、Background、Cron、Teams 和 MCP 放进同一个运行时 | s15 Integrated Harness 会把基础工具、Hooks、Skills、Context、Memory、Task、Background、Cron、Teams 和 MCP 放进同一个运行时 | course/s14_mcp_plugin/README.zh.md |

不用核的句子：p0-04..p0-05、p1-06、p4-01..p4-02
