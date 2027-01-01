"""照 (文件, 原文, 新文) 逐处替换：原文必须正好出现一次。用法：edit.py <技能目录> <改动.json>"""
import json, pathlib, sys
root = pathlib.Path(sys.argv[1]); bad = 0
for f, old, new in json.loads(pathlib.Path(sys.argv[2]).read_text()):
    p = root / f; t = p.read_text(encoding="utf-8"); n = t.count(old)
    if n != 1: print(f"没改 {f}：原文出现 {n} 次「{old[:60]}」"); bad += 1; continue
    p.write_text(t.replace(old, new), encoding="utf-8")
print("全部改好" if not bad else f"{bad} 处没改"); sys.exit(bool(bad))
