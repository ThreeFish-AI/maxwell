# Perceives 文档索引

> Negentropy Perceives 把网页和 PDF 转成 Markdown。它是一个 [MCP](https://modelcontextprotocol.io/) Server，同时带命令行 `perceives` 和 Python SDK。代码在 [`apps/perceives/`](../../../apps/perceives/)。

---

## 一、安装

需要 [uv](https://docs.astral.sh/uv/) 和 Python 3.13。

```bash
git clone https://github.com/ThreeFish-AI/maxwell.git
cd maxwell/apps/perceives
uv sync
```

依赖包约 680 MB（Apple Silicon 实测）。Docling、MinerU、Marker 等 PDF 引擎的模型在首次使用时另外下载，可以先跑 `uv run perceives prefetch-models`。不克隆仓库的装法见[用户指南 · 30 秒上手](./user-guide.md#30-秒上手)。

## 二、转一份 PDF

```bash
uv run perceives parse-pdf paper.pdf -o out/paper.md
```

正文写进 `out/paper.md`，正文引用的图放在旁边的 `out/images/`。默认 `--method auto`，由程序按降级链挑引擎；只要快速提取文字可以用 `-m pymupdf`。转不出来时退出码是 1，末尾一行写明原因。批量、指定页码、交给另一台机器转换见[用户指南 · 命令行转换](./user-guide.md#命令行转换)。

超过 60 页的文档是分段转的，有的段没转全时命令行退出码 1 并列出缺页。走 SDK 或 MCP 时 `success` 仍是 `true`：`error` 不为空就是没转全，缺哪几页看 `enhanced_assets.partial_failures`（`start` 从 0 数，`end` 不含，`missing` 是缺的内容），详见[用户指南 · 没有转全时](./user-guide.md#没有转全时)。

作为 MCP Server 运行：

```bash
uv run negentropy-perceives   # 默认 HTTP 模式，http://localhost:2992/mcp
```

## 三、六个工具

| 工具 | 做什么 |
|:---|:---|
| `discover_links` | 抓一个网页，列出里面的链接，可按域名过滤 |
| `inspect_page` | 看一个网页的状态码、内容类型等元数据，用来预检 |
| `parse_webpage_to_markdown` | 把一个网页转成 Markdown |
| `parse_webpages_to_markdown` | 批量把网页转成 Markdown |
| `parse_pdf_to_markdown` | 把一份 PDF（本地路径或 URL）转成 Markdown |
| `parse_pdfs_to_markdown` | 批量转换 PDF |

每个工具的参数和返回值见[用户指南 · MCP 工具参考](./user-guide.md#mcp-工具参考)。

## 四、去哪看细节

| 文档 | 内容 |
|:---|:---|
| [User Guide · 用户指南](./user-guide.md) | 部署配置、环境变量、6 个工具参考、Python SDK |
| [Framework · 架构设计](./framework.md) | 分层架构、Pipeline 编排、引擎降级链 |
| [Development · 开发指南](./development.md) | 开发环境、项目结构、测试、本机检查与版本号 |
| [Issue 处理档案](./issue.md) | 这个程序自己的踩坑记录 |
| [Apple Silicon PDF Pipeline 调优](./agents/apple-silicon-tuning.md) | Docling / MinerU / Marker 在 Apple M 系列上的 MPS 调优 |
| [PDF 引擎选择决策图](./agents/pdf-engine-selection.md) | 各阶段按文档特征选引擎 |
| [Knowledge Map · 知识索引](./agents/knowledge-map.md) | 文档与关键模块索引 |
| [中文 README](./zh-CN/README.md) · [English README](../../../apps/perceives/README.md) | 项目介绍 |
