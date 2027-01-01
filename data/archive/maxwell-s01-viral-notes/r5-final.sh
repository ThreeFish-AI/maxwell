#!/bin/zsh
# 件四第 3 步：终渲中英两版，接着出字幕
WS=/Users/cm.huang/orca/workspaces/maxwell/s01-viral
cd $WS/data/videos/source || exit 1
T=/Users/cm.huang/.claude/skills/vibe-video
for lang in zh en; do
  L=$WS/.temp/r5-final-$lang.log
  echo "== render --final --lang $lang 开始 $(date '+%H:%M:%S')" > $L
  uv run --no-project $T/scripts/pipeline.py --project episodes/claude-code-viral/s01-agent-loop render --final --lang $lang >> $L 2>&1
  echo "== render --final --lang $lang 结束 $(date '+%H:%M:%S') 退出码 $?" >> $L
done
L=$WS/.temp/r5-captions.log
echo "== captions 开始 $(date '+%H:%M:%S')" > $L
uv run --no-project $T/scripts/pipeline.py --project episodes/claude-code-viral/s01-agent-loop captions >> $L 2>&1
echo "== captions 结束 $(date '+%H:%M:%S') 退出码 $?" >> $L
echo ALL-DONE
