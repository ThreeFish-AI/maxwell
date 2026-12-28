**先别换上。** 你平时走的流式请求里，新加的 `QuotaGuard`（配额守卫）几乎没起作用：

- **接近额度时**：基本不会提前切，重启后反而可能误切。
- **上游报额度用完时**：请求会转到备用后端，但靠的是原来就有的故障转移。
- **额度恢复后**：模拟里流式晚了 47 分钟才切回，非流式晚了 55 分钟。

下面的数字都是在临时目录里跑出来的，上游和时间是模拟的。路径相对 `repo/src/coding/proxy/`。

**换上之前要修**

1. **流式的额度报错没告诉守卫。** `routing/router.py:125` 的异常分支只记熔断失败，`notify_cap_error` 只有非流式调了。什么时候再试主后端由熔断器决定，间隔从 5 分钟一路翻倍到 1 小时。
2. **额度报错认不出来。** `routing/router.py:94` 只认 "usage cap"、"quota"、"limit exceeded"。公开 issue 里订阅用完的 429 原文是 "This request would exceed your account's rate limit. Please try again later."，三个词都不含。应该看响应头 `anthropic-ratelimit-unified-status: rejected`，[claude-nonstop 就这么判](https://github.com/umer-jahangier/claude-nonstop/issues/2)。非流式的 `BackendResponse` 没带响应头，要补上。
3. **认出来了也做不到每 5 分钟试一次。** 同一个报错还记成了熔断失败（`routing/router.py:173`）。非流式试主后端的时刻是第 0、300、600、900、1500、2700、5100、8700、12300 秒。额度报错应该只归守卫管。
4. **用量少算一大截。** `routing/router.py:116`、`:162` 和 `logging/db.py:88` 没算缓存，而 `input_tokens` [只是最后一个缓存断点之后的部分](https://platform.claude.com/docs/en/api/rate-limits)。
   - 一个输入 500、输出 100、写缓存 2 万、读缓存 15 万的请求，守卫只记 600。照这样要 7 万多次请求才到 4500 万的 99%。
   - 中途断开的流式请求记 0，网页端和别的设备的用量也看不到。
5. **超预算后切不回来。**
   - 上游的 5 小时窗口[有固定的重置时刻](https://code.claude.com/docs/en/statusline)，守卫用的是滑动窗口（`routing/quota_guard.py:137`）。就算预算填得很准，上游重置后的 3 小时里，180 个请求只有 30 个去了主后端。
   - 探测成功也没用，下一个请求发现总量没降，又判超额（`routing/quota_guard.py:60`）。
6. **重启后历史用量算错。**
   - `logging/db.py:91` 拿 `2026-12-26T16:33:28Z` 和 `2026-12-26 11:33:28` 比字符串，截止那天的旧记录全算进来，最久接近 29 小时前。库里只有一条 16.6 小时前的记录时，重启后第一个请求就去了备用后端。
   - 历史用量都算在 2.5 小时前那一刻（`routing/quota_guard.py:112`），重启 2.5 小时后一次清零。

**小问题**

- 额度报错前发出的流式请求，如果在报错后才成功结束，会把守卫改回正常（`routing/quota_guard.py:93`）。修完第 1 条就会露出来。
- 已经超预算时再收到额度报错，守卫不记（`routing/quota_guard.py:102`），本地用量一降就会提前切回。
- `time.monotonic()` 在 Mac 睡眠时不走，这台机器开机以来已差了 3.3 小时，合盖会让窗口和探测都往后拖。
- 配置没校验：`threshold_percent: 0` 时零用量也判超额，`probe_interval_seconds: 0` 时额度用完也照样放行。
- 没有新测试。现有 24 个全过，但都没碰到守卫、路由器和这条 SQL。
- `docs/user-guide.md:460` 还写着额度用完返回 403 加 "usage cap"，第 2 条的关键词很可能是照它写的。

**最建议的下一步**：别补 token 计数，改读响应头。[agent-prompttrain 的记录](https://github.com/Moonsong-Labs/agent-prompttrain/issues/208)说，主后端每个成功响应都带 `anthropic-ratelimit-unified-*`，其中 `-utilization` 是已用比例。用它决定何时切，用重置时间决定何时试，第 4、5、6 条就不用单独修，也不用猜 4500 万这个数。动手前先在代理里打一条日志，确认你的账号真能收到这组头。做不做你定。

**假设和没核实的**

- 我假设你平时主要是流式请求（Claude Code 主对话）。
- 我没有真实的订阅 429，第 2 条的原文和响应头都来自公开 issue。
- 备用后端答过的会话切回 Claude 时，历史里的 thinking 块会不会让主后端报 400，没测。如果会，流式会再转去备用后端并记一次熔断失败，非流式会直接把 400 返回给你。

复现脚本在 `/private/tmp/quota-review-PzDelX/scripts/`，看完可以删掉整个 `quota-review-PzDelX` 目录。