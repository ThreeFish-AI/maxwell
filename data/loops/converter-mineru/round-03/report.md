# 第 3 轮报告：转不出来要说出来，docling 的图先不交地址

四条都改完了，新验收脚本全部通过（exit=0，89 秒）。分支 `converter-mineru` 新增 6 个提交，`4a82725f0..a67fca467`，没有推送。

## 改了什么、为什么

1. **失败要说出来**（`7ba7e3444`，`parse_pdf.py:241`）。失败时退出码 1，讲清原因，不写文件、不搬图；没给 `-o` 时照样把结果打出来。打印时关掉了终端样式，不然原因里的 `negentropy-perceives[docling]` 会被吃掉方括号那一截。
2. **`--remote` 加 `-o`**（`df18d8916`，`parse_pdf.py:224`）。从 `structured_content` 取回 `PDFResponse`，后面跟本地走同一段。
   - 顺手堵了一个口子（`parse_pdf.py:52`）：修好以后，图名就由远程说了算，`../../x.png` 会写到 `images/` 外面。现在只取最后一段，且必须是图片扩展名。
3. **只有 mineru 才交图的地址**（`57d4e936f`，`ops/pdf.py:346`）。看的是真正转换的引擎，不是点名的方法：`auto` 降级到 docling 时也不交，降级到 mineru 时照交。`test_details_are_passed_through` 换成了 mineru，另补五种组合。
4. **文字**（`ddd0aaf17`、`a12a59d96`、`a67fca467`）。`image_assets` 的三条约定、marker 不支持页码范围、I-280 与 CHANGELOG 都按现状改准，样例 PDF 的造法也写进了「验证」。
   - 三条约定只对 mineru 成立，所以说明里分开写了：`auto` 每张图只列一次，不留占位，次序不保证。

## 验收输出

改之前（在 `4a82725f0` 的副本上跑）exit=1，6 条红：

- 空的页码范围：报错，不碰原来的文件
- 文件不存在：报错，不碰原来的文件
- 空的页码范围，不给 -o：报错，不碰原来的文件
- 空的页码范围，--remote：报错，不碰原来的文件
- 点名 mineru 才交出图的地址，docling、marker 照旧为空
- 转得出来，--remote：存下来的是正文

改之后：

```text
exit=0
通过  只给起始页：报错，或者只转那几页
通过  只给结束页：报错，或者只转那几页
通过  --page-end 的帮助写清楚了不算在内
通过  空的页码范围：报错，不碰原来的文件
通过  跑的是这个 worktree 的代码
通过  命令行：结束页不算在内，传给 MinerU 前减一；不给范围就不传
通过  Python 接口：同样减一
通过  文件不存在：报错，不碰原来的文件
通过  空的页码范围，不给 -o：报错，不碰原来的文件
通过  空的页码范围，--remote：报错，不碰原来的文件
通过  点名 mineru 才交出图的地址，docling、marker 照旧为空
通过  经 MCP 点名 mineru 调得通，跑的是这个 worktree
通过  正文里四处引用都还在
通过  图按正文引用的先后交回来，正文没引用的不许插在前面
通过  每张图都能照 resource_uri 取到，内容没串
通过  图的类型按扩展名来
通过  parse_pdf_to_markdown 的说明写清楚了结束页不算在内
通过  parse_pdfs_to_markdown 的说明写清楚了结束页不算在内
通过  转得出来，--remote：存下来的是正文
通过  MinerU 原有测试和新加的都过
        ======================= 85 passed, 7 warnings in 15.29s ========================
        真转第 4 页用了 89 秒，2621 字
通过  第 4 页的字在
通过  没带出第 5 页的字
通过  正文里引用的图都在
全部通过（89 秒）
```

跑完验收以后只多了一个提交（`a67fca467`），只改了 I-280 的两句话，没有重跑。

## 把修复逐个退掉

三轮的修复拆成 34 处，在临时副本里每次退一处，每次都有测试变红；什么都不退时 136 项全过。这一轮的 11 处：

| 退掉哪一处 | 变红的测试 |
| --- | --- |
| 三轮1 远程结果不还原 | test_failure_leaves_output_file_alone, test_failure_without_output_prints_result, test_images_stay_inside_images_dir, test_output_file_gets_content_and_images, test_page_range_is_passed_through |
| 三轮1 图名不取最后一段 | test_images_stay_inside_images_dir |
| 三轮1 不查是不是图片名 | test_images_stay_inside_images_dir |
| 三轮2 不看 success | test_failure_leaves_output_file_alone, test_failure_without_output_prints_result |
| 三轮2 失败时退出码 0 | test_failure_leaves_output_file_alone, test_failure_without_output_prints_result |
| 三轮2 方括号当样式吃掉 | test_failure_without_output_prints_result |
| 三轮3 docling、marker 也交 | test_only_mineru_hands_out_images |
| 三轮3 看点名而不看实际引擎 | test_only_mineru_hands_out_images |
| 三轮4 单篇工具不提 marker | test_says_end_page_is_not_included |
| 三轮4 批量工具不提 marker | test_says_end_page_is_not_included |
| 三轮4 命令行不提 marker | test_help_explains_page_range |

## 其他检查

- 全部单测，照 CI 的跑法：2069 过，3 败，7 跳过。3 败都在 `test_config.py`（`assert 32 == 16`），第 1 轮在基线上跑也是这 3 个败。集成测试没跑。
- ruff 与 mypy 干净。四个改了代码的提交逐个单独检出跑过相关测试，都是绿的。
- 真转：docling 用命令行转 3 页样例，引用 1 张、落盘 1 张，没受收回地址的影响；经 MCP 点名 docling 和 pymupdf，`image_assets` 都是 None。
- 「A 的地址读到 B 的图」真的连转两份验过：docling 先转 `three.pdf` 再转 `twins.pdf`，前一份的 `img_p0_0.png` 变成了后一份的图。

## 走查又看到的，都没改

- **`auto` 也会盖图，范围小些**：没指定 `output_dir` 时，两份同名 PDF 先后转，矢量图渲染出来的 `fig_p1_1.png` 会被后一份盖掉，位图名带时间戳所以没事。这不是这次引入的，但主应用走的就是 `auto`，建议跟 docling、marker 一起单独开一件。写进了 I-280。
- **`parse-pdfs --remote` 存下来的不是正文**：打出来的是 `CallToolResult(...)` 这样的对象文字，跟这次修的是同一个根因。`parse-webpage`、`parse-webpages`、`discover-links`、`inspect-page` 四个命令的写法一样，我只读了代码，没有实跑。
- **成功时直接打在终端上的正文会丢链接文字**：`[the paper](https://…)` 会打成 `(https://…)`，被当成了终端样式。用 `-o` 存文件不受影响。

## 没把握的地方

- 远程服务在另一台机器上时，正文存得下来，图存不下来：图的路径是那台机器上的，命令行会提示「未发现任何图片源」。要按 `resource_uri` 去取才行，这一轮没做。
- 连不上远程服务时退出码是 1，也不碰原来的文件，但打出来的是一长串 traceback（672 行），原因在最后。跟改之前一样，没动。
- marker 没有真转过，要先确认 GPL 许可证。`.jpeg.png` 与「给了页码也转全本」是用它的存图函数、`convert()` 的参数和库的源码核实的。

## 别的模型

- 第 2、3 轮的消息全是 `claude-opus-5-6`。
- **第 1 轮混进过 `glm-5.4`**，3 次回复，在 12-27 00:23 到 00:26 之间，请求的都是 opus，是被切换过去的。它做的事：读代码、提交 `e3133dacf`、跑测试、读 CHANGELOG。那个提交里的测试改动是 opus 在 00:20 写的，glm 只写了提交说明并执行了提交；提交落款写的是 Opus 5.6，这一处不准。改落款要改写历史，我没有动。

## 花费与机器上留下的东西

- 这一轮到写报告前约 5.2 美元，是拿你给的前两轮合计 26.07 按 token 折算的，不是账单数。周用量 1%，5 小时窗口 6%。
- 临时文件夹已经删了。系统临时目录下多了几十个 `__KMP_REGISTERED_LIB_<进程号>` 小文件，是 OpenMP 进程被强杀时留下的，分不清哪些是我的，没删。
- 主人的克隆这一轮没有新写文件。
- 指纹 `f0ca920c6e7b` 跟脚本的 sha256（`190f6c9f0721` 开头）对不上，跟上一轮一样。脚本我没有动过，开工和收工时的 sha256 一样。
