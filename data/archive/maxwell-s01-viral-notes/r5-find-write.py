"""在会话记录里找早先读过或写过 series.json 的工具调用（Bash、Read、Edit、Write），看原来的缩进是多少。"""
import json, re, sys
n = 0
for line in open(sys.argv[1], encoding="utf-8", errors="replace"):
    if "series.json" not in line:
        continue
    try:
        rec = json.loads(line)
    except ValueError:
        continue
    msg = rec.get("message") or {}
    if not isinstance(msg.get("content"), list):
        continue
    for blk in msg["content"]:
        if blk.get("type") != "tool_use":
            continue
        inp = blk.get("input") or {}
        where = inp.get("file_path", "") + " " + (inp.get("command") or "")
        if "series.json" not in where or rec.get("timestamp", "") > "2026-12-30T03:50":
            continue
        n += 1
        print(f"--- {rec.get('timestamp')} {blk.get('name')}")
        for key in ("command", "old_string", "new_string", "content", "offset", "limit"):
            if key in inp:
                print(f"  [{key}] " + str(inp[key]).replace("\n", "⏎")[:420])
        # 工具结果在后面的 user 记录里，这里只列调用
print("命中", n)
