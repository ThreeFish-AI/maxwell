# Wiki 静态内容包 —— 开发种子 fixture（`content.fixture/`）

本目录是 **Wiki 站点的样例内容**（手写，一个 `wiki` publication 加保留的 `negentropy` 目录）。没有生成过内容时，`next build` / `pnpm dev` 读它，全新克隆也能出可用站点；测试也读它。它的顶栏结构跟线上一样：文章目录那组的一级菜单和「Negentropy」目录并存。

## 内容根与 git 策略

站点内容来自「内容根目录」下的静态内容包；`content-source.ts` 按三级优先解析内容根：

| 目录 | 角色 | git |
| --- | --- | --- |
| `content/` | 生成的内容（`sync-wiki-content.sh` 写到这里，整份覆盖） | **整体 gitignored** |
| `content.fixture/`（本目录） | 样例内容（构建兜底） | **入 git** |
| `WIKI_CONTENT_DIR` | 显式覆盖（单测 / 自定义部署） | — |

> **解析优先级**（见 `content-source.ts` 的 `resolveContentDir`）：
> `WIKI_CONTENT_DIR` > `content/`（存在 `index.json` 时）> `content.fixture/`。
> 即：有生成的内容就用它，否则回退到本目录。生成脚本只覆盖 `content/`，不碰本目录。

内容由 [`export_wiki_files.py`](../exporter/export_wiki_files.py) 从文件生成：`WIKI_LIBRARY_DIR` 指向的文章目录，加本仓库的 `docs/`。生成、预览、发布的步骤见 [`docs/reference/wiki/deployment.md` §3](../../../docs/reference/wiki/deployment.md#3-内容同步与发布)。

> **请勿手改 `content/`**：下次生成会整份覆盖。要改线上内容就改文章目录或 `docs/`。

## Schema

顶层索引 + 扁平 entry 存储 + 按 publication 分目录（`content/` 与 `content.fixture/` 同构）：

```
<内容根>/
├── index.json                              顶层索引（slug/id/版本 + 倒排映射）
├── publications.json                       listPublications() → { items, total }
├── entries/[entryId].json                  getEntryContent() → WikiEntryContent
│                                           （entryId 为全局唯一 UUID，扁平存储）
├── assets/…                                图片（正文里引用为 /assets/…；docs/ 的图在 assets/repo/ 下）
└── publications/[pubSlug]/
    ├── publication.json                    getPublication() → WikiPublication
    ├── nav-tree.json                       getNavTree() → { publication_id, nav_tree:{items} }
    ├── entries-index.json                  getEntries() → { items, total } + slug_to_id 倒排
    └── graph.json                          getPublicationGraph() → WikiGraphResponse（可选）
```

各文件的字段类型见 [`wiki-api.ts`](../src/lib/wiki-api.ts) 和 [`wiki-graph-types.ts`](../src/lib/wiki-graph-types.ts)，读取方是 [`content-source.ts`](../src/lib/content-source.ts)。
