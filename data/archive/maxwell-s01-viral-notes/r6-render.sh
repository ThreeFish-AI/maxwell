#!/bin/zsh
set -euo pipefail
WS=/Users/cm.huang/orca/workspaces/maxwell/s01-viral
T=/Users/cm.huang/.claude/skills/vibe-video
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

cd "$WS/data/videos/source"
check_audio "before-draft"

for lang in zh en; do
  L="$WS/.temp/r6-draft-$lang.log"
  echo "== render --lang $lang 开始 $(date '+%H:%M:%S')" | tee "$L"
  uv run --no-project "$T/scripts/pipeline.py" --project "$P" render --lang "$lang" >> "$L" 2>&1
  echo "== render --lang $lang 结束 $(date '+%H:%M:%S') 退出码 $?" | tee -a "$L"
  check_audio "after-draft-$lang"
done

SAID='v1 查出的四处画面瑕疵修不修、出不出 v2？ → 修 4 行并直接重渲交付 v2'
L="$WS/.temp/r6-approve.log"
echo "== approve draft 开始 $(date '+%H:%M:%S')" | tee "$L"
for lang in zh en; do
  uv run --no-project "$T/scripts/pipeline.py" --project "$P" approve draft --lang "$lang" --said "$SAID" >> "$L" 2>&1
  echo "== approve draft --lang $lang 退出码 $?" | tee -a "$L"
done

for lang in zh en; do
  L="$WS/.temp/r6-final-$lang.log"
  echo "== render --final --lang $lang 开始 $(date '+%H:%M:%S')" | tee "$L"
  uv run --no-project "$T/scripts/pipeline.py" --project "$P" render --final --lang "$lang" >> "$L" 2>&1
  echo "== render --final --lang $lang 结束 $(date '+%H:%M:%S') 退出码 $?" | tee -a "$L"
  check_audio "after-final-$lang"
done

L="$WS/.temp/r6-captions.log"
echo "== captions 开始 $(date '+%H:%M:%S')" | tee "$L"
uv run --no-project "$T/scripts/pipeline.py" --project "$P" captions >> "$L" 2>&1
echo "== captions 结束 $(date '+%H:%M:%S') 退出码 $?" | tee -a "$L"
check_audio "after-captions"

echo "ALL-RENDER-DONE $(date '+%H:%M:%S')"
