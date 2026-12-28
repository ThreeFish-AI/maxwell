# 搬家方案的附件：长名单和过关细节

正文在 [replace-negentropy.md](replace-negentropy.md)。旧仓事实钉在 `feature/1.x.x` 的 `291b2f864`。

## 1. 备案表里「留在原仓」的 14 项，重新定去向

旧仓一封，「照旧用」就不成立了。下面是建议和现状。

| 能力 | 建议去向 | 要做什么 |
|---|---|---|
| PDF 转 Markdown | 搬到 `apps/perceives/` | 已做完 |
| Wiki 网站 | 搬到 `apps/wiki/` | 已做完 |
| Wiki 知识图谱页 | 随网站搬，图冻结在 `data/wiki/graph.json` | 已做完 |
| 转换服务和开发包 | 随转换程序搬 | 已做完 |
| 30 集视频的内容工程 | 已在 `data/videos/source/` | 改[视频说明](../videos/README.md)里「去原仓改」那句 |
| 章节到分集的信源地图 | 已在 `data/videos/source/source-map/` | 同上 |
| 真人实拍项目 | 已在 `data/videos/source/live/` | 接不接着做，封存前问你 |
| 架构图截静图和动图 | 脚本随文章搬到 `docs/.agents/` | 已带 |
| 仓库卫生检查 | 接在精读验收 `skills/internalization/scripts/reading_check.py` 里，不再调旧仓 | 已做完（[#11](https://github.com/ThreeFish-AI/maxwell/pull/11)） |
| 转换程序的自动检查和发版 | 只搬自动测试，另外 3 个工作流不搬；不往 PyPI 发新版，从 maxwell 装 | 已做完（[#14](https://github.com/ThreeFish-AI/maxwell/pull/14)） |
| 记忆、知识库、图谱设计文档 | 不搬，要查去旧仓 | 无 |
| 后端和界面的自动测试 | 不搬，代码本身不搬 | 无 |
| 发版和版本号 | 不搬，转换程序从 maxwell 装 | 无 |
| 开发手册和工程日志 | 不搬 | 无 |

## 2. 别的仓库指过来的链接（12-27 用 `gh api` 下载各公开仓库当时的版本数的）

| 仓库 | 处 |
|---|---|
| vibe-video | 56，改完并合了（[#132](https://github.com/ThreeFish-AI/vibe-video/pull/132)） |
| threefish-ai | 3，转私有才改 |
| coding-proxy | 1，转私有才改 |
| preening-substrate | 1，仓库已归档，改不了 |
| skills | 1，转私有才改 |

其余 13 个公开非 fork 仓库是 0（maxwell、站点仓库没算进去）。

## 3. 过关细节

- 验转换前先打印 `negentropy.perceives.__file__`，必须在 `apps/perceives/` 下。旧环境是可编辑安装，指着旧克隆的源码，不指定位置跑出来的还是旧代码。
