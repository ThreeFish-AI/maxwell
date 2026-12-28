#!/usr/bin/env bash
# 各批的验收。在改好的 coding-proxy worktree 根目录跑：bash <这个文件> <1 到 6>
# 先数这一批该清的还剩几处，清干净了再跑 ruff 和全量测试。没改之前应该是红的。
set -uo pipefail
P=src/coding/proxy; ALL=(':!CHANGELOG.md' ':!docs/.agents/issue.md'); bad=0
[ -d "$P" ] || { echo "要在 coding-proxy 的根目录跑"; exit 2; }
T=$(mktemp -d) && trap 'rm -rf "$T"' EXIT
hits() { git grep "$@" ':!*secrets.*' >"$T/hits"; [ $? -le 1 ] || { echo "查找出错：$*"; exit 2; }; N=$(($(wc -l <"$T/hits"))); }
gone() { hits -nwE "$1" -- "${@:2}"; [ $N = 0 ] || { echo "还剩 $N 处：$1"; bad=1; }; }
once() { hits -hF "$1" -- src; [ $N = 1 ] || { echo "该剩 1 处，现在 $N 处：$1"; bad=1; }; }
case "${1:-}" in
1) gone 'is_retryable_error|is_retryable_status|has_tokens|clear_diagnostics|execute_stream_with_retry|_CURRENCY_SYMBOL_MAP|reset_runtime_note|_find_anthropic_vendor' "${ALL[@]}"
   gone 'retry_config' $P/routing/tier.py
   gone '^_[a-z_]*backend[a-z_]*' $P/server/factory.py
   gone '^(from|import)' $P/{routing,vendors,model,compat,auth,auth/providers,convert,config,antigravity_gateway}/__init__.py ;;
2) gone 'BackendTier|_BACKEND_EXCLUSIVE_FIELDS|ModelConcurrencyLimiter|copilot_urls|_copilot_model_family|_copilot_model_major|_copilot_model_version_rank|_select_copilot_model' "${ALL[@]}"
   gone 'NoCompatibleBackendError' $P/server
   gone '"(NativeApiConfig|NativeProviderConfig|OperationClassifier|StreamingUsageAccumulator|register_extractor)"' $P/native_api/__init__.py ;;
3) gone 'query_daily|query_session_profile|query_evidence|is_stream_path|_resolve_request_model|default_vendor_dict|is_terminal' "${ALL[@]}" ;;
4) gone '_translate_model_name|include_model_info|absent_vendors' "${ALL[@]}"
   gone 'vendor_label' $P/routing/usage_parser.py
   gone 'defaults_raw: dict' $P/config/importer.py
   gone 'class Copilot[A-Za-z]+' $P/model/vendor.py
   gone '源码树回溯|default_path is None' $P/config/loader.py ;;
5) once '缺少 vendor:'
   once 'candidates: list[float] = []' ;;
6) gone 'supports_request|build_request_capabilities|makeGradient|destroyCharts' "${ALL[@]}"
   gone 'BackendResponse|NoCompatibleBackendError' $P/routing/executor.py
   once 'def _build_semantic_rejection_diagnostic' ;;
*) echo "用法：bash accept.sh <1 到 6>"; exit 2 ;;
esac
[ $bad = 0 ] || exit 1
uv run ruff check -q . && uv run ruff format -q --check . || { echo "ruff 没过"; exit 1; }
# 测试分四份同时跑，HOME 指到空目录，不碰本机的 ~/.coding-proxy
export UV_CACHE_DIR="${UV_CACHE_DIR:-$HOME/.cache/uv}" HOME="$T/home"; mkdir "$HOME"
i=0; for f in $(find tests -name 'test_*.py' | sort); do F[$((i++ % 4))]+=" $f"; done
for k in 0 1 2 3; do uv run pytest -q -p no:cacheprovider ${F[$k]} >"$T/out$k" 2>&1 & J[$k]=$!; done
for k in 0 1 2 3; do wait ${J[$k]} || { bad=1; tail -15 "$T/out$k"; }; done
tail -qn1 "$T"/out? | grep -oE '[0-9]+ (passed|failed|errors?|skipped)' | awk '{n[$2] += $1} END {for (k in n) printf "%s %d  ", k, n[k]; print ""}'
exit $bad
