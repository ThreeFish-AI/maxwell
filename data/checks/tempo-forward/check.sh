#!/bin/bash
# 验收：配音提速脚本只剩转发，真正干活的是 vibe-video 那份。在 negentropy 的工作目录里跑，约二十秒
S=$HOME/.claude/skills/vibe-video/scripts/tempo_audio.py; W=apps/negentropy-influence; F=$W/scripts/tempo_audio.py; P=$W/episodes/claude-code-harness/chapters-01-loop
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT; bad=0
ok() { if [ "$1" = 0 ]; then echo "通过  $2"; else echo "不通过  $2"; [ -z "$3" ] || printf '%s\n' "$3" | tail -12 | sed 's/^/        /'; bad=1; fi; }
n=$(wc -l < $F); [ "$n" -le 70 ]; ok $? "转发脚本不超过 70 行（现在 ${n// /} 行）"
! grep -qE 'atempo=|libmp3lame|\.digest|tts-store' $F; ok $? "里面没有留下提速的实现"
# 帮助和报错都要跟 vibe-video 那份一模一样，才说明真的转过去了。$F 前面的路径不同，程序名一样
uv run --no-project $F --help > $D/a 2>/dev/null; uv run --no-project --with mutagen $S --help > $D/b 2>/dev/null; cmp -s $D/a $D/b; ok $? "--help 跟 vibe-video 那份一样" "$(diff $D/a $D/b | head -8)"
# 造一集只有时长、没有音频的，两份都该以同样的话、同样的退出码失败；工作目录换到别处也一样
(cd / && uv run --no-project "$OLDPWD/$F" --project "$OLDPWD/$P" --check) > $D/c 2>&1; rc=$?; uv run --no-project --with mutagen $S --project "$PWD/$P" --check > $D/d 2>&1; rs=$?
grep -v '^Installed' $D/c > $D/c1; grep -v '^Installed' $D/d > $D/d1; cmp -s $D/c1 $D/d1 && [ $rc = $rs ] && [ $rc != 0 ]; ok $? "从别的目录调用，参数、报错和退出码原样转达（${rc} 和 ${rs}）" "$(diff $D/c1 $D/d1 | head -8)"
o=$(VIBE_VIDEO_HOME=$D/none HOME=$D uv run --no-project $F --help 2>&1); [ $? != 0 ] && printf '%s' "$o" | grep -q "vibe-video"; ok $? "没装 vibe-video 时大声退出，说清怎么装" "$o"
if [ -d $W/scripts/tests ]; then o=$(uv run --no-project --with pytest --with mutagen python -m pytest $W/scripts/tests -q 2>&1); ok $? "留下来的单测能过" "$o"; fi
o=$(uv run --no-project $W/scripts/check_series.py 2>&1); ok $? "系列一致性检查没有 FAIL" "$o"
echo $([ $bad = 0 ] && echo 全部通过 || echo 不通过); exit $bad
