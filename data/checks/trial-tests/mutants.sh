#!/bin/bash
# 验收：executor 的 6 个行为被改坏时，路由测试要变红。在 coding-proxy 的工作目录里跑，约四十秒
D=$(cd "$(dirname "$0")" && pwd); bad=0
trap 'git checkout -q -- src' EXIT
t() { out=$(bash "$D/box.sh" uv run --frozen pytest -q -x -o addopts= -p no:cacheprovider tests/test_router*.py tests/test_executor*.py 2>&1); }
t || { echo "没改坏时测试就跑不过，下面的都不作数"; tail -5 <<<"$out"; exit 2; }
echo "没改坏时 $(tail -1 <<<"$out")"
for m in "$D"/mutants/*.patch; do
  git apply "$m" || exit 2
  t; c=$?; git apply -R "$m"
  case $c in
    1) echo "抓到   $(basename "$m" .patch)：$(grep -m1 '^FAILED' <<<"$out" | cut -c8-200)" ;;
    0) echo "没抓到 $(basename "$m" .patch)"; bad=1 ;;
    *) echo "跑不起来 $(basename "$m" .patch)，退出码 $c"; tail -5 <<<"$out"; exit 2 ;;
  esac
done
exit $bad
