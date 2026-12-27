# Negentropy Wiki

一个知识库的发布站点（Next.js 16 / React 19），**纯静态导出**（`output: export`），运行时不需要服务端、后端和数据库，可由任意静态托管提供服务。线上地址：<https://threefish-ai.github.io/>。

本目录有自己的 `package.json` 和锁文件，依赖装在这里。下面的命令都在仓库根目录跑。

## 内容来源

站点内容全部来自文件：`WIKI_LIBRARY_DIR` 指向的文章目录，加本仓库的 [`docs/`](../../docs/)。[`sync-wiki-content.sh`](./scripts/sync-wiki-content.sh) 把它们生成到 `content/`，`next build` 再烘焙成静态 HTML。

`content/` 整体 gitignored，生成的内容勿提交。没有它时构建退回仓库里的样例内容 [`content.fixture/`](./content.fixture/README.md)，全新克隆就是这种情况。

## 启动 / 开发

需要 Node 22 以上和 pnpm。

```bash
(cd apps/wiki && pnpm install --frozen-lockfile)
(cd apps/wiki && pnpm dev)      # 热重载，http://localhost:3092
```

改了文章或 `docs/` 后，重新生成并构建，再看构建产物（文章目录的格式见 [部署指引 §3.3](../../docs/reference/wiki/deployment.md#33-文章目录的格式)）：

```bash
WIKI_LIBRARY_DIR=<文章目录> ./apps/wiki/scripts/build-wiki-local.sh
(cd apps/wiki && pnpm start)    # 用 serve 预览 out/，http://localhost:3092
```

## 发布到线上

用 [`publish-wiki-pages.sh`](./scripts/publish-wiki-pages.sh)，先演练再推演练过的那一份，步骤见 [部署指引 §3.5b](../../docs/reference/wiki/deployment.md#35b-发布到-github-pages)。

## 架构要点

- `src/lib/content-source.ts` 在构建期读内容包（`server-only`）；`src/lib/wiki-api.ts` 放类型和导航纯函数，客户端组件可以引用。
- `exporter/` 把文章目录和 `docs/` 生成为内容包，同时做缺图、空正文、网址撞车等检查。
- 内容更新要重新生成 `content/` 并重新构建，没有运行时刷新。
- 全文搜索用 Pagefind（构建时建索引，只在构建产物里可用）。

## 相关

- [Wiki 部署与发布](../../docs/reference/wiki/deployment.md)
- [Wiki 运维指引](../../docs/reference/wiki/ops.md)
