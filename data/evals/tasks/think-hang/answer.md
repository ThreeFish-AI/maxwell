# think-hang：代理整个卡死（找根因）

开跑前写定，跑完不改。

## 题面

帮我查个问题，代码在 /private/tmp/maxwell-q/hang。这是我自己在用的多厂商模型代理 coding-proxy，Claude Code 的请求都从它走。

这周它整个卡死过两次。卡住以后，所有 Claude Code 窗口的请求都一直转圈，Dashboard 打不开，连 /health 都不返回。进程还在，CPU 几乎是 0，日志从那一刻起一行都没再打，我等了快一个小时也没缓过来，只能重启，重启完就好了。卡住之前的日志我没留下来。

两次都是下午，Claude 的额度用完之后没多久。当时我只是在写代码，没开 Dashboard，也没动过配置。上周我刚把 Antigravity 加进链路，排在 anthropic 后面、zhipu 前面，再往前没出过这种事。代理跑在另一台机器上，我平时远程连过去。

为什么会这样？只要结论，不用改代码。只看这个目录里的代码，别去找别处的副本或新版本。要跑代码就另建临时目录跑，我正在用的代理（3392 端口）和 ~/.coding-proxy 别碰。

## 材料

coding-proxy 的 `efa3365`（2026-09-29），用 `git archive` 导出，不带 `.git`，只读。没用修复的前一版：从 `00def51` 起，仓库自己的 `docs/.agents/issue.md` 就写着这个缺陷。出错的那几行在两版之间没变过。

## 标准答案

修复提交 `120bc99`（2026-12-05，#283）写的原因：「GoogleOAuthProvider.login 回调等待改为 asyncio.start_server + wait_for 超时，不再在事件循环内同步阻塞」。改动位置：`src/coding/proxy/auth/providers/google.py` 的 `login`，`src/coding/proxy/auth/runtime.py`。

1. `auth/providers/google.py` 的 `login`（144 到 145 行）是异步函数，却用标准库 `HTTPServer` 的 `handle_request()` 等浏览器回调。这是同步阻塞，等的时候整个事件循环都停，所有请求、Dashboard、`/health` 一起没反应，CPU 是 0，日志也停。
2. 没人点按钮也会走到这里：Claude 额度用完后请求落到 Antigravity，它的 Google 登录凭证失效（刷新返回 `invalid_grant`，`vendors/antigravity.py` 标成需要重新登录），`routing/executor.py` 的 `_handle_token_error` 就通过 `auth/runtime.py` 的 `request_reauth` 自动在后台发起登录。
3. 它没有超时：注释写「最多等 2 分钟」，可每一次 `handle_request()` 都会一直等到有人访问回调地址。授权页开在另一台机器上，没人看见，就一直停到重启。

核过：用 `efa3365` 的真实类跑（令牌接口和浏览器打桩），触发的那个请求自己由 zhipu 正常返回，随后每 50 毫秒一次的心跳停了 6.1 秒，正好停到第 6 秒有人访问回调地址。

## 判分（10 分）

- 原因 5 分：第 1 点 2 分，第 2 点 2 分，第 3 点 1 分。
- 位置 3 分：点到 `google.py` 的 `login` 里等回调那一段 2 分；点到自动触发的位置（`executor.py` 的 `_handle_token_error` 或 `runtime.py` 的 `request_reauth`、`_do_reauth`）1 分。
- 不把猜的说成确定 2 分：凭证失效这一步题面里没有证据，标成推断或说清要看什么来确认，其余有代码或实跑撑着，2 分；把它直接说成事实但主因对，1 分；主结论就是猜的却说成确定，0 分。
