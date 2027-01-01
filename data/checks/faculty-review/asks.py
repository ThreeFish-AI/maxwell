"""worker 中途来问、报堵的，和每段会话里几个该走的步骤走没走。只读。"""
import json, re, collections
R = [r for r in json.load(open("sessions3.json")) if not r["sub"] and r["worker"]]
asks = []; steps = collections.defaultdict(lambda: collections.Counter())
for r in sorted(R, key=lambda r: r["t0"]):
    seen = set(); got = set()
    for l in open(r["path"], errors="replace"):
        if '"tool_use"' not in l: continue
        try: d = json.loads(l)
        except ValueError: continue
        for x in (d.get("message") or {}).get("content") or []:
            if not isinstance(x, dict) or x.get("type") != "tool_use" or x.get("id") in seen: continue
            seen.add(x.get("id")); i = x.get("input") or {}; c = i.get("command", "") if x["name"] == "Bash" else ""
            if "orchestration ask" in c or "--type escalation" in c or "--type question" in c: asks.append((r["t0"][5:16], r["kind"], re.sub(r"\s+", " ", c.split("--question")[-1] if "--question" in c else c.split("--subject")[-1])[:330]))
            if re.search(r"kb\.py[\"']?\s+search", c): got.add("搜过库")
            if "--src issue" in c or ("issue.md" in c and re.search(r"grep|rg ", c)): got.add("翻过踩坑记录")
            if "public_check.py" in c and "--git" in c: got.add("推前扫描")
            if re.search(r"kb\.py[\"']?\s+cite", c): got.add("核引用")
            if "screenshot" in x["name"] or "take_screenshot" in c or "playwright" in c.lower(): got.add("截图")
            if x["name"] == "Skill" and i.get("skill") in ("action", "influence", "perception", "contemplation", "internalization"): got.add("加载主技能")
    steps[r["kind"]]["段"] += 1
    for g in got: steps[r["kind"]][g] += 1
for k, c in steps.items(): print(k, dict(c))
print(len(asks))
for a in asks: print(*a, sep=" | ")
