把 PDF 和网页转 Markdown 的程序搬到 `apps/perceives/`，以后在这里维护。

## 搬来了什么

- 程序本体、测试和脚本在 `apps/perceives/`；说明在 `docs/reference/perceives/`；架构图和图源在 `docs/assets/`。
- 文件先原样摆到新位置（起点提交 `899ecd7`），之后的提交改地址、路径和链接，并把说明改成现在成立的内容：从本仓库安装、本机检查怎么跑、目录结构和类名按现在的代码写。
- 删掉两份只测旧工作流的测试和一张旧发版流程图。
- 包名 `negentropy-perceives`、模块名 `negentropy.perceives`、命令名、环境变量前缀和 `~/.negentropy/` 下的配置位置都没改；依赖、版本号、`uv.lock` 没动。

## 怎么在本机转一份 PDF

需要 uv 和 Python 3.13：

```bash
git clone https://github.com/ThreeFish-AI/maxwell.git
cd maxwell/apps/perceives
uv sync
uv run perceives parse-pdf paper.pdf -o out/paper.md
```

正文写进 `out/paper.md`，正文引用的图放在旁边的 `out/images/`。只要快速提取文字可以加 `-m pymupdf`。

## 我验过什么

- 单测 2164 条通过，11 条跳过，0 失败（`-n 7`）。
- `ruff check` 和 `ruff format --check`（285 个文件）通过；`mypy` 156 个源文件无问题。
- 集成测试（`-n 4`，单条限时 120 秒）：114 通过、58 跳过、2 失败，两条都是 `test_e2e_performance.py` 里按耗时卡 1.5 秒上限的性能测试。
  - `test_network_latency_efficiency`：它用不存在的域名量耗时，起点提交上也一样失败。
  - `test_concurrent_processing_benchmark`：进程里第一个跑它时要算上首次加载，超过 1.5 秒；同一进程里先跑过别的测试就通过。起点提交和本分支单独连跑各 3 次都失败（6.6 到 9.5 秒）。
  - 同文件的 `test_large_document_processing` 单独跑这个文件时也超时限，起点提交上一样。
- 同一份 PDF 用 pymupdf 和默认的 `auto`（前两页）各转一遍，跟搬之前一字不差。
- 子目录安装实跑过：`uvx --from "git+…#subdirectory=apps/perceives" negentropy-perceives --help` 能起来（用本地 git 地址装的）。装好后 CLI 用 pymupdf 和 auto 各转过一份两页的小 PDF，MCP 的 STDIO 模式列出 6 个工具并转出正文。这一项装的是较早的提交，之后依赖没变，没有重装。

## 要合并的人留意

- 本仓库目前没有自动检查，改动靠本机跑过再开 PR。命令见 `docs/reference/perceives/development.md` 的「本机检查与版本号」。
- 两处行为变了：
  - 批量转 PDF 时某一份落图出错，它的正文照留、原因记在它名下，其余照转，退出码仍不为 0。以前会停在那一份。
  - 长文档分段转换时，某段返回了但没有正文，或超时后只用 PyMuPDF 救回文字，现在会进 `partial_failures`，命令行写明第几页到第几页缺什么。以前不提示。
- 走 SDK 或 MCP 时，没转全的长文档 `success` 仍是 `true`：要看 `error` 是否为空，缺哪几页看 `enhanced_assets.partial_failures`。用户指南和两份 README 写明了。
- 续跑会沿用上次存下的分段结果（包括只救回文字的段）。要把那几页重新转，先删掉续跑缓存：默认在运行命令（`--remote` 时是启动服务端）的目录下的 `output/.batch_state/`。命令行在没转全时会写出这句。
- `scripts/dev/setup.sh` 只装依赖和 Playwright 浏览器，不装 pre-commit 钩子：本仓库没有它的配置。
- 对照一篇论文 PDF 的回归测试，要设环境变量 `PERCEIVES_PARITY_PDF` 指到本机那份才跑，没设就跳过。
- `uvx` 装法装到的是依赖的最新版，不按 `uv.lock`：试下来 MinerU 引擎（4.x 改了命令行）和 `parse-pdf -m docling` 用不了，`auto` 会降级。README 里写明了，推荐克隆后 `uv sync`。
- 没真跑过的引擎：Marker、MinerU、OpenDataLoader 这三个没有在本分支上实际转出过结果；`smart` 模式（要 LLM API key）也没跑。
- `docs/reference/perceives/issue.md` 是历史踩坑记录，只改了路径和链接，里面提到的旧工作流文件名原样保留。
- 许可字样照旧写 MIT，链接指到仓库根的 `LICENSE`。

🤖 Generated with [Claude Code](https://claude.com/claude-code)
