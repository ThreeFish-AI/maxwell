"""把审计结果按（类型，文字，特征）归并，打印每类的帧区间和最大量。
用法：python3 audit-summary.py <json> [--all] [--min N]
量：盖住约 px²、超出 px、重合面积、出画越界 px。"""
import json
import sys
from collections import OrderedDict


def runs(fr):
    out, s, p = [], None, None
    for f in sorted(fr):
        if s is None:
            s = p = f
        elif f == p + 1:
            p = f
        else:
            out.append((s, p))
            s = p = f
    if s is not None:
        out.append((s, p))
    return ' '.join(f'{a}' if a == b else f'{a}-{b}' for a, b in out)


def measure(it):
    t = it['type']
    if t == '被底块盖住':
        return float(it['盖住约'][0])
    if t == '被容器裁切':
        return float(it['超出'])
    if t == '文字互相压':
        w, h = it['重合']
        return float(w) * float(h)
    if t == '出画':
        x0, y0, x1, y1 = it['box']
        return float(max(0, -x0, -y0, x1 - 1920, y1 - 1080))
    return 0.0


def name(it):
    t = it['type']
    if t == '文字互相压':
        return f"{it['a']} × {it['b']}"
    return str(it.get('text', ''))[:36]


def kind(it):
    if it['type'] == '被底块盖住':
        return f"by {it['by']} at {tuple(it['字的位置'][:2])}"
    if it['type'] == '被容器裁切':
        return f"盒宽 {it['盒宽']} 文字宽 {it['文字宽']}"
    if it['type'] == '文字互相压':
        return f"重合 {tuple(it['重合'])}"
    if it['type'] == '出画':
        return f"盒 {tuple(it['box'])}"
    return ''


path = sys.argv[1]
show_all = '--all' in sys.argv
minimum = 2.0
if '--min' in sys.argv:
    minimum = float(sys.argv[sys.argv.index('--min') + 1])
d = json.load(open(path))
groups = OrderedDict()
for frame, rec in d.items():
    for it in rec.get('issues', []):
        key = (it['type'], name(it), kind(it))
        g = groups.setdefault(key, {'frames': [], 'max': 0.0})
        g['frames'].append(int(frame))
        g['max'] = max(g['max'], measure(it))
rows = [(k, g) for k, g in groups.items() if show_all or g['max'] >= minimum]
rows.sort(key=lambda x: (x[1]['frames'][0], x[0][0]))
for (typ, text, kind_), g in rows:
    print(f"{typ} | {text} | {kind_} | 帧 {runs(g['frames'])} | 最大 {g['max']:.1f}")
print(f"# 共 {len(rows)} 类（阈值 {minimum}）")
