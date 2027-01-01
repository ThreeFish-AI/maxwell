"""一次定位连抽一段帧，裁同一块区域竖排成两列：r5-seq.py <集目录> <视频名> <起帧> <张数> <步长> <x0,y0,x1,y1> <输出png>"""
import subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, "/Users/cm.huang/.claude/skills/vibe-video/scripts")
import engines  # noqa: E402

root = Path(sys.argv[1]).resolve(); video = root / "out" / sys.argv[2]
start, count, step = int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
box = tuple(int(v) for v in sys.argv[6].split(","))
tool = engines.tool(root, "ffmpeg")
with tempfile.TemporaryDirectory(prefix="r5-seq-") as tmp:
    subprocess.run([*tool.argv, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{int(start / 30 * 1e6) / 1e6:.6f}", "-i", str(video), "-frames:v", str((count - 1) * step + 1), f"{tmp}/%04d.png"], cwd=tool.cwd, capture_output=True, text=True)
    w, h = (box[2] - box[0]) // 2, (box[3] - box[1]) // 2
    cols = 3; rows = (count + cols - 1) // cols
    out = Image.new("RGB", (cols * (w + 6), rows * (h + 24)), (70, 0, 0)); d = ImageDraw.Draw(out)
    for i in range(count):
        im = Image.open(f"{tmp}/{i * step + 1:04d}.png").convert("RGB").crop(box).resize((w, h), Image.LANCZOS)
        x, y = (i % cols) * (w + 6), (i // cols) * (h + 24)
        d.text((x + 6, y + 6), f"{sys.argv[2]} #{start + i * step}", fill=(255, 255, 255)); out.paste(im, (x, y + 22))
    out.save(sys.argv[7]); print(sys.argv[7], out.size)
