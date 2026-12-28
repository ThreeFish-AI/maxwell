---
sidebar_position: 2
title: "Negentropy Wiki 运维指引"
---
# Negentropy Wiki 运维指引

> **适用对象**：维护 Wiki 站点的工程师。部署、发布和回滚见 [`deployment.md`](./deployment.md)，本页只讲站点本身。命令都在仓库根目录跑。

---

## 1. 站点是什么

Wiki 站点的程序在 `apps/wiki/`（Next.js 16 / React 19），是**纯静态站点**（`output: export`）。内容来自文件：一个文章目录（`WIKI_LIBRARY_DIR`，不在仓库里）加本仓库的 `docs/`，生成到 `apps/wiki/content/` 后构建。运行时不需要服务端和数据库，可由任意静态托管提供服务，线上地址是 <https://threefish-ai.github.io/>。

内容怎么一步步上线，见下面两节：

- [发布到 GitHub Pages](./deployment.md#35b-发布到-github-pages)：先演练，再推演练过的那一份。
- [内容同步与发布](./deployment.md#3-内容同步与发布)：文章目录的格式、`docs/` 收录哪些文件。

---

## 2. 路由

| 路由 | 页面文件（`apps/wiki/` 下） | 内容 |
| --- | --- | --- |
| `/` | `src/app/page.tsx` | 首页：按钮和卡片 |
| `/<pubSlug>/` | `src/app/[pubSlug]/page.tsx` | 一组内容的首页：左侧导航树 |
| `/<pubSlug>/<entrySlug>/` | `src/app/[pubSlug]/[...entrySlug]/page.tsx` | 文章页；`entrySlug` 可以有多级 |
| `/<pubSlug>/graph/` | `src/app/[pubSlug]/graph/page.tsx` | [知识图谱页](./design/knowledge-graph.md) |

`docs/` 那一组固定在 `/negentropy/` 下；文章目录的前缀写在它的 `_publication_.json` 里。所有页面在构建期生成，内容包里没有的网址由静态托管返回 404。

---

## 3. 主题

站点只有一套主题，分浅色和深色，颜色令牌在 `src/styles/themes.css`。

- 没手动切过时跟随系统（`prefers-color-scheme`）。
- 顶栏按钮在浅色和深色之间切换，选择存在浏览器的 `localStorage`（键 `wiki:color-scheme`），生效方式是 `<html data-color-scheme>`。
- 首页固定深色，不显示切换按钮。

---

## 4. 本地启动

需要 Node 22 以上和 pnpm。

```bash
(cd apps/wiki && pnpm install --frozen-lockfile)
(cd apps/wiki && pnpm dev)      # http://localhost:3092，热重载
```

`dev` 读 `apps/wiki/content/`，没有它时读仓库里的样例内容。要看构建产物（含全文搜索），用 [`deployment.md` §3.5](./deployment.md#35-本地预览)。测试和 lint（PR 改到网站时 GitHub 会自动跑这两条、导出器和发布脚本的测试，再用样例内容构建一次）：

```bash
(cd apps/wiki && pnpm test)
(cd apps/wiki && pnpm lint)
```

---

## 5. 常见问题

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| 首页只有样例内容 | 构建时没有 `content/index.json`，退回了 `content.fixture/` | 先跑 `sync-wiki-content.sh` 再构建 |
| 构建时打出 `[Wiki] Failed to load publications` | 内容根里的 `publications.json` 缺失或读不出来（只告警，不中断） | 重新生成 `content/` 再构建，否则首页是空的 |
| 某个网址 404 | 网址由目录名和文件名决定，跟预期的不一样 | 在 `content/publications/<slug>/entries-index.json` 里查实际的 `entry_slug` |
| 页面内容没更新 | 改了文件但没有重新生成、构建、推送 | 按 [`deployment.md` §3.5b](./deployment.md#35b-发布到-github-pages) 发布一次 |
| `dev` 里看不到新图 | 图片在启动时才同步到 `public/assets/` | 重启 `(cd apps/wiki && pnpm dev)` |
| 搜索框没有结果 | 搜索索引只在构建产物里；`dev` 下没有 | 用构建产物预览；线上的话查 `out/pagefind/` 是否一起部署 |

发布脚本停下来的原因见 [`deployment.md` §3.5b](./deployment.md#35b-发布到-github-pages)，其余排查见 [`deployment.md` §5](./deployment.md#5-验证与故障排除)。

---

## 6. 安全

- 站点公开访问，没有登录和权限控制：进了内容包的东西都看得到。
- 正文里的 HTML 会渲染，先经 `rehype-sanitize` 按白名单过滤（`src/components/markdown/MarkdownRenderer.tsx`）。

---

## 7. 关键文件

路径相对 `apps/wiki/`。

| 文件 | 用途 |
| --- | --- |
| `scripts/sync-wiki-content.sh` | 从文件生成 `content/` |
| `scripts/build-wiki-local.sh` | 生成并构建，本机预览用 |
| `scripts/publish-wiki-pages.sh` | 演练和发布 |
| `scripts/sync-assets.mjs` | 构建前把内容根的 `assets/` 镜像到 `public/assets/` |
| `exporter/export_wiki_files.py` | 文章目录和 `docs/` → 内容包，含各项检查 |
| `exporter/wiki_docs_ingest.py` | `docs/` 的收录、网址和链接改写 |
| `exporter/wiki_docs_settings.py` | 收录哪些目录、源码链接指向哪个仓库 |
| `src/lib/content-source.ts` | 构建期读内容包 |
| `src/lib/wiki-api.ts` | 类型和导航纯函数 |
| `src/app/layout.tsx` | 根布局、站点标题、主题初始化脚本 |
| `next.config.ts` | 静态导出、`trailingSlash`、buildId |
| `content.fixture/` | 样例内容，格式说明见它的 `README.md` |
