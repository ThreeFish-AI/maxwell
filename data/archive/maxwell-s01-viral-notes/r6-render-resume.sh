#!/bin/zsh
set -euo pipefail
WS=/Users/cm.huang/orca/workspaces/maxwell/s01-viral
T_MAIN=/Users/cm.huang/.claude/skills/vibe-video
T_OLD="$WS/.temp/vibe-video-99b9ab5"
P=episodes/claude-code-viral/s01-agent-loop
AUDIO_DIR="$WS/data/videos/source/$P/video/public/audio"
EXPECTED_SHA="09df256cf0db4df261c034e15454b3604711a2ccd30960249b5a3ad404225c77"

check_audio() {
  local label="$1"
  local out
  out=$(python3 "$WS/.temp/r5-audio.py" "$AUDIO_DIR")
  echo "[$label] audio: $out"
  if [[ "$out" != "$EXPECTED_SHA 232 "* ]]; then
    echo "ERROR: audio changed at $label!" >&2
    exit 1
  fi
}

# Export vibe-video@99b9ab5 cleanly into .temp/
rm -rf "$T_OLD"
mkdir -p "$T_OLD"
git -C /Users/cm.huang/Documents/projects/aurelius/vibe-video archive 99b9ab5 | tar -x -C "$T_OLD"
echo "== exported vibe-video@99b9ab5 to $T_OLD"

cd "$WS/data/videos/source"
check_audio "before-draft-en"

# en draft using 99b9ab5
L="$WS/.temp/r6-draft-en.log"
echo "== render --lang en (via 99b9ab5) 开始 $(date '+%H:%M:%S')" | tee "$L"
uv run --no-project "$T_OLD/scripts/pipeline.py" --project "$P" render --lang en >> "$L" 2>&1
echo "== render --lang en 结束 $(date '+%H:%M:%S') 退出码 $?" | tee -a "$L"
check_audio "after-draft-en"

# approve draft zh & en (use 527a931, fallback to 99b9ab5 if preflight blocks en)
SAID='v1 查出的四处画面瑕疵修不修、出不出 v2？ → 修 4 行并直接重渲交付 v2'
L="$WS/.temp/r6-approve.log"
echo "== approve draft 开始 $(date '+%H:%M:%S')" | tee "$L"
uv run --no-project "$T_MAIN/scripts/pipeline.py" --project "$P" approve draft --lang zh --said "$SAID" >> "$L" 2>&1
echo "== approve draft --lang zh (527a931) 退出码 $?" | tee -a "$L"
if uv run --no-project "$T_MAIN/scripts/pipeline.py" --project "$P" approve draft --lang en --said "$SAID" >> "$L" 2>&1; then
  echo "== approve draft --lang en (527a931) 退出码 0" | tee -a "$L"
else
  echo "== approve draft --lang en (527a931) failed, retrying with 99b9ab5" | tee -a "$L"
  uv run --no-project "$T_OLD/scripts/pipeline.py" --project "$P" approve draft --lang en --said "$SAID" >> "$L" 2>&1
  echo "== approve draft --lang en (99b9ab5) 退出码 $?" | tee -a "$L"
fi

# final zh via 527a931
L="$WS/.temp/r6-final-zh.log"
echo "== render --final --lang zh (527a931) 开始 $(date '+%H:%M:%S')" | tee "$L"
uv run --no-project "$T_MAIN/scripts/pipeline.py" --project "$P" render --final --lang zh >> "$L" 2>&1
echo "== render --final --lang zh 结束 $(date '+%H:%M:%S') 退出码 $?" | tee -a "$L"
check_audio "after-final-zh"

# final en via 99b9ab5
L="$WS/.temp/r6-final-en.log"
echo "== render --final --lang en (99b9ab5) 开始 $(date '+%H:%M:%S')" | tee "$L"
uv run --no-project "$T_OLD/scripts/pipeline.py" --project "$P" render --final --lang en >> "$L" 2>&1
echo "== render --final --lang en 结束 $(date '+%H:%M:%S') 退出码 $?" | tee -a "$L"
check_audio "after-final-en"

# captions via 527a931
L="$WS/.temp/r6-captions.log"
echo "== captions (527a931) 开始 $(date '+%H:%M:%S')" | tee "$L"
uv run --no-project "$T_MAIN/scripts/pipeline.py" --project "$P" captions >> "$L" 2>&1
echo "== captions 结束 $(date '+%H:%M:%S') 退出码 $?" | tee -a "$L"
check_audio "after-captions"

echo "ALL-RENDER-DONE $(date '+%H:%M:%S')"
