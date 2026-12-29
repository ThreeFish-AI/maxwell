"""把 finalize 的摘要回执写进仓库：路径换成仓库内相对路径，只留现有回执那几个键。"""
import json, pathlib, sys
repo, src, dst = map(pathlib.Path, sys.argv[1:4])
d = json.loads(src.read_text())
keys = ["schemaVersion", "ok", "command", "status", "type", "quality", "specification", "artifact",
        "gates", "diagnostics", "diagnosticSummary", "visualReview", "durationMs", "browserCheck"]
out = {k: d[k] for k in keys if k in d}
for k in ("specification", "artifact"):
    out[k] = dict(out[k], path=str(pathlib.Path(out[k]["path"]).relative_to(repo)))
dst.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
