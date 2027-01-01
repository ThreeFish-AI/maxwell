"""动手会话的时间花在哪：模型在想、工具在跑、等人等 CI。相邻两条记录的时间差，按前一条是什么归类。只读。"""
import json, re, collections, datetime as dt, statistics as st, concurrent.futures as cf
def P(s): return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
def one(r):
    c = collections.Counter(); last = None; tool = None
    for l in open(r["path"], errors="replace"):
        try: d = json.loads(l)
        except ValueError: continue
        if d.get("type") not in ("assistant", "user") or not d.get("timestamp"): continue
        t = P(d["timestamp"]); m = d.get("message") or {}; cont = m.get("content")
        if last:
            gap = (t - last[0]).total_seconds()
            if d["type"] == "assistant": c["模型"] += min(gap, 900); c["停着"] += max(0, gap - 900)
            else:
                isres = isinstance(cont, list) and any(isinstance(x, dict) and x.get("type") == "tool_result" for x in cont)
                if isres:
                    k = "等CI" if tool and re.search(r"gh run watch|gh pr checks.*watch|sleep \d{2,}|until ", tool) else "跑测试" if tool and re.search(r"pytest|run\.py|vitest|check\.py|unittest|pnpm (test|build)", tool) else "别的工具"
                    c[k] += gap
                else: c["停着"] += gap
        if d["type"] == "assistant" and isinstance(cont, list):
            for x in cont:
                if isinstance(x, dict) and x.get("type") == "tool_use": tool = (x.get("input") or {}).get("command", x["name"])
        last = (t,)
    return r["kind"], r["mins"], c
if __name__ == "__main__":
    R = [r for r in json.load(open("sessions3.json")) if not r["sub"] and r["kind"] in ("动手（代码、文档、搬迁）", "写验收", "评审", "影响")]
    G = collections.defaultdict(list)
    with cf.ProcessPoolExecutor(8) as ex:
        for k, m, c in ex.map(one, R, chunksize=4): G[k].append((m, c))
    for k, v in G.items():
        t = collections.Counter()
        for _, c in v: t.update(c)
        s = sum(t.values()); print(k, len(v), "段，共", round(s/3600), "小时：", {a: f"{b/s:.0%}" for a, b in t.most_common()})
