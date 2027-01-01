"""worker 交活以后到下一条来信隔多久（按天），和主会话每天的花费、回复数、工具调用种类。只读。"""
import json, re, collections, datetime as dt, statistics as st, concurrent.futures as cf
def P(s): return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone()
def one(r):
    out = []; last = None; tool = ""
    for l in open(r["path"], errors="replace"):
        try: d = json.loads(l)
        except ValueError: continue
        if d.get("type") not in ("assistant", "user") or not d.get("timestamp"): continue
        t = P(d["timestamp"]); c = (d.get("message") or {}).get("content")
        if last and d["type"] == "user":
            res = isinstance(c, list) and any(isinstance(x, dict) and x.get("type") == "tool_result" for x in c)
            s = c if isinstance(c, str) else " ".join(x.get("text", "") for x in c or [] if isinstance(x, dict))
            if not res and "worker_done" in tool and "task-notification" not in s[:60] and "system-reminder" not in s[:60]: out.append((last, (t-last).total_seconds()/60))
        if d["type"] == "assistant" and isinstance(c, list):
            for x in c:
                if isinstance(x, dict) and x.get("type") == "tool_use": tool = json.dumps(x.get("input") or {}, ensure_ascii=False)
        last = t
    return out
def kind(n, i):
    if n in ("Write", "Edit", "NotebookEdit"): return "自己写改文件"
    if n in ("Agent",): return "派子代理"
    if n != "Bash": return "读和别的"
    c = i.get("command", "")
    if re.search(r"loop\.py", c): return "立契约和判定"
    if re.search(r"orchestration|bot (item|work|reply|chats)|orca (worktree|automations|account)|ORCA_CLI", c): return "Orca 派活和事项"
    if re.search(r"\bgh (pr|run|api|issue|repo)", c): return "看 PR 和检查"
    if re.search(r"^\s*(cat >|python3? - <<|tee )|<<'?EOF|sed -i", c): return "自己写改文件"
    if re.search(r"sleep \d|until ", c): return "等"
    return "读和别的"
if __name__ == "__main__":
    A = json.load(open("sessions3.json"))
    R = [r for r in A if not r["sub"] and r["kind"] in ("动手（代码、文档、搬迁）", "写验收", "影响")]
    g = []
    with cf.ProcessPoolExecutor(8) as ex:
        for o in ex.map(one, R, chunksize=4): g += o
    D = collections.defaultdict(list)
    for t, m in g: D[t.strftime("%m-%d")].append(m)
    v = [m for _, m in g]; v.sort()
    print("交活后等下一条：", len(v), "次；中位", round(st.median(v)), "分；四分位", round(v[len(v)//4]), round(v[3*len(v)//4]), "；超过 2 小时的", sum(x > 120 for x in v), "次占", f"{sum(x for x in v if x > 120)/sum(v):.0%}", "；合计", round(sum(v)/60), "小时")
    print({k: (len(x), round(st.median(x))) for k, x in sorted(D.items())})
    ns = {}; exec(open("sessions.py").read().split("rows = []")[0], ns); usd = ns["usd"]
    C = collections.defaultdict(collections.Counter); M = collections.defaultdict(dict)
    for r in A:
        if r["kind"] != "主会话/其他对话": continue
        for l in open(r["path"], errors="replace"):
            try: d = json.loads(l)
            except ValueError: continue
            m = d.get("message") or {}
            if d.get("type") != "assistant" or not isinstance(m, dict) or not d.get("timestamp"): continue
            day = P(d["timestamp"]).strftime("%m-%d")
            if m.get("usage"): M[day][m.get("id")] = usd(m.get("model", ""), m["usage"])
            for x in m.get("content") or []:
                if isinstance(x, dict) and x.get("type") == "tool_use": C[day][kind(x["name"], x.get("input") or {})] += 1
    for k in sorted(M): print(k, "主会话 $", round(sum(M[k].values())), "回复", len(M[k]), dict(C[k].most_common()))
