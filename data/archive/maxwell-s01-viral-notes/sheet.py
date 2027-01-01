"""拼图：python3 sheet.py <输出png> <输入png>...  每张缩到 960×540，两列排；左上角写帧号。"""
import sys
from PIL import Image, ImageDraw
out, files = sys.argv[1], sys.argv[2:]
cols = 2
rows = (len(files) + cols - 1) // cols
sheet = Image.new("RGB", (960 * cols, 540 * rows), (0, 0, 0))
for i, f in enumerate(files):
    im = Image.open(f).convert("RGB").resize((960, 540), Image.LANCZOS)
    ImageDraw.Draw(im).rectangle([0, 0, 150, 26], fill=(200, 0, 0))
    ImageDraw.Draw(im).text((6, 6), f.rsplit("/", 1)[-1], fill=(255, 255, 255))
    sheet.paste(im, ((i % cols) * 960, (i // cols) * 540))
sheet.save(out)
