# 第 2 轮报告：MCP 出口的图、页码说明、只给一头页码

五条都改完了，新验收脚本全部通过（exit=0，83 秒）。分支 `converter-mineru` 新增 6 个提交，`d26ec8a3f..4a82725f0`，没有推送。

## 改了什么、为什么

1. **MCP 出口的图**（`2c53bd61e`）。`ops/pdf.py:51` 新增 `_engine_image_assets`，在 `ops/pdf.py:343` 填进响应。第 i 项对应正文第 i 处引用，正文没引用的排最后；`mime_type` 按扩展名算；没有图、没有 `local_path` 或 `extract_images=false` 时是 None。`image_path` 不做 `resolve()`，跟引擎给的路径逐字一致，命令行才不会把同一张图抄两份。
   - 有两处比任务写的多一步，请评审看一眼：同一张图引用两次就列两次；引用了却没有文件的留一项占位，`image_path` 为空。主应用按下标配名字（`extraction.py:796`），少一项后面全错位。
2. **结束页不算在内**（`026856a8d`）。两个工具的说明、`--page-end` 的帮助、使用手册参数表都写明了，示例改成 `[0, 10]` 提取原文第 1 到 10 页。
3. **只给一头页码**（`42ff578bf`）。`parse_pdf.py:162` 直接报错，退出码 2，说明两个选项要一起给。
4. **文件不在时打 warning**（`8cd8c79f5`）。`mineru.py:1036`，文字跟 `image` 条目那条一样。
5. **I-280 与 CHANGELOG**（`aaba25ee2`）。三件没留输出的都重跑了，命令和数字写进了「验证」；「主应用拿不到图」照现状改准。

## 验收输出

改之前我没有跑新脚本，「8 条红」用的是你派发时给的数。改完跑了两次。

第一次不通过（exit=1，78 秒）：原来的 8 条红都绿了，红的是我自己新写的 `test_cli_saves_each_image_once_under_its_own_name`。它读命令行的终端输出，而仓库默认开着 pytest 实时日志，日志一打出来就会打断捕获，输出变成空串。我之前一直带着 `log_cli=false` 跑，所以没发现。改成数拷贝次数（`4a82725f0`），退修复检查和全部单测都用仓库默认配置重跑了一遍。

第二次：

```text
通过  只给起始页：报错，或者只转那几页
通过  只给结束页：报错，或者只转那几页
通过  --page-end 的帮助写清楚了不算在内
通过  跑的是这个 worktree 的代码
通过  命令行：结束页不算在内，传给 MinerU 前减一；不给范围就不传
通过  Python 接口：同样减一
通过  经 MCP 点名 mineru 调得通，跑的是这个 worktree
通过  正文里四处引用都还在
通过  图按正文引用的先后交回来，正文没引用的不许插在前面
通过  每张图都能照 resource_uri 取到，内容没串
通过  图的类型按扩展名来
通过  parse_pdf_to_markdown 的说明写清楚了结束页不算在内
通过  parse_pdfs_to_markdown 的说明写清楚了结束页不算在内
通过  MinerU 原有测试和新加的都过
        ======================= 85 passed, 7 warnings in 12.91s ========================
        真转第 4 页用了 83 秒，2621 字
通过  第 4 页的字在
通过  没带出第 5 页的字
通过  正文里引用的图都在
全部通过（83 秒）
python3   42.60s user 10.45s system 64% cpu 1:22.78 total
```

## 把修复逐个退掉

在临时副本里做，用仓库默认配置，每次退一处。23 处都有测试变红。

| 退掉哪一处 | 结果 | 变红的测试 |
| --- | --- | --- |
| 对照：什么都不退 | 117 passed | 无 |
| 二轮1 不填 image_assets | 2 failed, 115 passed | test_details_are_passed_through, test_mcp_client_gets_images_in_reference_order |
| 二轮1 不按正文引用排序 | 1 failed, 116 passed | test_mcp_client_gets_images_in_reference_order |
| 二轮1 重复引用只列一次 | 1 failed, 116 passed | test_mcp_client_gets_images_in_reference_order |
| 二轮1 缺文件的不留占位 | 1 failed, 116 passed | test_mcp_client_gets_images_in_reference_order |
| 二轮1 mime 用默认值 | 1 failed, 116 passed | test_mcp_client_gets_images_in_reference_order |
| 二轮1 路径换成 resolve() | 1 failed, 116 passed | test_cli_saves_each_image_once_under_its_own_name |
| 二轮1 没有图时给空列表 | 3 failed, 114 passed | test_none_without_saved_image |
| 二轮1 不管 extract_images | 1 failed, 116 passed | test_none_when_images_not_wanted |
| 二轮1 不认 HTML 引用 | 1 failed, 116 passed | test_mcp_client_gets_images_in_reference_order |
| 二轮1 重复注册同一张图 | 1 failed, 116 passed | test_mcp_client_gets_images_in_reference_order |
| 二轮2 单篇工具说明 | 1 failed, 116 passed | test_says_end_page_is_not_included |
| 二轮2 批量工具说明 | 1 failed, 116 passed | test_says_end_page_is_not_included |
| 二轮2 --page-end 帮助 | 1 failed, 116 passed | test_help_says_end_page_is_exclusive |
| 二轮2 使用手册 | 1 failed, 116 passed | test_page_range_says_end_page_is_not_included |
| 二轮3 只给一头不报错 | 2 failed, 115 passed | test_one_sided_page_range_is_rejected |
| 二轮4 文件不在不打日志 | 1 failed, 116 passed | test_missing_referenced_image_is_logged |
| 一轮1 结束页不减一 | 8 failed, 109 passed | test_cli_command, test_consecutive_ranges_join_without_repeated_pages, test_converts_only_requested_pages, test_images_of_two_ranges_do_not_overwrite_each_other, test_python_api |
| 一轮1 只退命令行 | 6 failed, 111 passed | test_cli_command, test_consecutive_ranges_join_without_repeated_pages, test_converts_only_requested_pages, test_images_of_two_ranges_do_not_overwrite_each_other |
| 一轮1 只退 Python 接口 | 2 failed, 115 passed | test_python_api |
| 一轮1 空范围不拦 | 1 failed, 116 passed | test_empty_range_never_launches_mineru |
| 一轮2 从输出根目录找图 | 7 failed, 110 passed | test_cli_saves_each_image_once_under_its_own_name, test_every_image_referenced_by_markdown_is_delivered, test_images_land_next_to_markdown, test_images_of_two_ranges_do_not_overwrite_each_other, test_mcp_client_gets_images_in_reference_order |
| 一轮3 只收 image 条目 | 4 failed, 113 passed | test_cli_saves_each_image_once_under_its_own_name, test_every_image_referenced_by_markdown_is_delivered, test_mcp_client_gets_images_in_reference_order, test_missing_referenced_image_is_logged |
| 一轮3 文件名允许路径分隔符 | 1 failed, 116 passed | test_reference_outside_images_dir_is_ignored |

## 其他检查

- 全部单测，照 CI 的跑法：2050 过，3 败，7 跳过。3 败都在 `test_config.py`（`assert 32 == 16`），第 1 轮在基线上跑也是这 3 个败。集成测试没跑。
- ruff 与 mypy 干净。六个提交里的前四个单独检出跑过相关测试，都是绿的。
- 真转 3 页样例，pipeline 后端：`c69c34f97` 上引用 3 张、交出 0 张；现在交出 3 张。
- 真 mineru 走 MCP 工具：`image_assets` 3 项，次序与正文一致，按 `resource_uri` 读到 36340、5526、5190 字节。
- 两页同版式 PDF 分两段转进同一目录：两张图名字和 md5 都不同。
- docling 真转同一份样例：引用 1 张，交出 1 张。

## 走查又看到的，都没改

- **主应用传不了 `method`**：拿它拼参数的真代码配 perceives 的真 schema 跑过，`tool_options={"method": "mineru"}` 拼出来只有 `pdf_source`。所以这次的修复眼下只有直接连 MCP 的客户端用得上。
- **`smart` 模式页码差一页**：pymupdf 与 pypdf 分支把页码当成从 1 数起，`(3, 5)` 转出第 3、4、5 页，别处是第 4、5 页（`orchestrator.py:331`、`:658`、`:872`）。这跟新写的工具说明对不上，建议单独开一件。
- **点名引擎配 `output_format="text"` 时正文为空**，`success` 仍是 True。pymupdf 和 pypdf 实测如此，跟批量入口那件是同一类毛病。
- 批量入口的 `image_assets` 也是空的，跟它正文为空一起留着。

## 没把握的地方

- marker（要先确认 GPL 许可证）、opendataloader、`smart` 走同一段代码，但都没有真转过。
- 占位项到了主应用，会在 `extracted_assets` 里多一条 `uri` 为空的记录，并打一条 `asset_no_uploadable_content`；链接不会被改写。这是读代码得出的，没有实跑。
- vlm 后端在这台机器上仍起不来，自动降级到 pipeline 后引用 3 张、交出 3 张。vlm 与 hybrid 的目录只对过源码和假命令。

## 机器上留下的东西

- 我的临时文件夹、两次验收在 `/tmp` 留下的 32 个目录、3 个 pytest 目录都删了。
- `/tmp` 下还有 88 个 `__KMP_REGISTERED_LIB_<进程号>` 小文件，是 OpenMP 进程被强杀时留下的，多半来自我的测试，但同一时段还有别的会话在跑，分不清，没删。`/tmp/torchinductor_<用户名>` 是空目录，同理没动。
- 主人的克隆这一轮没有新写文件。第 1 轮留下的 41 个 `.pyc` 还在。
- 指纹 `b12e5b382971` 跟验收脚本的 sha256（`b33ff0928021` 开头）、sha1、md5 都对不上，可能算的是整份契约。脚本我没有动过，开工和收工时的 sha256 一样。
- 周用量开工时 89%，写报告时 96%，这个数是几个会话共用的。我看不到自己这轮花了多少美元。
