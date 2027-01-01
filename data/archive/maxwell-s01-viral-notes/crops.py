"""把若干静帧的局部按原分辨率竖着拼成一张。用法：python3 crops.py <out.png> <lang-frame: x0 y0 x1 y1> ..."""
import sys
from PIL import Image, ImageDraw
out = sys.argv[1]
parts = []
for spec in sys.argv[2:]:
    name, box = spec.split(':')
    x0, y0, x1, y1 = [int(v) for v in box.split(',')]
    im = Image.open(f'.temp/audit/{name}.png').convert('RGB').crop((x0, y0, x1, y1))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 150, 16), fill=(255, 0, 220))
    d.text((3, 2), f'{name} {x0},{y0}', fill=(0, 0, 0))
    parts.append(im)
W = max(p.width for p in parts)
H = sum(p.height for p in parts) + 4 * (len(parts) - 1)
sheet = Image.new('RGB', (W, H), (90, 90, 90))
y = 0
for p in parts:
    sheet.paste(p, (0, y))
    y += p.height + 4
sheet.save(out)
print(out, sheet.size)
