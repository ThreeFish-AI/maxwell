#!/bin/zsh
# 件四第 1 步：重出草渲，中英各一遍（顺序跑，避免两个 Remotion 抢同一个打包目录）
cd /Users/cm.huang/orca/workspaces/maxwell/s01-viral/data/videos/source || exit 1
T=/Users/cm.huang/.claude/skills/vibe-video
for lang in zh en; do
  echo "== render --lang $lang 开始 $(date '+%H:%M:%S')" > "/Users/cm.huang/orca/workspaces/maxwell/s01-viral/.temp/r5-draft-$lang.log"
  uv run --no-project $T/scripts/pipeline.py --project episodes/claude-code-viral/s01-agent-loop render --lang $lang >> "/Users/cm.huang/orca/workspaces/maxwell/s01-viral/.temp/r5-draft-$lang.log" 2>&1
  echo "== render --lang $lang 结束 $(date '+%H:%M:%S') 退出码 $?" >> "/Users/cm.huang/orca/workspaces/maxwell/s01-viral/.temp/r5-draft-$lang.log"
done
echo ALL-DONE
