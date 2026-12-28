# 第 2 轮：MCP 出口的图、页码说明、只给一头页码

第 1 轮评审 85 分，命令行这条路达标，你修在了根因上。目标写的是「正文里引用的每张图都真的交出来」，经 MCP 点名时图还到不了客户端，所以再做一轮。验收脚本加了 MCP 出口和命令行只给一头页码两段，在你现在的提交上有 8 条红，原有的仍是绿的。

worktree、分支、契约都不变，指纹换成 `b12e5b382971`。验收命令：在 worktree 根目录跑 `python3 ~/.orca/bots/attention/data/checks/converter-mineru/check.py`，几段同时跑，约两分钟，要用显卡，别同时开两份。脚本不许改。

## 要改的

1. **经 MCP 点名 mineru 时 `image_assets` 是空的**（`apps/negentropy-perceives/src/negentropy/perceives/ops/pdf.py:291-306`）。`models.py:112-118` 的约定是「无图时为 None」，正文却引用着 `images/<哈希>.jpg`。填上它，`register_pdf_response_images` 会接着注册成 Resource。
   - 顺序按正文引用的先后排，正文没引用的放最后。主应用按次序给图命名（`extraction.py:794-796`），排错就张冠李戴。
   - `mime_type` 按扩展名算，别用默认的 `image/png`。
   - 命令行的落盘（`parse_pdf.py` 的来源 2 和来源 4）会同时看到两份清单，确认同一张图不会抄出两份、也不会改名。
   - 别的点名引擎（docling、marker）走同一段代码，它们有图时一起受益；没有图或没有 `local_path` 时仍是 None。
2. **结束页不算在内，没写出来。** `tools/pdf.py` 两个工具的 `page_range` 说明、命令行 `--page-end` 的帮助、`docs/reference/perceives/user-guide.md:759` 都补上。`parse_pdf_to_markdown` 的示例「[1, 10] 提取第 1-10 页」是错的，改成 `[0, 10]` 提取原文第 1 到 10 页。
3. **命令行只给 `--page-start` 或 `--page-end` 一个时，静默转全本**（`parse_pdf.py:151-164`）。报错就行，说清楚要两个一起给。自动补另一头要先知道总页数，来源是网址时还得先下载，不值得。
4. **`mineru.py:1036`** 正文引用了、文件却不在时直接跳过。打一条跟下面 `image` 条目一样的 warning。
5. **`docs/.agents/issue.md` 的 I-280**：「验证」里那三件没留输出的，重跑一次留下命令和输出，或者写明「跑过，没留输出」。这一轮改的也补进 I-280 和 CHANGELOG，I-280 里「主应用拿不到图」那句照新的现状改准。

每条修复配一个测试：退掉修复要变红。MCP 那条的测试从工具出口验（`tools/pdf.py`），不要只测填字段的小函数。

## 不做

- 你上次列的四件（批量入口报成功但正文为空、主应用传不了 method、公式定位、MinerU 3.x 字段）仍然不动，由我列给主人。
- 不推送、不开 PR。验收通过后交报告，我派评审，过了再叫你推。

花费上限还是 25 美元，前一轮已用 15.15，这轮剩 9.85：不派子代理，验收脚本改完再跑，别一处一跑。快到上限还没做完，就停下写明差哪几条。

周用量每做完一步看一眼：`orca account list --json` 里的 `result.rateLimits.claude.weekly.usedPercent`，到 97 就把做到哪写进 `.temp/resume.md` 并停下，09:05 我再叫你；额度不够时本机的代理会把请求切给别的模型，你自己看不出来。
