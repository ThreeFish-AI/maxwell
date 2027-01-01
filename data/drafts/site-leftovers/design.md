# 网站 7 处小毛病：任务书

事项「网站几处小毛病」，主人 12-31 点头开工，是新流程的第一件。风险「中」：评一轮。一个 worker 做到底，一个 PR。位置都钉在 `main` 的 `2985e768f`。

## 结果

线上 Wiki 和 README 的 7 处毛病修好，别的页面看起来跟现在一样。

不做：不换图标，不改架构图，不动 `corpus/` 和 `docs/research/` 的正文，不升级依赖，不顺手重构。发布由协调者做，发之前再问主人。

## 7 处

| # | 现在 | 改成 | 在哪 |
|---|---|---|---|
| 1 | 论文《Code as Agent Harness》两张宽 32 的图比同排低 15px，点了不放大 | 跟同排别的图一样，能点开 | `apps/wiki/src/components/markdown/ZoomableImage.tsx` 的 `isSmall`：去掉「宽不超过 32 就当行内小图」，只留按 `/data/brand/faculties/` 认 |
| 2 | 图标的尺寸、宽高和 `style` 透传没有测试盯着 | 补上 | 同上，和 `apps/wiki/src/styles/components/markdown.css` 的 `.wiki-inline-icon` |
| 3 | 每页「跳到主要内容」按了没反应 | 焦点落到正文 | `apps/wiki/src/app/layout.tsx:63` 指向 `#wiki-main`，页面里只有同名的 class，没有这个 id；`<main>` 在 `WikiLayoutShell.tsx` 两处、四个「没找到」页各一处 |
| 4 | 390 宽的手机上顶栏比屏幕宽 135px，页面能左右晃 | 不晃，顶栏的东西都还点得到 | `apps/wiki/src/styles/components/header.css`，根因自己查：左侧导航 `flex: 0 0 auto` 不收缩 |
| 5 | 标题开头放图、后面跟普通空格，右边目录点不动 | 点得动 | `apps/wiki/src/lib/markdown-headings.ts`：算锚点前多一次 `trim()`，跟 `rehype-slug` 对不上（I-305）。我读代码另猜一处：`mdast-util-to-string` 默认把图的替代文字和 `<img>` 原文也算进标题，`rehype-slug` 不算，没跑过，你核 |
| 6 | README 角色表第一列太窄，「慧眼 · 感知」折成两行 | 不折 | `README.md` 角色表 |
| 7 | 代码块里的 `[Exp 1 …]: …`、`![alt](src)` 被当成链接改写，前面多出 GitHub 网址 | 代码块和行内代码原样不动 | `apps/wiki/exporter/wiki_docs_ingest.py` 的 `rewrite_doc_links`；认代码块的正则 `export_wiki_files.py:34` 里已经有一份 `_CODE_RE`，挪到一处共用，别再写一份。留意：链接文字里带行内代码的（「[`app/[id]/route.ts`](…)」）要照旧改写，现有测试里就有这一条 |

## 清单（写成测试，注释里写「清单 N」）

1. 宽 32、不在图标目录里的图（论文《Code as Agent Harness》那两张） | 点一下、按 Enter 都打开大图，能用 Tab 走到
2. 图标目录 `/data/brand/faculties/` 里的图，写了宽、没写宽、带 `style` 三种 | 都是行内小图，点了不放大，宽高和 `style` 原样带上
3. 宽写成 `30%`、`abc`、空的 | 不报错，照普通图处理
4. 首页、文章、图谱、「没找到」几种页面 | 每页有且只有一个 `id="wiki-main"`，是 `<main>`，接得住焦点
5. 标题开头放图：markdown 写的、带替代文字的、用 `<img>` 写的，后面都跟普通空格 | 目录的锚点跟 `rehype-slug` 给正文标题的 `id` 一样，目录显示的字前后没有空格
6. 只有图没有字的标题、两个一样的标题 | 不报错，后面标题的锚点照样对得上
7. `docs/concepts` 下全部说明页的标题 | 目录锚点跟正文 `id` 一个不差
8. 代码里的 `[x](y)`、`![alt](src)`、`[Exp 1]: z`：三个反引号、波浪线、套在列表里、没写结尾的代码块，还有行内代码 | 一个字不变
9. 同一篇里代码外的链接和图，链接文字里带行内代码的也算 | 照旧改写

第 4、6 两处测不进单测，用隔离的 Playwright 量，截图放 `.temp/`：手机宽 390、360、320 三种，首页、文章、图谱各一页，`document.documentElement.scrollWidth` 不超过视口；README 在 GitHub 上看角色表不折行。第 1 处另打开那篇论文，截图看两张图跟同排对齐。

截图我会逐张打开看，再请护道人评一轮。契约和验收命令在说明里，指纹 `55f72b2097da`。
