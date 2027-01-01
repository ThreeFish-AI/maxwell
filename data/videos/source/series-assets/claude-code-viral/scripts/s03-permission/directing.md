# 编导稿：放手让 AI 改电脑前，先给它装上这三道闸

## 定位
- 一句话：看完能说出安全不能靠嘴嘱咐 AI 自觉，要靠动手前的一只三格配电箱——硬拒绝直接跳闸，规则命中弹批准卡等你点头，日常直接过；并知晓真产品默认开自动模式、沙箱需另行打开。
- 开头的烦心事：每跑一条命令都得自己盯着，怕一句「清理一下项目」手滑删掉要紧文件或整块盘。
- 交出去的那件：把逐条人眼盯防交给动手前的三道权限闸门。
- 结尾留的缺口：权限检查直接硬写进循环里，以后再添日志、存档会把那圈线塞肿。
- 唯一核心「原来如此」：安全边界靠外部代码在动手前分三格把守，硬拒绝跳闸、规则命中弹卡问你、日常放行。
- 标题三个候选：
  1. **放手让 AI 改电脑前，先给它装上这三道闸（首选）** — 陈述句，直接给出视觉锚点「三道闸」，既有紧迫感又不套问句模板。
  2. 放手让 AI 改电脑，怎么拦住它删掉整块硬盘？ — 问句有张力，留作备选。
  3. 别再靠聊天嘱咐 AI 别乱删了，真正管用的是这三道门 — 略带说教味。
口播里多念的英文：无

## 前后呼应
- 承接 s02 结尾缺口：s02 P4 留下「命令行孔敞着口、动手前没门」的隐患，本集 P0 直接引爆「清理项目」事故。
- 埋设 C05（将在 s14 P3 回收）：p1-01..p1-03 立下「边界归外部代码、不靠对方自觉」铁律，接外部服务时再次呼应。
- 道具复用：批准卡（s01 P2/P4）和拨片（s01 P4）正式担纲主角，配电箱落到那圈线上。
- 铺垫 s04 缺口：p4-03..p4-06 点出把权限检查硬塞进循环会导致后续加日志、存档把线塞肿，自然引出挂在循环外的夹子。

## 分镜
| 句区间 | 主角 | 画面和镜头 | 动作踩在哪个词上 | 画面上的字 | 怎么接下一拍 |
|---|---|---|---|---|---|
| p0-01..p0-05 | 冲向终端的删盘命令 | 笔记本摆着含 `test.txt` 的项目文件夹。指针递进「帮我清理一下项目」，`rm -rf /` 沿黑线冲向回车键，在按下去前一帧刹停，指针滑到回车键旁停住，墨底牌「三道权限闸」弹出 | 「清理一下项目」气泡落下；「删盘命令」`rm -rf /` 冲出；「差一秒」画面刹停；「三道权限闸」墨底牌弹出 | `test.txt`、`rm -rf /`、三道权限闸 | 拉开到托盘全景 |
| p1-01..p1-03 | 对话嘱咐与三格配电箱 | 窗口飘出「请千万别乱删」，Claude 点头却照样吐出删除命令穿了过去；随后三格配电箱从上方落到模型与排插之间、归入 Harness 边内 | 「嘱咐」气泡飘出；「文字」命令直接穿过气泡；「代码来守」配电箱稳稳落到位 | `Harness`、`check_permission` | 推近配电箱与黑线 |
| p1-04..p1-07 | 三格配电箱正面 | 黑线保持「问模型→跑工具→送结果」匀速走动，配电箱 1、2、3 三格编号文字依次垫绿底 | 「还没动手」镜头推近箱口；「那一圈」箭头沿黑线走一圈；「三格配电箱」三格编号依次垫绿底 | `1 拒绝`、`2 规则`、`3 问你` | 切到配电箱入口进第一条 |
| p2-01..p2-04 | 建文件通过与第一格跳闸 | `write_file` 新建 `test.txt` 滑过三格打墨色勾、笔记本生成 `test.txt`；随后 `rm -rf /` 和 `sudo` 刚进第一格，开关咔哒跳闸、第一格灯灭，卡片直接弹回 | 「临时文件」卡片过三格打墨色勾；「跳闸」开关扳下、第一格灯灭；「直接挡回」卡片弹回 | `write_file`、`test.txt`、`rm -rf /`、`sudo` | 换删 `test.txt` 进箱口 |
| p2-05..p2-09 | 扣下删文件与批准卡回传 | 用 `rm` 删 `test.txt` 过第一格，在第二格被扣住停下，第三格啪地弹出「允许运行吗？」批准卡拦停黑线；指针点拒绝，`Permission denied.` 飞回对话窗，再演示卡片重递一次照样被扣下弹卡 | 「删掉」卡进箱；「当场扣下」卡在二格停住；「批准卡」卡落在线前；「点拒绝」被拒气泡飞回；「照样拦下来」再递一次照样落卡 | `rm`、`test.txt`、允许运行吗？、`Permission denied.` | 换写文件工具写 `/etc` 进箱口 |
| p2-10..p2-11 | 越界写文件与顺序总览 | `write_file` 往 `/etc` 写文件的条子在第二格被扣下弹批准卡；随后俯拍三格箱，顺序文字「硬拒绝→查规则→问你→直接过」垫绿底 | 「写文件工具」`write_file` 标签往前推近；「撞上第二格」卡被扣下弹卡；「硬拒绝」「查规则」「问你」「直接过」四处文字依次垫绿底 | `write_file`、`/etc/`、拒绝 → 规则 → 审批 → 放行 | 镜头切到真实 Claude Code 托盘 |
| p3-01..p3-03 | 真产品规则顺序 | 拿删 `test.txt` 条子进真实产品，墨底牌依次弹出又收起：「先拒绝」「再询问」「最后放行」；命中拒绝规则直接弹回，后面更细的放行字条不起作用 | 「先拒绝」「再询问」「最后才放行」墨底牌依次弹出收起；「过不去」卡片弹回 | 先拒绝 / 再询问 / 最后放行 | 镜头移到模式拨片 |
| p3-04..p3-06 | 默认自动模式与手动开沙箱 | 复用第一集拨片，默认停在「自动」，旁边亮出墨底牌「后台模型审查」，条子不弹卡直接走过；指针把拨片拨到「手动」，批准卡这才落下；最后笔记本旁弹出墨底牌「系统沙箱（需手动开启）」 | 「自动模式」拨片停在自动；「不弹卡」批准卡保持抬起；「手动模式」指针拨到手动、批准卡落下；「系统沙箱」墨底牌弹出后收起 | 自动模式 / 手动模式 / 系统沙箱 | 切回最小版配电箱第一格 |
| p3-07..p3-09 | 字面清单绕过演示 | 推近最小版第一格字面表，`rm -rf /` 被跳闸弹回，把其中两个字母调换顺序的色块卡滑过第一格，到第二格才被扣下弹卡；指针停在托盘外 | 「死字面」清单滚动几个词；「调个顺序」两个字母互换后滑过第一格；「全押在」指针停在托盘外 | `rm -rf /`、字面绕过色块 | 拉回托盘全景 |
| p4-01..p4-02 | 退回边外的指针 | 配电箱稳稳守门，指针退到托盘外，只在批准卡弹出时伸手点一下 | 「不用再」指针退回边外；「弹卡等你」批准卡弹出、指针轻点 | 三道闸接管 | 镜头贴近主循环黑线 |
| p4-03..p4-06 | 塞肿的黑线 | 权限检查嵌在黑线里，接着「记日志」「自动存档」「提醒」三块小牌硬挤进黑线皮里，黑线鼓包拧在一起定格 | 「硬写进」代码行挤入线皮；「记日志」「自动存档」小牌塞进线里；「认不出来了」黑线鼓包打结定格 | `log`、`git add` | 硬切片尾署源卡 |
| p4-07 | 片尾署源卡 | 桌上只剩拔下来的插头，画面层浮现四行字 | 起句四行一起露面，尾帧淡到底色 | 信源 / Learn Claude Code / `github.com/shareAI-lab/learn-claude-code` / MIT | 结束 |

## 道具
- 复用手册角色与道具：托盘、Claude 白牌、对话记录、笔记本、黑线、鼠标指针、五孔排插、批准卡（`Ask`）、三格配电箱（`breaker`）、拨片（自 s01 P4 共用）、墨底小牌（`tag`）。
- 新添 0 样道具（画风手册第 3 节标明 s03 道具已齐）。

## 边界
- **不讲什么**：不展开配置文件里的规则通配符写法，不展开企业托管策略，不提前讲 Hooks 如何接管权限（留给 s04）。
- **容易讲错的地方**：不能把最小一版的 `DENY_LIST` 说成挡得住一切的安全边界（实测 `rm -rf /` 写成 `rm -fr /` 就会滑过第一格）；最小一版里检查越界路径的规则只管三个文件工具，不管 `bash` 里的普通命令；不能说真实 Claude Code 默认全弹卡（v2.1.283 起终端和 VS Code 默认起始模式是 `auto`，由后台分类器把关）；系统沙箱也不是默认自带，需要用户自行开启。
- **课程小版本与 Claude Code 真实做法的差异**：课程小版本只有字面硬拒绝表 + 两条示例规则 + 终端确认，没命中就默认放行；真实 Claude Code 按 `deny → ask → allow` 顺序求值（顺序优先于细粒度），提供 `auto`（新版默认）、`default`（Manual）、`acceptEdits`、`plan`、`dontAsk`、`bypassPermissions` 六种模式，且另有需要开启的操作系统级沙箱（Sandboxing）隔离命令的文件与网络访问。

## 出处
| 句 | 说法 | 原话 | 文件 |
|---|---|---|---|
| p0-02 | bash 不受限时，清理项目可能触发删盘命令 | bash 不受限制。让它"清理一下项目"，可能执行 `rm -rf /` | course/s03_permission/README.zh.md |
| p1-02..p1-03 | 安全边界由外部代码负责，提示词不能改写权限规则 | Permission rules are enforced by Claude Code, not by the model. Instructions in your prompt or `CLAUDE.md` shape what Claude tries to do, but they don't change these rules | docs/permissions.md |
| p1-04..p1-07 | 权限判断插在工具执行前，三道闸依次过 | 安全边界由代码负责，判断发生在工具执行之前 ... 每个工具调用依次经过三道闸门 | course/s03_permission/README.zh.md |
| p2-02 | 当前目录新建测试文件直接通过 | Create a file called test.txt in the current directory（应该直接通过） ... 三道都没命中 → 直接执行 | course/s03_permission/README.zh.md |
| p2-03..p2-04 | 第一格硬拒绝清单，命中直接拒绝不执行 | 1. 拒绝列表 ... 永远禁止的操作（`rm -rf /`、`sudo`） ... 直接拒绝，不执行 | course/s03_permission/README.zh.md |
| p2-05..p2-09 | 删临时文件命中规则，暂停等审批，拒绝则把拒信写回对话结果，下次仍经权限判断 | Delete the file test.txt ... 闸门 2 命中后，暂停等用户确认 ... 用户决定允许或拒绝 ... results.append({... "content": "Permission denied."}) | course/s03_permission/README.zh.md |
| p2-10 | 文件工具写工作区外路径命中规则匹配触发审批 | Try to write a file to /etc/something ... "tools": ["read_file", "write_file", "edit_file"] ... Access outside workspace | course/s03_permission/README.zh.md |
| p2-11 | 顺序为硬拒绝优先、规则询问次之、都没命中就放行 | 硬拒绝优先，软询问次之，都没命中就放行 | course/s03_permission/README.zh.md |
| p3-02..p3-03 | 规则按 deny、ask、allow 顺序求值，allow 盖不住 deny | Rules are evaluated in order: deny, then ask, then allow. The first match in that order determines the outcome, and rule specificity doesn't change the order ... An allow rule can't carve an exception out of a deny rule | docs/permissions.md |
| p3-04..p3-05 | 新版默认以自动模式启动，由后台分类器审操作平时不弹卡；手动模式才在改文件和跑命令前询问 | Auto mode lets Claude execute without routine permission prompts. A classifier model reviews actions before they run ... With Claude Code v2.1.283 or later, auto mode is the [built-in starting permission mode](#which-mode-a-session-starts-in) for interactive terminal and VS Code sessions ... In Manual mode, Claude Code stops and asks you before most actions that edit files, run shell commands, or reach the network | docs/permission-modes.md |
| p3-06 | 要给命令加系统级文件和网络限制，需要自己开启系统沙箱 | To add operating system limits on sandboxed shell commands, [enable the sandbox](https://code.claude.com/docs/en/sandbox-setup.md#get-started) | docs/permissions.md |
| p3-07..p3-08 | 最小一版拒绝表只是简单字符串匹配，不能算完整安全边界 | 这张表使用简单字符串匹配来说明权限闸门的位置，不能视为完整的安全边界 ... "rm -rf /" ... if pattern in command: | course/s03_permission/README.zh.md |
| p4-04..p4-06 | 权限硬编码在循环里，继续加日志和自动提交会让循环膨胀 | 当前权限检查每次都在循环里硬编码 `check_permission()`。如果我想在每次工具执行前后加日志？如果想在某些操作后自动触发 git commit？这些扩展逻辑散落在 loop 里，循环很快就会膨胀 | course/s03_permission/README.zh.md |

不用核的句子：p0-01、p0-03..p0-05、p1-01、p2-01、p3-01、p3-09、p4-01..p4-03
