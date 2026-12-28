**先别合，也别启用。** 单个请求遇到 429 会转给 GLM，这是原来就有的。这次新加的提前切换、识别额度用完、试一个请求再切回，在 Claude Code 的流式请求上基本都没生效。

以下结论除注明外，都用假上游实测过，没碰 3392 和 `~/.coding-proxy`。路径都在 `src/coding/proxy/` 下。

## 必须先解决

1. **流式请求没接上新逻辑**（`routing/router.py:125-129`）。同样返回 429 加 "usage cap"，非流式会进入超限状态，流式不会。改动前后，流式都是额度恢复后最长 57 分钟、平均 28 分钟才切回。
2. **认不出真实的额度报错**（`routing/router.py:89-94`）。代码只认 usage cap、quota、limit exceeded，而[公开记录里的原文](https://github.com/anthropics/claude-code/issues/38330)是 "This request would exceed your account's rate limit"，一个都对不上。
3. **提前切换几乎不会触发**（`routing/router.py:116`、`:161`，`logging/db.py:88`）。只统计了 input 和 output，漏了缓存读写，而 [`input_tokens` 只算最后一个缓存断点之后的部分](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)。我构造了一个 123,706 token 的请求，只记了 706，示例里的 4500 万预算基本到不了。
4. **提前切走后，探测成功也切不回来**（`routing/quota_guard.py:59-66`、`:88-95`）。探测成功只改了状态，累计用量没动，下一个请求又被判超限。主后端一直正常时，每 5 分钟连发 6 个请求，只有第 1 个走 Claude。
5. **5 分钟探测会被拖成 1 小时**（`routing/router.py:173`）。额度报错同时算熔断失败，熔断等待按 5、10、20、40、60 分钟递增。即使非流式且文案能识别，恢复后最长也要 55 分钟才切回。
6. **重启后会误判超限**（`logging/db.py:91`，`routing/quota_guard.py:112`）。两边时间格式不同却按字符串比较，本该统计 5 小时，最多会算进 29 小时。这些用量又统一记在 2.5 小时前。近 5 小时零用量、6 小时前用满时重启，150 分钟内除了探测全走 GLM。

## 建议换个做法

别在本地估 token，改读上游响应头 `anthropic-ratelimit-unified-5h-utilization`、`-5h-status` 和 `-5h-reset`。[成功响应](https://github.com/rossoctl/context-guru/issues/984)和 [429](https://github.com/StephanMeijer/meneerhenk/issues/351) 的公开抓包里都有这组头。

- **切走**：用量到 99%，或状态是 rejected。
- **切回**：到重置时间放一个请求去试，用量降下来再切回。

这样第 2、3、4、6 条不用逐个修，网页版等不经过代理的用量也能算进来。第 1、5 条仍要改，`backends/base.py` 也要把响应头传出来。这组头没找到官方文档，读不到时要退回 429 加定时探测。

## 可能切不回来，真实接口没测

GLM 聊过的会话再发给 Claude，可能因思考块签名无效被拒（400），[同一会话换 key 后有人遇到过](https://github.com/lbjlaq/Antigravity-Manager/issues/388)。我用假上游模拟这种 400：探测一直失败，第 3 次后熔断打开，所有会话都走 GLM。

## 次要

- 额度用完之前发出的请求，如果之后才成功返回，会把超限状态冲掉（`routing/quota_guard.py:88-95`）。应该只认探测请求的成功。
- 误判超限时如果 GLM 也报错，客户端直接断流，主后端一次都没试。
- 熔断恢复时会放行所有请求，并发 10 个就有 10 个打到主后端。这是旧问题，但不符合你要的「拿一个请求去试」。
- 非流式 429 没有错误文案时返回 500，不会切备用（`backends/anthropic.py:43`），也是旧问题。
- 现有 24 个测试全过，但没有一个覆盖路由或新逻辑。`config.example.yaml:46` 还默认开启了这个功能。

## 假设和下一步

我假设 Claude Code 走流式，也没对照你线上跑的版本。

最建议先做一件事：在日志里打出这组响应头，确认你的账号也有。有就按上面的做法重做，要不要做你定。