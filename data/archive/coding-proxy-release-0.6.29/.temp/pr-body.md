## Summary

发布 v0.6.29，把 #373（删没人用的代码）、#374（修 11 个缺陷）、#375（升级 7 个有公开漏洞的依赖）带进 master，外加一笔版本提交。合并本身不发版，发版要另建 GitHub Release v0.6.29（target master，prerelease 起步），由它触发 PyPI 流水线。

升级以后最容易察觉的两处变化：

```diff
 流式请求发到一半，上游出错（链上还有下一家）
-  换下一家接着发，客户端收到两个 message_start
+  回 event: error，记一次失败

 记账（OpenAI、Gemini 口径：prompt 100，其中缓存 40）
-  input 100，cache_read 40
+  input 60，cache_read 40
```

其余能看到的变化：

- 记下的输入 token 变小，Dashboard 和 `coding-proxy usage` 里的 Token 总量、费用估算跟着变小，历史记录不回填。涉及 `/api/openai/*`、`/api/gemini/*`、`/api/antigravity/*` 和流式 Copilot。
- 配额守卫（含周配额）按同一口径计数：Copilot 流式请求计进窗口的量变少，守卫更晚触发。设过 `token_budget` 的要重估，想保持原触发点就下调；升级时窗口里已有的旧记录仍按旧数计，滚出窗口后才完全按新口径。
- 非流式成功也清零熔断失败次数、计进配额窗口，非流式请求新计进的这部分会让守卫更早触发。
- 非流式请求在后面的层都没得试时，返回最后一次上游错误，不再是「无可用供应商层级」。
- 400 没有 `message`、429 响应体为空、用量写成 `null`：0.6.28 在部分路径上会报内部错误，现在照常处理。
- 模型并行度只收 1 到 20；认不出的日志级别不让保存（以前会起不来）；空的顶层 YAML 字段按默认值；改并行度和会话绑定两个接口收到形状不对的请求回 400。
- 十个包入口删了转发（九个全删，`coding.proxy.native_api` 只留四个名字），在 Python 里按旧写法导入会 `ImportError`，要写全路径。命令、HTTP 路由、配置键没变。

完整说明见 CHANGELOG 的 v0.6.29 一节。

## Evidence

- **Before:** 0.6.28（两层链路、流到一半断开）：`message_start … message_start … message_stop`
  **After:** 0.6.29：`message_start … event: error`

新旧两版对着同一套本机假上游各跑 75 组请求（流式、非流式、工具调用、count_tokens、上游 400 / 429 / 500 / 中途断开，以及 OpenAI、Gemini、Copilot 路径）：52 组一致，23 组不同，都对得上上面列的变化。

- 0.6.28 生成的配置和数据库换成 0.6.29 直接打开，配置导出、变更历史、用量记录逐项一致；再换回 0.6.28 也打得开。
- 打出来的包装进干净环境能启动，版本号 0.6.29，Dashboard 打得开，控制台 0 报错。
- 本机全量测试 2781 passed、1 skipped、18 deselected（17 条 e2e 和 1 条要连 Copilot 的，后者由 CI 跑）；ruff check、ruff format、`uv build` 通过；OSV 查锁文件 0 条。

## Merge Danger

**Door:** two-way

合并可以 revert。后面的发版是单向的，PyPI 上同一个版本号不能重传。

**Blast Radius:** 全部请求路径

- 流中途断开不再换家，要不要重试由客户端决定。Claude Code 2.1.358 实跑：会自己改用非流式重发一次，拿到完整回复。
- 记账口径变了，跨版本对比用量和费用会有断层。
- Anthropic 格式的上游把 `usage` 写成 `null`：Claude Code 2.1.358 实跑照常拿到回复，只是记 0 token，两版一样。
- 全部用本机假上游验的，没连真实供应商。

🤖 Generated with [Claude Code](https://claude.com/claude-code)
