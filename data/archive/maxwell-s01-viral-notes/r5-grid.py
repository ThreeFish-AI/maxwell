"""拼图：r5-grid.py <输出png> <列数> <每格宽> <输入png>...  左上角写文件名。"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
files = [Path(f) for f in sys.argv[4:]]
h = round(w * 9 / 16); rows = (len(files) + cols - 1) // cols
sheet = Image.new("RGB", (cols * (w + 4), rows * (h + 18)), (70, 0, 0)); d = ImageDraw.Draw(sheet)
for i, f in enumerate(files):
    x, y = (i % cols) * (w + 4), (i // cols) * (h + 18)
    d.text((x + 4, y + 3), f"{f.parent.name}/{f.stem}", fill=(255, 255, 255))
    sheet.paste(Image.open(f).convert("RGB").resize((w, h), Image.LANCZOS), (x, y + 16))
sheet.save(out); print(out, sheet.size)
