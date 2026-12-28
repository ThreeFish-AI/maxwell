# 用 Bot 替代 Negentropy 工程：方案和进度

更新到 2026-12-29 07:30。长名单在[附件](replace-negentropy-附件.md)。

## 1. 结论：迁移结案，旧仓和旧库先不动

**三条完成条件都满足，迁移这件结案。** 封旧仓、删旧库另记一件，等你发话。

| 完成条件 | 怎么过的 |
|---|---|
| 挡住旧仓，精读、Wiki、PDF 转换、检索照样能用 | 主线 `001309214` 上跑过：语料 26、精读 80、踩坑 268，30 道检索题全进前三，精读里 348 条链接都在，真装的转换环境收 PDF（前 3 页）和网页都入得了库 |
| Wiki 从家目录上线过一次 | 12-28 13:37 上线，231 页核过一致，原网址没断、60 个跳转。能退回上一版，退回先问你 |
| 旧库的备份试还原过 | 整库备份试还原过，本机这份核对全对 |

六个技能在别的仓库也用得上了，12-28 做完：架构图和说明是 [#15](https://github.com/ThreeFish-AI/maxwell/pull/15)，22:09 合；技能是 [#18](https://github.com/ThreeFish-AI/maxwell/pull/18)，23:36 合。派活时自动把六个技能链进 worker 的工作区。

脚本里剩下的九条小事也一次改完了：[#19](https://github.com/ThreeFish-AI/maxwell/pull/19)，12-29 07:24 合，「脚本」那格的上限放到 25 分钟（主人点了头）也在里面。

## 2. 另记的一件：封旧仓、删旧库

事项是「封存旧仓 negentropy、删掉旧库（等你发话）」。旧仓旧库现在都不动。

| 做什么 | 动手前先定 | 怎么退回 |
|---|---|---|
| **封旧仓**：停 4 个定时，处理 3 个开着的 Issue，归档 | 只归档，还是归档加转私有；没做完的视频接不接着做；备案表 14 项的去向 | 能解除归档；转了私有，星标回不来。归档后能不能再改公开或私有，GitHub 文档没写 |
| **删旧库**：删库、清残留 | 删不删（单独问你）；先看同一个数据库服务里别的库 | 删库退不回来，只能靠备份 |

- **只归档、保持公开**：链接和主页图表照旧，归档以后内容改不了。
- **归档加转私有**：旧内容不再公开。代价是 maxwell 里两千多处旧仓网址别人打不开（`001309214` 上数的），主页每月的图表刷新会停，11 个星标清零。

## 3. 定下来的做法

**你定的：**

- **派活**：worker 默认 Claude Code 加 Sonnet 5.6 加 max。活都派给 worker，做完开 PR，我评审，认可了再请你许可合并；不拆成一堆收不了口的小件。
- **家目录是正本，maxwell 公开存一份历史和备份。**
- **除视频外的内容都进 maxwell，分批推**：原文、文章、踩坑记录、网站、说明、转换程序、`data/` 走 PR。原始记录（日志、补丁、判定记录）可以公开。推之前扫密钥和公司词，命中就拦下、列给你看。
- **视频按 vibe-video 的规则放 `~/Documents/video/`**。`data/videos/` 里的成片和配音拷贝先留着，不进仓库；文稿、分镜、画面源码进。
- **视频能力只认 vibe-video**，旧片原样放在 `data/videos/`。
- **站名是 Maxwell Wiki**，左上角图标是你的「7C 同心解调」。
- **原文放全文**，Wiki 照着来。

**我提的**（要改就说）：

- **网址一个不断**：精读仍在 `/negentropy/research/…`（前缀是我留着没动的），线上 194 个网址都打得开，对不上的 60 个旧网址跳到最接近的新页。
- **发布前核对**：`docs/` 跟 maxwell 上已推送的不一致就不发。
- **在售的书不放全文**：两本只放摘要和链接。
- **不带旧提交历史**，搬来的文件在 maxwell 里从头计历史。
- **依赖不装在家里。** 新片渲染的依赖装哪儿还没定，我建议装在家外的临时目录。

## 4. 会丢什么

- **旧系统的说明内容**：原文只能在旧仓里看。
- **图**：不搬的图和图源 1,364 个、472 MB。旧片工程按路径引用 172 张，其中 80 张（64 MB）不搬，改旧片时从旧仓取。
- **10 集没收尾的视频和一个实拍项目**：self-evolution 4 集、context-layer 3 集、agent-infra 3 集，实拍文字稿从 10-10 起等你审。源文件在 `data/videos/source/`，封存不影响接着做。
- **转换程序的 3 个工作流和 PyPI 发版**：归档后就停。只搬了自动测试，以后从 maxwell 装。
- **别的仓库指过来的链接**：能改的 5 处转私有才改，1 处改不了（那个仓库已归档）；vibe-video 的 56 处已改完。
- **备案表里「留在原仓」的 14 项**：要重新定去向，建议在附件。

## 5. 没把握的

- 转换程序的 Marker、MinerU、OpenDataLoader 引擎和 `smart` 模式没真转出过结果。
- 视频成片和配音不进仓库，只在这台电脑上。另有几百份扣下的文件和各种备份也只在这台电脑上，没有第二份。

## 6. 要你拍板的

**现在没有等你答的题。**

### 以后要问的

| 什么时候 | 问什么 |
|---|---|
| 带图的 PR 也能过扫描、「脚本」那格不再排不上或超时以后 | 自动检查的「全部通过」要不要设成合并前必过 |
| 做第一集新片时 | 渲染依赖装哪儿 |
| 你发话封存旧仓、删旧库时 | 第 2 节「动手前先定」的几件 |

## 7. 做完的

| 事 | 结果 |
|---|---|
| maxwell 转公开 | 12-27 公开。[#4](https://github.com/ThreeFish-AI/maxwell/pull/4) 网站程序，[#6](https://github.com/ThreeFish-AI/maxwell/pull/6) 26 份原文（两本在售的书只放摘要） |
| 精读和踩坑记录 | [#2](https://github.com/ThreeFish-AI/maxwell/pull/2) 79 篇精读和图，[#7](https://github.com/ThreeFish-AI/maxwell/pull/7) 踩坑记录 268 条 |
| 网站和说明 | [#9](https://github.com/ThreeFish-AI/maxwell/pull/9) 已合，两个验收脚本都过 |
| 转换程序 | [#8](https://github.com/ThreeFish-AI/maxwell/pull/8) 搬到 `apps/perceives/`，许可 MIT。旧仓的 [#1269](https://github.com/ThreeFish-AI/negentropy/pull/1269) 已合 |
| `data/` 和记忆 | 20:57 合进主线（[#16](https://github.com/ThreeFish-AI/maxwell/pull/16)，新增 2,540 份）。21:36 在 `001309214` 上全量核过，没有该拦的，家里跟主线只差今天新改的几份 |
| 推送脚本和小毛病 | [#12](https://github.com/ThreeFish-AI/maxwell/pull/12) 21:23 合，[#13](https://github.com/ThreeFish-AI/maxwell/pull/13) 21:26 合，两次都跟试合一字不差、自动检查全绿 |
| 发布和脱离旧仓 | [#10](https://github.com/ThreeFish-AI/maxwell/pull/10) Wiki 从 maxwell 发布，[#11](https://github.com/ThreeFish-AI/maxwell/pull/11) 挡住旧仓照常用 |
| 「拿回家」和演练 | `repo.py pull` 12-27 跑通。上线前从主线走完演练，跟你点头那份只差 6 页说明和连带的目录、提交号、搜索索引 |
| 旧库导出和备份 | 24 篇正文、17 个 PDF、405 张图逐个对过，`corpus/` 26 篇；整库备份试还原过 |
| 旧视频、每周例行 | 视频 90 个原样迁进来；例行每周日 10:00 |
| 第一批 | 改名 Maxwell、建 Skill、隔离、迁记忆 |
| 自动检查 | [#14](https://github.com/ThreeFish-AI/maxwell/pull/14) 已合，主线首次检查全绿 |
| 链接和分支规则 | vibe-video [#132](https://github.com/ThreeFish-AI/vibe-video/pull/132) 已合；maxwell 的 `main` 不许删、不许强推 |
| coding-proxy | [#373](https://github.com/ThreeFish-AI/coding-proxy/pull/373)、[#374](https://github.com/ThreeFish-AI/coding-proxy/pull/374)、[#376](https://github.com/ThreeFish-AI/coding-proxy/pull/376)、[#377](https://github.com/ThreeFish-AI/coding-proxy/pull/377) 已合，[#375](https://github.com/ThreeFish-AI/coding-proxy/pull/375) 依赖升级合进开发分支；0.6.29 已上 PyPI |
