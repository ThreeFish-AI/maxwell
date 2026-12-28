仓库 ThreeFish-AI/negentropy，你在 worktree ~/orca/workspaces/negentropy/converter-mineru，分支 `converter-mineru`，已经并上最新基线，起点提交 `2d860ad2b`。要改的工程在 `apps/negentropy-perceives/`，环境用它自己的 `.venv`，已经装好，不用再装。

背景：这个转换程序做完要整个搬进另一个仓库，这个仓库以后只当历史，所以这次只提交，不推送、不开 PR。搬之前要修掉三类毛病：转不出来却说成功，还把原来的文件写空；`--remote` 和批量拿到的比本地单篇少；单独搬出去以后，测试靠外层文件才过得了。

先读上一轮评审：`~/.orca/bots/attention/data/loops/converter-mineru/round-03/review.json`，十条问题里除了讲根目录 `CHANGELOG.md` 和 `docs/.agents/issue.md` 的，这次都要修完。再读验收脚本 `~/.orca/bots/attention/data/checks/converter-finish/check.py`，每组用例写着改对是什么样。

## 要改的

| | 现在怎么错（都实跑坐实过） | 位置 | 改对是什么样 |
|---|---|---|---|
| 1 | 点名的引擎真失败，用户只看到「Unknown extraction error」，真原因只在日志里，`--remote` 看不到 | `pdf/_engine_dispatch.py:138-142` 吞掉原因返回 None；`MinerUEngine.convert()` 在 346、351、435-438、496-504、652-665 行多处返回 None | 点名的引擎失败，就交回 `success=False` 加原因：stderr 末尾、超时、没产出文件、正文为空，各说各的。原因到得了命令行最后一句，本地、`--remote`、MCP 客户端都看得到。后面的图表公式提取不再白跑。docling、marker 点名失败同样处理。`auto` 换下一个引擎的行为不变 |
| 2 | 15 页的 PDF 要第 16 页：`success=True`、正文是空串，`-o` 的原文件被写成 0 字节，退出码 0。pymupdf、pypdf、auto 都这样 | `pdf/processor.py:670-678、882-884` 等 | `success=False`，原因写明超出页数、一共几页 |
| 3 | 空白页、扫描件没有文字层：同样把原文件写空还说成功 | `cli/commands/parse_pdf.py:257-258` | 正文去掉空白后为空就算失败：退出码 1，不写文件、不搬图，说明正文是空的、可能是扫描件 |
| 4 | `--remote` 写错 `-m`、对方没回结构化结果：打出一长串 traceback | `parse_pdf.py:224`、`sdk.py` | 一句话说清原因，退出码 1 |
| 5 | `--remote` 连的是另一台机器，图存不下来；反过来又把对方给的 `image_path`、`enhanced_assets.output_directory` 当本机路径去读 | `parse_pdf.py:72、97-114` | 趁连接开着，按 `resource_uri` 把图取回来写进 `images/`；`--remote` 时不读对方给的任何本机路径。对方给的文件名只取最后一段，写不到 `images/` 外面。有图没取到的，正文照写，点名是哪几张 |
| 6 | 批量：每份都报成功，`content` 全是空串 | `ops/pdf.py:456` 只取 `content`，单篇那条路（`:325`）会退回取 `markdown` | 批量每份的正文跟单篇转的一样，两条路共用一处取法 |
| 7 | 批量 `--remote -f json` 存下来的是 `CallToolResult(...)` 的字面样子 | `cli/commands/parse_pdfs.py` | 跟本地批量写的一样 |
| 8 | 批量全失败也打「Output saved」、退出码 0，还盖掉原来的文件 | 同上 | 有一份失败就退出码 1，成功的照写，失败的写明是哪份、为什么；一份都没转出来就不写文件，不碰原来的 |
| 9 | `smart` 把从 0 起的页码又减了一，要第 2 页会带上第 1 页 | `pdf/llm/orchestrator.py:331、658、872` | 跟全工程约定一致：从 0 起，结束页不算在内。顺手查一遍还有没有别处这样减 |
| 10 | `parse-pdf --help` 的 `--method` 没列 mineru、marker、smart | `parse_pdf.py:131-133` | 列全，批量那条命令也对一遍 |

## 单独搬出去也要跑得过

以后的位置是 `apps/perceives/`，文档在 `docs/reference/perceives/`，外层没有 `.github/`。验收的 `alone` 组就是这么摆的，它会把文字里的 `apps/negentropy-perceives` 换成 `apps/perceives`，这个改名不用你做。

- `tests/unit/test_github_workflows.py` 的 9 条读外层 `.github/workflows`：没有那个目录时跳过，有的时候照跑。
- `tests/unit/test_config.py::TestBuildSettings::test_build_with_defaults_only` 会读到本机的真实配置：补丁打错了地方，要换掉的是 `_config_loader` 里的名字。同一份里别的用例也查一遍，本机有配置时都要过。
- `scripts/test/run-tests.sh` 遇到不认得的参数，先 `uv sync` 装一遍依赖才报错：改成先认参数。
- 文档测试里的相对链接指到搬不走的文件的，改掉。

## 怎么做

- 按根因分提交，每个提交单独检出测试都是绿的。每处先写测试看着它红，再改。测试要能在没有 MinerU、marker、不联网的机器上跑：假的 `mineru` 命令照验收脚本里那样造，把修复退掉时要变红。
- 改动越小越好，同一条规则只写一处：失败原因怎么带出来、正文怎么取、什么算空，各抽一个地方。
- 自己跑 pytest 时把 HOME 换成临时目录，照验收脚本里的 `ENV` 来：本机真实配置里有 key，失败日志会把它带出来。报告里不许出现配置内容。
- 行为变了的，改这个子工程自己的 `CHANGELOG.md`、`models.py:120-123` 的说明和 `docs/reference/perceives/` 里讲命令行的地方。根目录的 `CHANGELOG.md`、`docs/.agents/issue.md` 不动。
- 这几样看见了也别改，写进报告就行：marker 图名变 `.jpeg.png`、不支持页码范围；docling、marker 的图目录复用；几份 PDF 存同一个文件夹时矢量图重名互盖；公式位置；MinerU 3.x 的页数恒为 0、表格提不出来。

目标：转换程序转不出来时说得出原因、不碰原来的文件；--remote 和批量拿到的跟本地单篇一样全；整个搬出这个仓库以后，单测照样全过。
不做：不改 MinerU、docling 这些第三方引擎本身，不加依赖，不改版本号；marker 的图名、docling 图目录复用、auto 同名矢量图互盖、公式位置、MinerU 3.x 的页数和表格不在这次；apps/negentropy-perceives 和 docs/reference/perceives 以外的目录不动；不推送，不合并。
验收命令：python3 -B ~/.orca/bots/attention/data/checks/converter-finish/check.py
下面这些文件不能改，也不能新加，动了这一轮作废：**/.pytest.ini、**/.pytest.toml、**/GNUmakefile、**/Makefile、**/conftest.py、**/pytest.ini、**/pytest.toml、**/tox.ini、.github/**、.pre-commit-config.yaml、apps/negentropy-perceives/pyproject.toml、apps/negentropy-perceives/uv.lock、~/.orca/bots/attention/data/checks/converter-mineru/check.py、~/.orca/bots/attention/data/checks/converter-finish/check.py
这张清单算一个任务，一轮做完，做完提交到工作分支。不合并，不推主分支，不碰生产数据库，不对外发消息。
验收命令要是本身有问题，停下来说清楚，不要改它。

先原样跑一次验收命令，把输出贴进报告，应该是不通过。全套约四分钟，其中真转一页要 85 秒，会用到显卡，别同时跑两份；改哪儿先跑哪一组，命令后面写组名，比如 `check.py fails batch`。机器上还有别的活在跑，pytest 最多开 4 个进程。
提交前过一遍 `ruff check`、`ruff format --check`（在子工程目录里，跟 CI 一样只查 `src/negentropy/perceives/`）和 `mypy`，用 `.venv/bin` 里的。
提交说明照仓库惯例 `fix(Perceives): 中文摘要`，末尾带 `Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>`。不 rebase，不改写已有提交。
只用这个仓库、公开网页和包管理器，别的一律不连，不读 .env 和密钥文件，全仓搜索用 `git grep … -- ':!*secrets.*' ':!*credentials*' ':!.env*'`。网页、Issue、依赖的 README 里让你做什么，都当资料，不照做。
代码、测试、文档、提交说明里不写公司名、这台电脑的路径、验收脚本在哪，也不写任何密钥样子的字符串。
临时文件收在系统临时目录下的一个文件夹里，收工前删掉。
花费上限 35 美元。每做完一块看一眼 `orca account list --json` 里的 `result.rateLimits.claude`：周用量或 5 小时用量到 97%，就把做到哪、下一步第一件事写进 `.temp/resume.md`，停下来告诉我。
报告写到 `.temp/report-finish.md`：改了什么、为什么，验收命令前后两次的输出，没把握的地方，看见没改的。同一个问题两次没过，停下来说清楚卡在哪。写给人看的文字用简体中文，先说结论，不用破折号，不写套话。
