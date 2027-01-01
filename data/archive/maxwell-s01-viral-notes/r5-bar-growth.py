"""幕尾 16 帧顶栏长回整块的过程：一次定位连抽 18 帧，裁出当前幕那一格放大三倍，竖排。用法：r5-bar-growth.py <集目录>"""
import concurrent.futures as cf, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, "/Users/cm.huang/.claude/skills/vibe-video/scripts")
import engines  # noqa: E402

root = Path(sys.argv[1]).resolve()
tmp = Path("/Users/cm.huang/orca/workspaces/maxwell/s01-viral/.temp/r5-bar"); tmp.mkdir(exist_ok=True)
tool = engines.tool(root, "ffmpeg")
# 名字：(视频, 幕末帧, 这一格里标题字的左右边界)
JOBS = {
    "zh-P0": ("final.mp4", 602, (4, 141)), "zh-P1": ("final.mp4", 1974, (209, 409)), "zh-P2": ("final.mp4", 4870, (715, 915)), "zh-P4": ("final.mp4", 8003, (1701, 1901)),
    "en-P0": ("final.en.mp4", 602, (4, 149)), "en-P1": ("final.en.mp4", 1837, (175, 445)),
}


def grab(item):
    name, (video, last, _) = item
    start = last - 16
    r = subprocess.run([*tool.argv, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{int(start / 30 * 1e6) / 1e6:.6f}", "-i", str(root / "out" / video), "-frames:v", "18", str(tmp / f"{name}-%02d.png")], cwd=tool.cwd, capture_output=True, text=True)
    return name, len(list(tmp.glob(f"{name}-*.png"))), r.returncode


with cf.ThreadPoolExecutor(4) as ex:
    for row in ex.map(grab, JOBS.items()):
        print(*row)
K = 3
cols = []
for name, (video, last, (x0, x1)) in JOBS.items():
    w = (x1 - x0) * K
    col = Image.new("RGB", (w + 90, 18 * (30 * K + 4) + 24), (90, 0, 0))
    d = ImageDraw.Draw(col); d.text((4, 6), name, fill=(255, 255, 255))
    for i in range(18):
        im = Image.open(tmp / f"{name}-{i + 1:02d}.png").convert("RGB").crop((x0, 13, x1, 43)).resize((w, 30 * K), Image.LANCZOS)
        y = 24 + i * (30 * K + 4)
        d.text((4, y + 36), str(last - 16 + i), fill=(255, 255, 255)); col.paste(im, (60, y))
    cols.append(col)
for part, sel in (("a", cols[:4]), ("b", cols[4:])):
    out = Image.new("RGB", (sum(c.width for c in sel) + 10 * (len(sel) - 1), max(c.height for c in sel)), (0, 0, 0)); x = 0
    for c in sel:
        out.paste(c, (x, 0)); x += c.width + 10
    out.save(f"/Users/cm.huang/orca/workspaces/maxwell/s01-viral/.temp/r5-bar-growth-{part}.png"); print(part, out.size)
