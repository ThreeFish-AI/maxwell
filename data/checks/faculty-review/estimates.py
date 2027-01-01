"""派活时说过的预计时间，跟这件活实际用的时间比。只读。"""
import json, re, datetime as dt
R = [r for r in json.load(open("sessions3.json")) if r["kind"] == "主会话/其他对话"]
P = re.compile(r"(预计|大约|大概|估计|约)\s*[^。；\n]{0,24}?(\d+(?:\.\d+)?\s*(?:到|-|~|至)\s*\d+(?:\.\d+)?|\d+(?:\.\d+)?|半|一|两|三|四|五|六)\s*(?:个)?(分钟|小时|天|美元)")
seen = set(); n = 0
for r in sorted(R, key=lambda r: r["t0"]):
    for l in open(r["path"], errors="replace"):
        if '"assistant"' not in l: continue
        try: d = json.loads(l)
        except ValueError: continue
        if d.get("type") != "assistant" or d.get("isSidechain"): continue
        for x in (d.get("message") or {}).get("content") or []:
            if isinstance(x, dict) and x.get("type") == "text":
                for s in re.split(r"(?<=[。！？\n])", x["text"]):
                    s = s.strip()
                    if P.search(s) and re.search(r"预计|大概|估计|点前|之前(做|交|完)", s) and s not in seen and len(s) < 240: seen.add(s); print(d.get("timestamp", "")[5:16], s)
