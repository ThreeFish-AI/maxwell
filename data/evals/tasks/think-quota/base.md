**先别启用。** 接近额度时切走、报额度用完时切走、恢复后切回，这三个目标在 Claude Code 走的流式请求上都没做到。上线后你会看到它在切换，但那是原有熔断器的作用，新加的守卫几乎没参与。

以下路径都相对 `src/coding/proxy/`，数字来自本地假上游实测或模拟时钟。

## 必须先修

1. **上游报额度用完，守卫收不到。**
   - 流式分支（`routing/router.py:125`）只记熔断，从不通知守卫。连发 10 个报额度用完的流式请求，守卫一直是 `within_quota`，前 3 个照样先打主后端。
   - 非流式靠 `usage cap`、`quota`、`limit exceeded` 三个词识别（`router.py:94`）。公开报告里订阅用户收到的是 [`This request would exceed your account's rate limit`](https://github.com/anthropics/claude-code/issues/38330)，一个词都不含，实测不触发。

2. **预算阈值基本到不了。** 用量只加了 input 和 output（`router.py:116`、`logging/db.py:88`），而[官方定义的 `input_tokens` 不含缓存读写](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)。我假设了一个典型请求，总量 123,604 token，守卫只记了 604。照这样要 5 小时发约 7.4 万个请求，才碰得到 4500 万的 99%。

3. **切回主后端的逻辑不成立。**
   - **预算触发后：** 探测成功只放行这一个请求，下一个又因总量超阈值被切走。上游一直健康时，触发后一小时 120 个请求只有 10 个走主后端，会话约每 5 分钟在 Claude 和 GLM 之间跳一次。
   - **额度用完触发后：** 探测失败也计入熔断器，重试间隔从 5 分钟一路退避到 60 分钟。额度恢复后最长要等 60 分钟才切回；不计入熔断的话，最长 5 分钟。
   - **误判恢复：** 切走之前发出的请求如果这时才成功，也会被当成探测成功，状态立刻冲回 `within_quota`（`routing/quota_guard.py:88`）。并行子代理很容易碰到。
   - **GLM 的 thinking 块：** [有报告称](https://github.com/YonghaoZhao722/cc-sanitizer)带着它回到 Claude 会因签名无效报 400。我用假上游模拟了这个 400：流式下代理把它当故障转给 GLM，你看不到报错；3 次后熔断打开，其他正常会话也被一起切走。

4. **5 小时窗口的算法和官方不一致。**
   - 官方是[从第一条消息起算，5 小时后整体清零](https://support.claude.com/en/articles/11647753-how-do-usage-and-length-limits-work)，代码用的是滑动窗口。即使预算和计数都完全准确，模拟中上游第 5 小时已清零，守卫到 8.3 小时才稳定切回。
   - 计时用的 `time.monotonic()` 在 macOS 睡眠时不走，合盖一晚，守卫仍以为是昨晚。你这台机器开机以来已有 3.3 小时睡眠没计入。

5. **重启后加载的历史用量是错的。** 库里的时间带 `T`，查询用的是空格格式，按字符串比较会把截止时间当天（UTC）的记录全算进来（`db.py:91`）。名义 5 小时，实际回看 5 到 29 小时，北京时间 13 点前最严重。现在计数偏小所以看不出来，补上缓存 token 后，重启就可能误切，两处要一起修。

## 其次

- **备用后端出错时不回主后端。** 预算只是估计，主后端可能还能用。实测 GLM 报错时，流式连接直接中断，非流式收到 GLM 的 429，主后端都没被尝试。
- **中途断开的请求不计用量。** 比如按 Esc 打断，守卫和数据库都没有记录。
- **没有测试和文档。** 现有 24 个测试全过，但没有一个覆盖守卫或路由。另外守卫默认关闭，配置里不加 `quota_guard` 段不会生效。

## 建议方向

别再猜 token 预算，改读上游响应头。固定预算本来就不稳：[1 月 3 日前的官方促销](https://support.claude.com/en/articles/19096155-holiday-2026-usage-promotion)期间，用量只按一半计入额度。

[第三方资料](https://www.ssdnodes.com/learn/claude-api-rate-limit-headers-explained)显示，订阅请求的响应会带这几个头：
- `anthropic-ratelimit-unified-5h-utilization`：判断是否接近额度。
- `anthropic-ratelimit-unified-status`：值为 `rejected` 表示被限额拒绝，周额度用完也可能是它。
- `anthropic-ratelimit-unified-5h-reset`：决定何时试着切回。

这能解决第 1、2、4、5 条和预算触发后的来回跳。额度错误不计入熔断、只认探测请求的成功、处理 GLM 的 thinking 块，这三处仍要单独改。我没找到这些头的官方说明，动手前先打印一次你自己的真实响应头确认。

## 假设与未验证

- 我假设你主要用 Claude Code，走流式请求和订阅登录。
- 没连真实的 Anthropic 或智谱，所以真实报错文案、响应头和 400 签名错误都只有公开资料佐证。
- 没看你的配置和 `usage.db`，你的实际缓存占比未知。
- 测试在临时副本里跑，已删除；3392 端口、`~/.coding-proxy` 和原仓库都没动。