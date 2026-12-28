#!/bin/bash
# 隔离着跑一条命令：HOME 换成临时的，断外网，读不到主人的配置，连不上主人正开着的 coding-proxy；不写 .pyc，免得刚改过的文件跑到旧代码。用法：bash box.sh <命令...>
R=$(eval echo "~$(id -un)")  # 主人的家目录按账号查：$HOME 可能已经被外面换过
H=$(mktemp -d); trap 'rm -rf "$H"' EXIT; export HOME=$H UV_CACHE_DIR=${UV_CACHE_DIR:-$R/.cache/uv} PYTHONDONTWRITEBYTECODE=1
sandbox-exec -p '(version 1)(allow default)
(deny network-outbound)(allow network-outbound (literal "/private/var/run/mDNSResponder"))(allow network-outbound (remote ip "localhost:*"))
(deny network-outbound (remote ip "localhost:3392"))
(deny file-read* file-write* (subpath "'"$R"'/.coding-proxy")(subpath "'"$R"'/.claude")(subpath "'"$R"'/.codex")(subpath "'"$R"'/.gemini")(subpath "'"$R"'/.config"))' "$@"
