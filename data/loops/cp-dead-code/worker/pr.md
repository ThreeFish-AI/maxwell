refactor(DeadCode): 删除没用或重复的函数、旧名字和包入口转发，源码净减 458 行

## 变更摘要

- **不兼容提示**：只影响在 Python 里直接导入这些名字的代码，`coding-proxy` 命令、HTTP 路由和配置键不变。
  - `coding.proxy` 下的 `routing`、`vendors`、`model`、`compat`、`auth`、`auth.providers`、`convert`、`config`、`antigravity_gateway` 九个包入口不再转发子模块里的名字。`from coding.proxy.model import UsageInfo` 这类写法会抛 `ImportError`，要写全路径：`from coding.proxy.model.vendor import UsageInfo`。
  - 只 `import` 包名就去访问子模块的写法，要改成显式导入子模块。
  - `coding.proxy.native_api` 不再提供 `NativeApiConfig`、`NativeProviderConfig`、`OperationClassifier`、`StreamingUsageAccumulator`、`register_extractor`。
  - 模块 `coding.proxy.vendors.copilot_urls` 删除，改从 `coding.proxy.vendors.copilot_models` 导入。
  - `BackendTier`、`ModelConcurrencyLimiter`、`_select_copilot_model` 等文档没承诺保留的旧名字删除；`docs/arch/vendors.md` 第 7 节的 10 个旧名字保留到 v2。
- 删掉没有调用方的函数和字段，如 `is_retryable_error`、`VendorTier.retry_config`、`execute_stream_with_retry`。
- 用到旧名字的四份测试改用新名字，删掉一条只测别名的用例。
- 新增对外接口快照测试 `tests/test_interface_snapshot.py`，先于删除提交，钉住 HTTP 路由、CLI 参数和配置键。
- 同步更新文档和注释，`docs/.agents/issue.md` 登记 I-030。

## 动机

重命名和合并模块时留下的别名、垫片和包入口转发一直没有清点引用，仓内代码实际直接从子模块导入。这些名字没用或重复，改代码时还得跟着照顾。

## 验证

- 全量测试 2565 条通过，0 失败。
- 对外接口快照（路由、CLI 参数、配置键与默认值）通过，快照文件在删除提交里没有改动。
- 每个模块在全新进程里单独导入都行，清空包入口没有露出循环导入。
- 起服务（临时目录、断外网、无凭证）打 7 个请求，状态码和响应开头与改动前一致。
- `ruff check` 和 `ruff format --check` 通过。
- 没跑：17 条 e2e，以及要连 GitHub Copilot 的 `test_copilot_stream_421_retries_alternate_base_url`。

## 风险点

- 仓库外的脚本如果从上述包入口或旧名字导入，升级后会 `ImportError`；有没有人这么写，无法确认。
- 不涉及数据和配置格式，回滚本 PR 即可恢复。
- 只剩测试在用的函数、没人读的参数与字段等同类项不在本 PR。

🤖 Generated with [Claude Code](https://claude.com/claude-code)
