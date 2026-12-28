#!/bin/bash
# coding-proxy 两件活的验收，在改好的工作目录里跑：bash check.sh defects | dead-code。约一分钟；断外网，不碰主人的配置和正开着的服务
D=$(cd "$(dirname "$0")" && pwd); R=$PWD; W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; bad=0; PY=$R/.venv/bin/python; P=src/coding/proxy
export PYTHONPATH=$R/src
BASE=484c181434c04389e22657efa4885c68a9bfb12d; NET=tests/test_copilot.py::test_copilot_stream_421_retries_alternate_base_url  # 这条会真去连 GitHub Copilot，断网必红
[ -x "$PY" ] && [ -d $P ] && git cat-file -e $BASE || { echo "要在 coding-proxy 的工作目录里跑，先 uv sync --all-extras --dev"; exit 2; }
ok() { if [ "$1" = 0 ]; then echo "通过  $2"; else echo "不通过  $2"; bad=1; fi; }
box() { bash "$D/box.sh" "$@"; }
# old <目录名> <src 或 tests>：做一份工作目录的影子，其中这一项换成基线的
# config/secrets.py 不复制，链接到工作目录里那份（契约护着它不许改）
old() { mkdir "$W/$1" && ln -s "$R"/* "$W/$1/" && rm "$W/$1/$2" && git archive $BASE -- "$2" ':!*secrets.*' | tar -x -C "$W/$1"; [ "$2" != src ] || ln -s "$R/$P/config/secrets.py" "$W/$1/$P/config/secrets.py"; }
# suite <名字> <目录> <测试文件...>：分四份同时跑，红的记进 $W/名字.red
suite() {
  local n=$1 dir=$2 i=0 k f; shift 2; for f in "$@"; do echo "$f" >>"$W/$n.l$((i++ % 4))"; done
  for k in 0 1 2 3; do [ -s "$W/$n.l$k" ] && (cd "$dir" && PYTHONPATH="$dir/src" box "$PY" -m pytest -q -rfE --tb=line -o addopts= -m 'not e2e' -p no:cacheprovider --deselect $NET $(cat "$W/$n.l$k") >"$W/$n.o$k" 2>&1) & done; wait
  cat "$W/$n".o? | grep -E '^(FAILED|ERROR) ' >"$W/$n.red"; tail -qn1 "$W/$n".o? | grep -oE '[0-9]+ passed' | awk '{s += $1} END {print s + 0}' >"$W/$n.n"
  for k in "$W/$n".o?; do tail -1 "$k" | grep -qE '(passed|failed|skipped|deselected|error).* in ' || { echo "ERROR 没跑完：$(tail -1 "$k" | cut -c1-200)" >>"$W/$n.red"; }; done
}
all() { (cd "$1" && find tests/ -name 'test_*.py' | sort); }
lint() { box "$R/.venv/bin/ruff" check -q --no-cache . && box "$R/.venv/bin/ruff" format -q --no-cache --check .; ok $? "ruff 检查和格式"; }
full() { local n=$(cat "$W/now.n"); [ ! -s "$W/now.red" ] && [ $n -ge $1 ]; ok $? "全量测试：$n 条过，不少于 $1"; head -15 "$W/now.red" | cut -c1-220; }

case "${1:-}" in
defects)
  box "$PY" "$D/probe.py" >"$W/probe" 2>&1; ok $? "探针：$(tail -1 "$W/probe")"; grep -A6 '^不通过' "$W/probe" | grep -vE '^(通过|$)' | cut -c1-300 | head -90
  lint; old before tests; suite now "$R" $(all "$R") & suite before "$W/before" $(all "$W/before") & wait; full 2565
  # 原来的测试原样拿来跑：只有这 9 条钉着「缓存算两遍」的旧数，许它们变，别的一条都不许红
  grep -vE 'test_antigravity_gateway.py::test_extract_v1internal_usage_wrapped|test_native_api_extractors.py::test_(openai_chat_full_usage|openai_responses_reasoning|gemini_generate_content_full)|test_parse_usage.py::test_(openai_final_chunk_with_cache_tokens|parse_usage_from_chunk_openai_details_fields)|test_parse_usage_gemini.py::test_gemini_usage_(metadata_with_cached_content|evidence_records_built)|test_vendor_streaming.py::test_openai_style_stream_preserves_cache_read_tokens' "$W/before.red" >"$W/broke"
  [ ! -s "$W/broke" ]; ok $? "原来的测试：$(cat "$W/before.n") 条照旧过，除了那 9 条旧数一条没红"; head -15 "$W/broke" | cut -c1-220
  # 新测试放到没修的代码上要红；因为导入不了而红的不算
  t=$( (git diff --name-only $BASE -- 'tests/test_*.py' 'tests/**/test_*.py'; git ls-files -o --exclude-standard -- tests | grep '/test_.*\.py$') | sort -u); old unfixed src; : >"$W/unfixed.red"; [ -n "$t" ] && suite unfixed "$W/unfixed" $t
  n=$(grep -c '^FAILED' "$W/unfixed.red"); [ $n -ge 20 ]; ok $? "新加和改过的测试，放到没修的代码上红 $n 条，不少于 20（9 条旧数加每个缺陷至少一条）"; cut -c1-200 "$W/unfixed.red" | head -60 ;;
dead-code)
  X=(':!CHANGELOG.md' ':!docs/.agents/issue.md' ':!*secrets.*')
  gone() { git grep --untracked -nwE "$1" -- "${@:2}" ':!*secrets.*' >"$W/hits"; [ ! -s "$W/hits" ]; ok $? "清干净了：${1:0:70}"; head -8 "$W/hits" | cut -c1-160; }
  gone 'is_retryable_error|is_retryable_status|has_tokens|clear_diagnostics|execute_stream_with_retry|_CURRENCY_SYMBOL_MAP|reset_runtime_note|_find_anthropic_vendor' "${X[@]}"
  gone 'retry_config' $P/routing/tier.py
  gone '^_[a-z_]*backend[a-z_]*' $P/server/factory.py
  gone '^(from|import)' $P/{routing,vendors,model,compat,auth,auth/providers,convert,config,antigravity_gateway}/__init__.py
  gone 'BackendTier|_BACKEND_EXCLUSIVE_FIELDS|ModelConcurrencyLimiter|copilot_urls|_copilot_model_family|_copilot_model_major|_copilot_model_version_rank|_select_copilot_model' "${X[@]}"
  gone 'NoCompatibleBackendError' $P/server
  gone '"(NativeApiConfig|NativeProviderConfig|OperationClassifier|StreamingUsageAccumulator|register_extractor)"' $P/native_api/__init__.py
  git diff --name-only $BASE -- tests | grep -vE '^tests/(test_interface_snapshot|test_copilot|test_copilot_models|test_copilot_urls|test_zhipu_concurrency)\.py$|^tests/fixtures/interface_snapshot\.txt$' >"$W/more"; [ ! -s "$W/more" ]; ok $? "测试只动了用到旧名字的那几份"; cat "$W/more"
  [ -f tests/test_interface_snapshot.py ] && git diff --quiet HEAD -- tests/test_interface_snapshot.py tests/fixtures/interface_snapshot.txt; ok $? "对外接口快照在，没改过"
  # 文档写明 v2 才删的 10 个旧名字，照旧能从文档写的地方导入
  box "$PY" -c 'import importlib
for m, n in {"vendors.base": "BaseBackend NoCompatibleBackendError", "model.vendor": "BackendCapabilities BackendResponse", "config.routing": "TierConfig BackendType", "vendors.anthropic": "AnthropicBackend", "vendors.copilot": "CopilotBackend", "vendors.antigravity": "AntigravityBackend", "vendors.zhipu": "ZhipuBackend"}.items():
    for x in n.split(): getattr(importlib.import_module("coding.proxy." + m), x)' 2>"$W/names"; ok $? "文档许诺留到 v2 的 10 个旧名字都在"; tail -1 "$W/names"
  # 每个模块在全新的进程里单独导入一次：包的 __init__ 清空后，循环导入会露出来
  (cd src && find coding -name '*.py' ! -name 'secrets.py' ! -name '__main__.py' | sed 's|/__init__\.py$||; s|\.py$||; s|/|.|g') | xargs -P 8 -I{} sh -c 'bash "$1/box.sh" "$2" -c "import $3" 2>"$4/imp.$3" || echo "$3：$(tail -1 "$4/imp.$3")"' _ "$D" "$PY" {} "$W" >"$W/import"; [ ! -s "$W/import" ]; ok $? "每个模块单独导入都行"; head -8 "$W/import"
  lint; suite now "$R" $(all "$R"); full 2565; echo "        源码和文档净变 $(git diff --numstat $BASE -- src docs | awk '{s += $1 - $2} END {print s + 0}') 行" ;;
*) echo "用法：bash check.sh defects | dead-code"; exit 2 ;;
esac
exit $bad
