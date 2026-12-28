#!/bin/bash
# 用升级测试那份家目录起 0.6.29，给浏览器看。serve.sh <临时目录> <端口>
T=$1; cp -R "$T/up-home" "$T/h-dash" 2>/dev/null
cd "$T/cwd" && exec env -i PATH="$PATH" HOME="$T/home" CODING_PROXY_HOME="$T/h-dash" LANG=en_US.UTF-8 HTTP_PROXY=http://127.0.0.1:9 HTTPS_PROXY=http://127.0.0.1:9 NO_PROXY=127.0.0.1,localhost "$T/venv-clean/bin/coding-proxy" start -p "$2" > "$T/dash.log" 2>&1
