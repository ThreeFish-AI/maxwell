# s01-agent-loop 第三件活：开头三处瑕疵和全片同类压盖

任务 task_73330db6ad9e（dispatch ctx_6a3b249251e0）。结论：开头三处和全片查出来的同类压盖都修了，已推到 `s01-viral`，CI 全绿；没有重渲、没有终渲、字幕、交付、合并，没跑 `loop.py judge`。

## 做了什么

- 新的头 `ec9a2c56e535ab2d862a3b849d7cada09d6876b4`，两个提交：`89518ff` 修画面，`ec9a2c5` 文档。PR #27 干净、可合并，标题改成「feat(Video): Claude Code 爆款科普第一集：内容层过审，制作层到中英 1080p 草渲，草渲审出的画面瑕疵已修（待终渲）」，正文同步。
- CI：https://github.com/ThreeFish-AI/maxwell/actions/runs/52668060070 ，改了哪块、公开扫描、全部通过三项通过，其余几格按路径跳过。
- 冻结骨架一个字没动（`verify_skeleton.py --strict` 提到这一集 0 行）。逐字稿口播、配音、分镜的口播内容没动。

### 开头三处：根因和修法

| 处 | 根因 | 修法 |
|---|---|---|
| (1) 英文顶栏第一格截成「The Enter…」 | 英文幕标题太长，不是签宽、字号。标题的源头是 `script/narration.en.md` 第 5 行的幕标题，`build` 每次从它重写 `chapters.json`，手改会被冲掉。「The Enter Key」文字宽 138px，P0 那格去掉左右内边距只有 117px | 幕标题改成 `## P0 Enter Key`，重跑 build，`4C-translation.md`、`5-prose-review.md` 两处引用对齐。中文幕标题和别的幕不动；57 句口播不动，脚本点头只记句不记幕标题，不受影响 |
| (2) 「assistant」被命令卡压掉下沿 | `stage.tsx` 的 `Opening` 里标签 `marginTop: 24` 太大，字底比卡片顶边低约 3px。不是行距 | `marginTop` 改成 12，字底离卡片顶边约 8px。P0、P1、P4 共用这一处，一起修好 |
| (3) 顶栏白块压首字 | 冻结骨架 `ChapterProgress.tsx` 的双色裁切：亮填充从段左缘往右扫、扫过的字翻成深色，幕头那一小块正好落在 14px 左内边距和首字上。任务书猜的签宽、字号、内边距、落点换算、行距都不是 | 骨架不动，集内新增 `video/src/components/ChapterRule.tsx`，注一条随帧变的 CSS：用 `:has()` 认出当前幕的段，把已填区挪到段底、高 3px；幕尾 16 帧长回整块，接上骨架「播过的幕是整段亮块」。五个场景的根节点各挂一次。幕界和片尾留白都核过，没有跳变 |

### 全片同类问题

查法：临时的页面内探针（不入库，交回前已删），中英各 182 帧（每句 20%、50%、80%，加每幕首末帧），量出画、省略号截断、容器裁切、文字互相压、被底块盖住五类。修前中文 96 类、英文 134 类，修后各 49 类。剩下的见「还剩什么」。

真问题修了九处：

| 幕 | 问题 | 修法 |
|---|---|---|
| P0 | 命令卡飞走后手被挪到画外一点 `(44, 26)`、胳膊却没收，16px 白线从肩膀画到画面左上角，横穿聊天窗口，手的圆点压在顶栏首字上（zh 第 224 帧、en 第 220 帧） | 胳膊分两段可见：伸向命令卡；从回车键到结果。命令卡和结果在路上飞的时候胳膊是 0，手在看不见的时候挪到下一个起点。结果落点挪到终端三行结果下方，胳膊不再斜穿终端里的字 |
| P0 | 手圆压住命令末尾的 `*.py` 和光标 | 抓握点挪到命令卡右下角 `(568, 444)` |
| P0 | 按回车时胳膊横穿键帽，「Enter」被盖掉四成。草渲里就有，之前的抽帧没抽到那一瞬，这次探针抓出来的 | 落点从键帽里的 `(1750, 716)` 改到键帽上沿 `(1690, 636)`，手指从上面按，胳膊从终端和键帽之间过去 |
| P1 | 搬命令时手圆压住命令卡开头的 `$`（en 第 1100 帧最明显） | `carried()` 的 `reach`：命令卡 150 改 180，结果包 110 改 150 |
| P2 | 「第二轮 / turn 2」名牌夹在「没有调用」信号牌和回答卡之间，只露出一条边，p2-20 到 p2-22 三句里一直如此 | 骑到回答卡上沿、信号牌右边；挪进信号层，p2-23 推近时跟着压暗 |
| P2 | 结果包回飞时橙色数据点压在包自己的字上 | 包飞行期间不画数据点（2-C、2-E 两处） |
| P4 | 核查卡闪现时「第三方分析」被画面右边切掉，zh 切 2px、en 切 72px | 闪现整体左移 100px |
| P4 | 「临时目录」角标写的是 `left: 18, top: -18`，本意相对目录卡，可它在铺满一帧的层里，跑到了整帧左上角 | 改按 `DIR` 定位并右对齐，骑在目录卡右上角（左上角会盖住窗口标题）；目录卡下移 16px 让开「返回结果」框 |
| P4 | 英文「no permission system」被目录卡盖住约 75px（按字宽估的） | 「一个工具」「没有权限系统」两个角标挪到回路左下角，和左上角的「教学版」排成一列，右下整块让给目录卡 |

### 验证

- `tsc --noEmit` 退出码 0；运动层测试 15 过 0 败；视觉层测试 14 过 0 败。
- `pipeline.py check --check-scenes --check-motion`：中文「57 句 / 18 镜，FAIL 0 · WARN 0」，英文「FAIL 0 · WARN 0，画面 i18n 扫描 0 处」。
- `pipeline.py qa --check`：五幕逐幕、末 6 句、beat 头部，中英各一遍，全部 FAIL 0 · WARN 0。跑在修前的那一版草渲上，这一轮按约定没有重渲。
- `check_series.py`、`verify_skeleton.py --strict`：提到这一集 0 行。
- 目检：中英两版首帧、每幕首帧和末帧共 24 张，加幕界前后各一帧、片尾留白的帧，以及每一处修后的静帧。顶栏五种状态（幕头、幕尾收口、播过的幕、下一幕开头、片尾）按原分辨率看过。
- `public_check.py` 两遍：diff 对 origin/main 扫 126 份、PR 标题正文扫 3 份，都没有命中。
- 协调者的验收脚本 `check.py`（我没动它）：在 `ec9a2c5` 上 24 项全过，日志在 `.temp/check-r4.log`。

## 发现了什么

- 现有的两版草渲是修画面之前渲的，不含这些修复。`pipeline.py status`：⑨ 两版草渲都标「输入已更新」，草渲点头「还没点头，终渲会被拦」。终渲前要先重出草渲、点头。
- ⑦ 两版配音也标了「输入已更新」。两份 `narration*.json` 重跑 build 以后内容没变（git 里没有改动），应是修改时间刷新造成的，这是推断。
- 探针三个坑记在 I-299：子组件的 layout effect 量早了（要用 `delayRender` 加 `setTimeout(0)`）；盖住判定不能靠命中测试；CSS 缩放的元素按未缩放字号估墨迹盒会大一倍。第三条这轮没修，所以带缩放的画面（P4 核查卡闪现）那一带的「文字互相压」不可信，靠目检补的。要收成正式工具得走 vibe-video 的 RSI，我没动技能。
- 模型：会话记录里 1328 条 assistant 消息的 `model` 全是 `glm-5.4`，没有别的值；派活配置写的是 `claude-opus-5-6`。

## 还剩什么

没修、定性为设计内的四类（重出草渲后可以再看一眼）：

- p2-23 推近菱形时，两侧文字放大出画，从字幕和顶栏底下穿过。分镜写的是「镜头往菱形推近，其余压暗」，压到 0.3，持续约 1.3 秒。
- p4-06 署源卡盖住压暗到 0.14 的回路图。
- p2-09 新回答卡整张盖住旧回答卡。
- p2-19 缩到角上的第一张回答卡里，`tool_use` 和命令行挨得近（约 4px 间隙），没压到。

这次布局改动里最大的一处是 P4 两个边界角标换了位置（原来挂在回路右缘，现在在左下角）。不这么挪的话，英文那条标签在同一行放不下：标签从 x≈1085 起，到目录卡左缘（1290）只剩 205px，标签本身宽约 279px。

终渲、字幕、交付、合并都没做。

## 静帧

都在 `.temp/fix-before-after/`：

- p0-01 修前修后（同一帧，50% 处）：`p0-grab-zh-147-before.png` 对 `p0-01-zh-after.png`；`p0-grab-en-144-before.png` 对 `p0-01-en-after.png`。`p0-01-zh-before.png`、`p0-01-en-before.png` 是 qa 原来那张句首帧。
- P0 一段：`after-p0-sequence-zh-140-172-196-204.png`（伸手、落到键上、按回车、接结果），`p0-press-enter-zh-196-after.png`，`p0-press-enter-en-196-after.png`，`p0-take-result-zh-204-after.png`。
- P1 搬运：`before-crop-p1-carry.png`，`p1-carry-zh-1264-after.png`，`p1-carry-en-1100-after.png`。
- P2：`before-crops-p2-turn2-tag-and-p4-review-flash.png`，`p2-turn2-zh-4388-after.png`，`p2-turn2-en-4161-after.png`，`before-crop-p2-packet-dot.png`。
- P4：`p4-review-flash-zh-7581-after.png`，`p4-review-flash-en-7183-after.png`，`before-crops-p4-dir-card-and-permission-tag.png`，`p4-dir-card-zh-7846-after.png`，`p4-dir-card-en-7409-after.png`。
- 顶栏和目检：`topbar-zh-boundary.png`（幕头、幕尾收口、下一幕开头），`topbar-zh-late-and-tail.png`，`eye-zh-1..3.png`，`eye-en-1..3.png`（首帧、每幕首末帧、末帧）。
- 探针结果：`audit-before-zh-summary.txt`、`audit-before-en-summary.txt`、`audit-after-zh-summary.txt`、`audit-after-en-summary.txt`。探针源码和驱动脚本留在 `.temp/audit-probe/`。
