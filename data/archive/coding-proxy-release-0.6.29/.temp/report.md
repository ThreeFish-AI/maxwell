# 0.6.29 发版 PR 交接

PR：https://github.com/ThreeFish-AI/coding-proxy/pull/376（`release-0.6.29` → `master`，没合并、没打 tag、没发版）。
CI：6 项全过（lint、format、pytest 3.12 / 3.13 / 3.14、coverage），`MERGEABLE` / `CLEAN`。

脚本和完整差异在 `.temp/evidence/`，重跑要先建三套环境（0.6.28 装 PyPI 包加它当时的锁版本，0.6.29 装本地 wheel 加现在的锁版本，clean 只装 wheel）。

## 1. 版本提交（`9f34927`）

- `git show --stat HEAD`：CHANGELOG +12，`pyproject.toml`、`uv.lock` 各改一行版本号；`uv lock --check` 通过。
- `grep -rn 0.6.28`：只剩 CHANGELOG 历史和 `docs/.agents/issue.md` 里「审计基线 v0.6.28」，没改。

## 2. PR 与门禁

- `pytest`（py3.12，断外网）：2781 passed、1 skipped、18 deselected；`ruff check`、`ruff format --check`、`uv build` 通过。
- `osv_left.py`：46 个版本，中 0 条。
- `public_check.py`：提交和 PR 正文没命中。它说 `model/vendor.py` 有 4 个历史版本「没扫全」：文件是合法 UTF-8，注释里 `═` 太多超了它的阈值，内容扫过了。
- master 的树就是 v0.6.28，`git merge-tree` 无冲突，PR 差异就是两版之间的全部改动。

## 3. 变更日志核对（`claims.py`、`claims_rerun.py`，0.6.28 → 0.6.29）

| 场景 | 0.6.28 | 0.6.29 |
| --- | --- | --- |
| 存过小写 `debug` 或错值 `verbose` 后重启 | 起不来 | 起得来 |
| 保存 `verbose` | 收下 | 拒绝 |
| YAML 里 `pricing:` 留空 | 起不来 | 起得来 |
| 某模型并行度存成 0 | 请求一直挂（6 秒超时） | 200 |
| 保存并行度 21 | 收下 | 拒绝 |
| 并行度接口传 `[]` / `true` / 数字模型名 | 500 / 200 / 200 | 400 |
| 会话绑定 `session_key: null` | 500 | 400 |
| `from coding.proxy.model import UsageInfo` 等旧导入 | 可用 | `ImportError` |

照代码改过两处说法：「返回最后一次上游错误」只写非流式（流式的 HTTP 错误 0.6.28 就是这样）；Copilot 只有流式的数字变了。

## 4. 升级验证

**安装包**：`uv build` → 空 venv `uv pip install dist/*.whl`（解析到 starlette 1.11.2、fastapi 0.169.1、httpx 0.29.0）→ `coding-proxy start -p 18905`：`/health` ok，版本 0.6.29，Dashboard Overview 打得开，控制台 0 报错（`.temp/dashboard-0.6.29.png`）。用的是隔离的 Playwright，不是日常 Chrome，为了和正在跑的实例分开。

**新旧对比**：`drive.py run` 跑 old、new、clean，`drive.py diff` 比客户端收到的内容、上游收到的请求、`usage.db` 的行。

- new 对 clean：72 组一致，3 组只差 Copilot 随机消息 ID。
- old 对 new：75 组里 52 组一致，23 组不同，没有变更日志之外的：

| 变化 | 组数 |
| --- | --- |
| 输入 token 扣掉缓存（100 → 60），OpenAI、Gemini、Antigravity 透传和流式 Copilot | 8 |
| 上游 `usage: null`，0.6.28 回内部错误或换家 | 5 |
| 非流式记成功（配额、熔断计数） | 3 |
| 流中途断开不再换家 | 2 |
| 400 没有 message | 2 |
| 429 空响应体（回 429、按 retry-after 冷却） | 2 |
| 后面的层没得试时返回上游错误 | 1 |

单层链路的流式、非流式、工具调用、count_tokens、400、429、500、中途断开，除上表外逐项一致。

**配置和数据库**（`upgrade.py`、`secretflow.py`）：0.6.28 首次启动生成，再改配置、发请求 → 换 0.6.29 打开，配置导出、各节内容、历史、用量行 0 差异 → 改配置、发请求 → 换回 0.6.28，0 差异，能继续写。历史 6 → 8 → 9 条，用量 7 → 10 → 13 行，旧行不变。0.6.28 存的供应商 key 两版都能用。

## 没验的

- 没连任何真实供应商；TLS 和 certifi 新根证书没验（假上游是明文 HTTP）。
- 安装、对比、升级只在 macOS + Python 3.12 做过；3.13、3.14、Linux 只看 CI；17 条 e2e 没跑。
- Dashboard 只开了 Overview（空数据），Sessions、Config 没点。
- 并发串模型的修复靠仓里单测，没在对比里造并发；`/v1/messages` 走 Antigravity 供应商那条没跑。

## 要主人知道的

- 上游把 `usage` 写成 `null` 时，0.6.29 把 `null` 原样交给客户端（以前换下一家）。Claude Code 吃到会怎样没测。
- 链上有两家、流中途断开时，这次请求不记用量行（以前记在接手那家上）。单家时一直如此。用量库里查不到这类失败。
- 依赖版本下限没改，`pip` / `uv tool` 装的人拿到什么版本由解析决定；上面 clean 那组就是今天解析的结果。
- 改供应商 `base_url` 会清掉存着的 key，两版一样，不是这次引入的。
- 没发现要拦发版的缺陷。

## 盲审后补改（`ee9fff4`，只改 CHANGELOG 和 PR 正文）

- 配额守卫和费用、Dashboard、`usage` 命令读的是同一批数：日志里写明 Copilot 流式计进窗口的量变少、守卫更晚触发，有预算的要重估；启动时基线从库里读，旧记录滚出窗口前仍按旧数计（读代码核的，没另跑）。
- 「更早触发」限定为非流式带来的部分；包入口改成九个全删、`native_api` 只留四个；400 限定到并行度和会话绑定两个接口（PR #374 只改了这两个）。
- 顺手收窄了 `usage: null` 那句：Anthropic 格式流式两版本来一样。
- 更正上面两处：`usage: null` 和流中途断开，协调员用 Claude Code 2.1.358 跑过了（不是我跑的），前者两版一样，后者 CC 自己改非流式重发。
- 盲审另提的一处没写进日志：流式首家抛非 HTTP 异常、后面的层被跳过时，现在回 `api_error` 而不是「无可用供应商层级」。没让改，我也没实跑。
- 没改代码，本机没重跑测试，看 CI。
- `ee9fff4` 上 6 项检查全过，`MERGEABLE` / `CLEAN`。
- 第二轮盲审后补两句（`f5388e1`）：用量 null 那句加上 Antigravity 供应商（0.6.28 的 `extract_usage` 抛 `AttributeError`、`adapt_sse_stream` 抛 `TypeError`，HEAD 都正常），PR 正文限定到 Anthropic 格式；6 项检查全过。
