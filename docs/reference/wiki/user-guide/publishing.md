---
sidebar_position: 1
title: "Wiki 知识发布"
---
# Wiki 知识发布

Negentropy Wiki 是**对外发布窗口**，把整理好的文章和本仓库的 `docs/` 以静态站点形式发布，供公众浏览。本页的命令都在仓库根目录跑。

### 8.1 站点概览

- **首页**：卡片列出 `docs/` 那一组和文章目录根下第一级的条目，卡片上是名称和描述
- **Publication 页**：左侧导航树，右侧是标题、版本号和文档数量
- **文档详情页**：Markdown 渲染，数学公式用 KaTeX
- **知识图谱页**：顶栏的 Knowledge Graph

### 8.2 内容发布流程

内容改在文件里，发布是在仓库根目录跑一条命令：先演练，看过效果，再把演练过的那一份推上线。站点内容有两个来源：

| 来源 | 线上位置 | 在哪里改 |
| --- | --- | --- |
| 文章目录（`WIKI_LIBRARY_DIR` 指向的目录，不在本仓库里） | `/<slug>/…`，`slug` 写在目录的 `_publication_.json` 里 | 直接改目录里的 `.md` 和 `assets/` |
| 本仓库的 `docs/` | `/negentropy/…` | 照常改，提交并推送 |

![Wiki 发布用户流程：在文章目录或 docs/ 里改内容，在本地 :3092 边写边看；docs/ 提交并推送后演练一次，核对新增和会消失的网址，不对就回去改，该删的存成清单、带上再演练一次；都对得上就推演练过的那一份，旧站自动备份，threefish-ai.github.io 数十秒后更新；发错了就把备份分支推回去。](../../../assets/architecture/wiki/publishing--user-flow-dark.png)

> 图源（可 diff 文本）：[`publishing--user-flow.mmd`](../../../assets/mermaid/wiki/publishing--user-flow.mmd) · 交互版（下载到本地打开）：[`publishing--user-flow.html`](../../../assets/architecture/wiki/publishing--user-flow.html)

命令、环境变量和会停下来的情况以 [`deployment.md` §3.5b](../deployment.md#35b-发布到-github-pages) 为准，这里只讲编辑要做的事。

#### 8.2.1 改内容

- **新增文章**：在文章目录里加一个 `.md`，front matter 至少写 `title`。文件名就是网址，用英文；全是中文的文件名会变成 `untitled`。完整格式见 [`deployment.md` §3.3](../deployment.md#33-文章目录的格式)。
- **放图**：文章目录的图放进 `assets/`，正文里的图片地址写成 `/assets/a/b.png`。`docs/` 里的图照常用相对路径。说明和地址要写在一起，不支持把地址单列在文末的引用式写法。缺一张图发布就会停。
- **排顺序**：文章写 `sidebar_position`，目录写 `_category_.json` 的 `position`，数字小的在前，没写的排最后。
- **改文件名**等于旧网址消失、新网址出现，没有自动跳转，外面指向旧网址的链接会 404。只想换标题就改 `title`。
- **知识图谱页**的数据是文章目录里的 `graph.json`，跟文章一起准备，发布时原样上线。

#### 8.2.2 发布步骤

1. **本地看效果**（可跳过）：不拦没提交的草稿，适合边写边看。

   ```bash
   WIKI_LIBRARY_DIR=<文章目录> ./apps/wiki/scripts/build-wiki-local.sh
   (cd apps/wiki && pnpm start)      # http://localhost:3092
   ```

2. **演练**：生成、构建、跟线上比对网址，但不推送。核对输出里「新增的网址」是不是你要发的那些。通过之后，这一份站点另存在 `.temp/wiki-pages-rehearsed/`，再去本地预览也不会动它。

   ```bash
   WIKI_LIBRARY_DIR=<文章目录> WIKI_PAGES_DRY_RUN=1 ./apps/wiki/scripts/publish-wiki-pages.sh
   ```

3. **核对会消失的网址**：删过文章或改过文件名时，演练会停下来逐条列出。确认都该删，就把这些行存成一个文件，加上 `WIKI_PAGES_REMOVED_OK=<清单文件>` 再演练一次；不该删的先把文章放回去再演练。
4. **推上线**：推的就是演练时看过的那一份，不会重新构建。没有要删的网址就不带 `WIKI_PAGES_REMOVED_OK`。

   ```bash
   WIKI_PAGES_OUT_DIR=.temp/wiki-pages-rehearsed WIKI_PAGES_REMOVED_OK=<清单文件> ./apps/wiki/scripts/publish-wiki-pages.sh
   ```

5. **上线后看一眼**：数十秒后打开 <https://threefish-ai.github.io/>，点开这次改过的文章。

#### 8.2.3 下线与回滚

| 场景 | 操作 |
| --- | --- |
| 下线一篇文章 | 从文章目录删掉，按 8.2.2 发布，把它的网址写进确认清单 |
| 某篇 `docs/` 文章先不发 | 把文件名加进 `NE_KNOWLEDGE_WIKI_DOCS_SYNC__EXCLUDE_SUFFIXES`，默认的 `.zh.md` 要一起写上，见 [`deployment.md` §4.2](../deployment.md#42-docs-收录哪些文章) |
| 发错了，想回到上一版 | 每次推送前旧站都会备份到 `master-archive-<时间戳>` 分支，推回去的命令见 [`deployment.md` §3.6](../deployment.md#36-内容刷新语义) |

#### 8.2.4 常见问题

- **发布停下来了**：报错会写明是哪个文件、哪张图或哪个网址，处理办法见 [`deployment.md` §3.5b](../deployment.md#35b-发布到-github-pages) 的「会停的情况」。
- **提示没有推送权限**：跑一次 `gh auth login`，确认账号对 `threefish-ai.github.io` 有写权限。
- **推送成功但页面没变**：先等一分钟，再看目标仓库的 Pages 部署记录。其余现象见 [`deployment.md` §5](../deployment.md#5-验证与故障排除)。

### 8.3 主题与深色模式

站点只有一套主题，分浅色和深色。没手动切过时跟随系统，顶栏按钮可在浅色和深色之间切换；首页固定深色。

### 8.4 运维概要

Wiki 已采用**纯静态导出**（`output: export`）模式：

- 构建期预渲染所有页面（`next build` → `out/`，含 Pagefind 搜索索引）
- 运行时**无 Node 服务端、无后端、无数据库依赖**
- 内容更新 = **重建**；支持任意静态托管

> 部署、内容生成与发布的完整步骤见 [Wiki 独立部署与内容同步指引](../deployment.md)，综合运维见 [Wiki 运维指引](../ops.md)。
