"""动手 worker「停着」的长空档在等什么：看空档前最后一件事和空档后进来的第一条。只读。"""
import json, re, collections, datetime as dt, concurrent.futures as cf
def P(s): return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
def one(r):
    out = []; last = None; tool = ""; txt = ""
    for l in open(r["path"], errors="replace"):
        try: d = json.loads(l)
        except ValueError: continue
        if d.get("type") not in ("assistant", "user") or not d.get("timestamp"): continue
        t = P(d["timestamp"]); m = d.get("message") or {}; c = m.get("content")
        if last and d["type"] == "user":
            res = isinstance(c, list) and any(isinstance(x, dict) and x.get("type") == "tool_result" for x in c)
            gap = (t-last).total_seconds()
            if not res and gap > 300:
                s = c if isinstance(c, str) else " ".join(x.get("text", "") for x in c if isinstance(x, dict))
                was = "交活" if re.search(r"worker_done", tool) else "提问" if re.search(r"orchestration (ask|send).*(question|escalation|ask)|--type (question|escalation)", tool) else "别的"
                out.append((was, gap, s[:80].replace("\n", " "), r["t0"][:16]))
        if d["type"] == "assistant" and isinstance(c, list):
            for x in c:
                if isinstance(x, dict) and x.get("type") == "tool_use": tool = (x.get("input") or {}).get("command", x["name"])
        last = t
    return r["kind"], out
if __name__ == "__main__":
    R = [r for r in json.load(open("sessions3.json")) if not r["sub"] and r["kind"] in ("动手（代码、文档、搬迁）", "写验收", "影响")]
    G = collections.defaultdict(lambda: collections.defaultdict(list)); S = collections.Counter()
    with cf.ProcessPoolExecutor(8) as ex:
        for k, o in ex.map(one, R, chunksize=4):
            for w, g, s, _ in o: G[k][w].append(g); S[(w, re.sub(r"[0-9a-f]{6,}|\d+", "#", s)[:46])] += g
    for k, v in G.items():
        tot = sum(sum(x) for x in v.values())
        print(k, f"{tot/3600:.0f}h", {w: (len(x), f"{sum(x)/3600:.0f}h", f"中位{sorted(x)[len(x)//2]/60:.0f}分") for w, x in v.items()})
    for (w, s), g in S.most_common(25): print(f"{g/3600:5.1f}h", w, "|", s)
