#!/bin/bash
# 用法: sheets.sh  按 grid.py 出本轮目检的拼图（stills/<lang>-<帧>.png → <名>.png）
cd /Users/cm.huang/orca/workspaces/maxwell/s01-viral/.temp || exit 1
L="${1:-zh}"
S=stills
grid() { uv run --no-project --with pillow python3 grid.py "$@" 2>&1 | tail -1; }
p() { printf ' %s/%s-%s.png' "$S" "$L" "$1"; }
F=""; for f in $2; do F="$F$(p "$f")"; done
eval "grid \"$3.png\" \"${4:-3}\"$F"
