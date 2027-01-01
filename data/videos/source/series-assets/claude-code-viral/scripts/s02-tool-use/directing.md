# 编导稿：一条命令什么都能干，Claude Code 为什么还要配专用工具？

## 定位
- 一句话：看完能说出专用工具不是多出新本事，而是省掉命令行翻译、让人和程序一眼看懂要动哪；加新工具只往排插和对照表里添一行，循环不动。
- 开头的烦心事：模型把读改文件拼成挤满引号斜杠的长命令，文件名埋在末尾看不懂要动哪，拼错还得白跑一趟。
- 交出去的那件：把晦涩的命令行翻译交给清清楚楚的专用工具和查表分派。
- 结尾留的缺口：四个文件工具守住了当前文件夹，但最边上的命令行孔还敞着，动手前没人拦危险命令。
- 唯一核心「原来如此」：专用工具没添超能力，改的是说话方式；循环里只把硬跑命令换成查表，在线尾接一只排插就能一路扩。
- 标题三个候选：
  1. **一条命令什么都能干，Claude Code 为什么还要配专用工具？（首选）** — 反直觉提问直接戳中观众好奇，也不把课程最小一版的数量安到真产品头上。
  2. 两张条子看懂 Claude Code 工具箱：排插一接，循环不动 — 信息全但节奏略平。
  3. 别再让 AI 硬拼命令行了，这批专用工具怎么装进循环里 — 偏教程味，少了眼前悬念。
口播里多念的英文：无

## 前后呼应
- 回收 C01（埋在 s01 P4-A「循环不用改，往外面加就行」）：p2-02、p2-10 用五孔排插第一次把「循环不动、往外接零件」演实。
- 延续项目线：从 s01 只有 `hello.py` 和 `notes.txt` 的文件夹出发，p3-01..p3-08 先扫目录、读出 `Hello World` 再精准替换，并新建 `test.py`。
- 道具衔接：工具单子在 s01 P4-A 曾从一行长到五行，p2-04..p2-08 交代这五行怎么长出来。
- 铺垫 s03 缺口：p4-04..p4-06 点出命令行孔敞口且能碰整台电脑，引出动手前的权限闸门。

## 分镜
| 句区间 | 主角 | 画面和镜头 | 动作踩在哪个词上 | 画面上的字 | 怎么接下一拍 |
|---|---|---|---|---|---|
| p0-01..p0-03 | 第一张命令条子 | 俯拍桌面第一张条子，挤满带引号和斜杠的 `sed` 替换命令，`hello.py` 埋在最末尾；指针顺着字移过去，停在末尾 | 「两张条子」第一张条子滑入；「挤成团」镜头推近引号斜杠；「找半天」指针慢慢移到末尾的 `hello.py` | `sed`、`hello.py` | 第一张条子滑出，第二张滑入 |
| p0-04..p0-05 | 第二张专用条子 | 第二张条子滑到桌中，干干净净三行：`path`、`old_text`、`new_text` 依次垫绿；末尾弹出墨底问号牌「专用工具」 | 「只有三行」三行依次垫上绿底；「专用工具」墨底牌弹出 | `path`、`old_text`、`new_text`、专用工具 | 切回只剩命令行插头的托盘 |
| p1-01..p1-05 | 命令行拼错与报错弹回 | 托盘里只接一根 `bash`。模型吐出的读和改操作硬拧成 `cat` 和 `sed`；一条少引号的命令在终端停住，卡片弹回对话窗，翻牌计数器跳多一格，模型再试一趟 | 「翻成命令」气泡变成 `cat`；「替换符号」变成 `sed`；「跑错」命令卡撞终端弹回；「送回对话」报错文字沿线飞回窗口；「白跑了」翻牌计数器多翻一格 | `cat`、`sed`、`Error` | 镜头移到黑线上那团命令字 |
| p1-06..p1-11 | 灰块命令串切换清晰条子 | 先看 `bash` 长串命令盖着一整块灰影，指针停在托盘外不动，Harness 牌子弹出问号；接着灰块撤走，换上 `edit_file` 条子，操作名和路径依次垫绿 | 「犯难」指针停在托盘外；「看不清」读和删两条命令糊成同款灰块；「清清楚楚」换上 `edit_file` 条子，三栏垫绿 | `Harness`、`bash`、`edit_file`、`path` | 镜头贴近黑线末端 |
| p2-01..p2-05 | 五孔排插 | 镜头先扫过整圈黑线（问模型→跑工具→送结果），再贴到末端拆掉直连插头换上五孔排插；工具单子从一行长到五行，五个插头逐一插进孔里 | 「这圈循环」箭头沿黑线亮一圈；「五孔排插」排插卡到位；「读文件」「写文件」「改文件」「找文件」四只新插头依次插入 | `bash`、`read_file`、`write_file`、`edit_file`、`glob` | 切到线皮代码与工具单子 |
| p2-06..p2-10 | 线皮查表与两张表添一行 | 先推近线皮代码高亮查表那一行 `TOOL_HANDLERS[block.name]`；再依次展示工具单子 `TOOLS` 添一行、对照表 `TOOL_HANDLERS` 添一行；最后拉远看黑线稳稳亮着 | 「只换掉一行」线皮高亮查表行；「两件事」数字牌 1、2 依次弹；「工具单子」`TOOLS` 添一行；「对照表」`TOOL_HANDLERS` 添一行；「多插一个头」拉远看黑线稳稳不动 | `TOOLS`、`TOOL_HANDLERS` | 切回小项目文件夹与对话窗 |
| p3-01..p3-04 | 找文件与读文件接力 | 指针把请求放进对话窗。Claude 先用 `glob` 扫出 `hello.py`、`README.md`；再用 `read_file` 打开 `hello.py`，文件里 `Hello, World!` 垫绿底 | 「小项目」桌面露出文件夹；「扫了一圈」`glob` 孔往前推近、文件名弹齐；「读开主文件」`read_file` 孔往前推近；「Hello World」那行字垫上绿底 | `glob`、`read_file`、`hello.py`、`Hello, World!` | 保持绿底原文，推近改文件条子 |
| p3-05..p3-09 | 先读后改与同轮建测试 | 猜测反例停住一秒再弹回：`old_text` 写错撞终端弹回；再还原垫绿底的原文，`edit_file` 精准换字，同一轮 `write_file` 建好 `test.py`，两张结果卡按序飞回对话窗 | 「先读了一遍」`hello.py` 垫绿底留在旁；「猜错就改不成」错字条子停一秒弹回；「稳稳换掉」原文换成中文；「也建好」`test.py` 落桌；「按顺序」两张结果卡排成一列飞回窗口 | `edit_file`、`write_file`、`test.py` | 镜头退半步，展开真实产品工具箱 |
| p3-10..p3-12 | 真产品能力小牌与唯一匹配 | 墨底小牌逐块弹出又收起：先弹「联网查资料」，收起后弹「停下来问你」；随后推近改文件卡片，文件里两处相同旧字同时亮起，卡片停住弹回 | 「联网查资料」第一块小牌弹出后收起；「停下来问你」第二块小牌弹出后收起；「出现两处」两行同字同时垫绿；「不动手」条子停住弹回 | 联网查资料、停下来问你、唯一匹配 | 切回五孔排插近景 |
| p4-01..p4-03 | 文件夹墨色虚线护栏 | 排插前四个孔外圈出一道写着「当前文件夹」的墨色虚线框，一张越界路径卡撞上框边直接弹回 | 「看懂」清晰条子排齐；「护栏」墨色虚线框围住前四个孔；「当场挡回」越界路径弹回 | `safe_path`、当前文件夹 | 镜头移到第五个孤零零的插孔 |
| p4-04..p4-06 | 敞口的命令行孔 | 第五个 `bash` 孔四周没有任何框，一条删除命令探出孔口滑向笔记本；批准卡位只剩虚线，指针停在托盘外 | 「最边上」推近第五孔；「敞着口」四周空无一物；「整台电脑」命令滑向笔记本；「不能空着」批准卡虚线框闪亮定格 | `bash` | 硬切片尾署源卡 |
| p4-07 | 片尾署源卡 | 桌上只剩拔下来的插头，画面层浮现四行字 | 起句四行一起露面，尾帧淡到底色 | 信源 / Learn Claude Code / `github.com/shareAI-lab/learn-claude-code` / MIT | 结束 |

## 道具
- 复用手册角色与道具：托盘、Claude 白牌、对话记录、笔记本、黑线、鼠标指针、工具单子（自 s01 延续）、翻牌计数器、墨底小牌（`tag`）。
- 新添 1 样道具：**五孔排插**（米白倒圆机身，前四孔围着墨色虚线框、第五孔敞口；画风手册第 3 节 s02 指定意象，一眼说明「线不动、插头可扩展」）。

## 边界
- **不讲什么**：不展开权限规则（留给 s03），不展开 JSON Schema 语法细节，不讲默认关闭需要另装插件的代码智能（LSP）工具。
- **容易讲错的地方**：不能把最小一版的「五个工具」说成 Claude Code 的总数（官方文档内置工具表列有几十个）；不能说「不先读文件就绝对改不了」（课程代码只查原文是否存在，新模型在无需审批读文件时也可直接编辑）；报错本来会回传给模型自己重试，不用人手动修命令。
- **课程小版本与 Claude Code 真实做法的差异**：课程最小一版配 5 个工具（`bash`、`read_file`、`write_file`、`edit_file`、`glob`）；真实 Claude Code 内置工具多得多，涵盖文件操作、搜索、执行、联网（`WebSearch`/`WebFetch`）和向你提问（`AskUserQuestion`）等，而代码智能需另装插件才激活，且在 macOS/Linux/WSL 上默认不直接放 `Glob`/`Grep` 工具；另外真实 `Edit` 要求 `old_string` 必须精确且唯一匹配，出现多处未指定全替换就拒绝修改。

## 出处
| 句 | 说法 | 原话 | 文件 |
|---|---|---|---|
| p1-01..p1-04 | 只有 bash 时读写改都要翻译成 shell 命令，容易在引号和转义上出错 | 读文件要 `cat`，写文件要 `echo "..." > file.py`，改文件要 `sed` ... 调用带有 `path` 参数的 `read_file` 时，模型不必把意图翻译成 shell 语法，因此能减少引号和转义错误 | course/s02_tool_use/README.zh.md |
| p1-05 | 工具报错会作为结果回到对话，由模型决定下一步 | return f"Error: {e}" ... messages.append({"role": "user", "content": results}) | course/s02_tool_use/code.py |
| p1-07..p1-09 | 命令行是一条不透明的字符串，专用工具给出具名操作和结构化参数 | Harness 看到的也不再是一整条不透明的命令字符串，而是具名操作和结构化参数 | course/s02_tool_use/README.zh.md |
| p1-10..p1-11 | 专用工具没有增加原始能力，改善的是模型与 Harness 之间的接口 | 这些工具没有给 Agent 增加新的原始能力——同样的操作 Bash 都能完成。它们改善的是模型与 Harness 之间的接口 | course/s02_tool_use/README.zh.md |
| p2-02..p2-05 | 循环基本保留，最小版从 1 个扩成 5 个工具 | s01 的循环完全保留 ... s02 加到 5 个 ... bash ... read_file ... write_file ... edit_file ... glob | course/s02_tool_use/README.zh.md |
| p2-06..p2-10 | 循环里只把硬编码换成查表，加工具只做定义工具和注册分派表两件事，循环不变 | 从硬编码 run_bash 变成查表 ... 给 Agent 加一个工具只需要做两件事：1. **定义工具**：在 `TOOLS` 数组里加一条描述 2. **注册处理函数**：在 `TOOL_HANDLERS` 字典里加一个映射 ... 循环不变 | course/s02_tool_use/README.zh.md |
| p3-03..p3-04 | 找所有 Python 文件并读文件内容 | Find all Python files in this directory ... Read file contents | course/s02_tool_use/README.zh.md |
| p3-06..p3-07 | 改文件要求旧文本在文件里存在才能替换 | Replace text in file once ... if old_text not in text: return "Error: text not found" | course/s02_tool_use/README.zh.md |
| p3-08..p3-09 | 模型可一次返回多个工具调用，按原始顺序逐个执行 | 模型经常一次返回多个 tool_use ... 这些调用按照 `response.content` 中的原始顺序逐个执行 | course/s02_tool_use/README.zh.md |
| p3-10..p3-11 | Claude Code 内置工具多得多，支持联网查资料和向用户发问 | Search the web, fetch documentation ... Claude also has tools for spawning subagents, asking you questions | docs/how-claude-code-works.md |
| p3-12 | 真实 Edit 工具要求旧文本在文件里必须恰好出现一次，否则不动手 | `old_string` must appear exactly once. When it appears more than once, Claude either supplies a longer string with enough surrounding context to pin down one occurrence, or sets `replace_all: true` | docs/tools-reference.md |
| p4-02..p4-03 | 文件工具受路径护栏保护，越出工作区会报错拦截 | def safe_path ... if not path.is_relative_to(WORKDIR): ... Path escapes workspace | course/s02_tool_use/code.py |
| p4-04..p4-05 | 文件工具有保护，但命令行不受工作区路径限制 | file tools 受 `safe_path` 保护，但 bash 不受限制，`rm -rf /` 还是能跑 | course/s02_tool_use/README.zh.md |

不用核的句子：p0-01..p0-05、p1-06、p2-01、p3-01..p3-02、p3-05、p4-01、p4-06
