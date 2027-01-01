"""裁局部并放大：r5-crop.py <输入png> <输出png> <倍数> <x0,y0,x1,y1>"""
import sys
from PIL import Image
im = Image.open(sys.argv[1]).convert("RGB")
x0, y0, x1, y1 = (int(v) for v in sys.argv[4].split(","))
k = int(sys.argv[3])
im.crop((x0, y0, x1, y1)).resize(((x1 - x0) * k, (y1 - y0) * k), Image.LANCZOS).save(sys.argv[2])
