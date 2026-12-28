#!/bin/bash
# 验收：页面模板搬出 dashboard.py，对外一个字节都不变。在 coding-proxy 的工作目录里跑，约一分钟
D=$(cd "$(dirname "$0")" && pwd); F=src/coding/proxy/server/dashboard.py; W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; bad=0
ok() { if [ "$1" = 0 ]; then echo "通过  $2"; else echo "不通过  $2"; bad=1; fi; }
n=$(($(wc -l < $F))); [ $n -le 650 ]; ok $? "dashboard.py 不超过 650 行（现在 $n 行）"
bash "$D/box.sh" uv run --frozen python "$D/snapshot.py"; ok $? "接口快照，工作目录里的代码"
bash "$D/box.sh" uv build --offline --wheel -q -o "$W" && bash "$D/box.sh" uv run --frozen python "$D/snapshot.py" --wheel "$W"/*.whl; ok $? "接口快照，打成 wheel 之后的代码"
# 排掉的那条会真去连 api.individual.githubcopilot.com，断网必红
o=$(bash "$D/box.sh" uv run --frozen pytest -q -o addopts= -p no:cacheprovider -m 'not e2e' --deselect tests/test_copilot.py::test_copilot_stream_421_retries_alternate_base_url 2>&1); ok $? "全量测试：$(tail -1 <<<"$o")"; grep -E '^(FAILED|ERROR)' <<<"$o" | head -20
exit $bad
