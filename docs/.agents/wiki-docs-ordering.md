# Wiki 文档排序元数据规范

> 管理 `docs/` 子项在 wiki `/negentropy/` 一级目录下的**先后排序**，使其确定、可控、非随机。
> 范式对齐 [Docusaurus](https://docusaurus.io/docs/sidebar/items#doc-frontmatter) 的事实标准（`sidebar_position` 加 `_category_.json`）。

## 1. 导航从哪来

wiki 的 `/negentropy/` 目录由 `docs/` 合成（[`wiki_docs_ingest.py`](../../apps/wiki/exporter/wiki_docs_ingest.py) 的 `build_docs_pack`）：收 `docs/README.md`、`concepts/`、`reference/` 和 `research/`，不收 `.agents/`。收哪些目录由 [`wiki_docs_settings.py`](../../apps/wiki/exporter/wiki_docs_settings.py) 配置。

## 2. 元数据 Schema（SSOT + 正交分解）

文件的位次和标题**随文件走**，目录的位次和标签**随目录走**，两类互不耦合：

| 载体 | 字段 | 作用 | 必填 |
|---|---|---|---|
| 文件 frontmatter | `sidebar_position`（int/float） | 同级排序位次，**支持小数**（中点插入） | 排序必需 |
| 文件 frontmatter | `title`（str） | 侧栏和卡片显示标题（**优先于 H1**） | 可选 |
| 文件 frontmatter | `description`（str） | 写进导航数据的 `entry_description`；文章页用它作 meta description，搜索结果和链接预览里看得到，页面正文和首页卡片不显示 | 可选 |
| 目录 `_category_.json` | `position`（number） | 目录在同级中的位次 | 排序必需 |
| 目录 `_category_.json` | `label`（str） | 目录显示名（覆盖目录名） | 可选 |
| 目录 `_category_.json` | `description`（str） | 目录描述 | 可选 |

**文件示例**（`docs/research/cognitive-context/010-context-engineering.md` 的开头）：

```yaml
---
sidebar_position: 2
title: "Context Engineering 通俗全解"
---
```

**目录示例**（`_category_.json`）：

```json
{
  "position": 1,
  "label": "认知与上下文",
  "description": "……"
}
```

> ⚠️ 位次必须是数字，写成带引号的字符串会被忽略。frontmatter 是 **YAML**：标题含冒号等特殊字符须**加引号**（如 `title: "Knowledge Base: RAG ..."`），否则整段解析失败，`sidebar_position` 一起失效。

## 3. 排序规则

`wiki_docs_ingest.py` 的 `_sort_children` 以「有效位次」为主键、文件名自然序为次键：

- **显式位次优先**，按升序排（文件看 `sidebar_position`，目录看 `position`）。
- 没写位次时：索引页（`README.md` / `index.md`）按 -∞ 浮到最前，其余按 +∞ 沉到末尾。
- 位次相同按文件名自然序排，所以同样的输入总得到同一棵导航树，不依赖文件系统返回顺序。

## 4. 位次约定

顶层是首页（`docs/README.md`，不写位次，作为索引页排最前）、`concepts/`（1）、`reference/`（2）和 `research/`（3）。`concepts/` 下是说明总览（0）、整体架构（1），再是 `user-guide/`（2）、`subsystems/`（3）、`design/`（4）和 `operations/`（5）。`research/` 下各分组按 `_category_.json` 的 `position` 从 1 排到 12，组内文章各自编号。

| 场景 | 约定 |
|---|---|
| 已有 `sidebar_position` | **保留**（作者意图） |
| 新增到组尾 | 取本组现有最大值加 1 |
| 插到两篇之间 | 用**小数中点**（如 `(2, 3) → 2.5`），不重排整段 |
| 要在两篇同位次的文章间定先后 | 给不同的值 |

## 5. 实现细节

- **frontmatter 不进入导出正文**：ingest 取 `title` / `sidebar_position` / `description` 后只导出正文（wiki 渲染器没装 `remark-frontmatter`，围栏会渲染成 `<hr>` 和裸文本）。
- **链接重写只作用于正文**：frontmatter 拆出后再重写链接，避免误改围栏内的内容。
- **id 由路径决定**：entry id 是 `UUIDv5(rel_path)`，调位次、改标题**不改变 id 和站内网址**；改文件名或挪目录会改。

## 6. 验证

- 排序和链接重写的行为由[单测](../../apps/wiki/tests/exporter/test_wiki_docs_ingest.py)覆盖。
- 改完元数据后按[部署指引 §3.5](../reference/wiki/deployment.md#35-本地预览)起本地预览，看侧栏顺序。
