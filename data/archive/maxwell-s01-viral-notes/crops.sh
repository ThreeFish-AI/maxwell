#!/bin/bash
# 用法: crops.sh <输出png> "<lang-frame: x0,y0,x1,y1>"...   从 .temp/audit 取静帧裁局部，竖着拼
cd /Users/cm.huang/orca/workspaces/maxwell/s01-viral || exit 1
uv run --no-project --with pillow python3 .temp/crops.py "$@" 2>&1 | tail -1
