"""拼图：grid.py <输出png> <列数> <输入png>...  每张缩到 1920/列数 宽；左上角写帧号。"""
import sys
from PIL import Image, ImageDraw
out, cols, files = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
w = 1920 // cols
h = w * 540 // 960
rows = (len(files) + cols - 1) // cols
sheet = Image.new("RGB", (w * cols, h * rows), (0, 0, 0))
for i, f in enumerate(files):
    im = Image.open(f).convert("RGB").resize((w, h), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 150 if cols < 4 else 100, 26 if cols < 4 else 18], fill=(200, 0, 0))
    d.text((6, 6), f.rsplit("/", 1)[-1], fill=(255, 255, 255))
    sheet.paste(im, ((i % cols) * w, (i // cols) * h))
sheet.save(out)
