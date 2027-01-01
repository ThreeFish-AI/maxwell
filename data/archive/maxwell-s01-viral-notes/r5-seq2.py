"""一次定位连抽一段帧，缩小拼成网格：r5-seq2.py <视频路径> <起帧> <张数> <步长> <x0,y0,x1,y1> <每格宽> <列数> <输出png>"""
import subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, "/Users/cm.huang/.claude/skills/vibe-video/scripts")
import engines  # noqa: E402

root = Path("/Users/cm.huang/orca/workspaces/maxwell/s01-viral/data/videos/source/episodes/claude-code-viral/s01-agent-loop")
video = Path(sys.argv[1]).resolve()
start, count, step = (int(v) for v in sys.argv[2:5])
box = tuple(int(v) for v in sys.argv[5].split(","))
w, cols = int(sys.argv[6]), int(sys.argv[7])
h = round((box[3] - box[1]) * w / (box[2] - box[0]))
tool = engines.tool(root, "ffmpeg")
with tempfile.TemporaryDirectory(prefix="r5-seq-") as tmp:
    subprocess.run([*tool.argv, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{int(start / 30 * 1e6) / 1e6:.6f}", "-i", str(video), "-frames:v", str((count - 1) * step + 1), f"{tmp}/%04d.png"], cwd=tool.cwd, capture_output=True, text=True)
    rows = (count + cols - 1) // cols
    out = Image.new("RGB", (cols * (w + 4), rows * (h + 18)), (70, 0, 0)); d = ImageDraw.Draw(out)
    for i in range(count):
        f = Path(tmp) / f"{i * step + 1:04d}.png"
        if not f.is_file():
            continue
        im = Image.open(f).convert("RGB").crop(box).resize((w, h), Image.LANCZOS)
        x, y = (i % cols) * (w + 4), (i // cols) * (h + 18)
        d.text((x + 4, y + 3), f"#{start + i * step}", fill=(255, 255, 255)); out.paste(im, (x, y + 16))
    out.save(sys.argv[8]); print(sys.argv[8], out.size)
