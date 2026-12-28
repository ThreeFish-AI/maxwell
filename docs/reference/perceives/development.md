---
id: development
sidebar_position: 2
title: "Development · 开发指南"
description: 开发环境配置、项目结构、测试体系、MCP 工具开发规范、Pipeline 编排框架、本机检查与版本号、编码最佳实践
last_update:
  author: Aurelius
  date: 2026-04-11
tags:
  - Development
  - Guide
  - Best Practices
  - Workflow
  - Testing
---

Negentropy Perceives 采用现代化 Python 开发工具链，基于 [uv](https://docs.astral.sh/uv/) 包管理器构建高效的开发环境。本文档提供开发环境配置、项目结构总览、测试体系、MCP 工具开发规范、Pipeline 编排框架、本机检查与版本号、编码最佳实践。

## 环境配置

### 系统要求

- **Python**: 3.13+
- **操作系统**: Windows 10+, macOS 10.15+, Ubuntu 18.04+
- **内存**: 最少 4GB RAM
- **存储**: 最少 10GB 可用空间

### 安装

```bash
# 安装 uv（如果未安装）
curl -LsSf https://astral.sh/uv/install.sh | sh

# 克隆仓库，进到本程序目录
git clone https://github.com/ThreeFish-AI/maxwell.git
cd maxwell/apps/perceives

# 按锁文件装依赖（含开发依赖组；运行时固定 Python 3.13）
uv sync --python 3.13 --group dev

# 安装 Playwright 浏览器依赖
uv run playwright install chromium

# 生成用户配置（首次运行时也会自动生成）
uv run negentropy-perceives --init-config
```

Docling、MinerU、Marker、OpenDataLoader 等引擎都是核心依赖，`uv sync` 一次装齐，没有另外的 extras 要选。

> **引擎可用性**：`docling_enabled` / `mineru_enabled` / `marker_enabled` 默认均为 `true`，
> 实际是否参与调度由运行时 `is_available()` 检测（包是否可 import）决定：不可用的引擎
> 会被自动跳过，PDF 管线首次调用时会打印 `[PDF engines]` 汇总一次，方便确认生效状态。
>
> **Apple Silicon GPU**：Docling 默认的 `CodeFormulaV2` 不支持 MPS。要让 code/formula enrichment 走 GPU，
> 保持 `pdf.docling_mps_enrichment: granite_mlx`（默认值）；不需要时设为 `disable`。

#### 模型预热（推荐）

安装完 PDF 引擎后，**强烈建议**在首次使用前执行一次模型预热，避免用户首个
MCP 请求被 ~1.35GB Marker Layout 模型下载阻塞而触发 `Stage 'layout_analysis'
工具 'marker' 超时 (120s)`：

```bash
# 预下载 Docling + Marker + MinerU 所需的全部模型到本地缓存（幂等）
uv run --python 3.13 perceives prefetch-models

# 仅预热部分引擎
uv run --python 3.13 perceives prefetch-models --engines docling,marker

# 指定 HuggingFace 缓存目录（共享缓存场景）
uv run --python 3.13 perceives prefetch-models --hf-home /shared/hf-cache
```

不可用的引擎会输出 `skipped`，不中断其它引擎；
任一引擎 error 退出码为 1，全部 ok/skipped 退出码为 0。

## 项目结构

```
apps/perceives/
├── src/negentropy/perceives/      # 核心包
│   ├── __init__.py                # 版本信息（读 pyproject.toml）
│   ├── __main__.py                # python -m 入口
│   ├── config.py                  # 配置系统（NegentropyPerceivesSettings）
│   ├── config.default.yaml        # 默认配置与 Pipeline 各 Stage 的引擎顺序
│   ├── models.py                  # 请求与响应模型（Pydantic）
│   ├── sdk.py                     # Python SDK（NegentropyPerceivesClient）
│   ├── apps/                      # MCP 服务器入口（app.py 的 main()）
│   ├── cli/                       # `perceives` 命令行（app.py 加 commands/）
│   ├── tools/                     # MCP 工具注册（extraction.py、markdown.py、pdf.py 共 6 个 tool）
│   ├── ops/                       # 三类操作的业务实现（discovery.py、markdown.py、pdf.py）
│   ├── core/                      # 执行外壳：限时与取消、日志、服务单例、共享类型
│   ├── pipeline/                  # Pipeline 编排框架（详见下文）
│   │   ├── base.py                # Stage / StageResult / StageTool 基类
│   │   ├── orchestrator.py        # PipelineOrchestrator（Stage 串联编排）
│   │   ├── scheduler.py           # 调度器（降级 / 竞争模式）
│   │   ├── registry.py            # 工具注册与发现
│   │   ├── convenience.py         # run_pdf_pipeline / run_webpage_pipeline
│   │   ├── batch_merge.py         # 长 PDF 分段结果合并
│   │   ├── models/                # Pipeline 数据模型
│   │   └── stages/
│   │       ├── pdf/               # PDF 各 Stage
│   │       └── webpage/           # 网页各 Stage
│   ├── pdf/                       # PDF 处理
│   │   ├── processor.py           # 多引擎调度与降级链
│   │   ├── engines/               # docling、marker、mineru、opendataloader
│   │   ├── extraction/            # 表格、图片、公式等提取器
│   │   ├── hardware/              # 设备检测与配置
│   │   └── llm/                   # smart 模式的 LLM 编排
│   ├── scraping/                  # 网页抓取（engine、anti_detection、browser、form_handler）
│   ├── markdown/                  # HTML 转 Markdown 与后处理
│   ├── infra/                     # 限速、重试、引擎子进程
│   └── examples/                  # 随包分发的示例
├── tests/
│   ├── unit/                      # 单元测试
│   ├── integration/               # 集成测试
│   └── fixtures/                  # 测试样例
├── scripts/
│   ├── dev/setup.sh               # 环境初始化
│   └── test/run-tests.sh          # 测试执行
├── CHANGELOG.md
└── pyproject.toml
```

本程序的参考文档在仓库根的 `docs/reference/perceives/`。

## 测试

### 测试体系概述

#### 测试金字塔

![Perceives 测试金字塔：宽底座的单元测试层（tests/unit/ 100 文件、Mock 隔离、120s 超时）分层支撑上层的集成测试层（tests/integration/ 18 文件、端到端真实交互），并附三层事实卡片与运行入口。](../../assets/architecture/perceives/development--test-pyramid-dark.png)

> 图源（可 diff 文本）：[`development--test-pyramid.mmd`](../../assets/mermaid/perceives/development--test-pyramid.mmd) · 交互版（下载到本地打开）：[`development--test-pyramid.html`](../../assets/architecture/perceives/development--test-pyramid.html)

#### 测试目录结构

```
tests/
├── conftest.py                              # 全局共享 Fixture
├── unit/                                    # 单元测试（节选）
│   ├── conftest.py                          # 120s 超时保护（pytest-timeout signal 模式）
│   ├── doc_contracts.py                     # 文档契约验证
│   ├── test_advanced_features.py            # 高级功能向后兼容
│   ├── test_algorithm_detector.py           # 算法检测
│   ├── test_anti_detection.py               # 反检测隐身爬取
│   ├── test_app_entrypoint.py               # 应用入口
│   ├── test_browser_utils.py                # 浏览器工具
│   ├── test_config.py                       # 配置系统
│   ├── test_content_extraction.py           # 内容提取
│   ├── test_dependency_integrity.py         # 跨模块依赖完整性
│   ├── test_device_config.py                # GPU 设备配置
│   ├── test_docling_engine.py               # Docling 引擎
│   ├── test_docs_configuration.py           # 文档一致性（配置相关）
│   ├── test_docs_user_guide.py              # 文档一致性（用户指南相关）
│   ├── test_enhanced_pdf_processor.py       # PDF 增强处理
│   ├── test_examples.py                     # 示例代码验证
│   ├── test_figure_text_filter.py           # 图文过滤
│   ├── test_form_handler.py                 # 表单交互
│   ├── test_formatter_math_protection.py    # 格式化数学公式保护
│   ├── test_formula_placeholder_resolver.py # 公式占位符解析
│   ├── test_html_math_preservation.py       # HTML 数学公式保留
│   ├── test_image_ref_normalizer.py         # 图片引用规范化
│   ├── test_infra_package.py                # 基础设施包
│   ├── test_llm_client.py                   # LLM 客户端
│   ├── test_llm_orchestrator.py             # LLM 编排器
│   ├── test_logging_config.py               # 日志配置
│   ├── test_markdown_converter.py           # Markdown 转换
│   ├── test_marker_engine.py                # Marker 引擎
│   ├── test_math_formula.py                 # 数学公式处理
│   ├── test_mcp_tools_unit.py               # MCP 工具单元测试
│   ├── test_mineru_engine.py                # MineRU 引擎
│   ├── test_paragraph_separation.py         # 段落分隔
│   ├── test_pdf_processor.py                # PDF 基础处理
│   ├── test_pdf_table_extraction.py         # PDF 表格提取
│   ├── test_pyproject_metadata.py           # pyproject.toml 元数据验证
│   ├── test_schemas.py                      # 响应模型
│   ├── test_scraper.py                      # 网页抓取引擎
│   ├── test_scraping_package.py             # 抓取包完整性
│   ├── test_scripts.py                      # 脚本文件验证
│   ├── test_sdk.py                          # Python SDK
│   ├── test_tool_registry.py                # 工具注册表
│   └── test_utils.py                        # 工具类
├── integration/                             # 集成测试（节选）
│   ├── conftest.py                          # 集成测试专用 Fixture（含 GPU 感知）
│   ├── tooling.py                           # 集成测试共享工具（get_tool_map, build_pdf_tool_kwargs）
│   ├── test_comprehensive_integration.py    # 综合集成 + 性能负载
│   ├── test_cross_tool_integration.py       # 跨工具协作
│   ├── test_docling_pdf_integration.py      # Docling PDF GPU 加速集成
│   ├── test_e2e_data_validation.py          # 数据有效性验证
│   ├── test_e2e_document_pipeline.py        # 文档处理管道
│   ├── test_e2e_error_resilience.py         # 错误恢复能力
│   ├── test_e2e_performance.py              # 性能基准
│   ├── test_langchain_blog_conversion.py    # Langchain 博客转换
│   ├── test_llm_pdf_integration.py          # LLM 编排 PDF 集成
│   ├── test_mcp_tools.py                    # MCP 工具端到端
│   ├── test_pdf_formula_regression.py       # PDF 公式回归测试
│   └── test_pdf_integration.py              # PDF 处理集成
```

> `tests/reports/` 由测试脚本运行时动态生成（已 `.gitignore`），不纳入版本控制。

#### 模块覆盖矩阵

| 模块分层        | 覆盖模块                                                                          | 单元测试 | 集成测试 |
| --------------- | --------------------------------------------------------------------------------- | -------- | -------- |
| **MCP 工具层**  | 6 个 `@app.tool()` 注册工具（`tools/` 3 模块）                                    | ✅        | ✅        |
| **Pipeline 层** | `pipeline/` 编排框架 + PDF/WebPage Stages                                         | ✅        | —        |
| **核心引擎**    | `scraping`、`anti_detection`、`markdown_converter`                                | ✅        | ✅        |
| **PDF 引擎**    | `docling`、`marker`、`mineru`、`llm_orchestrator`、`enhanced`                     | ✅        | ✅        |
| **数据层**      | `models`、`config`、`form_handler`                                               | ✅        | ✅        |
| **基础设施**    | `resilience`（RateLimiter, RetryManager）、`parsing`（clean_text, validate_url） | ✅        | —        |
| **SDK**         | `sdk.py`（NegentropyPerceivesClient）                                             | ✅        | —        |

### 测试执行

#### 快速开始

项目提供测试运行脚本 [`scripts/test/run-tests.sh`](../../../apps/perceives/scripts/test/run-tests.sh)：

```bash
./scripts/test/run-tests.sh              # 完整测试套件（默认）
./scripts/test/run-tests.sh unit         # 单元测试
./scripts/test/run-tests.sh integration  # 集成测试
./scripts/test/run-tests.sh quick        # 快速测试（排除慢速测试）
./scripts/test/run-tests.sh performance  # 性能测试
./scripts/test/run-tests.sh coverage     # 仅生成覆盖率报告
./scripts/test/run-tests.sh clean        # 清理测试结果
```

#### pytest 常用命令

```bash
# 按范围
uv run pytest                                    # 所有测试
uv run pytest tests/unit/                        # 单元测试目录
uv run pytest tests/integration/                 # 集成测试目录
uv run pytest tests/unit/test_config.py          # 特定文件

# 按粒度
uv run pytest tests/unit/test_config.py::TestNegentropyPerceivesSettings           # 测试类
uv run pytest tests/unit/test_config.py::TestNegentropyPerceivesSettings::test_xxx # 测试方法

# 执行控制
uv run pytest -x                     # 首次失败即停
uv run pytest --lf                   # 只跑上次失败的
uv run pytest --ff                   # 优先跑失败的
uv run pytest -n auto                # 自动并行（需 pytest-xdist）
uv run pytest --durations=10         # 最慢 10 个测试
uv run pytest -m "not slow"          # 排除慢速测试

# GPU 加速测试：-m requires_gpu
# LLM 编排测试：-m requires_llm
# 列出不执行：--co -m requires_gpu
```

#### 测试配置

所有 pytest 和覆盖率配置集中在 [`pyproject.toml`](../../../apps/perceives/pyproject.toml) 中维护：

- **`[tool.pytest.ini_options]`**：测试发现规则、`addopts` 默认参数、标记定义、异步模式
- **`[tool.coverage.*]`**：覆盖率源、分支覆盖、排除规则、报告输出路径

> `addopts` 不含覆盖率与报告参数。要 HTML、JSON 报告和覆盖率时用 `run-tests.sh`，它会带上 `--cov`、`--html`、`--json-report`。

### Fixture 体系

#### 全局 Fixture（[`tests/conftest.py`](../../../apps/perceives/tests/conftest.py)）

| Fixture                       | 作用域   | 说明                                          |
| ----------------------------- | -------- | --------------------------------------------- |
| `test_config`                 | function | 安全的 `NegentropyPerceivesSettings` 测试实例 |
| `mock_web_scraper`            | function | `WebScraper` Mock（`spec=` 类型约束）         |
| `mock_anti_detection_scraper` | function | `AntiDetectionScraper` Mock                   |
| `mock_form_handler`           | function | `FormHandler` Mock                            |
| `sample_html`                 | function | 标准 HTML 测试内容（含表单、列表、链接）      |
| `sample_extraction_config`    | function | CSS 选择器提取配置样本                        |
| `sample_scrape_result`        | function | 完整爬取结果数据结构                          |
| `temp_cache_dir`              | function | `tempfile.TemporaryDirectory` 临时缓存目录    |
| `mock_http_response`          | function | Mock HTTP 响应（200、text/html）              |

#### 集成测试 Fixture（[`tests/integration/conftest.py`](../../../apps/perceives/tests/integration/conftest.py)）

| Fixture                       | 作用域   | 说明                                                       |
| ----------------------------- | -------- | ---------------------------------------------------------- |
| `pdf_processor`               | function | 真实 PDF 处理器实例                                        |
| `e2e_tools`                   | function | MCP 工具映射（通过 `tooling.get_tool_map()` 获取）         |
| `detected_gpu_device`         | session  | GPU 硬件检测结果（MPS/CUDA/XPU）                           |
| `gpu_docling_engine`          | session  | GPU 绑定的 DoclingEngine 实例                              |
| `warm_docling_converter`      | session  | 预热 Docling Converter（触发模型加载，返回耗时秒数）       |
| `shared_docling_result_ce`    | session  | CE_PDF 的 Docling GPU 转换结果（session 内共享）           |
| `shared_docling_result_arxiv` | session  | arXiv PDF 前 8 页的 Docling GPU 转换结果（session 内共享） |

集成测试还使用 [`tests/integration/tooling.py`](../../../apps/perceives/tests/integration/tooling.py) 提供的共享工具函数：
- **`get_tool_map()`**：返回 MCP 工具名称到工具对象的映射
- **`select_tools()`**：从完整工具映射中选择指定工具
- **`build_pdf_tool_kwargs()`**：构造 PDF 工具调用参数（含默认值覆盖）

#### Fixture 约定

- 新增全局 fixture 添加到 [`tests/conftest.py`](../../../apps/perceives/tests/conftest.py)；集成测试专用 fixture 添加到 [`tests/integration/conftest.py`](../../../apps/perceives/tests/integration/conftest.py)
- Mock 对象统一使用 `Mock(spec=TargetClass)` 模式确保接口约束
- 异步 fixture 使用 `@pytest_asyncio.fixture` 装饰器
- 单元测试默认 120 秒超时保护（[`tests/unit/conftest.py`](../../../apps/perceives/tests/unit/conftest.py)，通过 `pytest-timeout` signal 模式实现）

## MCP 工具开发

### 分包注册架构

项目采用**分包注册模式**组织 MCP 工具，工具函数只做参数声明，业务实现在 `ops/`，核心链路如下：

```
core/types.py               共享类型（ScrapeMethod, PDFMethod, PDFOutputFormat）+ 校验与计时函数
core/services.py            共享服务（web_scraper, markdown_converter, create_pdf_processor 工厂）
       ↓
tools/_registry.py          定义 FastMCP app 实例，导出上面的类型与服务
       ↓
tools/extraction.py         用 @app.tool() 注册 2 个工具（discover_links, inspect_page）
tools/markdown.py           用 @app.tool() 注册 2 个工具（parse_webpage_to_markdown, parse_webpages_to_markdown）
tools/pdf.py                用 @app.tool() 注册 2 个工具（parse_pdf_to_markdown, parse_pdfs_to_markdown）
       ↓                       （每个工具调用 ops/ 里的同名函数）
tools/__init__.py           导入各子模块，触发装饰器注册
       ↓
apps/app.py                 应用入口 main()，从 tools 导入 app 实例
```

[`_registry.py`](../../../apps/perceives/src/negentropy/perceives/tools/_registry.py) 提供 `app` 实例，并把 `core/` 里的共享服务和辅助函数（`validate_url`、`validate_page_range`、`normalize_extract_config`、`elapsed_ms`）导出给各工具模块。`ops/` 不依赖 MCP，SDK 的 direct 模式和命令行走的是同一份实现。

### MCP 工具清单

| 模块            | 工具名称                     | 职责                                           |
| --------------- | ---------------------------- | ---------------------------------------------- |
| `extraction.py` | `discover_links`             | 提取网页链接，支持域名过滤和内外链分类         |
| `extraction.py` | `inspect_page`               | 获取页面元数据（标题、描述、状态码等）         |
| `markdown.py`   | `parse_webpage_to_markdown`  | 网页 → Markdown 转换（支持 Pipeline 自动降级） |
| `markdown.py`   | `parse_webpages_to_markdown` | 批量网页 → Markdown 转换                       |
| `pdf.py`        | `parse_pdf_to_markdown`      | PDF → Markdown 转换（支持 Pipeline 自动降级）  |
| `pdf.py`        | `parse_pdfs_to_markdown`     | 批量 PDF → Markdown 转换                       |

### Pipeline 集成

`parse_webpage_to_markdown` 和 `parse_pdf_to_markdown` 在 `method="auto"` 时会自动尝试 Pipeline 路径：

1. **Pipeline 路径**：通过 `run_webpage_pipeline()` / `run_pdf_pipeline()` 执行 Stage 化管线处理
2. **传统路径**：若 Pipeline 不可用或执行失败，自动降级到传统的 `web_scraper + markdown_converter` / `PDFProcessor` 路径

这种"优雅给自己留后路"的降级策略，确保了 Pipeline 框架不会成为单点故障——Pipeline 不是躺平，是优雅地给自己留后路。

### 开发新工具步骤

以 [`parse_pdf_to_markdown`](../../../apps/perceives/src/negentropy/perceives/tools/pdf.py) 为例：

#### 1. 定义响应模型

在 `models.py` 中添加 Pydantic 响应模型：

```python
class PDFResponse(BaseModel):
    success: bool = Field(..., description="操作是否成功")
    pdf_source: str = Field(..., description="PDF源路径或URL")
    method: str = Field(..., description="使用的转换方法")
    output_format: str = Field(..., description="输出格式")
    content: Optional[str] = Field(default=None, description="转换后的内容")
    # ... 其他字段
```

#### 2. 写业务实现

放在 `ops/` 下对应模块，不依赖 MCP：

```python
async def parse_pdf_to_markdown(pdf_source: str, *, method: PDFMethod = "auto") -> PDFResponse:
    ...
```

#### 3. 注册工具

在 `tools/` 下对应模块用 `@app.tool()` 声明参数，调用 `ops/` 里的实现：

```python
from ..models import PDFResponse
from ..ops.pdf import parse_pdf_to_markdown as _parse_pdf
from ._registry import PDFMethod, app

@app.tool()
async def parse_pdf_to_markdown(
    pdf_source: Annotated[str, Field(..., description="PDF 源路径，支持 URL 或本地绝对路径")],
    method: Annotated[PDFMethod, Field(default="auto", description="PDF 提取方法")] = "auto",
    # ... 更多参数
) -> PDFResponse:
    """Parse a PDF document into structured Markdown."""
    return await _parse_pdf(pdf_source=pdf_source, method=method)
```

#### 4. 注册触发

新增模块时在 [`tools/__init__.py`](../../../apps/perceives/src/negentropy/perceives/tools/__init__.py) 中导入它：

```python
from . import pdf  # noqa: F401  # 触发 @app.tool() 注册
```

### 参数设计模式

推荐使用 **Annotated Field 模式**，直接在函数签名中定义参数描述。以 [`tools/markdown.py`](../../../apps/perceives/src/negentropy/perceives/tools/markdown.py) 中的 `parse_webpage_to_markdown` 为例：

```python
@app.tool()
async def parse_webpage_to_markdown(
    url: Annotated[str, Field(..., description="目标网页URL，必须包含协议前缀")],
    method: Annotated[ScrapeMethod, Field(default="auto", description="抓取方法")],
    extract_main_content: Annotated[bool, Field(default=True, description="是否仅提取主要内容")],
    # ...
) -> MarkdownResponse:
```

**优势**：参数透明可见、描述清晰、MCP Client 兼容性好、减少样板代码。

### 开发最佳实践

- **错误处理**：验证输入参数，使用 `core/types.py` 里的 `validate_url()`、`validate_page_range()`，返回结构化错误信息
- **性能优化**：使用异步编程（`async/await`），利用 `infra/resilience.py` 限速、`core/types.py` 的 `elapsed_ms` 计时
- **Pipeline 优先**：新工具在 `auto` 模式下应优先尝试 Pipeline 路径，失败后降级到传统路径
- **架构参考**：系统性能设计详见 [架构设计](./framework.md)

## Pipeline 编排框架

Pipeline 框架是 Negentropy Perceives 的核心编排引擎，将文档处理流程拆解为**可组合、可竞争**的 Stage。它不是简单的管道——它是一个懂得"择优录用"的智能调度系统。

### 核心组件

| 组件                                        | 文件                       | 职责                                             |
| ------------------------------------------- | -------------------------- | ------------------------------------------------ |
| `Stage`                                     | `pipeline/base.py`         | Stage 基类，定义统一的 `execute()` 接口          |
| `StageResult`                               | `pipeline/base.py`         | Stage 执行结果的统一包装（success/output/error） |
| `StageTool`                                 | `pipeline/base.py`         | Stage 工具协议（鸭子类型接口）                   |
| `CompetitiveStage`                          | `pipeline/scheduler.py`    | 多工具并行竞争 Stage（择优录用）                 |
| `StageScheduler`                            | `pipeline/scheduler.py`    | Stage 调度器（降级 / 竞争模式）                  |
| `PipelineOrchestrator`                      | `pipeline/orchestrator.py` | Pipeline 编排器（串联多个 Stage）                |
| `register_tool` / `get_tool`                | `pipeline/registry.py`     | 工具注册与发现                                   |
| `run_pdf_pipeline` / `run_webpage_pipeline` | `pipeline/convenience.py`  | 高级便捷 API，供 MCP 工具层直接调用              |

### 架构流程

![Negentropy Perceives Pipeline 编排框架调用链解剖：@app.tool() 工具函数经 method=auto 门控进入 convenience.py 便捷 API，由 PipelineOrchestrator 串联、StageScheduler 降级/竞争调度、registry.py 按名解析工具，驱动 PDF 管线（layout_analysis 后五路提取并行汇聚 assembly）与 WebPage 线性主脊两条 Stage 流水线。](../../assets/architecture/perceives/development--tool-anatomy-dark.png)

> 图源（可 diff 文本）：[`development--tool-anatomy.mmd`](../../assets/mermaid/perceives/development--tool-anatomy.mmd) · 交互版（下载到本地打开）：[`development--tool-anatomy.html`](../../assets/architecture/perceives/development--tool-anatomy.html)

### 调度策略

- **降级模式**：按优先级依次尝试工具，首个成功即返回——经典的"能用就行"策略
- **竞争模式**（`CompetitiveStage`）：多个工具并行执行，择优选用结果——"赛马机制"，用算力换质量
- **并行组**：独立的 Stage 可配置为并行执行（如 PDF Pipeline 中 text/table/formula/image/code extraction 并行处理）

### 配置驱动

Pipeline 由 `config.yaml` 或环境变量驱动：

- **Stage 配置**：定义 Stage 列表、每个 Stage 的引擎选择和参数
- **引擎门控**：通过 `docling_enabled`、`mineru_enabled`、`marker_enabled` 控制引擎可用性
- **默认配置**：`pipeline.defaults` 提供全局默认值

详见 [用户指南 > MCP Server 配置](./user-guide.md#mcp-server-配置)。

## 编码规范

遵循 PEP 8 和 PEP 257 标准。代码质量工具的使用详见 [用户指南 > 开发者命令速查](./user-guide.md#开发者命令速查)。

### 代码质量保障

| 工具      | 用途          | 配置位置                       |
| --------- | ------------- | ------------------------------ |
| Ruff      | Lint + Format | `pyproject.toml` `[tool.ruff]` |
| MyPy      | 静态类型检查  | `pyproject.toml` `[tool.mypy]` |
| Bandit    | 安全扫描      | 开发依赖组，本机手动运行       |
| pip-audit | 依赖漏洞扫描  | 开发依赖组，本机手动运行       |

### 测试编码规范

#### 命名约定

```python
# 文件：test_<模块名>.py，镜像 src/negentropy/perceives/ 下的源码模块
# 类：Test<功能区域>
# 方法：test_<行为>_<条件>

class TestWebScraper:
    def test_scrape_url_success(self): ...
    def test_scrape_url_invalid_url_raises(self): ...
```

#### AAA 模式

所有测试遵循 Arrange-Act-Assert 三段式：

```python
def test_extract_data():
    # Arrange
    config = NegentropyPerceivesSettings(enable_javascript=False)
    # Act
    result = negentropy.perceives.process(config)
    # Assert
    assert result["success"] is True
```

#### 项目特有约定

- **异步测试**：`asyncio_mode = "auto"` 已在 `pyproject.toml` 中配置，异步测试函数**无需**手动添加 `@pytest.mark.asyncio` 装饰器
- **Mock 规范**：使用 `Mock(spec=TargetClass)` 而非裸 `Mock()`，确保 Mock 对象遵循目标类接口
- **测试组织**：测试文件与 `src/negentropy/perceives/` 下的源码模块一一镜像
- **测试标记**：七种标记已在 [`pyproject.toml`](../../../apps/perceives/pyproject.toml) 中定义：
  - `unit` / `integration` / `slow` — 测试分类
  - `requires_network` / `requires_browser` — 环境依赖
  - `requires_gpu` — GPU 加速依赖（MPS/CUDA/XPU）
  - `requires_llm` — LLM API 依赖（smart 模式、LLM 编排）

## 本机检查与版本号

PR 改到转换程序时 GitHub 会自动跑（[`checks.yml`](../../../.github/workflows/checks.yml)）：不带 `slow` 标记的测试（PR 上只跑 ubuntu，推进 `main` 和手动触发时再加 macOS）、`src/` 的 ruff 和 mypy、安全扫描、打包。开 PR 前可以先在本机跑下面几条，都在 `apps/perceives/` 下运行：

```bash
uv run pytest tests/unit -n auto            # 单元测试
uv run pytest tests/integration             # 集成测试
uv run ruff check src tests                 # lint
uv run ruff format --check src tests        # 格式
uv run mypy src/negentropy/perceives        # 类型检查
```

单元测试、ruff、mypy 应当全部通过。集成测试会访问真实网页、加载真实模型，部分用例依赖 GPU、浏览器或 LLM API key，缺条件时会跳过或失败，看失败原因是不是本次改动引起的。

版本号写在 `apps/perceives/pyproject.toml` 的 `version` 字段，查询：

```bash
uv run python -c "from negentropy.perceives import __version__; print(__version__)"
```

## 调试与故障排除

### 日志调试

```python
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class NegentropyPerceivesService:
    async def process_content(self, url: str):
        logger.info(f"Starting extraction for URL: {url}")
        # ...
        logger.info("Extraction completed successfully")
```

### 测试调试

#### 环境准备

```bash
uv sync --group dev                                    # 安装开发依赖
export NEGENTROPY_PERCEIVES_ENABLE_JAVASCRIPT=false           # 禁用 JS 渲染
export NEGENTROPY_PERCEIVES_CONCURRENT_REQUESTS=1             # 单请求模式
export NEGENTROPY_PERCEIVES_BROWSER_TIMEOUT=10                # 浏览器超时
```

#### 调试命令

```bash
uv run pytest -v -s                  # 详细输出 + 显示 print
uv run pytest --tb=long              # 完整错误栈
uv run pytest --pdb                  # 失败时进入 PDB 调试器
uv run pytest --durations=0          # 所有测试执行时间
```

### 常见问题速查

| 问题类型   | 症状                         | 解决方案                                                                                           |
| ---------- | ---------------------------- | -------------------------------------------------------------------------------------------------- |
| **浏览器** | Selenium/Playwright 测试失败 | `export NEGENTROPY_PERCEIVES_ENABLE_JAVASCRIPT=false` 或 `uv run pytest -k "not requires_browser"` |
| **网络**   | 请求超时或连接失败           | `uv run pytest -k "not requires_network"` 或 `uv run pytest --timeout=30`                          |
| **异步**   | 异步测试挂起或超时           | 确认 `asyncio_mode = "auto"` 已配置；加 `--timeout=60`                                             |
| **资源**   | 内存不足或执行缓慢           | `uv run pytest -n 1` 串行执行；`rm -rf .pytest_cache/` 清理缓存                                    |

更多调试命令详见 [用户指南 > 开发者命令速查](./user-guide.md#开发者命令速查)。

## 开发资源

### 技术文档

- [uv 官方文档](https://docs.astral.sh/uv/)
- [pytest 文档](https://docs.pytest.org/)
- [Ruff 文档](https://docs.astral.sh/ruff/)
- [MyPy 文档](https://mypy.readthedocs.io/)

### 工具推荐

- **IDE**: PyCharm, VS Code
- **API 测试**: Postman, Insomnia

## 相关文档

| 文档                                                          | 说明                         |
| ------------------------------------------------------------- | ---------------------------- |
| [架构设计](./framework.md)                                    | 系统架构、设计模式、性能策略 |
| [用户指南 > MCP Server 配置](./user-guide.md#mcp-server-配置) | 环境变量、配置模板           |
| [用户指南](./user-guide.md)                                   | 使用指南、API 参考与命令速查 |
