"""逐句帧区间（与 qa、字幕同一算法）：r5-ranges.py <集目录> <语言后缀:''|'.en'> <句id>...；不带句 id 就打各幕的首末句。"""
import json, sys
from pathlib import Path

sys.path.insert(0, "/Users/cm.huang/.claude/skills/vibe-video/scripts")
import timeline  # noqa: E402

root, sfx = Path(sys.argv[1]).resolve(), sys.argv[2]
c = timeline.load_constants(root)
rows = timeline.compute(json.loads((root / "video/public/audio" / sfx.lstrip(".") / "manifest.json").read_text()) if sfx else json.loads((root / "video/public/audio/manifest.json").read_text()), c)
print(f"总帧数 {timeline.total_duration_in_frames([{'id': r['id'], 'scene': r['scene'], 'text': r['text'], 'durationSec': r['durationSec']} for r in rows], c)}")
want = set(sys.argv[3:])
for r in rows:
    a, b = r["fromFrame"], r["fromFrame"] + r["durationInFrames"] - 1
    if r["id"] in want:
        print(f"{r['id']} [{a},{b}] {r['durationInFrames']} 帧 · {r['text'][:40]}")
if not want:
    scenes = {}
    for r in rows:
        scenes.setdefault(r["scene"], []).append(r)
    for s, rs in scenes.items():
        print(f"{s}: {rs[0]['id']} 起于 {rs[0]['fromFrame']}，{rs[-1]['id']} 到 {rs[-1]['fromFrame'] + rs[-1]['durationInFrames'] - 1}")
    print("末句到", rows[-1]["fromFrame"] + rows[-1]["durationInFrames"] - 1)
