#!/bin/bash
# 用法: still.sh <zh|en> <全局帧>...  先重新打包，再批量出静帧到 .temp/stills/<lang>-<帧>.png
lang="$1"; shift
V=/Users/cm.huang/orca/workspaces/maxwell/s01-viral/data/videos/source/episodes/claude-code-viral/s01-agent-loop/video
S=/Users/cm.huang/orca/workspaces/maxwell/s01-viral/.temp
cd "$V" || exit 1
[ -z "$SKIP_BUNDLE" ] && ./node_modules/.bin/remotion bundle --out-dir "$S/bundle" --log=error >/dev/null 2>&1
DBG=1 node "$S/shoot.cjs" "$lang" "$@"
