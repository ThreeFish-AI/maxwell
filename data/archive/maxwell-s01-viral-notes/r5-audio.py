"""配音目录现状（与验收脚本同口径）：整体摘要、文件数、最晚修改时间。"""
import hashlib, sys
from pathlib import Path
root = Path(sys.argv[1])
rows, newest = [], 0.0
for f in sorted(root.rglob("*")):
    if f.is_file() and f.name != ".DS_Store":
        rows.append(f"{f.relative_to(root).as_posix()}\0{hashlib.sha256(f.read_bytes()).hexdigest()}\n")
        newest = max(newest, f.stat().st_mtime)
print(hashlib.sha256("".join(rows).encode()).hexdigest(), len(rows), repr(newest))
