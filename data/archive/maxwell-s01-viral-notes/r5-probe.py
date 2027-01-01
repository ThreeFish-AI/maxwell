"""量成片（探针借用验收脚本的 check.probe，口径一致）：r5-probe.py <视频>... → 宽高、帧数、秒、帧率、编码、md5、sha256、大小、修改时间。"""
import datetime, hashlib, sys
from pathlib import Path

sys.path.insert(0, "/Users/cm.huang/.orca/bots/attention/data/checks/s01-viral-final")
import check  # noqa: E402

for v in sys.argv[1:]:
    p = Path(v)
    w, h, frames, sec, vc, ac = check.probe(p)
    with p.open("rb") as f:
        md5 = hashlib.file_digest(f, "md5").hexdigest()
        f.seek(0)
        sha = hashlib.file_digest(f, "sha256").hexdigest()
    mt = datetime.datetime.fromtimestamp(p.stat().st_mtime)
    print(f"{p}\n  {w}×{h} · {frames} 帧 · {sec:.2f} 秒 · {frames / sec:.3f} fps · 视频 {vc} · 音频 {ac} · md5 {md5} · sha256 {sha}\n  {p.stat().st_size} 字节 · 修改时间 {mt:%Y-%m-%d %H:%M:%S}")
