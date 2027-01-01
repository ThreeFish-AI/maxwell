"""字幕行数扫描：每句取中点帧出静帧，按字幕盒底色找盒顶；盒顶高过 y=925 判两行。用法: python3 subtitle_scan.py <zh|en>"""
import json, subprocess, sys, pathlib
from PIL import Image
lang = sys.argv[1]
V = "/Users/cm.huang/orca/workspaces/maxwell/s01-viral/data/videos/source/episodes/claude-code-viral/s01-agent-loop/video"
S = "/Users/cm.huang/orca/workspaces/maxwell/s01-viral/.temp"
items = json.load(open(f"{V}/public/audio/{'' if lang == 'zh' else lang + '/'}manifest.json", encoding="utf-8"))
cursor, mids = 18, []
for i, it in enumerate(items):
    nxt = items[i + 1] if i + 1 < len(items) else None
    dur = max(1, round((it["durationSec"] + 0.32 + (0.9 if nxt and nxt["scene"] != it["scene"] else 0)) * 30))
    mids.append((it["id"], cursor + dur // 2))
    cursor += dur
out = f"{S}/subs-{lang}"
pathlib.Path(out).mkdir(exist_ok=True)
# shoot.cjs 输出固定在 .temp/stills/<lang>-<帧>.png，逐句出图后挪走
subprocess.run(["node", f"{S}/shoot.cjs", lang] + [str(f) for _, f in mids], check=True, capture_output=True)
two = []
for sid, f in mids:
    im = Image.open(f"{S}/stills/{lang}-{f}.png").convert("RGB")
    top = None
    for y in range(1000, 840, -1):
        n = sum(1 for x in range(200, 1720, 4) if abs(im.getpixel((x, y))[0] - 9) <= 3 and abs(im.getpixel((x, y))[1] - 11) <= 3 and abs(im.getpixel((x, y))[2] - 15) <= 3)
        if n >= 150:
            top = y
    if top is not None and top < 925:
        two.append((sid, top, im.getpixel((960, top - 3))))
    pathlib.Path(f"{S}/stills/{lang}-{f}.png").replace(f"{out}/{sid}.png")
print(lang, len(mids), "句；两行的：", two)
