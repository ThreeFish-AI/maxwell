"""打印各句的全局起始帧（与 src/timing.ts 的 computeTimeline 同口径）。用法: PYTHONUTF8=1 python3 frames.py <zh|en> [起始句id]"""
import json, sys
lang = sys.argv[1]; first = sys.argv[2] if len(sys.argv) > 2 else 'p0-01'
tm = json.load(open('video/src/timing.json'))
path = 'video/public/audio/manifest.json' if lang == 'zh' else 'video/public/audio/en/manifest.json'
man = json.load(open(path))
items = man if isinstance(man, list) else man['sentences']
cursor = round(tm['leadInSec'] * tm['fps']); out = []; on = False
for i, it in enumerate(items):
    nxt = items[i + 1] if i + 1 < len(items) else None
    gap = tm['sentenceGapSec'] + (tm['sceneGapSec'] if nxt and nxt['scene'] != it['scene'] else 0)
    d = max(1, round((it['durationSec'] + gap) * tm['fps']))
    if it['id'] == first: on = True
    if on: out.append(f"{it['id']}:{cursor}+{round(it['durationSec']*tm['fps'])}/{d}")
    cursor += d
print(lang, 'total', cursor + round(tm['tailSec'] * tm['fps']))
print(' '.join(out))
