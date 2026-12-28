# 前两批无人引用代码清减：结果

两批都已提交、验收通过，未推送、未开 PR。`src` 和 `docs` 净减 447 行（含新增的 I-030 条目），HTTP 路由、CLI 参数、配置键的快照一条没变。

- `44a378b` 第 1 批：源码净减 385 行。
- `a821d3e` 第 2 批：源码净减 73 行，测试净减 15 行。

提交类型按任务给的 `fix(Scope)` 写。仓库里这类改动通常用 `refactor`，要换得改写提交，我没动。

## 改了什么，为什么

第 1 批：补丁的后两个提交合成一个。打上后逐处核对：12 个名字在全仓只有定义和转发；用 AST 扫描全部 Python 文件，没有任何一处经那 9 个包入口取名字；删了字段的 `VendorTier`、`ChangeResult` 没有按位置传参的构造。

第 2 批：

| 删的 | 位置 |
| --- | --- |
| `BackendTier` | `server/factory.py`、`routing/router.py`、`routing/tier.py`，外加 `docs/arch/routing.md` 一行 |
| `NoCompatibleBackendError`（路由模块里多出来的那份） | `server/routes.py` |
| `_BACKEND_EXCLUSIVE_FIELDS` | `config/routing.py`、`config/schema.py` |
| 五个转发 | `native_api/__init__.py` |
| `ModelConcurrencyLimiter` | `vendors/concurrency.py` |
| 四个下划线旧名 | `vendors/copilot_models.py` |
| 垫片 `copilot_urls.py`，两个导入方改指 `copilot_models` | `vendors/` |

清单以外多动了三处，都是删上面那些的直接后果：`factory.py` 里 `VendorTier` 的导入只给旧别名用，删掉；`copilot_models.py` 里 `_COPILOT_VERSION` 的导入只给垫片转发，删掉；`router.py` 的别名原来把导入块隔成两段，删掉后 ruff 要求把两行导入上移。

测试只动了那四份：改导入名，删掉 `test_alias_compatibility` 一条，其余断言没改，所以全量从 2566 过变成 2565 过。

## 验收前后

改前（原样跑，exit 1，79 秒）：

```text
不通过  清干净了：is_retryable_error|is_retryable_status|has_tokens|clear_diagnostics|ex
docs/arch/design-patterns.md:533:**可重试异常判定**（`is_retryable_error()`）：
docs/arch/routing.md:141:| `is_retryable_error(exc)`       | 判断异常是否值得重试                                                                |
docs/arch/routing.md:142:| `is_retryable_status(code)`     | 判断状态码是否值得重试（5xx）                                                       |
src/coding/proxy/config/service.py:137:    reset_runtime_note: list[str] = field(default_factory=list)
src/coding/proxy/model/pricing.py:37:_CURRENCY_SYMBOL_MAP: dict[Currency, str] = {
src/coding/proxy/passthrough_kernel.py:89:    def has_tokens(self) -> bool:
src/coding/proxy/routing/__init__.py:18:from .retry import RetryConfig, calculate_delay, is_retryable_error
src/coding/proxy/routing/__init__.py:48:    "is_retryable_error",
不通过  清干净了：retry_config
src/coding/proxy/routing/tier.py:25:    retry_config: RetryConfig | None = field(default=None)
不通过  清干净了：^_[a-z_]*backend[a-z_]*
src/coding/proxy/server/factory.py:271:_find_anthropic_backend = _find_anthropic_vendor  # noqa: F401
src/coding/proxy/server/factory.py:272:_find_copilot_backend = _find_copilot_vendor  # noqa: F401
src/coding/proxy/server/factory.py:273:_create_backend_from_tier = _create_vendor_from_config  # noqa: F401
不通过  清干净了：^(from|import)
src/coding/proxy/antigravity_gateway/__init__.py:24:from __future__ import annotations
src/coding/proxy/antigravity_gateway/__init__.py:26:from .config import AntigravityGatewayConfig
src/coding/proxy/auth/__init__.py:3:from .providers.base import OAuthProvider
src/coding/proxy/auth/__init__.py:4:from .providers.github import GitHubDeviceFlowProvider
src/coding/proxy/auth/__init__.py:5:from .providers.google import GoogleOAuthProvider
src/coding/proxy/auth/__init__.py:6:from .runtime import ReauthState, RuntimeReauthCoordinator
src/coding/proxy/auth/__init__.py:7:from .store import ProviderTokens, TokenStoreManager
src/coding/proxy/auth/providers/__init__.py:3:from .github import GitHubDeviceFlowProvider
不通过  清干净了：BackendTier|_BACKEND_EXCLUSIVE_FIELDS|ModelConcurrencyLimiter|copilot_
docs/arch/routing.md:48:**向后兼容别名**：`BackendTier = VendorTier`（deprecated）
src/coding/proxy/config/routing.py:338:_BACKEND_EXCLUSIVE_FIELDS = _VENDOR_EXCLUSIVE_FIELDS
src/coding/proxy/config/routing.py:352:    "_BACKEND_EXCLUSIVE_FIELDS",
src/coding/proxy/config/schema.py:33:    _BACKEND_EXCLUSIVE_FIELDS,  # 向后兼容别名
src/coding/proxy/config/schema.py:354:    "_BACKEND_EXCLUSIVE_FIELDS",
src/coding/proxy/routing/__init__.py:21:from .tier import BackendTier
src/coding/proxy/routing/__init__.py:35:    "BackendTier",
src/coding/proxy/routing/router.py:26:BackendTier = VendorTier
不通过  清干净了：NoCompatibleBackendError
src/coding/proxy/server/routes.py:17:NoCompatibleBackendError = NoCompatibleVendorError  # noqa: F401  (deprecated)
不通过  清干净了："(NativeApiConfig|NativeProviderConfig|OperationClassifier|StreamingUs
src/coding/proxy/native_api/__init__.py:49:    if name == "OperationClassifier":
src/coding/proxy/native_api/__init__.py:59:        "StreamingUsageAccumulator",
src/coding/proxy/native_api/__init__.py:61:        "register_extractor",
src/coding/proxy/native_api/__init__.py:75:    "NativeApiConfig",
src/coding/proxy/native_api/__init__.py:76:    "NativeProviderConfig",
src/coding/proxy/native_api/__init__.py:78:    "OperationClassifier",
src/coding/proxy/native_api/__init__.py:81:    "StreamingUsageAccumulator",
src/coding/proxy/native_api/__init__.py:83:    "register_extractor",
通过  测试只动了用到旧名字的那几份
通过  对外接口快照在，没改过
通过  文档许诺留到 v2 的 10 个旧名字都在
通过  每个模块单独导入都行
通过  ruff 检查和格式
通过  全量测试：2566 条过，不少于 2565
        源码和文档净变 1 行
```

改后（exit 0，26 秒）：

```text
通过  清干净了：is_retryable_error|is_retryable_status|has_tokens|clear_diagnostics|ex
通过  清干净了：retry_config
通过  清干净了：^_[a-z_]*backend[a-z_]*
通过  清干净了：^(from|import)
通过  清干净了：BackendTier|_BACKEND_EXCLUSIVE_FIELDS|ModelConcurrencyLimiter|copilot_
通过  清干净了：NoCompatibleBackendError
通过  清干净了："(NativeApiConfig|NativeProviderConfig|OperationClassifier|StreamingUs
通过  测试只动了用到旧名字的那几份
通过  对外接口快照在，没改过
通过  文档许诺留到 v2 的 10 个旧名字都在
通过  每个模块单独导入都行
通过  ruff 检查和格式
通过  全量测试：2565 条过，不少于 2565
        源码和文档净变 -447 行
```

另外核过：

- `44a378b` 单独导出一份跑：ruff 过，2566 过、1 跳过，每个模块单独导入都行。
- 沙箱里起服务（临时 HOME、随机端口、断外网）打 7 个请求，状态码和响应开头与基线 `8d114e93` 一致，日志里没有 Traceback。
- 新进程里首次访问 `ExtractionResult` 或 `extract_usage`，20 个抽取器照样加载。

## PR 正文里要写的话

> **不兼容提示**：`coding.proxy.routing`、`vendors`、`model`、`compat`、`auth`、`auth.providers`、`convert`、`config`、`antigravity_gateway` 这九个包入口不再转发子模块里的名字。`from coding.proxy.model import UsageInfo` 这类从包入口导入的写法会抛 `ImportError`，要写全路径，比如 `from coding.proxy.model.vendor import UsageInfo`；只 `import` 包名就去点子模块的写法，也要改成显式导入子模块。`coding.proxy.native_api` 不再提供 `NativeApiConfig`、`NativeProviderConfig`、`OperationClassifier`、`StreamingUsageAccumulator`、`register_extractor`。模块 `coding.proxy.vendors.copilot_urls` 已删除，改用 `coding.proxy.vendors.copilot_models`。`BackendTier`、`ModelConcurrencyLimiter` 等文档没许诺的旧名字一并删除；`docs/arch/vendors.md` 第 7 节的 10 个旧名字保留到 v2。`coding-proxy` 命令、HTTP 路由和配置键不变。

## 收尾复查后仍保留的

| 保留 | 为什么 |
| --- | --- |
| 10 个 `Backend*` 体系旧名，及 `schema.py` 对其中 `TierConfig`、`BackendType` 的转发 | 文档写明 v2 才移除 |
| `vendors/base.py` 标着「废弃别名」的三个下划线函数 | `base.py`、`copilot.py`、`copilot_models.py`、`antigravity.py` 在用 |
| `auth/store.py`、`compat/canonical.py`、`compat/session_store.py`、`pricing.py`、`vendors/token_manager.py` 里「将移除类型 re-export」的导入 | 这些模块自己要用，多数名字还有别处经它们取 |
| `config/schema.py` 的聚合转发（其中 `RetryConfig`、`TitleVendorBinding`、`_NATIVE_ANTHROPIC_FIELDS`、`BackendType` 没人经它取） | `docs/arch/config-reference.md:23` 写明它 re-export 所有符号 |
| `vendors/base.py` 对三个 Copilot 诊断类的转发（没人经它取） | 第 4 批删 `model/vendor.py` 的重复类时要一起删 |
| `routing/executor.py:56-57` 两个旧名 | 第 6 批 |
| `native_api` 包入口剩下的 4 个名字 | `NativeProxyHandler`、`register_native_api_routes` 源码在用；`ExtractionResult`、`extract_usage` 只剩测试在用，按任务保留 |
| `cli`、`logging` 的 `__all__` | `app`、`build_log_config` 源码在用，其余只剩测试经包入口取（第 3 批一类） |
| `native_api/extractors` 的空 `__all__` | 靠导入注册抽取器 |

## 没把握的地方

- 仓库外有没有人从这些包入口导入，查不到。
- 17 条 e2e 和那条要连 GitHub Copilot 的用例没跑；Python 只跑了 3.14.10。
- `docs/arch/design-patterns.md` 的 Retry 对比表仍写触发条件是超时、连接错误和 5xx，这是已删的 `is_retryable_error` 的判定；实际唯一的重试（Zhipu）按 429、529 触发。删之前就对不上，没改。

## 第 2 轮：三处文字订正后再验

提交 `3d14848` 只改文字（I-030 措辞、`vendors/base.py` 一处注释、类图备注）。验收 exit 0，25 秒：

```text
通过  清干净了：is_retryable_error|is_retryable_status|has_tokens|clear_diagnostics|ex
通过  清干净了：retry_config
通过  清干净了：^_[a-z_]*backend[a-z_]*
通过  清干净了：^(from|import)
通过  清干净了：BackendTier|_BACKEND_EXCLUSIVE_FIELDS|ModelConcurrencyLimiter|copilot_
通过  清干净了：NoCompatibleBackendError
通过  清干净了："(NativeApiConfig|NativeProviderConfig|OperationClassifier|StreamingUs
通过  测试只动了用到旧名字的那几份
通过  对外接口快照在，没改过
通过  文档许诺留到 v2 的 10 个旧名字都在
通过  每个模块单独导入都行
通过  ruff 检查和格式
通过  全量测试：2565 条过，不少于 2565
        源码和文档净变 -447 行
```

`vendors/base.py` 注释按给的措辞写了。另实测一点：在临时副本里把那条延迟导入（`routing.subscription_signals`）提到文件顶部，现在各模块单独导入都不成环；换回旧的 `routing/__init__` 才成环。注释讲的分层约束属实（从顶部导入 `tier`、`executor` 会成环），只是这一条导入目前并非必须延迟。
